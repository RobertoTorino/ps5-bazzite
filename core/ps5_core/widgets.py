# SPDX-License-Identifier: GPL-3.0-or-later
"""Reusable widgets: status pills, metric boxes, header pills, terminal, text dialogs and the rounded tooltip.

The tooltip is Wayland-safe, set_button_active() marks an active control, and show_tooltip()/hide_tooltip() provide
transient help."""

from __future__ import annotations

from typing import NamedTuple

from PyQt6 import sip
from PyQt6.QtCore import QEvent, QObject, QPoint, QPointF, QRect, QRectF, QSize, Qt, pyqtSignal
from PyQt6.QtGui import QColor, QFont, QFontDatabase, QPainter, QPainterPath, QPen
from PyQt6.QtWidgets import (
    QAbstractItemView, QAbstractSpinBox, QApplication, QComboBox, QDialog, QDialogButtonBox, QFrame, QHBoxLayout,
    QHeaderView, QLabel, QMenu, QPlainTextEdit, QPushButton, QScrollBar, QSizePolicy, QSlider, QTabBar, QToolButton,
    QToolTip, QVBoxLayout, QWidget,
)

from .text import plain_tooltip, window_title
from .theme import outline as theme_outline
from .theme import ring
from .theme import (ACTIVE_RED, ACTIVE_RED_HOVER, BLUE, GREY, STATE_COLORS, THEME, Theme, header_font, muted,
                    surface_style)

# The theme the widgets draw with: the suite's chosen one (theme.py), unless an app sets its own with set_theme().
_theme: Theme = THEME


def current_theme() -> Theme:
    return _theme


def set_theme(theme: Theme) -> None:
    global _theme
    _theme = theme


class Popups(NamedTuple):
    """How a tooltip and an info symbol's text look. The defaults are an app window's; a full-screen window, read
    from the couch, sets its own (full/popups.py)."""

    font: int = 0                       # px; 0 is the app's own font
    width: int = 380                    # the widest before it wraps
    tip_padding: str = "6px 8px"
    info_padding: str = "8px 10px"
    radius: int = 6
    background: str = "palette(window)"

    def style(self, border: str, padding: str) -> str:
        size = f" font-size:{self.font}px;" if self.font else ""
        return (f"QLabel {{ background:{self.background}; color:palette(window-text); border:1px solid {border}; "
                f"border-radius:{self.radius}px; padding:{padding};{size} }}")


_popups = Popups()


def set_popups(popups: Popups) -> None:
    global _popups
    _popups = popups
    if RoundedToolTip._instance is not None and not sip.isdeleted(RoundedToolTip._instance):
        RoundedToolTip._instance.restyle()


def accent() -> str:
    """The accent of the theme the widgets draw with: the main action."""
    return _theme.accent


def outline() -> str:
    """The border under the mouse and with the focus, in the theme the widgets draw with (theme.outline)."""
    return theme_outline(_theme)


def state_colour(kind: str) -> str | None:
    """A state's color in the theme the widgets draw with: None for neutral. A failure is the theme's own red where
    it has one (Nexus), our orange otherwise (owner, 05-12-2026)."""
    if kind == "neutral":
        return None
    return _theme.red if kind == "bad" and _theme.red else STATE_COLORS.get(kind)


class StatusPill(QLabel):
    """A short state word on the theme's surface, its state as a colored left edge: Active, Not mounted, ...
    Neutral has no color."""

    def __init__(self, text: str = "", parent: QWidget | None = None):
        text = text or "Unknown"
        super().__init__(text, parent)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setMinimumWidth(110)
        self.set_status(text, "neutral")

    def set_status(self, text: str, kind: str, tooltip: str = "") -> None:
        self.setText(text)
        self.setToolTip(tooltip)
        colour = state_colour(kind)
        self.setStyleSheet(surface_style(colour, "QLabel", 6, theme=_theme)      # padding 3px 10px inside the border
                           + "QLabel { font-weight:600; padding:2px 9px 2px 6px; }")


