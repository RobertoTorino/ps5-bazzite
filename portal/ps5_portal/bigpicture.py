# SPDX-License-Identifier: GPL-3.0-or-later
"""The portal's view (owner, 01-11-2026: the one view; Suite Desktop Mode, the window of tabs, is gone), as Steam's
Big Picture is for Steam: fullscreen, for a TV and a controller as much as for a desk. Large icons and type, the
header with the suite's name (no icon, owner, 04-12-2026), ☰ at the top right and a row of big symbols (owner,
05-11-2026: in place of the pills) with the status on its right, a line each (owner, 12-11-2026): the board's load
and temperatures, the date and time, and the weather when a place is chosen; a category strip, and a focus that moves
with the arrow keys, a controller's d-pad or its stick (gamepad.py), with the mouse working as always. The Settings
page (the ☰ symbol or the controller's ☰ button, owner 04-11-2026, as the earlier implementation's portal) takes the
place of the category strip and the tiles: the pills of the settings, each with a short line, under the same
header.

A short animated intro (Intro) plays before the portal shows itself, with its sound; any key, click or button skips
it."""

from __future__ import annotations

import platform

from PyQt6.QtCore import QEasingCurve, QEvent, QPointF, QRect, QRectF, QSize, Qt, QTimer, QVariantAnimation, pyqtSignal
from PyQt6.QtGui import (
    QColor, QFont, QFontMetrics, QLinearGradient, QPainter, QPen, QPixmap, QPolygonF, QRadialGradient,
)
from PyQt6.QtWidgets import (
    QAbstractButton, QFrame, QGridLayout, QHBoxLayout, QLabel, QScrollArea, QScroller, QStackedWidget, QTabBar,
    QSizePolicy, QToolButton, QVBoxLayout, QWidget,
)

from ps5_core.theme import BLUE, GREEN, ORANGE, RED, YELLOW, header_font, muted, outline
from ps5_core.widgets import InfoButton, Pill, accent, current_theme

from . import APP_ICONS, APP_NAME, CATEGORY_ICONS, INTRO_LOGO, LOGO_PATH, NEXUS_ICON, glyphs
from .batteries import LOW, Device
# The portal's sizes and fonts: its default design (design.py)
from .design import (BADGE_FONT, BADGE_PAD, BANNER_FONT, BANNER_PAD, BATTERY_FONT, BATTERY_H, BATTERY_W, BOX_FONT,
                     BOX_PAD, BOX_RADIUS, FULL_HEIGHT, GAP, GLYPH_PX, HEADER_GAP, HINT_FONT, ICON_PX, ICON_TOP,
                     INFO_FONT, INFO_RADIUS, INFO_SIDE, INFO_SIZE, INTRO_BANNER_FONT, INTRO_NAME, KEYS_FONT, LOGO_SHARE,
                     MARGIN, MARGIN_BOTTOM, MARGIN_TOP, MARK_PX, NAME_FONT, NAME_GAP, NAME_H, NOTICE_FONT, NOTICE_PAD,
                     NOTICE_RADIUS, PILL_ALPHA, PILL_CAPTION_FONT, PILL_MIN_H, PILL_PAD, PILL_RADIUS, PILL_VALUE_FONT,
                     PILL_W, PLACE_W, REINSTALL_BADGE, ROW_GAP, SETTINGS_GAP, SETTING_COLUMNS, SETTING_GAPS, SETTING_H,
                     SMALLEST, STATUS_FONT, STATUS_GAP, SYMBOL_GAP, SYMBOL_PX, SYMBOL_RADIUS, SYMBOL_SMALLEST,
                     TAB_EDGE, TAB_FONT, TAB_GAP, TAB_PAD, TAB_RADIUS, TILE_H, TILE_RADIUS, TILE_W, TITLE_FONT,
                     UPDATE_FONT, UPDATE_PAD)
from .looks import Backdrop, colors, greyed

INTRO_MS = 3000                 # about three seconds (owner, 26-10-2026: two ended too abruptly)
# What each category is for, short enough for the line under the title on a handheld's screen.
SHORT_HINTS = {
    "sustainable": "Test and maintain the board.",
    "graphics": "Graphics features and tools for games.",
    "system": "System information and board utilities.",
    "management": "Devices, connections, files and passwords.",
    "gaming": "Games, streaming and controller tools.",
    "development": "Dashboard for development only.",
}
# The Development tab, after the categories (owner, 05-12-2026): one tile that starts Nexus Dashboard for PS5, not
# an app, so it has no menu, no update and no state
DEVELOPMENT, DEVELOPMENT_LABEL = "development", "Development"
DASHBOARD_NAME = "Development Board"
KEYS = {Qt.Key.Key_Up: "up", Qt.Key.Key_Down: "down", Qt.Key.Key_Left: "left", Qt.Key.Key_Right: "right"}
CATEGORY_KEYS = {Qt.Key.Key_PageUp: "previous", Qt.Key.Key_Q: "previous", Qt.Key.Key_PageDown: "next",
                 Qt.Key.Key_E: "next"}
# Y updates (owner, 04-11-2026, as the earlier implementation's portal): the portal while a newer one is out, else
# the focused app. A right click opens the app's menu, which has Update (owner, 02-12-2026). The app's menu (a right
# click, the Menu key, M, or the left button of the controller's four) is not named here (owner, 12-11-2026): "X" is
# the bottom button on a PlayStation controller, which opens, and "Menu" read as the settings; ☰ is the one menu the
# line names.
LEGEND = ("A / Enter  Open    Y  Update    LB / RB  Category"
          "    ☰  Settings    R3  Keyboard    B / Esc  Close")
SETTINGS_LEGEND = "A / Enter  Change    ☰ / B / Esc  Back"
SETTINGS_HINT = "The portal's settings."         # the line under the title on the Settings page
UPDATE_BANNER = "UPDATE AVAILABLE, PRESS Y TO UPDATE"       # beside the category strip while a newer portal is out
INTRO_BANNER = "PORTAL UPDATE AVAILABLE"                    # on the intro, when the update check answers in time
BANNER_IN = 0.08                # the intro's banner fades in over this part of the intro


def next_in_direction(current: QRect, others: list[QRect], direction: str) -> int | None:
    """The index of the rectangle nearest *current* in *direction* (up, down, left, right), None when nothing lies
    that way. A tile in line counts more than one off to the side."""
    best, best_cost = None, 0.0
    cx, cy = current.center().x(), current.center().y()
    for i, rect in enumerate(others):
        dx, dy = rect.center().x() - cx, rect.center().y() - cy
        ahead, aside = {"right": (dx, dy), "left": (-dx, dy), "down": (dy, dx), "up": (-dy, dx)}[direction]
        if ahead <= 4:
            continue
        cost = ahead + 3 * abs(aside)
        if best is None or cost < best_cost:
            best, best_cost = i, cost
    return best


class ElidedLabel(QLabel):
    """A line of text that ends in … when it does not fit, instead of being cut off."""

    def __init__(self, text: str = ""):
        super().__init__()
        self.full = text
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)

    def setText(self, text: str) -> None:  # noqa: N802 (Qt override)
        self.full = text
        self.setToolTip(text)
        self.update()

    def minimumSizeHint(self) -> QSize:  # noqa: N802 (Qt override)
        return QSize(0, super().minimumSizeHint().height())

    def paintEvent(self, event) -> None:  # noqa: N802 (Qt override)
        painter = QPainter(self)
        painter.setFont(self.font())
        painter.setPen(self.palette().windowText().color())
        text = QFontMetrics(self.font()).elidedText(self.full, Qt.TextElideMode.ElideRight, self.width())
        painter.drawText(self.rect(), int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter), text)
        painter.end()


