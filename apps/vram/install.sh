#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Installs PS5 Memory Manager as a desktop app, from a clone or the extracted release tarball:
#
#   ./install.sh                         # install or update
#   ./install.sh --no-desktop-shortcut   # app menu entry only, no icon on the Desktop
#   ./install.sh --uninstall             # remove the app; keeps its settings and records of the split
#   ./install.sh --uninstall --purge     # also remove its settings, records of the split and memory records
#
# Run it as your own user; nothing here needs root. The app reads the memory figures without root; it reads or
# writes the PS5 loader's vram.txt and cmdline.txt only when you ask, through a password prompt (pkexec) and the
# system python3, with a dated backup of each file beside it. A swap layout is written the same way, through a
# password prompt, and stays when the app is removed.
#  * ~/.local/share/ps5-memory-manager/app: the app, with the ps5_core it was tested with (bundled in the
#    release; taken from the suite checkout when run from there).
#  * ~/.local/share/ps5-bazzite-suite/venv, the PS5 Bazzite Suite's shared venv with PyQt6 (the wheels bundle
#    Qt; nothing is layered). It is removed with the last suite app that uses it.
#  * ~/.local/share/ps5-memory-manager/backups: the split before and after each change, and reads of the loader's files.
#  * ~/.local/bin/ps5-memory-manager to start it from a terminal, plus an app menu entry and a Desktop icon.
#  * ~/.config/systemd/user/ps5-memory-watch.service: the service that records the sessions, written by the app
#    when recording is turned on. An update restarts it with the new version; --uninstall removes it, since it
#    starts the app's own files. The guard's files in /etc stay, as the swap layout's do.
#  * ~/.config/autostart/ps5-memory-manager-resume.desktop: opens the window after the next login while a
#    learning step waits for a restart. The app removes it after the restart; --uninstall removes it too.
set -euo pipefail

APP_ID="ps5-memory-manager"
APP_NAME="PS5 Memory Manager"
DATA_DIR="${XDG_DATA_HOME:-$HOME/.local/share}"
CONFIG_DIR="${XDG_CONFIG_HOME:-$HOME/.config}"
APP_DIR="$DATA_DIR/$APP_ID/app"
SUITE_DIR="$DATA_DIR/ps5-bazzite-suite"
VENV="$SUITE_DIR/venv"                       # shared by the suite's apps
VENV_USERS="$SUITE_DIR/venv-users"           # one file per app that uses it
LAUNCHER="$HOME/.local/bin/$APP_ID"
MENU_ENTRY="$DATA_DIR/applications/$APP_ID.desktop"
DESKTOP_DIR=$(xdg-user-dir DESKTOP 2>/dev/null || echo "$HOME/Desktop")
DESKTOP_ICON="$DESKTOP_DIR/$APP_ID.desktop"
WATCH_UNIT="ps5-memory-watch.service"
WATCH_FILE="$CONFIG_DIR/systemd/user/$WATCH_UNIT"
RESUME_ENTRY="$CONFIG_DIR/autostart/$APP_ID-resume.desktop"

SRC=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)
# ps5_core: bundled next to vram_manager in a release; in the suite checkout it lives in core/.
if [ -d "$SRC/ps5_core" ]; then CORE_SRC="$SRC/ps5_core"; else CORE_SRC="$SRC/../../core/ps5_core"; fi

info() { printf '\033[1;35m==>\033[0m %s\n' "$1"; }
die()  { printf '\033[1;31mERROR:\033[0m %s\n' "$1" >&2; exit 1; }

usage() { sed -n '3,8p' "$0" | sed 's/^# \{0,1\}//'; }

DESKTOP_SHORTCUT=true
UNINSTALL=false
PURGE=false
for arg in "$@"; do
    case "$arg" in
        --no-desktop-shortcut) DESKTOP_SHORTCUT=false ;;
        --uninstall) UNINSTALL=true ;;
        --purge) PURGE=true ;;
        -h|--help) usage; exit 0 ;;
        *) usage >&2; die "Unknown option: $arg" ;;
    esac
done
$PURGE && ! $UNINSTALL && die "--purge only goes with --uninstall."

[ "$(id -u)" -ne 0 ] || die "Run this as your own user, not with sudo: the app, the venv and the launcher belong in your home folder."

