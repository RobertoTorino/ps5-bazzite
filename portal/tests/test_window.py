# SPDX-License-Identifier: GPL-3.0-or-later
"""The portal window with the terminal, downloads and dialogs replaced by fakes."""

from __future__ import annotations

import json
import sys

from dataclasses import replace
from html import escape
from pathlib import Path, PurePosixPath

import pytest
from PyQt6.QtCore import QEventLoop, QTimer
from PyQt6.QtWidgets import QMessageBox

from ps5_portal import MANIFEST
from ps5_portal import main_window as mw
from ps5_portal.manifest import load
from ps5_portal.sources import Records, Sources
from ps5_core.updates import ReleaseInfo

YES, CANCEL = QMessageBox.StandardButton.Yes, QMessageBox.StandardButton.Cancel


class FakeSources(Sources):
    def __init__(self, work: Path):
        super().__init__(work)
        self.prepared: list[str] = []

    def prepare(self, entry):
        self.prepared.append(entry.key)
        folder = self.folder(entry)
        folder.mkdir(parents=True, exist_ok=True)
        return folder


@pytest.fixture
def launched(monkeypatch):
    calls = []
    monkeypatch.setattr(mw, "launch_in_terminal", lambda line, **kw: calls.append((line, kw["exit_file"])))
    return calls


@pytest.fixture
def window(qapp, home, settings_dir, tmp_path, launched):
    w = mw.MainWindow(load(MANIFEST), FakeSources(tmp_path / "work"), Records(tmp_path / "installed.json"))
    yield w
    w.close()


def wait_for(predicate, ms=5000):
    loop = QEventLoop()
    timer = QTimer()
    timer.timeout.connect(lambda: predicate() and loop.quit())
    timer.start(20)
    QTimer.singleShot(ms, loop.quit)
    loop.exec()
    timer.stop()
    return predicate()


def entry_of(window, key):
    return next(e for e in window.entries if e.key == key)


def menu_texts(window, key) -> list[str]:
    return [a.text() for a in window.tile_menu(entry_of(window, key)).actions() if not a.isSeparator()]


# No app of this suite opens two windows: the controller's entry gets a second one, as apps.toml may give any app.
WINDOWS = (("Open", "~/.local/bin/ps5-controller"), ("Firmware", "~/.local/bin/ps5-controller-firmware"))


def two_windows(entries):
    return [replace(e, launch=WINDOWS) if e.key == "controller" else e for e in entries]


def test_bazzite_test_first_without_uninstall(qapp, home, settings_dir, tmp_path, launched):
    window = mw.MainWindow(two_windows(load(MANIFEST)), FakeSources(tmp_path / "work"),
                           Records(tmp_path / "installed.json"))
    keys = list(window.states)
    assert keys[0] == "board"
    assert "Uninstall" not in menu_texts(window, "board")
    assert "Uninstall" in menu_texts(window, "fan")
    assert "Open" in menu_texts(window, "webcam")
    assert menu_texts(window, "controller")[:2] == ["Open", "Firmware"]               # two windows
    window.close()


def test_every_app_has_its_icon(qapp, home, settings_dir, tmp_path, launched):
    entries = load(MANIFEST)
    w = mw.MainWindow(entries, FakeSources(tmp_path / "work"), Records(tmp_path / "installed.json"))
    for key, state in w.states.items():
        assert (mw.APP_ICONS / f"{state.entry.key}.webp").is_file(), key       # a quickfix's tile: its app's icon
        assert state.has_icon, key
        assert not w.big.tiles[key].pixmap.isNull(), key
    w.close()


def test_the_quickfixes_are_tiles_of_their_own(window, home, launched, monkeypatch):
    """PS5 Quickfix: a tile per quickfix in System, none of its own (owner, 15-11-2026); each opens its quickfix,
    and the board warning names the quickfix that changes the board."""
    quickfixes = entry_of(window, "quickfix")
    tiles = [key for key in window.big.tiles if key.startswith("quickfix")]
    assert tiles == [f"quickfix/{h.key}" for h in quickfixes.quickfixes] and "quickfix" not in window.big.tiles
    assert {window.big.entries[key].category for key in tiles} == {"system"}
    tools, mapcount = window.states["quickfix/tools"], window.states["quickfix/mapcount"]
    assert tools.title == "Quickfix" and "Changes the board" not in tools.tooltip
    assert "Changes the board" in mapcount.tooltip and "sysctl.d" in mapcount.tooltip
    (home / ".local" / "bin" / "ps5-quickfix").write_text("#!/bin/sh\n")
    window.records.set("quickfix", quickfixes.tag)
    window.refresh()
    assert tools.status == mapcount.status == "Installed" and tools.opens
    assert menu_texts(window, "quickfix") == ["Open", "Reinstall", "Shortcut to Desktop"]   # no Uninstall: it comes
    # with the portal
    opened, asked = [], []
    monkeypatch.setattr(window, "open_app", lambda entry, command: opened.append((entry.name, command)))
    window.big.tiles["quickfix/tools"].click()
    assert opened == [("Quickfix", "~/.local/bin/ps5-quickfix tools")]
    monkeypatch.undo()
    monkeypatch.setattr(QMessageBox, "warning", lambda *a, **k: (asked.append(a[2]), CANCEL)[1])
    monkeypatch.setattr(mw.subprocess, "Popen", lambda *a, **k: pytest.fail("canceled: nothing starts"))
    window.big.tiles["quickfix/mapcount"].click()
    assert asked and "Game Memory Map changes the board" in asked[0]


def test_a_quickfixes_tile_installs_its_app(window, launched, monkeypatch, home):
    """Reinstall on a quickfix's tile reinstalls PS5 Quickfix: one install, recorded under the app's key."""
    (home / ".local" / "bin" / "ps5-quickfix").write_text("#!/bin/sh\n")
    window.refresh()
    tile = window.big.entries["quickfix/journal"]
    assert window.states["quickfix/journal"].reinstall                   # installed, but not by this portal
    monkeypatch.setattr(QMessageBox, "warning", lambda *a, **k: pytest.fail("installing changes nothing"))
    assert window.update_action(tile)
    assert wait_for(lambda: launched)
    assert window.pending.entry is entry_of(window, "quickfix")
    assert {window.states[k].status for k in window.states if k.startswith("quickfix/")} == {"Installing…"}


def test_open_menu_shows_each_window_icon(qapp, home, settings_dir, tmp_path, launched, monkeypatch):
    monkeypatch.setitem(mw.LAUNCH_ICON_FILES, ("controller", "Firmware"), "bluetooth")      # a window's own icon
    window = mw.MainWindow(two_windows(load(MANIFEST)), FakeSources(tmp_path / "work"),
                           Records(tmp_path / "installed.json"))
    actions = window.tile_menu(entry_of(window, "controller")).actions()[:2]
    assert [a.text() for a in actions] == ["Open", "Firmware"]
    assert all(not a.icon().isNull() for a in actions)
    assert actions[1].icon().cacheKey() != actions[0].icon().cacheKey()                   # its own, not the app's
    for (key, _label), name in mw.LAUNCH_ICON_FILES.items():
        if key in window.states:
            assert (mw.APP_ICONS / f"{name}.webp").is_file(), key
    window.close()


def test_an_app_without_an_icon_file_still_has_a_tile(qapp, home, settings_dir, tmp_path, launched, monkeypatch):
    monkeypatch.setattr(mw, "APP_ICONS", tmp_path / "no-icons")
    w = mw.MainWindow(load(MANIFEST), FakeSources(tmp_path / "work"), Records(tmp_path / "installed.json"))
    assert all(not state.has_icon for state in w.states.values())
    assert all(not tile.pixmap.isNull() for tile in w.big.tiles.values())      # the category's icon
    w.close()


def test_short_names_drop_the_suite_prefix(window):
    assert mw.short_name("PS5 Board Test") == "Board Test"
    assert mw.short_name("PS5 SFTP Manager") == "SFTP Manager"
    assert mw.short_name("RPCS3 Manager") == "RPCS3 Manager"
    assert window.states["fan"].title == "Fan Controller"
    assert "PS5 Fan Controller" in window.states["fan"].tooltip     # the full name on hover
    assert window.big.tiles["fan"].toolTip() == window.states["fan"].tooltip
    assert window.states["cec"].title == "CEC Manager"
    assert window.states["datstation"].title == "DatStation"


def test_a_short_name_from_apps_toml_is_the_tiles(qapp, home, settings_dir, tmp_path, launched):
    entries = [replace(e, short="Quiz") if e.key == "datstation" else e for e in load(MANIFEST)]
    w = mw.MainWindow(entries, FakeSources(tmp_path / "work"), Records(tmp_path / "installed.json"))
    assert w.states["datstation"].title == "Quiz"                            # apps.toml's short
    w.close()


def test_a_tile_opens_only_an_installed_program(qapp, home, settings_dir, tmp_path, launched, monkeypatch):
    entries = [replace(e, launch=()) if e.key == "fan" else e for e in load(MANIFEST)]
    w = mw.MainWindow(entries, FakeSources(tmp_path / "work"), Records(tmp_path / "installed.json"))
    webcam = w.states["webcam"]
    assert not webcam.opens and "Not installed" in webcam.tooltip
    for name in ("ps5-fan-controller", "ps5-webcam"):
        (home / ".local" / "bin" / name).write_text("#!/bin/sh\n")
    w.refresh()
    assert webcam.opens and "Press it to open it." in webcam.tooltip
    assert not w.states["fan"].opens                                   # not a program
    assert "Open" not in menu_texts(w, "fan")
    opened = []
    monkeypatch.setattr(w, "open_app", lambda entry, command: opened.append(command))
    monkeypatch.setattr(QMessageBox, "warning", lambda *a, **k: YES)
    w.big.tiles["webcam"].click()
    assert opened == ["~/.local/bin/ps5-webcam"]
    w.close()


def test_icon_is_greyed_until_installed(window, home):
    tile = window.big.tiles["overlay"]
    grey = tile.pixmap.cacheKey()
    assert grey == window.big.art("sustainable", "overlay", False).cacheKey()
    (home / ".local" / "bin" / "ps5-system-overlay").write_text("#!/bin/sh\n")
    window.refresh()
    assert tile.pixmap.cacheKey() == window.big.art("sustainable", "overlay", True).cacheKey() != grey


def test_an_app_that_changes_the_board_has_a_triangle(window, home):
    assert window.big.tiles["fan"].board                        # installed or not
    (home / ".local" / "bin" / "ps5-fan-controller").write_text("#!/bin/sh\n")
    window.records.set("fan", entry_of(window, "fan").tag)
    window.refresh()
    assert window.big.tiles["fan"].board and window.big.tiles["fan"].marker == ""
    assert not window.big.tiles["overlay"].board
    # On hover, what the app changes and how that is undone (apps.toml's board_change), in orange
    assert f"<p style='color:{mw.ORANGE};'><b>Changes the board.</b> " + \
        escape(entry_of(window, "fan").board_change) in window.states["fan"].tooltip
    assert "Changes the board." not in window.states["overlay"].tooltip


def test_states_follow_detection_and_records(window, home):
    state = window.states["fan"]
    assert state.status == "Not installed" and state.action == "Install"
    assert "Uninstall" in menu_texts(window, "fan")
    assert not [a for a in window.tile_menu(state.entry).actions() if a.text() == "Uninstall"][0].isEnabled()
    (home / ".local" / "bin" / "ps5-fan-controller").write_text("#!/bin/sh\n")
    window.refresh()
    assert state.status == "Reinstall needed" and state.action == "Reinstall"
    assert [a for a in window.tile_menu(state.entry).actions() if a.text() == "Uninstall"][0].isEnabled()
    window.records.set("fan", entry_of(window, "fan").tag)
    window.refresh()
    assert state.status == "Installed" and state.action == "Reinstall"
    window.records.set("fan", "fan-v0.0.9")
    window.refresh()
    assert state.status == "Update" and state.action == "Update"


def test_bazzite_test_has_only_reinstall(window, home):
    """With the arrow into a tray, as every app (owner, 14-10-2026), and the version it reinstalls."""
    state = window.states["board"]
    (home / ".local" / "bin" / "ps5-board-test").write_text("#!/bin/sh\n")
    window.records.set("board", state.entry.tag)
    window.refresh()
    assert state.action_tip == f"Reinstall PS5 Board Test v{state.entry.version}"
    assert menu_texts(window, "board") == ["Open", "Reinstall", "Shortcut to Desktop"]
    assert not state.reinstall
    window.records.set("board", "")                                      # not installed by the portal
    window.refresh()
    assert state.reinstall and window.big.tiles["board"].marker == "reinstall"


