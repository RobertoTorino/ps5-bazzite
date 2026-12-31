# SPDX-License-Identifier: GPL-3.0-or-later
"""The line under the title, the batteries and the controller's own buttons."""

from __future__ import annotations

import datetime

import pytest
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QApplication, QDialog, QLabel, QWidget

from ps5_core import keep, widgets
from ps5_core.full import design, glyphs, keys, popups, status
from ps5_core.keep_dialog import KeepDialog


class Board:
    """A board that reports its CPU and its video memory, and nothing of its GPU."""

    cpu_load, cpu_temp = (lambda _self: 4.2), (lambda _self: 44.4)
    gpu_load = gpu_temp = lambda _self: None

    def vram(self):
        return 2 * status.GB, 8 * status.GB


def test_the_line_leaves_out_what_the_board_does_not_report(monkeypatch):
    monkeypatch.setattr(status, "free", lambda: 5530)
    monkeypatch.setattr(status, "clock", lambda: "now")
    assert status.line(Board()) == "CPU 4% 44°C | VRAM 2.0 of 8.0 GB | RAM 5.4 GB free | now"


def test_the_clock_reads_as_the_portals():
    zone = datetime.timezone(datetime.timedelta(hours=1), "CET")
    assert status.clock(datetime.datetime(2026, 12, 19, 14, 7, tzinfo=zone)) == "Saturday 12/19/26 | 02:07 PM CET"


def test_the_batteries_of_connected_devices_only():
    devices = {"/pad": {"Type": 12, "Model": "DualSense", "Percentage": 80.4, "State": 1},
               "/ups": {"PowerSupply": True, "Percentage": 50.0}, "/line": {"Type": 1}}

    def call(path, _interface, method, *_arguments):
        return [list(devices)] if method == "EnumerateDevices" else [devices[path]]

    assert status.batteries(call) == [status.Battery("DualSense", 80, True)]
    assert status.batteries(lambda *_: []) == []


def test_the_controller_rests_behind_another_window(qapp):
    class Source:
        def events(self):
            return []

        def close(self):
            pass

    reader = keys.Keys(qapp, source_factory=Source)
    reader.source = Source()
    reader._state_changed(Qt.ApplicationState.ApplicationActive)
    assert reader.timer.isActive()
    reader._state_changed(Qt.ApplicationState.ApplicationInactive)
    assert not reader.timer.isActive()
    reader.stop()
    qapp.removeEventFilter(reader)


@pytest.fixture
def full_size(qapp):
    yield popups.set_scale(1.0)
    widgets.set_popups(widgets.Popups())


def test_an_info_text_is_read_from_the_couch(full_size):
    button = widgets.InfoButton("What it does. " * 30)
    button.show()
    button.show_text()
    label = button.popup.findChild(QLabel)
    assert label.font().pixelSize() == design.POPUP_FONT and 380 < label.width() <= design.POPUP_WIDTH
    button.popup.close()


def test_another_app_keeps_its_small_popups(qapp):
    assert "font-size" not in widgets.Popups().style("red", "1px") and widgets.Popups().width == 380


def test_the_menu_shows_what_is_on_and_acts(full_size):
    window, chosen = QWidget(), []
    menu = popups.Menu(window)
    on = menu.add(glyphs.full, "Full screen", lambda: chosen.append("full"), on=True)
    wiki = menu.add(glyphs.wiki, "The wiki", lambda: chosen.append("wiki"))
    window.show()
    menu.open_under(window)
    assert menu.activeAction() is on and on.isChecked() and not wiki.isCheckable()
    assert menu.actionGeometry(on).height() >= design.POPUP_ROW
    menu.grab()
    wiki.trigger()
    assert chosen == ["wiki"]
    menu.close()


def test_a_dialog_darkens_its_window_only_while_it_is_open(full_size, monkeypatch):
    window = QWidget()
    window.show()
    items = [keep.Item(str(n), f"log {n}", ()) for n in range(9)]
    dialog, seen = KeepDialog("Delete logs", items, window, high=300), []

    def look(opened):
        shade = window.findChild(popups._Shade)
        seen.append((shade.isVisible(), [label.text() for label in opened.findChildren(QLabel)][:20]))
        opened.grab()
        return QDialog.DialogCode.Accepted
    monkeypatch.setattr(KeepDialog, "exec", look)
    assert popups.ask(dialog) == QDialog.DialogCode.Accepted
    assert seen[0][0] and "Delete logs" in seen[0][1]
    assert dialog.boxes[0].minimumHeight() == design.POPUP_ROW and dialog.boxes[0].font().pixelSize() == design.POPUP_FONT
    assert not window.findChild(popups._Shade) or not window.findChild(popups._Shade).isVisible()
    QApplication.processEvents()
