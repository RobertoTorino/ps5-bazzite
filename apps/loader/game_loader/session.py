# SPDX-License-Identifier: GPL-3.0-or-later
"""Runs beside a game, from its start to its end: python -m game_loader.session <lock> <prefix> <command...>. It keeps
the lock check.py gave it, a file descriptor or "-", starts the command and listens to the controllers. Holding PS and Options for a second holds the game where it is, and once more
lets it go on, without the window (owner, 19-12-2026).

It takes almost nothing from the game. The kernel passes on only those two buttons (EVIOCSMASK), so the sticks don't wake
it. A controller is found by its buttons, never by a name."""

from __future__ import annotations

import ctypes
import fcntl
import os
import select
import struct
import subprocess
import sys
import time
from collections.abc import Callable
from pathlib import Path

from ps5_core.umu import Game

from . import run

EV_KEY, EV_ABS, EV_MSC = 0x01, 0x03, 0x04
BTN_SOUTH, BTN_START, BTN_MODE = 0x130, 0x13B, 0x13C    # A or Cross, Start or Options, Home or PS
HOLD = {BTN_START, BTN_MODE}
CODES = {EV_KEY: 0x300, EV_ABS: 0x40, EV_MSC: 0x08}     # how many codes a type has
EVENT = struct.Struct("llHHi")                          # struct input_event: time, type, code, value
MASK = struct.Struct("IIQ")                             # struct input_mask: type, size, address
EVIOCSMASK = 0x40104593
HELD = 1.0                                              # s both are down
SCAN = 3.0                                              # s between looks for a controller that came later
INPUT, DEV = Path("/sys/class/input"), Path("/dev/input")


def buttons(event: str, root: Path = INPUT) -> set[int]:
    """The key codes an input device has, from the bitmap in sysfs (words of the machine's long, highest first)."""
    try:
        words = (root / event / "device" / "capabilities" / "key").read_text().split()
        values = [int(word, 16) for word in reversed(words)]
    except (OSError, ValueError):
        return set()
    bits = 8 * struct.calcsize("l")
    return {place * bits + bit for place, value in enumerate(values) for bit in range(bits) if value >> bit & 1}


def controllers(root: Path = INPUT) -> set[str]:
    return {path.name for path in root.glob("event*") if HOLD | {BTN_SOUTH} <= buttons(path.name, root)}


def only_the_two(fd: int) -> None:
    """Lets the kernel keep every other event of a controller to itself."""
    for kind, count in CODES.items():
        wanted = bytearray(count // 8)
        for code in HOLD if kind == EV_KEY else ():
            wanted[code // 8] |= 1 << code % 8
        mask = ctypes.create_string_buffer(bytes(wanted), len(wanted))
        try:
            fcntl.ioctl(fd, EVIOCSMASK, MASK.pack(kind, len(wanted), ctypes.addressof(mask)))
        except OSError:                                 # it then reads them all: the same, with more work
            return


class Pads:
    """The controllers, and since when one of them holds both buttons."""

    def __init__(self, root: Path = INPUT, dev: Path = DEV, clock: Callable[[], float] = time.monotonic) -> None:
        self.root, self.dev, self.clock = root, dev, clock
        self.open: dict[str, int] = {}
        self.down: dict[str, set[int]] = {}
        self.since: dict[str, float] = {}               # gone once it counted, until both are let go and held again
        self.seen: set[str] = set()

    def scan(self) -> None:
        here = {path.name for path in self.root.glob("event*")}
        if here == self.seen:
            return
        self.seen = here
        found = controllers(self.root)
        for name in set(self.open) - found:
            self.drop(name)
        for name in found - set(self.open):
            try:
                self.open[name] = os.open(self.dev / name, os.O_RDONLY | os.O_NONBLOCK)
            except OSError:                             # its permissions come a moment later: the next scan
                self.seen = set()
                continue
            only_the_two(self.open[name])
            self.down[name] = set()

    def drop(self, name: str) -> None:
        os.close(self.open.pop(name))
        self.down.pop(name, None)
        self.since.pop(name, None)

    def read(self, fd: int) -> None:
        name = next(name for name, its in self.open.items() if its == fd)
        try:
            data = os.read(fd, EVENT.size * 64)
        except BlockingIOError:
            return
        except OSError:                                 # it was disconnected
            data = b""
        if not data:
            self.drop(name)
            self.seen = set()
            return
        for _s, _us, kind, code, value in EVENT.iter_unpack(data[:len(data) // EVENT.size * EVENT.size]):
            if kind != EV_KEY or code not in HOLD:
                continue
            (self.down[name].add if value else self.down[name].discard)(code)
            if self.down[name] != HOLD:
                self.since.pop(name, None)
            elif value == 1:
                self.since[name] = self.clock()

    def due(self) -> float:
        """Seconds until the next thing to do: both held long enough, or a scan."""
        return max(0.0, min([SCAN, *(since + HELD - self.clock() for since in self.since.values())]))

    def held(self) -> bool:
        """Both were held long enough, once."""
        ready = [name for name, since in self.since.items() if self.clock() - since >= HELD]
        for name in ready:
            del self.since[name]
        return bool(ready)


def toggle(prefix: Path) -> None:
    """Holds the game, or lets it go on."""
    for pids in run.running([Game("game", "", "", None, prefix)]).values():
        run.pause(pids, not run.paused(pids))


def main(arguments: list[str]) -> int:
    lock, prefix, command = arguments[0], Path(arguments[1]), arguments[2:]
    if lock != "-":
        os.set_inheritable(int(lock), False)            # ours alone: it goes when this process ends
    # The app's own Python folders are not the game's: umu-run is a Python program too.
    game = subprocess.Popen(command, env={name: value for name, value in os.environ.items() if name != "PYTHONPATH"})
    ended, pads = os.pidfd_open(game.pid), Pads()
    while True:
        pads.scan()
        ready, _, _ = select.select([ended, *pads.open.values()], [], [], pads.due())
        if ended in ready:
            return game.wait()
        for fd in ready:
            pads.read(fd)
        if pads.held():
            toggle(prefix)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
