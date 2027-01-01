#!/usr/bin/env python3
"""Capy 中文汉化 · CDP 注入守护进程（纯标准库，无第三方依赖）。

配合以 `--remote-debugging-port=<端口>` 启动的原版 Capy 客户端使用：
通过 Chrome DevTools Protocol 给每个 `capy://` 窗口注入 capy-zh.js（运行时 DOM 翻译层），
并在页面重新加载 / 新建窗口时自动重新注入。不修改 /Applications/Capy.app 任何文件。

用法： python3 capy-zh-injector.py <端口> <capy-zh.js 路径>
"""
import base64
import json
import os
import socket
import struct
import sys
import threading
import time
import urllib.request

DEBUG = os.environ.get("CAPY_ZH_DEBUG") == "1"
LOG_FILE = os.environ.get("CAPY_ZH_LOG", "")


def log(*args):
    if not DEBUG:
        return
    line = " ".join(str(a) for a in args)
    try:
        if LOG_FILE:
            with open(LOG_FILE, "a", encoding="utf-8") as f:
                f.write(line + "\n")
        else:
            print("[capy-zh-injector]", line, flush=True)
    except Exception:
        pass


class WS:
    """最小可用的 WebSocket 客户端（RFC 6455，文本帧 + 分片 + ping/pong）。"""

    def __init__(self, url, timeout=10):
        assert url.startswith("ws://")
        hostport, _, path = url[5:].partition("/")
        host, _, port = hostport.partition(":")
        self.sock = socket.create_connection((host, int(port or 80)), timeout=timeout)
        self.sock.settimeout(timeout)
        key = base64.b64encode(os.urandom(16)).decode()
        req = (
            f"GET /{path} HTTP/1.1\r\n"
            f"Host: {hostport}\r\n"
            "Upgrade: websocket\r\n"
            "Connection: Upgrade\r\n"
            f"Sec-WebSocket-Key: {key}\r\n"
            "Sec-WebSocket-Version: 13\r\n\r\n"
        )
        self.sock.sendall(req.encode())
        buf = b""
        while b"\r\n\r\n" not in buf:
            chunk = self.sock.recv(4096)
            if not chunk:
                raise ConnectionError("ws handshake closed")
            buf += chunk
        head, _, rest = buf.partition(b"\r\n\r\n")
        if b" 101 " not in head.split(b"\r\n", 1)[0]:
            raise ConnectionError("ws handshake failed: " + head[:120].decode("latin1", "replace"))
        self.buf = bytearray(rest)
        self.sock.settimeout(None)

    def _read_exact(self, n):
        while len(self.buf) < n:
            chunk = self.sock.recv(65536)
            if not chunk:
                raise ConnectionError("ws closed")
            self.buf.extend(chunk)
        out = bytes(self.buf[:n])
        del self.buf[:n]
        return out

    def send(self, text, opcode=1):
        data = text.encode("utf-8") if isinstance(text, str) else text
        header = bytearray([0x80 | opcode])
        n = len(data)
        if n < 126:
            header.append(0x80 | n)
        elif n < 65536:
            header.append(0x80 | 126)
            header.extend(struct.pack(">H", n))
        else:
            header.append(0x80 | 127)
            header.extend(struct.pack(">Q", n))
        mask = os.urandom(4)
        header.extend(mask)
        masked = bytes(b ^ mask[i % 4] for i, b in enumerate(data))
        self.sock.sendall(bytes(header) + masked)

    def recv(self):
        """返回下一条完整文本消息；连接关闭返回 None。"""
        fragments = []
        while True:
            b0, b1 = self._read_exact(2)
            fin = b0 & 0x80
            opcode = b0 & 0x0F
            masked = b1 & 0x80
            length = b1 & 0x7F
            if length == 126:
                length = struct.unpack(">H", self._read_exact(2))[0]
            elif length == 127:
                length = struct.unpack(">Q", self._read_exact(8))[0]
            mask = self._read_exact(4) if masked else None
            payload = self._read_exact(length) if length else b""
            if mask:
                payload = bytes(b ^ mask[i % 4] for i, b in enumerate(payload))
            if opcode == 8:
                return None
            if opcode == 9:
                self.send(payload, opcode=10)
                continue
            if opcode == 10:
                continue
            fragments.append(payload)
            if fin:
                return b"".join(fragments).decode("utf-8", "replace")

    def close(self):
        try:
            self.sock.close()
        except Exception:
            pass


