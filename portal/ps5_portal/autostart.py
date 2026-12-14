# SPDX-License-Identifier: GPL-3.0-or-later
"""Starting at login: an XDG autostart entry that runs the portal's launcher, so the portal opens fullscreen with
its intro when the desktop starts, as Steam does with "Start Steam in Big Picture Mode". Only the user's own
~/.config/autostart; nothing needs root. install.sh --uninstall removes the entry."""

from __future__ import annotations

import os
from pathlib import Path

from ps5_core.platform import data_home

from . import APP_ID, APP_NAME


def entry_path(config_home: Path | None = None) -> Path:
    config_home = config_home or Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
    return config_home / "autostart" / f"{APP_ID}.desktop"


def launcher(home: Path | None = None) -> Path:
    """The launcher install.sh writes."""
    return (home or Path.home()) / ".local" / "bin" / APP_ID


def enabled(config_home: Path | None = None) -> bool:
    """Whether the entry is there and not hidden: the desktop's own autostart settings may mark it Hidden=true,
    which the XDG autostart rules read as removed."""
    try:
        lines = entry_path(config_home).read_text(encoding="utf-8").splitlines()
    except OSError:
        return False
    return "Hidden=true" not in (line.strip() for line in lines)


def set_enabled(on: bool, config_home: Path | None = None, home: Path | None = None) -> None:
    path = entry_path(config_home)
    if not on:
        path.unlink(missing_ok=True)
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("[Desktop Entry]\n"
                    "Type=Application\n"
                    f"Name={APP_NAME}\n"
                    f"Exec={launcher(home)}\n"
                    f"Icon={data_home() / APP_ID / 'portal' / 'images' / f'{APP_ID}-128.png'}\n"
                    "Terminal=false\n"
                    "X-GNOME-Autostart-enabled=true\n"
                    "X-KDE-autostart-after=panel\n", encoding="utf-8")
