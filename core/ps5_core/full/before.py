# SPDX-License-Identifier: GPL-3.0-or-later
"""The question before a game, what else to close that the game can do without (owner, 19-12-2026). PS5 Game Loader
asks it before a game. Nothing is closed that is not checked.
A program gets the same signal as when you log out, and Steam its own command."""

from __future__ import annotations

import subprocess
from collections.abc import Callable
from pathlib import Path

from PyQt6.QtWidgets import QCheckBox, QDialog, QDialogButtonBox, QGridLayout, QLabel, QVBoxLayout, QWidget

from .. import programs as found_programs
from ..programs import Program, size
from ..steam import shutdown_command

RECORDER = "nexus-flight-recorder.service"
RECORDER_NAME = "Nexus Flight Recorder"
KEY = "close/"                                          # in the settings, with the program's key: 1 or 0
CANCEL, PLAY, CLOSE = 0, 1, 2


def checked(program: Program, settings) -> bool:
    """As the user left it. Before that, whether it can close without a loss."""
    return str(settings.value(KEY + program.key, "1" if program.closes else "0")) == "1"


def close(listed: list[Program], run: Callable[[list[str]], object] | None = None) -> None:
    """Closes the programs of *listed*; a row without a group of its own, such as the recorder, is left to its owner."""
    run = run or (lambda command: subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                                   stderr=subprocess.DEVNULL, start_new_session=True))
    for program in listed:
        if program.key == "steam":
            run(shutdown_command())
        elif program.units:
            run(["systemctl", "--user", "stop", "--no-block", *program.units])


def still_open(listed: list[Program], folder: Path | None = None) -> list[Program]:
    folder = folder or found_programs.groups()
    return [program for program in listed if any((folder / unit).is_dir() for unit in program.units)]


class CheckDialog(QDialog):
    """A row for each program, checked when it can close without a loss or as you left it. exec() answers CANCEL, PLAY
    or CLOSE, and chosen() has the checked ones. With *start*, the words of its first button, it is the question before a
    benchmark: every row says what happens, and there is no Just play (owner, 20-12-2026)."""

    def __init__(self, title: str, listed: list[Program], settings, parent: QWidget | None = None,
                 start: str = "") -> None:
        super().__init__(parent)
        self.setWindowTitle("Before the benchmark" if start else f"Close these before {title}?")
        self.programs, self.settings = listed, settings
        layout, grid = QVBoxLayout(self), QGridLayout()
        if not start:
            layout.addWidget(QLabel("They use memory or processor time that the game can have."))
        grid.setColumnStretch(0, 1)
        self.boxes: list[QCheckBox] = []
        for row, program in enumerate(listed):
            recorder = program.key == RECORDER
            if start:
                text = f"Stop {program.name}" if recorder else f"Close {program.name}" if program.units else program.name
                detail = "Back after the series" if recorder else program.note or size(program)
            else:
                text = f"{program.name}, starts again after the game" if recorder else program.name
                detail = "Asks for your password" if recorder else program.note or size(program)
            box = QCheckBox(text)
            box.setChecked(checked(program, settings))
            label = QLabel(detail)
            label.setStyleSheet("color:palette(placeholder-text);")
            grid.addWidget(box, row, 0)
            grid.addWidget(label, row, 1)
            self.boxes.append(box)
        layout.addLayout(grid)
        self.buttons = QDialogButtonBox()
        words = (start, "Cancel") if start else ("Close and play", "Just play", "Cancel")
        made = [self.buttons.addButton(text, QDialogButtonBox.ButtonRole.ActionRole) for text in words]
        self.close_button, self.cancel_button = made[0], made[-1]
        self.play_button = made[1] if not start else None
        self.close_button.clicked.connect(self.close_and_play)
        if self.play_button is not None:
            self.play_button.clicked.connect(lambda: self.done(PLAY))
        self.cancel_button.clicked.connect(self.reject)
        layout.addWidget(self.buttons)
        self.close_button.setDefault(True)
        self.close_button.setFocus()

    def chosen(self) -> list[Program]:
        return [program for program, box in zip(self.programs, self.boxes) if box.isChecked()]

    def close_and_play(self) -> None:
        for program, box in zip(self.programs, self.boxes):
            self.settings.setValue(KEY + program.key, "1" if box.isChecked() else "0")
        self.settings.sync()
        self.done(CLOSE)