class StatusText(QWidget):
    """A state next to an app's title: a colored dot and the state in bold, in the color of its kind, the same
    set_status() as StatusPill. Lighter than a pill in a header; neutral uses the normal text color. With a *name*
    (owner, 22-11-2026: the dot shows the state) the window shows the name alone, such as Steam, in green when the
    kind is ok and orange otherwise, and the state opens the tooltip; text() and kind are still the state's."""

    def __init__(self, text: str = "", parent: QWidget | None = None, name: str = ""):
        super().__init__(parent)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(4, 0, 4, 0)
        layout.setSpacing(6)
        self.dot = QLabel("●")
        self.label = QLabel()
        layout.addWidget(self.dot)
        layout.addWidget(self.label)
        self.kind, self.name, self.state = "", name, ""
        self.set_status(text or "Unknown", "neutral")

    def set_status(self, text: str, kind: str, tooltip: str = "") -> None:
        self.kind, self.state = kind, text
        self.label.setText(self.name or text)
        self.setToolTip("\n".join(t for t in (text, tooltip) if t) if self.name else tooltip)
        if self.name:                                   # two colors (owner, 22-11-2026): green when all is well, else orange
            kind = "ok" if kind == "ok" else "bad"
        colour = state_colour(kind)
        style = f"color:{colour};" if colour else "color:palette(window-text);"
        self.dot.setStyleSheet(style + "font-size:14px;")
        self.label.setStyleSheet(style + "font-weight:700; font-size:14px;")

    def text(self) -> str:
        return self.state

    def shown(self) -> str:
        """What the window shows: the name, or the state when there is none."""
        return self.label.text()


class MetricBox(QFrame):
    """One box of a header row: a big value with a caption, centered like the stats boxes of Board Test
    (centered=False: left-aligned). On the theme's surface, *color* as its left edge (GRAY: none)."""

    MIN_WIDTH = 120

    def __init__(self, caption: str, colour: str = GREY, parent: QWidget | None = None, centred: bool = True):
        super().__init__(parent)
        self.peers: list[MetricBox] = []        # same_width(): the boxes this one keeps its width with
        self.set_colour(colour)
        self.setMinimumWidth(self.MIN_WIDTH)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 7, 11, 7)         # 12, 8, 12, 8 inside the border
        layout.setSpacing(0)
        self.value = QLabel("—")
        self.value.setStyleSheet(header_font() + "font-size:22px; font-weight:800;")
        self.caption = QLabel(caption)
        self.caption.setStyleSheet("font-size:12px; font-weight:600;")
        for label in (self.value, self.caption):
            if centred:
                label.setAlignment(Qt.AlignmentFlag.AlignHCenter)
            layout.addWidget(label)

    def set_fonts(self, value: int, caption: int) -> None:
        """Both lines at another size, in px, for a window read from the couch."""
        self.value.setStyleSheet(header_font() + f"font-size:{value}px; font-weight:800;")
        self.caption.setStyleSheet(f"font-size:{caption}px; font-weight:600;")
        if self.peers:
            _even(self.peers)

    def set_value(self, text: str, tooltip: str = "") -> None:
        self.value.setText(text)
        self.setToolTip(tooltip)
        if self.peers:
            _even(self.peers)

    def set_colour(self, colour: str) -> None:
        """The box's state or category color, its left edge; GRAY (neutral) shows the suite's blue, as the portal's
        pills (owner, 26-10-2026)."""
        self.setStyleSheet(surface_style(BLUE if colour == GREY else colour, theme=_theme)
                           + "QLabel { background:transparent; border:none; }")


class Pill(MetricBox):
    """A header pill that is a button, as the apps' status boxes look: the value in large type, what it is under
    it; the accent edge under the mouse or the keyboard focus. A click, Enter or Space emits clicked."""

    clicked = pyqtSignal()

    def __init__(self, value: str, caption: str, tooltip: str = "", colour: str = GREY):
        super().__init__(caption, colour)
        self.setObjectName("pill")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)      # never cut off
        self.set_value(value, tooltip)

    def set_colour(self, colour: str) -> None:
        super().set_colour(colour)
        # A pill that cannot be clicked (setEnabled(False)) shows its text muted, as a disabled button does.
        # The rule is on the labels' own state: Qt ignores an ancestor's pseudo-state in a selector, so
        # "#pill:disabled QLabel" would mute every pill.
        self.setStyleSheet(self.styleSheet() + f"#pill:hover, #pill:focus {{ border-color:{outline()}; }}"
                           f"#pill QLabel:disabled {{ color:{muted(_theme)}; }}")

    def mouseReleaseEvent(self, event) -> None:  # noqa: N802 (Qt override)
        if event.button() == Qt.MouseButton.LeftButton and self.rect().contains(event.position().toPoint()):
            self.clicked.emit()
        super().mouseReleaseEvent(event)

    def keyPressEvent(self, event) -> None:  # noqa: N802 (Qt override)
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Space):
            self.clicked.emit()
            return
        super().keyPressEvent(event)

    def click(self) -> None:
        self.clicked.emit()


