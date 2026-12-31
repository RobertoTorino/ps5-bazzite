# SPDX-License-Identifier: GPL-3.0-or-later
"""The board's sensors, memory and load, one line per second, kept on disk by a system service, so the minutes before
a fault are there afterward; a window that starts and stops it and shows the minutes around a time (owner, 27-11-2026,
after a night of crashes that no later test brought back). It was Nexus Flight Recorder until 31-12-2026. The service,
its folder and its recordings keep that name, so a recorder that is installed goes on."""

APP_NAME = "PS5 Flight Recorder"
APP_ID = "ps5-flight-recorder"
__version__ = "0.1.0"

from pathlib import Path

from ps5_core import AppInfo

ROOT = Path(__file__).resolve().parent.parent
LOGO_PATH = ROOT / "images" / f"{APP_ID}.webp"

# Settings in ~/.config/ps5-flight-recorder/ps5-flight-recorder.ini
INFO = AppInfo(app_id=APP_ID, name=APP_NAME, version=__version__, logo=LOGO_PATH, tag_prefix="ps5-flight-v",
               settings_ini=True)

__all__ = ["APP_ID", "APP_NAME", "INFO", "LOGO_PATH", "ROOT", "__version__"]
