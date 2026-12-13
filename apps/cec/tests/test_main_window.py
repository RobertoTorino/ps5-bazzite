# SPDX-License-Identifier: GPL-3.0-or-later
import json
import tomllib
from pathlib import Path

import pytest
from PyQt6.QtWidgets import QDialog, QMessageBox

from cec_manager import main_window
from cec_manager.main_window import MainWindow
from cec_manager.runner import Result
from conftest import ACK, INFO, NACK, POWER_ON, TOPOLOGY_TV, UNCONFIGURED


TV_ANSWERS = json.loads((Path(__file__).parent / "tv_answers.json").read_text())  # the owner's TV, 11-10-2026


class FakeBoard:
    """cec-ctl and systemctl as the PS5 answers them; tv=False is a TV with CEC off: nothing acknowledges."""

    def __init__(self, tv=True, info=INFO, native=False, receiver=False):
        self.tv, self.info, self.native, self.receiver = tv, info, native, receiver
        self.watching = False
        self.calls = []

    def __call__(self, argv):
        self.calls.append(argv)
        if argv[0] == "systemctl" and argv[-1] == "ps5-cec-manager-watch.service":
            if "is-enabled" in argv:
                return Result(0, "enabled\n") if self.watching else Result(1, "disabled\n")
            if "enable" in argv or "disable" in argv:
                self.watching = "enable" in argv
            return Result(0, "")
        if argv[0] == "systemctl" and "try-restart" in argv:
            return Result(0 if self.native else 1, "")
        if argv[0] == "cec-ctl" and self.tv and "-s" in argv and not (self.receiver and argv[-1] == "5"):
            answer = TV_ANSWERS.get(" ".join(argv[4:]))
            if answer is not None:
                return Result(0, answer)
        if argv[0] == "systemctl":
            unit = argv[-1]
            if "is-enabled" in argv:
                return Result(0, "enabled\n") if self.native and unit == "cecd.service" else Result(1, "disabled\n")
            if "is-active" in argv:
                return Result(0, "active\n") if self.native else Result(3, "inactive\n")
            return Result(0 if self.native else 1, "")
        args = argv[1:]
        if len(args) == 2 or "--playback" in args:          # the adapter's state; configuring prints it too
            if "--playback" in args:                        # the adapter takes the name it is given
                self.info = INFO.replace("'Playback'", f"'{args[args.index('--osd-name') + 1]}'")
            return Result(0, self.info)
        if "--show-topology" in args:
            return Result(0, TOPOLOGY_TV if self.tv else self.info + "\n\tTopology:\n\n\t    1.0.0.0: Playback\n")
        if not self.tv:
            return Result(0, NACK)
        if "--give-device-power-status" in args:
            return Result(0, POWER_ON)
        if "--poll" in args and args[-1] == "5" and not self.receiver:
            return Result(0, NACK)
        return Result(0, ACK)

    def sent(self, option):
        return [c for c in self.calls if option in c]

    def target(self, option):
        """The logical address the first message with *option* went to."""
        call = self.sent(option)[0]
        return call[call.index("--to") + 1]


@pytest.fixture(autouse=True)
def answer(monkeypatch):
    """Every question is answered Yes unless a test says otherwise, so no dialog waits for a click."""
    replies = {"value": QMessageBox.StandardButton.Yes, "asked": []}
    monkeypatch.setattr(QMessageBox, "question", lambda _p, _t, text, *a, **k: (replies["asked"].append(text),
                                                                                  replies["value"])[1])
    monkeypatch.setattr(QMessageBox, "warning", lambda _p, _t, text, *a, **k: replies["asked"].append(text))
    return replies


@pytest.fixture
def make(qapp, dev_root, sys_root, etc_root, usr_root, tmp_path):
    made = []

    def build(board, terminal=None):
        w = MainWindow(dev_root, sys_root, tmp_path / "config", etc_root, usr_root, run=board,
                       terminal=terminal or (lambda cmd: None), listen=False)
        made.append(w)
        return w
    yield build
    for w in made:
        w.close()


def test_shows_the_adapter_and_tv(make):
    w = make(FakeBoard())
    assert w.adapter_box.value.text() == "ps5-cec" and w.display_box.value.text() == "Mi TV"
    assert w.address_box.value.text() == "1.0.0.0"
    assert w.display_box.value.text() == "Mi TV"
    assert w.badge.text() == "Not checked"
    assert w.on_button.isEnabled()


