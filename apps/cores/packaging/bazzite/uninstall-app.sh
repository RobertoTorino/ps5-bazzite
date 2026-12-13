#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later

# Removes everything packaging/bazzite/install-app.sh set up for the current user, and the autostart entry of
# the versions with the core unlock (it would start the removed launcher). Does not touch your test results in
# ~/.local/share/ps5-cores.
set -euo pipefail

DATA_HOME="${XDG_DATA_HOME:-$HOME/.local/share}"
BIN_HOME="${XDG_BIN_HOME:-$HOME/.local/bin}"
APP_DIR="$DATA_HOME/ps5-cores-threads"
LAUNCHER="$BIN_HOME/ps5-cores-threads"
DESKTOP_FILE="$DATA_HOME/applications/ps5-cores.desktop"
ICON_FILE="$DATA_HOME/icons/hicolor/128x128/apps/ps5-cores.png"

rm -rf "$APP_DIR"
rm -f "$LAUNCHER" "$DESKTOP_FILE" "$ICON_FILE"
# The app under its name before (PS5 Core Unlock, ps5-cores-bisect-gui), with the 512 px icon of before.
rm -rf "$DATA_HOME/ps5-cores-bisect-gui"
rm -f "$BIN_HOME/ps5-cores-bisect-gui" "$DATA_HOME/applications/ps5-cores-bisect.desktop" \
  "$DATA_HOME/icons/hicolor/128x128/apps/ps5-cores-bisect.png" "$DATA_HOME/icons/hicolor/512x512/apps/ps5-cores-bisect.png"
rm -f "${XDG_CONFIG_HOME:-$HOME/.config}/autostart/ps5-core-unlock-resume.desktop"

command -v update-desktop-database >/dev/null 2>&1 && update-desktop-database "$DATA_HOME/applications" >/dev/null 2>&1 || true
command -v gtk-update-icon-cache >/dev/null 2>&1 && gtk-update-icon-cache -f -t "$DATA_HOME/icons/hicolor" >/dev/null 2>&1 || true

echo "Removed the app, venv, launcher, menu entry and icon of PS5 Cores and Threads."
echo "Your results in $DATA_HOME/ps5-cores stay."
