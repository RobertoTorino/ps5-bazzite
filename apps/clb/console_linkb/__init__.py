# SPDX-License-Identifier: GPL-3.0-or-later
"""XBOX Remote Play: signs in with a Microsoft account, lists the XBOX consoles on it and the games of
XBOX Cloud Gaming, wakes a console and streams it or a cloud game to this PS5. The protocol code is ported from
Greenlight and xal-node (MIT; see the README's License section)."""

APP_NAME = "XBOX Remote Play"
APP_ID = "ps5-xbox-remoteplay"
__version__ = "3.1.0"

from pathlib import Path

from ps5_core import AppInfo

ROOT = Path(__file__).resolve().parent.parent
LOGO_PATH = ROOT / "images" / f"{APP_ID}.webp"

# Settings in ~/.config/ps5-xbox-remoteplay/ps5-xbox-remoteplay.ini
INFO = AppInfo(app_id=APP_ID, name=APP_NAME, version=__version__, logo=LOGO_PATH, tag_prefix="ps5-clb-v",
               settings_ini=True)

__all__ = ["APP_ID", "APP_NAME", "INFO", "LOGO_PATH", "ROOT", "__version__"]
