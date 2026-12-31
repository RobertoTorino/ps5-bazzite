# SPDX-License-Identifier: GPL-3.0-or-later
"""Entry point: python -m flight_recorder"""

from __future__ import annotations

import argparse
import sys

from ps5_core import __version__ as CORE_VERSION, instance
from ps5_core.app import create_app, exec_app
from ps5_core.full.keys import Keys
from ps5_core.theme import BLACK

from . import APP_NAME, INFO, __version__
from .main_window import MainWindow


def main() -> int:
    parser = argparse.ArgumentParser(prog="flight_recorder", description=f"{APP_NAME} {__version__}")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__} (core {CORE_VERSION})")
    _args, qt_args = parser.parse_known_args()

    app = create_app(INFO, qt_args, theme=BLACK)
    keys = Keys(app)                        # Escape and a controller's B close the window
    if instance.already_running(INFO.app_id):       # a second launch brings the open window to the front
        return 0
    window = MainWindow()
    window.moved.connect(keys.move)         # the arrow keys move the focus as the d-pad does
    window.open()
    server = instance.serve(INFO.app_id, window)  # noqa: F841 (kept alive while the app runs)
    return exec_app(app)


if __name__ == "__main__":
    sys.exit(main())
