# SPDX-License-Identifier: GPL-3.0-or-later
"""The question before a game, and before a benchmark."""

from __future__ import annotations

from PyQt6.QtCore import QSettings

from ps5_core.full import before
from ps5_core.programs import Program

CHROME = Program("com.google.Chrome", "Google Chrome", True, 1229, ["app-flatpak-com.google.Chrome-4210.scope"])
RECORDER = Program(before.RECORDER, before.RECORDER_NAME, True)
UPDATES = Program("uupd.timer", "Pause the updates", True, note="Asks for your password")


def test_before_a_game(qapp, tmp_path):
    dialog = before.CheckDialog("A", [CHROME, RECORDER], QSettings(str(tmp_path / "s.ini"), QSettings.Format.IniFormat))
    assert dialog.windowTitle() == "Close these before A?" and dialog.play_button.text() == "Just play"
    assert [box.text() for box in dialog.boxes] == ["Google Chrome", "Nexus Flight Recorder, starts again after the game"]


def test_before_a_benchmark_every_row_says_what_happens(qapp, tmp_path):
    settings = QSettings(str(tmp_path / "s.ini"), QSettings.Format.IniFormat)
    dialog = before.CheckDialog("A", [CHROME, RECORDER, UPDATES], settings, start="Start benchmark")
    assert dialog.windowTitle() == "Before the benchmark" and dialog.play_button is None
    assert [box.text() for box in dialog.boxes] == ["Close Google Chrome", "Stop Nexus Flight Recorder", "Pause the updates"]
    assert [button.text() for button in dialog.buttons.buttons()] == ["Start benchmark", "Cancel"]
    dialog.boxes[2].setChecked(False)
    dialog.close_button.click()
    assert dialog.result() == before.CLOSE and dialog.chosen() == [CHROME, RECORDER]
    assert settings.value("close/uupd.timer") == "0"
