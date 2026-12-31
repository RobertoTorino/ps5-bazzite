# SPDX-License-Identifier: GPL-3.0-or-later
"""The window on Heroic's files: the list, the pills and what a start, a stop and an added game do."""

from __future__ import annotations

import pytest
import samples
from PyQt6.QtCore import Qt
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QFileDialog, QInputDialog

from ps5_core.full import status
from game_loader import APP_ID, APP_NAME, INFO, LOGO_PATH, ROOT, __version__, check, main_window, run
from game_loader.main_window import MainWindow


@pytest.fixture
def window(qapp, tmp_path, monkeypatch):
    samples.heroic(tmp_path)
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "data"))
    monkeypatch.setattr(run, "available", lambda: True)
    monkeypatch.setattr(main_window.memory, "programs", lambda: [])
    monkeypatch.setattr(check, "recorder_runs", lambda *_: False)
    monkeypatch.setattr(status, "batteries", lambda: [])
    monkeypatch.setattr(main_window.popups, "confirm", lambda *_: True)
    (tmp_path / "proc").mkdir()
    window = MainWindow(tmp_path, tmp_path / "proc")
    window.timer.stop()
    window.resize(1920, 1080)
    window.show()
    yield window
    window.close()


def add(window, monkeypatch, program, title):
    monkeypatch.setattr(QFileDialog, "getOpenFileName", lambda *_: (str(program), ""))
    monkeypatch.setattr(QInputDialog, "exec", lambda dialog: dialog.setTextValue(title) or 1)
    window.add_button.click()


def test_version_is_the_single_source():
    assert (ROOT / "VERSION").read_text(encoding="utf-8").strip() == __version__ == INFO.version


def test_icons_are_beside_the_package():
    assert LOGO_PATH.is_file() and LOGO_PATH.name == f"{APP_ID}.webp"
    assert (ROOT / "images" / f"{APP_ID}-128.png").is_file()


def test_the_first_game_is_chosen_at_once(window):
    box, = window.boxes
    assert (box.title, box.source, box.state) == ("Cyberpunk 2077", "GOG", "Proton-CachyOS-latest")
    assert box.selected and window.play_button.isEnabled()
    assert not window.stop_button.isEnabled() and not window.remove_button.isEnabled()


def test_a_box_is_two_tiles_and_their_gap_wide(window):
    assert (window.boxes[0].width(), window.boxes[0].height()) == (508, 270) and window.columns == 3
    window.resize(1280, 720)
    assert window.scale == 0.72 and window.boxes[0].width() == 366


@pytest.mark.parametrize("press", [lambda box: QTest.keyClick(box, Qt.Key.Key_Return),
                                   lambda box: QTest.mouseClick(box, Qt.MouseButton.LeftButton),
                                   lambda box: QTest.mouseDClick(box, Qt.MouseButton.LeftButton) or box.click()])
def test_one_click_or_key_starts_a_game_once(window, monkeypatch, press):
    started = []
    monkeypatch.setattr(run, "start", lambda game, _lock=None: started.append(game))
    press(window.boxes[0])
    assert len(started) == 1


def test_a_click_holds_a_running_game_and_a_right_click_asks_to_stop_it(window, tmp_path, monkeypatch):
    sent, ended, asked = [], [], []
    monkeypatch.setattr(run, "pause", lambda pids, on, _proc: sent.append((pids, on)))
    monkeypatch.setattr(run, "stop", lambda pids, _proc: ended.extend(pids))
    QTest.mouseClick(window.boxes[0], Qt.MouseButton.RightButton)               # nothing runs: it only chooses
    samples.process(tmp_path / "proc", 20, "Cyberpunk2077.e", str(window.games[0].prefix))
    window.look()
    QTest.mouseClick(window.boxes[0], Qt.MouseButton.LeftButton)
    assert sent == [([20], True)] and ended == []
    monkeypatch.setattr(main_window.popups, "confirm", lambda _window, question, *_: asked.append(question))
    QTest.mouseClick(window.boxes[0], Qt.MouseButton.RightButton)
    window.exit_button.click()
    assert asked == ["Stop Cyberpunk 2077?", "Stop Cyberpunk 2077 and close?"] and ended == [] and window.isVisible()