def test_board_change_needs_confirmation(window, launched, monkeypatch):
    asked = []
    monkeypatch.setattr(QMessageBox, "warning", lambda *a, **k: (asked.append(a[2]), CANCEL)[1])
    window.install(entry_of(window, "webcam"))
    assert asked and "changes the board." in asked[0]
    assert window.sources.prepared == [] and launched == []                 # canceled: nothing happens


def test_no_warning_for_board_test(window, launched, monkeypatch):
    monkeypatch.setattr(QMessageBox, "warning", lambda *a, **k: pytest.fail("no board warning expected"))
    window.install(window.entries[0])
    assert wait_for(lambda: launched)
    line, exit_file = launched[0]
    assert line.endswith("&& bash install.sh") and "local-board" not in line
    assert window.pending is not None and window.states["board"].status == "Installing…"
    assert window.big.tiles["board"].marker in ("installing", "updating")
    install = [a for a in window.tile_menu(entry_of(window, "fan")).actions() if a.text() == "Install"][0]
    assert not install.isEnabled()                                      # one action at a time


def test_install_success_records_tag(window, launched, monkeypatch, home):
    monkeypatch.setattr(QMessageBox, "warning", lambda *a, **k: YES)
    entry = entry_of(window, "fan")
    window.install(entry)
    assert wait_for(lambda: launched)
    _, exit_file = launched[0]
    (home / ".local" / "bin" / "ps5-fan-controller").write_text("#!/bin/sh\n")
    exit_file.write_text("0\n")
    old = window.sources.work / "fan-v0.0.9"                          # the release it updates from
    old.mkdir(parents=True)
    window._check_pending()
    assert window.pending is None
    assert window.records.get("fan") == entry.tag
    assert not old.exists() and window.sources.folder(entry).is_dir()      # only the installed release stays
    assert window.states["fan"].status == "Installed"


def test_failed_install_warns_and_records_nothing(window, launched, monkeypatch):
    monkeypatch.setattr(QMessageBox, "warning", lambda *a, **k: YES)
    entry = entry_of(window, "upscaler")
    window.install(entry)
    assert wait_for(lambda: launched)
    shown = []
    monkeypatch.setattr(QMessageBox, "warning", lambda *a, **k: shown.append(a[2]))
    launched[0][1].write_text("1\n")
    window._check_pending()
    assert window.records.get("upscaler") == "" and shown and "exit status 1" in shown[0]


def test_uninstall_forgets_release(window, launched, monkeypatch, home):
    entry = entry_of(window, "upscaler")
    (home / ".local" / "bin" / "ps5-upscaler").write_text("#!/bin/sh\n")
    window.records.set("upscaler", entry.tag)
    window.refresh()
    monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: YES)
    [a for a in window.tile_menu(entry).actions() if a.text() == "Uninstall"][0].trigger()
    assert wait_for(lambda: launched)
    line, exit_file = launched[0]
    assert line.endswith("&& bash install.sh --uninstall")
    exit_file.write_text("0\n")
    window._check_pending()
    assert window.records.get("upscaler") == ""
    assert not window.sources.folder(entry).exists()


def test_closed_terminal_can_be_abandoned(window, launched, monkeypatch):
    window.install(window.entries[0])
    assert wait_for(lambda: launched)
    monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: YES)
    window._on_refresh()
    assert window.pending is None
    assert [a for a in window.tile_menu(entry_of(window, "fan")).actions() if a.text() == "Install"][0].isEnabled()


def test_shell_line_quotes_folder():
    line = mw.shell_line(PurePosixPath("/tmp/a b"), ("bash x.sh", "bash y.sh"))
    assert line == "cd '/tmp/a b' && bash x.sh && bash y.sh"


def tab_text(window, category: str) -> str:
    return window.big.bar.tabText(window.big.categories.index(category))


def test_orange_dot_and_count_for_updates(window, home):
    for name in ("ps5-fan-controller", "ps5-upscaler"):
        (home / ".local" / "bin" / name).write_text("#!/bin/sh\n")
    window.records.set("fan", "fan-v0.0.9")              # older than the pin: an update
    window.records.set("upscaler", entry_of(window, "upscaler").tag)   # the pinned one
    window.refresh()
    assert window.states["fan"].update and window.big.tiles["fan"].marker == "update"
    assert not window.states["upscaler"].update
    assert "fan-v0.0.9" in window.states["fan"].tooltip
    assert window.big.notice.text() == "● 1 update" and window.big.notice.isVisibleTo(window.big)
    assert window.notice_lines == [("fan", "Fan Controller (Sustainable): update to v"
                                    f"{entry_of(window, 'fan').version}, installed from fan-v0.0.9")]
    assert [a.text() for a in window.notice_menu().actions()] == [window.notice_lines[0][1]]
    assert "HelixSR" not in window.big.notice.text()
    assert tab_text(window, "sustainable") == "Sustainable  ● 1"                # the count on its tab
    assert tab_text(window, "graphics") == "Graphics"
    bar = window.big.bar                                # orange, also on the open tab (owner, 02-12-2026)
    assert bar.currentIndex() == window.big.categories.index("sustainable") and f"color:{mw.RED};" in bar.styleSheet()
    window.records.set("fan", entry_of(window, "fan").tag)
    window.refresh()
    assert "color:white;" in bar.styleSheet()
    assert not window.states["fan"].update and window.big.notice.isHidden() and window.notice_lines == []
    assert tab_text(window, "sustainable") == "Sustainable"
    assert "No updates" in window.updates_button.toolTip()


def test_the_installed_line_counts_installed_of_listed(qapp, home, settings_dir, tmp_path, launched):
    """Installed apps: installed / listed, a withdrawn app not counted (owner, 21-10-2026)."""
    entries = [replace(e, withdrawn="test") if e.key == "sftp" else e for e in load(MANIFEST)]
    w = mw.MainWindow(entries, FakeSources(tmp_path / "work"), Records(tmp_path / "installed.json"))
    listed = len(entries) - 1
    assert w.big.installed.text() == f"0/{listed} installed"
    for name in ("ps5-fan-controller", "ps5-upscaler"):
        (home / ".local" / "bin" / name).write_text("#!/bin/sh\n")
    w.refresh()
    assert w.big.installed.text() == f"2/{listed} installed" and f"2 of the {listed} apps" in w.big.installed.toolTip()
    w.close()


def test_install_all_updates_one_after_the_other(window, launched, monkeypatch, home):
    """Install all updates: one question for every app the notice names (owner, 21-10-2026), with the board warning
    when one changes the board; then each in its own terminal, the next only when the one before ended (an installer
    waiting for the sudo password holds the batch); one message at the end names those that failed."""
    for name in ("ps5-fan-controller", "ps5-upscaler", "ps5-webcam"):
        (home / ".local" / "bin" / name).write_text("#!/bin/sh\n")
    window.records.set("fan", "fan-v0.0.9")                  # an update
    window.records.set("upscaler", "upscaler-v0.0.1")        # an update
    window.refresh()                                         # webcam: installed, not recorded: a reinstall
    keys = [entry.key for entry, _ in window.marked]
    assert set(keys) == {"fan", "upscaler", "webcam"}
    assert window.big.notice.text() == "● 2 updates, 1 reinstall"
    pill = window.updates_button
    assert pill.badge == "3" and pill.isEnabled() and "all 3" in pill.toolTip()
    asked = []
    monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: (asked.append(a[2]), CANCEL)[1])
    pill.click()
    assert "Install these 3 updates" in asked[0] and "change the board." in asked[0]   # webcam
    assert window.batch is None and launched == []                          # canceled: nothing happens
    monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: YES)
    monkeypatch.setattr(QMessageBox, "warning", lambda *a, **k: pytest.fail("one question only"))
    pill.click()
    assert wait_for(lambda: len(launched) == 1)
    assert window.sources.prepared == [keys[0]] and pill.badge == "1/3" and not pill.isEnabled()
    # Its installer waits for the password: no exit file yet, so the batch waits too.
    window._check_pending()
    assert window.pending is not None and len(launched) == 1
    launched[0][1].write_text("0\n")
    window._check_pending()
    assert wait_for(lambda: len(launched) == 2) and window.records.get(keys[0]) != ""
    launched[1][1].write_text("1\n")                          # a failure: the batch goes on
    window._check_pending()
    assert wait_for(lambda: len(launched) == 3) and pill.badge == "3/3"
    shown = []
    monkeypatch.setattr(QMessageBox, "warning", lambda *a, **k: shown.append(a[2]))
    launched[2][1].write_text("0\n")
    window._check_pending()
    assert window.batch is None and not window.busy() and window.sources.prepared == keys
    assert len(shown) == 1 and "1 of the 3 updates did not install" in shown[0] and "exit status 1" in shown[0]
    failed = entry_of(window, keys[1])
    assert failed.name in shown[0] and [e.key for e, _ in window.marked] == [keys[1]]
    assert pill.badge == "1" and pill.isEnabled() and "1 the notice names" in pill.toolTip()


def test_stop_waiting_ends_the_batch(window, launched, monkeypatch, home):
    for name in ("ps5-fan-controller", "ps5-upscaler"):
        (home / ".local" / "bin" / name).write_text("#!/bin/sh\n")
    window.records.set("fan", "fan-v0.0.9")
    window.records.set("upscaler", "upscaler-v0.0.1")
    window.refresh()
    monkeypatch.setattr(QMessageBox, "warning", lambda *a, **k: YES)
    asked = []
    monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: (asked.append(a[2]), YES)[1])
    window.install_all()
    assert wait_for(lambda: launched)
    window._on_refresh()                                     # its terminal was closed
    assert "The rest of the batch (1) is not installed then." in asked[-1]
    assert window.batch is None and window.pending is None and len(launched) == 1
    assert window.updates_button.badge == "2" and window.updates_button.isEnabled()


def test_install_all_apps_is_a_symbol_that_fills_the_open_category(window, launched, monkeypatch, qapp):
    """Install all apps (owner, 26-10-2026; in the header since the tabs went, 01-11-2026, a big symbol since
    05-11-2026, the number of apps of the open category not installed yet in its tooltip). A click installs them as
    one batch with one question; its badge shows the batch's progress; it is disabled once every app of the category
    is installed."""
    pill = window.apps_button
    expected = [e for e in window.entries if e.category == "sustainable"]
    assert window.shown_category() == "sustainable" and window.missing("sustainable") == expected
    assert pill.badge == "" and pill.toolTip().startswith("Install all apps.") and pill.isEnabled()
    assert f"all {len(expected)} apps on Sustainable" in pill.toolTip()
    asked = []
    monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: (asked.append(a[2]), CANCEL)[1])
    pill.click()
    assert f"Install these {len(expected)} apps on Sustainable" in asked[0] and "change the board." in asked[0]
    assert "Fan Controller" in asked[0] and "Upscaler" not in asked[0]
    assert window.batch is None and launched == []
    monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: YES)
    pill.click()
    assert wait_for(lambda: len(launched) == 1)
    assert window.sources.prepared == [expected[0].key]
    assert pill.badge == f"1/{len(expected)}" and not pill.isEnabled()
    assert window.updates_button.badge == "" and not window.updates_button.isEnabled()
    done: set[str] = set()                                   # some detect paths are under /opt: not writable here
    monkeypatch.setattr(mw, "is_installed", lambda entry: entry.key in done)
    for i, entry in enumerate(expected):
        launched[i][1].write_text("0\n")
        done.add(entry.key)
        window._check_pending()
        if i + 1 < len(expected):
            assert wait_for(lambda i=i: len(launched) == i + 2)
    assert window.batch is None and not window.busy()
    assert window.sources.prepared == [e.key for e in expected]
    assert pill.badge == "" and not pill.isEnabled()
    assert pill.toolTip() == "Install all apps. Every app on Sustainable is installed."
    window.big.bar.setCurrentIndex(window.big.categories.index("graphics"))
    assert pill.isEnabled() and "on Graphics" in pill.toolTip()
    window.big.bar.setCurrentIndex(0)
    pill.click()
    assert window.batch is None and len(launched) == len(expected)         # disabled: nothing happens


def test_no_updates_no_batch(window, launched):
    assert window.updates_button.badge == "" and not window.updates_button.isEnabled()
    assert "No updates" in window.updates_button.toolTip()
    window.install_all()
    assert window.batch is None and launched == []


