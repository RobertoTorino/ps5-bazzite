#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later

# Removes everything packaging/bazzite/install-app.sh set up for the current user, and the autostart entry of
# the versions with the CU test (it would start the removed launcher). Does not touch the results those versions
# left in ~/.local/share/ps5-cu-bisect: install.sh --uninstall --purge removes them.
set -euo pipefail

DATA_HOME="${XDG_DATA_HOME:-$HOME/.local/share}"
BIN_HOME="${XDG_BIN_HOME:-$HOME/.local/bin}"
APP_DIR="$DATA_HOME/ps5-compute-units"
LAUNCHER="$BIN_HOME/ps5-compute-units"
DESKTOP_FILE="$DATA_HOME/applications/ps5-compute-units.desktop"
DESKTOP_DIR=$(xdg-user-dir DESKTOP 2>/dev/null || echo "$HOME/Desktop")
ICON_FILE="$DATA_HOME/icons/hicolor/128x128/apps/ps5-compute-units.png"

rm -rf "$APP_DIR"
rm -f "$LAUNCHER" "$DESKTOP_FILE" "$ICON_FILE" "$DESKTOP_DIR/ps5-compute-units.desktop"
# The app under its name before (PS5 CU Unlock, ps5-bisect-gui), with the 512 px icon of before.
rm -rf "$DATA_HOME/ps5-bisect-gui"
rm -f "$BIN_HOME/ps5-bisect-gui" "$DATA_HOME/applications/ps5-cu-bisect.desktop" "$DESKTOP_DIR/ps5-cu-bisect.desktop" \
  "$DATA_HOME/icons/hicolor/128x128/apps/ps5-cu-bisect.png" "$DATA_HOME/icons/hicolor/512x512/apps/ps5-cu-bisect.png"
rm -f "${XDG_CONFIG_HOME:-$HOME/.config}/autostart/ps5-cu-tools-resume.desktop"

command -v update-desktop-database >/dev/null 2>&1 && update-desktop-database "$DATA_HOME/applications" >/dev/null 2>&1 || true
command -v gtk-update-icon-cache >/dev/null 2>&1 && gtk-update-icon-cache -f -t "$DATA_HOME/icons/hicolor" >/dev/null 2>&1 || true

echo "Removed PS5 Compute Units with its app, venv, launcher, menu entry, icon and Desktop icon."
