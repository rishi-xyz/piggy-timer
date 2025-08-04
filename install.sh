#!/bin/bash

# Piggy Timer Installation Script for Arch Linux
# This script will install the Piggy Timer as a proper desktop application

set -e

APP_NAME="piggy-timer"
APP_DISPLAY_NAME="Piggy Timer"
SCRIPT_NAME="pig_timer.py"
INSTALL_DIR="$HOME/.local/bin"
DESKTOP_DIR="$HOME/.local/share/applications"
ICON_DIR="$HOME/.local/share/icons/hicolor/256x256/apps"

echo "🐷 Installing Piggy Timer as a desktop application..."

# Create directories if they don't exist
mkdir -p "$INSTALL_DIR"
mkdir -p "$DESKTOP_DIR"
mkdir -p "$ICON_DIR"

# Check if the Python script exists in current directory
if [ ! -f "$SCRIPT_NAME" ]; then
    echo "❌ Error: $SCRIPT_NAME not found in current directory!"
    echo "Please run this installer from the directory containing your Piggy Timer script."
    exit 1
fi

# Copy the script to the bin directory
echo "📁 Installing script to $INSTALL_DIR/$APP_NAME..."
cp "$SCRIPT_NAME" "$INSTALL_DIR/$APP_NAME"
chmod +x "$INSTALL_DIR/$APP_NAME"

# Create a simple icon (emoji-based SVG)
echo "🎨 Creating application icon..."
cat > "$ICON_DIR/$APP_NAME.svg" << 'EOF'
<?xml version="1.0" encoding="UTF-8"?>
<svg width="256" height="256" viewBox="0 0 256 256" xmlns="http://www.w3.org/2000/svg">
  <rect width="256" height="256" fill="#FFE4E1" rx="32"/>
  <circle cx="128" cy="128" r="80" fill="#FFB6C1"/>
  <text x="128" y="160" font-family="Noto Color Emoji, Apple Color Emoji, Segoe UI Emoji" 
        font-size="120" text-anchor="middle" dominant-baseline="middle">🐷</text>
  <text x="128" y="220" font-family="Arial, sans-serif" font-size="24" font-weight="bold" 
        text-anchor="middle" fill="#8B4513">TIMER</text>
</svg>
EOF

# Create desktop entry file
echo "🖥️ Creating desktop entry..."
cat > "$DESKTOP_DIR/$APP_NAME.desktop" << EOF
[Desktop Entry]
Version=1.0
Type=Application
Name=$APP_DISPLAY_NAME
Comment=Multi-task looping timer with reminders
GenericName=Productivity Timer
Exec=$INSTALL_DIR/$APP_NAME
Icon=$APP_NAME
Terminal=false
StartupNotify=true
Categories=Utility;Office;ProjectManagement;GTD;
Keywords=timer;productivity;pomodoro;tasks;reminder;piggy;
StartupWMClass=piggy-timer
EOF

# Make desktop entry executable
chmod +x "$DESKTOP_DIR/$APP_NAME.desktop"

# Update desktop database
if command -v update-desktop-database >/dev/null 2>&1; then
    echo "🔄 Updating desktop database..."
    update-desktop-database "$DESKTOP_DIR"
fi

# Update icon cache if gtk-update-icon-cache is available
if command -v gtk-update-icon-cache >/dev/null 2>&1; then
    echo "🔄 Updating icon cache..."
    gtk-update-icon-cache -f -t "$HOME/.local/share/icons/hicolor" 2>/dev/null || true
fi

# Check if ~/.local/bin is in PATH
if [[ ":$PATH:" != *":$HOME/.local/bin:"* ]]; then
    echo "⚠️  Warning: $HOME/.local/bin is not in your PATH"
    echo "   Add this line to your ~/.bashrc or ~/.zshrc:"
    echo "   export PATH=\"\$HOME/.local/bin:\$PATH\""
    echo ""
    echo "   Then restart your terminal or run: source ~/.bashrc"
    echo ""
fi

echo "✅ Installation complete!"
echo ""
echo "📍 Files installed:"
echo "   • Script: $INSTALL_DIR/$APP_NAME"
echo "   • Desktop entry: $DESKTOP_DIR/$APP_NAME.desktop"
echo "   • Icon: $ICON_DIR/$APP_NAME.svg"
echo ""
echo "🚀 You can now:"
echo "   • Launch from app launcher by searching 'Piggy Timer'"
echo "   • Run from terminal: $APP_NAME"
echo "   • Pin to dock/taskbar"
echo ""
echo "🗑️  To uninstall, run: rm '$INSTALL_DIR/$APP_NAME' '$DESKTOP_DIR/$APP_NAME.desktop' '$ICON_DIR/$APP_NAME.svg'"