class ActionPill(Pill):
    """An action as a pill, not a small button (owner, 16-11-2026): the action in large type, what it works on under
    it. It stands in for a QPushButton: text(), setText(), setMenu() (the menu opens under it on a click) and click(),
    which, as a button's, does nothing while the pill is off."""

    def __init__(self, text: str, caption: str, tooltip: str = "", colour: str = GREY):
        super().__init__(text, caption, tooltip, colour)
        self.menu: QMenu | None = None
        self.clicked.connect(self.open_menu)

    def text(self) -> str:
        return self.value.text()

    def setText(self, text: str) -> None:  # noqa: N802 (as QPushButton's)
        self.set_value(text, self.toolTip())

    def setMenu(self, menu: QMenu | None) -> None:  # noqa: N802 (as QPushButton's)
        self.menu = menu

    def open_menu(self) -> None:
        if self.menu is not None:
            self.menu.popup(self.mapToGlobal(self.rect().bottomLeft()))

    def click(self) -> None:
        if self.isEnabled():
            self.clicked.emit()


def same_width(boxes: list[MetricBox]) -> None:
    """A row of boxes or pills all as wide as the widest, and again whenever a value changes."""
    for box in boxes:
        box.peers = boxes
        box.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
    _even(boxes)


def _even(boxes: list[MetricBox]) -> None:
    # floor: a width the row's places have at least, set by a card whose page needs more than five places do
    width = max([getattr(boxes[0], "floor", MetricBox.MIN_WIDTH), *(box.sizeHint().width() for box in boxes)])
    for box in boxes:
        box.setMinimumWidth(width)


class Terminal(QPlainTextEdit):
    """Read-only monospace output (systemctl status, journal, raw config, script output)."""

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setReadOnly(True)
        self.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
        self.setFont(QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont))

    def set_text(self, text: str) -> None:
        """Replace the text; stays scrolled to the end if it was there, so a growing log can be followed."""
        bar = self.verticalScrollBar()
        at_end = bar.value() >= bar.maximum() - 2
        self.setPlainText(text)
        if at_end:
            bar.setValue(bar.maximum())


class TextDialog(QDialog):
    """A title, a block of monospace text and a Close button."""

    def __init__(self, title: str, text: str, parent: QWidget | None = None):
        super().__init__(parent)
        self.setWindowTitle(window_title(title))
        self.resize(820, 520)
        layout = QVBoxLayout(self)
        self.terminal = Terminal()
        self.terminal.setPlainText(text)
        self.terminal.setToolTip(plain_tooltip(title))
        layout.addWidget(self.terminal, 1)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)


def about(name: str, version: str, info: str = "") -> str:
    """An info symbol's text in the header (owner, 05-12-2026: the version is there, not in the title): the app's
    name and version, then *info* (what it does, its links)."""
    return f"<b>{name}</b><br>Version {version}" + (f"<br><br>{info}" if info else "")


