#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Exercise apps/flight/install.sh: install from the checkout (core bundled, shared venv, no sudo), a staged release
# replacing it, uninstall with and without other venv users, --purge, and the refusal to run as root.
# Runs with the shims from shims.sh.
set -u
SUITE=$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)
NEXUS=$SUITE                        # the repository: the tools (stage_app.py) and core/
T=/tmp/ps5-flight-recorder-test
# shellcheck source=tools/installer-tests/shims.sh
source "$(dirname "${BASH_SOURCE[0]}")/shims.sh" "$T"; set +e
fail=0
check() { if eval "$2"; then echo "  ok   $1"; else echo "  FAIL $1"; fail=1; fi; }
D=$XDG_DATA_HOME
APP=ps5-flight-recorder
A=$D/$APP/app
export NEXUS_SYSTEM_ROOT=$T/system                 # the recorder's service
UNIT=$NEXUS_SYSTEM_ROOT/etc/systemd/system/nexus-flight-recorder.service
LIB=$NEXUS_SYSTEM_ROOT/usr/local/lib/nexus-flight-recorder

# sudo is only for removing the service: until then it fails loudly. systemctl only records what it was asked.
cp "$T/shims/sudo" "$T/sudo-fakeroot" 2>/dev/null
printf '#!/bin/sh\necho "$*" >> "%s"\n' "$T/systemctl.log" > "$T/shims/systemctl"; chmod +x "$T/shims/systemctl"
printf '#!/bin/sh\necho "sudo called: $*" >&2\nexit 1\n' > "$T/shims/sudo"     # nothing here needs root
# what Nexus Flight Recorder's installer left: a launcher into the checkout
mkdir -p "$HOME/.local/bin" "$D/applications" "$HOME/Desktop"
touch "$HOME/.local/bin/nexus-flight-recorder" "$D/applications/nexus-flight-recorder.desktop" "$HOME/Desktop/nexus-flight-recorder.desktop"

echo "== 1. install from the suite checkout"
bash "$SUITE/apps/flight/install.sh" > "$T/log1" 2>&1; rc=$?
check "exit 0" "[ $rc -eq 0 ]"
check "no sudo used" "! grep -q 'sudo called' $T/log1 && [ -z \"\$(ls -A $T/opt)\" ]"
check "Nexus Flight Recorder's launcher, menu entry and icon gone" "! ls $HOME/.local/bin $D/applications $HOME/Desktop | grep -q nexus-flight"
check "the service is not installed by the installer" "[ ! -e $UNIT ] && [ ! -e $LIB ] && [ ! -s $T/systemctl.log ]"
check "app copied" "[ -f $A/flight_recorder/main_window.py ] && [ -f $A/images/$APP.webp ] && [ -f $A/images/$APP-128.png ]"
check "core bundled from checkout" "[ -f $A/ps5_core/theme.py ] && [ -f $A/ps5_core/widgets.py ]"
check "no tests or caches copied" "[ ! -d $A/tests ] && ! find $A -name __pycache__ | grep -q ."
check "shared venv" "[ -x $D/ps5-bazzite-suite/venv/bin/python ]"
check "venv user marker" "[ -f $D/ps5-bazzite-suite/venv-users/$APP ]"
check "launcher uses shared venv" "grep -qF 'ps5-bazzite-suite/venv/bin/python\" -m flight_recorder' $HOME/.local/bin/$APP"
check "launcher cds into the app" "grep -qF 'cd \"$A\"' $HOME/.local/bin/$APP"
check "menu entry" "grep -qx 'Exec=$HOME/.local/bin/$APP' $D/applications/$APP.desktop"
check "desktop icon, executable" "[ -x $HOME/Desktop/$APP.desktop ]"
check "core imports from the app copy" "(cd $A && /usr/bin/python3 -c 'import importlib.util as u, sys; s=u.find_spec(\"ps5_core\"); sys.exit(0 if s and s.origin.startswith(\"$A\") else 1)')"

