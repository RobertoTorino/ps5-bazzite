# SPDX-License-Identifier: GPL-3.0-or-later
"""The dashboard's view in the portal's Big Picture design (owner, 11-12-2026: the same structure as the portal): the
title and the line under it from the left edge, minimize and close at the top right, a white line, a strip of tabs
and big tiles. Nexus's colors stay (theme NEXUS): the portal's own colors are a suite's design, not Nexus's.

The sizes are the portal's default design (portal/ps5_portal/design.py), copied here: a development app imports
core only. tests/test_bigview.py fails when the two part."""

from __future__ import annotations

from dataclasses import dataclass

from PyQt6.QtCore import QPointF, QRect, QRectF, QSize, Qt
from PyQt6.QtGui import QColor, QFont, QFontMetrics, QIcon, QImage, QPainter, QPen, QPixmap
from PyQt6.QtWidgets import QAbstractButton

from ps5_core.theme import ORANGE, muted, outline
from ps5_core.widgets import current_theme


@dataclass(frozen=True)
class Size:
    """A size in px at full size, never below *least* at a smaller scale (the portal's design.Size)."""

    full: int
    least: int = 0

    def at(self, scale: float) -> int:
        return max(self.least, round(self.full * scale))


# The portal's design.py, by its names
FULL_HEIGHT = 1000              # a window this high or higher is drawn at full size, a lower one smaller
SMALLEST = 0.68                 # 1280 x 720, the screen of a handheld, is about this
MARGIN = 48                     # left and right
MARGIN_TOP, MARGIN_BOTTOM = 28, 20  # over the header and under the last row
ROW_GAP = 16                    # between the header, the line, the strip, the tiles and the output
HEADER_GAP = 12                 # between the parts of the title row
TITLE_FONT = Size(44)           # the dashboard's name
HINT_FONT = Size(18, 13)        # the line under the title: what the open tab is for
SYMBOL_PX = 78                  # minimize and close: a square this large, its glyph GLYPH_PX
GLYPH_PX = 56
SYMBOL_RADIUS = 16              # the frame with the focus or under the mouse
TAB_FONT = Size(24, 15)         # a tab's name
TAB_PAD = (10, 26)              # around a tab's name: top and bottom, left and right
TAB_RADIUS = 10                 # the corners of the open tab's frame
TAB_EDGE = Size(2, 1)           # the frame of the open tab
TAB_GAP = 6                     # between the tabs, not scaled
TILE_W = 244                    # a tile; its height follows what the tiles of its tab show
ICON_PX = 184                   # the icon on a tile
GAP = 20                        # between the tiles
TILE_RADIUS = 22                # the frame with the focus or under the mouse
ICON_TOP = 18                   # the icon's distance from the tile's top
TILE_BOTTOM = 14                # under the last line of a tile
REINSTALL_BADGE = 36            # the circle on the icon: here the ! of an app that changes the board
NAME_FONT = Size(22, 15)        # the name on its tile
NAME_GAP = 12                   # the name under the icon, one or two lines: its distance from the icon
STATE_FONT = Size(15, 12)       # the line under the name: a local app's version
STATE_H = 24                    # that line's height
KEYS_FONT = Size(24, 16)        # the line at the bottom: what the keys and the buttons do

# The dashboard's own
NAME_FLAGS = int(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop | Qt.TextFlag.TextWordWrap)
OUTPUT_H = 170                  # what happened, under the tiles


def scale_for(height: int) -> float:
    """The view's scale for a window *height* px high, as the portal's: full size from FULL_HEIGHT up."""
    return round(max(SMALLEST, min(1.0, height / FULL_HEIGHT)), 2)


def greyed(pixmap: QPixmap) -> QPixmap:
    """A tile that does not run here: its icon gray and faded, as the portal shows an app that is not installed."""
    image = pixmap.toImage().convertToFormat(QImage.Format.Format_ARGB32)
    grey = image.convertToFormat(QImage.Format.Format_Grayscale8).convertToFormat(QImage.Format.Format_ARGB32)
    grey.setAlphaChannel(image.convertToFormat(QImage.Format.Format_Alpha8))
    out = QPixmap(pixmap.size())
    out.fill(Qt.GlobalColor.transparent)
    painter = QPainter(out)
    painter.setOpacity(0.45)
    painter.drawImage(0, 0, grey)
    painter.end()
    return out