def test_opening_sends_nothing_on_the_bus(make):
    board = FakeBoard()
    w = make(board)
    assert [c[1:] for c in board.calls if c[0] == "cec-ctl"] == [["-d", w.adapter.device]]


def test_no_adapter(make, dev_root):
    (dev_root / "cec0").unlink()
    w = make(FakeBoard())
    assert w.badge.text() == "No CEC adapter" and w.adapter_box.value.text() == "None"
    assert "ps5-cec" in w.adapter_note.text()
    assert not w.on_button.isEnabled() and not w.check_button.isEnabled()


def test_no_display(make):
    w = make(FakeBoard(info=INFO.replace("1.0.0.0", "f.f.f.f")))
    assert w.badge.text() == "No display seen" and w.address_box.value.text() == "None"


def test_turn_tv_on_wakes_and_switches(make):
    board = FakeBoard()
    w = make(board)
    w.tv_on()
    assert board.sent("--image-view-on") and board.sent("--active-source")
    assert board.sent("--active-source")[0][-1] == "phys-addr=1.0.0.0"
    assert w.badge.text() == "TV answers" and "PS5" in w.result.text()


def test_tv_that_does_not_answer(make):
    board = FakeBoard(tv=False)
    w = make(board)
    w.tv_on()
    assert board.sent("--image-view-on") and not board.sent("--active-source")
    assert w.badge.text() == "TV does not answer" and "settings" in w.result.text()
    w.check_tv()
    assert w.power_box.value.text() == "No answer"


def test_check_tv_and_the_receiver(make):
    board = FakeBoard(receiver=True)
    w = make(board)
    w.check_tv()
    assert w.power_box.value.text() == "On" and "AV receiver" in w.result.text()
    w.press("volume-up")
    assert board.target("ui-cmd=volume-up") == "5" and board.sent("--user-control-released")


def test_volume_goes_to_the_tv_without_a_receiver(make):
    board = FakeBoard()
    w = make(board)
    w.check_tv()
    w.press("mute")
    assert board.target("ui-cmd=mute") == "0"


def test_unconfigured_adapter_is_configured_once(make):
    board = FakeBoard(info=UNCONFIGURED)
    w = make(board)
    w.tv_standby()
    w.tv_standby()
    assert len(board.sent("--playback")) == 1 and len(board.sent("--standby")) == 2


def test_topology_dialog(make, monkeypatch):
    shown = []
    monkeypatch.setattr(main_window.TextDialog, "exec", lambda self: shown.append(self.terminal.toPlainText()))
    make(FakeBoard()).show_topology()
    assert "0.0.0.0  TV" in shown[0] and "No device answered" not in shown[0]
    make(FakeBoard(tv=False)).show_topology()
    assert "No device answered" in shown[1]


def test_automatic_needs_native_mode(make):
    w = make(FakeBoard())
    assert not w.native_button.isHidden() and "Off" in w.mode_label.text()
    assert not any(box.isEnabled() for box in w.boxes.values())
    assert w.boxes["uinput"].isChecked() and not w.boxes["wake_tv"].isChecked()      # cecd's defaults


def test_native_mode_saves_and_reloads(make, tmp_path):
    board = FakeBoard(native=True)
    w = make(board)
    assert w.native_button.isHidden() and "cecd is running" in w.mode_label.text()
    w.boxes["wake_tv"].setChecked(True)
    fragment = tmp_path / "config/cecd/config.d/99-ps5-cec-manager.toml"
    assert tomllib.loads(fragment.read_text())["wake_tv"] is True
    assert ["systemctl", "--user", "kill", "-s", "HUP", "cecd.service"] in board.calls
    w.refresh()
    assert w.boxes["wake_tv"].isChecked()


def test_use_native_runs_ujust(make, monkeypatch):
    ran = []
    monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: QMessageBox.StandardButton.Yes)
    w = make(FakeBoard(), terminal=ran.append)
    w.use_native()
    assert ran == ["ujust cec-mode native"]
    monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: QMessageBox.StandardButton.No)
    w.use_native()
    assert len(ran) == 1


def test_key_tester(make):
    w = make(FakeBoard(native=True))
    for _ in range(main_window.KEYS_SHOWN + 3):
        w.key_pressed(0x41, 0)
    assert w.keys.count() == main_window.KEYS_SHOWN
    assert "volume-up" in w.keys.item(0).text() and "from the TV" in w.keys.item(0).text()


