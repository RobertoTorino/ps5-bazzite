# SPDX-License-Identifier: GPL-3.0-or-later
"""The window says whether the recorder runs, starts and stops it through the helper, and shows the minutes around a
time. The service is a fake here: the tests see the actions it would get."""

from __future__ import annotations

from pathlib import Path

from ps5_core.full import popups
from flight_recorder import APP_ID, INFO, LOGO_PATH, ROOT, __version__, main_window, reader, service
from flight_recorder.time_dialog import NOW, TimeDialog


class Fake:
    def __init__(self, **state):
        self.state, self.actions, self.problem = service.State(**state), [], ""

    def read(self):
        return self.state

    def run(self, action):
        self.actions.append(action)
        return self.problem


def window(recordings, fake):
    w = main_window.MainWindow(recordings, fake.read, fake.run)
    w.timer.stop()
    w.jobs = []
    w.worker.start = lambda job: w.jobs.append(job) or True         # kept: click() runs it on this thread
    return w


def click(w, pill):
    """A click, and the action it started brought to its end."""
    pill.click()
    while w.jobs:
        w._action_done(w.jobs.pop(0)())


def table(w, group, row):
    return [cell.text() for cell in w.tables[group].cells[row]]


def test_a_running_recorder(qapp, recordings):
    w = window(recordings, Fake(installed=True, running=True, at_boot=True, since="17:34"))
    assert w.state_card.value.text() == "Recording" and w.state_card.value.property("part") == "good"
    assert w.since_card.value.text() == "17:34" and w.days_card.value.text() == "2 of 7"
    assert w.run_button.accessibleName() == "Stop" and w.boot_button.lit and w.boot_button.isEnabled()
    assert table(w, 1, 2) == ["1850 MHz", "1000 MHz", "1850 MHz"]
    assert w.shown_card.value.text() == "00:43 to 00:52" and "steam  420 s" in w.busiest.text()
    w.grab()


def test_every_recorded_value_has_one_place(qapp):
    shown = [column for _title, names in main_window.GROUPS for column in names]
    assert sorted(shown) == sorted(column for column, *_rest in reader.VALUES)


def test_the_minutes_around_a_chosen_time(qapp, recordings, monkeypatch):
    w = window(recordings, Fake(installed=True, running=True))
    asked = []

    def answer(hour, minute, result=TimeDialog.DialogCode.Accepted):
        def ask(dialog):
            asked.append([dialog.day.itemText(i) for i in range(dialog.day.count())])
            dialog.hour.setCurrentIndex(hour)
            dialog.minute.setCurrentIndex(minute)
            return result
        monkeypatch.setattr(popups, "ask", ask)
        w.time_button.click()
    answer(0, 42)
    assert asked == [["27-11-2026", "26-11-2026"]] and w.chosen == ("2026-11-27", (0, 42))
    assert table(w, 1, 2) == ["1850 MHz", "1000 MHz", "1850 MHz"]
    assert w.tables[0].heads[0].text() == "Last" and w.shown_card.value.text() == "00:40 to 00:47"
    w.looks = 1
    w.look()                                            # a chosen time stays
    assert w.shown_card.value.text() == "00:40 to 00:47"
    answer(3, 3, TimeDialog.DialogCode.Rejected)
    assert w.chosen == ("2026-11-27", (0, 42))
    answer(12, 0)
    assert w.busiest.text() == "No lines were recorded in these minutes." and table(w, 1, 2) == ["", "", ""]
    answer(0, 0, NOW)
    assert w.chosen is None and w.tables[0].heads[0].text() == "Now"


def test_the_time_dialog_opens_dressed(qapp, recordings, monkeypatch):
    w = window(recordings, Fake(installed=True, running=True))
    dialog = TimeDialog(["2026-11-27"], "2026-11-27", (0, 46), w)
    monkeypatch.setattr(dialog, "exec", lambda: dialog.grab() and 0)
    popups.ask(dialog)
    assert dialog.chosen() == ("2026-11-27", (0, 46))


def test_install_asks_first(qapp, recordings, monkeypatch):
    fake = Fake()
    w = window(recordings, fake)
    assert w.run_button.accessibleName() == "Install" and not w.boot_button.isEnabled()
    assert w.since_card.value.text() == "—" and w.state_card.value.text() == "Not installed"
    asked = []
    monkeypatch.setattr(popups, "confirm", lambda *question: asked.append(question[1:]) and False)
    click(w, w.run_button)
    assert fake.actions == [] and asked[0][0] == "Install the flight recorder?" and asked[0][2] == "Install"
    assert asked[0][1].endswith("You'll be asked for your password.")
    monkeypatch.setattr(popups, "confirm", lambda *question: True)
    click(w, w.run_button)
    assert fake.actions == ["install"]


def test_stop_start_and_at_boot(qapp, recordings):
    fake = Fake(installed=True, running=True, at_boot=True)
    w = window(recordings, fake)
    click(w, w.run_button)
    fake.state = service.State(installed=True, running=False, at_boot=True)
    w.refresh()
    assert w.run_button.accessibleName() == "Start" and w.state_card.value.text() == "Stopped"
    click(w, w.run_button)
    click(w, w.boot_button)
    fake.state = service.State(installed=True, running=True, at_boot=False)
    w.refresh()
    assert not w.boot_button.lit
    click(w, w.boot_button)
    assert fake.actions == ["stop", "start", "boot-off", "boot-on"]


def test_a_failed_action_says_why(qapp, recordings):
    fake = Fake(installed=True, running=True)
    w = window(recordings, fake)
    fake.problem = "no such unit"
    click(w, w.run_button)
    assert w.message.text() == "no such unit"
    fake.problem = ""
    click(w, w.run_button)
    assert w.message.text() == ""


def test_an_older_installed_recorder_is_replaced_at_start(qapp, recordings):
    fake = Fake(installed=True, running=False, current=False)
    w = window(recordings, fake)
    assert "is from another version" in w.message.text()
    click(w, w.run_button)
    assert fake.actions == ["install"]


def test_the_service_state_and_its_commands(tmp_path):
    assert service.state(tmp_path) == service.State()
    lib = tmp_path / service.LIB
    lib.mkdir(parents=True)
    (lib / "recorder.py").write_bytes(service.RECORDER.read_bytes())
    (lib / "sensors.py").write_bytes(Path(service.sensors.__file__).read_bytes())
    answers = {"is-active": "active", "is-enabled": "enabled", "show": "Fri 2026-11-27 17:34:50 CET"}
    state = service.state(tmp_path, out=lambda argv: answers[argv[1]])
    assert state == service.State(True, True, True, "17:34", True)
    (lib / "sensors.py").write_text("# another core's\n")
    assert not service.state(tmp_path, out=lambda argv: "inactive").current
    (lib / "sensors.py").write_bytes(Path(service.sensors.__file__).read_bytes())
    (lib / "recorder.py").write_text("# older\n")
    assert not service.state(tmp_path, out=lambda argv: "inactive").current
    assert service.command("stop") == ["pkexec", "/usr/bin/python3", "-I", str(service.HELPER), "stop"]
    install = service.command("install")
    assert install[4:6] == ["install", str(service.RECORDER)] and install[6].endswith("ps5_core/sensors.py")


def test_version_is_the_single_source():
    assert (ROOT / "VERSION").read_text(encoding="utf-8").strip() == __version__ == INFO.version


def test_icons_are_beside_the_package():
    assert LOGO_PATH.is_file() and LOGO_PATH.name == f"{APP_ID}.webp"
    assert (ROOT / "images" / f"{APP_ID}-128.png").is_file()
