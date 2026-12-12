# SPDX-License-Identifier: GPL-3.0-or-later
"""The window's cards (owner, 12-12-2026: every tab in the Overview's look). Card is a title, one line, a muted line
and its pills, with the state as its edge. StepLines is the five learning steps in one card, a line each: a mark,
"N · name", what came out of it or what to do now, and its state in a word. Rows is a card with one line for each
row of figures. Setting is a card for one setting on the settings' tabs: what it is, then the choice with its pills
and its info symbol."""

from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QFrame, QGridLayout, QHBoxLayout, QLabel, QVBoxLayout, QWidget

from ps5_core.theme import ACCENT, GREEN, GREY, ORANGE, RED, header_font, muted, surface_style

STEPS = ("Start point", "Restart", "Play and record", "Try one change", "Play and compare")


CLEAR = "QLabel { background:transparent; border:none; }"


class StepLine:
    """One step's labels in StepLines' grid."""

    MARKS = {"done": "✔", "now": "▶", "running": "▶", "stopped": "✖"}
    WORDS = {"done": "Done", "now": "Do this now", "running": "Running", "stopped": "Stopped", "later": "Later"}

    def __init__(self, index: int):
        self.index = index
        self.state = "later"
        self.mark, self.title, self.line, self.caption = QLabel(), QLabel(), QLabel(), QLabel()
        self.mark.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.line.setWordWrap(True)
        self.caption.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.set_state("later", "")

    def set_state(self, state: str, line: str) -> None:
        self.state = state
        colour = {"done": GREEN, "now": ACCENT, "running": ORANGE, "stopped": RED, "later": muted()}[state]
        later = state == "later"
        current = state in ("now", "running", "stopped")
        self.mark.setText(self.MARKS.get(state, str(self.index + 1)))
        self.mark.setStyleSheet(f"font-size:14px; font-weight:800; color:{colour};")
        self.title.setText(f"{self.index + 1} · {STEPS[self.index]}")
        self.title.setStyleSheet(f"font-size:14px; font-weight:{800 if current else 700};"
                                 + (f"color:{muted()};" if later else ""))
        self.caption.setText(self.WORDS[state])
        self.caption.setStyleSheet(f"font-size:13px; font-weight:700; color:{colour};")
        self.line.setText(line)
        self.line.setStyleSheet(f"font-size:14px; color:{muted()};")
        self.line.setVisible(not current)       # the current step's line is on the card above the steps


class StepLines(QFrame):
    """The learning steps in one card."""

    def __init__(self):
        super().__init__()
        self.setObjectName("steps")
        self.setStyleSheet(surface_style(None, "#steps") + CLEAR)
        grid = QGridLayout(self)
        grid.setContentsMargins(14, 10, 14, 10)
        grid.setHorizontalSpacing(12)
        grid.setVerticalSpacing(6)
        self.rows = [StepLine(i) for i in range(len(STEPS))]
        for i, row in enumerate(self.rows):
            for column, label in enumerate((row.mark, row.title, row.line, row.caption)):
                grid.addWidget(label, i, column)
        grid.setColumnMinimumWidth(0, 22)
        grid.setColumnStretch(2, 1)


class Card(QFrame):
    """A card: a title, one line, a muted line under it and its pills at the right. *colour* is its edge: a state, or
    none. below is where a card puts more under its text."""

    def __init__(self, colour: str | None, title: str, line: str = "", detail: str = "", pill: QWidget | None = None,
                 name: str = "card"):
        super().__init__()
        self.setObjectName(name)
        row = QHBoxLayout(self)
        row.setContentsMargins(14, 10, 14, 10)
        row.setSpacing(14)
        self.below = QVBoxLayout()
        self.below.setSpacing(3)
        self.title = QLabel()
        self.title.setStyleSheet(header_font() + "font-size:17px; font-weight:800;")
        self.line = QLabel()
        self.line.setWordWrap(True)
        self.line.setStyleSheet("font-size:14px; font-weight:600;")
        self.detail = QLabel()
        self.detail.setWordWrap(True)
        self.detail.setStyleSheet(f"font-size:13px; color:{muted()};")
        for label in (self.title, self.line, self.detail):
            self.below.addWidget(label)
        row.addLayout(self.below, 1)
        self.pills = QHBoxLayout()              # the card's pills, at its right
        self.pills.setSpacing(8)
        row.addLayout(self.pills)
        self.pill = pill
        if pill is not None:
            self.pills.addWidget(pill)
        self.set_text(colour, title, line, detail)

    def set_text(self, colour: str | None, title: str, line: str = "", detail: str = "") -> None:
        self.setStyleSheet(surface_style(colour, f"#{self.objectName()}") + CLEAR)
        self.title.setText(title)
        self.line.setText(line)
        self.line.setVisible(bool(line))
        self.detail.setText(detail)
        self.detail.setVisible(bool(detail))


class Rows(Card):
    """A card with one line for each row: a dot in the row's color, a name, its value in bold and a muted word on
    it. rows keeps the texts as given."""

    def __init__(self, title: str, rows: list[tuple[str, str, str, str | None]]):
        super().__init__(None, title, name="rows")
        self.rows = [row[:3] for row in rows]
        grid = QGridLayout()
        grid.setHorizontalSpacing(18)
        grid.setVerticalSpacing(5)
        for index, (name, value, word, colour) in enumerate(rows):
            dot = QLabel("●")
            dot.setStyleSheet(f"font-size:13px; color:{colour or GREY};")
            named = QLabel(name)
            named.setStyleSheet("font-size:14px;")
            valued = QLabel(value)
            valued.setStyleSheet("font-size:14px; font-weight:600;")
            worded = QLabel(word)
            worded.setWordWrap(True)
            worded.setStyleSheet(f"font-size:13px; color:{muted()};")
            for column, label in enumerate((dot, named, valued, worded)):
                grid.addWidget(label, index, column)
        grid.setColumnStretch(3, 1)
        self.below.addSpacing(4)
        self.below.addLayout(grid)


class Setting(Card):
    """One setting on the GPU memory or System memory tab: what it is in a line, a muted line on where it is written, then a row with
    the choice, its pills and its info symbol. More rows and notes go into below."""

    def __init__(self, colour: str | None, title: str, line: str, detail: str, controls: list[QWidget],
                 stretch: QWidget | None = None):
        super().__init__(colour, title, line, detail, name="setting")
        self.row = QHBoxLayout()
        self.row.setSpacing(8)
        for widget in controls:
            self.row.addWidget(widget, 1 if widget is stretch else 0)
        if stretch is None:
            self.row.insertStretch(0, 1)
        self.below.addSpacing(4)
        self.below.addLayout(self.row)
