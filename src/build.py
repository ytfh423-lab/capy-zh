#!/usr/bin/env python3
"""根据 src/dict.json + src/engine.template.js 重新生成 capy-zh.js。

用法（在 capy-zh/ 目录下）：
    python3 src/build.py
修改翻译：直接编辑 src/dict.json（键为英文原文，值为中文译文），然后重新运行本脚本。
"""
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "src")


def norm(s):
    return re.sub(
        r"\s+",
        " ",
        s.replace("\u00a0", " ")
        .replace("\u2018", "'")
        .replace("\u2019", "'")
        .replace("\u201c", '"')
        .replace("\u201d", '"'),
    ).strip()


def main():
    engine = open(os.path.join(SRC, "engine.template.js"), encoding="utf-8").read()
    raw = json.load(open(os.path.join(SRC, "dict.json"), encoding="utf-8"))
    d = {}
    for k, v in raw.items():
        nk = norm(k)
        if nk and nk not in d:
            d[nk] = v
    out = engine.replace("/*__DICT__*/ {}", json.dumps(d, ensure_ascii=False, separators=(",", ":")))
    dest = os.path.join(ROOT, "capy-zh.js")
    with open(dest, "w", encoding="utf-8") as f:
        f.write(out)
    print(f"built {dest}: {len(out)} bytes, {len(d)} entries")


if __name__ == "__main__":
    main()
