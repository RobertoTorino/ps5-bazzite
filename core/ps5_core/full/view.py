# SPDX-License-Identifier: GPL-3.0-or-later
"""The view's parts: a big symbol, the button of a page, a game's box and a battery. Each paints itself, and only when something about it
changed: nothing moves, so a window that stands still costs nothing."""

from __future__ import annotations

from PyQt6.QtCore import QPointF, QRect, QRectF, Qt, pyqtSignal
from PyQt6.QtGui import QColor, QFont, QIcon, QPainter, QPen, QPixmap, QPolygonF
from PyQt6.QtWidgets import QAbstractButton, QWidget

from ..theme import GREEN, ORANGE, YELLOW, muted, ring
from ..widgets import InfoButton, current_theme

from . import design, glyphs, status

LOW = 20                                # % and lower: a battery shows orange
ARROWS = {Qt.Key.Key_Up: "up", Qt.Key.Key_Down: "down", Qt.Key.Key_Left: "left", Qt.Key.Key_Right: "right"}
PRESS = (Qt.Key.Key_Space, Qt.Key.Key_Return, Qt.Key.Key_Enter)


def _tint(alpha: int) -> QColor:
    color = QColor(ORANGE)
    color.setAlpha(alpha)
    return color


def _painter(widget: QWidget) -> QPainter:
    painter = QPainter(widget)
    painter.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform)
    return painter


class _Focusable:
    """The arrow keys move the focus as a controller's d-pad does, and the frame follows the focus and the mouse."""

    moved = pyqtSignal(str)

    def keyPressEvent(self, event) -> None:  # noqa: N802 (Qt override)
        if event.key() in ARROWS:
            self.moved.emit(ARROWS[event.key()])
        elif event.key() in PRESS:
            if not event.isAutoRepeat():
                self.pressed_by_key()
        else:
            super().keyPressEvent(event)

    def pressed_by_key(self) -> None:
        self.click()

    def focusInEvent(self, event) -> None:  # noqa: N802 (Qt override)
        super().focusInEvent(event)
        self.update()

    def focusOutEvent(self, event) -> None:  # noqa: N802 (Qt override)
        super().focusOutEvent(event)
        self.update()

    def enterEvent(self, event) -> None:  # noqa: N802 (Qt override)
        super().enterEvent(event)
        self.update()

    def leaveEvent(self, event) -> None:  # noqa: N802 (Qt override)
        super().leaveEvent(event)
        self.update()


