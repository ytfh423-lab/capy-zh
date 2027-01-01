#!/bin/bash
# Capy 中文汉化启动器：以调试端口启动原版 Capy，并由注入守护进程把中文翻译层注入界面。
# 不修改 /Applications/Capy.app 内任何文件。
set -u

PATCH_DIR="$(cd "$(dirname "$0")" && pwd)"
APP="/Applications/Capy.app"
BIN="$APP/Contents/MacOS/Capy"
PY="/usr/bin/python3"

if [ ! -x "$BIN" ]; then
  osascript -e 'display dialog "找不到 /Applications/Capy.app。\n\n请先安装 Capy 桌面客户端。" buttons {"好"} default button 1 with title "Capy 中文" with icon stop' >/dev/null 2>&1
  exit 1
fi

if pgrep -f "$BIN" >/dev/null 2>&1; then
  osascript -e 'display dialog "Capy 已经在运行。\n\n请先从菜单栏 Capy → 退出 Capy（⌘Q），然后再打开「Capy 中文」。" buttons {"好"} default button 1 with title "Capy 中文" with icon note' >/dev/null 2>&1
  exit 0
fi

PORT="$("$PY" - <<'PY'
import socket
s = socket.socket()
s.bind(("127.0.0.1", 0))
print(s.getsockname()[1])
s.close()
PY
)"

if [ -z "$PORT" ]; then
  osascript -e 'display dialog "无法分配本地端口，请重试。" buttons {"好"} default button 1 with title "Capy 中文" with icon stop' >/dev/null 2>&1
  exit 1
fi

nohup "$PY" "$PATCH_DIR/capy-zh-injector.py" "$PORT" "$PATCH_DIR/capy-zh.js" >/dev/null 2>&1 &
open -a "$APP" --args --remote-debugging-port="$PORT"
exit 0
