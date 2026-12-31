# SPDX-License-Identifier: GPL-3.0-or-later
"""What runs before a game, what is closed, and Nexus Flight Recorder until the game ends."""

from __future__ import annotations

import fcntl
import os
import subprocess

import pytest
import samples
from PyQt6.QtCore import QSettings
from PyQt6.QtTest import QTest

from ps5_core.full import status
from game_loader import check, main_window, memory, run
from game_loader.main_window import MainWindow
from game_loader.memory import Program

CHROME = Program("com.google.Chrome", "Google Chrome", True, 1229, ["app-flatpak-com.google.Chrome-4210.scope"])
EDITOR = Program("org.kde.kate", "Kate", False, 300, ["app-org.kde.kate-7.scope"])
RECORDER = Program(check.RECORDER, check.RECORDER_NAME, True)


def entry(folder, key, name, kinds):
    samples.put(folder / f"{key}.desktop", f"[Desktop Entry]\nName={name}\nName[nl]=X\nCategories={kinds};\n")


def test_the_programs_by_their_names(tmp_path):
    entries = tmp_path / "applications"
    entry(entries, "com.google.Chrome", "Google Chrome", "Network;WebBrowser")
    entry(entries, "steam", "Steam", "Network;Game")
    for unit, size in (("app-flatpak-com.google.Chrome-4210.scope", 900), ("app-com.google.Chrome-5.scope", 300),
                       ("app-steam@autostart.service", 90), ("app-org.kde.kate-4481.scope", 100),
                       ("app-org.kde.konsole-3.scope", 900), ("app-org.gimp.GIMP-1.scope", 250), ("run-p1-i2.scope", 3000)):
        samples.put(tmp_path / "groups" / unit / "memory.stat", f"anon {size << 20}\nfile 5\n")
    found = memory.programs(tmp_path / "groups", [entries], own="app-org.kde.konsole-3.scope")
    assert [(p.name, p.megabytes, p.closes) for p in found] == [
        ("Google Chrome", 1200, True), ("GIMP", 250, False), ("Steam", 90, True)]
    assert len(found[0].units) == 2 and memory.text(found) == "Uses memory now: Google Chrome 1.2 GB, GIMP 0.2 GB."
    assert memory.program_key("app-geoclue\\x2ddemo@autostart.service") == "geoclue-demo" and memory.text([]) == ""


def test_the_apps_own_group(tmp_path):
    samples.put(tmp_path / "self/cgroup", "0::/user.slice/user@1000.service/app.slice/app-org.kde.konsole@1.service/tab(5).scope\n")
    assert memory.own_group(tmp_path) == "app-org.kde.konsole@1.service"


def test_steam_closes_with_its_own_command():
    ran = []
    check.close([Program("steam", "Steam", True, 900, ["app-steam@1.service"]), CHROME, RECORDER], ran.append)
    assert ran == [["steam", "-shutdown"], ["systemctl", "--user", "stop", "--no-block", *CHROME.units]]


def test_a_program_with_perhaps_unsaved_work_starts_unchecked_and_the_choice_is_kept(qapp, tmp_path):
    settings = QSettings(str(tmp_path / "s.ini"), QSettings.Format.IniFormat)
    dialog = check.CheckDialog("A", [CHROME, EDITOR, RECORDER], settings)
    assert dialog.chosen() == [CHROME, RECORDER]
    dialog.boxes[0].setChecked(False)
    dialog.boxes[1].setChecked(True)
    dialog.close_button.click()
    assert dialog.result() == check.CLOSE
    assert check.CheckDialog("A", [CHROME, EDITOR, RECORDER], settings).chosen() == [EDITOR, RECORDER]
    assert check.worth_asking([EDITOR, CHROME]) and not check.worth_asking([EDITOR])


def test_the_recorder_starts_again_when_the_lock_goes(tmp_path):
    """The helper's own line, with a systemctl that writes down what it is asked."""
    samples.put(tmp_path / "bin/systemctl", f'#!/bin/sh\necho "$1" >> {tmp_path}/asked\n').chmod(0o755)
    lock = check.take_lock(tmp_path)
    helper = subprocess.Popen(["/bin/sh", "-c", check._HELPER, "sh", "x.service", str(check.lock_file(tmp_path))],
                              env={"PATH": f"{tmp_path}/bin:{os.environ['PATH']}"})
    with pytest.raises(subprocess.TimeoutExpired):
        helper.wait(0.5)
    assert (tmp_path / "asked").read_text() == "stop\n"
    with pytest.raises(OSError):
        check.take_lock(tmp_path)
    os.close(lock)
    assert helper.wait(5) == 0 and (tmp_path / "asked").read_text() == "stop\nstart\n"


@pytest.fixture
def window(qapp, tmp_path, monkeypatch):
    samples.heroic(tmp_path)
    (tmp_path / "proc").mkdir()
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "data"))
    monkeypatch.setenv("XDG_RUNTIME_DIR", str(tmp_path))
    monkeypatch.setattr(run, "available", lambda: True)
    monkeypatch.setattr(status, "batteries", lambda: [])
    monkeypatch.setattr(main_window, "STEP", 1)
    monkeypatch.setattr(memory, "programs", lambda: [CHROME])
    monkeypatch.setattr(check, "recorder_runs", lambda *_: True)
    window = MainWindow(tmp_path, tmp_path / "proc")
    window.timer.stop()
    window.started_with = []
    monkeypatch.setattr(run, "start", lambda game, lock=None: window.started_with.append(lock))
    yield window
    window.close()


def answer(monkeypatch, what):
    monkeypatch.setattr(main_window.popups, "ask", lambda dialog: what)


def test_cancel_starts_nothing_and_just_play_closes_nothing(window, monkeypatch):
    monkeypatch.setattr(check, "close", lambda *_: pytest.fail("closed"))
    answer(monkeypatch, check.CANCEL)
    window.play(window.games[0].key)
    assert window.started_with == []
    answer(monkeypatch, check.PLAY)
    window.play(window.games[0].key)
    assert window.started_with == [None]


def test_the_game_waits_for_what_closes_and_for_the_password(window, monkeypatch):
    open_, runs, closed = [CHROME], [True], []

    class Helper:
        poll = staticmethod(lambda: None)
    monkeypatch.setattr(check, "close", lambda programs: closed.extend(programs))
    monkeypatch.setattr(check, "still_open", lambda programs: open_)
    monkeypatch.setattr(check, "stop_recorder", Helper)
    monkeypatch.setattr(check, "recorder_runs", lambda *_: runs[0])
    answer(monkeypatch, check.CLOSE)
    window.play(window.games[0].key)
    QTest.qWait(30)
    assert closed == [CHROME] and window.said == "Closing Google Chrome." and not window.play_button.isEnabled()
    open_.clear()
    QTest.qWait(30)
    assert "password" in window.said and window.started_with == []
    runs[0] = False
    QTest.qWait(30)
    assert len(window.started_with) == 1 and window.started_with[0] is not None
    with open(check.lock_file()) as lock:                   # session.py would hold it now; here nobody does
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)


def test_without_the_password_the_game_does_not_start(window, monkeypatch):
    class Helper:
        poll = staticmethod(lambda: 126)
    monkeypatch.setattr(memory, "programs", lambda: [])
    monkeypatch.setattr(check, "stop_recorder", Helper)
    answer(monkeypatch, check.CLOSE)
    window.play(window.games[0].key)
    QTest.qWait(30)
    assert window.started_with == [] and window.play_button.isEnabled()
    assert window.said == "Nexus Flight Recorder still runs, so Cyberpunk 2077 did not start."