def test_updates_outside_the_suite(window, home):
    """The update's dot on the app's tile, and its name on hover (owner, 16-12-2026: no text on a tile)."""
    from ps5_core import upstream
    helix = upstream.Outside("HelixSR", "1.8.1", "1.9.3", "2026-10-16", "https://x/v1.9.3",
                             "Get HelixSR… on the Setup page updates it.")
    upstream.publish("upscaler", [helix])
    upstream.publish("pcsx2", [upstream.Outside("PCSX2 nightly", "2.9.127", "2.9.128")])
    window.refresh()
    assert not hasattr(window.big, "outside")
    assert window.big.tiles["upscaler"].marker == ""                            # neither app is installed
    (home / ".local" / "bin" / "ps5-upscaler").write_text("#!/bin/sh\n")
    window.records.set("upscaler", entry_of(window, "upscaler").tag)
    window.refresh()
    assert window.big.notice.isHidden()                                         # the notice is the suite's updates
    tile = window.big.tiles["upscaler"]
    assert tile.marker == "update" and "HelixSR 1.9.3 is out" in tile.toolTip()
    assert not any("●" in tab_text(window, c) for c in window.big.categories)   # the dots are the suite's updates
    # Beside an update of the suite's own:
    (home / ".local" / "bin" / "ps5-fan-controller").write_text("#!/bin/sh\n")
    window.records.set("fan", "fan-v0.0.9")
    window.refresh()
    assert window.big.notice.text() == "● 1 update"
    assert window.big.tiles["fan"].marker == "update"
    # The app found nothing more to install; the portal sees it when its window is active again.
    upstream.publish("upscaler", [])
    window.show_notice(window.marked)
    assert tile.marker == "" and "is out" not in tile.toolTip()


def test_circular_arrow_and_count_for_reinstalls(window, home):
    # Installed but not recorded: by hand, or under an earlier key that RENAMED does not know (shadps4 became
    # shadps4-manager before RENAMED existed).
    for name in ("ps5-fan-controller", "ps5-upscaler"):
        (home / ".local" / "bin" / name).write_text("#!/bin/sh\n")
    window.records.set("upscaler", "upscaler-v0.0.1")                          # an update, for the count
    window.refresh()
    state = window.states["fan"]
    assert state.status == "Reinstall needed" and state.reinstall and not state.update
    assert "Reinstall needed" in state.tooltip and "version is unknown" in state.tooltip
    assert state.action_tip.startswith("Reinstall ") and window.big.tiles["fan"].marker == "reinstall"
    assert not window.states["upscaler"].reinstall and window.states["upscaler"].update
    assert window.big.notice.text() == "● 1 update, 1 reinstall"
    assert ("fan", "Fan Controller (Sustainable): reinstall needed, its version is unknown") in window.notice_lines
    window.records.remove("upscaler")
    (home / ".local" / "bin" / "ps5-upscaler").unlink()
    window.refresh()
    assert window.big.notice.text() == "● 1 reinstall"
    window.records.set("fan", entry_of(window, "fan").tag)
    window.refresh()
    assert not state.reinstall and state.status == "Installed" and window.big.notice.isHidden()


def test_not_installed_and_withdrawn_need_no_reinstall(qapp, home, settings_dir, tmp_path, launched):
    entries = [replace(e, withdrawn="test") if e.key == "fan" else e for e in load(MANIFEST)]
    w = mw.MainWindow(entries, FakeSources(tmp_path / "work"), Records(tmp_path / "installed.json"))
    (home / ".local" / "bin" / "ps5-fan-controller").write_text("#!/bin/sh\n")
    w.refresh()
    assert not w.states["fan"].reinstall                                # the portal removes it instead
    assert not w.states["overlay"].reinstall                             # not installed
    w.close()


def test_local_build_banner(qapp, home, settings_dir, tmp_path, launched, window):
    assert window.big.banner.isHidden()                         # a published release: no banner
    w = mw.MainWindow(load(MANIFEST), FakeSources(tmp_path / "work"), Records(tmp_path / "installed.json"),
                      local_build=Path("/home/me/ps5-bazzite-suite"))
    assert not w.big.banner.isHidden()
    assert "checkout /home/me/ps5-bazzite-suite" in w.big.banner.text()
    w.close()


def portal_window(tmp_path, release):
    return mw.MainWindow(load(MANIFEST), FakeSources(tmp_path / "work"), Records(tmp_path / "installed.json"),
                         portal_check=lambda: release)


def test_newer_portal_release_is_offered(qapp, home, settings_dir, tmp_path, launched, monkeypatch):
    """The orange banner beside the category strip (owner, 04-11-2026, as the earlier implementation's portal); a
    click on it updates the portal, as Y does."""
    release = ReleaseInfo(version="99.0.0", tag="portal-v99.0.0", url="https://example.invalid/r", published="2030-01-01")
    w = portal_window(tmp_path, release)
    banner = w.big.update_banner
    assert wait_for(lambda: not banner.isHidden())
    assert banner.text() == "UPDATE AVAILABLE, PRESS Y TO UPDATE"
    assert "Portal 99.0.0 is available. Released 2030-01-01." in banner.toolTip() and "Press Y" in banner.toolTip()
    assert banner in w.big.controls                                     # the focus reaches it, Enter presses it
    started = []
    monkeypatch.setattr(w, "install_portal_update", lambda: started.append(1))
    banner.click()
    assert started == [1]
    w._gamepad_action("update")                                         # Y, on any tile or none
    assert started == [1]                                               # not while the window is not active
    monkeypatch.setattr(mw.QApplication, "activeWindow", staticmethod(lambda: w))
    w._gamepad_action("update")
    assert started == [1, 1]
    w.close()


def test_a_new_build_of_this_version_is_offered(qapp, home, settings_dir, tmp_path, launched):
    """A release built again under the portal's own version (owner, 03-11-2026): offered when its tarball's sha256
    differs from the build this portal came from; not from a checkout, not for the same build."""
    from ps5_portal import __version__
    from ps5_portal.portal_update import PortalUpdate
    same = ReleaseInfo(version=__version__, tag=f"portal-v{__version__}", url="https://example.invalid/r")
    update = PortalUpdate(same, [], "a" * 64)
    for build, shown in ((None, False), ("a" * 64, False), ("b" * 64, True), ("", True)):
        w = mw.MainWindow(load(MANIFEST), FakeSources(tmp_path / "work"), Records(tmp_path / "installed.json"),
                          portal_check=lambda: update, build=build)
        assert wait_for(lambda w=w: not w.portal_checker.running, 3000)
        assert w.big.update_banner.isHidden() is not shown, build
        if shown:
            assert w.big.update_banner.toolTip().startswith(f"Portal {__version__}: a new build of this version.")
        w.close()
    w = mw.MainWindow(load(MANIFEST), FakeSources(tmp_path / "work"), Records(tmp_path / "installed.json"),
                      portal_check=lambda: PortalUpdate(same, [], ""), build="b" * 64)   # no SHA256SUMS: no offer
    assert wait_for(lambda: not w.portal_checker.running, 3000) and w.big.update_banner.isHidden()
    w.close()


def test_a_download_counts_its_megabytes(window, tmp_path):
    """The tile says how far a download is (owner, 03-11-2026: Downloading… for a 90 MB release looked like a hang):
    the part file's size, read every PROGRESS_MS while the job runs."""
    entry = entry_of(window, "fan")
    part = tmp_path / "work" / f".{entry.tag}.part" / entry.asset
    window._job = (entry, "install")
    window.refresh()
    assert window.states["fan"].busy == "Downloading…"
    part.parent.mkdir(parents=True)
    with part.open("wb") as fh:
        fh.truncate(40_000_000)
    window.refresh()
    assert window.states["fan"].busy == "Downloading… 40 MB"
    window._job = None
    window.refresh()
    assert window.states["fan"].busy == ""


def test_the_exit_asks_nothing(window, monkeypatch):
    """Escape (B) and the close symbol close the portal without a question (owner, 12-11-2026). Only while a download
    or an install runs they ask, No the default, and say what exiting does to it."""
    closed, asked = [], []
    window.close = lambda: closed.append(1)
    answer = [QMessageBox.StandardButton.No]
    monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: (asked.append(a), answer[0])[1])
    window.escape()
    assert closed == [1] and asked == [] and window.exit_confirmed
    window.close_button.click()
    assert closed == [1, 1] and asked == []
    window.big.show_settings(True)
    window.escape()                                             # on the Settings page B goes back ...
    assert closed == [1, 1] and not window.big.in_settings()
    window.big.show_settings(True)
    window.close_button.click()                                 # ... and the close symbol closes
    assert closed == [1, 1, 1]
    window.big.show_settings(False)
    window._job = (entry_of(window, "fan"), "install")
    window.escape()
    assert closed == [1, 1, 1] and asked[-1][2] == mw.EXIT_QUESTION + "\n\nThe download stops."
    assert asked[-1][3] == QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
    assert asked[-1][4] == QMessageBox.StandardButton.No
    answer[0] = YES
    window.close_button.click()
    assert closed == [1, 1, 1, 1] and len(asked) == 2
    window._job = None


def test_the_desktops_close_asks_only_while_something_runs(window, monkeypatch):
    from PyQt6.QtGui import QCloseEvent
    asked = []
    monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: (asked.append(a), QMessageBox.StandardButton.No)[1])
    window._job = (entry_of(window, "fan"), "install")
    event = QCloseEvent()
    monkeypatch.setattr(event, "spontaneous", lambda: True)
    window.closeEvent(event)
    assert asked and not event.isAccepted()
    asked.clear()
    window._job = None
    event = QCloseEvent()
    monkeypatch.setattr(event, "spontaneous", lambda: True)
    window.closeEvent(event)                                    # Alt+F4 with nothing running: no question
    assert asked == [] and event.isAccepted()


def test_a_shortcut_starts_its_program(window, monkeypatch):
    """The header's shortcuts (owner, 12-11-2026): the file manager, Steam, Discord, YouTube and Twitch in Brave
    Browser, GitHub, and the desktop's Bluetooth, network, sound and display settings, and its screenshot app (owner,
    02-12-2026). One whose program is missing says what is needed and starts nothing."""
    from ps5_portal import shortcuts
    started, raised, said = [], [], []
    window.launch = lambda argv: (started.append(argv), True)[1]
    monkeypatch.setattr(window.raiser, "bring_to_front", lambda ids, pids=(): raised.append(tuple(ids)))
    monkeypatch.setattr(QMessageBox, "information", lambda *a, **k: said.append(a[2]))
    monkeypatch.setattr(QMessageBox, "critical", lambda *a, **k: said.append(a[2]))
    monkeypatch.setattr(shortcuts.shutil, "which", lambda name: f"/usr/bin/{name}")
    flatpaks = [0]
    monkeypatch.setattr(shortcuts.subprocess, "run",
                        lambda argv, **kw: shortcuts.subprocess.CompletedProcess(argv, flatpaks[0], "", ""))
    for button in window.shortcut_buttons:
        button.click()
    assert started == [["xdg-open", str(Path.home())], ["steam"],
                       ["flatpak", "run", "com.brave.Browser", "--start-maximized", "https://discord.com/app"],
                       ["flatpak", "run", "com.brave.Browser", "--start-maximized", "https://www.youtube.com/"],
                       ["flatpak", "run", "com.brave.Browser", "--start-maximized", "https://www.twitch.tv/"],
                       ["xdg-open", "https://github.com/"],
                       ["systemsettings", "kcm_bluetooth"], ["systemsettings", "kcm_networkmanagement"],
                       ["systemsettings", "kcm_pulseaudio"], ["systemsettings", "kcm_kscreen"], ["spectacle"]]
    assert raised[1] == ("steam",) and raised[-1] == ("org.kde.spectacle",) and len(raised) == 11 and said == []
    started.clear()
    flatpaks[0] = 1                                             # Brave Browser is not installed
    window.youtube_button.click()
    assert started == [] and "Brave Browser is required" in said[-1]
    window.discord_button.click()
    assert started == [] and "to open Discord" in said[-1]
    window.twitch_button.click()
    assert started == [] and "to open Twitch" in said[-1]
    monkeypatch.setattr(shortcuts.shutil, "which", lambda name: None)
    window.steam_button.click()
    window.bluetooth_button.click()
    assert started == [] and "Steam is not installed" in said[-2] and "Bluetooth settings" in said[-1]
    window.github_button.click()
    assert started == [] and "GitHub could not be opened" in said[-1]
    window.volume_button.click()
    window.screen_button.click()
    assert started == [] and "sound settings" in said[-2] and "display settings" in said[-1]
    window.screenshot_button.click()
    assert started == [] and "No screenshot app could be found" in said[-1]
    monkeypatch.setattr(shortcuts.shutil, "which", lambda name: f"/usr/bin/{name}")
    window.launch = lambda argv: False
    window.files_button.click()
    assert "could not be started" in said[-1]


