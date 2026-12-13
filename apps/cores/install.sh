#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Installs PS5 Cores and Threads as a desktop app. It is one window that shows the CPU's cores and tests them.
# Run it from a clone or the extracted release tarball.
#
#   ./install.sh                         # install or update the app
#   ./install.sh --no-desktop-shortcut   # app menu entry only, no icon on the Desktop
#   ./install.sh --uninstall             # remove the app; keeps results, settings and logs
#   ./install.sh --uninstall --purge     # also remove results, settings and logs
#
# Run it as your own user, not with sudo: only the copy to /opt asks for the sudo password.
#  * /opt/ps5-cores-v<version>, root-owned (so the script that uses sudo cannot be
#    changed by a normal user), with /opt/ps5-cores pointing at it; older versions go.
#  * ~/.local/share/ps5-cores-app/venv with PyQt6 (the wheels bundle Qt; nothing is layered).
#  * ~/.local/bin/ps5-cores-threads to start it from a terminal, plus an app menu entry and a Desktop icon.
#    The separate unlock window of before (ps5-cores-unlock-gui) is removed.
set -euo pipefail

APP_ID="ps5-cores"
APP_NAME="PS5 Cores and Threads"
OPT_DIR="${PS5_OPT_DIR:-/opt}"            # override only for testing
DATA_DIR="${XDG_DATA_HOME:-$HOME/.local/share}"
CONFIG_DIR="${XDG_CONFIG_HOME:-$HOME/.config}"
BIN_DIR="${XDG_BIN_HOME:-$HOME/.local/bin}"
# Not $DATA_DIR/$APP_ID: that folder is ps5-cores.sh's own state (runs, logs, config).
VENV="$DATA_DIR/$APP_ID-app/venv"
STATE_DIR="$DATA_DIR/$APP_ID"
DESKTOP_DIR=$(xdg-user-dir DESKTOP 2>/dev/null || echo "$HOME/Desktop")
LINK="$OPT_DIR/$APP_ID"
AUTO_UNIT="$CONFIG_DIR/systemd/user/ps5-cores-bisect-auto.service"

APP_LAUNCHER="$BIN_DIR/ps5-cores-threads"
APP_DESKTOP="ps5-cores-threads.desktop"
# The separate unlock window of before: its launcher and entry go on an install, an update and an uninstall.
UNLOCK_LAUNCHER="$BIN_DIR/ps5-cores-unlock-gui"
UNLOCK_DESKTOP="ps5-cores-unlock.desktop"
# The app under its name before (PS5 Core Unlock, ps5-cores-bisect): it goes on an install, an update and an
# uninstall. Its results and settings move to the new name on an install or an update.
OLD_ID="ps5-cores-bisect"
OLD_LAUNCHER="$BIN_DIR/ps5-cores-bisect-gui"
OLD_DESKTOP="ps5-cores-bisect-gui.desktop"

SRC=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)
# ps5_core: bundled next to cores_threads in a release; in the suite checkout it lives in core/.
if [ -d "$SRC/ps5_core" ]; then CORE_SRC="$SRC/ps5_core"; else CORE_SRC="$SRC/../../core/ps5_core"; fi

info() { printf '\033[1;35m==>\033[0m %s\n' "$1"; }
die()  { printf '\033[1;31mERROR:\033[0m %s\n' "$1" >&2; exit 1; }

as_root() {
    if [ "$(id -u)" -eq 0 ]; then "$@"; else sudo "$@"; fi
}

usage() { sed -n '3,10p' "$0" | sed 's/^# \{0,1\}//'; }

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

refresh_menu() {
    command -v update-desktop-database >/dev/null 2>&1 &&
        update-desktop-database -q "$DATA_DIR/applications" || true
}

# The pre-install.sh packaging/bazzite scripts kept a private copy of the app, its own launcher and
# differently named .desktop files; clear those out so there is only one menu entry per GUI.
remove_legacy_install() {
    rm -rf "$DATA_DIR/ps5-cores-threads" "$DATA_DIR/ps5-cores-unlock-gui"
    rm -f "$DATA_DIR/applications/ps5-cores.desktop" \
          "$DATA_DIR/icons/hicolor/512x512/apps/ps5-cores.png" \
          "$DATA_DIR/icons/hicolor/512x512/apps/ps5-cores-unlock.png" \
          "$DATA_DIR/icons/hicolor/128x128/apps/ps5-cores.png" \
          "$DATA_DIR/icons/hicolor/128x128/apps/ps5-cores-unlock.png"
}

