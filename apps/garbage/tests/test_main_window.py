# SPDX-License-Identifier: GPL-3.0-or-later
"""The window lists what was found, each place checked, and deletes only what stays checked after a question. The version
and the icons are where the checks expect them."""

from __future__ import annotations

import subprocess
import sys

from ps5_core.full import popups
from garbage_remover import APP_ID, APP_NAME, INFO, LOGO_PATH, ROOT, __main__, __version__
from garbage_remover.garbage import NOTIFY_FROM, Garbage, state_file
from garbage_remover.main_window import MainWindow


def test_version_is_the_single_source():
    assert (ROOT / "VERSION").read_text(encoding="utf-8").strip() == __version__ == INFO.version


def test_icons_are_beside_the_package():
    assert LOGO_PATH.is_file() and LOGO_PATH.name == f"{APP_ID}.webp"
    assert (ROOT / "images" / f"{APP_ID}-128.png").is_file()


def opened(qapp, found, removed=None):
    window = MainWindow(finder=lambda: found, remover=lambda chosen: removed.append(chosen) or [])
    wait(qapp, window)
    return window


def wait(qapp, window):
    while window.worker.running:
        qapp.processEvents()


def places(tmp_path):
    return [Garbage("trash", "Trash", tmp_path / "trash", "why", ["true"], size=NOTIFY_FROM),
            Garbage("dumps", "Crash dumps", tmp_path / "dumps", "why", ["true"], root=True, size=3 << 20)]


def test_a_clean_machine(qapp):
    window = opened(qapp, [])
    assert window.windowTitle() == APP_NAME and window.total_card.value.text() == "Nothing"
    assert window.total_card.value.property("part") == "good" and "No place" in window.message.text()
    assert not window.delete_button.isEnabled() and window.refresh_button.isEnabled()
    window.close()


def test_every_row_is_checked_and_unchecking_keeps_a_place(qapp, tmp_path):
    window = opened(qapp, places(tmp_path))
    assert [row.isChecked() for row in window.rows] == [True, True]
    assert window.total_card.value.property("part") == "warn" and window.places_card.value.text() == "2 of 2"
    window.rows[0].pressed_by_key()                         # a controller's A
    assert window.checked_card.value.text() == "3.0 MB" and window.places_card.value.text() == "1 of 2"
    window.rows[1].click()
    assert window.checked_card.value.text() == "None" and not window.delete_button.isEnabled()
    window.grab()
    window.close()


def test_the_first_row_has_the_focus_once_the_places_are_found(qapp, tmp_path):
    window = MainWindow(finder=lambda: places(tmp_path), remover=lambda chosen: [])
    window.show()
    window.activateWindow()
    wait(qapp, window)
    assert window.focusWidget() is window.rows[0]
    window.close()


def test_delete_asks_first_and_takes_only_what_is_checked(qapp, tmp_path, monkeypatch):
    removed, asked = [], []
    window = opened(qapp, places(tmp_path), removed)
    window.rows[0].click()
    monkeypatch.setattr(popups, "confirm", lambda *question: asked.append(question[1:]) and False)
    window.delete_button.click()
    assert removed == [] and asked[0][0] == "Delete the checked garbage?" and asked[0][2] == "Delete"
    assert "Crash dumps" in asked[0][1] and "Trash" not in asked[0][1] and "password" in asked[0][1]
    monkeypatch.setattr(popups, "confirm", lambda *question: True)
    window.delete_button.click()
    assert not window.refresh_button.isEnabled() and not window.rows[1].isEnabled()
    wait(qapp, window)
    assert [place.key for place in removed[0]] == ["dumps"] and window.said == "Deleted."
    assert all(row.isEnabled() for row in window.rows)      # looked for anew
    window.close()


def test_the_notifications_open_button_starts_the_app(monkeypatch, tmp_path):
    """The hourly check opens the installed app itself, once a day (it was run.sh in a checkout)."""
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    monkeypatch.setattr(__main__, "find", lambda: [Garbage("trash", "Trash", tmp_path, "why", ["true"], size=NOTIFY_FROM)])
    monkeypatch.setattr(__main__, "notify", lambda text: "open")
    started = []
    monkeypatch.setattr(subprocess, "Popen", lambda command, **options: started.append((command, options["cwd"])))
    assert __main__.remind() == 0 and __main__.remind() == 0
    assert started == [([sys.executable, "-m", "garbage_remover"], ROOT)]
    assert state_file() == tmp_path / APP_ID / "notified.json" and state_file().is_file()
