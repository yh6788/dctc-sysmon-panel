#!/bin/bash
# Install DCTC sysmon panel to ~/.config/sysmon-panel
set -euo pipefail

REPO_DIR="$(cd "$(dirname "$0")" && pwd)"
TARGET="${SYSMON_INSTALL_DIR:-$HOME/.config/sysmon-panel}"
AUTOSTART="$HOME/.config/autostart"
APPS="$HOME/.local/share/applications"

echo "安装目录: $TARGET"

mkdir -p "$TARGET" "$AUTOSTART" "$APPS"

for f in sysmon.py settings.py config.py init_config.py start.sh; do
    cp "$REPO_DIR/$f" "$TARGET/"
    chmod +x "$TARGET/$f" 2>/dev/null || true
done
chmod +x "$TARGET/start.sh"

if [[ ! -f "$TARGET/config.json" ]]; then
    cp "$REPO_DIR/config.json.example" "$TARGET/config.json"
    echo "已创建默认配置: $TARGET/config.json"
else
    echo "保留已有配置: $TARGET/config.json"
fi

sed "s|@INSTALL_DIR@|$TARGET|g" "$REPO_DIR/desktop/sysmon-panel.desktop" \
    > "$AUTOSTART/sysmon-panel.desktop"
sed "s|@INSTALL_DIR@|$TARGET|g" "$REPO_DIR/desktop/sysmon-settings.desktop" \
    > "$APPS/sysmon-settings.desktop"

if command -v update-desktop-database >/dev/null 2>&1; then
    update-desktop-database "$APPS" 2>/dev/null || true
fi

export DISPLAY="${DISPLAY:-:0}"
bash "$TARGET/start.sh"

echo ""
echo "安装完成。"
echo "  面板: $TARGET/start.sh"
echo "  设置: python3 $TARGET/settings.py"
echo "  菜单: 搜索「DCTC系统监控设置」"
