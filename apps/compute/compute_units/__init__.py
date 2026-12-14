# SPDX-License-Identifier: GPL-3.0-or-later

"""PS5 Compute Units (owner, 13-12-2026: the name, before PS5 CU Unlock), one window that shows which of the GPU's
compute units run and which are locked. It reads only; ps5-compute-units.sh reads the registers for it."""

APP_NAME = "PS5 Compute Units"
APP_ID = "ps5-compute-units"
__version__ = "4.1.0"

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LOGO_PATH = ROOT / "images" / "ps5-compute-units.webp"
WINDOW_ICON_PATH = LOGO_PATH
REPO_URL = "https://github.com/RobertoTorino/ps5-bazzite/tree/main/apps/compute"


def window_title(part: str) -> str:
    """Title of a secondary window. On Linux/Windows Qt appends " — <display name>" itself."""
    import sys
    return f"{APP_NAME} — {part}" if sys.platform == "darwin" else part
