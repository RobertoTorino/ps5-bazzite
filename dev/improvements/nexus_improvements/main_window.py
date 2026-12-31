# SPDX-License-Identifier: GPL-3.0-or-later
"""The window: a pill for each list, Open issues, Done issues and To copy, with how many there are. The list's apps
are on the left, and the chosen app's issues on the right. Add issue opens a window for a new one. The open issues are
in the order of their priority, the first the highest. Checking an issue marks it as done, unchecking opens it again.
Each change is written into issues.json at once (owner, 16-12-2026)."""

from __future__ import annotations

from html import escape
from pathlib import Path

from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QCloseEvent
from PyQt6.QtWidgets import (
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMessageBox,
    QScrollArea,
    QSplitter,
    QVBoxLayout,
    QWidget,
)

from ps5_core.nexus import RED, TEAL, header as nexus_header
from ps5_core.platform import private
from ps5_core.theme import GREY, ORANGE
from ps5_core.widgets import ActionPill, InfoButton, Pill, RefreshButton, StatusText, hint_label, same_width

from . import APP_NAME, CHECKOUT, ISSUES
from .formatting import Run, dump, plain
from .rows import PILL, IssueList, IssueRow, NewIssueDialog, NoteDialog
from .store import COPY, DONE, OPEN, App, Gone, Issue, Store

WIKI = "https://robertotorino.github.io/ps5-bazzite/development/dashboard/#improvements"
ABOUT = ("Nexus Improvements keeps the issues of every app of the suite. A pill shows how many issues its list has, "
         "and a click opens the list. Add issue adds one to the chosen app. "
         "Every change is saved at once, in issues.json in dev/improvements. "
         "The round i of an issue opens its note. "
         f"<a href='{WIKI}'>Wiki</a>")
LISTS = {                                   # each list: its pill's caption and tooltip, and the hint over it
    OPEN: ("Open issues", "Show the open issues",
           "The first issue has the highest priority. Drag an issue by its dots to move it. "
           "Every change is saved at once."),
    DONE: ("Done issues", "Show the issues that are done", "Uncheck an issue to open it again."),
    COPY: ("To copy", "Show what another suite still needs",
           "What another suite still needs from this one. Check it when every suite has it."),
}
NONE = {OPEN: "This app has no open issues.", DONE: "No issue is done yet.", COPY: "Nothing is left to copy."}


TEXT = 20                               # px, the text of the whole app: read from the couch (owner, 31-12-2026)


