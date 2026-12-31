# SPDX-License-Identifier: GPL-3.0-or-later
"""One issue in the window: its dots and its priority, its check box, its text, its tag and the symbol that opens its
note. IssueList holds the rows, and an issue is dragged by its dots to another place. The text takes its format from
the right-click menu and is edited in place. The note has a window of its own, and so has a new issue."""

from __future__ import annotations

from collections.abc import Callable

from PyQt6.QtCore import QPoint, Qt, QTimer, pyqtSignal
from PyQt6.QtGui import (
    QAction,
    QColor,
    QContextMenuEvent,
    QFocusEvent,
    QFont,
    QKeyEvent,
    QMouseEvent,
    QPainter,
    QPaintEvent,
    QTextCharFormat,
    QTextCursor,
)
from PyQt6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QDialog,
    QFrame,
    QGraphicsOpacityEffect,
    QHBoxLayout,
    QLabel,
    QMenu,
    QPlainTextEdit,
    QScrollArea,
    QSizePolicy,
    QStackedWidget,
    QTextBrowser,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from ps5_core.nexus import MAIN, NEXUS, RED, SILVER, TEAL
from ps5_core.theme import muted, outline
from ps5_core.widgets import ActionPill, InfoButton, same_width

from .formatting import Run, dump, parse, plain
from .store import DONE, Issue

BOLD, ITALIC, STRIKE = "Bold", "Italic", "Strikethrough"
KEYS = {BOLD: "Ctrl+B", ITALIC: "Ctrl+I", STRIKE: "Ctrl+Shift+X"}
LINE = chr(0x2028)                      # how Qt keeps a line break inside a paragraph
READING = "QTextEdit, QTextEdit:hover { background:transparent; border:none; }"


def format_of(run: Run) -> QTextCharFormat:
    look = QTextCharFormat()
    look.setFontWeight(QFont.Weight.Bold if run.bold else QFont.Weight.Normal)
    look.setFontItalic(run.italic)
    look.setFontStrikeOut(run.strike)
    return look


PILL = (28, 18)                         # px, a pill's two lines: read from the couch (owner, 31-12-2026)