class TargetSession:
    def __init__(self, target, source):
        self.target = target
        self.source = source
        self.ws = None
        self.alive = False
        self.thread = None

    def start(self):
        self.thread = threading.Thread(target=self.run, daemon=True)
        self.thread.start()

    def run(self):
        try:
            self.ws = WS(self.target["webSocketDebuggerUrl"])
            self.alive = True
            self.call("Page.enable", {})
            self.call("Page.addScriptToEvaluateOnNewDocument", {"source": self.source})
            self.call("Runtime.evaluate", {"expression": self.source, "returnByValue": False})
            log("injected", self.target.get("id"), self.target.get("url"))
            while self.alive:
                try:
                    msg = self.ws.recv()
                except socket.timeout:
                    continue
                if msg is None:
                    break
        except Exception as e:
            log("session error", self.target.get("id"), str(e))
        finally:
            self.alive = False
            if self.ws:
                self.ws.close()

    def call(self, method, params):
        self._id = getattr(self, "_id", 0) + 1
        mid = self._id
        self.ws.send(json.dumps({"id": mid, "method": method, "params": params}))
        deadline = time.time() + 15
        while time.time() < deadline:
            try:
                msg = self.ws.recv()
            except socket.timeout:
                continue
            if msg is None:
                raise ConnectionError("closed")
            try:
                obj = json.loads(msg)
            except ValueError:
                continue
            if obj.get("id") == mid:
                if "error" in obj:
                    raise RuntimeError(str(obj["error"]))
                return obj.get("result", {})
        raise TimeoutError(method)

    def stop(self):
        self.alive = False
        if self.ws:
            self.ws.close()


_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def list_targets(port):
    url = f"http://127.0.0.1:{port}/json/list"
    with _OPENER.open(url, timeout=2) as r:
        return json.loads(r.read().decode("utf-8"))


def main():
    if len(sys.argv) < 3:
        print("usage: capy-zh-injector.py <port> <capy-zh.js>", file=sys.stderr)
        return 2
    port = int(sys.argv[1])
    source = open(sys.argv[2], encoding="utf-8").read()
    sessions = {}
    connected_once = False
    last_ok = time.time()
    started = time.time()
    while True:
        try:
            targets = list_targets(port)
            connected_once = True
            last_ok = time.time()
        except Exception:
            targets = None
            if connected_once and time.time() - last_ok > 20:
                log("cdp endpoint gone, exiting")
                break
            if not connected_once and time.time() - started > 90:
                log("cdp endpoint never appeared, exiting")
                break
            time.sleep(1.0)
            continue
        if targets is not None:
            live_ids = set()
            for t in targets:
                if t.get("type") != "page":
                    continue
                url = t.get("url") or ""
                if not (url.startswith("capy://") or url.startswith("http://localhost")):
                    continue
                tid = t.get("id")
                live_ids.add(tid)
                sess = sessions.get(tid)
                if sess is None or not sess.alive:
                    if sess is not None:
                        sess.stop()
                    sess = TargetSession(t, source)
                    sessions[tid] = sess
                    sess.start()
            for tid in list(sessions.keys()):
                if tid not in live_ids:
                    sessions.pop(tid).stop()
        time.sleep(1.0)
    for sess in sessions.values():
        sess.stop()
    return 0


if __name__ == "__main__":
    sys.exit(main())