# The app under its old name: launcher, entries, icons, venv, the packaging scripts' copy and the /opt copies.
remove_old_name() {
    rm -f "$OLD_LAUNCHER" "$DATA_DIR/applications/$OLD_DESKTOP" "$DESKTOP_DIR/$OLD_DESKTOP" \
          "$DATA_DIR/applications/$OLD_ID.desktop" \
          "$DATA_DIR/icons/hicolor/512x512/apps/$OLD_ID.png" "$DATA_DIR/icons/hicolor/128x128/apps/$OLD_ID.png"
    rm -rf "$DATA_DIR/$OLD_ID-app" "$DATA_DIR/$OLD_ID-gui"
    if compgen -G "$OPT_DIR/$OLD_ID*" >/dev/null; then
        info "Removing $OPT_DIR/$OLD_ID, the copy under the app's name before (sudo)"
        as_root rm -rf "$OPT_DIR/$OLD_ID" "$OPT_DIR/$OLD_ID"-v*
    fi
}

# The results and settings under the old name move to the new one, unless the new one has its own already.
move_old_data() {
    if [ -d "$DATA_DIR/$OLD_ID" ] && [ ! -e "$STATE_DIR" ]; then
        info "Moving the results from $DATA_DIR/$OLD_ID to $STATE_DIR"
        mv "$DATA_DIR/$OLD_ID" "$STATE_DIR"
    fi
    if [ -d "$CONFIG_DIR/$OLD_ID" ] && [ ! -e "$CONFIG_DIR/$APP_ID" ]; then
        mv "$CONFIG_DIR/$OLD_ID" "$CONFIG_DIR/$APP_ID"
        [ -f "$CONFIG_DIR/$APP_ID/$OLD_ID-gui.conf" ] &&
            mv "$CONFIG_DIR/$APP_ID/$OLD_ID-gui.conf" "$CONFIG_DIR/$APP_ID/ps5-cores-threads.conf"
    fi
    return 0
}

# The autostart entry of the versions with the core unlock goes too: it would start the removed app.
remove_menu_entries() {
    rm -f "$APP_LAUNCHER" "$UNLOCK_LAUNCHER" \
          "$DATA_DIR/applications/$APP_DESKTOP" "$DATA_DIR/applications/$UNLOCK_DESKTOP" \
          "$DESKTOP_DIR/$APP_DESKTOP" "$DESKTOP_DIR/$UNLOCK_DESKTOP" \
          "${XDG_CONFIG_HOME:-$HOME/.config}/autostart/ps5-core-unlock-resume.desktop"
    refresh_menu
}

[ "$(id -u)" -ne 0 ] || die "Run this as your own user, not with sudo: the venv and the launchers belong in your home folder."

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
    installed_here "$APP_LAUNCHER" "$UNLOCK_LAUNCHER" "$DATA_DIR/applications/$APP_DESKTOP" \
        "$DATA_DIR/applications/$UNLOCK_DESKTOP" "$DESKTOP_DIR/$APP_DESKTOP" "$DESKTOP_DIR/$UNLOCK_DESKTOP" \
        "$DATA_DIR/ps5-cores-threads" "$DATA_DIR/ps5-cores-unlock-gui" \
        "$DATA_DIR/applications/ps5-cores.desktop" \
        "$DATA_DIR/icons/hicolor/512x512/apps/ps5-cores.png" \
        "$DATA_DIR/icons/hicolor/512x512/apps/ps5-cores-unlock.png" \
        "$DATA_DIR/icons/hicolor/128x128/apps/ps5-cores.png" \
        "$DATA_DIR/icons/hicolor/128x128/apps/ps5-cores-unlock.png" "$LINK" "$OPT_DIR/$APP_ID"-v* \
        "$DATA_DIR/$APP_ID-app" "$OLD_LAUNCHER" "$DATA_DIR/applications/$OLD_DESKTOP" "$DESKTOP_DIR/$OLD_DESKTOP" \
        "$DATA_DIR/applications/$OLD_ID.desktop" "$DATA_DIR/$OLD_ID-app" "$DATA_DIR/$OLD_ID-gui" "$OPT_DIR/$OLD_ID"* \
        && found=true
    $PURGE && installed_here "$AUTO_UNIT" "${STATE_DIR:?}" "${CONFIG_DIR:?}/$APP_ID" "$DATA_DIR/$OLD_ID" \
        "$CONFIG_DIR/$OLD_ID" && found=true
    if ! $found; then
        info "$APP_NAME is not installed: nothing to remove."
        exit 0
    fi
    info "Removing the launchers and the menu entries"
    remove_menu_entries
    remove_legacy_install
    remove_old_name
    info "Removing $LINK and the installed versions (sudo)"
    as_root rm -rf "$LINK" "$OPT_DIR/$APP_ID"-v*
    info "Removing the venv"
    rm -rf "$DATA_DIR/$APP_ID-app"
    if $PURGE; then
        info "Removing the results, logs and settings"
        if [ -f "$AUTO_UNIT" ]; then
            systemctl --user disable --now ps5-cores-bisect-auto.service 2>/dev/null || true
            rm -f "$AUTO_UNIT"
            systemctl --user daemon-reload 2>/dev/null || true
        fi
        rm -rf "${STATE_DIR:?}" "${CONFIG_DIR:?}/$APP_ID" "${DATA_DIR:?}/$OLD_ID" "${CONFIG_DIR:?}/$OLD_ID"
    fi
    info "$APP_NAME is uninstalled."
    exit 0
