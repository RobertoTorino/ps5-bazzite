#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Records the portal's video tour again from this checkout (tools/portal_tour.py), e.g. after a change to the
# portal's window. Takes a few minutes; nothing is shown on screen and nothing outside the output file is touched.
#
#   tools/record-tour.sh [OUT.mp4] [--music FILE | --no-music] [--no-voice] [--wiki | --wiki-only]
#                        [--size 1080p|1440p|2160p]
#
# --wiki also writes the copy on the wiki's Portal Tour page (docs/videos/portal-tour.mp4 and its poster).
# --wiki-only writes only that copy and its poster, nothing in ~/Videos: the release's one video (Nexus Release Tool).
# --size 2160p renders the tour at 3840 x 2160 for YouTube (about four times the time); the file is then named
# ...-2160p.mp4 unless OUT says otherwise.
#
# Sound: the portal's intro sound and welcome, then tools/sounds/the_quiet_engine_remix.ogg (made with generative AI
# tools), faded out over the last two seconds. A voice reads the captions out (Nexus TTS's speech engine, set up
# once in Nexus TTS). --no-voice records without it. With the voice, recording takes about two and a half minutes.
# Default output: ~/Videos/<tag prefix>portal-tour-v<portal version>.mp4 (an earlier file of that name is replaced).
# Interpreter: $PYTHON if set, else the checkout's venv, as test.sh. Needs ffmpeg with libx264.
set -euo pipefail
if [[ "${1:-}" == -h || "${1:-}" == --help ]]; then
    sed -n '3,18p' "$0" | sed 's/^# \{0,1\}//'
    exit 0
fi
SUITE=$(cd "$(dirname "$0")/.." && pwd -P)       # the suite: the repository
cd "$SUITE"                                      # the repository: the venvs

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

size=""                                          # the --size in the arguments, when not the default
wiki_only=false
for ((i = 1; i <= $#; i++)); do
    if [[ "${!i}" == --size && $i -lt $# ]]; then
        j=$((i + 1))
        [[ "${!j}" == 1080p ]] || size=-${!j}
    fi
    [[ "${!i}" == --wiki-only ]] && wiki_only=true
done
prefix=$(tr -d '[:space:]' < "$SUITE/TAG_PREFIX")
out=$HOME/Videos/${prefix}portal-tour-v$(tr -d '[:space:]' < "$SUITE/portal/VERSION")$size.mp4
if [[ $# -gt 0 && "$1" != -* ]]; then
    out=$1
    shift
fi
if $wiki_only; then
    echo "Recording the portal tour for the wiki's Portal Tour page (a few minutes)..."
else
    mkdir -p "$(dirname "$out")"
    echo "Recording the portal tour into $out (a few minutes)..."
fi
# Qt's notes about the offscreen platform (no raise, no keyboard grab) are left out.
"$PY" "$SUITE/tools/portal_tour.py" "$out" "$@" 2> >(grep -v -e "does not support" -e "propagateSizeHints" >&2)
if $wiki_only; then
    echo "Done: $(basename "$SUITE")/docs/videos/portal-tour.mp4, the wiki's copy in this checkout."
    echo "Nothing is stored in your own Videos folder."
else
    echo "Done: $out"
fi
