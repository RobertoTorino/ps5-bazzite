# SPDX-License-Identifier: GPL-3.0-or-later
"""The slow wave lines of Gunmetal Waves (owner, 14-12-2026): on the portal's view alone, still while its window is
not active, and nowhere in a theme without them."""

from __future__ import annotations

import pytest
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import QDialog, QMainWindow, QWidget

from ps5_core import theme, waves, widgets
from ps5_core.app import switch_theme


def lit(widget: QWidget) -> int:
    """The pixels of *widget*, every fourth one each way, that are not the window's color."""
    image = widget.grab().toImage()
    window = QColor(theme.GUNMETAL.window).rgb()
    return sum(1 for y in range(0, image.height(), 4) for x in range(0, image.width(), 4)
               if image.pixel(x, y) != window)


@pytest.fixture
def wave_theme(qapp):
    before = widgets.current_theme()
    switch_theme(theme.THEMES["gunmetal-waves"])
    yield
    switch_theme(before)


def window(with_waves: bool) -> tuple[QMainWindow, waves.WaveSurface | None]:
    """A window covered by a view, with the waves on it as the portal's, or without."""
    win = QMainWindow()
    win.resize(640, 400)
    page = QWidget()
    page.setAutoFillBackground(True)
    win.setCentralWidget(page)
    return win, waves.WaveSurface(page) if with_waves else None


def test_only_the_view_has_them(wave_theme, qapp):
    """Only the portal's main view (owner, 14-12-2026): an app's window or a dialog looks as in Gunmetal."""
    win, _ = window(True)
    assert lit(win) > 1000                                  # the lines and their glow
    plain, _ = window(False)
    assert lit(plain) == 0 and lit(QDialog()) == 0


@pytest.mark.parametrize("name", ["gunmetal", "silver", "warm"])
def test_a_theme_without_waves_draws_none(qapp, name):
    before = widgets.current_theme()
    try:
        switch_theme(theme.THEMES[name])
        win, surface = window(True)
        plain, _ = window(False)
        assert surface.look() is None
        assert win.grab().toImage() == plain.grab().toImage()
    finally:
        switch_theme(before)


def test_a_view_with_a_wallpaper_has_none(wave_theme, qapp):
    win, surface = window(True)
    surface.set_shown(False)
    assert lit(win) == 0
    surface.set_shown(True)
    assert lit(win) > 1000


def test_still_while_the_window_is_not_active(wave_theme, qapp):
    """The still picture: no frames while the window does not have the focus, and the same picture each paint."""
    win, surface = window(True)
    assert not win.isActiveWindow()                         # offscreen, no window of the app is active
    surface.timer.start(100)
    surface.refresh()
    assert not surface.timer.isActive()
    first = win.grab().toImage()
    assert win.grab().toImage() == first
    surface.clock += 7.5                                    # as if it had moved on while it had the focus
    assert win.grab().toImage() != first


def test_frames_only_while_the_window_has_the_focus(wave_theme, qapp):
    """Frames while the view's window is active in a theme with waves; none in another theme or once another window,
    as a game, has the focus."""
    win, surface = window(True)
    win.show()
    win.activateWindow()
    qapp.processEvents()
    try:
        assert win.isActiveWindow() and surface.timer.isActive()
        switch_theme(theme.THEMES["silver"])
        qapp.processEvents()
        assert not surface.timer.isActive()
        switch_theme(theme.THEMES["gunmetal-waves"])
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


def test_frames_after_a_theme_with_the_same_palette(wave_theme, qapp):
    """From Gunmetal the frames start too (owner, 15-12-2026: the waves stood still). The two have the
    same palette, so Qt sends no PaletteChange."""
    win, surface = window(True)
    win.show()
    win.activateWindow()
    try:
        switch_theme(theme.THEMES["gunmetal"])
        surface.refresh()
        qapp.processEvents()
        assert win.isActiveWindow() and not surface.timer.isActive()
        switch_theme(theme.THEMES["gunmetal-waves"])
        qapp.processEvents()
        assert surface.timer.isActive()
    finally:
        win.close()


def test_the_cross_section_is_one_column_of_glow(qapp):
    """A line is its cross-section stamped along the wave: one column wide, brightest in the middle, without the rows
    too faint to show."""
    look = theme.WAVES
    strip = waves.section(look, theme.ORANGE).toImage()
    assert strip.width() == look.column
    alphas = [strip.pixelColor(look.column // 2, y).alpha() for y in range(strip.height())]
    assert min(alphas) >= look.faint
    peak = [y for y, alpha in enumerate(alphas) if alpha == max(alphas)]          # the bright line, a few rows
    assert abs((peak[0] + peak[-1]) / 2 - (strip.height() - 1) / 2) <= 1
    assert alphas[: peak[0] + 1] == sorted(alphas[: peak[0] + 1])               # it fades out from the middle
    assert strip.height() < look.glow[0][0] * look.thickness                    # the faint rows are left out


def test_a_paint_of_part_of_the_view_draws_that_part(wave_theme, qapp):
    """A label's repaint draws only the columns under it: the same pixels there as a full paint."""
    win, _ = window(True)
    full = win.grab().toImage()
    part = win.grab(win.rect().adjusted(200, 100, -200, -100)).toImage()
    assert part == full.copy(200, 100, part.width(), part.height())