class IssueText(QTextEdit):
    """The issue's text, as high as its lines. Read-only until edit()."""

    saved = pyqtSignal(str)             # the new text, as Markdown
    done = pyqtSignal()
    noted = pyqtSignal()
    deleted = pyqtSignal()
    moved = pyqtSignal(int)             # the issue's new place, 0 the first

    def __init__(self, issue: Issue, place: int = 0, count: int = 0):
        """*place* of *count*: where the issue stands. Without a count, the list has no priorities."""
        super().__init__()
        self.issue = issue
        self.place, self.count = place, count
        self.before = issue.text
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setStyleSheet(READING)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setAcceptRichText(False)
        self.setTabChangesFocus(True)
        self.document().setDocumentMargin(0)
        self.setAccessibleName("Issue")
        self.setReadOnly(True)
        self.show_text(issue.text)
        self.document().documentLayout().documentSizeChanged.connect(lambda _size: self.fit())

    # --- the text ----------------------------------------------------------------------------------------------
    def show_text(self, text: str) -> None:
        self.clear()
        cursor = self.textCursor()
        for run in parse(text):
            cursor.insertText(run.text, format_of(run))
        self.document().clearUndoRedoStacks()

    def markdown(self) -> str:
        runs: list[Run] = []
        block = self.document().begin()
        while block.isValid():
            if block.blockNumber():
                runs.append(Run("\n"))
            pieces = block.begin()
            while not pieces.atEnd():
                piece = pieces.fragment()
                look = piece.charFormat()
                runs.append(Run(piece.text().replace(LINE, "\n"), look.fontWeight() >= QFont.Weight.Bold,
                                look.fontItalic(), look.fontStrikeOut()))
                pieces += 1
            block = block.next()
        return dump(runs).strip()

    def fit(self) -> None:
        self.setFixedHeight(max(int(self.document().size().height()), self.fontMetrics().height()) + 1)

    def resizeEvent(self, event) -> None:  # noqa: N802 (Qt override)
        super().resizeEvent(event)
        self.fit()

    def wheelEvent(self, event) -> None:  # noqa: N802 (Qt override)
        event.ignore()                  # the list scrolls, not the text

    # --- format ------------------------------------------------------------------------------------------------
    def has(self, name: str) -> bool:
        """True when the chosen text, or all of it when nothing is chosen, has this format."""
        cursor = self.textCursor()
        start, end = ((cursor.selectionStart(), cursor.selectionEnd()) if cursor.hasSelection()
                      else (0, self.document().characterCount() - 1))
        for place in range(start, end):
            cursor.setPosition(place + 1)
            look = cursor.charFormat()
            if not {BOLD: look.fontWeight() >= QFont.Weight.Bold, ITALIC: look.fontItalic(),
                    STRIKE: look.fontStrikeOut()}[name]:
                return False
        return end > start

    def toggle(self, name: str) -> None:
        """Gives the chosen text this format, or takes it away. Without a choice, the whole issue."""
        on = not self.has(name)
        look = QTextCharFormat()
        if name == BOLD:
            look.setFontWeight(QFont.Weight.Bold if on else QFont.Weight.Normal)
        elif name == ITALIC:
            look.setFontItalic(on)
        else:
            look.setFontStrikeOut(on)
        cursor = self.textCursor()
        if not cursor.hasSelection():
            cursor.select(QTextCursor.SelectionType.Document)
        cursor.mergeCharFormat(look)
        if self.isReadOnly():           # while the text is edited, the edit saves it
            self.save()

    def save(self) -> None:
        text = self.markdown()
        if text != self.before:
            self.before = text
            self.saved.emit(text)

    # --- editing in place --------------------------------------------------------------------------------------
    def edit(self) -> None:
        self.setReadOnly(False)
        self.setStyleSheet("QTextEdit { background:transparent; border:none; border-bottom:1px solid "
                           f"{outline(NEXUS)}; }}")
        self.setFocus()
        self.moveCursor(QTextCursor.MoveOperation.End)

    def finish(self, keep: bool = True) -> None:
        """Ends the edit. An empty text is no issue, so the old one comes back."""
        if self.isReadOnly():
            return
        self.setReadOnly(True)
        self.setStyleSheet(READING)
        if keep and self.toPlainText().strip():
            self.save()
        else:
            self.show_text(self.before)

    def focusOutEvent(self, event: QFocusEvent) -> None:  # noqa: N802 (Qt override)
        super().focusOutEvent(event)
        if event.reason() not in (Qt.FocusReason.PopupFocusReason, Qt.FocusReason.ActiveWindowFocusReason):
            self.finish()

    def keyPressEvent(self, event: QKeyEvent) -> None:  # noqa: N802 (Qt override)
        key, modifiers = event.key(), event.modifiers()
        control, shift = Qt.KeyboardModifier.ControlModifier, Qt.KeyboardModifier.ShiftModifier
        if modifiers == control and key == Qt.Key.Key_B:
            self.toggle(BOLD)
        elif modifiers == control and key == Qt.Key.Key_I:
            self.toggle(ITALIC)
        elif modifiers == control | shift and key == Qt.Key.Key_X:
            self.toggle(STRIKE)
        elif key == Qt.Key.Key_F2:
            self.edit()
        elif not self.isReadOnly() and key in (Qt.Key.Key_Return, Qt.Key.Key_Enter) and not modifiers & shift:
            self.finish()
        elif not self.isReadOnly() and key == Qt.Key.Key_Escape:
            self.finish(keep=False)
        else:
            super().keyPressEvent(event)

    # --- the right-click menu ----------------------------------------------------------------------------------
    def menu(self) -> QMenu:
        menu = QMenu(self)
        for name, keys in KEYS.items():
            action = self._action(menu, name, lambda name=name: self.toggle(name), keys)
            action.setCheckable(True)
            action.setChecked(self.has(name))
        menu.addSeparator()
        self._action(menu, "Edit", self.edit, "F2")
        self._action(menu, "Note…", self.noted.emit)
        menu.addSeparator()
        if self.count:
            for name, place in (("Move to top", 0), ("Move up", self.place - 1), ("Move down", self.place + 1)):
                action = self._action(menu, name, lambda place=place: self.moved.emit(place))
                action.setEnabled(0 <= place < self.count and place != self.place)
            menu.addSeparator()
        self._action(menu, "Open again" if self.issue.state == DONE else "Mark as done", self.done.emit)
        self._action(menu, "Delete…", self.deleted.emit)
        return menu

    @staticmethod
    def _action(menu: QMenu, name: str, run, keys: str = "") -> QAction:
        action = menu.addAction(name)
        action.triggered.connect(lambda *_args: run())
        if keys:
            action.setShortcut(keys)
        return action

    def contextMenuEvent(self, event: QContextMenuEvent) -> None:  # noqa: N802 (Qt override)
        menu = self.menu()
        menu.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        menu.popup(event.globalPos())


