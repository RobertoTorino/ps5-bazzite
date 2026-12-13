#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Records the video tour of one app from this checkout (tools/app_tour.py): the same for every app, only the name
# changes. Nothing is shown on screen and nothing outside the output file is touched; the app reads the board as it
# does when it starts, so watch the video before publishing it.
#
#   tools/record-app-tour.sh APP [OUT.mp4] [--package PACKAGE] [--seconds 40] [--music FILE | --no-music]
#                                           [--size 1080p|1440p|2160p]
#
# APP: its key in portal/apps.toml (fan, cec, ...). compute and cores have two programs: --package says which.
# Music: tools/sounds/the_quiet_engine.mp3 (made with generative AI tools), faded out over the last two seconds.
# Default output: ~/Videos/<tag prefix><app>-tour-v<its version>.mp4 (an earlier file of that name is replaced;
# -2160p or -1440p before .mp4 with --size, which renders the tour at that size for YouTube).
# Interpreter: $PYTHON if set, else the checkout's venv, as test.sh. Needs ffmpeg with libx264.
set -euo pipefail
if [[ "${1:-}" == -h || "${1:-}" == --help ]]; then
    sed -n '3,14p' "$0" | sed 's/^# \{0,1\}//'
    exit 0
fi
SUITE=$(cd "$(dirname "$0")/.." && pwd -P)       # the suite: the repository
cd "$SUITE"                                      # the repository: the venvs and tools/app_tour.py

if [[ $# -lt 1 || "$1" == -* ]]; then
    echo "Usage: tools/record-app-tour.sh APP [OUT.mp4] [--package P] [--seconds S] [--music F | --no-music]" >&2
    exit 2
fi
PY=${PYTHON:-}
if [[ -z "$PY" ]]; then
    for candidate in .venv-linux/bin/python .venv/bin/python; do
        [[ -x "$candidate" ]] && PY="$PWD/$candidate" && break
    done
fi
if [[ -z "$PY" ]]; then
    echo "No venv in the checkout. Create one:" >&2
    echo "  tools/dev-venv.sh" >&2
    exit 1
fi
if ! command -v ffmpeg >/dev/null; then
    echo "ffmpeg is needed (on Bazzite: brew install ffmpeg)." >&2
    exit 1
fi
# Qt's audio uses PipeWire by default and crashes where PipeWire's library is there but no PipeWire runs (WSL has
# only PulseAudio). There PulseAudio is used; a QT_AUDIO_BACKEND you set is kept.
if [[ -z "${QT_AUDIO_BACKEND:-}" ]] && ! pgrep -x pipewire >/dev/null 2>&1; then
    export QT_AUDIO_BACKEND=pulseaudio
fi

echo "Recording the tour of $1..."
# Qt's notes about the offscreen platform (no raise, no keyboard grab) are left out.
"$PY" tools/app_tour.py "$@" 2> >(grep -v -e "does not support" -e "propagateSizeHints" >&2)