echo "== 2. install a staged release (core bundled in the tarball) without the Desktop icon"
rm -rf "$T/stage"; /usr/bin/python3 "$NEXUS/tools/stage_app.py" flight "$T/stage" > /dev/null
echo "# release marker" >> "$T/stage/ps5_core/__init__.py"
mkdir -p "$LIB" "$(dirname "$UNIT")"; echo "[Unit]" > "$UNIT"
echo "# older" > "$LIB/recorder.py"; echo "# older" > "$LIB/sensors.py"
bash "$T/stage/install.sh" --no-desktop-shortcut > "$T/log2" 2>&1; rc=$?
check "an older recorder is reported and left as it is" "grep -q 'recorder is from another version' $T/log2 && grep -q older $LIB/recorder.py && ! grep -q 'sudo called' $T/log2"
check "exit 0" "[ $rc -eq 0 ]"
check "the release's own core used" "grep -q 'release marker' $A/ps5_core/__init__.py"
check "desktop icon removed" "[ ! -e $HOME/Desktop/$APP.desktop ]"

echo "== 3. refuses to run as root"
fakeroot -- bash "$T/stage/install.sh" > "$T/log3" 2>&1; rc=$?
check "exit non-zero" "[ $rc -ne 0 ] && grep -q 'not with sudo' $T/log3"

echo "== 4. uninstall while another suite app still uses the venv"
touch "$D/ps5-bazzite-suite/venv-users/ps5-bazzite-suite-test"
cp "$T/shims/sudo" "$T/sudo-failing" && cp "$T/sudo-fakeroot" "$T/shims/sudo"
bash "$T/stage/install.sh" --uninstall > "$T/log4" 2>&1; rc=$?
cp "$T/sudo-failing" "$T/shims/sudo"
check "the service is stopped and removed" "[ ! -e $UNIT ] && [ ! -e $LIB ] && grep -qx 'disable --now nexus-flight-recorder.service' $T/systemctl.log && grep -qx daemon-reload $T/systemctl.log"
check "it says the recordings stay" "grep -q 'The recordings stay in /var/log/nexus-flight-recorder' $T/log4"
check "exit 0" "[ $rc -eq 0 ]"
check "app gone" "[ ! -e $D/$APP ]"
check "venv kept" "[ -x $D/ps5-bazzite-suite/venv/bin/python ]"
check "own marker gone" "[ ! -e $D/ps5-bazzite-suite/venv-users/$APP ]"
check "launcher and menu entry gone" "[ ! -e $HOME/.local/bin/$APP ] && [ ! -e $D/applications/$APP.desktop ]"

echo "== 5. reinstall, then uninstall --purge as the last venv user"
rm "$D/ps5-bazzite-suite/venv-users/ps5-bazzite-suite-test"
mkdir -p "$XDG_CONFIG_HOME/$APP" && touch "$XDG_CONFIG_HOME/$APP/$APP.ini"
bash "$T/stage/install.sh" --purge > "$T/log5" 2>&1; rc=$?
check "--purge alone refused" "[ $rc -ne 0 ] && grep -q 'only goes with --uninstall' $T/log5"
bash "$T/stage/install.sh" > "$T/log5" 2>&1 && bash "$T/stage/install.sh" --uninstall --purge >> "$T/log5" 2>&1; rc=$?
check "exit 0" "[ $rc -eq 0 ]"
check "no sudo without the service" "! grep -q 'sudo called' $T/log5"
check "venv removed" "[ ! -e $D/ps5-bazzite-suite/venv ] && [ ! -e $D/ps5-bazzite-suite/venv-users ]"
check "desktop icon removed" "[ ! -e $HOME/Desktop/$APP.desktop ]"
check "settings removed" "[ ! -e $XDG_CONFIG_HOME/$APP ]"

[ $fail -eq 0 ] && echo "ALL OK" || for n in 1 2 3 4 5; do echo "--- log$n"; cat "$T/log$n"; done
exit $fail