class AppHeader(QHBoxLayout):
    """The first line of every app window, from the left edge: the title row (the name, then the app's states and,
    on the right, its actions and its info symbol) and a second row below it (status boxes or the app's main
    controls). No icon (owner, 04-12-2026: the big icon on the left is gone from the portal and every app).
    No version in the title: the info symbol at the right end shows it on a click, with what the app does
    (owner, 05-12-2026, as the emulator managers' about_symbol()). An app without a version gets no info symbol."""

    def __init__(self, name: str, version: str = "", info: str = "",
                 tooltip: str = "The version and what the app does"):
        super().__init__()
        right = QVBoxLayout()
        right.setSpacing(6)
        self.name, self.version = name, version
        self.title = QLabel(name)
        self.title.setStyleSheet(header_font() + "font-size:24px; font-weight:800;")
        self.title_row = QHBoxLayout()
        self.title_row.addWidget(self.title)
        self.title_row.addStretch(1)
        self._states = 0
        self.info: InfoButton | None = None
        if version:
            self.info = InfoButton(self.about(info), tooltip)
            self.title_row.addWidget(self.info)
        self.second_row = QHBoxLayout()
        self.second_row.setSpacing(8)
        right.addLayout(self.title_row)
        right.addLayout(self.second_row)
        self.right = right
        self.addLayout(right, 1)

    def about(self, info: str = "") -> str:
        """The info symbol's text: the app's name and version, then *info* (what it does, its links)."""
        return about(self.name, self.version, info)

    def set_info(self, info: str, tooltip: str = "") -> None:
        """What the app does under its version in the info symbol, and the symbol's tooltip."""
        if self.info is not None:
            self.info.set_text(self.about(info))
            if tooltip:
                self.info.setToolTip(tooltip)

    def add_state(self, widget: QWidget) -> None:
        """Beside the title: a StatusText, a badge."""
        self._states += 1
        self.title_row.insertWidget(self._states, widget)

    def add_action(self, widget: QWidget) -> None:
        """At the right end of the title row, before the info symbol: Refresh, Check again."""
        if self.info is not None:
            self.title_row.insertWidget(self.title_row.indexOf(self.info), widget)
        else:
            self.title_row.addWidget(widget)

    def add_second(self, item: QWidget | QHBoxLayout, stretch: int = 0) -> None:
        """Left to right on the second row."""
        if isinstance(item, QWidget):
            self.second_row.addWidget(item, stretch)
        else:
            self.second_row.addLayout(item, stretch)

    def add_row(self) -> QHBoxLayout:
        """One more row under the second, for the boxes and pills that do not fit on it (owner, 21-11-2026: five on
        a row at most, the rest on a row below, and no pill alone in the title row)."""
        row = QHBoxLayout()
        row.setSpacing(self.second_row.spacing())
        self.right.addLayout(row)
        return row


def page_header(title: str) -> tuple[QHBoxLayout, QLabel]:
    header = QHBoxLayout()
    label = QLabel(title)
    label.setStyleSheet("font-size:20px; font-weight:700;")
    header.addWidget(label)
    header.addStretch(1)
    return header, label


class WrappedLabel(QLabel):
    """A word-wrapped label whose minimum height follows its width. A wrapped QLabel tells its layout a minimum of
    one line, whatever it wraps to, so a window at its minimum height takes the extra lines from the widget below
    with the stretch (owner, 24-10-2026: PS5 RPCS3 Manager's Settings tab, its Sound box squeezed unreadable under the
    three-line introduction). Here the minimum is the height the text needs at the label's width."""

    def __init__(self, text: str = "", parent: QWidget | None = None):
        super().__init__(text, parent)
        self.setWordWrap(True)

    def resizeEvent(self, event) -> None:  # noqa: N802 (Qt override)
        super().resizeEvent(event)
        self._follow()

    def setText(self, text: str) -> None:  # noqa: N802 (Qt override)
        super().setText(text)
        if self.width() > 0:
            self._follow()

    def _follow(self) -> None:
        self.setMinimumHeight(0)                # QLabel measures no lower than the minimum it has: let go first
        self.setMinimumHeight(max(0, self.heightForWidth(self.width())))


def hint_label(text: str, follow_height: bool = False) -> QLabel:
    """Secondary, word-wrapped explanation text under a control. *follow_height*: a WrappedLabel, whose minimum
    height follows its width, for a text above a widget that must not be squeezed."""
    label = WrappedLabel(text) if follow_height else QLabel(text)
    label.setWordWrap(True)
    label.setStyleSheet("color:palette(placeholder-text);")
    label.setOpenExternalLinks(True)
    return label


