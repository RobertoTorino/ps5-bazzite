# SPDX-License-Identifier: GPL-3.0-or-later

"""PS5 Cores and Threads (owner, 13-12-2026: the name, before PS5 Core Unlock), one window that shows the CPU's cores
and threads and tests them. It runs ps5-cores.sh in the window itself."""

from pathlib import Path

APP_NAME = "PS5 Cores and Threads"
APP_ID = "ps5-cores-threads"
ROOT = Path(__file__).resolve().parent.parent
LOGO_PATH = ROOT / "images" / "ps5-cores.webp"
WINDOW_ICON_PATH = LOGO_PATH
REPO_URL = "https://github.com/RobertoTorino/ps5-bazzite/tree/main/apps/cores"


def _read_version() -> str:
    try:
        return (ROOT / "VERSION").read_text().strip() or "0.0.0"
    except OSError:
        return "0.0.0"


__version__ = _read_version()


def window_title(part: str) -> str:
    """Title of a secondary window. On Linux/Windows Qt appends " — <display name>" itself."""
    import sys
    return f"{APP_NAME} — {part}" if sys.platform == "darwin" else part
