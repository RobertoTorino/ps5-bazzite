# SPDX-License-Identifier: GPL-3.0-or-later
"""The drifting particles of Particles II (owner, 16-12-2026): in different sizes, they follow the controller's
motion, and stop with the focus as the falling ones do."""

from __future__ import annotations

import pytest
from PyQt6.QtWidgets import QMainWindow, QWidget

from ps5_core import drift, theme, widgets
from ps5_core.app import switch_theme


@pytest.fixture
def gunmetal(qapp):
    before = widgets.current_theme()
    switch_theme(theme.THEMES["gunmetal"])
    yield
    switch_theme(before)


def window(motion=None) -> tuple[QMainWindow, drift.DriftSurface]:
    win = QMainWindow()
    win.resize(640, 400)
    page = QWidget()
    page.setAutoFillBackground(True)
    win.setCentralWidget(page)
    win.grab()                                      # the page gets its size
    return win, drift.DriftSurface(page, motion=motion)


def moved(surface, turn) -> list[tuple[drift.Drifter, float, float]]:
    """How far each particle goes in a hundredth of a second while the controller turns so; those that came back at
    the other side left out."""
    surface.motion = lambda: turn
    surface.move(theme.DRIFT, 0)
    before = [(p.x, p.y) for p in surface.particles]
    surface.move(theme.DRIFT, 0.01)
    steps = [(p, p.x - x, p.y - y) for p, (x, y) in zip(surface.particles, before)]
    return [step for step in steps if abs(step[1]) < 100 and abs(step[2]) < 100]


def test_only_once_shown_and_in_gunmetal_alone(gunmetal, qapp):
    """Nothing until the pill turns them on, and nothing in another theme."""
    win, surface = window()
    assert surface.look() is None
    win.grab()
    assert surface.particles == []
    surface.set_shown(True)
    assert surface.look() is theme.DRIFT
    win.grab()
    assert len(surface.particles) == max(20, surface.widget.width() * surface.widget.height() // theme.DRIFT.density)
    for name in ("gunmetal-waves", "silver", "warm"):
        switch_theme(theme.THEMES[name])
        assert surface.look() is None


def test_they_come_in_different_sizes(gunmetal, qapp):
    """A picture for each size, each wider than the one before; the view shows several of them."""
    _win, surface = window()
    widths = [p.width() for p in surface.pictures_for(theme.DRIFT)]
    assert len(widths) == len(theme.DRIFT.sizes) == 8 and widths[0] < widths[3] < widths[-1]
    surface.move(theme.DRIFT, 0)
    assert len({p.size for p in surface.particles}) >= 4


def test_they_drift_without_a_controller(gunmetal, qapp):
    """Without a motion sensor each goes its own slow way."""
    _win, surface = window()
    steps = moved(surface, drift.STILL)
    assert all(0 < (x * x + y * y) ** 0.5 <= theme.DRIFT.speed[1] * 0.01 + 1e-6 for _p, x, y in steps)
    assert {x > 0 for _p, x, _y in steps} == {True, False}


@pytest.mark.parametrize("turn, axis, sign", [((0, -3, 0), 1, 1), ((0, 3, 0), 1, -1),
                                              ((3, 0, 0), 2, -1), ((-3, 0, 0), 2, 1)])
def test_they_follow_the_controller(gunmetal, qapp, turn, axis, sign):
    """Turned right or left, tilted up or down: they all go the same way, a big one further than a small one."""
    _win, surface = window()
    steps = moved(surface, turn)
    assert steps and all(step[axis] * sign > 0 for step in steps)
    small, big = min(steps, key=lambda s: s[0].size), max(steps, key=lambda s: s[0].size)
    assert abs(big[axis]) > abs(small[axis])


def test_a_roll_turns_them_around_the_middle(gunmetal, qapp):
    """Rolled counterclockwise: those right of the middle go up, those left of it go down."""
    _win, surface = window()
    middle = surface.widget.width() / 2
    steps = [s for s in moved(surface, (0, 0, 6)) if abs(s[0].x - middle) > 150]
    assert steps and all((y < 0) == (p.x > middle) for p, _x, y in steps)


def test_the_push_fades_and_they_stay_on_the_view(gunmetal, qapp):
    """They glide on after the turn, slower and slower; one that leaves comes back at the other side."""
    _win, surface = window(motion=lambda: (0, 5, 0))
    surface.move(theme.DRIFT, 0.05)
    surface.motion = lambda: drift.STILL
    pushes = []
    for _ in range(100):
        surface.move(theme.DRIFT, 0.05)
        pushes.append(surface.push[1])
    assert pushes[0] > 4 and pushes == sorted(pushes, reverse=True) and pushes[-1] < 0.01
    room = 2 * theme.DRIFT.sizes[-1][0]
    assert all(-room <= p.x <= surface.widget.width() + room and -room <= p.y <= surface.widget.height() + room
               for p in surface.particles)


def test_a_game_stops_them(gunmetal, qapp):
    """Frames, and questions to the motion sensor, only while the window has the focus, as the falling ones."""
    asked = []
    win, surface = window(motion=lambda: asked.append(1) or drift.STILL)
    surface.set_shown(True)
    win.show()
    win.activateWindow()
    qapp.processEvents()
    other = QMainWindow()
    try:
        assert surface.timer.isActive() and surface.timer.interval() == 1000 // theme.DRIFT.fps
        other.show()
        other.activateWindow()
        qapp.processEvents()
        assert not surface.timer.isActive()
        asked.clear()
        before = [(p.x, p.y) for p in surface.particles]
        surface.tick()
        assert not asked and [(p.x, p.y) for p in surface.particles] == before
    finally:
        other.close()
        win.close()