def _glyph(color: str, lines: list[tuple[float, float, float, float]]) -> QIcon:
    """The portal's minimize or close glyph: bold lines on a 64 x 64 grid, drawn at 256 px."""
    pixmap = QPixmap(256, 256)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.scale(4, 4)
    pen = QPen(QColor(color), 9)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    painter.setPen(pen)
    for x1, y1, x2, y2 in lines:
        painter.drawLine(QPointF(x1, y1), QPointF(x2, y2))
    painter.end()
    return QIcon(pixmap)


def minimize_glyph(color: str) -> QIcon:
    return _glyph(color, [(16, 32, 48, 32)])


def close_glyph(color: str) -> QIcon:
    return _glyph(color, [(16, 16, 48, 48), (48, 16, 16, 48)])


class SymbolButton(QAbstractButton):
    """A big symbol at the top right, as the portal's: the glyph alone, what it does in its tooltip, framed with the
    focus or under the mouse."""

    def __init__(self, glyph, tooltip: str = ""):
        super().__init__()
        self.glyph = glyph                      # a color in, a QIcon out
        self.scale = 1.0
        self.setToolTip(tooltip)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.set_scale(1.0)

    def set_scale(self, scale: float) -> None:
        self.scale = scale
        self.setFixedSize(self.sizeHint())
        self.update()

    def sizeHint(self) -> QSize:  # noqa: N802 (Qt override)
        return QSize(round(SYMBOL_PX * self.scale), round(SYMBOL_PX * self.scale))

    def enterEvent(self, event) -> None:  # noqa: N802 (Qt override)
        super().enterEvent(event)
        self.update()

    def leaveEvent(self, event) -> None:  # noqa: N802 (Qt override)
        super().leaveEvent(event)
        self.update()

    def paintEvent(self, event) -> None:  # noqa: N802 (Qt override)
        s, theme = self.scale, current_theme()
        painter = QPainter(self)
        painter.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform)
        focused = self.hasFocus()
        if focused or self.underMouse():
            fill = QColor(theme.accent)
            fill.setAlpha(60 if focused else 28)
            painter.setBrush(fill)
            painter.setPen(QPen(QColor(outline(theme)), 3) if focused else Qt.PenStyle.NoPen)
            painter.drawRoundedRect(QRectF(self.rect()).adjusted(2, 2, -2, -2), SYMBOL_RADIUS * s, SYMBOL_RADIUS * s)
        side = round(GLYPH_PX * s)
        self.glyph(theme.text).paint(painter, QRect((self.width() - side) // 2, (self.height() - side) // 2, side,
                                                    side))
        painter.end()


