#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Makes the checkout's dev venv when there is none: .venv-linux with everything in requirements-dev.txt, the venv
# the Nexus tools in dev/ and ./test.sh run with. Every install.sh in dev/ runs it, so an installed tool starts.
#
#   tools/dev-venv.sh        # create .venv-linux; nothing happens when the checkout has a working venv
#
# Nothing is done with $PYTHON set, or with a .venv-linux/ or .venv/ whose python works. A .venv-linux made by an
# older Python (a Bazzite update moves /usr/bin/python3 to the next version) is made again. A venv that could not
# be filled is removed, so no half one is left and the next run starts over.
# PS5_DEV_VENV_DIR: the venv's folder instead of <checkout>/.venv-linux; only for testing.
set -euo pipefail
REPO=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)
REQUIREMENTS="$REPO/requirements-dev.txt"

info() { printf '\033[1;35m==>\033[0m %s\n' "$1"; }
die()  { printf '\033[1;31mERROR:\033[0m %s\n' "$1" >&2; exit 1; }

case "${1:-}" in
    "") ;;
    -h|--help) sed -n '3,11p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) die "Unknown option: $1 (use --help)." ;;
esac
[ "$(id -u)" -ne 0 ] || die "Run this as your own user, not with sudo: the venv belongs to the checkout."

# Whether the venv's python has a site-packages folder of its own version, as the portal's installer asks.
fits() {
    [ -x "$1/bin/python" ] &&
        "$1/bin/python" -c 'import os, sysconfig; raise SystemExit(not os.path.isdir(sysconfig.get_path("purelib")))' 2>/dev/null
}

if [ -n "${PS5_DEV_VENV_DIR:-}" ]; then
    VENV=$PS5_DEV_VENV_DIR
else
    [ -z "${PYTHON:-}" ] || exit 0          # the caller brings its own interpreter
    VENV="$REPO/.venv-linux"
    if ! [ -e "$VENV" ] && fits "$REPO/.venv"; then exit 0; fi
fi
if fits "$VENV"; then exit 0; fi

[ -f "$REQUIREMENTS" ] || die "$REQUIREMENTS is missing: this is not a checkout of the suite."
command -v python3 >/dev/null 2>&1 || die "python3 is not installed."
python3 -c 'import venv, ensurepip' 2>/dev/null || die "python3 has no venv/ensurepip module."

[ ! -e "$VENV" ] || info "The dev venv in $VENV does not work with this Python: making it again"
info "Creating the dev venv in $VENV (downloads about 750 MB the first time, which takes a few minutes)"
rm -rf "${VENV:?}"
trap 'rm -rf "${VENV:?}"' EXIT              # until it is whole: stopped or failed, nothing stays
python3 -m venv "$VENV"
"$VENV/bin/python" -m pip install -q --disable-pip-version-check -r "$REQUIREMENTS" ||
    die "The dev venv could not be filled (see above); nothing is left of it. Run this again when it is solved."
"$VENV/bin/python" -c 'import PyQt6.QtWidgets' || die "PyQt6 does not load from the dev venv; nothing is left of it."
trap - EXIT
info "The dev venv is ready."
