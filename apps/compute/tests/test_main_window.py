# SPDX-License-Identifier: GPL-3.0-or-later
"""The window opens offscreen, shows the driver's count and the map, and reads the registers through a fake session.
The kernel log's lines are the ones our PS5 printed on 13-12-2026."""

from __future__ import annotations

import pytest

from compute_units import main_window, units
from compute_units.session import ScriptSession
from compute_units.widgets import SudoDialog

from test_units import LAYOUT_36, LAYOUT_40, UNLOCK_3

SCRIPT = "/opt/test/ps5-compute-units.sh"


@pytest.fixture
def board(monkeypatch):
    """What the kernel log and sysfs say: a stock boot unless a test changes it."""
    state = {"log": LAYOUT_36, "mode": "0"}
    monkeypatch.setattr(units, "read", lambda: units.parse(state["log"], state["mode"]))
    return state


@pytest.fixture
def runs(monkeypatch):
    calls = []

    def start(self, args, block_sleep=False):
        calls.append(list(args))
        self._running = True
    monkeypatch.setattr(ScriptSession, "start", start)
    return calls


def window():
    return main_window.MainWindow(SCRIPT)


def boxes(w):
    return [box.value.text() for box in w.boxes]


def read(w, live="0x1f,0x0f,0x1f,0x0f", code=0):
    """The script reads and ends."""
    w._on_notice(["scan", "layout", "2", "2", "5"])
    w._on_notice(["scan", "live", live])
    w.session._running = False
    w._on_finished(code)


def test_the_header(qapp, board):
    w = window()
    assert w.windowTitle().startswith("PS5 Compute Units")
    assert [box.caption.text() for box in w.boxes] == ["CUs on", "CUs locked", "Unlock at boot"]


def test_stock_the_count_without_a_password(qapp, board):
    w = window()
    assert "36 of 40 CUs" in w.state.text()
    assert boxes(w) == ["36", "4", "Off"]
    assert w.cu_map.states == [["unknown"] * 5] * 4
    assert w.read_pill.isEnabled() and w.read_pill.caption.text() == "With your password"
    assert "Click <b>Read</b>" in w.hint.text() and "GPU CU Unlock in PS5 Quickfix" in w.hint.text()


def test_the_switch_on_shows_the_map_without_a_password(qapp, board):
    board.update(log=UNLOCK_3 + LAYOUT_40, mode="3")
    w = window()
    assert "40 of 40 CUs" in w.state.text() and boxes(w) == ["40", "0", "On"]
    assert w.cu_map.states == [["on"] * 5] * 4
    assert "0x1f" in w.cu_map.masks[1].text() and "11111" in w.cu_map.masks[1].text()
    assert not w.read_pill.isEnabled() and w.read_pill.caption.text() == "Not needed"
    assert w.hint.text() == "Read from the GPU driver, without a password. Nothing is changed."


def test_read_shows_which_wgp_is_locked(qapp, board, runs):
    w = window()
    w.read_pill.click()
    assert runs == [["--scan"]] and not w.read_pill.isEnabled()
    read(w)
    assert w.cu_map.states[0] == ["on"] * 5
    assert w.cu_map.states[1] == ["on", "on", "on", "on", "locked"]
    assert "0x0f" in w.cu_map.masks[1].text() and "01111" in w.cu_map.masks[1].text()
    assert w.hint.text().startswith("The count is the GPU driver's. The map was read from the GPU's registers.")
    w.refresh_button.click()                        # a refresh keeps the read
    assert w.cu_map.states[1][4] == "locked"


def test_a_read_that_does_not_match_the_count_is_not_shown(qapp, board, runs):
    w = window()
    w.read_pill.click()
    read(w, live="0x1f,0x1f,0x1f,0x1f")
    assert w.cu_map.states == [["unknown"] * 5] * 4
    assert w.hint.text().startswith("The registers don't match the GPU driver's count")


def test_a_read_that_fails(qapp, board, runs):
    w = window()
    w.read_pill.click()
    w._on_line("ERROR: umr not found. Install it: sudo rpm-ostree install umr, then restart.")
    w.session._running = False
    w._on_finished(1)
    assert w.hint.text() == "The read stopped: umr not found. Install it: sudo rpm-ostree install umr, then restart."
    assert w.read_pill.isEnabled()


def test_the_password_goes_to_sudo(qapp, board, runs, monkeypatch):
    w = window()
    sent = []
    w.session.send = sent.append
    w.session.cancel = lambda: sent.append("cancel")
    monkeypatch.setattr(SudoDialog, "ask", classmethod(lambda cls, parent, message="": "secret"))
    w._on_password()
    monkeypatch.setattr(SudoDialog, "ask", classmethod(lambda cls, parent, message="": None))
    w._on_password()
    assert sent == ["secret", "cancel"]


def test_no_count_in_the_log(qapp, board):
    board.update(log="", mode=None)
    w = window()
    assert "could not be read" in w.state.text()
    assert boxes(w) == ["—", "—", "No switch"]
    assert w.cu_map.isHidden() and not w.read_pill.isEnabled()