def test_standby_asks_nothing(make, answer):
    board = FakeBoard()
    w = make(board)
    w.tv_standby()
    assert board.sent("--standby") and answer["asked"] == []        # no picture question on the PS5


def test_tv_info(make, monkeypatch):
    shown = []
    monkeypatch.setattr(main_window.TableDialog, "exec",
                        lambda self: shown.append({self.table.item(r, 0).text(): self.table.item(r, 1).text()
                                                   for r in range(self.table.rowCount())}))
    make(FakeBoard()).show_tv_info()
    rows = shown[0]
    assert rows["CEC version"] == "1.4" and rows["Power status"] == "yes (on)"
    assert rows["Its name and type"] == 'name "Game", type TV, HDMI address 0.0.0.0'
    assert rows["Vendor ID"] == '0x6d746b = "mtk"' and rows["Menu language"] == "English"
    assert rows["CEC 2.0 feature list"] == "not supported"
    assert rows["Lip-sync delay"] == "no answer (a CEC 2.0 feature)"
    assert rows["AV receiver or soundbar"] == "none connected"


def test_pause_option(make, tmp_path):
    board = FakeBoard()
    w = make(board)
    w.pause_box.setChecked(True)
    unit = tmp_path / "config/systemd/user/ps5-cec-manager-watch.service"
    assert board.watching and "-m cec_manager.watcher --pause-media" in unit.read_text()
    assert ["systemctl", "--user", "restart", "ps5-cec-manager-watch.service"] in board.calls
    assert make(board).pause_box.isChecked()                                     # read back from the unit
    w.pause_box.setChecked(False)
    assert not board.watching and not unit.exists()


def test_name_without_cecd(make, tmp_path):
    board = FakeBoard()
    w = make(board)
    assert w.name_edit.text() == "PS5"
    w.name_edit.setText("Gaming PC")
    w.save_name()
    assert ["cec-ctl", "-d", w.adapter.device, "--playback", "--osd-name", "Gaming PC"] in board.calls
    assert board.sent("name=Gaming PC") and "Gaming PC" in w.result.text()
    assert 'osd_name = "Gaming PC"' in (tmp_path / "config/cecd/config.d/99-ps5-cec-manager.toml").read_text()
    w.name_edit.setText("Ünïcode")
    w.save_name()
    assert "plain letters" in w.result.text()


def test_name_with_cecd_restarts_it(make):
    board = FakeBoard(native=True)
    w = make(board)
    w.name_edit.setText("PS5 Lounge")
    w.save_name()
    assert ["systemctl", "--user", "try-restart", "cecd.service"] in board.calls and not board.sent("--playback")


def test_remote_buttons(make, tmp_path, monkeypatch):
    board = FakeBoard(native=True)
    w = make(board)

    def pick(dialog):
        combo = dialog.combos["f2"]
        combo.setCurrentIndex(combo.findData("KEY_F12"))                      # red: Steam screenshot
        dialog.combos["f3"].setCurrentIndex(dialog.combos["f3"].findData(None))
        return QDialog.DialogCode.Accepted
    monkeypatch.setattr(main_window.RemoteDialog, "exec", pick)
    w.edit_remote()
    table = tomllib.loads((tmp_path / "config/cecd/config.d/99-ps5-cec-manager.toml").read_text())["mappings"]
    assert table["f2"] == 88 and "f3" not in table and table["select"] == 28 and len(table) == 73
    assert ["systemctl", "--user", "try-restart", "cecd.service"] in board.calls

    seen = []
    monkeypatch.setattr(main_window.RemoteDialog, "exec", lambda d: (seen.append(d.choices()),
                                                                     QDialog.DialogCode.Rejected)[1])
    w.edit_remote()
    assert seen[0]["f2"] == "KEY_F12" and seen[0]["f3"] is None and seen[0]["select"] == ""


def test_remote_buttons_offers_every_button_of_cecd(make, monkeypatch):
    sizes = []
    monkeypatch.setattr(main_window.RemoteDialog, "exec", lambda d: (sizes.append(d.table.rowCount()),
                                                                     QDialog.DialogCode.Rejected)[1])
    make(FakeBoard(native=True)).edit_remote()
    assert sizes == [74]