def test_a_key_for_each_controller_action(window, monkeypatch):
    """Steam's desktop layout turns a pad's buttons into keys (owner, 05-11-2026): U, S, K and M do what Y, ☰, R3 and
    X do, for the buttons it gives no key of their own."""
    done = []
    monkeypatch.setattr(window, "act", done.append)
    for shortcut in window.action_shortcuts:
        shortcut.activated.emit()
    assert [s.key().toString() for s in window.action_shortcuts] == ["U", "S", "K", "M"]
    assert done == ["update", "settings", "keyboard", "menu"]
    assert sorted(mw.ACTION_KEYS.values()) == ["keyboard", "menu", "settings", "update"]


def test_the_s_key_opens_the_settings(window):
    window.act("settings")
    assert window.big.in_settings()
    window.act("settings")
    assert not window.big.in_settings()


def test_the_arrow_keys_move_between_a_questions_buttons(window, qapp):
    """With Steam's desktop layout a controller is the arrow keys and Enter: Qt's questions take them as they are."""
    from PyQt6.QtCore import Qt
    from PyQt6.QtTest import QTest
    box = QMessageBox(QMessageBox.Icon.Question, "Portal", mw.EXIT_QUESTION,
                      QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No, window)
    box.setDefaultButton(QMessageBox.StandardButton.No)
    box.show()
    qapp.processEvents()
    no, yes = box.button(QMessageBox.StandardButton.No), box.button(QMessageBox.StandardButton.Yes)
    no.setFocus()
    qapp.processEvents()
    for key, now in ((Qt.Key.Key_Left, yes), (Qt.Key.Key_Right, no), (Qt.Key.Key_Up, yes)):
        QTest.keyClick(qapp.focusWidget(), key)
        qapp.processEvents()
        assert qapp.focusWidget() is now
    clicked = []
    box.buttonClicked.connect(clicked.append)
    QTest.keyClick(yes, Qt.Key.Key_Return)                              # Enter (A) presses the focused button
    assert clicked == [yes]
    box.close()


@pytest.mark.parametrize("release", [ReleaseInfo(version="0.0.1", tag="portal-v0.0.1"),
                                     ReleaseInfo(error="no connection (offline)"), ReleaseInfo()])
def test_no_portal_offer_when_not_newer_or_offline(qapp, home, settings_dir, tmp_path, launched, release):
    w = portal_window(tmp_path, release)
    assert wait_for(lambda: not w.portal_checker.running, 3000)
    assert w.big.update_banner.isHidden() and w.portal_update is None
    w.close()


def test_tiles_flow_in_file_order(window, qapp):
    window.show()
    big = window.big
    for category in ("sustainable", "gaming"):
        big.bar.setCurrentIndex(big.categories.index(category))
        tiles = [big.tiles[e.key] for e in window.entries if e.category == category]
        for width in (1400, 700, 1400):
            window.resize(width, 900)
            qapp.processEvents()
            columns = big.columns[category]
            grid = big.grids[category]
            places = [grid.getItemPosition(grid.indexOf(tile))[:2] for tile in tiles]
            assert places == [(i // columns, i % columns) for i in range(len(tiles))], width   # file order, by rows


def test_a_category_per_tab_in_order(window):
    assert [window.big.bar.tabText(i) for i in range(window.big.bar.count())] == [
        "Sustainable", "Graphics", "System", "Management", "Gaming", "Development"]     # Development last, no action tab
    assert window.big.categories == ["sustainable", "graphics", "system", "management", "gaming", "development"]
    for key, tile in window.big.tiles.items():
        inside = [c for c, grid in window.big.grids.items() if grid.indexOf(tile) >= 0]
        assert inside in ([window.states[key].entry.category], []), key    # laid out once its category opens
    assert {k for k, s in window.states.items() if s.entry.category == "graphics"} == {"upscaler"}
    assert window.big.bar.currentIndex() == 0                               # the first category, the first time


def test_bazzite_test_is_the_first_tile_on_sustainable(window):
    """Board Test is pinned as the first tile on Sustainable (owner, 20-10-2026)."""
    assert window.big.current_tiles()[0] is window.big.tiles["board"]
    assert window.big.grids["sustainable"].itemAtPosition(0, 0).widget() is window.big.tiles["board"]


def test_the_portal_always_opens_on_the_first_category(qapp, home, settings_dir, tmp_path, launched):
    """Whatever category was open last (owner, 20-10-2026)."""
    w = mw.MainWindow(load(MANIFEST), FakeSources(tmp_path / "work"), Records(tmp_path / "installed.json"))
    w.big.bar.setCurrentIndex(w.big.categories.index("gaming"))
    w.close()
    again = mw.MainWindow(load(MANIFEST), FakeSources(tmp_path / "work"), Records(tmp_path / "installed.json"))
    assert again.big.bar.currentIndex() == 0 and again.big.current_category() == "sustainable"
    again.close()


def test_a_line_of_the_notice_goes_to_the_tile_of_its_app(window, home, qapp):
    window.show()
    qapp.processEvents()
    (home / ".local" / "bin" / "ps5-rpcs3-manager").write_text("#!/bin/sh\n")
    window.records.set("rpcs3", "rpcs3-v0.0.1")
    window.refresh()
    assert window.notice_lines[0][0] == "rpcs3" and "RPCS3 Manager (Gaming)" in window.notice_lines[0][1]
    window.notice_menu().actions()[0].trigger()
    assert window.big.current_category() == "gaming" and window.focusWidget() is window.big.tiles["rpcs3"]
    window.show_app("board")                                                    # on Sustainable
    assert window.big.current_category() == "sustainable" and window.focusWidget() is window.big.tiles["board"]


def test_the_development_tab_holds_only_the_dashboards_tile(window):
    """The Development tab (owner, 05-12-2026): one tile, Development Board, that starts Nexus Dashboard. It is not an
    app: no state, no menu, no update, and no app of the manifest is on it."""
    assert "package" not in window.states                         # Nexus Deps, a Nexus app since 07-11-2026
    assert not [e for e in window.tile_entries if e.category == "development"]
    assert window.big.bar.tabToolTip(window.big.categories.index("system")) == mw.CATEGORY_HINTS["system"]
    window.big.bar.setCurrentIndex(window.big.categories.index("development"))
    assert window.big.current_tiles() == [window.big.dashboard]
    assert window.big.dashboard not in window.big.tiles.values()
    assert window.big.dashboard.name == "Development Board"
    assert window.big.hint.full == "Dashboard for development only."
    assert window.big.bar.tabToolTip(window.big.categories.index("development")) == \
        mw.CATEGORY_HINTS["development"]
    window.big.dashboard.setFocus()
    assert window.big.focused_tile() is None                       # Y and M have no app to act on
    window.act("menu")
    assert not window.apps_button.isEnabled()                      # no app to install on the tab


def test_the_dashboards_tile_without_its_launcher(qapp, home, settings_dir, tmp_path, launched, monkeypatch):
    """Without Nexus Dashboard's launcher the tile is gray, and a press says how to install it."""
    monkeypatch.delenv("XDG_BIN_HOME", raising=False)
    started, told = [], []
    w = mw.MainWindow(load(MANIFEST), FakeSources(tmp_path / "work"), Records(tmp_path / "installed.json"),
                      launch=lambda argv: (started.append(argv), True)[1])
    monkeypatch.setattr(mw.QMessageBox, "information", lambda *a, **k: told.append(a[2]))
    assert w.big.dashboard.toolTip() == mw.DASHBOARD_MISSING
    w.big.dashboard.click()
    assert told == [mw.DASHBOARD_MISSING] and started == []
    w.close()


def test_the_dashboards_tile_starts_its_launcher(qapp, home, settings_dir, tmp_path, launched, monkeypatch):
    """With the launcher dev/dash/install.sh writes, a press starts it and brings its window to the front."""
    monkeypatch.delenv("XDG_BIN_HOME", raising=False)
    launcher = home / ".local" / "bin" / mw.DASHBOARD_LAUNCHER
    launcher.write_text("#!/bin/sh\n")
    launcher.chmod(0o755)
    started, raised = [], []
    w = mw.MainWindow(load(MANIFEST), FakeSources(tmp_path / "work"), Records(tmp_path / "installed.json"),
                      launch=lambda argv: (started.append(argv), True)[1])
    monkeypatch.setattr(w.raiser, "bring_to_front", lambda ids, pids=(): raised.append(tuple(ids)))
    w.refresh()
    assert w.big.dashboard.toolTip() == mw.DASHBOARD_FOUND
    w.big.bar.setCurrentIndex(w.big.categories.index("development"))
    w.big.dashboard.setFocus()
    w.act("accept")                                               # A or Enter, as on an app's tile
    assert started == [[str(launcher)]] and raised == [(mw.DASHBOARD_LAUNCHER,)]
    w.close()


def test_no_category_without_its_apps(qapp, home, settings_dir, tmp_path, launched):
    entries = [e for e in load(MANIFEST) if e.category != "gaming"]
    w = mw.MainWindow(entries, FakeSources(tmp_path / "work"), Records(tmp_path / "installed.json"))
    assert w.big.categories == ["sustainable", "graphics", "system", "management", "development"]
    w.close()


def test_portal_offer_names_the_app_updates(qapp, home, settings_dir, tmp_path, launched):
    from ps5_portal.portal_update import AppChange, PortalUpdate
    release = ReleaseInfo(version="99.0.0", tag="portal-v99.0.0", url="https://example.invalid/r", published="2030-01-01")
    update = PortalUpdate(release, [AppChange("PS5 Upscaler Manager", "0.1.0", "0.1.1"),
                                    AppChange("PS5 Fan Controller", "0.1.0", "0.1.1")])
    w = portal_window(tmp_path, update)
    assert wait_for(lambda: not w.big.update_banner.isHidden())
    tip = w.big.update_banner.toolTip()
    assert tip.startswith("Portal 99.0.0: updates Upscaler Manager and Fan Controller.")
    assert "App updates come with the portal" in tip and "PS5 Fan Controller: 0.1.0 → 0.1.1" in tip
    w.close()
    same = portal_window(tmp_path, PortalUpdate(release, []))
    assert wait_for(lambda: not same.big.update_banner.isHidden())
    assert "same app versions" in same.big.update_banner.toolTip()
    same.close()


def _portal_tarball(folder: Path, tag: str) -> Path:
    import tarfile
    source = folder / "src" / tag
    source.mkdir(parents=True)
    (source / "install.sh").write_text("#!/bin/sh\n")
    archive = folder / f"{tag}.tar.gz"
    with tarfile.open(archive, "w:gz") as tar:
        tar.add(source, arcname=tag)
    return archive


def test_y_downloads_checks_and_installs_the_portal_then_restarts(qapp, home, settings_dir, tmp_path, launched,
                                                                  monkeypatch):
    """Y (or a right click, or the banner) while a newer portal is out (owner, 04-11-2026, as the earlier
    implementation's portal): its tarball downloaded and checked, unpacked with the tarball beside it (install.sh
    records the build), its install.sh run in a terminal, and the new portal started when that ended well."""
    import hashlib
    import shutil
    from ps5_portal.portal_update import PortalUpdate
    tag = "portal-v99.0.0"
    archive = _portal_tarball(tmp_path, tag)
    sha = hashlib.sha256(archive.read_bytes()).hexdigest()
    started = []
    w = mw.MainWindow(load(MANIFEST), FakeSources(tmp_path / "work"), Records(tmp_path / "installed.json"),
                      launch=lambda argv: (started.append(argv), True)[1])
    asked = []
    w.sources.download = lambda url, dest: (asked.append(url), shutil.copy(archive, dest))
    w._portal_checked(PortalUpdate(ReleaseInfo("99.0.0", tag, "https://example.invalid/r"), [], sha))
    monkeypatch.setattr(mw.QApplication, "activeWindow", staticmethod(lambda: w))
    w.pending = object()                                     # an app installs: the portal waits for it
    told = []
    monkeypatch.setattr(mw.QMessageBox, "information", lambda *a, **k: told.append(a[2]))
    w._gamepad_action("update")
    assert told == [mw.WAIT_UPDATE] and asked == []
    w.pending = None
    w._gamepad_action("update")
    assert w.portal_stage == "download" and w.busy()
    assert wait_for(lambda: w.portal_stage == "install")
    assert asked == [f"{w.sources.repo_url}/releases/download/{tag}/{tag}.tar.gz"]    # its sha256 was known
    folder = w.portal_work() / tag
    assert (folder / "install.sh").is_file() and (w.portal_work() / f"{tag}.tar.gz").is_file()
    line, exit_file = launched[-1]
    assert line == f"cd {folder} && ./install.sh"
    assert w.big.update_banner.text() == "INSTALLING THE UPDATE…"
    exit_file.write_text("0\n")
    w._check_portal_install()
    assert started == [["sh", "-c", 'sleep 1; exec "$0"', str(home / ".local" / "bin" / "ps5-bazzite-suite")]]
    w.close()


def test_a_portal_update_that_fails_says_so(qapp, home, settings_dir, tmp_path, launched, monkeypatch):
    import shutil
    from ps5_portal.portal_update import PortalUpdate
    tag = "portal-v99.0.0"
    archive = _portal_tarball(tmp_path, tag)
    w = mw.MainWindow(load(MANIFEST), FakeSources(tmp_path / "work"), Records(tmp_path / "installed.json"),
                      launch=lambda argv: True)
    w.sources.download = lambda url, dest: shutil.copy(archive, dest)
    w._portal_checked(PortalUpdate(ReleaseInfo("99.0.0", tag, "https://example.invalid/r"), [], "0" * 64))
    errors = []
    monkeypatch.setattr(mw.QMessageBox, "critical", lambda *a, **k: errors.append(a[2]))
    w.portal_update_action()
    assert wait_for(lambda: not w.portal_stage)
    assert "does not match its checksum" in errors[0] and launched == []
    assert w.big.update_banner.text() == "UPDATE AVAILABLE, PRESS Y TO UPDATE"   # Y tries again
    w.portal_update = PortalUpdate(w.portal_update.release, [], "")         # the sha256 from SHA256SUMS then
    sums = tmp_path / "SHA256SUMS"
    import hashlib
    sums.write_text(f"{hashlib.sha256(archive.read_bytes()).hexdigest()}  {tag}.tar.gz\n")
    w.sources.download = lambda url, dest: shutil.copy(sums if url.endswith("SHA256SUMS") else archive, dest)
    w.portal_update_action()
    assert wait_for(lambda: w.portal_stage == "install")
    warned = []
    monkeypatch.setattr(mw.QMessageBox, "warning", lambda *a, **k: warned.append(a[2]))
    launched[-1][1].write_text("1\n")
    w._check_portal_install()
    assert "exit status 1" in warned[0] and not w.portal_stage and not w.big.update_banner.isHidden()
    w.close()


def icons_window(tmp_path, desktop, names=("ps5-cec-manager.desktop", "ps5-fan-controller.desktop")):
    menu = tmp_path / "applications"
    menu.mkdir(exist_ok=True)
    for name in ("ps5-bazzite-suite.desktop", *names):
        (menu / name).write_text("[Desktop Entry]\n")
        (desktop / name).write_text("[Desktop Entry]\n")
    return mw.MainWindow(load(MANIFEST), FakeSources(tmp_path / "work"), Records(tmp_path / "installed.json"),
                         desktop=desktop, menu=menu)


def test_first_start_asks_about_app_icons(qapp, home, settings_dir, tmp_path, launched, desktop, monkeypatch):
    asked = []
    monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: (asked.append(a[2]),
                                                                  QMessageBox.StandardButton.No)[1])
    w = icons_window(tmp_path, desktop)
    w.settle_icons()
    assert len(asked) == 1 and "Keep the app icons on the Desktop?" in asked[0]
    assert sorted(p.name for p in desktop.iterdir()) == ["ps5-bazzite-suite.desktop"]     # the portal's stays
    assert not w.icons_box.isChecked()
    w.settle_icons()
    assert len(asked) == 1                                                                   # asked once
    w.icons_box.setChecked(True)
    assert (desktop / "ps5-cec-manager.desktop").is_file() and (desktop / "ps5-fan-controller.desktop").is_file()
    w.close()


def test_keeping_the_icons(qapp, home, settings_dir, tmp_path, launched, desktop, monkeypatch):
    monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: YES)
    w = icons_window(tmp_path, desktop)
    w.settle_icons()
    assert w.icons_box.isChecked() and (desktop / "ps5-cec-manager.desktop").is_file()
    w.close()