fi

# --- Checks ------------------------------------------------------------------------------------
[ "$(uname -s)" = Linux ] || die "This app runs on Linux (Bazzite) only."
for f in ps5-cores.sh requirements.txt VERSION \
         cores_threads/__main__.py "images/$APP_ID.webp" "images/$APP_ID-128.png"; do
    [ -f "$SRC/$f" ] || die "$f is missing: run install.sh from a clone or the extracted release folder."
done
[ -f "$CORE_SRC/__init__.py" ] || die "ps5_core is missing: run install.sh from a clone or the extracted release folder."
VERSION=$(tr -d '[:space:]' <"$SRC/VERSION")
[ -n "$VERSION" ] || die "Could not read the version from VERSION."
command -v python3 >/dev/null 2>&1 || die "python3 is not installed."
python3 -c 'import sys; sys.exit(sys.version_info < (3, 10))' || die "Python 3.10 or newer is needed."
python3 -c 'import venv, ensurepip' 2>/dev/null || die "python3 has no venv/ensurepip module."

TARGET="$OPT_DIR/$APP_ID-v$VERSION"
info "Installing $APP_NAME $VERSION"

# --- 1. Root-owned copy in /opt -----------------------------------------------------------------
if [ "$SRC" = "$(cd "$TARGET" 2>/dev/null && pwd -P)" ]; then
    info "Already running from $TARGET, no copy needed"
else
    info "Copying to $TARGET (sudo)"
    STAGE="$OPT_DIR/.$APP_ID-v$VERSION.new"
    as_root rm -rf "$STAGE"
    as_root mkdir -p "$STAGE"
    # Plain copy, no -a: the files get /opt's default SELinux label instead of the Downloads one.
    (cd "$SRC" && tar --exclude='./.git' --exclude='./.idea' --exclude='__pycache__' -cf - .) |
        as_root tar -xf - -C "$STAGE" --no-same-owner
    if [ "$CORE_SRC" != "$SRC/ps5_core" ]; then     # from the checkout: bundle core like a release
        as_root mkdir -p "$STAGE/ps5_core"
        (cd "$CORE_SRC" && tar --exclude='__pycache__' -cf - .) | as_root tar -xf - -C "$STAGE/ps5_core" --no-same-owner
    fi
    as_root chown -R root:root "$STAGE"
    as_root find "$STAGE" -type d -exec chmod 755 {} +
    as_root find "$STAGE" -type f -exec chmod go-w,a+r {} +
    as_root chmod 755 "$STAGE/ps5-cores.sh"
    as_root rm -rf "$TARGET"
    as_root mv "$STAGE" "$TARGET"
    command -v restorecon >/dev/null 2>&1 && as_root restorecon -R "$TARGET" 2>/dev/null || true
fi
as_root ln -sfn "$(basename "$TARGET")" "$LINK"
for old in "$OPT_DIR/$APP_ID"-v*; do
    [ -d "$old" ] && [ "$old" != "$TARGET" ] || continue
    info "Removing the previous version $(basename "$old")"
    as_root rm -rf "$old"