class RoundSymbol(QToolButton):
    """A round symbol of the title row, in PS5 CU Unlock's look (owner, 03-12-2026; every app's, 05-12-2026): a
    circle in the window's color, a thin ring (theme.ring()), silver under the mouse and with the focus, and a sign
    in the middle, 28 px. Each sign is drawn to the same square in the ring's center, so a letter and a drawing are
    one size and centered alike. The sign is the theme's text, gray while the symbol is off."""

    SIZE = 28
    FILLED_SIZE = 22            # a theme without round symbols (Nexus): filled in its accent, as before
    SIGN = 0.5                  # the sign's square, as a part of SIZE
    FILLED_STYLE = "font-weight:800; padding:0;"     # the sign's look when filled
    FILLED_EXTRA = ""                                # more of its style sheet when filled

    def __init__(self, tooltip: str = "", parent: QWidget | None = None):
        super().__init__(parent)
        self.setToolTip(tooltip)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.restyle()

    def round(self) -> bool:
        """Whether the theme the widgets draw with has round symbols (every theme of the suite does)."""
        return _theme.round_symbols

    def restyle(self) -> None:
        """In the theme the widgets draw with now, again after a change of theme: drawn in paintEvent when round,
        a style sheet when filled."""
        side = self.SIZE if self.round() else self.FILLED_SIZE
        self.setFixedSize(side, side)
        if self.round():
            self.setStyleSheet("")
        else:
            self.setStyleSheet(
                f"QToolButton {{ border:1px solid {accent()}; border-radius:{side // 2}px; color:white; "
                f"background:{accent()}; {self.FILLED_STYLE} }}"
                "QToolButton:hover, QToolButton:focus { border-color:white; }" + self.FILLED_EXTRA)
        self.update()

    def colour(self) -> str:
        """The sign's color: the theme's text, gray while off."""
        return _theme.text if self.isEnabled() else muted(_theme)

    def paintEvent(self, event) -> None:  # noqa: N802 (Qt override)
        if not self.round():
            super().paintEvent(event)               # the style sheet draws it
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(QPen(QColor(outline() if self.hasFocus() or self.underMouse() else ring(_theme)), 1))
        painter.setBrush(QColor(_theme.window))
        painter.drawEllipse(QRectF(0.5, 0.5, self.SIZE - 1, self.SIZE - 1))
        self.draw_sign(painter, QPointF(self.SIZE / 2, self.SIZE / 2), self.SIZE * self.SIGN, QColor(self.colour()))

    def draw_sign(self, painter: QPainter, centre: QPointF, side: float, colour: QColor) -> None:
        """The sign: the button's text. A symbol with a drawing of its own draws that instead."""
        self.draw_letter(painter, centre, side, colour)

    def draw_letter(self, painter: QPainter, centre: QPointF, side: float, colour: QColor) -> None:
        """The button's text as a shape, scaled to fit *side* and centered on *center*."""
        font = QFont(self.font())
        font.setWeight(QFont.Weight.ExtraBold)
        path = QPainterPath()
        path.addText(0, 0, font, self.text())
        box = path.boundingRect()
        scale = side / max(box.width(), box.height())
        painter.translate(centre)
        painter.scale(scale, scale)
        painter.translate(-box.center())
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(colour)
        painter.drawPath(path)


class InfoButton(RoundSymbol):
    """A round italic "i" (CU Unlock's look) that shows an explanation when clicked: what the app
    does, or a text that a window has no room for, where a line of hint text would take the room
    (owner, 01-11-2026: where space is limited, an info symbol that opens the text, instead of long lines of text
    in the window). The text is rich text, as hint_label()'s, with its links clickable; it opens below the button
    in the tooltip's style and stays until a click anywhere, so it can be read at leisure."""

    FILLED_STYLE = "font-weight:800; font-family:Georgia, serif; font-style:italic; padding:0;"

    def __init__(self, text: str, tooltip: str = "What this does", parent: QWidget | None = None):
        super().__init__(tooltip, parent)
        self.text_ = text
        self.popup: QWidget | None = None
        self.opens = None                   # a function taking a link's URL: the app opens it itself then
        self.setText("i")
        font = QFont("Georgia")                     # the italic serif "i"
        font.setStyleHint(QFont.StyleHint.Serif)
        font.setItalic(True)
        self.setFont(font)
        self.clicked.connect(self.show_text)

    def set_text(self, text: str) -> None:
        self.text_ = text

    def border(self) -> str:
        """The frame of the opened text: the accent (symbols.InfoSymbol: the outline)."""
        return accent()

    def show_text(self) -> None:
        """Opens the text below the button. A Qt popup closes by itself on a click outside it or Escape."""
        if self.popup is not None and not sip.isdeleted(self.popup):
            self.popup.deleteLater()
        # Wayland maps a popup relative to a parent surface, so it is a child of the button's window.
        self.popup = QWidget(self.window(), Qt.WindowType.Popup | Qt.WindowType.FramelessWindowHint)
        self.popup.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.popup.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        box = QVBoxLayout(self.popup)
        box.setContentsMargins(0, 0, 0, 0)
        label = QLabel(self.text_)
        label.setWordWrap(True)
        label.setOpenExternalLinks(self.opens is None)
        label.setTextInteractionFlags(Qt.TextInteractionFlag.TextBrowserInteraction)
        label.setStyleSheet(_popups.style(self.border(), _popups.info_padding))
        label.ensurePolished()
        label.setFixedWidth(min(_popups.width, max(label.sizeHint().width(), 200)))
        if self.opens is not None:
            label.linkActivated.connect(self.opens)
        label.linkActivated.connect(lambda _url: self.popup.close())
        box.addWidget(label)
        self.popup.adjustSize()
        self.popup.move(RoundedToolTip._place(self.mapToGlobal(QPoint(-12, self.height() - 12)), self.popup.size()))
        self.popup.show()


