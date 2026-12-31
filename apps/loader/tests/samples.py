# SPDX-License-Identifier: GPL-3.0-or-later
"""Heroic's files with one GOG game, as Heroic wrote them on a BC-250 for Cyberpunk 2077."""

from __future__ import annotations

import json
from pathlib import Path

from ps5_core.umu import HEROIC

NUMBER = "1423049311"


def put(path: Path, data: object = "") -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(data if isinstance(data, str) else json.dumps(data), encoding="utf-8")
    return path


def heroic(home: Path, place: str = HEROIC[0], settings: bool = True) -> Path:
    """The game's folder."""
    base, folder = home / place, home / "Games/Heroic/Cyberpunk 2077"
    proton = put(base / "tools/proton/Proton-CachyOS-latest/proton")
    put(folder / "bin/x64/Cyberpunk2077.exe")
    put(folder / "REDprelauncher.exe")
    put(folder / f"goggame-{NUMBER}.info", {"gameId": NUMBER, "playTasks": [
        {"category": "launcher", "isPrimary": True, "path": "REDprelauncher.exe", "type": "FileTask"},
        {"category": "game", "isHidden": True, "path": "bin\\X64\\Cyberpunk2077.exe", "type": "FileTask"}]})
    put(base / "store_cache/gog_library.json", {"games": [{"app_name": NUMBER, "title": "Cyberpunk 2077"}]})
    put(base / "store_cache/umu.json", {f"gog_{NUMBER}": "umu-1091500"})
    put(base / "gog_store/installed.json", {"installed": [
        {"platform": "windows", "install_path": str(folder), "is_dlc": False, "appName": NUMBER}]})
    if settings:
        put(base / f"GamesConfig/{NUMBER}.json", {NUMBER: {
            "enviromentOptions": [{"key": "MANGOHUD", "value": "1"}], "launcherArgs": "--launcher-skip",
            "wineVersion": {"bin": str(proton), "name": "Proton-CachyOS-latest", "type": "proton"},
            "winePrefix": str(home / "Games/Heroic/Prefixes/Cyberpunk 2077")}, "version": "v0"})
    return folder


def process(proc: Path, pid: int, name: str, prefix: str = "", parent: int = 1, state: str = "S") -> None:
    put(proc / str(pid) / "comm", name + "\n")
    put(proc / str(pid) / "stat", f"{pid} ({name}) {state} {parent} 0 0")
    put(proc / str(pid) / "environ", f"HOME=/home/user\0WINEPREFIX={prefix}\0" if prefix else "HOME=/home/user\0")