class MainWindow(QMainWindow):
    def __init__(self, path: Path = ISSUES):
        """*path*: issues.json, or a test's own file."""
        super().__init__()
        self.store = Store(path)
        self.shown = OPEN                   # the list the window shows
        self.current = ""                   # the chosen app's name
        self.rows: list[IssueRow] = []
        self.note: NoteDialog | None = None
        self.new: NewIssueDialog | None = None
        self.setWindowTitle(APP_NAME)
        self.resize(1600, 900)

        central = QWidget()
        layout = QVBoxLayout(central)
        header = nexus_header(APP_NAME, CHECKOUT)  # the checkout's commit, never a version
        self.state = StatusText("Looking")
        header.add_state(self.state)
        header.add_action(InfoButton(ABOUT, "What Nexus Improvements does"))
        self.refresh_button = RefreshButton("Read the issues again")
        self.refresh_button.clicked.connect(self.reload)
        header.add_action(self.refresh_button)
        self.pills: dict[str, Pill] = {}
        for state, (caption, tooltip, _hint) in LISTS.items():
            pill = Pill("0", caption, tooltip)
            pill.clicked.connect(lambda state=state: self.show_list(state))
            header.add_second(pill)
            self.pills[state] = pill
        same_width(list(self.pills.values()))
        header.second_row.addStretch(1)
        self.add_pill = ActionPill("Add issue", "", "Add an issue to the chosen app", TEAL)
        self.add_pill.clicked.connect(self.open_new)
        header.add_second(self.add_pill)
        for pill in (*self.pills.values(), self.add_pill):
            pill.set_fonts(*PILL)
        layout.addLayout(header)
        self.hint = hint_label("")
        layout.addWidget(self.hint)

        self.apps = QListWidget()
        self.apps.currentRowChanged.connect(self.choose_app)
        right = QWidget()
        form = QVBoxLayout(right)
        form.setContentsMargins(0, 0, 0, 0)
        self.title = QLabel()
        self.title.setStyleSheet("font-size:26px; font-weight:700;")
        form.addWidget(self.title)
        self.area = QScrollArea()
        self.area.setWidgetResizable(True)
        form.addWidget(self.area, 1)
        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.addWidget(self.apps)
        splitter.addWidget(right)
        splitter.setChildrenCollapsible(False)
        splitter.setSizes([460, 820])
        layout.addWidget(splitter, 1)
        self.line = QLabel()
        self.line.setWordWrap(True)
        self.line.setStyleSheet(f"font-weight:600; color:{RED};")
        self.line.hide()
        layout.addWidget(self.line)
        self.setCentralWidget(central)
        self.reload()

    # --- what is shown -----------------------------------------------------------------------------------------
    def reload(self) -> None:
        """Reads the issues again. The list and the app stay chosen."""
        self.finish()
        self.say("")
        self._read()
        self.refresh()

    def _read(self) -> None:
        where = private(self.store.path)
        try:
            self.store.read()
        except (OSError, ValueError):
            self.store.apps = []
            self.state.set_status("No issues", "bad", where)
            self.say(f"The issues in {where} could not be read.")
        else:
            self.state.set_status(f"{len(self.store.apps)} apps", "neutral", where)

    def show_list(self, state: str) -> None:
        self.finish()
        self.shown = state
        self.refresh()

    def refresh(self) -> None:
        """The pills' numbers, the list's apps and the chosen app's issues."""
        for state, pill in self.pills.items():
            pill.set_value(str(self.store.count(state)), LISTS[state][1])
            pill.set_colour(ORANGE if state == self.shown else GREY)
        self.hint.setText(LISTS[self.shown][2])
        place = max(self.apps.currentRow(), 0)
        # The open issues list every app. The other lists have only the apps with something in them.
        apps = [app for app in self.store.apps if self.shown == OPEN or app.of(self.shown)]
        self.apps.blockSignals(True)
        self.apps.clear()
        for app in apps:
            count = len(app.of(self.shown))
            item = QListWidgetItem(f"{app.name}   {count}" if count else app.name)
            item.setData(Qt.ItemDataRole.UserRole, app.name)
            font = item.font()
            font.setBold(bool(count))
            item.setFont(font)
            self.apps.addItem(item)
        names = [app.name for app in apps]
        if names:
            self.apps.setCurrentRow(names.index(self.current) if self.current in names else min(place, len(names) - 1))
        self.apps.blockSignals(False)
        self.choose_app(self.apps.currentRow())

    def choose_app(self, index: int) -> None:
        self.finish()
        item = self.apps.item(index) if index >= 0 else None
        app = self.store.app(item.data(Qt.ItemDataRole.UserRole)) if item else None
        if app:
            self.current = app.name
        self.title.setText(escape(app.name) if app else "")
        self.title.setToolTip(escape(app.description) if app else "")
        self.add_pill.caption.setText(self.current or "No app")
        self.add_pill.setEnabled(bool(self.store.apps))
        self._show(app)

    def _show(self, app: App | None) -> None:
        old = self.area.takeWidget()
        if old is not None:
            old.deleteLater()               # a row may be the sender of the signal that brought us here
        issues = app.of(self.shown) if app else []
        count = len(issues) if self.shown == OPEN else 0        # only the open issues have a priority
        self.rows = [self._row(issue, place, count) for place, issue in enumerate(issues)]
        inner = IssueList(self.rows, self.area)
        if not self.rows:
            inner.box.addWidget(hint_label(NONE[self.shown]))
        inner.box.addStretch(1)
        self.area.setWidget(inner)

    def _row(self, issue: Issue, place: int, count: int) -> IssueRow:
        row = IssueRow(issue, place, count)
        row.box.toggled.connect(lambda on: self.set_done(issue, on))
        row.text.saved.connect(lambda text: self.change(issue, text=text))
        row.text.done.connect(lambda: self.set_done(issue, issue.state != DONE))
        row.text.noted.connect(lambda: self.open_note(issue))
        row.text.deleted.connect(lambda: self.delete(issue))
        row.text.moved.connect(lambda place: self.move_issue(issue, place))
        return row

    # --- changes -----------------------------------------------------------------------------------------------
    def _write(self, change) -> bool:
        """Runs *change* on the file. False when it could not be written, with the reason in the window."""
        try:
            change()
        except Gone:
            self.refresh()                  # the change read the file before it looked for the issue
            self.say("The issue is not in the file anymore. Nothing was changed.")
            return False
        except (OSError, ValueError):
            self.say(f"The change could not be saved in {private(self.store.path)}.")
            return False
        self.say("")
        return True

    def open_new(self) -> None:
        self.finish()
        self.new = NewIssueDialog([app.name for app in self.store.apps], self.current, self.add, self)
        self.new.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        self.new.open()

    def add(self, name: str, text: str, note: str) -> str:
        """Adds the issue and shows it, at the end of its app's open issues. Returns what went wrong, or nothing."""
        if not self._write(lambda: self.store.add(name, dump([Run(text)]), note)):
            return self.line.text()
        self.shown, self.current = OPEN, name
        self.refresh()
        self._show_place(len(self.rows) - 1, 0)
        return ""

    def move_issue(self, issue: Issue, place: int) -> None:
        self.finish()
        top = self.area.verticalScrollBar().value()
        self._write(lambda: self.store.move(issue.id, place))
        self.refresh()
        self._show_place(place, top)

    def _show_place(self, place: int, top: int) -> None:
        """Scrolls the new rows to *top*, and on to the row at *place* when it is out of sight."""
        def scroll() -> None:
            self.area.verticalScrollBar().setValue(top)
            if place < len(self.rows):
                self.area.ensureWidgetVisible(self.rows[place])
            self.area.setUpdatesEnabled(True)

        self.area.setUpdatesEnabled(False)
        QTimer.singleShot(0, scroll)                # once the new rows have their places

    def change(self, issue: Issue, **values: str) -> bool:
        if not self._write(lambda: self.store.change(issue.id, **values)):
            return False
        for key, value in values.items():
            setattr(issue, key, value)
        return True

    def set_done(self, issue: Issue, done: bool) -> None:
        self.finish()
        if done and not self._sure(issue):
            for row in self.rows:
                if row.issue is issue:              # the click checked the box already
                    row.box.blockSignals(True)
                    row.box.setChecked(False)
                    row.box.blockSignals(False)
            return
        self._write(lambda: self.store.set_done(issue.id, done))
        self.refresh()

    def _sure(self, issue: Issue) -> bool:
        """Asks before an issue is closed (owner, 16-12-2026). No and Cancel both leave it open."""
        buttons = QMessageBox.StandardButton
        return QMessageBox.question(
            self, APP_NAME, f"Close this issue?\n\n{plain(issue.text)}\n\nIt moves to Done issues with today's date.",
            buttons.Yes | buttons.No | buttons.Cancel, buttons.No) == buttons.Yes

    def open_note(self, issue: Issue) -> None:
        self.finish()
        self.note = NoteDialog(issue, self)
        self.note.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        self.note.saved.connect(lambda note: self.change(issue, note=note) and self.refresh())
        self.note.open()

    def delete(self, issue: Issue) -> None:
        self.finish()
        answer = QMessageBox.question(
            self, APP_NAME, f"Delete this issue?\n\n{plain(issue.text)}\n\nIts note goes too. "
            "Mark it as done to keep it.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No, QMessageBox.StandardButton.No)
        if answer == QMessageBox.StandardButton.Yes:
            self._write(lambda: self.store.delete(issue.id))
            self.refresh()

    # --- the window --------------------------------------------------------------------------------------------
    def finish(self) -> None:
        """Saves the text that is being edited."""
        for row in self.rows:
            row.text.finish()

    def say(self, text: str) -> None:
        """What went wrong, or nothing."""
        self.line.setText(escape(text))
        self.line.setVisible(bool(text))

    def closeEvent(self, event: QCloseEvent) -> None:  # noqa: N802 (Qt override)
        self.finish()
        super().closeEvent(event)