class _Symbol(_Focusable):
    """The glyph, silver, and muted while it can do nothing; an orange frame with the focus or under the mouse. What it
    turned on shows as an orange glyph."""

    lit = False

    def set_glyph(self, glyph: glyphs.Glyph) -> None:
        theme = current_theme()
        self.on, self.off = glyphs.icon(glyph, theme.text), glyphs.icon(glyph, muted(theme))
        self.active = glyphs.icon(glyph, ORANGE)
        self.scale = 1.0
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.set_scale(1.0)

    def set_scale(self, scale: float) -> None:
        self.scale = scale
        self.setFixedSize(round(design.SYMBOL_PX * scale), round(design.SYMBOL_PX * scale))

    def set_lit(self, on: bool) -> None:
        if on != self.lit:
            self.lit = on
            self.update()

    def paintEvent(self, _event) -> None:  # noqa: N802 (Qt override)
        painter = _painter(self)
        if self.isEnabled() and (self.hasFocus() or self.underMouse()):
            painter.setPen(QPen(QColor(ORANGE), 3) if self.hasFocus() else Qt.PenStyle.NoPen)
            painter.setBrush(_tint(40))
            radius = design.SYMBOL_RADIUS * self.scale
            painter.drawRoundedRect(QRectF(self.rect()).adjusted(2, 2, -2, -2), radius, radius)
        side = round(design.GLYPH_PX * self.scale)
        place = QRect((self.width() - side) // 2, (self.height() - side) // 2, side, side)
        (self.off if not self.isEnabled() else self.active if self.lit else self.on).paint(painter, place)


class SymbolButton(_Symbol, QAbstractButton):
    moved = pyqtSignal(str)

    def __init__(self, glyph: glyphs.Glyph, tooltip: str) -> None:
        super().__init__()
        self.setToolTip(tooltip)
        self.setAccessibleName(tooltip.partition(":")[0])
        self.set_glyph(glyph)


class InfoSymbol(_Symbol, InfoButton):
    """Core's info button, which opens its text on a click, as a big symbol."""

    moved = pyqtSignal(str)

    def __init__(self, text: str) -> None:
        super().__init__(text, "Info: what the app does")
        self.set_glyph(glyphs.info)

    def border(self) -> str:
        return ORANGE


class PageButton(_Focusable, QAbstractButton):
    """Opens a page of the window; orange while its page is the open one."""

    moved = pyqtSignal(str)

    def __init__(self, text: str) -> None:
        super().__init__()
        self.setText(text)
        self.setAccessibleName(text)
        self.lit = False
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.set_scale(1.0)

    def set_scale(self, scale: float) -> None:
        self.scale = scale
        self.setFixedSize(round(design.PAGE_W * scale), round(design.PAGE_H * scale))

    def set_lit(self, on: bool) -> None:
        if on != self.lit:
            self.lit = on
            self.update()

    def paintEvent(self, _event) -> None:  # noqa: N802 (Qt override)
        theme, painter = current_theme(), _painter(self)
        painter.setPen(QPen(QColor(ORANGE if self.lit or self.hasFocus() else ring(theme)), 4 if self.hasFocus() else 2))
        painter.setBrush(_tint(50) if self.lit else QColor(theme.button if self.underMouse() else theme.alt))
        radius = design.SYMBOL_RADIUS * self.scale
        painter.drawRoundedRect(QRectF(self.rect()).adjusted(3, 3, -3, -3), radius, radius)
        font = QFont(self.font())
        font.setPixelSize(round(design.PAGE_FONT * self.scale))
        font.setBold(True)
        painter.setFont(font)
        painter.setPen(QColor(theme.text if self.lit or self.hasFocus() else muted(theme)))
        painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, self.text())