def test_no_question_without_app_icons(qapp, home, settings_dir, tmp_path, launched, desktop, monkeypatch):
    monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: pytest.fail("nothing to ask"))
    w = icons_window(tmp_path, desktop, names=())
    w.settle_icons()
    assert not w.icons_box.isChecked()
    w.close()


def test_an_install_with_icons_off_removes_the_new_icon(qapp, home, settings_dir, tmp_path, launched, desktop,
                                                        monkeypatch):
    monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: QMessageBox.StandardButton.No)
    w = icons_window(tmp_path, desktop, names=("ps5-controller.desktop", "ps5-fan-controller.desktop"))
    w.settle_icons()
    entry = next(e for e in w.entries if e.key == "controller")         # an app that does not change the board
    w.install(entry)
    assert wait_for(lambda: launched)
    (desktop / "ps5-controller.desktop").write_text("[Desktop Entry]\n")                    # the installer's icon
    launched[0][1].write_text("0\n")
    w._check_pending()
    assert not (desktop / "ps5-controller.desktop").exists() and (desktop / "ps5-bazzite-suite.desktop").exists()
    w.close()


def test_a_shortcut_to_desktop_stays_with_icons_off(qapp, home, settings_dir, tmp_path, launched, desktop,
                                                     monkeypatch):
    """A tile's menu puts one app on the Desktop (owner, 02-12-2026), apart from the "Icons on Desktop" pill: off,
    the portal leaves the shortcut. Once there, the entry is grayed out. The app's removal takes it along."""
    monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: QMessageBox.StandardButton.No)
    w = icons_window(tmp_path, desktop)
    menu = tmp_path / "applications"
    (menu / "ps5-cec-manager.desktop").write_text(
        f"[Desktop Entry]\nName=PS5 CEC Manager\nExec={home}/.local/bin/ps5-cec-manager\n")
    (home / ".local" / "bin" / "ps5-cec-manager").write_text("#!/bin/sh\n")
    entry = entry_of(w, "cec")
    w.records.set("cec", entry.tag)
    w.refresh()
    w.settle_icons()
    assert not (desktop / "ps5-cec-manager.desktop").exists()
    shortcut = lambda: [a for a in w.tile_menu(entry).actions() if a.text() == "Shortcut to Desktop"][0]  # noqa: E731
    assert shortcut().isEnabled()
    shortcut().trigger()
    assert (desktop / "ps5-cec-manager.desktop").is_file() and not shortcut().isEnabled()
    w.settle_icons()                                            # the next start: the pill is off
    w.icons_box.setChecked(True)
    w.icons_box.setChecked(False)
    assert (desktop / "ps5-cec-manager.desktop").is_file()
    monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: YES)
    w.uninstall(entry)
    assert wait_for(lambda: launched)
    launched[-1][1].write_text("0\n")
    w._check_pending()
    assert not (desktop / "ps5-cec-manager.desktop").exists() and w.kept_shortcuts() == ()
    w.close()


def _withdrawn_window(home, tmp_path, installed: bool):
    entries = [replace(e, withdrawn="Privacy: shows the account ID.") if e.key == "upscaler" else e
               for e in load(MANIFEST)]
    if installed:
        (home / ".local" / "bin" / "ps5-upscaler").write_text("#!/bin/sh\n")
    return mw.MainWindow(entries, FakeSources(tmp_path / "work"), Records(tmp_path / "installed.json"))


def test_a_withdrawn_app_is_not_available(qapp, home, settings_dir, tmp_path, launched, monkeypatch):
    w = _withdrawn_window(home, tmp_path, installed=False)
    try:
        state = w.states["upscaler"]
        tile = w.big.tiles["upscaler"]
        assert state.status == "App not available" and "App not available" in tile.toolTip()
        assert tile.marker == "" and not tile.board             # the gray icon says enough (owner, 16-12-2026)
        assert tile.pixmap.cacheKey() == w.big.art(state.entry.category, "upscaler", False).cacheKey()
        install = [a for a in w.tile_menu(state.entry).actions() if a.text() == "Install"][0]
        assert not install.isEnabled() and "Privacy: shows the account ID." in install.toolTip()
        assert "It cannot be installed." in state.tooltip
        assert w.states["fan"].status != "App not available"
        w.remove_withdrawn()                                # not installed: nothing to remove
        assert launched == []
        w.big.tiles["upscaler"].click()                     # nothing to open or install
        assert launched == [] and w.sources.prepared == []
    finally:
        w.close()


def test_the_portal_removes_a_withdrawn_app(qapp, home, settings_dir, tmp_path, launched, monkeypatch):
    told = []
    monkeypatch.setattr(QMessageBox, "information", lambda *a, **k: told.append(a[2]))
    w = _withdrawn_window(home, tmp_path, installed=True)
    try:
        assert wait_for(lambda: launched)                   # at start, after telling why
        assert told and "is not available anymore" in told[0] and "Privacy: shows the account ID." in told[0]
        line, exit_file = launched[0]
        assert line.endswith("&& bash install.sh --uninstall")
        state = w.states["upscaler"]
        assert not state.opens and not state.update          # no opening, no update
        (home / ".local" / "bin" / "ps5-upscaler").unlink()
        exit_file.write_text("0\n")
        w._check_pending()
        assert state.status == "App not available" and "It cannot be installed." in state.tooltip
        w.remove_withdrawn()
        assert len(launched) == 1 and len(told) == 1        # removed: not again
    finally:
        w.close()


def test_a_withdrawn_app_that_could_not_be_removed_stays_removable(qapp, home, settings_dir, tmp_path, launched,
                                                                     monkeypatch):
    monkeypatch.setattr(QMessageBox, "information", lambda *a, **k: None)
    warned = []
    monkeypatch.setattr(QMessageBox, "warning", lambda *a, **k: warned.append(a[2]))
    w = _withdrawn_window(home, tmp_path, installed=True)
    try:
        assert wait_for(lambda: launched)
        launched[0][1].write_text("1\n")
        w._check_pending()
        assert warned and "exit status 1" in warned[0]
        state = w.states["upscaler"]
        uninstall = [a for a in w.tile_menu(state.entry).actions() if a.text() == "Uninstall"][0]
        assert uninstall.isEnabled()                        # the user can try again by hand
        assert "The portal removes it from the system." in state.tooltip
        assert len(launched) == 1                           # tried once per start, not in a loop
    finally:
        w.close()


def _installed(tmp_path, version: str) -> Path:
    link = tmp_path / "opt" / "ps5-bazzite-suite"
    link.mkdir(parents=True, exist_ok=True)
    (link / "VERSION").write_text(version + "\n")
    return link


def test_restart_into_a_portal_installed_meanwhile(qapp, home, settings_dir, tmp_path, launched, monkeypatch):
    started = []
    link = _installed(tmp_path, mw.__version__)
    w = mw.MainWindow(load(MANIFEST), FakeSources(tmp_path / "work"), Records(tmp_path / "installed.json"),
                      installed=link, launch=lambda argv: (started.append(argv), True)[1])
    assert w.restart_button.isHidden()                                      # the one installed is this one
    w._portal_checked(ReleaseInfo("99.0.0", "portal-v99.0.0", "https://example.invalid", "2026-10-14"))
    assert not w.big.update_banner.isHidden()
    _installed(tmp_path, "99.0.0")                                           # its install.sh ran in a terminal
    w.refresh()
    assert w.restart_button.text() == "● Restart: portal 99.0.0 is installed"
    assert w.restart_button.isEnabled() and w.big.update_banner.isHidden()   # the newer portal is here already
    w.pending = object()                                                     # an install runs: wait for it
    w.check_installed()
    assert not w.restart_button.isEnabled() and "running now" in w.restart_button.toolTip()
    w.restart_portal()
    assert started == []
    w.pending = None
    w.restart_portal()
    assert started == [["sh", "-c", 'sleep 1; exec "$0"', str(home / ".local" / "bin" / "ps5-bazzite-suite")]]
    assert not w.isVisible()


def test_restart_leaves_a_folder_that_is_gone(qapp, home, settings_dir, tmp_path, launched, monkeypatch):
    """The portal's update replaces the folder the portal runs in: the restart's shell starts in one that exists."""
    started_in = []
    gone = tmp_path / "old"
    gone.mkdir()
    (home / ".local" / "bin").mkdir(parents=True, exist_ok=True)
    monkeypatch.chdir(gone)
    gone.rmdir()
    w = mw.MainWindow(load(MANIFEST), FakeSources(tmp_path / "work"), Records(tmp_path / "installed.json"),
                      installed=_installed(tmp_path, "99.0.0"),
                      launch=lambda argv: (started_in.append(Path.cwd()), True)[1])
    w.restart_portal()
    assert started_in == [home / ".local" / "bin"]


def test_restart_that_cannot_start(qapp, home, settings_dir, tmp_path, launched, monkeypatch):
    warned = []
    monkeypatch.setattr(QMessageBox, "warning", lambda *a, **k: warned.append(a[2]))
    w = mw.MainWindow(load(MANIFEST), FakeSources(tmp_path / "work"), Records(tmp_path / "installed.json"),
                      installed=_installed(tmp_path, "99.0.0"), launch=lambda argv: False)
    w.show()
    w.restart_portal()
    assert "could not be started again" in warned[0] and w.isVisible()
    w.close()