class NoteButton(InfoButton):
    """The round i of an issue with a note. The note opens in a window, as it can be long."""

    wanted = pyqtSignal()

    def __init__(self):
        super().__init__("", "Read the note")

    def show_text(self) -> None:
        self.wanted.emit()


class NoteDialog(QDialog):
    """An issue's note as its Markdown shows it. Edit opens the Markdown, and Save keeps it."""

    saved = pyqtSignal(str)

    def __init__(self, issue: Issue, parent: QWidget | None = None):
        super().__init__(parent)
        self.setWindowTitle("Note")
        self.resize(1300, 800)
        self.note = issue.note
        layout = QVBoxLayout(self)
        title = QLabel(plain(issue.text))
        title.setTextFormat(Qt.TextFormat.PlainText)
        title.setWordWrap(True)
        title.setStyleSheet("font-weight:700;")
        layout.addWidget(title)
        self.view = QTextBrowser()
        self.view.setOpenExternalLinks(True)
        self.source = QPlainTextEdit()
        self.source.setPlaceholderText("Type a note")
        self.pages = QStackedWidget()
        self.pages.addWidget(self.view)
        self.pages.addWidget(self.source)
        layout.addWidget(self.pages, 1)
        row = QHBoxLayout()
        self.edit_pill = ActionPill("Edit", "This note", "Change the note")
        self.edit_pill.clicked.connect(self.edit)
        self.save_pill = ActionPill("Save", "This note", "Keep the changed note")
        self.save_pill.clicked.connect(self.save)
        self.close_pill = ActionPill("Close", "This window", "Close without saving")
        self.close_pill.clicked.connect(self.reject)
        pills = [self.edit_pill, self.save_pill, self.close_pill]
        same_width(pills)
        for pill in pills:
            pill.set_fonts(*PILL)
            row.addWidget(pill)
        row.addStretch(1)
        layout.addLayout(row)
        self.source.textChanged.connect(self._enable)
        self.show_note()
        if not self.note:
            self.edit()

    def show_note(self) -> None:
        self.view.setMarkdown(self.note)
        self.source.setPlainText(self.note)
        self.pages.setCurrentWidget(self.view)
        self._enable()

    def edit(self) -> None:
        if self.edit_pill.isEnabled():
            self.pages.setCurrentWidget(self.source)
            self.source.setFocus()
            self._enable()

    def save(self) -> None:
        if self.save_pill.isEnabled():
            self.note = self.source.toPlainText().strip()
            self.saved.emit(self.note)
            self.show_note()

    def _enable(self) -> None:
        self.edit_pill.setEnabled(self.pages.currentWidget() is self.view)
        self.save_pill.setEnabled(self.source.toPlainText().strip() != self.note)


class IssueField(QPlainTextEdit):
    """Where a new issue is typed. Enter saves it and Shift+Enter starts a new line, as in an issue's Edit."""

    entered = pyqtSignal()

    def keyPressEvent(self, event: QKeyEvent) -> None:  # noqa: N802 (Qt override)
        shift = event.modifiers() & Qt.KeyboardModifier.ShiftModifier
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter) and not shift:
            self.entered.emit()
        else:
            super().keyPressEvent(event)


