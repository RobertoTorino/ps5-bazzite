# SPDX-License-Identifier: GPL-3.0-or-later

"""The Help dialog, the masked sudo password prompt (returned once, never stored), the status box and pill (copies of
core's MetricBox and Pill: this app is not on core), the on/off pills of the run's switches and the info symbol (a
copy of core's InfoButton), and the rounded tooltips (a copy of core's RoundedToolTip)."""

from __future__ import annotations

import subprocess

from PyQt6 import sip
from PyQt6.QtCore import QEvent, QObject, QPoint, QPointF, QRect, QRectF, QSize, Qt, pyqtSignal
from PyQt6.QtGui import QColor, QFont, QPainter, QPainterPath, QPen
from PyQt6.QtWidgets import (
    QAbstractItemView, QAbstractSpinBox, QApplication, QComboBox, QDialog, QDialogButtonBox, QFrame, QLabel, QLineEdit,
    QScrollBar, QSizePolicy, QSlider, QTextBrowser, QToolButton, QVBoxLayout, QWidget,
)

from . import window_title
from .help_page import WINDOW, help_html, page_style
from .design import (ACCENT, BLUE, GREY, OUTLINE, SYMBOL, SYMBOL_EDGE, SYMBOL_TEXT, header_font, muted,
                     surface_style)


class HelpDialog(QDialog):
    """ps5-cu-bisect.sh's own ``--help`` (the single source of what the options do, so the help never drifts
    from the script) as a styled page (help_page.py): a title, what the window does, How it works, the options in a
    table, the link."""

    def __init__(self, script: str, parent: QWidget | None = None):
        super().__init__(parent)
        self.setWindowTitle(window_title("help"))
        self.setModal(True)
        self.resize(820, 640)
        layout = QVBoxLayout(self)

        self.page = QTextBrowser()
        self.page.setOpenExternalLinks(True)
        self.page.document().setDefaultStyleSheet(page_style(ACCENT, muted(), GREY))
        self.page.document().setDocumentMargin(14)
        self.page.setHtml(help_html(self._help_text(script), WINDOW))
        layout.addWidget(self.page)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok)
        buttons.accepted.connect(self.accept)
        layout.addWidget(buttons)

    @staticmethod
    def _help_text(script: str) -> str:
        try:
            result = subprocess.run(
                ["bash", script, "--help"], capture_output=True, text=True, timeout=10, check=False)
            if result.stdout.strip():
                return result.stdout
        except (OSError, subprocess.SubprocessError):
            pass
        return (
            "Could not read ps5-cu-bisect.sh --help.\n\n"
            "Run it from a terminal instead.\n"
            f"  bash {script} --help"
        )


class SudoDialog(QDialog):
    def __init__(self, message: str = "", parent: QWidget | None = None):
        super().__init__(parent)
        self.setWindowTitle(window_title("administrator password"))
        self.setModal(True)
        layout = QVBoxLayout(self)
        text = QLabel(("Writing GPU registers and installing the systemd service need root, so this runs "
                       "ps5-cu-unlock.sh through sudo.\nYour password is passed to sudo only and is never stored."))
        text.setWordWrap(True)
        layout.addWidget(text)
        if message:
            err = QLabel(message)
            err.setStyleSheet("color:#ffb74d; font-weight:600;")
            err.setWordWrap(True)
            layout.addWidget(err)
        self.edit = QLineEdit()
        self.edit.setEchoMode(QLineEdit.EchoMode.Password)
        self.edit.setPlaceholderText("sudo password")
        layout.addWidget(self.edit)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        self._ok_btn = buttons.button(QDialogButtonBox.StandardButton.Ok)
        self._ok_btn.setEnabled(False)
        self.edit.textChanged.connect(lambda text: self._ok_btn.setEnabled(bool(text)))
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        self.edit.setFocus()

    @classmethod
    def ask(cls, parent: QWidget | None, message: str = "") -> str | None:
        dlg = cls(message, parent)
        ok = dlg.exec() == QDialog.DialogCode.Accepted
        password = dlg.edit.text()
        dlg.edit.clear()
        dlg.deleteLater()
        return password if ok else None


class MetricBox(QFrame):
    """One box of the header's second row: a big value with a caption, centered, on the theme's surface with
    *colour* as its left edge. A copy of core's MetricBox with the same sizes (and same_width): this app is not on
    core."""

    MIN_WIDTH = 120

    def __init__(self, caption: str, colour: str = BLUE, parent: QWidget | None = None):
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
            label.setAlignment(Qt.AlignmentFlag.AlignHCenter)
            layout.addWidget(label)

    def set_value(self, text: str, tooltip: str = "") -> None:
        self.value.setText(text)
        self.setToolTip(tooltip)
        if self.peers:
            _even(self.peers)

    def set_colour(self, colour: str) -> None:
        """The box's state or category color, its left edge."""
        self.setStyleSheet(surface_style(colour) + "QLabel { background:transparent; border:none; }")