def test_no_restart_from_a_checkout(window):
    from ps5_portal import installed_copy
    assert installed_copy() is None and window.installed is None and window.restart_button.isHidden()


def test_one_theme_for_every_app(window, home):
    """The theme pill shows the chosen theme; a click takes the next one, for every app; its tooltip says when it
    shows."""
    from ps5_core import theme
    pill = window.theme_pill
    assert theme.theme_name() == "gunmetal" and pill.value.text() == "Gunmetal"
    assert pill.caption.text() == "Theme switcher" and "next time it starts" in pill.toolTip()
    # The portal shows it at once and stays open (owner, 15-11-2026: it showed only after a restart): the
    # application's palette, the view's style sheets and the tiles' muted line are the new theme's.
    from PyQt6.QtGui import QPalette
    from PyQt6.QtWidgets import QApplication
    from ps5_core import widgets
    from ps5_core.app import switch_theme
    qapp = QApplication.instance()
    before = widgets.current_theme()
    seen = []
    try:
        for _ in range(4):
            pill.click()
            qapp.processEvents()                # a window not shown yet takes the palette on its next event
            name = theme.theme_name()
            now = theme.PORTAL_THEMES[name]                    # the portal's own (owner, 05-12-2026)
            seen.append((name, pill.value.text()))
            assert widgets.current_theme() is now
            assert qapp.palette().color(QPalette.ColorRole.Window).name() == now.window
            assert window.big.palette().color(QPalette.ColorRole.WindowText).name() == now.text
            assert now.window in pill.styleSheet()
            # the open tab: a white border and white text in every theme (owner, 02-12-2026)
            assert "color:white; border:2px solid white" in window.big.bar.styleSheet()
            assert f"color:{now.text}; font-weight:700" in window.big.hint.styleSheet()   # owner, 24-11-2026
            assert f"background:{theme.ORANGE}" in window.big.stage.styleSheet()
            assert theme.outline(now) in window.big.info.styleSheet()      # its frame (owner, 29-11-2026)
    finally:
        switch_theme(before)                    # the session's QApplication, as the other tests found it
    assert seen == [("gunmetal-waves", "Gunmetal Waves"), ("silver", "Silver"), ("warm", "Warm"),
                    ("gunmetal", "Gunmetal")]
    assert theme.theme_file().is_relative_to(home)


def test_the_header_is_an_apps_header_with_symbols(window):
    """The name from the left edge (owner, 04-12-2026: no icon), ☰ and the close symbol at the top right and the
    row of big symbols (owner, 05-11-2026, in place of the pills): Refresh, Sys info, Install all apps and Install all
    updates, then the shortcuts (owner, 12-11-2026): Files, Steam, Discord, YouTube, Twitch, GitHub, Bluetooth,
    Network, Volume, Screen and Screenshot (owner, 02-12-2026), what each does in its tooltip, between the wiki, the
    Portal Tour and the website and the changelog (owner, 02-12-2026). The Desktop icons, Sound, the theme, the
    wallpaper, the clock and the weather on the Settings page behind ☰ (owner, 04-11-2026 and 05-11-2026)."""
    symbols = window.header_buttons
    listed = len(window.entries)
    sound = "Yes" if window.sounds.available() else "No"             # No on a machine without an audio output
    assert symbols == [window.refresh_button, window.sysinfo_button, window.apps_button, window.updates_button,
                       window.files_button, window.steam_button, window.discord_button, window.youtube_button,
                       window.twitch_button, window.github_button, window.bluetooth_button, window.network_button, window.volume_button,
                       window.screen_button, window.screenshot_button]
    assert window.big.status.weather.isHidden()                         # no place chosen: no weather
    corner = [window.settings_button, window.minimize_button, window.close_button]
    assert all(isinstance(s, mw.SymbolButton) for s in [*symbols, *corner])
    assert [s.toolTip().split(":")[0].split(".")[0] for s in [*symbols, *corner]] == [
        "Refresh", "Sys info", "Install all apps", "Install all updates", "Files", "Steam", "Discord", "YouTube",
        "Twitch", "GitHub", "Bluetooth", "Network", "Volume", "Screen", "Screenshot", "Settings", "Minimize",
        "Exit"]
    assert [window.big.symbol_row.indexOf(s) for s in symbols] == list(range(3, 18))
    assert [window.big.symbol_row.indexOf(s) for s in window.big.links] == [0, 1, 2, 18]
    upper = window.big.upper                                            # the top right: ☰, minimize, close
    assert [upper.indexOf(s) for s in corner] == [upper.count() - 3, upper.count() - 2, upper.count() - 1]
    assert window.big.installed.text() == f"0/{listed} installed"
    assert " | " in window.big.status.text()
    assert [(p.value.text(), p.caption.text()) for p in window.setting_pills] == [
        ("No", "Icons on Desktop"), (sound, "Sound"), (sound, "Music"), ("Built-in", "Music track"),
        ("Gunmetal", "Theme switcher"), ("None", "Wallpaper"), ("No", "Particles"), ("No", "Particles II"),
        ("12 h", "Clock"), ("None", "Weather"), ("100 %", "Touchpad"), ("No", "Start at login")]
    assert "verified using checksums" in window.source_text


def test_the_sys_info_symbol_opens_one_window_read_each_time(window, qapp, monkeypatch):
    """Sys info (owner, 20-10-2026): a small window with what the system reports, read again each time it opens;
    Copy puts it on the clipboard as text."""
    reads = iter([[("Board", [("Mainboard", "Sony Interactive Entertainment")])],
                  [("Board", [("Mainboard", "Sony Interactive Entertainment")]), ("BIOS", [("Version", "1.00")])]])
    monkeypatch.setattr(mw.sysinfo, "collect", lambda **_: next(reads))
    window.sysinfo_button.click()
    first = window.sysinfo_window
    assert first.isVisible() and [h for h, _ in first.sections] == ["Board"]
    from PyQt6.QtCore import Qt
    assert first.testAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)    # semi-transparent (owner, 20-10-2026)
    picture = first.grab().toImage()
    assert picture.pixelColor(2, 2).alphaF() == pytest.approx(mw.SYSINFO_OPACITY / 100, abs=0.01)
    window.sysinfo_button.click()
    assert window.sysinfo_window is first and [h for h, _ in first.sections] == ["Board", "BIOS"]
    first.copy()
    assert qapp.clipboard().text() == "Board\n  Mainboard: Sony Interactive Entertainment\nBIOS\n  Version: 1.00"
    first.close()


def test_the_wallpaper(window, home, tmp_path, monkeypatch):
    """A picture of at least 1920 x 1080 in 16:9 becomes the wallpaper (a WebP copy in the portal's state folder,
    owner 14-12-2026); another is refused, with the rules (owner, 20-10-2026)."""
    from PyQt6.QtGui import QColor, QImage
    from ps5_portal import state_dir, wallpaper

    def picture(name: str, width: int, height: int) -> Path:
        image = QImage(width, height, QImage.Format.Format_RGB32)
        image.fill(QColor("#ff0000"))
        path = tmp_path / name
        image.save(str(path))
        return path

    small, square, good = picture("small.png", 1280, 720), picture("square.png", 2000, 2000), \
        picture("good.jpg", 2560, 1440)
    assert "smaller than 1920 x 1080" in wallpaper.problem(small)
    assert "not 16:9" in wallpaper.problem(square)
    assert wallpaper.problem(picture("odd.png", 1920, 1082)) == ""          # a few pixels off
    assert "not a PNG" in wallpaper.problem(tmp_path / "notes.txt")
    warned = []
    monkeypatch.setattr(QMessageBox, "warning", lambda *a, **k: warned.append(a[2]))
    assert not window.apply_wallpaper(small) and window.apply_wallpaper(good)
    assert len(warned) == 1 and "smaller than" in warned[0] and wallpaper.RULES in warned[0]
    # kept as WebP at quality 85 (owner, 14-12-2026), with where it came from
    assert wallpaper.current() == state_dir() / "wallpaper.webp" and state_dir().is_relative_to(home)
    assert QImage(str(wallpaper.current())).size() == QImage(str(good)).size()
    assert wallpaper.source() == good and good.is_file()     # the user's own file stays as it is
    assert window.wallpaper_pill.value.text() == "Custom" and not window.big.picture.isNull()
    good.unlink()                                           # the portal keeps its own copy
    window.resize(900, 700)
    window.show()
    assert QColor(window.big.grab().toImage().pixel(10, 350)).red() > 60       # red under the veil, in the margin
    window.remove_wallpaper()
    assert wallpaper.current() is None and window.wallpaper_pill.value.text() == "None"
    assert window.big.picture.isNull()


def test_the_example_wallpaper(window):
    """The portal ships an example wallpaper (owner, 20-10-2026) and starts without a wallpaper (owner, 04-12-2026).
    The example and No wallpaper are remembered. The example meets the portal's own rules."""
    from PyQt6.QtGui import QColor, QImage
    from ps5_portal import wallpaper

    def menu() -> dict[str, tuple[bool, bool]]:
        return {a.text(): (a.isChecked(), a.isEnabled()) for a in window.wallpaper_menu().actions()}

    assert wallpaper.EXAMPLE.is_file() and wallpaper.problem(wallpaper.EXAMPLE) == ""
    assert wallpaper.shown() is None and wallpaper.current() is None                           # none at first
    assert window.wallpaper_pill.value.text() == "None" and window.big.picture.isNull()
    window.example_wallpaper()
    assert (wallpaper.state_dir() / wallpaper.USE_EXAMPLE).is_file()  # remembered, past a restart
    assert wallpaper.shown() == wallpaper.EXAMPLE and not window.big.picture.isNull()
    window.remove_wallpaper()
    assert wallpaper.shown() is None and window.wallpaper_pill.value.text() == "None"
    assert window.big.picture.isNull() and menu()["Example wallpaper"] == (False, True)
    assert not menu()["No wallpaper"][1]
    assert (wallpaper.state_dir() / wallpaper.NONE).is_file()  # remembered, past a restart
    window.example_wallpaper()
    assert wallpaper.shown() == wallpaper.EXAMPLE and wallpaper.current() is None
    assert window.wallpaper_pill.value.text() == "Example" and not window.big.picture.isNull()
    assert menu()["Example wallpaper"] == (True, False) and menu()["No wallpaper"] == (False, True)
    assert wallpaper.source() is None                       # not a picture of the user's
    window.remove_wallpaper()
    assert wallpaper.shown() is None and window.wallpaper_pill.value.text() == "None"
    window.example_wallpaper()
    picture = wallpaper.state_dir().parent / "mine.png"
    image = QImage(1920, 1080, QImage.Format.Format_RGB32)
    image.fill(QColor("#00ff00"))
    image.save(str(picture))
    window.apply_wallpaper(picture)                         # a picture of one's own replaces the example
    assert wallpaper.current() is not None and window.wallpaper_pill.value.text() == "Custom"
    assert menu()["Example wallpaper"] == (False, True)
    window.example_wallpaper()
    assert wallpaper.current() is None and wallpaper.shown() == wallpaper.EXAMPLE
    assert window.wallpaper_pill.value.text() == "Example"


def test_a_webp_wallpaper_is_copied_as_it_is(window, tmp_path):
    """A WebP picture is copied as it is, not encoded again."""
    from ps5_portal import state_dir, wallpaper

    picture = tmp_path / "mine.webp"
    picture.write_bytes(wallpaper.EXAMPLE.read_bytes())
    assert window.apply_wallpaper(picture)
    assert wallpaper.current() == state_dir() / "wallpaper.webp"
    assert wallpaper.current().read_bytes() == picture.read_bytes()


def test_the_wallpaper_without_webp(window, tmp_path, monkeypatch):
    """A picture that cannot be written as WebP is copied as it is, and no half-written file stays."""
    from PyQt6.QtGui import QColor, QImage
    from ps5_portal import state_dir, wallpaper

    image = QImage(1920, 1080, QImage.Format.Format_RGB32)
    image.fill(QColor("#0000ff"))
    picture = tmp_path / "mine.png"
    image.save(str(picture))
    monkeypatch.setattr(wallpaper, "to_webp", lambda path, target: False)
    assert window.apply_wallpaper(picture)
    assert wallpaper.current() == state_dir() / "wallpaper.png"
    assert wallpaper.current().read_bytes() == picture.read_bytes()
    assert not list(state_dir().glob(".wallpaper-new*"))


