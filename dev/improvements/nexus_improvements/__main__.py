# SPDX-License-Identifier: GPL-3.0-or-later
"""Entry point: python -m nexus_improvements (run.sh starts it with the checkout's dev venv)."""

from __future__ import annotations

import argparse
import sys

from ps5_core import __version__ as CORE_VERSION, instance
from ps5_core.nexus import checkout_stamp

from . import APP_ID, APP_NAME, CHECKOUT, INFO


def main() -> int:
    stamp = checkout_stamp(CHECKOUT)  # never released: the commit says which code runs
    parser = argparse.ArgumentParser(prog="nexus_improvements", description=f"{APP_NAME} {stamp}".strip())
    parser.add_argument("--version", action="version", version=f"%(prog)s {stamp} (core {CORE_VERSION})")
    _args, qt_args = parser.parse_known_args()

    from ps5_core.app import create_app, exec_app
    from ps5_core.nexus import NEXUS
    from ps5_core.platform import data_home

    app = create_app(INFO, qt_args, theme=NEXUS)           # Nexus's design, not a suite's theme
    if instance.already_running(INFO.app_id):              # a second launch brings the running window to the front
        return 0
    if not (data_home() / "applications" / f"{APP_ID}.desktop").is_file():
        app.setDesktopFileName("")              # no menu entry: no desktop file name for Qt to look up
    from .main_window import TEXT, MainWindow
    font = app.font()
    font.setPixelSize(TEXT)
    app.setFont(font)
    window = MainWindow()
    window.show()
    server = instance.serve(INFO.app_id, window)  # noqa: F841 (kept alive while the app runs)
    return exec_app(app)


if __name__ == "__main__":
    sys.exit(main())
