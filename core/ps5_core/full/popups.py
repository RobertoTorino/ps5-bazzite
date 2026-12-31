# SPDX-License-Identifier: GPL-3.0-or-later
"""What opens over the full-screen window, large enough to read from the couch (owner, 19-12-2026): the menu, the text
of an info symbol, the tooltips and the dialogs. The dialogs are core's own, dressed here, so every other app keeps
them as they are. The file manager's window to choose a file or a folder is the system's."""

from __future__ import annotations

from collections.abc import Callable

from PyQt6.QtCore import QEvent, QObject, QPoint, QRect, QRectF, QSize, Qt
from PyQt6.QtGui import QAction, QColor, QIcon, QPainter, QPen
from PyQt6.QtWidgets import (QBoxLayout, QCheckBox, QDialog, QDialogButtonBox, QLabel, QMenu, QPushButton,
                             QScrollArea, QVBoxLayout, QWidget)

from ..theme import ORANGE, header_font, muted, ring
from ..widgets import MetricBox, Popups, RoundSymbol, current_theme, set_popups
from . import design, glyphs

_scale = 1.0


def px(size: int) -> int:
    """A size of design.py at the scale of the window."""
    return round(size * _scale)


def set_scale(scale: float) -> None:
    """FullWindow's scale, for all that opens from now on."""
    global _scale
    _scale = scale
    set_popups(Popups(px(design.POPUP_FONT), px(design.POPUP_WIDTH), f"{px(12)}px {px(18)}px", f"{px(28)}px {px(34)}px",
                      px(design.POPUP_RADIUS), current_theme().alt))


def _lit() -> str:
    color = QColor(ORANGE)
    return f"rgba({color.red()}, {color.green()}, {color.blue()}, 50)"


def _menu_style() -> str:
    theme, side = current_theme(), px(design.POPUP_GLYPH)
    return (f"QMenu {{ background:{theme.alt}; border:2px solid {muted(theme)}; border-radius:{px(design.POPUP_RADIUS)}px; "
            f"padding:{px(12)}px; font-size:{px(design.POPUP_FONT)}px; font-weight:600; }}"
            f"QMenu::item {{ min-height:{px(design.POPUP_ROW) - 4}px; border:2px solid transparent; "
            f"border-radius:{px(design.POPUP_ROW_RADIUS)}px; color:{theme.text}; "
            f"padding:0 {side + px(48)}px 0 {side + px(36)}px; }}"
            f"QMenu::item:selected {{ background:{_lit()}; border-color:{ORANGE}; color:{theme.text}; }}"
            f"QMenu::item:disabled {{ color:{muted(theme)}; }}"
            "QMenu::indicator { width:0; height:0; }")


def _round(widget: QWidget) -> None:
    widget.setWindowFlag(Qt.WindowType.FramelessWindowHint)
    widget.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)


class Menu(QMenu):
    """A menu with a symbol before each entry, and an orange check behind one that is on."""

    def __init__(self, parent: QWidget) -> None:
        super().__init__(parent)
        _round(self)
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        self.setStyleSheet(_menu_style())
        self.glyphs: dict[QAction, glyphs.Glyph] = {}

    def add(self, glyph: glyphs.Glyph, text: str, chosen: Callable[[], None], on: bool | None = None) -> QAction:
        action = self.addAction(text)
        if on is not None:
            action.setCheckable(True)
            action.setChecked(on)
        action.triggered.connect(lambda _checked=False: chosen())
        self.glyphs[action] = glyph
        return action

    def open_under(self, button: QWidget) -> None:
        """Under *button*, in line with its right edge, with the focus on the first entry."""
        self.popup(button.mapToGlobal(QPoint(button.width() - self.sizeHint().width(), button.height())))
        self.setActiveAction(self.actions()[0])

    def paintEvent(self, event) -> None:  # noqa: N802 (Qt override)
        super().paintEvent(event)
        painter, side = QPainter(self), px(design.POPUP_GLYPH)
        for action, glyph in self.glyphs.items():
            row = self.actionGeometry(action)
            top = row.center().y() - side // 2 + 1
            glyphs.icon(glyph, current_theme().text).paint(painter, QRect(row.left() + px(18), top, side, side))
            if action.isChecked():
                glyphs.icon(glyphs.check, ORANGE).paint(painter, QRect(row.right() - px(18) - side, top, side, side))


class _Shade(QWidget):
    """The window darkened behind a dialog."""

    def __init__(self, window: QWidget) -> None:
        super().__init__(window)
        self.setGeometry(window.rect())
        self.show()
        self.raise_()

    def paintEvent(self, _event) -> None:  # noqa: N802 (Qt override)
        QPainter(self).fillRect(self.rect(), QColor(0, 0, 0, 170))