def test_the_wallpapers_folder(home, tmp_path):
    """The portal makes ~/Pictures/Wallpapers with its two pictures in it (owner, 14-12-2026), once: a folder that
    is there already, or a picture deleted from it, stays as the user left it."""
    from ps5_portal import wallpaper

    folder = wallpaper.prepare()
    assert folder == home / "Pictures" / "Wallpapers"
    assert [p.name for p in wallpaper.pictures(folder)] == ["wallpaper-braila-christmas.webp",
                                                             "wallpaper-example.webp"]
    for picture in wallpaper.SHIPPED:                       # each one a wallpaper by the portal's own rules
        assert wallpaper.problem(picture) == ""
        assert (folder / picture.name).read_bytes() == picture.read_bytes()
    for picture in wallpaper.pictures(folder):
        picture.unlink()
    (folder / "notes.txt").write_text("not a picture")
    wallpaper.prepare()
    assert wallpaper.pictures(folder) == []                 # not put back
    for name in ("b.PNG", "a.jpg", "C.webp", "d.gif"):
        (folder / name).write_bytes(b"")
    assert [p.name for p in wallpaper.pictures(folder)] == ["a.jpg", "b.PNG", "C.webp"]
    assert wallpaper.pictures(tmp_path / "missing") == []


def test_the_wallpaper_picker(window, home, monkeypatch):
    """The picker (owner, 14-12-2026): the folder's pictures one at a time, ◀ ▶ round the end, a picture that breaks
    the rules says why, a click asks Apply this wallpaper? and Yes applies it, the current one is marked. The
    controller's left and right go to the picture before and after. Open folder opens the folder."""
    from PyQt6.QtGui import QColor, QImage
    from PyQt6.QtWidgets import QApplication
    from ps5_portal import wallpaper

    folder = wallpaper.prepare()
    for name, width, height in (("blue.jpg", 2560, 1440), ("small.png", 1280, 720)):
        image = QImage(width, height, QImage.Format.Format_RGB32)
        image.fill(QColor("#0000ff"))
        image.save(str(folder / name))
    menu = [a.text() for a in window.wallpaper_menu().actions()]
    assert menu[:3] == ["Choose a wallpaper…", "Example wallpaper", "No wallpaper"] and "Used before" not in menu
    dialog = window.wallpaper_picker()
    assert [p.name for p in dialog.pictures] == ["blue.jpg", "small.png", "wallpaper-braila-christmas.webp",
                                                 "wallpaper-example.webp"]
    assert dialog.index == 0 and dialog.name.text() == "blue.jpg   1 of 4" and dialog.preview.isEnabled()
    assert not dialog.preview.icon().isNull()
    dialog.next_button.click()
    assert dialog.index == 1 and not dialog.preview.isEnabled() and "smaller than" in dialog.hint.text()
    dialog.back_button.click()
    dialog.back_button.click()                              # round the start
    assert dialog.index == 3 and dialog.name.text() == "wallpaper-example.webp   4 of 4"
    answers = [QMessageBox.StandardButton.No, QMessageBox.StandardButton.Yes]
    asked = []
    monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: (asked.append(a[2]), answers.pop(0))[1])
    dialog.preview.click()                                  # No: nothing changes
    assert asked[0].startswith("Apply this wallpaper?\n\nwallpaper-example.webp goes behind")
    assert wallpaper.current() is None
    dialog.step(-3)
    dialog.preview.click()                                  # Yes
    assert wallpaper.source() == folder / "blue.jpg" and window.wallpaper_pill.value.text() == "Custom"
    assert dialog.hint.text() == "This is the wallpaper now." and not dialog.preview.isEnabled()
    again = window.wallpaper_picker()                       # opens on the current one
    assert again.index == 0 and again.current == folder / "blue.jpg"
    # the controller: left and right step through the pictures, down moves the focus as in other dialogs
    sent = []
    with monkeypatch.context() as patch:
        patch.setattr(QApplication, "activeWindow", staticmethod(lambda: window))
        patch.setattr(QApplication, "activePopupWidget", staticmethod(lambda: None))
        patch.setattr(QApplication, "activeModalWidget", staticmethod(lambda: again))
        patch.setattr(QApplication, "sendEvent", staticmethod(lambda target, event: sent.append(event.key()) or True))
        window._gamepad_action("right")
        assert again.index == 1 and sent == []
        window._gamepad_action("left")
        window._gamepad_action("left")
        assert again.index == 3 and sent == []
        window._gamepad_action("down")
    assert sent == [mw.Qt.Key.Key_Tab, mw.Qt.Key.Key_Tab]  # press and release
    started = []
    monkeypatch.setattr(mw.shortcuts.shutil, "which", lambda name: "/usr/bin/" + name)
    window.launch = lambda argv: started.append(argv) or True
    window.raiser.bring_to_front = lambda app_ids: None
    again.folder_button.click()
    assert started == [["xdg-open", str(folder)]]
    again.close()


def test_an_empty_wallpapers_folder(window, home):
    """A wallpaper folder without pictures: the picker says where to put them, and nothing can be applied."""
    from ps5_portal import wallpaper

    folder = home / "Pictures" / "Wallpapers"
    folder.mkdir(parents=True)
    dialog = window.wallpaper_picker()
    assert dialog.pictures == [] and dialog.name.text() == "No pictures"
    assert not dialog.preview.isEnabled() and not dialog.next_button.isEnabled()
    assert "Put PNG, JPEG or WebP pictures in" in dialog.hint.text()
    dialog.preview.click()                                  # nothing to ask
    assert wallpaper.current() is None


def test_the_wallpapers_transparency(window):
    """A slider in the Wallpaper pill's menu sets how much of the theme's color lies over the picture, while it moves
    and for the next start (owner, 20-10-2026): 60 % at first, as before, up to 90 %; off without a wallpaper."""
    from PyQt6.QtGui import QColor, QPalette

    def slider_action():
        return next(a for a in window.wallpaper_menu().actions() if a.text() == "Transparency")

    assert window.transparency() == mw.VEIL == 60 and not slider_action().isEnabled()  # no wallpaper at first: off
    window.example_wallpaper()
    action = slider_action()
    assert action.isEnabled() and window.transparency_slider.value() == 60
    assert "Transparency 60 %" in window.wallpaper_pill.toolTip()
    assert window.transparency_slider.maximum() == mw.VEIL_MAX == 90
    window.resize(900, 700)
    window.show()
    veil = QColor(window.palette().color(QPalette.ColorRole.Window))

    def distance() -> int:
        pixel = QColor(window.big.grab().toImage().pixel(10, 350))
        return sum(abs(a - b) for a, b in zip(pixel.getRgb()[:3], veil.getRgb()[:3]))

    before = distance()
    window.transparency_slider.setValue(88)                 # rounded to the step
    assert window.big.veil == 90 and window.settings.value(mw.VEIL_KEY, type=int) == 90
    assert distance() < before                              # nearer the theme's own color
    assert "Transparency 90 %" in window.wallpaper_pill.toolTip()
    window.settings.setValue(mw.VEIL_KEY, 250)              # a value from elsewhere: kept within the slider's range
    assert window.transparency() == 90


def test_a_checkout_install_is_compared_by_its_version(window, home):
    """A portal from a release, an app installed from a checkout (owner, 26-10-2026): the recorded version against
    the pin, as a tag's; a record without one (portal 9.2.0 and earlier) needs a reinstall."""
    (home / ".local" / "bin" / "ps5-fan-controller").write_text("#!/bin/sh\n")
    state = window.states["fan"]
    window.records.set("fan", "local-v0.0.9")
    window.refresh()
    assert state.status == "Update" and state.update and not state.reinstall
    assert "installed from the suite checkout (v0.0.9), this portal pins" in state.tooltip
    assert "installed from the suite checkout (v0.0.9)" in window.notice_lines[0][1]
    window.records.set("fan", f"local-v{state.entry.version}")
    window.refresh()
    assert state.status == "Installed" and not state.update and not state.reinstall
    assert f"Installed from the suite checkout (v{state.entry.version})." in state.tooltip
    assert window.big.notice.isHidden()
    window.records.set("fan", "local")
    window.refresh()
    assert state.status == "Reinstall needed" and state.reinstall and not state.update
    assert "without recording its version" in state.tooltip
    assert window.big.notice.text() == "● 1 reinstall"


def test_a_checkout_portal_shows_its_own_installs_as_installed(qapp, home, settings_dir, tmp_path, launched):
    sources = FakeSources(tmp_path / "work")
    sources.checkout = Path("/checkout")                                    # a portal from a checkout
    w = mw.MainWindow(load(MANIFEST), sources, Records(tmp_path / "installed.json"))
    (home / ".local" / "bin" / "ps5-fan-controller").write_text("#!/bin/sh\n")
    state = w.states["fan"]
    for record in ("local-v0.0.9", "local"):
        w.records.set("fan", record)
        w.refresh()
        assert state.status == "Installed" and not state.update and not state.reinstall
        assert w.big.notice.isHidden()
    assert "Installed from the suite checkout (v0.0.9)." not in state.tooltip
    assert "Installed from the suite checkout." in state.tooltip
    assert "local checkout /checkout" in w.source_text
    w.records.set("fan", "fan-v0.0.9")                                      # from a release: an update, as before
    w.refresh()
    assert state.status == "Update"
    w.close()


def test_a_checkout_install_records_the_staged_version(qapp, home, settings_dir, tmp_path, launched, monkeypatch):
    monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: YES)
    sources = FakeSources(tmp_path / "work")
    sources.checkout = Path("/checkout")
    w = mw.MainWindow(load(MANIFEST), sources, Records(tmp_path / "installed.json"))
    entry = w.states["upscaler"].entry
    folder = sources.folder(entry)
    folder.mkdir(parents=True)
    (folder / "VERSION").write_text("1.2.3\n")
    w.install(entry)
    assert wait_for(lambda: launched)
    assert w.pending.tag == "local-v1.2.3"
    w.cancel_pending()
    w.close()


# ------------------------------------------------------------------------- an app to the front (owner, 05-11-2026)
class FakeRaiser:
    def __init__(self):
        self.asked: list[tuple[list[str], list[int]]] = []

    def bring_to_front(self, app_ids, pids=()):
        self.asked.append((list(app_ids), list(pids)))
        return True

    def close(self):
        pass


class FakeProcess:
    count = 100

    def __init__(self, argv, **_kw):
        FakeProcess.count += 1
        self.pid, self.argv, self.ended = FakeProcess.count, argv, False

    def poll(self):
        return 0 if self.ended else None


def test_a_running_app_comes_to_the_front_without_a_second_warning(qapp, home, settings_dir, tmp_path, launched,
                                                                   monkeypatch):
    """Pressing the tile of an app that runs (behind the portal) starts it again, which asks it to show itself, and
    has KWin make its window the active one: by its app id, the launcher's name, and the process the portal started.
    The board warning comes when it is opened, not each time it comes back to the front."""
    raiser = FakeRaiser()
    w = mw.MainWindow(load(MANIFEST), FakeSources(tmp_path / "work"), Records(tmp_path / "installed.json"),
                      raiser=raiser)
    started = []
    monkeypatch.setattr(mw.subprocess, "Popen", lambda argv, **kw: started.append(FakeProcess(argv, **kw))
                        or started[-1])
    warnings = []
    monkeypatch.setattr(QMessageBox, "warning", lambda *a, **k: warnings.append(a[2]) or YES)
    fan = w.states["fan"].entry
    command = fan.launch[0][1]
    w.open_app(fan, command)
    first = started[0]
    assert len(warnings) == 1 and raiser.asked == [(["ps5-fan-controller"], [first.pid])]
    w.open_app(fan, command)                            # it runs: to the front, no second warning
    assert len(warnings) == 1 and len(started) == 2 and raiser.asked[-1] == (["ps5-fan-controller"], [first.pid])
    first.ended = True                                  # closed since: opening it warns again
    w.open_app(fan, command)
    assert len(warnings) == 2 and raiser.asked[-1] == (["ps5-fan-controller"], [started[2].pid])
    w.close()


# -------------------------------------------------------------------------- clock and weather (owner, 05-11-2026)
class FakeMouse:
    def __init__(self):
        self.moves, self.presses, self.closed = [], [], False

    def move(self, dx, dy):
        self.moves.append((dx, dy))

    def press(self, button, down):
        self.presses.append((button, down))

    def close(self):
        self.closed = True


def test_the_clock_pill_sets_the_hours_the_seconds_and_the_zone(window):
    assert window.clock_style() == mw.status.ClockStyle()        # as the clock always was
    menu = window.clock_menu()
    texts = [a.text() for a in menu.actions() if not a.isSeparator()]
    assert texts[:3] == ["12-hour clock (AM/PM)", "24-hour clock", "Seconds"]
    assert texts[-2:] == ["CET, Central European Time (CEST in summer)", "UTC"] and texts[-3].startswith("The system's")
    for action in menu.actions():
        if action.data() in (("hours", 24), ("seconds", True), ("zone", "utc")):
            window._clock_action(action)
    menu.deleteLater()
    assert window.clock_style() == mw.status.ClockStyle(24, True, "utc")
    assert window.clock_pill.value.text() == "24 h" and "UTC" in window.clock_pill.toolTip()
    line = window.big.status.text().replace("\n", " | ")
    assert line.endswith(" UTC") and line.count(":") == 2                    # 18:44:07 UTC: with the seconds
    window.settings.setValue(mw.CLOCK_KEYS[2], "mars")                      # an unknown zone: the system's
    assert window.clock_style().zone == "local"


