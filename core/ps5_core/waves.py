# SPDX-License-Identifier: GPL-3.0-or-later
"""Slow wave lines behind the portal's view, in a theme with waves (theme.WaveLook; owner, 14-12-2026: Gunmetal
Waves, only on the portal's main view, not in the apps).

Each line's glow is drawn once, as its cross-section: the layered strokes on a straight piece one column wide. Each
frame stamps it along the wave, a column at a time, with one drawPixmapFragments call a line. A frame at 1920 x 1080
takes about 5 ms that way, where stroking the glow took over 500 ms (owner, 14-12-2026: as little GPU as possible).

WaveSurface(widget) draws them on that one widget, under its own painting. Frames come look.fps a second, only while
its window has the focus. A game, another window or a minimize takes the focus and stops them, and the widget keeps
its last frame as a still picture. Nothing else is filtered or drawn: an app without a WaveSurface pays nothing."""

from __future__ import annotations

import math
import time

from PyQt6.QtCore import QEvent, QLineF, QObject, QPointF, QRect, QRectF, Qt, QTimer
from PyQt6.QtGui import QColor, QImage, QPainter, QPen, QPixmap
from PyQt6.QtWidgets import QApplication, QWidget

from .theme import WaveLook
from .widgets import current_theme


def section(look: WaveLook, colour: str) -> QPixmap:
    """A line's cross-section, one column wide: its glow's strokes and the bright line in the middle, at the look's
    opacity, without the rows fainter than look.faint."""
    height = int(look.glow[0][0] * look.thickness) + 4
    image = QImage(look.column, height, QImage.Format.Format_ARGB32_Premultiplied)
    image.fill(Qt.GlobalColor.transparent)
    painter = QPainter(image)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setOpacity(look.opacity)
    line = QLineF(-50, height / 2, look.column + 50, height / 2)    # past both ends: no caps in the column
    for width, alpha in look.glow:
        stroke = QColor(colour)
        stroke.setAlphaF(alpha)
        painter.setPen(QPen(stroke, width * look.thickness))
        painter.drawLine(line)
    center = QColor(colour).lighter(look.center_lighter)
    center.setAlphaF(look.center_alpha)
    painter.setPen(QPen(center, look.center * look.thickness))
    painter.drawLine(line)
    painter.end()
    rows = [y for y in range(height) if image.pixelColor(look.column // 2, y).alpha() >= look.faint]
    if not rows:
        return QPixmap()
    return QPixmap.fromImage(image.copy(0, rows[0], look.column, rows[-1] - rows[0] + 1))


class WaveSurface(QObject):
    """The waves of the theme the widgets draw with, on *widget*, under its own painting. set_shown(False) leaves it
    plain, as the portal's view with a wallpaper."""

    def __init__(self, widget: QWidget):
        super().__init__(widget)
        self.widget = widget
        self.shown = True
        self.clock = 0.0                        # seconds the waves have moved, only while the window was active
        self.last = time.monotonic()
        self.sections: dict[tuple[WaveLook, str], QPixmap] = {}
        self.columns: dict[tuple[int, int, int], list] = {}    # (column, width, section height): a stamp a column
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        widget.installEventFilter(self)
        app = QApplication.instance()
        if app is not None:
            app.focusWindowChanged.connect(self.refresh)

    def look(self) -> WaveLook | None:
        """The waves to draw: the theme's, while shown."""
        return current_theme().waves if self.shown else None

    def set_shown(self, on: bool) -> None:
        self.shown = on
        self.refresh()
        self.widget.update()

    def eventFilter(self, obj: QObject, event: QEvent) -> bool:  # noqa: N802 (Qt override)
        if event.type() == QEvent.Type.Paint:
            look = self.look()
            if look is not None:
                if not self.timer.isActive():   # from a theme with the same palette no PaletteChange comes
                    self.refresh()
                painter = QPainter(self.widget)
                self.draw(painter, look, self.widget.width(), self.widget.height(), self.clock, event.rect())
                painter.end()
        elif event.type() == QEvent.Type.PaletteChange:     # another theme (switch_theme): frames, or none
            self.refresh()
        return False

    def draw(self, painter: QPainter, look: WaveLook, width: int, height: int, seconds: float, rect: QRect) -> None:
        """The waves of *look* on a *width* x *height* area at *seconds*: only the columns and lines *rect* meets."""
        first, last = max(0, rect.left() // look.column), rect.right() // look.column + 1
        shift = 2 * math.pi * seconds / look.period
        reach = (look.rise + look.swell) * height
        for colour, waves, phase, share in look.lines:
            pixmap = self.section_for(look, colour)
            middle = height * share
            half = pixmap.height() / 2
            if pixmap.isNull() or middle + reach + half < rect.top() or middle - reach - half > rect.bottom():
                continue
            shown = self.stamps(look.column, width, pixmap.height())[first:last]
            for stamp in shown:
                k = 2 * math.pi * waves * stamp.x / width
                stamp.y = (middle + look.rise * height * math.sin(k + phase + shift)
                           + look.swell * height * math.sin(0.5 * k - 0.7 * shift))
            painter.drawPixmapFragments(shown, pixmap)

    def section_for(self, look: WaveLook, colour: str) -> QPixmap:
        key = (look, colour)
        if key not in self.sections:
            self.sections[key] = section(look, colour)
        return self.sections[key]

    def stamps(self, column: int, width: int, height: int) -> list:
        """A stamp of a *height* high section for each column across *width*, made once for the width; each line
        moves them up and down. A few widths are kept, for a window that is resized."""
        key = (column, width, height)
        if key not in self.columns:
            if len(self.columns) >= 16:
                self.columns.clear()                # widths a resized window passed: the old stamps go
            source = QRectF(0, 0, column, height)
            self.columns[key] = [QPainter.PixmapFragment.create(QPointF(x + column / 2, 0), source)
                                 for x in range(0, width, column)]
        return self.columns[key]

    def tick(self) -> None:
        """The next frame; none once the window lost the focus or the waves are gone."""
        now = time.monotonic()
        self.clock += now - self.last
        self.last = now
        if self.look() is None or not self.widget.window().isActiveWindow():
            self.timer.stop()
            return
        self.widget.update()

    def refresh(self, *_) -> None:
        """Frames while the widget's window has the focus and the waves are shown; the still picture otherwise."""
        look = self.look()
        if look is None or not self.widget.window().isActiveWindow():
            self.timer.stop()
        elif not self.timer.isActive():
            self.last = time.monotonic()
            self.timer.start(1000 // look.fps)
