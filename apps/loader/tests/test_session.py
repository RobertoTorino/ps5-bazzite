# SPDX-License-Identifier: GPL-3.0-or-later
"""PS and Options held on a controller, from its events, and the end of the listener with the game."""

from __future__ import annotations

import os
import sys

import samples

from game_loader import session
from game_loader.session import BTN_MODE, BTN_SOUTH, BTN_START, EV_KEY, EVENT, Pads


def device(root, name, *codes):
    """An input device with the keys *codes*, as sysfs shows them."""
    value = sum(1 << code for code in codes)
    words = []
    while value:
        words.append(f"{value & (1 << 64) - 1:x}")
        value >>= 64
    samples.put(root / name / "device/capabilities/key", " ".join(reversed(words)) + "\n")


def pads(tmp_path, clock):
    device(tmp_path / "input", "event3", BTN_SOUTH, BTN_START, BTN_MODE)
    device(tmp_path / "input", "event4", BTN_SOUTH)
    os.makedirs(tmp_path / "dev")
    os.mkfifo(tmp_path / "dev/event3")
    found = Pads(tmp_path / "input", tmp_path / "dev", lambda: clock[0])
    found.scan()
    return found, os.open(tmp_path / "dev/event3", os.O_WRONLY)


def press(found, pipe, code, value):
    os.write(pipe, EVENT.pack(0, 0, EV_KEY, code, value))
    found.read(found.open["event3"])


def test_both_held_for_a_second_count_once(tmp_path):
    clock = [0.0]
    found, pipe = pads(tmp_path, clock)
    assert list(found.open) == ["event3"]                   # a device without a PS button is no controller
    press(found, pipe, BTN_MODE, 1)
    clock[0] = 5.0
    assert not found.held() and found.due() == session.SCAN
    press(found, pipe, BTN_START, 1)
    assert not found.held() and found.due() == session.HELD
    clock[0] = 6.0
    assert found.held() and not found.held()
    press(found, pipe, BTN_START, 0)
    press(found, pipe, BTN_START, 1)
    clock[0] = 6.5
    press(found, pipe, BTN_MODE, 0)                         # let go too soon
    clock[0] = 9.0
    assert not found.held()
    os.close(pipe)


def test_a_controller_that_goes_is_let_go(tmp_path):
    found, pipe = pads(tmp_path, [0.0])
    os.close(pipe)
    found.read(found.open["event3"])
    assert found.open == {} and found.since == {}


def test_it_ends_with_the_game_and_keeps_the_apps_python_to_itself(tmp_path, monkeypatch):
    monkeypatch.setenv("PYTHONPATH", "/app")
    monkeypatch.setattr(session, "controllers", lambda _root: set())
    code = "import os, sys; sys.exit(3 if 'PYTHONPATH' not in os.environ else 4)"
    assert session.main(["-", str(tmp_path), sys.executable, "-c", code]) == 3


def test_the_buttons_hold_the_game_and_let_it_go_on(tmp_path, monkeypatch):
    sent, held = [], []
    monkeypatch.setattr(session.run, "running", lambda games: {"game": [7]} if games[0].prefix == tmp_path else {})
    monkeypatch.setattr(session.run, "paused", lambda _pids: bool(held))
    monkeypatch.setattr(session.run, "pause", lambda pids, on: sent.append((pids, on)))
    session.toggle(tmp_path)
    held.append(1)
    session.toggle(tmp_path)
    assert sent == [([7], True), ([7], False)]