def test_the_status_is_one_line(qapp):
    """One line (owner, 02-12-2026): the weather first with a place chosen (its symbol, the place, the temperature
    and the sky), then the loads and the date and time; without a place it starts with the loads."""
    from ps5_portal import glyphs
    from ps5_portal.bigpicture import PLACE_W, StatusLine
    status = StatusLine()
    status.show()
    status.set_parts("CPU 12% 54°C | GPU 3% 61°C", "Thursday 11/5/26 | 07:44:05 PM CEST")
    assert status.text() == "CPU 12% 54°C | GPU 3% 61°C | Thursday 11/5/26 | 07:44:05 PM CEST"
    assert status.lines.text() == status.text() and status.weather.isHidden()
    one = status.sizeHint().height()
    assert "font-weight:500" in status.styleSheet()                                # lighter than the title's line
    status.set_weather("Amsterdam", "8°C  Overcast", glyphs.weather("cloudy"), True, "Amsterdam: Overcast, 8°C.")
    assert status.text().split(" | ")[0] == "Amsterdam  8°C  Overcast" == status.sky.text()
    assert status.lines.text() == "| CPU 12% 54°C | GPU 3% 61°C | Thursday 11/5/26 | 07:44:05 PM CEST"
    assert not status.weather.isHidden() and not status.symbol.pixmap().isNull()
    assert status.weather.toolTip() == "Amsterdam: Overcast, 8°C." and status.sizeHint().height() == one
    assert status.weather.x() < status.lines.x()                                   # the weather first
    status.set_weather("Amsterdam", "", glyphs.weather("cloudy"), False, "")          # on its way: the place alone
    assert status.sky.text() == "Amsterdam"
    status.set_weather("Llanfairpwllgwyngyllgogerychwyrndrobwllllantysiliogogogoch", "8°C  Overcast",
                       glyphs.weather("cloudy"), True, "")
    place = status.sky.text().split("  ")[0]
    assert place.endswith("…") and status.sky.fontMetrics().horizontalAdvance(place) <= PLACE_W
    status.set_weather("", "", None, False, "")
    assert status.weather.isHidden() and status.text() == status.lines.text() and not status.text().startswith("|")
    status.close()


def test_the_weather_shows_once_a_place_is_chosen(qapp, home, settings_dir, tmp_path, launched):
    """No place: no weather, nothing asked. A place: its weather from Open-Meteo at the start of the status' line (owner,
    02-12-2026), the symbol, the name, the temperature and the sky; Open-Meteo down keeps the last weather and says
    why in the tooltip; No weather removes it."""
    asked = []

    def fetch(url, params):
        asked.append(url)
        if fetch.down:
            raise mw.weather.WeatherError("Open-Meteo is unavailable for now (503: overloaded).")
        return {"current": {"temperature_2m": 8.2, "weather_code": 3, "is_day": 1}}
    fetch.down = False
    w = mw.MainWindow(load(MANIFEST), FakeSources(tmp_path / "work"), Records(tmp_path / "installed.json"),
                      weather_fetch=fetch)
    line = w.big.status
    assert line.weather.isHidden() and w.weather_pill.value.text() == "None" and asked == []
    w.set_place(mw.weather.Place("Amsterdam", "North Holland", "Netherlands", 52.37, 4.89))
    assert wait_for(lambda: w.weather is not None)
    assert asked == [mw.weather.FORECAST_URL] and w.weather_timer.isActive()
    assert not line.weather.isHidden() and line.sky.text() == "Amsterdam  8°C  Overcast" and line.known
    assert "Overcast, 8°C" in line.weather.toolTip() and w.weather_pill.full_value == "Amsterdam"
    assert mw.weather.Place.from_json(w.settings.value(mw.PLACE_KEY)).name == "Amsterdam"
    fetch.down = True
    w.update_weather()
    assert wait_for(lambda: w.weather_error != "")
    assert w.weather is not None and "unavailable for now" in line.weather.toolTip()
    assert line.sky.text() == "Amsterdam  8°C  Overcast"                       # the last weather stays
    menu = w.weather_menu()
    assert [a.text() for a in menu.actions()] == ["Choose a place…", "Update the weather now", "No weather"]
    w._weather_action(menu.actions()[2])
    menu.deleteLater()
    assert line.weather.isHidden() and not w.weather_timer.isActive() and w.settings.value(mw.PLACE_KEY) == ""
    w.close()


def test_a_click_on_the_weather_opens_its_forecast(window, monkeypatch):
    """The place's forecast at yr.no in Brave Browser (owner, 02-12-2026); without Brave the portal says so."""
    from PyQt6.QtCore import QPointF, Qt
    from PyQt6.QtGui import QMouseEvent
    from PyQt6.QtWidgets import QApplication

    from ps5_portal import shortcuts
    started, said = [], []
    window.launch = lambda argv: (started.append(argv), True)[1]
    monkeypatch.setattr(window.raiser, "bring_to_front", lambda ids, pids=(): None)
    monkeypatch.setattr(QMessageBox, "information", lambda *a, **k: said.append(a[2]))
    installed = [0]
    monkeypatch.setattr(shortcuts.subprocess, "run",
                        lambda argv, **kw: shortcuts.subprocess.CompletedProcess(argv, installed[0], "", ""))
    monkeypatch.setattr(window, "update_weather", lambda: None)            # nothing is asked of Open-Meteo
    window.set_place(mw.weather.Place("Amsterdam", "North Holland", "Netherlands", 52.37, 4.89))
    line = window.big.status.weather

    def click():
        for kind in (QMouseEvent.Type.MouseButtonPress, QMouseEvent.Type.MouseButtonRelease):
            QApplication.sendEvent(line, QMouseEvent(kind, QPointF(5, 5), QPointF(5, 5), Qt.MouseButton.LeftButton,
                                                     Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier))
    click()
    assert started == [["flatpak", "run", "com.brave.Browser", "https://www.yr.no/en/forecast/daily-table/52.3700,4.8900"]]
    assert said == []
    assert "Click for the forecast at yr.no in Brave Browser" in line.toolTip()
    installed[0] = 1                                                        # Brave Browser is not installed
    click()
    assert len(started) == 1 and "Brave Browser is required" in said[-1]
    window.set_place(None)


def test_a_long_place_name_ends_in_an_ellipsis_on_its_pill(window):
    name = "Llanfairpwllgwyngyllgogerychwyrndrobwllllantysiliogogogoch"
    window.set_place(mw.weather.Place(name, "Wales", "United Kingdom", 53.2, -4.2))
    pill = window.weather_pill
    assert pill.full_value == name and pill.value.text().endswith("…")
    assert pill.value.fontMetrics().horizontalAdvance(pill.value.text()) < pill.width()
    window.set_place(None)


def test_the_touchpad_moves_the_pointer_only_while_the_portal_has_the_focus(qapp, home, settings_dir, tmp_path,
                                                                             launched, monkeypatch):
    mouse = FakeMouse()
    w = mw.MainWindow(load(MANIFEST), FakeSources(tmp_path / "work"), Records(tmp_path / "installed.json"),
                      mouse=mouse)
    monkeypatch.setattr(mw.QApplication, "activeWindow", staticmethod(lambda: None))
    w.gamepad.pointer_moved.emit(10.0, 5.0)
    w.gamepad.pointer_pressed.emit(False, True)
    assert mouse.moves == [] and mouse.presses == []                    # a game has the focus: not ours
    w.gamepad.pointer_pressed.emit(False, False)
    assert mouse.presses == [(mw.pointer.BTN_LEFT, False)]              # a release always goes through
    monkeypatch.setattr(mw.QApplication, "activeWindow", staticmethod(lambda: w))
    w.gamepad.pointer_moved.emit(10.0, 5.0)
    w.gamepad.pointer_pressed.emit(True, True)
    assert mouse.moves == [(10.0, 5.0)] and mouse.presses[-1] == (mw.pointer.BTN_RIGHT, True)
    w.close()
    assert mouse.closed


def test_r3_shows_the_keyboard_while_a_terminal_of_the_portal_runs(window, tmp_path, monkeypatch):
    """The installer's terminal asks for the password and has the focus (owner, 03-12-2026): R3 still toggles the
    keyboard there, and only R3. Without such a terminal a game has the focus, and R3 stays the game's."""
    toggled, acted = [], []
    monkeypatch.setattr(window, "toggle_keyboard", lambda: toggled.append(True))
    monkeypatch.setattr(window, "act", acted.append)
    monkeypatch.setattr(mw.QApplication, "activeWindow", staticmethod(lambda: None))
    window._gamepad_action("keyboard")
    assert toggled == []                                                # a game's R3
    window.pending = mw.Pending(window.entries[0], "install", tmp_path / "app.exit", "v1")
    window._gamepad_action("keyboard")
    window._gamepad_action("update")
    assert toggled == [True] and acted == []                            # Y stays ignored
    window.pending = None
    window.portal_stage = "download"
    window._gamepad_action("keyboard")
    assert toggled == [True]                                            # no terminal yet
    window.portal_stage = "install"
    window._gamepad_action("keyboard")
    assert toggled == [True, True]
    window.portal_stage = ""


def test_the_touchpad_pill_steps_through_the_speeds(window):
    """The Touchpad pill (owner, 05-11-2026): a click for the next speed, at once and kept, round to the slowest."""
    assert window.touch_speed() == 100 and window.gamepad.touch_speed == mw.TOUCH_SPEED
    window.touch_pill.click()
    assert window.touch_speed() == 125 and window.gamepad.touch_speed == mw.TOUCH_SPEED * 1.25
    assert window.touch_pill.full_value == "125 %" and window.settings.value(mw.TOUCH_KEY, type=int) == 125
    window.touch_pill.click()
    window.touch_pill.click()
    assert window.touch_speed() == 50 and window.touch_pill.full_value == "50 %"
    window.settings.setValue(mw.TOUCH_KEY, 333)                 # not a step: the normal speed
    assert window.touch_speed() == 100


def test_minimize_hides_the_portal_in_the_tray(window, monkeypatch):
    """The minimize symbol (owner, 25-11-2026): the portal hides and its icon shows in the system tray; a click on
    that icon, or a second launch, brings the portal back as it was, and the tray icon goes. A desktop without a
    system tray gets a plain minimize."""
    from PyQt6.QtWidgets import QApplication, QSystemTrayIcon
    from ps5_core import instance
    monkeypatch.setattr(QSystemTrayIcon, "isSystemTrayAvailable", staticmethod(lambda: True))
    window.show()
    QApplication.processEvents()
    window.minimize_button.click()
    QApplication.processEvents()
    assert not window.isVisible() and window.tray.isVisible()
    assert [a.text() for a in window.tray.contextMenu().actions()] == ["Show the portal", "Exit"]
    window.tray.activated.emit(QSystemTrayIcon.ActivationReason.Trigger)
    QApplication.processEvents()
    assert window.isVisible() and not window.tray.isVisible()
    window.minimize_button.click()
    instance.raise_window(window)                       # a second launch of the portal
    QApplication.processEvents()
    assert window.isVisible() and not window.tray.isVisible()
    window.tray = None
    monkeypatch.setattr(QSystemTrayIcon, "isSystemTrayAvailable", staticmethod(lambda: False))
    minimized = []
    monkeypatch.setattr(window, "showMinimized", lambda: minimized.append(True))
    window.minimize_button.click()
    assert minimized == [True] and window.tray is None and window.isVisible()


def test_an_unexpected_error_while_preparing_frees_the_window(window, monkeypatch):
    def broken(entry):
        raise RuntimeError("no folder")
    said = []
    monkeypatch.setattr(sys, "excepthook", lambda *exc: None)      # the portal's log takes it: not in a test
    monkeypatch.setattr(QMessageBox, "critical", lambda _parent, _title, text: said.append(text))
    monkeypatch.setattr(window, "_confirm_board_change", lambda *args: True)
    window.sources.prepare = broken
    entry = entry_of(window, "rpcs3")
    window.install(entry)
    assert window.busy()
    assert wait_for(lambda: not window.worker.running and said)
    assert said == [f"{entry.name} could not be prepared:\n\nIt stopped on an error: no folder. The app's log has "
                    "the details."]
    assert not window.busy() and not window.progress_timer.isActive()