# Whether anything the uninstall removes is on this computer (paths and globs): without, it removes nothing, asks
# for no password and says the app is not installed.
installed_here() {
    local path
    for path in "$@"; do
        compgen -G "$path" >/dev/null && return 0
    done
    return 1
}

if $UNINSTALL; then
    found=false
    installed_here "$LAUNCHER" "$MENU_ENTRY" "$DESKTOP_ICON" "${DATA_DIR:?}/$APP_ID/app" "$VENV_USERS/$APP_ID" \
        "$WATCH_FILE" "$RESUME_ENTRY" && found=true
    $PURGE && installed_here "${CONFIG_DIR:?}/$APP_ID" "${DATA_DIR:?}/$APP_ID/backups" "${DATA_DIR:?}/$APP_ID/"*.json* \
        "${DATA_DIR:?}/$APP_ID/close-for-games.log" && found=true
    if ! $found; then
        info "$APP_NAME is not installed: nothing to remove."
        exit 0
    fi
    if [ -f "$WATCH_FILE" ]; then
        info "Stopping and removing the sessions service $WATCH_UNIT"
        systemctl --user disable --now "$WATCH_UNIT" >/dev/null 2>&1 || true
        rm -f "$WATCH_FILE"
        systemctl --user daemon-reload >/dev/null 2>&1 || true
    fi
    info "Removing the launcher, the menu entry and the app"
    rm -f "$LAUNCHER" "$MENU_ENTRY" "$DESKTOP_ICON" "$RESUME_ENTRY"
    command -v update-desktop-database >/dev/null 2>&1 && update-desktop-database -q "$DATA_DIR/applications" || true
    rm -rf "${DATA_DIR:?}/$APP_ID/app"
    rm -f "$VENV_USERS/$APP_ID"
    rmdir "$VENV_USERS" 2>/dev/null || true
    if [ -d "$VENV_USERS" ]; then
        info "Keeping the suite venv: other suite apps still use it"
    else
        info "Removing the suite venv"
        rm -rf "$VENV"
    fi
    if $PURGE; then
        info "Removing the settings, the records of the split and the memory records"
        rm -rf "${CONFIG_DIR:?}/$APP_ID" "${DATA_DIR:?}/$APP_ID/backups"
        rm -f "${DATA_DIR:?}/$APP_ID/"{sessions.jsonl,sessions-open.json,history.jsonl,programs.json,learn.json,review.json} \
            "${DATA_DIR:?}/$APP_ID/"{close-for-games.json,close-for-games.log}
    fi
    rmdir "${DATA_DIR:?}/$APP_ID" 2>/dev/null || true     # gone unless backups or records are kept
    info "$APP_NAME is uninstalled."
    exit 0
fi

# --- Checks ------------------------------------------------------------------------------------
[ "$(uname -s)" = Linux ] || die "This app runs on Linux (Bazzite) only."
for f in requirements.txt VERSION vram_manager/__main__.py "images/$APP_ID.webp" "images/$APP_ID-128.png"; do
    [ -f "$SRC/$f" ] || die "$f is missing: run install.sh from a clone or the extracted release folder."
done
[ -f "$CORE_SRC/__init__.py" ] || die "ps5_core is missing: run install.sh from a clone or the extracted release folder."
CORE_SRC=$(cd "$CORE_SRC" && pwd -P)
VERSION=$(tr -d '[:space:]' <"$SRC/VERSION")
command -v python3 >/dev/null 2>&1 || die "python3 is not installed."
python3 -c 'import sys; sys.exit(sys.version_info < (3, 10))' || die "Python 3.10 or newer is needed."
python3 -c 'import venv, ensurepip' 2>/dev/null || die "python3 has no venv/ensurepip module."
command -v pkexec >/dev/null 2>&1 || info "Note: pkexec is not installed. Writing vram.txt and cmdline.txt needs it."

info "Installing $APP_NAME $VERSION"

# --- 1. The app and its ps5_core --------------------------------------------------------------
info "Copying the app to $APP_DIR"
rm -rf "$APP_DIR"
mkdir -p "$APP_DIR"
(cd "$SRC" && tar --exclude='./.git' --exclude='./.idea' --exclude='./tests' --exclude='__pycache__' -cf - .) |
    tar -xf - -C "$APP_DIR"
