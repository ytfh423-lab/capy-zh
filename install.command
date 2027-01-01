#!/bin/bash
# Capy 中文汉化 · 安装脚本（双击运行）
# 把补丁文件安装到 ~/Applications/Capy中文汉化/，并生成启动器 ~/Applications/Capy 中文.app
# 不会修改 /Applications/Capy.app。
set -euo pipefail

SRC_DIR="$(cd "$(dirname "$0")" && pwd)"
TARGET_DIR="$HOME/Applications/Capy中文汉化"
LAUNCHER="$HOME/Applications/Capy 中文.app"
ORIG_APP="/Applications/Capy.app"

if [ ! -d "$ORIG_APP" ]; then
  echo "找不到 $ORIG_APP，请先安装 Capy 桌面客户端。"
  exit 1
fi

mkdir -p "$HOME/Applications" "$TARGET_DIR/src"
cp "$SRC_DIR/capy-zh.js" "$TARGET_DIR/capy-zh.js"
cp "$SRC_DIR/capy-zh-injector.py" "$TARGET_DIR/capy-zh-injector.py"
cp "$SRC_DIR/launch.sh" "$TARGET_DIR/launch.sh"
cp "$SRC_DIR/src/dict.json" "$TARGET_DIR/src/dict.json"
cp "$SRC_DIR/src/engine.template.js" "$TARGET_DIR/src/engine.template.js"
cp "$SRC_DIR/src/build.py" "$TARGET_DIR/src/build.py"
chmod +x "$TARGET_DIR/launch.sh" "$TARGET_DIR/capy-zh-injector.py" "$TARGET_DIR/src/build.py"

# 生成 AppleScript 启动器
rm -rf "$LAUNCHER"
TMP_SCRIPT="$(mktemp -t capyzh).applescript"
cat > "$TMP_SCRIPT" <<APPLESCRIPT
on run
	do shell script "nohup " & quoted form of "$TARGET_DIR/launch.sh" & " >/dev/null 2>&1 &"
end run
APPLESCRIPT
osacompile -o "$LAUNCHER" "$TMP_SCRIPT"
rm -f "$TMP_SCRIPT"

# 图标与显示名
if [ -f "$ORIG_APP/Contents/Resources/icon.icns" ]; then
  cp "$ORIG_APP/Contents/Resources/icon.icns" "$LAUNCHER/Contents/Resources/applet.icns"
fi
PLIST="$LAUNCHER/Contents/Info.plist"
/usr/libexec/PlistBuddy -c "Set :CFBundleDisplayName Capy 中文" "$PLIST" 2>/dev/null || /usr/libexec/PlistBuddy -c "Add :CFBundleDisplayName string Capy 中文" "$PLIST"
/usr/libexec/PlistBuddy -c "Set :CFBundleName Capy 中文" "$PLIST" 2>/dev/null || /usr/libexec/PlistBuddy -c "Add :CFBundleName string Capy 中文" "$PLIST"
/usr/libexec/PlistBuddy -c "Set :CFBundleIdentifier ai.capy.desktop.zh.launcher" "$PLIST" 2>/dev/null || /usr/libexec/PlistBuddy -c "Add :CFBundleIdentifier string ai.capy.desktop.zh.launcher" "$PLIST"
/usr/libexec/PlistBuddy -c "Set :CFBundleIconFile applet" "$PLIST" 2>/dev/null || true
touch "$LAUNCHER"
codesign --force --deep --sign - "$LAUNCHER" >/dev/null 2>&1 || true

echo "✅ 安装完成"
echo
echo "  补丁目录：$TARGET_DIR"
echo "  启动器：  $LAUNCHER"
echo
echo "使用方法："
echo "  1. 先退出正在运行的 Capy（菜单栏 Capy → 退出 Capy，或按 ⌘Q）"
echo "  2. 在「访达 → 应用程序」或聚焦搜索中打开「Capy 中文」"
echo "  3. 之后所有界面文字都会显示为中文"
echo
echo "说明：原版 /Applications/Capy.app 未被修改，仍可正常打开（英文界面）。"
echo "如果开启了 Capy 的「登录时启动」，建议在 Capy 设置里关闭，改把「Capy 中文」加入系统设置的登录项。"
