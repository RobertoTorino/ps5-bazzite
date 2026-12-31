# SPDX-License-Identifier: GPL-3.0-or-later
"""Cards for the values of a full-screen window: one with a name and its value, and one with a table of a group's values."""

from __future__ import annotations

from collections.abc import Callable, Sequence

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QFrame, QGridLayout, QHBoxLayout, QLabel, QSizePolicy, QVBoxLayout

from ..theme import GREEN, ORANGE, muted, ring
from ..widgets import current_theme
from . import design

LEFT = Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
RIGHT = Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
Px = Callable[[int], int]


def style(px: Px) -> str:
    """The style sheet of what holds the cards. A label is known by its *part*."""
    theme = current_theme()
    return (f"#card {{ background:{theme.alt}; border:{max(1, px(2))}px solid {ring(theme)}; "
            f"border-radius:{px(design.SYMBOL_RADIUS)}px; }}"
            f"#card QLabel {{ background:transparent; border:none; font-size:{px(design.CARD_FONT)}px; color:{theme.text}; }}"
            f'#card QLabel[part="group"] {{ font-size:{px(design.CARD_GROUP)}px; font-weight:800; color:{ORANGE}; }}'
            f'#card QLabel[part="name"] {{ font-size:{px(design.CARD_NAME)}px; font-weight:700; color:{muted(theme)}; }}'
            '#card QLabel[part="bold"] { font-weight:800; }'
            f'#card QLabel[part="value"], #card QLabel[part="good"], #card QLabel[part="warn"] '
            f"{{ font-size:{px(design.CARD_VALUE)}px; font-weight:800; }}"
            f'#card QLabel[part="good"] {{ color:{GREEN}; }} #card QLabel[part="warn"] {{ color:{ORANGE}; }}')


def label(text: str, part: str = "", align: Qt.AlignmentFlag = Qt.AlignmentFlag.AlignCenter) -> QLabel:
    made = QLabel(text)
    made.setAlignment(align)
    made.setProperty("part", part)
    return made


class Card(QFrame):
    def __init__(self) -> None:
        super().__init__()
        self.setObjectName("card")


class FactCard(Card):
    """A name with its value under it."""

    def __init__(self, name: str) -> None:
        super().__init__()
        self.name, self.value = label(name, "name"), label("—", "value")
        self.box = QVBoxLayout(self)
        self.box.addWidget(self.name)
        self.box.addWidget(self.value)

    def set_value(self, text: str, part: str = "value") -> None:
        """*part*: value, good (green) or warn (orange)."""
        self.value.setText(text)
        if self.value.property("part") != part:
            self.value.setProperty("part", part)
            self.value.style().unpolish(self.value)
            self.value.style().polish(self.value)

    def rescale(self, px: Px) -> None:
        self.box.setContentsMargins(px(12), px(10), px(12), px(10))
        self.box.setSpacing(px(2))


class TableCard(Card):
    """A group's title with the names of its columns, and a row for each value. The first column is bold."""

    def __init__(self, title: str, columns: Sequence[str], rows: Sequence[str]) -> None:
        super().__init__()
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)        # cards side by side are as wide
        self.grid = QGridLayout(self)
        self.grid.addWidget(label(title, "group", LEFT), 0, 0)
        self.heads = [label(name, "name", RIGHT) for name in columns]
        self.cells = [[label("", "" if column else "bold", RIGHT) for column in range(len(columns))] for _row in rows]
        for column, head in enumerate(self.heads, 1):
            self.grid.addWidget(head, 0, column)
        for row, name in enumerate(rows, 1):
            self.grid.addWidget(label(name, "", LEFT), row, 0)
            for column, cell in enumerate(self.cells[row - 1], 1):
                self.grid.addWidget(cell, row, column)
            self.grid.setRowStretch(row, 1)
        self.grid.setColumnStretch(0, 1)

    def set_row(self, row: int, texts: Sequence[str]) -> None:
        for cell, text in zip(self.cells[row], texts):
            cell.setText(text)

    def rescale(self, px: Px) -> None:
        self.grid.setContentsMargins(px(20), px(18), px(20), px(18))
        self.grid.setHorizontalSpacing(px(14))
        self.grid.setVerticalSpacing(px(6))


def in_a_row(cards: Sequence[Card]) -> QHBoxLayout:
    """The cards side by side, each as wide as the others."""
    row = QHBoxLayout()
    for card in cards:
        row.addWidget(card, 1)
    return row
