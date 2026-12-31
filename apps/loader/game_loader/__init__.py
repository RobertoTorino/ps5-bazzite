# SPDX-License-Identifier: GPL-3.0-or-later
"""Starts your GOG and other Windows games directly, without Steam or Heroic open."""

APP_NAME = "PS5 Game Loader"
APP_ID = "ps5-loader"
__version__ = "0.1.0"

from pathlib import Path

from ps5_core import AppInfo

ROOT = Path(__file__).resolve().parent.parent
LOGO_PATH = ROOT / "images" / f"{APP_ID}.webp"

# Settings in ~/.config/ps5-loader/ps5-loader.ini
INFO = AppInfo(app_id=APP_ID, name=APP_NAME, version=__version__, logo=LOGO_PATH, tag_prefix="ps5-loader-v",
               settings_ini=True)

__all__ = ["APP_ID", "APP_NAME", "INFO", "LOGO_PATH", "ROOT", "__version__"]