class StatusLine(QWidget):
    """The status, one line over the row of symbols (owner, 02-12-2026: one line, in place of three on the right):
    with a place chosen the weather first (its symbol, the place's name, ending in … beyond PLACE_W, the temperature
    and the sky, muted until the first weather has come, with the rest in its tooltip), then the CPU's and the GPU's
    load and temperature and the date and time, "CPU 12% 54°C | GPU 3% 61°C | Thursday 11/5/26 | 07:44 PM CEST". A
    click on the weather opens its forecast."""

    weather_clicked = pyqtSignal()              # a click on the weather

    def __init__(self):
        super().__init__()
        self.parts = ("", "")
        self.place = self.detail = ""
        self.glyph = None                           # glyphs.weather(...): a color in, a QIcon out
        self.known = False
        self.scale = 1.0
        layout = self.row = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self.weather = QWidget()                    # hidden without a place: the line starts with the loads then
        self.weather.setCursor(Qt.CursorShape.PointingHandCursor)
        self.weather.installEventFilter(self)
        row = self.weather_row = QHBoxLayout(self.weather)
        row.setContentsMargins(0, 0, 0, 0)
        self.symbol = QLabel()
        row.addWidget(self.symbol)
        self.sky = QLabel()
        row.addWidget(self.sky)
        layout.addWidget(self.weather)
        self.lines = QLabel()
        layout.addWidget(self.lines)
        layout.addStretch(1)
        self.weather.hide()
        self.set_scale(1.0)

    def eventFilter(self, obj, event) -> bool:  # noqa: N802 (Qt override)
        """A click on the weather's line asks for its forecast (owner, 24-11-2026)."""
        if (obj is self.weather and event.type() == QEvent.Type.MouseButtonRelease
                and event.button() == Qt.MouseButton.LeftButton
                and self.weather.rect().contains(event.position().toPoint())):
            self.weather_clicked.emit()
            return True
        return super().eventFilter(obj, event)

    def set_parts(self, loads: str, clock: str) -> None:
        if (loads, clock) == self.parts:
            return
        self.parts = (loads, clock)
        self._show_lines()

    def _show_lines(self) -> None:
        """The loads and the clock, after a bar when the weather is before them."""
        text = " | ".join(part for part in self.parts if part)
        self.lines.setText(f"| {text}" if self.place and text else text)

    def set_weather(self, place: str, detail: str, glyph, known: bool, tooltip: str) -> None:
        """The line's start: *place* and *detail* ("8°C  Overcast", "" before the first weather) after *glyph*; no
        weather without a place."""
        self.place, self.detail, self.glyph, self.known = place, detail, glyph, known
        self.weather.setToolTip(tooltip)
        self.weather.setVisible(bool(place))
        self._show_weather()
        self._show_lines()

    def weather_text(self) -> str:
        width = round(PLACE_W * self.scale)
        place = self._metrics().elidedText(self.place, Qt.TextElideMode.ElideRight, width)
        return "  ".join(part for part in (place, self.detail) if part)

    def text(self) -> str:
        """The line as it shows, the weather first."""
        return " | ".join(part for part in (self.weather_text(), *self.parts) if part)

    def _metrics(self) -> QFontMetrics:
        self.lines.ensurePolished()                 # the style sheet's font size
        return self.lines.fontMetrics()

    def _show_weather(self) -> None:
        theme = current_theme()
        colour = theme.text if self.known else muted(theme)
        self.sky.setText(self.weather_text())
        self.sky.setStyleSheet(f"color:{colour};")
        side = self._metrics().height()
        if self.glyph is not None:
            # The size in the label's pixels, the screen's scale given apart: QIcon.pixmap(QSize) scales by the
            # screen itself, so a size already scaled came out 1.5 or 2 times too large and was cut off (owner,
            # 24-11-2026: a 3840 px wide screen at 150 %)
            self.symbol.setPixmap(self.glyph(colour).pixmap(QSize(side, side), self.devicePixelRatioF()))
        self.symbol.setFixedSize(side, side)
        self.symbol.setVisible(self.glyph is not None)

    def set_scale(self, scale: float) -> None:
        self.scale = scale
        self.setStyleSheet(f"QLabel {{ font-size:{STATUS_FONT.at(scale)}px; font-weight:500; }}")
        self.weather_row.setSpacing(round(STATUS_GAP * scale))
        self.row.setSpacing(round(STATUS_GAP * scale))
        self._show_weather()


def title_frame(side: int) -> str:
    """The style of the "i" beside the title: a white box, framed in the theme's outline under the mouse or with the
    focus, as the notice beside it is."""
    box = colors().box
    return (f"QToolButton {{ border:2px solid {box}; border-radius:{round(side * INFO_RADIUS)}px; background:{box};"
            f" padding:0; }} QToolButton:hover, QToolButton:focus {{ border-color:{outline(current_theme())}; }}")


class TitleInfo(InfoButton):
    """The "i" beside the title, a dark letter in a white box as high as the stage's box beside it (owner,
    02-12-2026). The portal's own: it keeps its style sheet, not core's round symbol (owner, 05-12-2026: the apps'
    design changes are not the portal's)."""

    SIZE = INFO_SIZE
    side = INFO_SIDE

    def __init__(self, text: str, tooltip: str = "What this does", parent: QWidget | None = None):
        super().__init__(text, tooltip, parent)
        self.setFixedSize(self.SIZE, self.SIZE)
        self.restyle()

    def set_side(self, side: int) -> None:
        self.side = side
        self.setFixedSize(side, side)
        self.restyle()

    def restyle(self) -> None:
        self.setStyleSheet(
            title_frame(self.side) + f" QToolButton {{ color:{colors().box_text}; font-weight:800;"
            " font-family:Georgia, serif;"
            f" font-style:italic; font-size:{round(self.side * INFO_FONT)}px; }}")

    def paintEvent(self, event) -> None:  # noqa: N802 (Qt override)
        """Drawn by its style sheet, as a plain tool button, not as core's round symbol."""
        QToolButton.paintEvent(self, event)


class HeaderPill(Pill):
    """A pill of the Settings page as a rounded rectangle (owner, 01-11-2026): the value in large type over its
    caption, both centered. Not active (no focus, no mouse) it is half transparent, so the wallpaper shows through
    it; with the focus or under the mouse it is solid, framed in silver (the theme's outline, owner 05-11-2026), as a
    tile with the focus is. The same clicked, set_value and setEnabled as every pill; a value too wide for the pill
    (a place's name) ends in …, its whole text kept in full_value."""

    scale = 1.0
    full_value = ""

    def __init__(self, value: str, caption: str, tooltip: str = "", colour: str = BLUE):
        self.full_value = value
        super().__init__(value, caption, tooltip, colour)
        self.caption.setWordWrap(True)
        layout = self.layout()
        layout.insertStretch(0, 1)
        layout.addStretch(1)
        self.set_scale(1.0)

    def set_value(self, text: str, tooltip: str = "") -> None:
        self.full_value = text
        self.value.ensurePolished()                     # the style sheet's size of the type
        room = round(PILL_W * self.scale) - 2 * round(PILL_PAD * self.scale) - 4
        super().set_value(self.value.fontMetrics().elidedText(text, Qt.TextElideMode.ElideRight, room), tooltip)

    def set_colour(self, colour: str) -> None:
        """The outline frames the active pill, whatever the color given: these pills have no colored edge."""
        theme = current_theme()
        window, edge = QColor(theme.window), QColor(theme.edge)
        radius = round(PILL_RADIUS * self.scale)
        self.setStyleSheet(
            f"#pill {{ background:rgba({window.red()},{window.green()},{window.blue()},{PILL_ALPHA});"
            f" border:2px solid rgba({edge.red()},{edge.green()},{edge.blue()},{PILL_ALPHA});"
            f" border-radius:{radius}px; }}"
            f"#pill:hover, #pill:focus {{ background:{theme.window}; border-color:{outline(theme)}; }}"
            f"#pill QLabel {{ background:transparent; border:none; color:{theme.text}; }}"
            f"#pill QLabel:disabled {{ color:{muted(theme)}; }}")

    def set_scale(self, scale: float) -> None:
        self.scale = scale
        s = scale
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Expanding)   # the row's height
        self.setFixedWidth(round(PILL_W * s))
        self.setMinimumHeight(round(PILL_MIN_H * s))
        self.setMaximumHeight(16777215)
        pad = round(PILL_PAD * s)
        self.layout().setContentsMargins(pad, pad, pad, pad)
        self.value.setStyleSheet(header_font() + f"font-size:{PILL_VALUE_FONT.at(s)}px; font-weight:800;")
        self.caption.setStyleSheet(f"font-size:{PILL_CAPTION_FONT.at(s)}px; font-weight:600;")
        self.set_colour("")
        self.set_value(self.full_value, self.toolTip())     # elided again at the new size


# What runs on an app, and its symbol on the tile (owner, 16-12-2026: a symbol, no text)
RUNS = {"updating": glyphs.install_updates, "installing": glyphs.install, "removing": glyphs.uninstall}