class RefreshButton(RoundSymbol):
    """A round refresh symbol, of the InfoButton's size and look, for the right end of the title row (owner,
    21-11-2026: a card has no Refresh pill, and no pill stands alone in the title row)."""

    FILLED_STYLE = "font-weight:800; padding:0 0 2px 0;"

    @property
    def FILLED_EXTRA(self) -> str:  # noqa: N802 (as the class attribute it replaces)
        return f"QToolButton:disabled {{ background:{muted(_theme)}; border-color:{muted(_theme)}; }}"

    def __init__(self, tooltip: str = "Read again", parent: QWidget | None = None):
        super().__init__(tooltip, parent)
        self.setText("\u21bb")


class ShareButton(RoundSymbol):
    """A round share symbol, of the RefreshButton's size and look, three dots joined by two lines as on a phone
    (owner, 29-11-2026, in CU Unlock). No font has the symbol, so it is drawn. Off, its dots are gray."""

    def __init__(self, tooltip: str = "Share", parent: QWidget | None = None):
        super().__init__(tooltip, parent)

    def draw_sign(self, painter: QPainter, centre: QPointF, side: float, colour: QColor) -> None:
        top, middle, bottom = (centre + QPointF(side * 0.30, -side * 0.32), centre + QPointF(-side * 0.30, 0),
                               centre + QPointF(side * 0.30, side * 0.32))
        painter.setPen(QPen(colour, max(1.5, self.SIZE / 14)))
        painter.drawLine(top, middle)
        painter.drawLine(middle, bottom)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(colour)
        for point in (top, middle, bottom):
            painter.drawEllipse(point, side * 0.18, side * 0.18)


def set_button_active(button: QPushButton, active: bool) -> None:
    """Fill a plain toggle button orange while the state it switches is on; otherwise leave it in the native look.
    The height is frozen at the native size hint on first use, so the orange style cannot change the size."""
    if button.property("activeRed") is None:
        button.setFixedHeight(button.sizeHint().height())
    if button.property("activeRed") == active:
        return
    button.setProperty("activeRed", active)
    if active:
        # Setting the border makes the stylesheet paint the whole button, so the fill is solid instead of being
        # blended over the native gradient. No font change, so the text weight matches the neighbors.
        button.setStyleSheet(f"QPushButton {{ background:{ACTIVE_RED}; color:white; border:1px solid {ACTIVE_RED}; "
                             "border-radius:3px; }"
                             f"QPushButton:hover {{ background:{ACTIVE_RED_HOVER};"
                             f" border-color:{_theme.outline or ACTIVE_RED_HOVER}; }}")
    else:
        button.setStyleSheet("")


def accent_button(text: str, tooltip: str = "") -> QPushButton:
    """The page's main action, outlined in the accent color like the selected nav item."""
    button = QPushButton(text)
    button.setToolTip(tooltip)
    button.setMinimumHeight(36)
    button.setCursor(Qt.CursorShape.PointingHandCursor)
    button.setStyleSheet(f"QPushButton {{ border:2px solid {accent()}; border-radius:6px; padding:4px 16px; font-weight:700; }}"
                         f"QPushButton:disabled {{ border-color:palette(mid); color:palette(mid); }}")
    return button