class Pill(MetricBox):
    """A header pill that is a button, as the status boxes look: the value in large type, what it is under it; the
    accent edge under the mouse or the keyboard focus. A click, Enter or Space emits clicked. A copy of core's Pill."""

    clicked = pyqtSignal()

    def __init__(self, value: str, caption: str, tooltip: str = "", colour: str = BLUE):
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
        self.setStyleSheet(self.styleSheet() + f"#pill:hover, #pill:focus {{ border-color:{OUTLINE}; }}"
                           f"#pill QLabel:disabled {{ color:{muted()}; }}")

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


def same_width(boxes: list[MetricBox]) -> None:
    """A row of boxes all as wide as the widest, and again whenever a value changes; never narrower than their
    text (the minimum width alone would let a narrow window cut it off)."""
    for box in boxes:
        box.peers = boxes
        box.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
    _even(boxes)


def _even(boxes: list[MetricBox]) -> None:
    width = max([MetricBox.MIN_WIDTH, *(box.sizeHint().width() for box in boxes)])
    for box in boxes:
        box.setMinimumWidth(width)



class TogglePill(Pill):
    """A switch of the run as a pill (owner, 19-11-2026: the switches are pills, not check boxes): its name in large
    type, On or Off under it, the accent edge while it is on. A click, Enter or Space turns it over while it is
    enabled. It stands in for a QCheckBox: isChecked(), setChecked() and toggled."""

    toggled = pyqtSignal(bool)

    def __init__(self, name: str, tooltip: str = "", checked: bool = False):
        super().__init__(name, "Off", tooltip, GREY)
        self.checked = False
        self.clicked.connect(self._flip)
        self.setChecked(checked)

    def isChecked(self) -> bool:  # noqa: N802 (as QCheckBox's)
        return self.checked

    def setChecked(self, checked: bool) -> None:  # noqa: N802 (as QCheckBox's)
        changed = checked != self.checked
        self.checked = checked
        self.caption.setText("On" if checked else "Off")
        self.set_colour(ACCENT if checked else GREY)
        if changed:
            self.toggled.emit(checked)

    def _flip(self) -> None:
        if self.isEnabled():
            self.setChecked(not self.checked)


class RoundSymbol(QToolButton):
    """A round symbol of the title row: a thin ring and a sign in the middle (owner, 03-12-2026). Each sign is drawn
    to the same square in the ring's center, so a letter, an arrow and a drawing are one size and centered alike.
    The ring is silver under the mouse and with the focus, the sign gray while the symbol is off."""

    SIZE = 28                   # 22 in core, a quarter bigger here (owner, 03-12-2026)
    SIGN = 0.5                  # the sign's square, as a part of SIZE

    def __init__(self, tooltip: str, parent: QWidget | None = None):
        super().__init__(parent)
        self.setToolTip(tooltip)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedSize(self.SIZE, self.SIZE)

    def paintEvent(self, event) -> None:  # noqa: N802 (Qt override)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(QPen(QColor(OUTLINE if self.hasFocus() or self.underMouse() else SYMBOL_EDGE), 1))
        painter.setBrush(QColor(SYMBOL))
        painter.drawEllipse(QRectF(0.5, 0.5, self.SIZE - 1, self.SIZE - 1))
        self.draw_sign(painter, QPointF(self.SIZE / 2, self.SIZE / 2), self.SIZE * self.SIGN,
                       QColor(SYMBOL_TEXT if self.isEnabled() else muted()))

    def draw_sign(self, painter: QPainter, center: QPointF, side: float, colour: QColor) -> None:
        """The button's text as a shape, scaled to fit *side* and centered on *center*."""
        font = QFont(self.font())
        font.setWeight(QFont.Weight.ExtraBold)
        path = QPainterPath()
        path.addText(0, 0, font, self.text())
        box = path.boundingRect()
        scale = side / max(box.width(), box.height())
        painter.translate(center)
        painter.scale(scale, scale)
        painter.translate(-box.center())
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(colour)
        painter.drawPath(path)


class InfoButton(RoundSymbol):
    """A small round "i" that opens an explanation below it on a click, where a line of text would take the room
    (owner, 01-11-2026); its tooltip says what it explains. A copy of core's InfoButton: this app is not on core.
    The text is rich text with its links clickable; a click outside it or Escape closes it."""

    MAX_WIDTH = 380

    def __init__(self, text: str, tooltip: str = "What this does", parent: QWidget | None = None):
        super().__init__(tooltip, parent)
        self.text_ = text
        self.popup: QWidget | None = None
        self.setText("i")
        font = QFont("Georgia")                     # the italic serif "i"
        font.setStyleHint(QFont.StyleHint.Serif)
        font.setItalic(True)
        self.setFont(font)
        self.clicked.connect(self.show_text)

    def show_text(self) -> None:
        if self.popup is not None:
            self.popup.close()
        # Wayland maps a popup relative to a parent surface, so it is a child of the button's window.
        self.popup = QWidget(self.window(), Qt.WindowType.Popup | Qt.WindowType.FramelessWindowHint)
        self.popup.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        box = QVBoxLayout(self.popup)
        box.setContentsMargins(0, 0, 0, 0)
        label = QLabel(self.text_)
        label.setWordWrap(True)
        label.setOpenExternalLinks(True)
        label.setTextInteractionFlags(Qt.TextInteractionFlag.TextBrowserInteraction)
        label.setStyleSheet(
            f"QLabel {{ background:palette(window); color:palette(window-text); border:1px solid {ACCENT}; "
            "border-radius:6px; padding:8px 10px; }")
        label.setFixedWidth(min(self.MAX_WIDTH, max(label.sizeHint().width(), 200)))
        box.addWidget(label)
        self.popup.adjustSize()
        self.popup.move(self.mapToGlobal(QPoint(-12, self.height() + 4)))
        self.popup.show()


