# SPDX-License-Identifier: GPL-3.0-or-later
"""Entry point: python -m garbage_remover [--remind]

--remind shows no window: it measures the garbage and, when there is much of it, says so in a desktop notification
with a button that opens the app. The hourly systemd user timer that install.sh writes runs it."""

from __future__ import annotations

import argparse
import subprocess
import sys
import time

from ps5_core import __version__ as CORE_VERSION

from . import APP_NAME, INFO, LOGO_PATH, ROOT, __version__
from .garbage import find, notify_text, read_state, should_notify, write_state


def notify(text: str) -> str:
    """A desktop notification with an Open button; the button's key when it was clicked, else ""."""
    try:
        done = subprocess.run(["notify-send", "--app-name", APP_NAME, "--icon", str(LOGO_PATH), "--wait",
                               "--action=open=Open", APP_NAME, text], capture_output=True, text=True, timeout=3600)
    except (OSError, subprocess.SubprocessError):
        return ""
    return (done.stdout or "").strip()


def remind() -> int:
    """The hourly check: a notification when there is much garbage; its Open button starts the app."""
    found = find()
    total = sum(place.size for place in found)
    now = time.time()
    if not should_notify(total, now, read_state()):
        return 0
    write_state(total, now)
    text = notify_text(found)
    print(text)
    if notify(text) == "open":
        subprocess.Popen([sys.executable, "-m", __package__], cwd=ROOT, start_new_session=True, stdin=subprocess.DEVNULL,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(prog="garbage_remover", description=f"{APP_NAME} {__version__}")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__} (core {CORE_VERSION})")
    parser.add_argument("--remind", action="store_true", help="Show no window. Send a desktop notification when there "
                                                              "is much garbage. The hourly timer runs this.")
    args, qt_args = parser.parse_known_args()
    if args.remind:
        return remind()

    from ps5_core import instance                     # the hourly check loads no window
    from ps5_core.app import create_app, exec_app
    from ps5_core.full.keys import Keys
    from ps5_core.theme import BLACK
    from .main_window import MainWindow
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
