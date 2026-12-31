# SPDX-License-Identifier: GPL-3.0-or-later
"""The question which minutes to show: a day of the recordings, an hour and a minute, each a list that a controller can go
through, or the last minutes again."""

from __future__ import annotations

from collections.abc import Sequence

from PyQt6.QtWidgets import QComboBox, QDialog, QDialogButtonBox, QHBoxLayout, QLabel, QVBoxLayout, QWidget

from . import reader

NOW = 2                                         # what exec() returns for the last minutes


def day_text(day: str) -> str:
    """2026-11-27 as 27-11-2026."""
    year, month, date = day.split("-")
    return f"{date}-{month}-{year}"


class TimeDialog(QDialog):
    def __init__(self, days: Sequence[str], day: str, at: tuple[int, int], parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Which minutes do you want to see?")
        text = QLabel(f"Choose the time of a crash or a freeze. The window shows {reader.MINUTES} minutes before and after it.")
        text.setWordWrap(True)
        self.day, self.hour, self.minute = QComboBox(), QComboBox(), QComboBox()
        for found in days:
            self.day.addItem(day_text(found), found)
        self.day.setCurrentIndex(max(0, self.day.findData(day)))
        for box, count, chosen in ((self.hour, 24, at[0]), (self.minute, 60, at[1])):
            box.addItems([f"{number:02d}" for number in range(count)])
            box.setCurrentIndex(chosen)
        row = QHBoxLayout()
        for name, box in (("Day", self.day), ("Hour", self.hour), ("Minute", self.minute)):
            box.setAccessibleName(name)
            row.addWidget(QLabel(name))
            row.addWidget(box, 2 if box is self.day else 1)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Cancel)
        self.now_button = buttons.addButton("Last minutes", QDialogButtonBox.ButtonRole.ActionRole)
        self.show_button = buttons.addButton("Show", QDialogButtonBox.ButtonRole.AcceptRole)
        self.now_button.clicked.connect(lambda: self.done(NOW))
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout = QVBoxLayout(self)
        layout.addWidget(text)
        layout.addLayout(row)
        layout.addWidget(buttons)
        self.day.setFocus()

    def chosen(self) -> tuple[str, tuple[int, int]]:
        return self.day.currentData(), (self.hour.currentIndex(), self.minute.currentIndex())