class RoundedToolTip(QObject):
    """Every tooltip of the app with rounded corners and a thin border in the outline (silver in the suite's themes).

    Qt's own tooltip window cannot have transparent corners, so this shows a translucent frameless label
    instead. RoundedToolTip.install(app) filters the tooltip events of all widgets, list/table items, header
    sections and tabs; show_tooltip()/hide_tooltip() are for tooltips shown by hand (chart hovers)."""

    _instance: RoundedToolTip | None = None
    _HIDE_ON = (QEvent.Type.MouseButtonPress, QEvent.Type.Wheel, QEvent.Type.KeyPress,
                QEvent.Type.WindowDeactivate)
    # Clicks go through it to the widget below so a tooltip cannot intercept a button click.
    _FLAGS = Qt.WindowType.ToolTip | Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowTransparentForInput

    def __init__(self, parent: QObject | None = None):
        super().__init__(parent)
        self._owner: QWidget | None = None      # the widget the tooltip belongs to
        self._area = QRect()                    # where in the owner the text applies (an item, a section)
        self._build_popup(None)

    def _build_popup(self, top: QWidget | None) -> None:
        # Wayland can only map a popup relative to a parent surface, so the popup is a child of the hovered
        # widget's window (Qt's own QToolTip does the same); the window flags keep it a top-level window.
        # A translucent window paints no style sheet of its own, so the styled label sits inside one.
        self.popup = QWidget(top, self._FLAGS)
        self.popup.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.popup.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        box = QVBoxLayout(self.popup)
        box.setContentsMargins(0, 0, 0, 0)
        self.label = QLabel()
        self.label.setTextFormat(Qt.TextFormat.AutoText)
        self.restyle()
        box.addWidget(self.label)
        self.destroyed.connect(self.popup.deleteLater)

    def restyle(self) -> None:
        """The tooltip's border in the theme the widgets draw with now: again after a change of theme."""
        if not sip.isdeleted(self.popup):
            self.label.setStyleSheet(_popups.style(outline(), _popups.tip_padding))

    @classmethod
    def install(cls, app: QApplication) -> RoundedToolTip:
        tip = cls(app)
        app.installEventFilter(tip)
        # Off again when the app quits: the filter sees every event, also those of widgets and sockets that are
        # destroyed after the event loop has ended, when Python is tearing down (Bazzite NetcatGUI crashed at
        # exit on them, 15-10-2026).
        app.aboutToQuit.connect(lambda: app.removeEventFilter(tip))
        cls._instance = tip
        return tip

    @classmethod
    def uninstall(cls) -> None:
        """Take the installed tooltip off the app. For tests: without an event loop aboutToQuit never comes, so a
        test session calls this in its teardown, before Python's final garbage collection (pytest, 29-10-2026)."""
        tip, cls._instance = cls._instance, None
        app = QApplication.instance()
        if tip is not None and app is not None and not sip.isdeleted(tip):
            app.removeEventFilter(tip)

    def show_text(self, pos: QPoint, text: str, owner: QWidget | None = None, area: QRect | None = None) -> None:
        if not text:
            self.hide()
            return
        self._owner = owner
        self._area = area if area is not None else (owner.rect() if owner is not None else QRect())
        top = owner.window() if owner is not None else None
        if sip.isdeleted(self.popup):                       # died with the window it was last shown over
            self._build_popup(top)
        elif top is not self.popup.parentWidget():
            self.popup.setParent(top, self._FLAGS)
            self.popup.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
            self.popup.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.label.setText(text)
        self.label.setWordWrap(False)
        self.label.setMinimumWidth(0)
        self.label.setMaximumWidth(16777215)
        if self.label.sizeHint().width() > _popups.width:
            self.label.setWordWrap(True)
            self.label.setFixedWidth(_popups.width)
        self.label.adjustSize()
        self.popup.adjustSize()
        self.popup.move(self._place(pos, self.popup.size()))
        self.popup.show()
        self.popup.raise_()

    @staticmethod
    def _place(cursor: QPoint, size: QSize) -> QPoint:
        """Below and right of the cursor; above or left of it where the screen has no room, as Qt's own QToolTip
        does. Clamped into the screen only after that, so it never comes to lie over the cursor."""
        pos = cursor + QPoint(12, 16)
        screen = QApplication.screenAt(cursor) or QApplication.primaryScreen()
        if screen is None:
            return pos
        geo = screen.availableGeometry()
        if pos.x() + size.width() > geo.right():
            pos.setX(cursor.x() - 4 - size.width())
        if pos.y() + size.height() > geo.bottom():
            pos.setY(cursor.y() - 4 - size.height())
        pos.setX(max(geo.left(), min(pos.x(), geo.right() - size.width())))
        pos.setY(max(geo.top(), min(pos.y(), geo.bottom() - size.height())))
        return pos

    def hide(self) -> None:
        self._owner = None
        if hasattr(self, "popup") and not sip.isdeleted(self.popup) and self.popup.isVisible():
            self.popup.hide()

    @staticmethod
    def _text_at(obj: QWidget, pos: QPoint) -> tuple[str | None, QRect]:
        """Tooltip text at pos in obj and the area it applies to; None when obj has no tooltip handling."""
        view = obj.parent()
        if isinstance(view, QAbstractItemView) and obj is view.viewport():
            if isinstance(view, QHeaderView):
                section = view.logicalIndexAt(pos)
                model = view.model()
                if section < 0 or model is None:
                    return "", QRect()
                text = model.headerData(section, view.orientation(), Qt.ItemDataRole.ToolTipRole)
                start, size = view.sectionViewportPosition(section), view.sectionSize(section)
                area = (QRect(start, 0, size, obj.height()) if view.orientation() == Qt.Orientation.Horizontal
                        else QRect(0, start, obj.width(), size))
                return str(text or ""), area
            index = view.indexAt(pos)
            if not index.isValid():
                return "", QRect()
            return str(index.data(Qt.ItemDataRole.ToolTipRole) or ""), view.visualRect(index)
        if isinstance(obj, QTabBar):                    # a tab's own tooltip (setTabToolTip), not the bar's
            index = obj.tabAt(pos)
            if index < 0:
                return obj.toolTip() or None, obj.rect()
            return obj.tabToolTip(index) or obj.toolTip() or "", obj.tabRect(index)
        return obj.toolTip() or None, obj.rect()

    def eventFilter(self, obj: QObject, event: QEvent) -> bool:
        if not hasattr(self, "popup"):
            return False                # Python already tore this object down (garbage collection at exit)
        kind = event.type()
        if kind == QEvent.Type.ToolTip:
            if not isinstance(obj, QWidget):
                return False
            text, area = self._text_at(obj, event.pos())
            if text is None:
                return False            # nothing here: Qt passes the event on to the parent widget
            self.show_text(event.globalPos(), text, obj, area)
            return True
        if self._owner is not None or (not sip.isdeleted(self.popup) and self.popup.isVisible()):
            if kind in self._HIDE_ON:
                self.hide()
            elif obj is self._owner:
                if kind in (QEvent.Type.Leave, QEvent.Type.Hide):
                    self.hide()
                elif kind in (QEvent.Type.MouseMove, QEvent.Type.HoverMove) and not self._area.contains(event.position().toPoint()):
                    self.hide()
        return False


