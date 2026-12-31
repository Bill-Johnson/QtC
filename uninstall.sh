#!/usr/bin/env bash
# QtC — Uninstall Script

INSTALL_DIR="$HOME/.local/share/qtc"
BIN_DIR="$HOME/.local/bin"
DESKTOP_DIR="$HOME/.local/share/applications"
ICON_DIR="$HOME/.local/share/icons/hicolor/scalable/apps"

echo "============================================"
echo "  QtC BBS Client — Uninstaller"
echo "============================================"
echo ""

read -p "Remove QtC? Your config.json will be preserved. (y/N) " confirm
if [[ "$confirm" != "y" && "$confirm" != "Y" ]]; then
    echo "Cancelled."
    exit 0
fi

# Save config and database before removal. umask 077: the backups hold
# the Telnet password and all mail, so only this user may read them.
umask 077
if [ -f "$INSTALL_DIR/config.json" ]; then
    cp "$INSTALL_DIR/config.json" "$HOME/qtc_config_backup.json"
    echo "→ Config saved to ~/qtc_config_backup.json"
fi
if [ -f "$INSTALL_DIR/data/messages.db" ]; then
    cp "$INSTALL_DIR/data/messages.db" "$HOME/qtc_messages_backup.db"
    echo "→ Database saved to ~/qtc_messages_backup.db"
fi
# Files downloaded from BBSes. If they can't be moved, stop: the next
# step deletes the folder they are in.
DL_BACKUP="$HOME/qtc_downloads_backup"
[ -e "$DL_BACKUP" ] && DL_BACKUP="$DL_BACKUP-$(date +%Y%m%d-%H%M%S)"
if [ -n "$(ls -A "$INSTALL_DIR/downloads" 2>/dev/null)" ]; then
    mv "$INSTALL_DIR/downloads" "$DL_BACKUP" || {
        echo "Could not save your downloads folder. Nothing was removed."; exit 1; }
    chmod 700 "$DL_BACKUP"
    echo "→ Downloads saved to $DL_BACKUP"
fi

[ -d "$INSTALL_DIR" ]         && rm -rf "$INSTALL_DIR"         && echo "→ Removed $INSTALL_DIR"
[ -f "$BIN_DIR/qtc" ]         && rm -f  "$BIN_DIR/qtc"         && echo "→ Removed $BIN_DIR/qtc"
[ -f "$DESKTOP_DIR/qtc.desktop" ] && rm -f "$DESKTOP_DIR/qtc.desktop" && echo "→ Removed desktop entry"
[ -f "$ICON_DIR/qtc.svg" ]    && rm -f  "$ICON_DIR/qtc.svg"    && echo "→ Removed icon"

if command -v update-desktop-database &>/dev/null; then
    update-desktop-database "$DESKTOP_DIR" 2>/dev/null || true
fi

echo ""
echo "QtC removed."
echo "  Config backup:   ~/qtc_config_backup.json"
echo "  Database backup: ~/qtc_messages_backup.db  (inbox, address book, sent)"
echo ""
