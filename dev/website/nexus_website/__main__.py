# SPDX-License-Identifier: GPL-3.0-or-later
"""Entry point: python -m nexus_website (run.sh starts it with the checkout's dev venv)."""

from __future__ import annotations

import argparse
import sys

from ps5_core import __version__ as CORE_VERSION, instance
from ps5_core.nexus import checkout_stamp

from . import APP_ID, APP_NAME, CHECKOUT, INFO


def main() -> int:
    stamp = checkout_stamp(CHECKOUT)  # never released: the commit says which code runs
    parser = argparse.ArgumentParser(prog="nexus_website", description=f"{APP_NAME} {stamp}".strip())
    parser.add_argument("--version", action="version", version=f"%(prog)s {stamp} (core {CORE_VERSION})")
    parser.add_argument("--check", action="store_true", help="only say why the website is behind this checkout "
                        "(exit 1), or nothing when it is up to date")
    args, qt_args = parser.parse_known_args()
    if args.check:                          # Nexus Release Tool's website banner asks this
        from ps5_core.settings import open_settings
        from .main_window import behind, website_folder
        reasons = behind(website_folder(open_settings(INFO)))
        print("\n".join(reasons))
        return 1 if reasons else 0

    from ps5_core.app import create_app, exec_app
    from ps5_core.nexus import NEXUS
    from ps5_core.platform import data_home

    app = create_app(INFO, qt_args, theme=NEXUS)           # Nexus's design, not a suite's theme
    if instance.already_running(INFO.app_id):              # a second launch brings the running window to the front
        return 0
    if not (data_home() / "applications" / f"{APP_ID}.desktop").is_file():
        app.setDesktopFileName("")              # no menu entry: no desktop file name for Qt to look up
    from .main_window import MainWindow
    window = MainWindow()
    window.show()
    server = instance.serve(INFO.app_id, window)  # noqa: F841 (kept alive while the app runs)
    return exec_app(app)


if __name__ == "__main__":
    sys.exit(main())