def test_a_start_minimizes_the_window_and_the_games_end_brings_it_back(window, monkeypatch):
    monkeypatch.setattr(run, "start", lambda *_: None)
    window.play(window.games[0].key)
    assert window.isMinimized()
    window.started = (window.started[0], window.started[1] - 100)
    window.look()
    QTest.qWait(50)
    assert window.isVisible() and not window.isMinimized() and window.said == ""


def test_pause_holds_the_game_and_play_lets_it_go_on(window, tmp_path, monkeypatch):
    sent = []
    monkeypatch.setattr(run, "pause", lambda pids, on, _proc: sent.append((pids, on)))
    assert not window.pause_button.isEnabled()
    prefix = str(window.games[0].prefix)
    samples.process(tmp_path / "proc", 20, "Cyberpunk2077.e", prefix)
    window.look()
    window.pause_button.click()
    assert sent == [([20], True)] and not window.isMinimized()
    samples.process(tmp_path / "proc", 20, "Cyberpunk2077.e", prefix, state="T")
    window.look()
    assert window.boxes[0].state == "Paused" and window.pause_button.lit and window.play_button.isEnabled()
    window.play_button.click()
    assert sent[-1] == ([20], False) and window.isMinimized()


def test_exit_ends_the_game_and_close_does_not(window, tmp_path, monkeypatch):
    ended = []
    monkeypatch.setattr(run, "stop", lambda pids, _proc: ended.extend(pids))
    samples.process(tmp_path / "proc", 20, "Cyberpunk2077.e", str(window.games[0].prefix))
    window.close_button.click()
    assert ended == [] and not window.isVisible()
    window.show()
    window.exit_button.click()
    assert ended == [20] and not window.isVisible()


def test_nothing_is_read_behind_another_window(window, monkeypatch):
    window.timer.start()
    window.set_active(False)
    monkeypatch.setattr(status, "line", lambda _sensors: pytest.fail("read"))
    monkeypatch.setattr(run, "running", lambda *_: pytest.fail("read"))
    window.tick()
    assert not window.timer.isActive()


def test_start_and_stop(window, tmp_path, monkeypatch):
    started, ended = [], []
    monkeypatch.setattr(run, "start", lambda game, _lock=None: started.append(game))
    monkeypatch.setattr(run, "stop", lambda pids, _proc: ended.extend(pids))
    window.play(window.games[0].key)
    assert [game.title for game in started] == ["Cyberpunk 2077"] and not window.play_button.isEnabled()
    samples.process(tmp_path / "proc", 20, "Cyberpunk2077.e", str(started[0].prefix))
    window.look()
    assert window.boxes[0].state == "Running"
    assert window.stop_button.isEnabled() and not window.play_button.isEnabled()
    window.stop_button.click()
    assert ended == [20]


def test_a_game_that_ends_soon_points_to_the_log(window, monkeypatch):
    monkeypatch.setattr(run, "start", lambda *_: None)
    window.play(window.games[0].key)
    window.started = (window.started[0], window.started[1] - 10)
    window.look()
    assert window.message.text() == "Cyberpunk 2077 ended after 10 seconds. Choose Log to see why."
    assert window.play_button.isEnabled()


def test_an_added_game_is_kept_and_can_be_removed(window, tmp_path, monkeypatch):
    program = samples.put(tmp_path / "Old/old.exe")
    add(window, monkeypatch, program, "Old Game")
    assert window.game().title == "Old Game" and window.remove_button.isEnabled()
    other = MainWindow(tmp_path, tmp_path / "proc")
    assert [game.title for game in other.games] == ["Cyberpunk 2077", "Old Game"]
    other.close()
    add(window, monkeypatch, program, "Again")
    assert window.message.text() == "This game is in the list already."
    window.remove_button.click()
    assert [game.title for game in window.games] == ["Cyberpunk 2077"] and program.is_file()


def test_two_games_never_share_a_name(window, tmp_path, monkeypatch):
    add(window, monkeypatch, samples.put(tmp_path / "x.exe"), "cyberpunk 2077")
    assert len(window.games) == 1 and "Another game has this name" in window.message.text()


def test_without_games_the_window_says_how_to_get_one(qapp, tmp_path, monkeypatch):
    monkeypatch.setattr(run, "available", lambda: True)     # CI's container has no umu-run
    window = MainWindow(tmp_path, tmp_path)
    assert window.message.text() == "No games yet. Install a GOG game in Heroic, or choose Add."
    assert not window.play_button.isEnabled()
    window.close()
