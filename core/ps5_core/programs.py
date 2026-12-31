# SPDX-License-Identifier: GPL-3.0-or-later
"""The open programs that hold memory a game could have (PS5 Game Loader asks about them). systemd keeps every program of the desktop in a group of its
own, whose memory the kernel counts. The program's .desktop file has its name and says whether it is a browser."""

from __future__ import annotations

import os
import re
from dataclasses import dataclass, field
from pathlib import Path

LARGE = 200                             # MB: a smaller program is not worth closing
_UNIT = re.compile(r"^app-(?:flatpak-)?(.+?)(?:@[^.]*|-\d+)?\.(?:scope|service)$")
# Programs that start games, by the name of their .desktop file
STEAM = ("steam", "com.valvesoftware.Steam")
LAUNCHERS = (*STEAM, "com.heroicgameslauncher.hgl", "heroic", "net.lutris.Lutris", "com.usebottles.bottles")


@dataclass
class Program:
    key: str                            # its .desktop file's name
    name: str
    closes: bool                        # a browser or a launcher: it keeps what it has open, so it can close
    megabytes: int = 0
    units: list[str] = field(default_factory=list)      # its groups, as systemd names them
    note: str = ""                      # what the question says beside it, in place of its size


def groups() -> Path:
    user = os.getuid()
    return Path(f"/sys/fs/cgroup/user.slice/user-{user}.slice/user@{user}.service/app.slice")


def entries(home: Path | None = None) -> list[Path]:
    home = home or Path.home()
    return [home / ".local/share/applications", home / ".local/share/flatpak/exports/share/applications",
            Path("/var/lib/flatpak/exports/share/applications"), Path("/usr/share/applications")]


def program_key(unit: str) -> str:
    """com.google.Chrome of app-flatpak-com.google.Chrome-4210.scope; "" for a group that is no desktop program."""
    found = _UNIT.match(unit)
    return re.sub(r"\\x([0-9a-f]{2})", lambda code: chr(int(code[1], 16)), found[1]) if found else ""


def describe(key: str, folders: list[Path]) -> tuple[str, bool]:
    """The program's name, and whether it can close without a loss."""
    for folder in folders:
        try:
            text = (folder / f"{key}.desktop").read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        name = re.search(r"^Name=(.+)$", text, re.M)
        kinds = re.search(r"^Categories=(.+)$", text, re.M)
        if name:
            return name[1].strip(), key in LAUNCHERS or bool(kinds and "WebBrowser" in kinds[1].split(";"))
    short = key.rsplit(".", 1)[-1]
    return short[:1].upper() + short[1:], key in LAUNCHERS


def own_group(proc: Path = Path("/proc")) -> str:
    """The group this app itself is in, such as the terminal it was started from: closing it would close the app."""
    try:
        parts = (proc / "self/cgroup").read_text().strip().split("/")
    except OSError:
        return ""
    return parts[parts.index("app.slice") + 1] if "app.slice" in parts[:-1] else ""


def programs(folder: Path | None = None, folders: list[Path] | None = None, own: str | None = None) -> list[Program]:
    """The open programs to look at before a game: the large ones, and every browser and launcher. The largest first."""
    found: dict[str, Program] = {}
    own = own_group() if own is None else own
    folders = entries() if folders is None else folders
    for group in (folder or groups()).glob("app-*"):
        key = program_key(group.name)
        if not key or group.name == own:
            continue
        try:
            used = re.search(r"^anon (\d+)", (group / "memory.stat").read_text(), re.M)
        except OSError:                 # it was closed meanwhile
            continue
        if key not in found:
            found[key] = Program(key, *describe(key, folders))
        found[key].megabytes += int(used[1]) >> 20 if used else 0
        found[key].units.append(group.name)
    return sorted((program for program in found.values() if program.closes or program.megabytes >= LARGE),
                  key=lambda program: -program.megabytes)


def size(program: Program) -> str:
    return f"{program.megabytes / 1024:.1f} GB"


def text(found: list[Program]) -> str:
    """The line under the games: what to close before a game. The free memory itself is in the line under the title."""
    found = [program for program in found if program.megabytes >= LARGE]
    return "Uses memory now: " + ", ".join(f"{program.name} {size(program)}" for program in found[:3]) + "." if found else ""
