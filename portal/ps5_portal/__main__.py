# SPDX-License-Identifier: GPL-3.0-or-later
"""Entry point: python -m ps5_portal [--manifest FILE] [--source auto|release|checkout]"""

from __future__ import annotations

import argparse
import sys
import traceback
from pathlib import Path

from PyQt6.QtWidgets import QMessageBox

from ps5_core import __version__ as CORE_VERSION, instance
from ps5_core.app import create_app, exec_app
from ps5_core.theme import PORTAL_THEMES, theme_name
from ps5_core.updates import repo_slug

from . import APP_NAME, INFO, MANIFEST, ROOT, __version__, installed_copy, state_dir, suite_checkout
from . import audio, portal_update, sound_log, wallpaper
from .gamepad import launched_by_steam
from .main_window import MainWindow
from .manifest import ManifestError, load
from .sources import Records, Sources, http_download


def _show_error(kind, value, tb) -> None:
    text = "".join(traceback.format_exception(kind, value, tb))
    print(text, file=sys.stderr)
    QMessageBox.critical(None, APP_NAME, f"Something went wrong in the portal:\n\n{value}\n\n{text[-1500:]}")


def main() -> int:
    parser = argparse.ArgumentParser(prog="ps5_portal", description=f"{APP_NAME} {__version__}")
    parser.add_argument("--manifest", default=str(MANIFEST), help="apps.toml to use (default: the bundled one)")
    parser.add_argument("--source", choices=("auto", "release", "checkout"), default="auto",
                        help="where apps install from: the pinned GitHub releases, or the local suite checkout "
                             "(auto: the checkout when the portal runs from one)")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__} (core {CORE_VERSION})")
    args, qt_args = parser.parse_known_args()

    app = create_app(INFO, qt_args, theme=PORTAL_THEMES[theme_name()])     # its own design, not the apps'
    # PyQt6 ends the whole app on an exception in a slot. The portal may be mid-install: show it and carry on.
    sys.excepthook = _show_error
    try:
        entries = load(Path(args.manifest))
    except (OSError, ManifestError) as exc:
        QMessageBox.critical(None, APP_NAME, f"The app list could not be read:\n\n{exc}")
        return 1
    local_build = suite_checkout()
    checkout = local_build if args.source in ("auto", "checkout") else None
    if args.source == "checkout" and checkout is None:
        QMessageBox.critical(None, APP_NAME, "--source checkout: the portal is not running from a suite checkout.")
        return 1
    sources = Sources(state_dir() / "releases", checkout=checkout, download=http_download(INFO.user_agent))
    # One instance: a second launch brings the running window to the front and exits.
    if instance.already_running(INFO.app_id):
        return 0

    # The newest portal release on GitHub, and which app releases it pins differently, checked once in the
    # background; offline it simply finds nothing.
    def portal_check():
        return portal_update.check(repo_slug(INFO.repo_url), INFO.tag_prefix, entries, INFO.user_agent)

    try:
        wallpaper.prepare()                         # the Wallpapers folder, with the shipped pictures in it
    except OSError:
        pass                                        # the picker says the folder has no pictures
    build = portal_update.running_build(ROOT) if installed_copy() else None       # None: from a checkout
    sounds = audio.Sounds(log=sound_log.SoundLog(state_dir() / "sound.log"))
    window = MainWindow(entries, sources, Records(state_dir() / "installed.json"), sounds=sounds,
                        portal_check=portal_check, build=build,
                        local_build=local_build, installed=installed_copy())
    sounds.log.begin(sound_log.facts(__version__, sounds.enabled, window.music_on, launched_by_steam()))
    sounds.log.look("before the first sound")
    window.showFullScreen()                          # the portal's one view is fullscreen; the intro first
    window.start_up()
    server = instance.serve(INFO.app_id, window)  # noqa: F841 (kept alive while the app runs)
    return exec_app(app)


if __name__ == "__main__":
    sys.exit(main())