if [ "$CORE_SRC" != "$SRC/ps5_core" ]; then         # from the checkout: bundle core like a release
    mkdir -p "$APP_DIR/ps5_core"
    (cd "$CORE_SRC" && tar --exclude='__pycache__' -cf - .) | tar -xf - -C "$APP_DIR/ps5_core"
fi

# --- 2. Shared suite venv with PyQt6 ------------------------------------------------------------
# A venv made by an older Python has no site-packages for the one that runs it now (a Bazzite update moves
# /usr/bin/python3 to the next version, and the venv's python links to it): make it again.
VENV_FITS='import os, sysconfig; raise SystemExit(not os.path.isdir(sysconfig.get_path("purelib")))'
if [ ! -x "$VENV/bin/python" ] || ! "$VENV/bin/python" -c "$VENV_FITS" 2>/dev/null; then
    info "Creating the suite venv in $VENV"
    rm -rf "$VENV"
    mkdir -p "$SUITE_DIR"
    python3 -m venv "$VENV"
fi
mkdir -p "$VENV_USERS"
touch "$VENV_USERS/$APP_ID"
info "Installing PyQt6 into the venv (downloads ~100 MB the first time)"
"$VENV/bin/python" -m pip install -q --disable-pip-version-check --upgrade pip
"$VENV/bin/python" -m pip install -q --disable-pip-version-check --upgrade -r "$APP_DIR/requirements.txt"
"$VENV/bin/python" -c 'import PyQt6.QtWidgets' || die "PyQt6 does not load from the venv."

# --- 3. Launcher, menu entry, Desktop icon ------------------------------------------------------
info "Creating the launcher $LAUNCHER"
mkdir -p "$(dirname "$LAUNCHER")"
cat >"$LAUNCHER" <<EOF
#!/usr/bin/env bash
# $APP_NAME launcher, written by install.sh. Starts from the app folder, so python -m never picks up a
# vram_manager folder from the current directory, and imports the ps5_core bundled there.
cd "$APP_DIR" || { echo "$APP_NAME is not installed in $APP_DIR; run install.sh again." >&2; exit 1; }
exec "$VENV/bin/python" -m vram_manager "\$@"
EOF
chmod 755 "$LAUNCHER"

DESKTOP_FILE_CONTENT="[Desktop Entry]
Type=Application
Version=1.0
Name=$APP_NAME
GenericName=PS5 memory manager
Comment=The GTT limit and the swap layout of the PS5, with the VRAM split it runs
Exec=$LAUNCHER
Icon=$APP_DIR/images/$APP_ID-128.png
Terminal=false
Categories=System;
Keywords=PlayStation 5;Bazzite;VRAM;GTT;memory;swap;
StartupNotify=true
StartupWMClass=$APP_ID"

info "Adding the app menu entry"
mkdir -p "$(dirname "$MENU_ENTRY")"
printf '%s\n' "$DESKTOP_FILE_CONTENT" >"$MENU_ENTRY"
chmod 644 "$MENU_ENTRY"
command -v update-desktop-database >/dev/null 2>&1 && update-desktop-database -q "$DATA_DIR/applications" || true

if $DESKTOP_SHORTCUT && [ -d "$DESKTOP_DIR" ]; then
    info "Adding the Desktop icon"
    printf '%s\n' "$DESKTOP_FILE_CONTENT" >"$DESKTOP_ICON"
    # KDE and GNOME only start Desktop launchers that are executable (GNOME also wants them trusted).
    chmod 755 "$DESKTOP_ICON"
    command -v gio >/dev/null 2>&1 && gio set "$DESKTOP_ICON" metadata::trusted true 2>/dev/null || true
elif ! $DESKTOP_SHORTCUT; then
    rm -f "$DESKTOP_ICON"
fi

if [ -f "$WATCH_FILE" ]; then
    info "Restarting the sessions service $WATCH_UNIT with the new version"
    systemctl --user daemon-reload >/dev/null 2>&1 || true
    systemctl --user try-restart "$WATCH_UNIT" >/dev/null 2>&1 || true
fi

info "Done. Start \"$APP_NAME\" from the app menu$($DESKTOP_SHORTCUT && echo ' or the Desktop'), or run: $APP_ID"
case ":$PATH:" in *":$HOME/.local/bin:"*) ;; *) info "Note: ~/.local/bin is not on your PATH, so the terminal command needs the full path: $LAUNCHER" ;; esac
