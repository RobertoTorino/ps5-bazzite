# SPDX-License-Identifier: GPL-3.0-or-later
"""Before a game (owner, 19-12-2026): what else runs that the game can do without, and closing it. Nothing is closed
that is not checked in the dialog. A program gets the same signal as when you log out, and Steam its own command.

Nexus Flight Recorder stops for the game and starts again after it. One helper with the system's rights does both, so
the password is asked once. It waits for a lock that session.py holds as long as the game runs. The kernel lets go of
the lock however the game, the app or session.py ends."""

from __future__ import annotations

import fcntl
import os
import subprocess
from pathlib import Path

from ps5_core.full.before import CANCEL, CLOSE, KEY, PLAY, CheckDialog, close, still_open  # noqa: F401

from . import APP_ID, memory
from .memory import Program

RECORDER = "nexus-flight-recorder.service"
RECORDER_NAME = "Nexus Flight Recorder"
SYSTEM = Path("/sys/fs/cgroup/system.slice")
# Run as root by pkexec: stops the recorder, waits for the lock, starts it again
_HELPER = 'systemctl stop "$1" || exit 1; ( exec 9<"$2" && flock 9 ); systemctl start "$1"'


def recorder_runs(system: Path = SYSTEM) -> bool:
    return (system / RECORDER).is_dir()


def found(system: Path = SYSTEM) -> list[Program]:
    """What to ask about, the recorder last."""
    programs = memory.programs()
    if recorder_runs(system):
        programs.append(Program(RECORDER, RECORDER_NAME, True))
    return programs


def worth_asking(programs: list[Program]) -> bool:
    """A large program with perhaps unsaved work in it is no reason to ask by itself."""
    return any(program.closes for program in programs)


def take_lock(folder: Path | None = None) -> int:
    """The lock's file descriptor, for session.py to keep."""
    folder = folder or Path(os.environ.get("XDG_RUNTIME_DIR") or f"/run/user/{os.getuid()}")
    lock = os.open(lock_file(folder), os.O_RDWR | os.O_CREAT, 0o600)
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        os.close(lock)
        raise
    return lock


def lock_file(folder: Path | None = None) -> Path:
    return (folder or Path(os.environ.get("XDG_RUNTIME_DIR") or f"/run/user/{os.getuid()}")) / f"{APP_ID}.lock"


def stop_recorder() -> subprocess.Popen:
    return subprocess.Popen(["pkexec", "/bin/sh", "-c", _HELPER, "sh", RECORDER, str(lock_file())],
                            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                            start_new_session=True)