class NewIssueDialog(QDialog):
    """A new issue: its app, its text and a note. It stays open when the issue could not be saved."""

    def __init__(self, names: list[str], current: str, add: Callable[[str, str, str], str],
                 parent: QWidget | None = None):
        """*add* saves the app's name, the text and the note. It returns what went wrong, or nothing."""
        super().__init__(parent)
        self.setWindowTitle("New issue")
        self.resize(1000, 640)
        self.add = add
        layout = QVBoxLayout(self)
        layout.setSpacing(10)
        self.app = QComboBox()
        self.app.addItems(names)
        self.app.setCurrentText(current)
        self.app.setStyleSheet("font-size:20px;")
        self.app.setToolTip("The app the issue is for")
        layout.addWidget(self.app)
        self.text = IssueField()
        self.text.setPlaceholderText("What has to be done")
        self.text.setStyleSheet("font-size:22px;")
        self.text.setTabChangesFocus(True)
        self.text.textChanged.connect(self._enable)
        self.text.entered.connect(self.save)
        layout.addWidget(self.text, 1)
        self.note = QPlainTextEdit()
        self.note.setPlaceholderText("A note, if you want one")
        self.note.setStyleSheet("font-size:20px;")
        self.note.setTabChangesFocus(True)
        layout.addWidget(self.note, 1)
        self.line = QLabel()
        self.line.setTextFormat(Qt.TextFormat.PlainText)
        self.line.setWordWrap(True)
        self.line.setStyleSheet(f"font-weight:600; color:{RED};")
        self.line.hide()
        layout.addWidget(self.line)
        row = QHBoxLayout()
        self.save_pill = ActionPill("Save", "This issue", "Add the issue", TEAL)
        self.save_pill.clicked.connect(self.save)
        self.close_pill = ActionPill("Close", "Without saving", "Close without saving")
        self.close_pill.clicked.connect(self.reject)
        same_width([self.save_pill, self.close_pill])
        for pill in (self.save_pill, self.close_pill):
            pill.set_fonts(*PILL)
        row.addWidget(self.save_pill)
        row.addWidget(self.close_pill)
        row.addStretch(1)
        layout.addLayout(row)
        self._enable()
        self.text.setFocus()

    def save(self) -> None:
        text = self.text.toPlainText().strip()
        if not text:
            return
        problem = self.add(self.app.currentText(), text, self.note.toPlainText().strip())
        self.line.setText(problem)
        self.line.setVisible(bool(problem))
        if not problem:
            self.accept()

    def _enable(self) -> None:
        self.save_pill.setEnabled(bool(self.text.toPlainText().strip()))


class Grip(QWidget):
    """The dots at the left of an issue, to drag it by. The places are the screen's."""

    started = pyqtSignal(QPoint)
    went = pyqtSignal(QPoint)
    dropped = pyqtSignal()
    canceled = pyqtSignal()

    def __init__(self):
        super().__init__()
        self.setFixedSize(16, 26)
        self.setCursor(Qt.CursorShape.OpenHandCursor)
        self.setToolTip("Drag the issue to another place")
        self.setAccessibleName("Move")
        self.pressed: QPoint | None = None      # where the mouse went down
        self.dragging = False

    def paintEvent(self, _event: QPaintEvent) -> None:  # noqa: N802 (Qt override)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(SILVER))
        for x in (4, 10):
            for y in (7, 12, 17):
                painter.drawEllipse(x, y, 3, 3)

    def mousePressEvent(self, event: QMouseEvent) -> None:  # noqa: N802 (Qt override)
        if event.button() == Qt.MouseButton.LeftButton:
            self.pressed = event.globalPosition().toPoint()
            self.setFocus()                     # for Esc, and a text that is being edited is saved

    def mouseMoveEvent(self, event: QMouseEvent) -> None:  # noqa: N802 (Qt override)
        if self.pressed is None:
            return
        at = event.globalPosition().toPoint()
        if not self.dragging:
            if (at - self.pressed).manhattanLength() < QApplication.startDragDistance():
                return
            self.dragging = True
            self.setCursor(Qt.CursorShape.ClosedHandCursor)
            self.started.emit(self.pressed)
        self.went.emit(at)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:  # noqa: N802 (Qt override)
        if event.button() == Qt.MouseButton.LeftButton and self._stop():
            self.dropped.emit()

    def keyPressEvent(self, event: QKeyEvent) -> None:  # noqa: N802 (Qt override)
        if event.key() == Qt.Key.Key_Escape and self._stop():
            self.canceled.emit()
        else:
            super().keyPressEvent(event)

    def _stop(self) -> bool:
        """The end of a press. True when it was a drag."""
        dragged, self.pressed, self.dragging = self.dragging, None, False
        self.setCursor(Qt.CursorShape.OpenHandCursor)
        return dragged