done

# --- 2. venv with PyQt6 -------------------------------------------------------------------------
# A venv made by an older Python has no site-packages for the one that runs it now (a Bazzite update moves
# /usr/bin/python3 to the next version, and the venv's python links to it): make it again.
VENV_FITS='import os, sysconfig; raise SystemExit(not os.path.isdir(sysconfig.get_path("purelib")))'
if [ ! -x "$VENV/bin/python" ] || ! "$VENV/bin/python" -c "$VENV_FITS" 2>/dev/null; then
    info "Creating the venv in $VENV"
    rm -rf "$VENV"
    python3 -m venv "$VENV"
fi
info "Installing PyQt6 into the venv (downloads ~100 MB the first time)"
"$VENV/bin/python" -m pip install -q --disable-pip-version-check --upgrade pip
"$VENV/bin/python" -m pip install -q --disable-pip-version-check --upgrade -r "$LINK/requirements.txt"
"$VENV/bin/python" -c 'import PyQt6.QtWidgets' ||
    die "PyQt6 does not load from the venv - see the error above; this is usually a missing system Qt/X11 library (e.g. libxcb-cursor0, libEGL)."

# --- 3. Launchers, menu entries, Desktop icons --------------------------------------------------
remove_legacy_install
remove_old_name
move_old_data

write_launcher() {
    # $1 launcher path, $2 python package
    mkdir -p "$(dirname "$1")"
    cat >"$1" <<EOF
#!/usr/bin/env bash
# $APP_NAME launcher, written by install.sh. Starts from the root-owned app folder, so python -m
# never picks up a $2 folder from the current directory.
cd "$LINK" || { echo "$APP_NAME is not installed in $LINK; run install.sh again." >&2; exit 1; }
exec "$VENV/bin/python" -m $2 "\$@"
EOF
    chmod 755 "$1"
}

write_entry() {
    # $1 .desktop file name, $2 StartupWMClass/desktop id, $3 Name, $4 Comment, $5 launcher path, $6 icon in images/
    local content="[Desktop Entry]
Type=Application
Version=1.0
Name=$3
GenericName=PS5 core tools
Comment=$4
Exec=$5
Icon=$LINK/images/$6-128.png
Terminal=false
Categories=System;Settings;
Keywords=PS5;Bazzite;cores;threads;test;CPU;
StartupNotify=true
StartupWMClass=$2"

    mkdir -p "$DATA_DIR/applications"
    printf '%s\n' "$content" >"$DATA_DIR/applications/$1"
    chmod 644 "$DATA_DIR/applications/$1"

    if $DESKTOP_SHORTCUT && [ -d "$DESKTOP_DIR" ]; then
        printf '%s\n' "$content" >"$DESKTOP_DIR/$1"
        # KDE and GNOME only start Desktop launchers that are executable (GNOME also wants them trusted).
        chmod 755 "$DESKTOP_DIR/$1"
        command -v gio >/dev/null 2>&1 && gio set "$DESKTOP_DIR/$1" metadata::trusted true 2>/dev/null || true
    else
        rm -f "$DESKTOP_DIR/$1"
    fi
}

info "Creating the launcher $APP_LAUNCHER and its menu entry"
write_launcher "$APP_LAUNCHER" cores_threads
write_entry "$APP_DESKTOP" ps5-cores-threads "$APP_NAME" \
    "See the CPU's cores and threads, and test each core under load" "$APP_LAUNCHER" "$APP_ID"
if [ -e "$UNLOCK_LAUNCHER" ] || [ -e "$DATA_DIR/applications/$UNLOCK_DESKTOP" ] || [ -e "$DESKTOP_DIR/$UNLOCK_DESKTOP" ]; then
    info "Removing the separate unlock window of earlier versions."
    rm -f "$UNLOCK_LAUNCHER" "$DATA_DIR/applications/$UNLOCK_DESKTOP" "$DESKTOP_DIR/$UNLOCK_DESKTOP"
fi
refresh_menu

info "Done. Start the app from the app menu$($DESKTOP_SHORTCUT && echo ' or the Desktop'), or run ps5-cores-threads."
info "In a terminal you can also run $LINK/ps5-cores.sh."
case ":$PATH:" in *":$BIN_DIR:"*) ;; *) info "Note: $BIN_DIR is not on your PATH, so the terminal commands need the full path." ;; esac