class BigTile(QAbstractButton):
    """One tile, as the portal's: a large icon, the name under it and a short line under that (a local app's
    version). An app that changes the board has an orange ! on its icon. Disabled, the icon is gray and the name
    muted. *data* is what a click works on (a Tile or a local.Launch)."""

    def __init__(self, name: str, icon: QPixmap, data, status: str = "", badge: bool = False):
        super().__init__()
        self.pixmap, self.data, self.status, self.badge = icon, data, status, badge
        self.setText(name)                      # drawn by paintEvent, read by text()
        self._shown: tuple[int, float, bool] | None = None
        self._scaled = QPixmap()
        self.scale = 1.0
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setMouseTracking(True)
        self.set_scale(1.0)

    def _picture(self, side: int) -> QPixmap:
        """The icon at the tile's size in the screen's own pixels, scaled once from the large original."""
        ratio = self.devicePixelRatioF()
        key = (side, ratio, self.isEnabled())
        if key != self._shown:
            source = self.pixmap if self.isEnabled() or self.pixmap.isNull() else greyed(self.pixmap)
            self._scaled = source.scaled(round(side * ratio), round(side * ratio), Qt.AspectRatioMode.KeepAspectRatio,
                                         Qt.TransformationMode.SmoothTransformation)
            self._scaled.setDevicePixelRatio(ratio)
            self._shown = key
        return self._scaled

    def set_scale(self, scale: float) -> None:
        self.scale = scale
        self.setFixedSize(self.sizeHint())
        self.update()

    def sizeHint(self) -> QSize:  # noqa: N802 (Qt override)
        return QSize(round(TILE_W * self.scale), self.needed_height())

    def _name_font(self) -> QFont:
        font = QFont(self.font())
        font.setPixelSize(NAME_FONT.at(self.scale))
        font.setBold(True)
        return font

    def name_height(self) -> int:
        """The name's room: one line, or two for a name too long for one."""
        metrics, room = QFontMetrics(self._name_font()), round(TILE_W * self.scale) - 20
        lines = metrics.boundingRect(QRect(0, 0, room, 0), NAME_FLAGS, self.text()).height()
        return max(metrics.height(), min(lines, 2 * metrics.lineSpacing()))

    def needed_height(self) -> int:
        """What the tile shows at its scale: the icon, the name and the line under it, if any."""
        s = self.scale
        return (round(ICON_TOP * s) + round(ICON_PX * s) + round(NAME_GAP * s) + self.name_height()
                + (round(STATE_H * s) if self.status else 0) + round(TILE_BOTTOM * s))

    def enterEvent(self, event) -> None:  # noqa: N802 (Qt override)
        super().enterEvent(event)
        self.update()

    def leaveEvent(self, event) -> None:  # noqa: N802 (Qt override)
        super().leaveEvent(event)
        self.update()

    def paintEvent(self, event) -> None:  # noqa: N802 (Qt override)
        s, theme = self.scale, current_theme()
        width = self.width()
        painter = QPainter(self)
        painter.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform
                               | QPainter.RenderHint.TextAntialiasing)
        focused = self.hasFocus()
        if (focused or self.underMouse()) and self.isEnabled():
            fill = QColor(theme.accent)
            fill.setAlpha(60 if focused else 28)
            painter.setBrush(fill)
            painter.setPen(QPen(QColor(outline(theme)), 4) if focused else Qt.PenStyle.NoPen)
            painter.drawRoundedRect(QRectF(self.rect()).adjusted(3, 3, -3, -3), TILE_RADIUS * s, TILE_RADIUS * s)
        side = round(ICON_PX * s)
        icon = QRect((width - side) // 2, round(ICON_TOP * s), side, side)
        if not self.pixmap.isNull():
            painter.drawPixmap(icon.topLeft(), self._picture(side))
        if self.badge:
            badge = round(REINSTALL_BADGE * s)
            corner = QRectF(icon.right() - badge - 2, icon.bottom() - badge - 2, badge, badge)
            painter.setPen(QPen(QColor("white"), 3))
            painter.setBrush(QColor(ORANGE))
            painter.drawEllipse(corner)
            mark = QFont(self.font())
            mark.setBold(True)
            mark.setPixelSize(badge - 10)
            painter.setFont(mark)
            painter.drawText(corner, int(Qt.AlignmentFlag.AlignCenter), "!")
        font = self._name_font()
        painter.setFont(font)
        painter.setPen(QColor(theme.text if self.isEnabled() else muted(theme)))
        name = QRect(10, icon.bottom() + round(NAME_GAP * s), width - 20, self.name_height())
        painter.drawText(name, NAME_FLAGS, self.text())
        if self.status:
            small = QFont(font)
            small.setPixelSize(STATE_FONT.at(s))
            painter.setFont(small)
            painter.setPen(QColor(muted(theme)))
            elided = QFontMetrics(small).elidedText(self.status, Qt.TextElideMode.ElideRight, width - 20)
            painter.drawText(QRect(10, name.bottom() + 1, width - 20, round(STATE_H * s)),  # under the name
                             int(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignVCenter), elided)
        painter.end()


def tab_style(scale: float) -> str:
    """The tabs as the portal's category strip: the open tab framed with its 4 corners rounded, a tab dimmed under the
    mouse. In Nexus's silver where the portal has white."""
    theme = current_theme()
    radius, edge = round(TAB_RADIUS * scale), TAB_EDGE.at(scale)
    return (f"QTabBar::tab {{ font-size:{TAB_FONT.at(scale)}px; font-weight:700;"
            f" padding:{round(TAB_PAD[0] * scale)}px {round(TAB_PAD[1] * scale)}px; margin-right:{TAB_GAP}px;"
            f" background:transparent; border:none; border-radius:{radius}px; color:{muted(theme)}; }}"
            "QTabBar::tab:hover { background:rgba(128,128,128,40); }"
            f"QTabBar::tab:selected {{ color:{theme.text}; border:{edge}px solid {theme.text}; }}"
            f"QTabBar::tab:selected:hover {{ border-color:{muted(theme)}; }}")


def rule_style() -> str:
    """The line between the header and the tabs: the portal's white line, in Nexus's silver."""
    return f"background:{current_theme().text}; border:none;"


__all__ = ["BigTile", "OUTPUT_H", "SymbolButton", "close_glyph", "greyed", "minimize_glyph", "scale_for", "tab_style"]