class GameBox(_Focusable, QAbstractButton):
    """A game: its icon, and beside it its title, its source and its state. A click chooses it and a double-click plays
    it. A key or a controller's A chooses it first, and plays it when it is chosen already. A *direct* box plays at
    every click or key. A right-click is the app's to fill in."""

    moved = pyqtSignal(str)
    chosen = pyqtSignal()
    play = pyqtSignal()
    right_clicked = pyqtSignal()
    focused = pyqtSignal()

    def __init__(self, title: str, source: str, icon: QIcon, box: design.Box = design.BOX, direct: bool = False) -> None:
        super().__init__()
        self.box, self.direct = box, direct
        self.title, self.source, self.icon_ = title, source, icon
        self.state, self.running, self.selected = "", False, False
        self.picture = QPixmap()
        self.setAccessibleName(title)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.clicked.connect(self.play if direct else self.chosen)
        self.set_scale(1.0)

    def focusInEvent(self, event) -> None:  # noqa: N802 (Qt override)
        super().focusInEvent(event)
        self.focused.emit()

    def set_box(self, box: design.Box) -> None:
        if box != self.box:
            self.box = box
            self.set_scale(self.scale)
            self.update()

    def set_scale(self, scale: float) -> None:
        self.scale = scale
        self.setFixedSize(round(self.box.w * scale), round(self.box.h * scale))
        side, ratio = round(self.box.icon * scale), self.devicePixelRatioF()
        largest = self.icon_.pixmap(256, 256)
        self.picture = largest.scaled(round(side * ratio), round(side * ratio), Qt.AspectRatioMode.KeepAspectRatio,
                                      Qt.TransformationMode.SmoothTransformation)
        self.picture.setDevicePixelRatio(ratio)

    def set_state(self, text: str, running: bool) -> None:
        if (text, running) != (self.state, self.running):
            self.state, self.running = text, running
            self.update()

    def set_selected(self, on: bool) -> None:
        if on != self.selected:
            self.selected = on
            self.update()

    def pressed_by_key(self) -> None:
        (self.play if self.direct or self.selected else self.chosen).emit()

    def mouseDoubleClickEvent(self, event) -> None:  # noqa: N802 (Qt override)
        if event.button() == Qt.MouseButton.LeftButton and not self.direct:
            self.play.emit()

    def mouseReleaseEvent(self, event) -> None:  # noqa: N802 (Qt override)
        super().mouseReleaseEvent(event)
        if event.button() == Qt.MouseButton.RightButton and self.rect().contains(event.position().toPoint()):
            self.right_clicked.emit()

    def paintEvent(self, _event) -> None:  # noqa: N802 (Qt override)
        theme, s, box = current_theme(), self.scale, self.box
        painter = _painter(self)
        lit = self.hasFocus() or self.selected
        painter.setPen(QPen(QColor(ORANGE if lit else ring(theme)), 4 if self.hasFocus() else 2))
        painter.setBrush(_tint(50) if self.selected else QColor(theme.button if self.underMouse() else theme.alt))
        painter.drawRoundedRect(QRectF(self.rect()).adjusted(3, 3, -3, -3), design.BOX_RADIUS * s, design.BOX_RADIUS * s)
        side = round(box.icon * s)
        left, top = round(box.left * s), (self.height() - side) // 2
        shown = self.picture.deviceIndependentSize()
        painter.drawPixmap(QPointF(left + (side - shown.width()) / 2, top + (side - shown.height()) / 2), self.picture)
        x = left + side + round(box.gap * s)
        width = self.width() - x - round(box.left * s)
        rows = ((self.title, box.name, True, theme.text), (self.source, box.source, True, theme.text),
                (self.state, box.source, False, YELLOW if self.running else muted(theme)))[:3 if box.state else 2]
        flags = int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop | Qt.TextFlag.TextWordWrap)
        placed, y = [], 0
        for text, size, bold, color in rows:
            font = QFont(self.font())
            font.setPixelSize(round(size * s))
            font.setBold(bold)
            painter.setFont(font)
            high = painter.boundingRect(QRect(0, 0, width, side), flags, text).height()
            placed.append((text, font, color, y, high))
            y += high + round(10 * s)
        start = max(top, (self.height() - y) // 2)
        for text, font, color, at, high in placed:
            painter.setFont(font)
            painter.setPen(QColor(color))
            painter.drawText(QRect(x, start + at, width, high), flags, text)


class CheckRow(_Focusable, QAbstractButton):
    """A row of a list that is checked or not: what it is, where, a remark and its size. A click, a key or a controller's A
    turns the check around."""

    moved = pyqtSignal(str)
    PARTS = (0.045, 0.36), (0.36, 0.64), (0.645, 0.885), (0.885, 0.985)     # of the width, each text's left and right

    def __init__(self, title: str, place: str, remark: str, size: str) -> None:
        super().__init__()
        self.texts = title, place, remark, size
        self.setCheckable(True)
        self.setChecked(True)
        self.setAccessibleName(title)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.set_scale(1.0)

    def set_scale(self, scale: float) -> None:
        self.scale = scale
        self.setFixedHeight(round(design.CHECK_H * scale))
        self.update()

    def paintEvent(self, _event) -> None:  # noqa: N802 (Qt override)
        theme, s, painter = current_theme(), self.scale, _painter(self)
        painter.setPen(QPen(QColor(ORANGE if self.hasFocus() else ring(theme)), 4 if self.hasFocus() else 2))
        painter.setBrush(QColor(theme.button if self.underMouse() else theme.alt))
        radius = design.SYMBOL_RADIUS * s
        painter.drawRoundedRect(QRectF(self.rect()).adjusted(3, 3, -3, -3), radius, radius)
        side = design.CHECK_BOX * s
        box = QRectF(24 * s, (self.height() - side) / 2, side, side)
        painter.setPen(QPen(QColor(ORANGE if self.isChecked() else muted(theme)), 3))
        painter.setBrush(_tint(50) if self.isChecked() else Qt.BrushStyle.NoBrush)
        painter.drawRoundedRect(box, 8 * s, 8 * s)
        if self.isChecked():
            glyphs.icon(glyphs.check, ORANGE).paint(painter, box.toRect())
        left, right = (side_ | Qt.AlignmentFlag.AlignVCenter for side_ in (Qt.AlignmentFlag.AlignLeft,
                                                                          Qt.AlignmentFlag.AlignRight))
        looks = ((design.CHECK_FONT, True, theme.text, left), (design.CHECK_SMALL, False, theme.text, left),
                 (design.CHECK_SMALL, False, muted(theme), left), (design.CHECK_FONT, True, theme.text, right))
        for text, (start, end), (size, bold, color, align) in zip(self.texts, self.PARTS, looks):
            font = QFont(self.font())
            font.setPixelSize(round(size * s))
            font.setBold(bold)
            painter.setFont(font)
            painter.setPen(QColor(color))
            at = max(round(start * self.width()), round(box.right() + 16 * s))     # beside the box in a small window too
            place = QRect(at, 0, round(end * self.width()) - at, self.height())
            painter.drawText(place, int(align),
                             painter.fontMetrics().elidedText(text, Qt.TextElideMode.ElideRight, place.width()))


class BatteryMark(QWidget):
    """A connected device's battery as the portal draws it: upright, filled to its level, a bolt while it charges."""

    def __init__(self, battery: status.Battery, scale: float) -> None:
        super().__init__()
        self.battery, self.scale = battery, scale
        self.setToolTip(f"{battery.model}: {battery.percent} %" + (", charging" if battery.charging else ""))
        self.setFixedSize(round(design.BATTERY_W * scale), round(design.BATTERY_H * scale))

    def paintEvent(self, _event) -> None:  # noqa: N802 (Qt override)
        s, text = self.scale, QColor(current_theme().text)
        painter = _painter(self)
        w, h = 24 * s, 44 * s
        x, y = (self.width() - w) / 2, 8 * s
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(text)
        painter.drawRoundedRect(QRectF(x + 7 * s, y - 4 * s, w - 14 * s, 5 * s), 1.5 * s, 1.5 * s)
        painter.setPen(QPen(text, 2.5 * s))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawRoundedRect(QRectF(x, y, w, h), 4 * s, 4 * s)
        level = (h - 8 * s) * self.battery.percent / 100
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(ORANGE if self.battery.percent <= LOW else GREEN))
        painter.drawRoundedRect(QRectF(x + 4 * s, y + h - 4 * s - level, w - 8 * s, level), 2 * s, 2 * s)
        if self.battery.charging:
            middle = QPointF(x + w / 2, y + h / 2)
            painter.setBrush(QColor(YELLOW))
            painter.drawPolygon(QPolygonF([middle + QPointF(dx * s, dy * s) for dx, dy in
                                           ((3, -12), (-7, 2), (-1, 2), (-4, 12), (7, -2), (1, -2))]))
        font = QFont(self.font())
        font.setPixelSize(round(design.BATTERY_FONT * s))
        font.setBold(True)
        painter.setFont(font)
        painter.setPen(text)
        painter.drawText(QRectF(0, y + h + 4 * s, self.width(), 26 * s), Qt.AlignmentFlag.AlignHCenter,
                         f"{self.battery.percent}%")