class IssueRow(QWidget):
    """The row: dots and priority in a list that has them, check box, text, tag, note."""

    def __init__(self, issue: Issue, place: int = 0, count: int = 0):
        super().__init__()
        self.issue = issue
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 8, 0)
        layout.setSpacing(10)
        self.grip = Grip()
        self.number = QLabel(str(place + 1))
        self.number.setFixedWidth(40)
        self.number.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignTop)
        self.number.setStyleSheet(f"font-size:20px; font-weight:700; color:{TEAL};")
        self.number.setToolTip("The priority: 1 is the highest")
        for part in (self.grip, self.number):
            part.setVisible(bool(count))
            layout.addWidget(part, 0, Qt.AlignmentFlag.AlignTop)
        self.box = QCheckBox()
        self.box.setChecked(issue.state == DONE)
        self.box.setToolTip(f"Done on {issue.done}. Uncheck it to open it again." if issue.done else "Mark as done")
        self.box.setAccessibleName("Done")
        if not issue.done:              # the theme's empty box is hard to see on black
            self.box.setStyleSheet("QCheckBox::indicator { width:22px; height:22px; border-radius:3px; border:1px solid "
                                   f"{muted(NEXUS)}; }}")
        self.text = IssueText(issue, place, count)
        layout.addWidget(self.box, 0, Qt.AlignmentFlag.AlignTop)
        layout.addWidget(self.text, 1, Qt.AlignmentFlag.AlignTop)
        self.tag = QLabel(issue.tag)
        self.tag.setStyleSheet(f"color:{muted(NEXUS)}; font-weight:600;")
        self.tag.setVisible(bool(issue.tag))
        layout.addWidget(self.tag, 0, Qt.AlignmentFlag.AlignTop)
        self.note = NoteButton()
        self.note.wanted.connect(self.text.noted.emit)
        self.note.setVisible(bool(issue.note))
        layout.addWidget(self.note, 0, Qt.AlignmentFlag.AlignTop)


class IssueList(QWidget):
    """The rows under each other. A dragged row moves as a picture, and a line shows where it will land."""

    EDGE = 36                           # px from the top or the bottom of what shows, where a drag scrolls the list
    STEP = 12                           # px each time

    def __init__(self, rows: list[IssueRow], area: QScrollArea):
        super().__init__()
        self.rows, self.area = rows, area
        self.row: IssueRow | None = None        # the row that is dragged
        self.place = 0                          # where it would land
        self.offset = 0                         # from the row's top to the mouse
        self.at = QPoint()                      # the mouse, on the screen
        self.box = QVBoxLayout(self)
        self.box.setSpacing(10)
        for row in rows:
            self.box.addWidget(row)
            row.grip.started.connect(lambda at, row=row: self.start(row, at))
            row.grip.went.connect(self.go)
            row.grip.dropped.connect(self.drop)
            row.grip.canceled.connect(self.stop)
        self.line = QFrame(self)
        self.line.setStyleSheet(f"background:{TEAL};")
        self.line.hide()
        self.picture = QLabel(self)
        self.picture.setStyleSheet(f"background:{MAIN}; border:1px solid {TEAL}; border-radius:6px; padding:4px;")
        self.picture.hide()
        self.timer = QTimer(self, interval=30)
        self.timer.timeout.connect(self.scroll_on)

    def start(self, row: IssueRow, at: QPoint) -> None:
        self.row, self.place, self.at = row, self.rows.index(row), at
        self.offset = self.mapFromGlobal(at).y() - row.y()
        self.picture.setPixmap(row.grab(row.rect().adjusted(0, 0, -40, 0)))
        self.picture.adjustSize()
        faint = QGraphicsOpacityEffect(row)
        faint.setOpacity(0.25)
        row.setGraphicsEffect(faint)
        for part in (self.picture, self.line):      # the line over the picture
            part.raise_()
            part.show()
        self.timer.start()

    def go(self, at: QPoint) -> None:
        if self.row is None:
            return
        self.at = at
        y = self.mapFromGlobal(at).y()
        others = [row for row in self.rows if row is not self.row]
        self.place = sum(row.geometry().center().y() < y for row in others)
        self.picture.move(self.row.x() + 16, y - self.offset)
        gap = self.box.spacing() // 2
        if self.place < len(others):
            edge = others[self.place].y() - gap
        else:
            edge = self.rows[-1].geometry().bottom() + gap
        self.line.setGeometry(self.row.x(), edge - 1, self.row.width(), 3)

    def scroll_on(self) -> None:
        """Near the top or the bottom of what shows, the list scrolls on while the mouse stays there."""
        y = self.area.viewport().mapFromGlobal(self.at).y()
        step = -self.STEP if y < self.EDGE else self.STEP if y > self.area.viewport().height() - self.EDGE else 0
        if step:
            bar = self.area.verticalScrollBar()
            bar.setValue(bar.value() + step)
            self.go(self.at)

    def drop(self) -> None:
        row, place = self.row, self.place
        self.stop()
        if row is not None and place != self.rows.index(row):
            row.text.moved.emit(place)

    def stop(self) -> None:
        self.timer.stop()
        self.line.hide()
        self.picture.hide()
        if self.row is not None:
            self.row.setGraphicsEffect(None)
        self.row = None


__all__ = ["BOLD", "Grip", "ITALIC", "IssueField", "IssueList", "IssueRow", "IssueText", "NewIssueDialog", "NoteButton",
           "NoteDialog", "STRIKE"]
