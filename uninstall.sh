#!/bin/bash

# Piggy Timer Uninstaller Script
# Removes all installed files and cleans up

APP_NAME="piggy-timer"
INSTALL_DIR="$HOME/.local/bin"
DESKTOP_DIR="$HOME/.local/share/applications"
ICON_DIR="$HOME/.local/share/icons/hicolor/256x256/apps"

echo "🗑️  Uninstalling Piggy Timer..."

# Remove files
files_removed=0

if [ -f "$INSTALL_DIR/$APP_NAME" ]; then
    rm "$INSTALL_DIR/$APP_NAME"
    echo "✅ Removed: $INSTALL_DIR/$APP_NAME"
    ((files_removed++))
fi

if [ -f "$DESKTOP_DIR/$APP_NAME.desktop" ]; then
    rm "$DESKTOP_DIR/$APP_NAME.desktop"
    echo "✅ Removed: $DESKTOP_DIR/$APP_NAME.desktop"
    ((files_removed++))
fi

if [ -f "$ICON_DIR/$APP_NAME.svg" ]; then
    rm "$ICON_DIR/$APP_NAME.svg"
    echo "✅ Removed: $ICON_DIR/$APP_NAME.svg"
    ((files_removed++))
fi

# Update desktop database
if command -v update-desktop-database >/dev/null 2>&1; then
    echo "🔄 Updating desktop database..."
    update-desktop-database "$DESKTOP_DIR"
fi

# Update icon cache
if command -v gtk-update-icon-cache >/dev/null 2>&1; then
    echo "🔄 Updating icon cache..."
    gtk-update-icon-cache -f -t "$HOME/.local/share/icons/hicolor" 2>/dev/null || true
fi

if [ $files_removed -eq 0 ]; then
    echo "❓ No Piggy Timer files found to remove."
else
    echo "✅ Uninstallation complete! Removed $files_removed files."
    echo ""
    echo "📝 Note: User data (task lists) in ~/.config or ~/.local/share are preserved."
    echo "   To remove all data, also delete:"
    echo "   • ~/.config/piggy_timer_*"
    echo "   • ~/.local/share/piggy_timer_*"
fi