class _Look(QObject):
    """Paints a dialog's rounded window, and its check boxes as large as the text."""

    def eventFilter(self, watched, event) -> bool:  # noqa: N802 (Qt override)
        if event.type() != QEvent.Type.Paint:
            return False
        theme, painter = current_theme(), QPainter(watched)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        if isinstance(watched, QDialog):
            painter.setPen(QPen(QColor(muted(theme)), 2))
            painter.setBrush(QColor(theme.alt))
            radius = px(design.POPUP_RADIUS)
            painter.drawRoundedRect(QRectF(watched.rect()).adjusted(1, 1, -1, -1), radius, radius)
            return True
        side, left, radius = px(design.POPUP_GLYPH), px(16), px(design.POPUP_ROW_RADIUS)
        if watched.hasFocus():
            tint = QColor(ORANGE)
            tint.setAlpha(50)
            painter.setPen(QPen(QColor(ORANGE), 2))
            painter.setBrush(tint)
            painter.drawRoundedRect(QRectF(watched.rect()).adjusted(1, 1, -1, -1), radius, radius)
        box = QRect(left, (watched.height() - side) // 2, side, side)
        painter.setPen(QPen(QColor(theme.text), 3 * _scale))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawRoundedRect(QRectF(box).adjusted(2, 2, -2, -2), px(8), px(8))
        if watched.isChecked():
            glyphs.icon(glyphs.check, ORANGE).paint(painter, box.adjusted(px(3), px(3), -px(3), -px(3)))
        painter.setPen(QColor(theme.text))
        painter.setFont(watched.font())
        painter.drawText(watched.rect().adjusted(left + side + px(20), 0, 0, 0),
                         Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, watched.text())
        return True


def dress(dialog: QDialog) -> None:
    """*dialog* in the view's look: no title bar but its title in it, and everything in it at the popups' size."""
    theme, font = current_theme(), px(design.POPUP_FONT)
    edge = f"border:2px solid {ring(theme)}; background:{theme.window}; color:{theme.text};"
    dialog.setStyleSheet(
        f"QLabel, QCheckBox, QPushButton, QLineEdit, QAbstractSpinBox {{ font-size:{font}px; }}"
        f"QPushButton {{ {edge} border-radius:{px(design.SYMBOL_RADIUS)}px; font-weight:700; padding:0 {px(28)}px; "
        f"min-width:{px(design.POPUP_BUTTON_W)}px; min-height:{px(design.POPUP_ROW)}px; }}"
        f"QPushButton:hover, QPushButton:focus {{ border-color:{ORANGE}; background:{_lit()}; }}"
        f"QPushButton:disabled {{ color:{muted(theme)}; }}"
        f"QLineEdit, QAbstractSpinBox {{ {edge} border-radius:{px(8)}px; padding:{px(8)}px {px(12)}px; }}"
        f"QLineEdit:focus, QAbstractSpinBox:focus {{ border-color:{ORANGE}; }}"
        f"QComboBox {{ {edge} border-radius:{px(8)}px; padding:{px(8)}px {px(12)}px; min-height:{px(design.POPUP_ROW) - 20}px; }}"
        f"QComboBox, QComboBox QAbstractItemView {{ font-size:{px(design.POPUP_FONT)}px; }}"
        f"QComboBox:focus {{ border-color:{ORANGE}; }}"
        "QAbstractSpinBox::up-button, QAbstractSpinBox::down-button { width:0; border:none; }"
        "QScrollArea, QScrollArea > QWidget > QWidget { background:transparent; }"
        + _menu_style())
    _round(dialog)
    look = _Look(dialog)
    dialog.installEventFilter(look)
    for box in dialog.findChildren(QCheckBox):
        box.setMinimumHeight(px(design.POPUP_ROW))
        box.ensurePolished()
        box.setMinimumWidth(box.fontMetrics().horizontalAdvance(box.text()) + px(design.POPUP_GLYPH + 56))
        box.installEventFilter(look)
    for button in dialog.findChildren(QPushButton):
        button.setIcon(QIcon())                         # KDE's, too small beside the text
    for metric in dialog.findChildren(MetricBox):
        metric.set_fonts(font, px(design.POPUP_CAPTION))
    for symbol in dialog.findChildren(RoundSymbol):
        symbol.SIZE = px(design.POPUP_ROW)
        symbol.restyle()
    dialog.sizeHint()                                   # Qt's own dialogs make their layout only now
    layout = dialog.layout()
    layout.setContentsMargins(px(44), px(36), px(44), px(40))
    layout.setSpacing(px(design.ROW_GAP))
    if isinstance(layout, QBoxLayout):
        title = QLabel(dialog.windowTitle())
        title.setStyleSheet(header_font() + f"font-size:{px(design.POPUP_TITLE)}px; font-weight:800;")
        layout.insertWidget(0, title)
    for area in dialog.findChildren(QScrollArea):
        area.setMinimumWidth(area.widget().sizeHint().width() + area.verticalScrollBar().sizeHint().width())
    if not dialog.testAttribute(Qt.WidgetAttribute.WA_Resized):        # Qt would keep it under 2/3 of the screen
        wide = max(px(design.POPUP_WIDTH), layout.totalMinimumSize().width())
        dialog.resize(wide, max(layout.totalHeightForWidth(wide), layout.totalSizeHint().height()))


def ask(dialog: QDialog) -> int:
    """*dialog* in the view's look, over its darkened window. Returns what exec() does."""
    parent = dialog.parentWidget()
    shade = _Shade(parent.window()) if parent is not None else None
    dress(dialog)
    try:
        return dialog.exec()
    finally:
        if shade is not None:
            shade.hide()
            shade.deleteLater()


def confirm(window: QWidget, question: str, facts: str, yes: str) -> bool:
    """One *question* with what will happen under it. Cancel has the focus, so a press too many changes nothing."""
    dialog = QDialog(window)
    dialog.setWindowTitle(question)
    text = QLabel(facts)
    text.setWordWrap(True)
    buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Cancel)
    buttons.addButton(yes, QDialogButtonBox.ButtonRole.AcceptRole).setAutoDefault(False)
    buttons.accepted.connect(dialog.accept)
    buttons.rejected.connect(dialog.reject)
    layout = QVBoxLayout(dialog)
    layout.addWidget(text)
    layout.addWidget(buttons)
    buttons.button(QDialogButtonBox.StandardButton.Cancel).setFocus()
    return ask(dialog) == QDialog.DialogCode.Accepted


def picture_size() -> QSize:
    """The preview of core's PictureDialog."""
    return QSize(*(px(side) for side in design.POPUP_PICTURE))
