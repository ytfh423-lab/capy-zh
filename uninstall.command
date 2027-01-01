#!/bin/bash
# Capy 中文汉化 · 卸载脚本（双击运行）
# 只删除汉化补丁与启动器，不影响原版 /Applications/Capy.app。
set -euo pipefail

TARGET_DIR="$HOME/Applications/Capy中文汉化"
LAUNCHER="$HOME/Applications/Capy 中文.app"

pkill -f "capy-zh-injector.py" 2>/dev/null || true
rm -rf "$TARGET_DIR" "$LAUNCHER"
echo "✅ 已卸载 Capy 中文汉化（原版 /Applications/Capy.app 未受影响）。"
