# SPDX-License-Identifier: GPL-3.0-or-later
"""The falling particles (owner, 14-12-2026): only where shown, in plain Gunmetal alone, still while the window is
not active, at 20 frames a second while it is."""

from __future__ import annotations

import pytest
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import QMainWindow, QWidget

from ps5_core import particles, theme, widgets
from ps5_core.app import switch_theme


def lit(widget: QWidget) -> int:
    """The pixels of *widget*, every second one each way, that are not the window's color."""
    image = widget.grab().toImage()
    window = QColor(theme.GUNMETAL.window).rgb()
    return sum(1 for y in range(0, image.height(), 2) for x in range(0, image.width(), 2)
               if image.pixel(x, y) != window)


@pytest.fixture
def gunmetal(qapp):
    before = widgets.current_theme()
    switch_theme(theme.THEMES["gunmetal"])
    yield
    switch_theme(before)


def window() -> tuple[QMainWindow, particles.ParticleSurface]:
    """A window covered by a view with the particles on it, as the portal's."""
    win = QMainWindow()
    win.resize(640, 400)
    page = QWidget()
    page.setAutoFillBackground(True)
    win.setCentralWidget(page)
    return win, particles.ParticleSurface(page)


def test_only_once_shown(gunmetal, qapp):
    """Nothing until the pill turns them on; then the particles and their tails."""
    win, surface = window()
    assert surface.look() is None and lit(win) == 0
    surface.set_shown(True)
    assert surface.look() is theme.PARTICLES
    assert lit(win) > 100
    surface.set_shown(False)
    assert lit(win) == 0


@pytest.mark.parametrize("name", ["gunmetal-waves", "silver", "warm"])
def test_no_particles_in_another_theme(qapp, name):
    before = widgets.current_theme()
    try:
        switch_theme(theme.THEMES[name])
        win, surface = window()
        surface.set_shown(True)
        assert surface.look() is None and surface.particles == []
    finally:
        switch_theme(before)


def test_the_picture_is_a_head_under_a_long_tail(qapp):
    """The head glows brightest at the bottom; the tail above it is fainter, and longer than the picture is wide."""
    look = theme.PARTICLES
    pixmap, head = particles.picture(look, seed=1, scale=1.0)
    image = pixmap.toImage()
    middle = image.width() // 2
    assert pixmap.height() > 4 * pixmap.width()
    assert pixmap.height() >= look.tail[0]
    head_alpha = image.pixelColor(middle, int(head)).alpha()
    assert head_alpha > 200
    tail_alpha = max(image.pixelColor(x, int(head) - 60).alpha() for x in range(image.width()))
    assert 0 < tail_alpha < head_alpha


def test_they_fall_and_start_again_at_the_top(gunmetal, qapp):
    win, surface = window()
    surface.set_shown(True)
    surface.move(theme.PARTICLES, 0)
    page = surface.widget
    assert len(surface.particles) == max(8, page.width() * page.height() // theme.PARTICLES.density)
    before = [p.y for p in surface.particles]
    surface.move(theme.PARTICLES, 0.1)
    assert all(p.y > y for p, y in zip(surface.particles, before))
    surface.move(theme.PARTICLES, 60)                       # all of them far past the bottom
    assert all(p.y < 0 for p in surface.particles)


def test_frames_only_while_the_window_has_the_focus(gunmetal, qapp):
    """20 frames a second while the window is active and they show; none hidden, in another theme or once another
    window has the focus."""
    win, surface = window()
    surface.set_shown(True)
    win.show()
    win.activateWindow()
    qapp.processEvents()
    try:
        assert win.isActiveWindow() and surface.timer.isActive()
        assert surface.timer.interval() == 1000 // 20
        surface.set_shown(False)
        assert not surface.timer.isActive()
        surface.set_shown(True)
        switch_theme(theme.THEMES["silver"])
        qapp.processEvents()
        assert not surface.timer.isActive()
        switch_theme(theme.THEMES["gunmetal"])
        qapp.processEvents()
        assert surface.timer.isActive()
        other = QMainWindow()
        other.show()
        other.activateWindow()
        qapp.processEvents()
        assert other.isActiveWindow() and not surface.timer.isActive()
        other.close()
    finally:
        win.close()


def test_frames_after_a_theme_with_the_same_palette(gunmetal, qapp):
    """From Gunmetal Waves the frames start too (owner, 15-12-2026: the waves stood still). The two have the
    same palette, so Qt sends no PaletteChange."""
    win, surface = window()
    surface.set_shown(True)
    win.show()
    win.activateWindow()
    try:
        switch_theme(theme.THEMES["gunmetal-waves"])
        surface.refresh()
        qapp.processEvents()
        assert win.isActiveWindow() and not surface.timer.isActive()
        switch_theme(theme.THEMES["gunmetal"])
        qapp.processEvents()
        assert surface.timer.isActive()
    finally:
        win.close()


def test_still_while_inactive(gunmetal, qapp):
    """Without the focus a frame moves nothing: the view keeps its picture."""
    win, surface = window()
    surface.set_shown(True)
    first = win.grab().toImage()
    surface.tick()
    assert win.grab().toImage() == first
