# SPDX-License-Identifier: GPL-3.0-or-later
"""What can go from this machine (crash dumps, Steam's crash reports, the Trash, caches), its size, and a delete for it;
an hourly notification when there is much of it (owner, 22-11-2026, after a Steam crash loop left gigabytes of dumps and
reports). It was Nexus Garbage Remover until 31-12-2026."""

APP_NAME = "PS5 Garbage Remover"
APP_ID = "ps5-garbage-remover"
__version__ = "0.1.0"

from pathlib import Path

from ps5_core import AppInfo

ROOT = Path(__file__).resolve().parent.parent
LOGO_PATH = ROOT / "images" / f"{APP_ID}.webp"

# Settings in ~/.config/ps5-garbage-remover/ps5-garbage-remover.ini
INFO = AppInfo(app_id=APP_ID, name=APP_NAME, version=__version__, logo=LOGO_PATH, tag_prefix="ps5-garbage-v",
               settings_ini=True)

__all__ = ["APP_ID", "APP_NAME", "INFO", "LOGO_PATH", "ROOT", "__version__"]
