# SPDX-License-Identifier: GPL-3.0-or-later
"""The view's symbols, drawn on a 64 x 64 grid as the portal's glyphs.py draws its own: no image files. Each is drawn
once for a color and then only copied to the screen."""

from __future__ import annotations

import math
from collections.abc import Callable

from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QColor, QIcon, QPainter, QPen, QPixmap, QPolygonF

GRID, PX = 64, 256
BOLD = 9                                # the lines of every symbol, as the portal's close symbol (owner, 19-12-2026)
Glyph = Callable[[QPainter, QColor], None]


def icon(glyph: Glyph, color: str) -> QIcon:
    pixmap = QPixmap(PX, PX)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.scale(PX / GRID, PX / GRID)
    _pen(painter, color, BOLD)
    glyph(painter, QColor(color))
    painter.end()
    return QIcon(pixmap)


def _pen(p: QPainter, color: QColor | str, width: float) -> None:
    p.setPen(QPen(QColor(color), width, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))


def _line(p: QPainter, *points: tuple[float, float]) -> None:
    p.drawPolyline(QPolygonF([QPointF(x, y) for x, y in points]))


def play(p: QPainter, color: QColor) -> None:
    p.setBrush(color)
    p.drawPolygon(QPolygonF([QPointF(19, 14), QPointF(19, 50), QPointF(50, 32)]))


def pause(p: QPainter, color: QColor) -> None:
    _pen(p, color, 12)
    _line(p, (21, 17), (21, 47))
    _line(p, (43, 17), (43, 47))


def stop(p: QPainter, color: QColor) -> None:
    p.setBrush(color)
    p.drawRect(QRectF(18, 18, 28, 28))


def add(p: QPainter, _color: QColor) -> None:
    _line(p, (32, 13), (32, 51))
    _line(p, (13, 32), (51, 32))


def remove(p: QPainter, _color: QColor) -> None:
    """A minus, not a waste bin: the game's files stay."""
    _line(p, (13, 32), (51, 32))


def refresh(p: QPainter, color: QColor) -> None:
    """Two arrows that chase each other around a circle."""
    for start in (25, 205):
        _pen(p, color, BOLD)
        p.drawArc(QRectF(13, 13, 38, 38), start * 16, 115 * 16)
        end = math.radians(start + 115)
        x, y = 32 + 19 * math.cos(end), 32 - 19 * math.sin(end)
        ahead, out = (-math.sin(end), -math.cos(end)), (math.cos(end), -math.sin(end))
        _pen(p, color, 3)
        p.setBrush(color)
        p.drawPolygon(QPolygonF([QPointF(x + 13 * ahead[0], y + 13 * ahead[1]), QPointF(x + 10 * out[0], y + 10 * out[1]),
                                 QPointF(x - 10 * out[0], y - 10 * out[1])]))
        p.setBrush(Qt.BrushStyle.NoBrush)


def info(p: QPainter, color: QColor) -> None:
    _line(p, (32, 30), (32, 50))
    _pen(p, color, 12)
    p.drawPoint(QPointF(32, 14))


def log(p: QPainter, color: QColor) -> None:
    """A page with lines."""
    _pen(p, color, 7)
    p.drawRoundedRect(QRectF(13, 10, 38, 44), 5, 5)
    for y, right in ((25, 41), (38, 35)):
        _line(p, (23, y), (right, y))


def leave(p: QPainter, _color: QColor) -> None:
    """A power sign: the app and the game end."""
    p.drawArc(QRectF(12, 14, 40, 40), 125 * 16, 290 * 16)
    _line(p, (32, 9), (32, 30))


def menu(p: QPainter, _color: QColor) -> None:
    for y in (15, 32, 49):
        _line(p, (13, y), (51, y))


def minimize(p: QPainter, _color: QColor) -> None:
    _line(p, (16, 32), (48, 32))


def close(p: QPainter, _color: QColor) -> None:
    _line(p, (16, 16), (48, 48))
    _line(p, (48, 16), (16, 48))


def camera(p: QPainter, color: QColor) -> None:
    _pen(p, color, 7)
    p.drawRoundedRect(QRectF(9, 20, 46, 32), 6, 6)
    p.drawEllipse(QRectF(24, 28, 16, 16))
    _line(p, (24, 13), (40, 13))


def save(p: QPainter, color: QColor) -> None:
    """An arrow into a tray."""
    _pen(p, color, 8)
    _line(p, (32, 11), (32, 37))
    _line(p, (20, 27), (32, 39), (44, 27))
    _line(p, (12, 42), (12, 53), (52, 53), (52, 42))


def view(p: QPainter, color: QColor) -> None:
    """A magnifying glass."""
    _pen(p, color, 8)
    p.drawEllipse(QRectF(12, 12, 28, 28))
    _line(p, (38, 38), (52, 52))


def edit(p: QPainter, color: QColor) -> None:
    """A pencil over a line."""
    _pen(p, color, 6)
    _line(p, (14, 38), (38, 14), (48, 24), (24, 48), (13, 49), (14, 38))
    _line(p, (36, 54), (52, 54))


def delete(p: QPainter, color: QColor) -> None:
    """A waste bin."""
    _pen(p, color, 7)
    _line(p, (11, 18), (53, 18))
    _line(p, (25, 10), (39, 10))
    _line(p, (17, 19), (20, 53), (44, 53), (47, 19))


def folder(p: QPainter, color: QColor) -> None:
    _pen(p, color, 7)
    _line(p, (11, 50), (11, 15), (27, 15), (33, 23), (53, 23), (53, 50), (11, 50))


def power(p: QPainter, _color: QColor) -> None:
    """Starts with the board."""
    p.drawArc(QRectF(13, 15, 38, 38), 125 * 16, 290 * 16)
    _line(p, (32, 9), (32, 30))


def clock(p: QPainter, color: QColor) -> None:
    _pen(p, color, 7)
    p.drawEllipse(QRectF(11, 11, 42, 42))
    _line(p, (32, 21), (32, 33), (41, 38))


def full(p: QPainter, _color: QColor) -> None:
    for corner in (((14, 26), (14, 14), (26, 14)), ((38, 14), (50, 14), (50, 26)),
                   ((50, 38), (50, 50), (38, 50)), ((26, 50), (14, 50), (14, 38))):
        _line(p, *corner)


def wiki(p: QPainter, color: QColor) -> None:
    _pen(p, color, 7)
    _line(p, (32, 18), (12, 13), (12, 46), (32, 51), (52, 46), (52, 13), (32, 18), (32, 51))


def check(p: QPainter, _color: QColor) -> None:
    _line(p, (14, 33), (27, 46), (50, 18))