class RefreshButton(RoundSymbol):
    """A small round refresh symbol, of the InfoButton's size and look, for the right end of the title row (owner,
    21-11-2026: no pill stands alone in the title row). A copy of core's RefreshButton: this app is not on core."""

    def __init__(self, tooltip: str = "Read again", parent: QWidget | None = None):
        super().__init__(tooltip, parent)
        self.setText("\u21bb")


class ShareButton(RoundSymbol):
    """A small round share symbol, of the RefreshButton's size and look, three dots joined by two lines as on a phone
    (owner, 29-11-2026). No font has the symbol, so it is drawn. Off, its dots are gray."""

    def __init__(self, tooltip: str = "Share", parent: QWidget | None = None):
        super().__init__(tooltip, parent)

    def draw_sign(self, painter: QPainter, center: QPointF, side: float, colour: QColor) -> None:
        top, middle, bottom = (center + QPointF(side * 0.30, -side * 0.32), center + QPointF(-side * 0.30, 0),
                               center + QPointF(side * 0.30, side * 0.32))
        painter.setPen(QPen(colour, max(1.5, self.SIZE / 14)))
        painter.drawLine(top, middle)
        painter.drawLine(middle, bottom)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(colour)
        for point in (top, middle, bottom):
            painter.drawEllipse(point, side * 0.18, side * 0.18)


class RoundedToolTip(QObject):
    """Every tooltip of the app with rounded corners and a thin border in the outline, as the suite's other apps show
    them (owner, 24-11-2026: as MangoHud Config's). A copy of core's RoundedToolTip: this app is not on core.

    Qt's own tooltip window cannot have transparent corners, so this shows a translucent frameless label instead.
    RoundedToolTip.install(app) filters the tooltip events of all widgets and of list items, as a combo box's."""

    MAX_WIDTH = 380
    _instance: RoundedToolTip | None = None
    _HIDE_ON = (QEvent.Type.MouseButtonPress, QEvent.Type.Wheel, QEvent.Type.KeyPress,
                QEvent.Type.WindowDeactivate)
    # Clicks go through it to the widget below: a tooltip over a button would take the click.
    _FLAGS = Qt.WindowType.ToolTip | Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowTransparentForInput

    def __init__(self, parent: QObject | None = None):
        super().__init__(parent)
        self._owner: QWidget | None = None      # the widget the tooltip belongs to
        self._area = QRect()                    # where in the owner the text applies (an item)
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
        self.label.setStyleSheet(
            f"QLabel {{ background:palette(window); color:palette(window-text); border:1px solid {OUTLINE}; "
            "border-radius:6px; padding:6px 8px; }")
        box.addWidget(self.label)
        self.destroyed.connect(self.popup.deleteLater)

    @classmethod
    def install(cls, app: QApplication) -> RoundedToolTip:
        tip = cls(app)
        app.installEventFilter(tip)
        # Off again when the app quits: the filter sees every event, also those of widgets destroyed after the
        # event loop has ended, while Python is tearing down.
        app.aboutToQuit.connect(lambda: app.removeEventFilter(tip))
        cls._instance = tip
        return tip

    @classmethod
    def uninstall(cls) -> None:
        """Take the installed tooltip off the app. For tests: without an event loop aboutToQuit never comes."""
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
        if self.label.sizeHint().width() > self.MAX_WIDTH:
            self.label.setWordWrap(True)
            self.label.setFixedWidth(self.MAX_WIDTH)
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
            index = view.indexAt(pos)
            if not index.isValid():
                return "", QRect()
            return str(index.data(Qt.ItemDataRole.ToolTipRole) or ""), view.visualRect(index)
        return obj.toolTip() or None, obj.rect()

    def eventFilter(self, obj: QObject, event: QEvent) -> bool:  # noqa: N802 (Qt override)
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
                elif (kind in (QEvent.Type.MouseMove, QEvent.Type.HoverMove)
                      and not self._area.contains(event.position().toPoint())):
                    self.hide()
        return False


class WheelGuard(QObject):
    """The mouse wheel changes a list, a number field or a slider only after a click on it (owner, 26-11-2026: a
    wheel turn over a window changed every value the pointer passed). Until then the wheel scrolls the page under
    it. WheelGuard.install(app) filters the wheel events of all widgets. A copy of core's."""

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
        """For tests: off again before Python's final garbage collection."""
        guard, cls._instance = cls._instance, None
        app = QApplication.instance()
        if guard is not None and app is not None and not sip.isdeleted(guard):
            app.removeEventFilter(guard)