class BigTile(QAbstractButton):
    """One app: a large icon with its marks, and its name under it. The focus is a bright frame around the whole tile.
    A click, Enter or A opens it (clicked); the Menu key, X or a right click (owner, 02-12-2026: in place of an
    update) asks for its menu (menu_requested)."""

    navigate = pyqtSignal(str)
    menu_requested = pyqtSignal()

    def __init__(self, key: str, parent: QWidget | None = None):
        super().__init__(parent)
        self.key = key
        self.name = key
        self.pixmap = QPixmap()
        self._shown: tuple[int, float, int] | None = None   # what the scaled copy was made for: side, ratio, picture
        self._scaled = QPixmap()
        self.scale = 1.0
        # At the icon's lower right. "update": an orange dot; "reinstall": the circular arrow in a circle; what runs on
        # the app, a key of RUNS: its symbol.
        self.marker = ""
        self.board = False                  # an orange triangle at the icon's lower left: the app changes the board
        self.setFixedSize(self.sizeHint())
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setMouseTracking(True)

    def set_look(self, name: str, pixmap: QPixmap, marker: str = "", board: bool = False) -> None:
        self.name, self.pixmap, self.marker, self.board = name, pixmap, marker, board
        self.update()

    def _picture(self, side: int) -> QPixmap:
        """The icon at the tile's size in the screen's own pixels (a 4K TV at 200 % wants twice the pixels), scaled
        once from the large original, not on every paint: a 512 px icon drawn straight to 184 px would alias."""
        ratio = self.devicePixelRatioF()
        key = (side, ratio, self.pixmap.cacheKey())
        if key != self._shown:
            self._scaled = self.pixmap.scaled(round(side * ratio), round(side * ratio),
                                              Qt.AspectRatioMode.KeepAspectRatio,
                                              Qt.TransformationMode.SmoothTransformation)
            self._scaled.setDevicePixelRatio(ratio)
            self._shown = key
        return self._scaled

    def set_scale(self, scale: float) -> None:
        self.scale = scale
        self.setFixedSize(self.sizeHint())
        self.update()

    def sizeHint(self) -> QSize:  # noqa: N802 (Qt override)
        return QSize(round(TILE_W * self.scale), round(TILE_H * self.scale))

    def keyPressEvent(self, event) -> None:  # noqa: N802 (Qt override)
        if event.key() in KEYS:
            self.navigate.emit(KEYS[event.key()])
        elif event.key() in CATEGORY_KEYS:                  # the page would scroll on Page Up and Page Down
            self.navigate.emit(CATEGORY_KEYS[event.key()])
        elif event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            self.click()
        elif event.key() == Qt.Key.Key_Menu:
            self.menu_requested.emit()
        else:
            super().keyPressEvent(event)

    def contextMenuEvent(self, event) -> None:  # noqa: N802 (Qt override)
        self.setFocus()
        self.menu_requested.emit()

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

    @staticmethod
    def _exclamation(painter: QPainter, box: QRectF) -> None:
        """The dark exclamation mark in the triangle that fills *box* (owner, 16-12-2026)."""
        painter.save()
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(colors().mark_edge))
        middle, side = box.center().x(), box.height()
        half = side * 0.065                         # of the bar's width at its top, and the point's radius
        top, bottom = box.top() + side * 0.36, box.top() + side * 0.72
        painter.drawPolygon(QPolygonF([QPointF(middle - half, top), QPointF(middle + half, top),
                                       QPointF(middle + half * 0.68, bottom), QPointF(middle - half * 0.68, bottom)]))
        painter.drawEllipse(QPointF(middle, box.top() + side * 0.845), half, half)
        painter.restore()

    def paintEvent(self, event) -> None:  # noqa: N802 (Qt override)
        s = self.scale
        width = self.width()
        painter = QPainter(self)
        painter.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform
                               | QPainter.RenderHint.TextAntialiasing)
        frame = QRectF(self.rect()).adjusted(3, 3, -3, -3)
        focused = self.hasFocus()
        if focused or self.underMouse():
            fill = QColor(current_theme().accent)
            fill.setAlpha(60 if focused else 28)
            painter.setBrush(fill)
            painter.setPen(QPen(QColor(outline(current_theme())), 4) if focused else Qt.PenStyle.NoPen)
            painter.drawRoundedRect(frame, TILE_RADIUS * s, TILE_RADIUS * s)
        side = round(ICON_PX * s)
        icon = QRect((width - side) // 2, round(ICON_TOP * s), side, side)
        if not self.pixmap.isNull():
            painter.drawPixmap(icon.topLeft(), self._picture(side))
        mark = round(MARK_PX * s)
        at_right = QRect(icon.right() - mark - 2, icon.bottom() - mark - 2, mark, mark)
        painter.setPen(QPen(QColor(colors().mark_edge), 3, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap,
                            Qt.PenJoinStyle.RoundJoin))
        painter.setBrush(QColor(RED))
        if self.board:
            left, top = icon.left() + 2, at_right.top()
            painter.drawPolygon(QPolygonF([QPointF(left + mark / 2, top), QPointF(left + mark, top + mark),
                                           QPointF(left, top + mark)]))
            self._exclamation(painter, QRectF(left, top, mark, mark))
        if self.marker == "update":
            painter.drawEllipse(QRectF(at_right))
        elif self.marker in RUNS:               # drawn larger and scaled down: sharp on a 4K TV
            painter.drawPixmap(at_right, RUNS[self.marker](RED).pixmap(glyphs.SIZE, glyphs.SIZE))
        elif self.marker == "reinstall":
            badge = round(REINSTALL_BADGE * s)
            painter.drawEllipse(QRectF(icon.right() - badge - 2, icon.bottom() - badge - 2, badge, badge))
            glyph = badge - 12
            painter.drawPixmap(QRect(icon.right() - badge + 4, icon.bottom() - badge + 4, glyph, glyph),
                               glyphs.reinstall(colors().mark_text).pixmap(glyph, glyph))
        font = QFont(self.font())
        font.setPixelSize(NAME_FONT.at(s))
        font.setBold(True)
        painter.setFont(font)
        painter.setPen(self.palette().buttonText().color())
        painter.drawText(QRect(10, icon.bottom() + round(NAME_GAP * s), width - 20, round(NAME_H * s)),
                         int(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop | Qt.TextFlag.TextWordWrap),
                         self.name)
        painter.end()


class BatteryMark(QWidget):
    """A connected device's battery (owner, 22-11-2026): upright, filled to its level, green, or orange from LOW %
    down, a bolt while it charges, the level under it, the device in the tooltip. No action, so no focus."""

    def __init__(self, device: Device):
        super().__init__()
        self.device = device
        self.scale = 1.0
        self.setToolTip(device.tooltip())
        self.set_scale(1.0)

    def set_scale(self, scale: float) -> None:
        self.scale = scale
        self.setFixedSize(round(BATTERY_W * scale), round(BATTERY_H * scale))
        self.update()

    def paintEvent(self, event) -> None:  # noqa: N802 (Qt override)
        s = self.scale
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        text = self.palette().windowText().color()
        w, h = 24 * s, 44 * s
        x, y = (self.width() - w) / 2, 8 * s
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(text)
        painter.drawRoundedRect(QRectF(x + 7 * s, y - 4 * s, w - 14 * s, 5 * s), 1.5 * s, 1.5 * s)     # the pole
        painter.setPen(QPen(text, 2.5 * s))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawRoundedRect(QRectF(x, y, w, h), 4 * s, 4 * s)
        level = (h - 8 * s) * self.device.percent / 100
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(RED if self.device.percent <= LOW else GREEN))
        painter.drawRoundedRect(QRectF(x + 4 * s, y + h - 4 * s - level, w - 8 * s, level), 2 * s, 2 * s)
        if self.device.charging:
            cx, cy = x + w / 2, y + h / 2
            bolt = [QPointF(cx + 3 * s, cy - 12 * s), QPointF(cx - 7 * s, cy + 2 * s), QPointF(cx - 1 * s, cy + 2 * s),
                    QPointF(cx - 4 * s, cy + 12 * s), QPointF(cx + 7 * s, cy - 2 * s), QPointF(cx + 1 * s, cy - 2 * s)]
            painter.setPen(QPen(QColor(colors().bolt_edge), 1.2 * s))
            painter.setBrush(QColor(YELLOW))
            painter.drawPolygon(QPolygonF(bolt))
        font = painter.font()
        font.setPixelSize(BATTERY_FONT.at(s))
        font.setBold(True)
        painter.setFont(font)
        painter.setPen(text)
        painter.drawText(QRectF(0, y + h + 4 * s, self.width(), 26 * s), Qt.AlignmentFlag.AlignHCenter,
                         f"{self.device.percent}%")


