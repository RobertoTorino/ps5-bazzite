#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Starts a Windows game with umu-run and writes its log. core's umu.py runs it:
#
#   umu_run.sh <title> <program.exe> [arguments]
#
# umu.py sets the variables before it: WINEPREFIX, GAMEID, STORE and PROTONPATH for umu-run, and EMULATOR_LOG, the app's
# log file. The log is gamelog.sh's: what the game ran with, what it printed and how it ended.
set -euo pipefail

if [ $# -lt 2 ]; then
    sed -n '3,8p' "$0" | sed 's/^# \{0,1\}//'
    exit 2
fi
GAMELOG_TITLE=$1
game=$2
shift
GAMELOG="$(dirname "$(readlink -f "$0")")/gamelog.sh"
[ -f "$GAMELOG" ] && [ -n "${EMULATOR_LOG:-}" ] || exec umu-run "$@"
# shellcheck source=core/ps5_core/gamelog.sh
. "$GAMELOG"
GAMELOG_NAME="umu-run"
GAMELOG_BUILD=${PROTONPATH:-umu-run}
INPUT_DEVICES=/proc/bus/input/devices
gamelog_details() {
    note INFO "Proton: ${GAMELOG_BUILD##*/}. The game's ID for umu-run: ${GAMEID:-none}."
}
gamelog_run umu-run "$@"