class WheelGuard(QObject):
    """The mouse wheel changes a list, a number field or a slider only after a click on it (owner, 26-11-2026: a
    wheel turn over a window changed every value the pointer passed). Until then the wheel scrolls the page under
    it. WheelGuard.install(app) filters the wheel events of all widgets."""

    _instance: WheelGuard | None = None
    _GUARDED = (QComboBox, QAbstractSpinBox, QSlider)

    def eventFilter(self, obj: QObject, event: QEvent) -> bool:  # noqa: N802 (Qt override)
        if not isinstance(obj, self._GUARDED) or isinstance(obj, QScrollBar):
            return False
        if event.type() == QEvent.Type.Polish and obj.focusPolicy() == Qt.FocusPolicy.WheelFocus:
            obj.setFocusPolicy(Qt.FocusPolicy.StrongFocus)      # a wheel turn does not give it the focus
        elif event.type() == QEvent.Type.Wheel and not obj.hasFocus():
            event.ignore()                      # ignored and filtered: Qt hands the turn to the parent
            return True
        return False

    @classmethod
    def install(cls, app: QApplication) -> WheelGuard:
        guard = cls(app)
        app.installEventFilter(guard)
        app.aboutToQuit.connect(lambda: app.removeEventFilter(guard))     # as RoundedToolTip's
        cls._instance = guard
        return guard

    @classmethod
    def uninstall(cls) -> None:
        """For tests, as RoundedToolTip.uninstall()."""
        guard, cls._instance = cls._instance, None
        app = QApplication.instance()
        if guard is not None and app is not None and not sip.isdeleted(guard):
            app.removeEventFilter(guard)


def show_tooltip(pos: QPoint, text: str, owner: QWidget | None = None) -> None:
    """Show a tooltip by hand (chart hovers), in the app's style when RoundedToolTip is installed."""
    tip = RoundedToolTip._instance
    if tip is not None:
        tip.show_text(pos, text, owner)
    else:
        QToolTip.showText(pos, text)


def hide_tooltip() -> None:
    tip = RoundedToolTip._instance
    if tip is not None:
        tip.hide()
    else:
        QToolTip.hideText()