def test_two_adapters_uses_the_one_with_a_display(make, dev_root):
    (dev_root / "cec1").touch()

    class TwoAdapters(FakeBoard):
        def __call__(self, argv):
            if argv[0] == "cec-ctl" and argv[1:] == ["-d", str(dev_root / "cec0")]:
                return Result(0, INFO.replace("1.0.0.0", "f.f.f.f"))
            return super().__call__(argv)
    w = make(TwoAdapters())
    assert w.adapter.device == str(dev_root / "cec1")
    assert f"Also here: {dev_root / 'cec0'}" in w.adapter_note.text()


def test_an_adapter_named_playback_gets_the_ps5s_name(make):
    board = FakeBoard()                         # configured by a plain cec-ctl --playback: the TV lists "Playback"
    w = make(board)
    assert w.adapter.osd_name == "Playback"
    w.tv_standby()
    w.tv_standby()
    assert len(board.sent("--playback")) == 1 and w.adapter.osd_name == "PS5"
    assert board.sent("name=PS5")                    # the TV hears the new name at once


def test_cecd_names_the_adapter_itself(make):
    board = FakeBoard(native=True)
    make(board).tv_standby()
    assert not board.sent("--playback")


def test_no_horizontal_scrollbar(make, qapp):
    """The window's lines fit its width, also with a larger font than KDE's default (Noto Sans 10)."""
    from PyQt6.QtGui import QFont
    font = qapp.font()
    qapp.setFont(QFont(font.family(), 11))
    try:
        w = make(FakeBoard())
        scroll = w.centralWidget()
        assert scroll.widget().minimumSizeHint().width() <= w.width() - scroll.verticalScrollBar().sizeHint().width()
    finally:
        qapp.setFont(font)


def test_buttons_keep_the_desktops_look(make):
    """Plain buttons in the desktop's own gray; Turn TV on has no outline of its own."""
    from PyQt6.QtWidgets import QPushButton
    w = make(FakeBoard())
    assert w.centralWidget().widget().styleSheet() == "" and w.on_button.styleSheet() == ""
    assert not any(b.isCheckable() for b in w.centralWidget().widget().findChildren(QPushButton))


def test_the_four_boxes_have_four_colours(make):
    """Left to right: dark blue, orange, dark blue, purple, as each box's left edge on the theme's surface."""
    w = make(FakeBoard())
    boxes = (w.adapter_box, w.address_box, w.display_box, w.power_box)
    colours = [box.styleSheet().split("border-left:4px solid ")[1].split(";")[0] for box in boxes]
    assert colours == [main_window.DARK_BLUE, main_window.ORANGE, main_window.DARK_BLUE, main_window.PURPLE]


def test_the_power_button_option(make, sys_root, monkeypatch):
    monkeypatch.setattr(main_window.getpass, "getuser", lambda: "player")
    (sys_root / "power").mkdir(exist_ok=True)
    (sys_root / "power" / "state").write_text("freeze\n")              # a kernel with sleep

    class Desktop(FakeBoard):
        def __call__(self, argv):
            if argv[0] == "kreadconfig6":
                self.calls.append(argv)
                return Result(0, "64\n")                                # the desktop's own action before
            return super().__call__(argv)

    board = Desktop(native=True)
    w = make(board)
    w.refresh()
    assert not w.button_box.isChecked() and w.button_box.isEnabled()
    w.button_box.setChecked(True)
    root = [c for c in board.calls if c[0] == "pkexec"]
    assert root[-1][-3:] == ["power-button", "on", "player"]
    assert board.calls[[c[0] for c in board.calls].index("kwriteconfig6")][-1] == "0"   # nothing: the watcher sleeps
    reload = [c for c in board.calls if c[0] == "gdbus"][-1]                    # the desktop reads its new action
    assert reload[-1] == "org.kde.Solid.PowerManagement.reparseConfiguration" and "--session" in reload
    unit = (w.config_dir / "systemd/user/ps5-cec-manager-watch.service").read_text()
    assert "--power-button" in unit and w.button_box.isChecked()
    assert not w.boxes["suspend_tv"].isEnabled() and not w.boxes["wake_tv"].isEnabled()
    assert w.boxes["uinput"].isEnabled()
    w.button_box.setChecked(False)
    assert [c for c in board.calls if c[0] == "pkexec"][-1][-2:] == ["power-button", "off"]
    assert [c for c in board.calls if c[0] == "kwriteconfig6"][-1][-1] == "64"        # the action from before
    assert not (w.config_dir / "systemd/user/ps5-cec-manager-watch.service").exists()
