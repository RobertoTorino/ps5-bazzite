# SPDX-License-Identifier: GPL-3.0-or-later
"""The games the app can start: the GOG games Heroic installed, as core's umu.py reads them, and the programs the user
added."""

from __future__ import annotations

import re
from pathlib import Path

from ps5_core.umu import Game, gog, protons

PREFIXES = "Games/ps5-loader"         # the added games' prefixes: outside the app's folders, so a removal keeps them


def own_prefix(home: Path, title: str) -> Path:
    return home / PREFIXES / (re.sub(r"[^\w .-]+", "", title).strip(" .") or "game")


def added(home: Path, entries: list[dict]) -> list[Game]:
    """The programs the user added, as the settings keep them: a title and a program."""
    newest = next(iter(protons(home)), None)
    return [Game(key=f"added:{entry['program']}", title=entry["title"], source="Added", program=Path(entry["program"]),
                 prefix=own_prefix(home, entry["title"]), proton=newest)
            for entry in entries if entry.get("title") and entry.get("program")]


def find(home: Path, entries: list[dict]) -> list[Game]:
    return sorted(gog(home) + added(home, entries), key=lambda game: game.title.lower())