class SymbolButton(QAbstractButton):
    """A big symbol in the header (owner, 05-11-2026: in place of the pills): the glyph alone on the wallpaper, what it
    does in its tooltip. With the focus or under the mouse it is framed as a tile with the focus is; disabled, the
    glyph is muted. A badge on its corner holds a short figure: the updates waiting, or a batch's progress (3/7).
    With a *colour* the glyph has it in place of the theme's text: the changelog's orange (owner, 02-12-2026)."""

    def __init__(self, glyph, tooltip: str = "", colour: str = ""):
        super().__init__()
        self.glyph = glyph                      # glyphs.<name>: a color in, a QIcon out
        self.colour = colour
        self.badge = ""
        self.badge_colour = RED
        self._icons: dict[str, object] = {}
        self.scale = 1.0
        self.setToolTip(tooltip)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.set_scale(1.0)

    def set_badge(self, text: str, colour: str = RED) -> None:
        self.badge, self.badge_colour = text, colour
        self.update()

    def set_scale(self, scale: float) -> None:
        self.scale = scale
        self.setFixedSize(self.sizeHint())
        self.update()

    def sizeHint(self) -> QSize:  # noqa: N802 (Qt override)
        return QSize(round(SYMBOL_PX * self.scale), round(SYMBOL_PX * self.scale))

    def _icon(self, colour: str):
        """The glyph in *colour*, drawn once per color (the theme's text, or muted when disabled)."""
        if colour not in self._icons:
            self._icons[colour] = self.glyph(colour)
        return self._icons[colour]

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

    def paintEvent(self, event) -> None:  # noqa: N802 (Qt override)
        s = self.scale
        painter = QPainter(self)
        painter.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform
                               | QPainter.RenderHint.TextAntialiasing)
        frame = QRectF(self.rect()).adjusted(2, 2, -2, -2)
        focused = self.hasFocus()
        if (focused or self.underMouse()) and self.isEnabled():
            fill = QColor(current_theme().accent)
            fill.setAlpha(60 if focused else 28)
            painter.setBrush(fill)
            painter.setPen(QPen(QColor(outline(current_theme())), 3) if focused else Qt.PenStyle.NoPen)
            painter.drawRoundedRect(frame, SYMBOL_RADIUS * s, SYMBOL_RADIUS * s)
        theme = current_theme()
        side = round(GLYPH_PX * s)
        glyph = QRect((self.width() - side) // 2, (self.height() - side) // 2, side, side)
        self._icon((self.colour or theme.text) if self.isEnabled() else muted(theme)).paint(painter, glyph)
        if self.badge:
            font = QFont(self.font())
            font.setPixelSize(BADGE_FONT.at(s))
            font.setBold(True)
            painter.setFont(font)
            metrics = QFontMetrics(font)
            height = metrics.height() + round(BADGE_PAD[0] * s)
            width = max(height, metrics.horizontalAdvance(self.badge) + round(BADGE_PAD[1] * s))
            plate = QRectF(self.width() - width - 1, self.height() - height - 1, width, height)
            painter.setPen(QPen(QColor(colors().mark_edge), 2))
            painter.setBrush(QColor(self.badge_colour))
            painter.drawRoundedRect(plate, height / 2, height / 2)
            painter.setPen(QColor(colors().mark_text))
            painter.drawText(plate, int(Qt.AlignmentFlag.AlignCenter), self.badge)
        painter.end()


class NoticeButton(QToolButton):
    """A short colored line beside the installed count (the updates the portal found); a click, Enter or A opens the
    list of them as a menu. Hidden while there is nothing to say."""

    def __init__(self, colour: str):
        super().__init__()
        self.colour = colour
        self.setAutoRaise(True)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.set_scale(1.0)
        self.hide()

    def set_scale(self, scale: float) -> None:
        self.setStyleSheet(
            f"QToolButton {{ color:{self.colour}; font-weight:700; font-size:{NOTICE_FONT.at(scale)}px;"
            f" background:transparent; border:2px solid transparent; border-radius:{round(NOTICE_RADIUS * scale)}px;"
            f" padding:{round(NOTICE_PAD[0] * scale)}px {round(NOTICE_PAD[1] * scale)}px; }}"
            f"QToolButton:hover, QToolButton:focus {{ border-color:{outline(current_theme())}; }}")

    def set_notice(self, text: str, tooltip: str = "") -> None:
        self.setText(text)
        self.setToolTip(tooltip)
        self.setVisible(bool(text))


class UpdateBanner(QToolButton):
    """The orange banner beside the category strip while a newer portal is out (owner, 04-11-2026, as the earlier
    implementation's portal): white capitals on the suite's orange; a click, Enter or A does what Y does. While the
    update downloads and installs it says how far it is. Hidden while there is nothing to say."""

    def __init__(self):
        super().__init__()
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.set_scale(1.0)
        self.hide()

    def set_scale(self, scale: float) -> None:
        self.setStyleSheet(
            f"QToolButton {{ color:{colors().on_orange}; background:{ORANGE}; font-weight:800;"
            f" font-size:{UPDATE_FONT.at(scale)}px;"
            f" border:2px solid {ORANGE}; border-radius:{round(NOTICE_RADIUS * scale)}px;"
            f" padding:{round(UPDATE_PAD[0] * scale)}px {round(UPDATE_PAD[1] * scale)}px; }}"
            f"QToolButton:hover, QToolButton:focus {{ border-color:{outline(current_theme())}; }}")

    def set_banner(self, text: str, tooltip: str = "") -> None:
        self.setText(text)
        self.setToolTip(tooltip)
        self.setVisible(bool(text))


class BigPicture(Backdrop):
    """The view: the header (the suite's icon as high as its name and the line under it, the name with the stage and
    the "i", the installed count, the running kernel and the updates' notice beside it, ☰ at the top right, under them the status' line
    and the row of symbols), the category strip with the banner beside it, the tiles of the open category, and
    under them
    what the buttons do. It shows what the window knows of each app (sync); a tile opens its app by
    open_requested(entry) and asks for its menu by menu_requested(entry). The Development tab comes last, with the
    one tile of Nexus Dashboard (dashboard_requested)."""

    open_requested = pyqtSignal(object)         # an AppEntry
    menu_requested = pyqtSignal(object)         # an AppEntry
    wiki_requested = pyqtSignal()               # the row's first two symbols and its last (owner, 02-12-2026)
    website_requested = pyqtSignal()
    changelog_requested = pyqtSignal()
    tour_requested = pyqtSignal()               # a click on the play symbol
    weather_requested = pyqtSignal()            # a click on the weather
    dashboard_requested = pyqtSignal()          # the Development tab's tile

    def __init__(self, entries, categories: dict[str, str], hints: dict[str, str], stage: str = "",
                 stage_note: str = ""):
        super().__init__()
        self.setAutoFillBackground(True)
        self.setMinimumSize(640, 360)               # the layout's own minimum is for a big screen: it scales down
        self.entries = {entry.tile: entry for entry in entries}       # by its tile's key (AppEntry.tile)
        self.columns: dict[str, int] = {}                # per category: the columns its tiles are laid out in
        self.scale = 1.0
        self._art: dict[tuple[str, bool], QPixmap] = {}
        outer = self.outer = QVBoxLayout(self)
        self.banner = QLabel()                      # the orange line of a portal that runs from a checkout
        self.banner.setWordWrap(True)
        self.banner.hide()
        outer.addWidget(self.banner)

        # The title and the line under it from the left edge, ☰ on their right: no icon (owner, 04-12-2026)
        top = self.top = self.upper = QHBoxLayout()
        heading = self.heading = QVBoxLayout()
        heading.setSpacing(2)
        title_row = self.title_row = QHBoxLayout()
        self.title = QLabel(APP_NAME)               # the version is in the "i" (owner, 29-11-2026)
        title_row.addWidget(self.title)
        self.stage = QLabel(stage)
        self.stage.setObjectName("stage")
        self.stage.setToolTip(stage_note)
        self.stage.setVisible(bool(stage))
        title_row.addWidget(self.stage, 0, Qt.AlignmentFlag.AlignVCenter)
        self.info = TitleInfo("", "About this portal")
        title_row.addWidget(self.info, 0, Qt.AlignmentFlag.AlignVCenter)
        self.installed = QLabel()                   # how many apps are installed, in a white box as the "i" is
        self.installed.hide()
        title_row.addWidget(self.installed, 0, Qt.AlignmentFlag.AlignVCenter)
        self.kernel = QLabel(f"Kernel {platform.release()}")    # the running kernel, in a box as the count's
        self.kernel.setToolTip(f"The kernel this system runs: {platform.release()}, {platform.version()}")
        title_row.addWidget(self.kernel, 0, Qt.AlignmentFlag.AlignVCenter)
        self.notice = NoticeButton(RED)             # the updates and reinstalls the portal found
        title_row.addWidget(self.notice, 0, Qt.AlignmentFlag.AlignVCenter)
        title_row.addStretch(1)
        heading.addLayout(title_row)
        self.hint = ElidedLabel()
        heading.addWidget(self.hint)
        heading.addStretch(1)
        top.addLayout(heading, 1)
        self.battery_row = QHBoxLayout()              # the devices' batteries, left of ☰ (owner, 22-11-2026)
        self.battery_row.setSpacing(0)
        top.addLayout(self.battery_row)
        self.batteries: list[BatteryMark] = []
        # The row under the title (owner, 02-12-2026): the wiki, the Portal Tour, the website, the window's symbols
        # and the changelog last; over the row the status, one line
        self.symbol_row = QHBoxLayout()
        self.wiki_button = SymbolButton(glyphs.book, "Open the wiki in the browser")
        self.wiki_button.clicked.connect(self.wiki_requested)
        self.tour_button = SymbolButton(glyphs.play, "Watch the Portal Tour")   # beside the wiki (owner, 04-12-2026)
        self.tour_button.clicked.connect(self.tour_requested)
        self.website_button = SymbolButton(glyphs.globe, "Open the website in the browser")
        self.website_button.clicked.connect(self.website_requested)
        self.changelog_button = SymbolButton(glyphs.changelog, "Changelog", ORANGE)
        self.changelog_button.clicked.connect(self.changelog_requested)
        self.links = [self.wiki_button, self.tour_button, self.website_button, self.changelog_button]
        for button in self.links:
            self.symbol_row.addWidget(button)
        self.symbol_row.addStretch(1)
        self.status = StatusLine()
        self.status.weather_clicked.connect(self.weather_requested)
        self.controls: list[QWidget] = [self.info]   # the header's widgets the focus can reach, the symbols among them
        self.info.installEventFilter(self)
        for button in self.links:
            self.add_control(button)
        self.symbols: list[SymbolButton] = []
        self.corner: list[SymbolButton] = []
        outer.addLayout(top)
        outer.addWidget(self.status)
        outer.addLayout(self.symbol_row)
        self.rule = QFrame()                        # a white line of 1 px between the symbols and the tabs (owner,
        self.rule.setStyleSheet(f"background:{colors().line}; border:none;")      # 02-12-2026)
        outer.addWidget(self.rule)
        self.add_control(self.notice)

        strip = QHBoxLayout()
        self.bar = QTabBar()
        self.bar.setDrawBase(False)
        self.bar.setExpanding(False)
        self.bar.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        strip.addWidget(self.bar)
        strip.addStretch(1)
        self.update_banner = UpdateBanner()         # a newer portal: Y, a click or Enter installs it
        self.add_control(self.update_banner)
        strip.addWidget(self.update_banner, 0, Qt.AlignmentFlag.AlignVCenter)
        self.strip = QWidget()                      # hidden with the tiles on the Settings page
        self.strip.setLayout(strip)
        strip.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(self.strip)
        self.stack = QStackedWidget()
        outer.addWidget(self.stack, 1)
        self.settings_page = QWidget()              # the Settings page: its pills in rows (place_settings)
        page = QVBoxLayout(self.settings_page)
        page.setContentsMargins(0, 0, 0, 0)
        self.settings_heading = QTabBar()           # one tab, drawn as the open category's
        self.settings_heading.setDrawBase(False)
        self.settings_heading.setExpanding(False)
        self.settings_heading.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.settings_heading.addTab("Settings")
        page.addWidget(self.settings_heading, 0, Qt.AlignmentFlag.AlignLeft)
        rows = QWidget()                            # the rows scroll when they do not fit (a handheld's screen)
        column = QVBoxLayout(rows)
        column.setContentsMargins(0, 0, 0, 0)
        self.settings_grid = QGridLayout()
        column.addLayout(self.settings_grid)
        column.addStretch(1)
        self.settings_scroll = QScrollArea()
        self.settings_scroll.setWidgetResizable(True)
        self.settings_scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.settings_scroll.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.settings_scroll.setStyleSheet("QScrollArea, QScrollArea > QWidget > QWidget { background:transparent; }")
        self.settings_scroll.setWidget(rows)
        QScroller.grabGesture(self.settings_scroll.viewport(), QScroller.ScrollerGestureType.TouchGesture)
        page.addWidget(self.settings_scroll, 1)
        self.settings_page.hide()
        outer.addWidget(self.settings_page, 1)
        self.setting_pills: list[HeaderPill] = []
        self.categories: list[str] = []
        self.labels: dict[str, str] = {}
        self.counted: set[str] = set()              # the categories whose tab shows a count (set_counts)
        self.pages: dict[str, QScrollArea] = {}
        self.grids: dict[str, QGridLayout] = {}
        self.tiles: dict[str, BigTile] = {}
        for category, label in categories.items():
            keys = [entry.tile for entry in entries if entry.category == category]
            if not keys:
                continue
            self._add_page(category, label, hints.get(category, ""))
            for key in keys:
                tile = BigTile(key)
                tile.navigate.connect(self.navigate)
                tile.clicked.connect(lambda _=False, k=key: self.open_requested.emit(self.entries[k]))
                tile.menu_requested.connect(lambda k=key: self.menu_requested.emit(self.entries[k]))
                self.tiles[key] = tile
        self._add_page(DEVELOPMENT, DEVELOPMENT_LABEL, hints.get(DEVELOPMENT, ""))
        self.dashboard = BigTile(DEVELOPMENT)       # its look comes from set_dashboard
        self.dashboard.navigate.connect(self.navigate)
        self.dashboard.clicked.connect(self.dashboard_requested)
        self.hints = {category: SHORT_HINTS.get(category, text) for category, text in hints.items()}
        self.full_hints = hints
        self.bar.currentChanged.connect(self._category_changed)
        self.keys = QLabel(LEGEND)
        self.keys.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        outer.addWidget(self.keys)
        self._category_changed(0)
        self.set_scale(1.0)

    def _add_page(self, category: str, label: str, hint: str) -> None:
        """A tab in the strip and its page, where reflow lays out the tiles."""
        self.categories.append(category)
        self.labels[category] = label
        content = QWidget()
        column = QVBoxLayout(content)
        column.setContentsMargins(4, 8, 4, 8)
        grid = QGridLayout()
        grid.setSpacing(GAP)
        grid.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
        column.addLayout(grid)
        column.addStretch(1)
        page = QScrollArea()
        page.setWidgetResizable(True)
        page.setFrameShape(QFrame.Shape.NoFrame)
        page.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        page.setStyleSheet("QScrollArea, QScrollArea > QWidget > QWidget { background:transparent; }")
        page.setWidget(content)
        # a touch screen swipes the page
        QScroller.grabGesture(page.viewport(), QScroller.ScrollerGestureType.TouchGesture)
        page.installEventFilter(self)               # reflow when the page itself gets its new width
        self.pages[category], self.grids[category] = page, grid
        self.stack.addWidget(page)
        self.bar.addTab(label)
        self.bar.setTabToolTip(self.bar.count() - 1, hint)

    # ------------------------------------------------------------------------------------------------ state
    def set_banner(self, text: str) -> None:
        self.banner.setText(text)
        self.banner.setVisible(bool(text))

    def set_about(self, text: str) -> None:
        """What the small "i" beside the title opens: where the apps install from, the versions."""
        self.info.set_text(text)

    def add_control(self, widget: QWidget) -> None:
        """A header widget the focus can reach with the arrow keys or the d-pad, and press with Enter or A."""
        widget.installEventFilter(self)
        self.controls.append(widget)

    def add_title_widget(self, widget: QWidget) -> None:
        """A button in the title row, after the updates' notice (a restart)."""
        self.title_row.insertWidget(self.title_row.count() - 1, widget, 0, Qt.AlignmentFlag.AlignVCenter)
        self.add_control(widget)

    def place_symbols(self, symbols: list[SymbolButton], corner: list[SymbolButton]) -> None:
        """The window's symbols, in the row under the status between the website and the changelog, and those of
        *corner* (☰, then the close symbol in the corner itself) at the top right; the focus reaches them."""
        for symbol in symbols:
            self.symbol_row.insertWidget(self.symbol_row.indexOf(self.changelog_button), symbol)
            self.add_control(symbol)
        for symbol in corner:
            self.upper.addWidget(symbol, 0, Qt.AlignmentFlag.AlignTop)
            self.add_control(symbol)
        self.symbols, self.corner = symbols, corner
        self.set_scale(self.scale)

    def set_batteries(self, devices: list[Device]) -> None:
        """One battery for each connected device with one, left of ☰; none without such a device."""
        if [mark.device for mark in self.batteries] == devices:
            return
        for mark in self.batteries:
            self.battery_row.removeWidget(mark)
            mark.deleteLater()
        self.batteries = [BatteryMark(one) for one in devices]
        for mark in self.batteries:
            mark.set_scale(self.scale)
            self.battery_row.addWidget(mark, 0, Qt.AlignmentFlag.AlignTop)

    def set_installed(self, text: str, tooltip: str = "") -> None:
        """The white box beside the "i": how many apps are installed."""
        self.installed.setText(text)
        self.installed.setToolTip(tooltip)
        self.installed.setVisible(bool(text))

    def set_status(self, loads: str, clock: str = "") -> None:
        """The status over the symbols: the CPU's and the GPU's load and temperature, then the date and time."""
        self.status.set_parts(loads, clock)

    def set_weather(self, place: str, detail: str, glyph, known: bool, tooltip: str) -> None:
        """The status' start: the weather of *place*; none without a place."""
        self.status.set_weather(place, detail, glyph, known, tooltip)

    def place_settings(self, pills: list[HeaderPill]) -> None:
        """The Settings page's pills, SETTING_COLUMNS to a row from the left (owner, 04-12-2026: no line beside
        them, what a pill does is in its tooltip); the focus reaches them there."""
        for index, pill in enumerate(pills):
            self.settings_grid.addWidget(pill, index // SETTING_COLUMNS, index % SETTING_COLUMNS)
            self.add_control(pill)
            self.setting_pills.append(pill)
        self.settings_grid.setColumnStretch(SETTING_COLUMNS, 1)    # the room to the right of the rows stays empty
        self.set_scale(self.scale)

    def in_settings(self) -> bool:
        return not self.settings_page.isHidden()

    def show_settings(self, on: bool) -> None:
        """The Settings page in place of the category strip and the tiles, the focus on its first pill; off, back to
        the tiles, the focus on the first."""
        if on == self.in_settings():
            return
        self.strip.setVisible(not on)
        self.stack.setVisible(not on)
        self.settings_page.setVisible(on)
        self.keys.setText(SETTINGS_LEGEND if on else LEGEND)
        if on:
            self.hint.setText(SETTINGS_HINT)
        else:
            self._category_changed(self.bar.currentIndex())
        self.focus_first()

    def sync(self, states: dict) -> None:
        """Show each app as its tile in the window's state of it (AppState): icon, name, marks."""
        for key, tile in self.tiles.items():
            state = states[key]
            entry = state.entry
            pixmap = self.art(entry.category, key, state.installed and not entry.withdrawn)
            tile.set_look(state.title, pixmap, state.mark(),
                          entry.changes_board and not entry.withdrawn)      # gray says enough of one not available
            tile.setToolTip(state.tip())

    def set_dashboard(self, found: bool, tooltip: str) -> None:
        """The Development tab's tile: the Nexus icon, gray while Nexus Dashboard's launcher is missing."""
        pixmap = QPixmap(str(NEXUS_ICON))
        self.dashboard.set_look(DASHBOARD_NAME, pixmap if found or pixmap.isNull() else greyed(pixmap))
        self.dashboard.setToolTip(tooltip)

    def art(self, category: str, key: str, installed: bool) -> QPixmap:
        """The app's picture, from its category's 512 px icon (else the app's own 256 px tile), gray when not
        installed; kept, as it is the same for every app of a category."""
        name = (category, installed)
        if name not in self._art:
            file = CATEGORY_ICONS / f"{category}.webp"
            if not file.is_file():
                file = APP_ICONS / f"{key}.webp"
            pixmap = QPixmap(str(file))
            self._art[name] = pixmap if installed or pixmap.isNull() else greyed(pixmap)
        return self._art[name]

    def set_counts(self, counts: dict[str, int]) -> None:
        """On each category's tab, in orange, how many of its apps the notice names, so none goes unseen on a
        category that is not open."""
        for index, category in enumerate(self.categories):
            n = counts.get(category, 0)
            self.bar.setTabText(index, f"{self.labels[category]}  ● {n}" if n else self.labels[category])
            self.bar.setTabTextColor(index, QColor(RED) if n else QColor())
        self.counted = {category for category in self.categories if counts.get(category, 0)}
        self._style_tabs()

    def tab_style(self, text: str = "") -> str:
        """The tabs' style: the open category's tab a box with a white border, its 4 corners rounded (owner,
        02-12-2026), its text *text*, dimmed on hover (owner, 02-12-2026: in place of the line under it)."""
        s = self.scale
        look = colors()
        text = text or look.tab_text
        radius, edge = round(TAB_RADIUS * s), TAB_EDGE.at(s)
        return (f"QTabBar::tab {{ font-size:{TAB_FONT.at(s)}px; font-weight:700;"
                f" padding:{round(TAB_PAD[0] * s)}px {round(TAB_PAD[1] * s)}px; margin-right:{TAB_GAP}px;"
                " background:transparent; border:none;"
                f" border-radius:{radius}px; }}"
                f"QTabBar::tab:hover {{ background:{look.tab_hover}; }}"
                f"QTabBar::tab:selected {{ background:transparent; color:{text};"
                f" border:{edge}px solid {look.tab_frame}; }}"
                f"QTabBar::tab:selected:hover {{ border-color:{look.tab_hover_frame}; }}"
                + ("" if text == RED else f"QTabBar::tab:selected:hover {{ color:{look.tab_hover_frame}; }}"))

    def _style_tabs(self) -> None:
        """The style sheet sets the open tab's text, over its tab text color: orange while its category has a count
        (owner, 02-12-2026), as the other tabs show theirs."""
        style = self.tab_style(RED if self.current_category() in self.counted else colors().tab_text)
        if self.bar.styleSheet() != style:
            self.bar.setStyleSheet(style)

    def _category_changed(self, index: int) -> None:
        self._style_tabs()
        if 0 <= index < self.stack.count() and not self.in_settings():
            self.stack.setCurrentIndex(index)
            self.hint.setText(self.hints.get(self.categories[index], ""))
            self.reflow()

    def current_category(self) -> str:
        return self.categories[self.bar.currentIndex()] if self.categories else ""

    def current_page(self) -> QScrollArea | None:
        return self.stack.currentWidget()

    def current_tiles(self) -> list[BigTile]:
        if not self.categories:
            return []
        category = self.categories[self.bar.currentIndex()]
        if category == DEVELOPMENT:
            return [self.dashboard]
        return [self.tiles[key] for key, e in self.entries.items() if e.category == category]

    def show_app(self, key: str) -> None:
        """Open the category of the app and put the focus on its tile (an app made of quickfixes: its first quickfix's):
        a line of the notice."""
        key = next((k for k, e in self.entries.items() if k == key or e.key == key), key)
        entry = self.entries.get(key)
        if entry is None or entry.category not in self.categories:
            return
        self.show_settings(False)
        self.bar.setCurrentIndex(self.categories.index(entry.category))
        tile = self.tiles[key]
        tile.setFocus()
        self.current_page().ensureWidgetVisible(tile, 0, 24)

    def restyle(self) -> None:
        """The view in the theme the widgets draw with now, after a change of theme (the Theme pill): every style
        sheet that holds a color of the theme is written again. The tiles take their line's color from the window's
        next sync()."""
        self.set_scale(self.scale)
        self.update()

    # --------------------------------------------------------------------------------------------- layout
    def set_scale(self, scale: float) -> None:
        """Everything at *scale* of its size for a 1080 p screen: a handheld's 1280 x 720 or 1280 x 800 shows the
        same view smaller, so a row of icons and a second row both fit."""
        self.scale = scale
        s = scale
        self.outer.setContentsMargins(round(MARGIN * s), round(MARGIN_TOP * s), round(MARGIN * s),
                                      round(MARGIN_BOTTOM * s))
        self.outer.setSpacing(round(ROW_GAP * s))
        self.top.setSpacing(round(HEADER_GAP * s))
        self.title_row.setSpacing(round(HEADER_GAP * s))
        self.symbol_row.setSpacing(round(SYMBOL_GAP * s))
        self.banner.setStyleSheet(f"background:{ORANGE}; color:{colors().on_orange}; font-weight:700;"
                                  f" padding:{BANNER_PAD[0]}px {BANNER_PAD[1]}px; font-size:{BANNER_FONT.at(s)}px;")
        self.title.setStyleSheet(header_font() + f"font-size:{TITLE_FONT.at(s)}px; font-weight:800;")
        theme = current_theme()
        # The category's line bold in the theme's text, the stage orange (owner, 24-11-2026: muted gray was hardly
        # readable)
        box = (f" font-size:{BOX_FONT.at(s)}px; border-radius:{round(BOX_RADIUS * s)}px;"
               f" padding:{round(BOX_PAD[0] * s)}px {round(BOX_PAD[1] * s)}px;")
        self.stage.setStyleSheet(f"background:{ORANGE}; color:{colors().on_orange}; font-weight:700;" + box)
        self.hint.setStyleSheet(f"color:{theme.text}; font-weight:700; font-size:{HINT_FONT.at(s)}px;")
        for label in (self.title, self.stage, self.hint):
            label.ensurePolished()                  # the style sheet's font size
        self.info.set_side(self.stage.fontMetrics().height() + 2 * round(BOX_PAD[0] * s))  # as high as the stage's box
        for label in (self.installed, self.kernel):
            label.setStyleSheet(f"background:{colors().box}; color:{colors().box_text}; font-weight:700;" + box)
        self.status.set_scale(s)
        self.keys.setStyleSheet(f"color:{muted(theme)}; font-size:{KEYS_FONT.at(s)}px; font-weight:700;")
        self.rule.setFixedHeight(1)
        self._style_tabs()
        self.settings_heading.setStyleSheet(self.tab_style())
        for button in (self.update_banner, self.notice):
            button.set_scale(s)
        for symbol in self.corner:
            symbol.set_scale(s)
        for mark in self.batteries:
            mark.set_scale(s)
        self.fit_symbols()
        for pill in self.setting_pills:
            pill.set_scale(s)
            pill.setFixedHeight(round(SETTING_H * s))
        self.settings_grid.setHorizontalSpacing(round(SETTING_GAPS[0] * s))
        self.settings_grid.setVerticalSpacing(round(SETTING_GAPS[1] * s))
        self.settings_page.layout().setSpacing(round(SETTINGS_GAP * s))
        for grid in self.grids.values():
            grid.setSpacing(round(GAP * s))
        for tile in [*self.tiles.values(), self.dashboard]:
            tile.set_scale(s)
        self.columns.clear()
        self.reflow()

    def fit_symbols(self) -> None:
        """The row's symbols at the view's scale, or smaller where they would not fit the window's width: the
        shortcuts on a handheld's 1280 px."""
        symbols = [*self.links[:-1], *self.symbols, self.links[-1]]
        shown = [symbol for symbol in symbols if not symbol.isHidden()]
        margins = self.outer.contentsMargins()
        room = (self.width() - margins.left() - margins.right()
                - len(shown) * self.symbol_row.spacing())
        scale = self.scale
        while True:
            for symbol in symbols:
                symbol.scale = scale
            over = sum(symbol.sizeHint().width() for symbol in shown) - room
            if scale <= SYMBOL_SMALLEST or over <= 0:
                break
            scale = round(scale - 0.02, 2)
        for symbol in symbols:
            symbol.set_scale(scale)

    def reflow(self) -> None:
        page = self.current_page()
        if page is None:
            return
        tile = round(TILE_W * self.scale)
        gap = round(GAP * self.scale)
        width = page.width() - page.verticalScrollBar().sizeHint().width() - 8
        columns = max(1, (width + gap) // (tile + gap))
        category = self.categories[self.bar.currentIndex()]
        grid = self.grids[category]
        if columns == self.columns.get(category) and grid.count():
            return
        self.columns[category] = columns
        while grid.count():
            grid.takeAt(0)
        for i, tile in enumerate(self.current_tiles()):
            grid.addWidget(tile, i // columns, i % columns)

    def eventFilter(self, watched, event) -> bool:  # noqa: N802 (Qt override)
        if event.type() == QEvent.Type.Resize and watched in self.pages.values():
            self.columns.clear()
            self.reflow()
        elif event.type() == QEvent.Type.KeyPress and watched in self.controls:
            # The arrow keys move the focus from a header control as from a tile, Page Up and Page Down change the
            # category; Enter presses a button (a pill of the Settings page presses itself).
            key = event.key()
            if key in KEYS or key in CATEGORY_KEYS:
                self.navigate(KEYS.get(key) or CATEGORY_KEYS[key])
                return True
            if key in (Qt.Key.Key_Return, Qt.Key.Key_Enter) and isinstance(watched, QAbstractButton):
                watched.click()
                return True
        return super().eventFilter(watched, event)

    def resizeEvent(self, event) -> None:  # noqa: N802 (Qt override)
        super().resizeEvent(event)
        scale = round(max(SMALLEST, min(1.0, event.size().height() / FULL_HEIGHT)), 2)
        if scale != self.scale:
            self.set_scale(scale)
        else:
            self.fit_symbols()
            self.columns.clear()
            self.reflow()

    # ------------------------------------------------------------------------------------------ navigation
    def focused_tile(self) -> BigTile | None:
        """The app's tile with the focus; None on the Development tab's tile, which has no menu and no update."""
        focus = self.window().focusWidget()
        return focus if isinstance(focus, BigTile) and focus in self.current_tiles() and focus is not self.dashboard \
            else None

    def focus_items(self) -> list[QWidget]:
        """What the focus can be on: the tiles of the open category and the header's controls (the symbols, the
        notices, the buttons of the title row)."""
        controls = [c for c in self.controls if c.isVisibleTo(self) and c.isEnabled()
                    and c.focusPolicy() != Qt.FocusPolicy.NoFocus]
        return [t for t in self.current_tiles() if t.isVisibleTo(self)] + controls

    def focused_item(self) -> QWidget | None:
        focus = self.window().focusWidget()
        return focus if focus in self.focus_items() else None

    def focus_first(self) -> None:
        """The first tile; on the Settings page, its first pill."""
        if self.in_settings():
            if self.setting_pills:
                self.setting_pills[0].setFocus()
                self.settings_scroll.ensureWidgetVisible(self.setting_pills[0], 0, 8)
            return
        tiles = self.current_tiles()
        if tiles:
            tiles[0].setFocus()

    def navigate(self, where: str) -> None:
        """A key on a tile or a control: a direction moves the focus, previous and next change the category."""
        if where in CATEGORY_KEYS.values():
            self.change_category(-1 if where == "previous" else 1)
        else:
            self.move_focus(where)

    def move_focus(self, direction: str) -> None:
        """Move the focus to the nearest tile or control that way; with nothing focused, to the first tile."""
        current = self.focused_item()
        if current is None:
            self.focus_first()
            return
        others = [item for item in self.focus_items() if item is not current]
        pos = lambda w: QRect(w.mapTo(self, w.rect().topLeft()), w.size())  # noqa: E731
        found = next_in_direction(pos(current), [pos(item) for item in others], direction)
        if found is not None:
            others[found].setFocus()
            if isinstance(others[found], BigTile):
                self.current_page().ensureWidgetVisible(others[found], 0, 24)
            elif others[found] in self.setting_pills:
                self.settings_scroll.ensureWidgetVisible(others[found], 0, 8)

    def change_category(self, step: int) -> None:
        if self.categories and not self.in_settings():
            self.bar.setCurrentIndex((self.bar.currentIndex() + step) % len(self.categories))
            self.focus_first()

    def keyPressEvent(self, event) -> None:  # noqa: N802 (Qt override)
        key = event.key()
        if key in KEYS or key in CATEGORY_KEYS:
            self.navigate(KEYS.get(key) or CATEGORY_KEYS[key])
        else:
            super().keyPressEvent(event)


class Intro(QWidget):
    """The portal's intro, about three seconds, painted over the window before it shows itself: on a dark screen a
    light sweeps across, rings open from the suite's icon, the suite's name draws itself in wide letters and
    settles, and the screen clears to the portal. Any key, click or button skips it (skip(), also called by the
    gamepad)."""

    started = pyqtSignal()                      # the animation runs: its sound starts with it
    finished = pyqtSignal()
    skipped = pyqtSignal()                      # cut short: its sound stops too

    def __init__(self, parent: QWidget, duration: int = INTRO_MS):
        super().__init__(parent)
        self.progress = 0.0
        self.title = APP_NAME.upper()           # the suite's name in capitals, as the owner wrote it
        self.logo = QPixmap(str(INTRO_LOGO if INTRO_LOGO.is_file() else LOGO_PATH))
        self._logo_at: tuple[int, float] | None = None
        self._logo_scaled = QPixmap()
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setAttribute(Qt.WidgetAttribute.WA_OpaquePaintEvent, False)
        self.animation = QVariantAnimation(self)
        self.animation.setDuration(duration)
        self.animation.setStartValue(0.0)
        self.animation.setEndValue(1.0)
        self.animation.valueChanged.connect(self._step)
        self.animation.finished.connect(self._done)
        self.done = False
        self.was_skipped = False                # skip() ended it, not its last frame
        self.banner = ""                        # INTRO_BANNER, from set_banner()
        self.banner_at = 0.0                    # the progress when it came

    def set_banner(self, text: str) -> None:
        """A banner under the name for the rest of the intro: the portal's update check answered (owner, 04-11-2026,
        as the earlier implementation's portal)."""
        self.banner, self.banner_at = text, self.progress
        self.update()

    def begin(self, wait: int = 0) -> None:
        """Show the dark first frame; the animation starts after *wait* ms (the audio output waking up)."""
        self.setGeometry(self.parentWidget().rect())
        self.raise_()
        self.show()
        self.setFocus()
        if wait:
            QTimer.singleShot(wait, self._start)      # after a skip, _start does nothing
        else:
            self._start()

    def _start(self) -> None:
        if not self.done:
            self.animation.start()
            self.started.emit()

    def skip(self) -> None:
        if not self.done:
            self.was_skipped = True
            self.skipped.emit()
        self.animation.stop()
        self._done()

    def _step(self, value) -> None:
        self.progress = float(value)
        self.update()

    def _done(self) -> None:
        if self.done:
            return
        self.done = True
        self.hide()
        self.finished.emit()
        self.deleteLater()

    def keyPressEvent(self, event) -> None:  # noqa: N802 (Qt override)
        self.skip()

    def mousePressEvent(self, event) -> None:  # noqa: N802 (Qt override)
        self.skip()

    def _logo_for(self, full: int) -> QPixmap:
        """The icon scaled once to its largest size on this screen's own pixels: drawing the 1024 px picture straight
        to a few hundred pixels, 60 times a second, would alias."""
        ratio = self.devicePixelRatioF()
        if self._logo_at != (full, ratio):
            self._logo_scaled = self.logo.scaled(round(full * ratio), round(full * ratio),
                                                 Qt.AspectRatioMode.KeepAspectRatio,
                                                 Qt.TransformationMode.SmoothTransformation)
            self._logo_scaled.setDevicePixelRatio(ratio)
            self._logo_at = (full, ratio)
        return self._logo_scaled

    @staticmethod
    def _phase(p: float, start: float, end: float) -> float:
        return min(1.0, max(0.0, (p - start) / (end - start)))

    def paintEvent(self, event) -> None:  # noqa: N802 (Qt override)
        p = self.progress
        w, h = self.width(), self.height()
        ease = QEasingCurve(QEasingCurve.Type.OutCubic)
        painter = QPainter(self)
        painter.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform)
        # Dark from the first frame (the portal is not shown before the intro), clearing at the end.
        backdrop = QColor(colors().intro_backdrop)
        backdrop.setAlphaF(1 - self._phase(p, 0.86, 1.0))
        painter.fillRect(self.rect(), backdrop)
        centre = QPointF(w / 2, h / 2 - h * 0.06)
        accent = QColor(current_theme().accent)

        # The grid of the floor, rushing toward the viewer.
        floor = self._phase(p, 0.05, 0.4) * (1 - self._phase(p, 0.8, 0.97))
        if floor > 0:
            horizon = centre.y() + h * 0.12
            line = QColor(accent)
            line.setAlphaF(0.35 * floor)
            painter.setPen(QPen(line, 1.5))
            for i in range(-12, 13):
                painter.drawLine(QPointF(w / 2 + i * w * 0.02, horizon), QPointF(w / 2 + i * w * 0.14, h))
            slide = (p * 3.0) % 1.0
            for i in range(9):
                t = ((i + slide) / 9) ** 2
                y = horizon + (h - horizon) * t
                painter.drawLine(QPointF(0, y), QPointF(w, y))

        # The sweep of light.
        sweep = self._phase(p, 0.08, 0.5)
        if 0 < sweep < 1:
            x = -w * 0.2 + ease.valueForProgress(sweep) * w * 1.4
            beam = QLinearGradient(x - w * 0.18, 0, x + w * 0.18, 0)
            clear, bright = QColor(accent), QColor(colors().intro_text)
            clear.setAlpha(0)
            bright.setAlpha(230)
            beam.setColorAt(0.0, clear)
            beam.setColorAt(0.5, bright)
            beam.setColorAt(1.0, clear)
            painter.fillRect(QRectF(x - w * 0.18, centre.y() - 3, w * 0.36, 6), beam)
            halo = QRadialGradient(QPointF(0, 0), w * 0.18)
            glow = QColor(accent)
            glow.setAlpha(120)
            halo.setColorAt(0, glow)
            glow.setAlpha(0)
            halo.setColorAt(1, glow)
            painter.save()
            painter.translate(x, centre.y())
            painter.scale(1, 0.18)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(halo)
            painter.drawEllipse(QPointF(0, 0), w * 0.18, w * 0.18)
            painter.restore()

        # The rings.
        for i in range(3):
            ring = self._phase(p, 0.22 + i * 0.07, 0.72 + i * 0.05)
            if 0 < ring < 1:
                radius = ease.valueForProgress(ring) * min(w, h) * (0.32 + 0.12 * i)
                colour = QColor(accent)
                colour.setAlphaF((1 - ring) * 0.8)
                painter.setPen(QPen(colour, 3 - i * 0.7))
                painter.setBrush(Qt.BrushStyle.NoBrush)
                painter.drawEllipse(centre, radius, radius)

        # The icon.
        appear = ease.valueForProgress(self._phase(p, 0.2, 0.5))
        fade = 1 - self._phase(p, 0.86, 1.0)
        if not self.logo.isNull() and appear > 0:
            size = int(min(w, h) * LOGO_SHARE * (0.7 + 0.3 * appear))
            glow = QRadialGradient(centre, size)
            tint = QColor(accent)
            tint.setAlphaF(0.5 * appear * fade)
            glow.setColorAt(0, tint)
            tint.setAlpha(0)
            glow.setColorAt(1, tint)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(glow)
            painter.drawEllipse(centre, size, size)
            painter.setOpacity(appear * fade)
            painter.drawPixmap(QRect(int(centre.x() - size / 2), int(centre.y() - size / 2), size, size),
                               self._logo_for(int(min(w, h) * LOGO_SHARE)))
            painter.setOpacity(1.0)

        # The suite's name, in wide letters that close up as it lands.
        text = self._phase(p, 0.38, 0.75)
        if text > 0:
            font = QFont(self.font())
            font.setPixelSize(max(INTRO_NAME[1], int(h * INTRO_NAME[0])))
            font.setBold(True)
            spacing = 0.9 - 0.7 * ease.valueForProgress(text)
            font.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, font.pixelSize() * spacing)
            painter.setFont(font)
            colour = QColor(colors().intro_text)
            colour.setAlphaF(ease.valueForProgress(text) * fade)
            painter.setPen(colour)
            box = QRect(0, int(centre.y() + min(w, h) * 0.17), w, font.pixelSize() * 2)
            painter.drawText(box, int(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignVCenter), self.title)

        # The banner under the name: white capitals on the suite's orange, fading in when the update check answers.
        if self.banner:
            font = QFont(self.font())
            font.setPixelSize(max(INTRO_BANNER_FONT[1], int(h * INTRO_BANNER_FONT[0])))
            font.setWeight(QFont.Weight.ExtraBold)
            font.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, font.pixelSize() * 0.12)
            painter.setFont(font)
            metrics = painter.fontMetrics()
            pad = font.pixelSize()
            width, height = metrics.horizontalAdvance(self.banner) + 2 * pad, metrics.height() + pad
            top = centre.y() + min(w, h) * 0.17 + max(INTRO_NAME[1], int(h * INTRO_NAME[0])) * 2 + h * 0.03
            plate = QRectF((w - width) / 2, top, width, height)
            painter.setOpacity(min(1.0, (p - self.banner_at) / BANNER_IN) * fade)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(ORANGE))
            painter.drawRoundedRect(plate, height / 4, height / 4)
            painter.setPen(QColor(colors().on_orange))
            painter.drawText(plate, int(Qt.AlignmentFlag.AlignCenter), self.banner)
            painter.setOpacity(1.0)
        painter.end()
