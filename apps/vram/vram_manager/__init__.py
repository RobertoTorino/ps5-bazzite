# SPDX-License-Identifier: GPL-3.0-or-later
"""Sets the memory layout of the PS5: the VRAM split in the loader's vram.txt and the GTT limit (ttm.pages_limit) in
its cmdline.txt, and the swap layout (zram, or zswap with a swap file), and shows the GTT, the TTM limit and the swap
that go with them; and the memory guard (systemd-oomd's limits). It records the sessions, and five learning steps
learn the settings from them. The board changes only when you apply one: the guard at once, the rest after a
reboot."""

APP_NAME = "PS5 Memory Manager"
APP_ID = "ps5-memory-manager"
__version__ = "2.1.0"

from pathlib import Path

from ps5_core import AppInfo

ROOT = Path(__file__).resolve().parent.parent
LOGO_PATH = ROOT / "images" / f"{APP_ID}.webp"

# Settings in ~/.config/ps5-memory-manager/ps5-memory-manager.ini
INFO = AppInfo(app_id=APP_ID, name=APP_NAME, version=__version__, logo=LOGO_PATH, tag_prefix="ps5-vram-v",
               settings_ini=True)

__all__ = ["APP_ID", "APP_NAME", "INFO", "LOGO_PATH", "ROOT", "__version__"]
