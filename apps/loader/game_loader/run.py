# SPDX-License-Identifier: GPL-3.0-or-later
"""Starting a game with core's umu.py, and the processes of one that runs. The game goes on when the app is closed. Its
processes are known by their prefix, whoever started them: a game that Heroic started counts as running too."""

from __future__ import annotations

import os
import signal
import subprocess
import sys
from collections.abc import Callable
from dataclasses import replace
from functools import partial
from pathlib import Path

from ps5_core import processes, umu
from ps5_core.umu import Game, available

from . import APP_ID, ROOT

__all__ = ["available", "command", "log_file", "pause", "paused", "running", "start", "stop"]

WRITERS = ("bash", "awk", "gawk", "sleep")              # the wrapper's own: they end by themselves, after the log


def log_file() -> Path:
    return umu.log_file(APP_ID)


def command(game: Game) -> list[str]:
    """The game without MangoHud (owner, 19-12-2026: it costs time on every frame), whatever Heroic has set for it."""
    return umu.command(replace(game, variables={**game.variables, "MANGOHUD": "0"}), APP_ID)


def start(game: Game, lock: int | None = None, starter: Callable[[list[str]], None] | None = None) -> None:
    """The game, with session.py beside it for the controller. It also keeps check.py's *lock* until the game ends."""
    keep = () if lock is None else (lock,)
    starter = starter or partial(processes.start, popen=partial(subprocess.Popen, pass_fds=keep))
    umu.start(game, APP_ID, lambda _command: starter(
        ["env", "-C", str(ROOT), sys.executable, "-m", f"{__package__}.session",
         "-" if lock is None else str(lock), str(game.prefix), *command(game)]))


def _prefix(folder: Path) -> str | None:
    """The WINEPREFIX a process runs with; None without one, or for another user's process."""
    for variable in (folder / "environ").read_bytes().split(b"\0"):
        if variable.startswith(b"WINEPREFIX="):
            return os.fsdecode(variable.partition(b"=")[2]).rstrip("/")
    return None


def running(games: list[Game], proc: Path = Path("/proc")) -> dict[str, list[int]]:
    """The processes of each game that runs, by the game's key. /proc is read once for all of them."""
    places = {}
    for game in games:
        if game.prefix:
            for prefix in (game.prefix, game.prefix.resolve()):     # umu-run follows Bazzite's /home link
                places[str(prefix)] = places[f"{prefix}/pfx"] = game.key
    found: dict[str, list[int]] = {}

    def match(_name: str, folder: Path) -> bool:
        key = places.get(_prefix(folder) or "")
        if key:
            found.setdefault(key, []).append(int(folder.name))
        return False

    processes.find(match, proc)
    return found


def _game(pids: list[int], proc: Path) -> list[int]:
    """The game's own processes, without the wrapper's."""
    def writer(pid: int) -> bool:
        try:
            return (proc / str(pid) / "comm").read_text().strip() in WRITERS
        except OSError:
            return True
    return [pid for pid in pids if not writer(pid)]


def stop(pids: list[int], proc: Path = Path("/proc")) -> None:
    """Ends the game's processes at once, without saving. The wrapper stays to write how it ended."""
    processes.end(_game(pids, proc), proc)


def pause(pids: list[int], on: bool, proc: Path = Path("/proc"), kill: Callable[[int, int], None] = os.kill) -> None:
    """Holds every process of the game where it is, or lets them go on. A held game keeps its memory."""
    for pid in _game(pids, proc):
        try:
            kill(pid, signal.SIGSTOP if on else signal.SIGCONT)
        except (ProcessLookupError, PermissionError):
            continue


def paused(pids: list[int], proc: Path = Path("/proc")) -> bool:
    """Whether the game is held: the kernel shows a held process as T."""
    def held(pid: int) -> bool:
        try:
            return (proc / str(pid) / "stat").read_text().rsplit(")", 1)[1].split()[0] == "T"
        except (OSError, IndexError):
            return False
    return any(held(pid) for pid in _game(pids, proc))
