# SPDX-License-Identifier: GPL-3.0-or-later
"""The one window opens offscreen with the suite's header, shows the cores and threads of a fake sysfs reading and
runs the test. The script runs in a fake session here: the tests see the arguments it would get and play its events
back."""

from __future__ import annotations

import pytest
from PyQt6.QtWidgets import QMessageBox

from cores_threads import main_window, progress
from cores_threads.session import ScriptSession

SCRIPT = "/opt/test/ps5-cores.sh"
EIGHT = {core: [2 * core, 2 * core + 1] for core in range(8)}


@pytest.fixture(autouse=True)
def cpu(monkeypatch):
    """What sysfs reports: 8 cores of 2 threads unless a test changes it."""
    board = {"threads": dict(EIGHT), "offline": 0, "speed": 3200, "stress-ng": "/usr/bin/stress-ng", "sudo": False}
    monkeypatch.setattr(progress, "core_threads", lambda cpu_dir=None: dict(board["threads"]))
    monkeypatch.setattr(progress, "online_threads",
                        lambda cpu_dir=None: sum(len(t) for t in board["threads"].values()))
    monkeypatch.setattr(progress, "offline_threads", lambda cpu_dir=None: board["offline"])
    monkeypatch.setattr(progress, "top_speed", lambda cpu_dir=None: board["speed"])
    monkeypatch.setattr(progress, "log_needs_password", lambda: board["sudo"])
    monkeypatch.setattr(main_window.shutil, "which", lambda name: board.get(name))
    return board


@pytest.fixture
def results(home):
    """Writes the script's files where the window reads them."""
    folder = home / ".local" / "share" / "ps5-cores"
    folder.mkdir(parents=True)

    def write(runs=(), rounds=3, cores="0 1 2 3 4 5 6 7", time=60):
        (folder / "config").write_text(f"CORES={cores}\nCREATED=2026-12-13 22:09:32\nROUNDS={rounds}\nTIME={time}\n"
                                       "LOAD_TOOL=stress-ng\nRAS=0\n")
        (folder / "runs.tsv").write_text("".join(
            f"2026-12-13 22:10:32\tbc5c8057\t{r}\t{item}\t0-15\t{outcome}\t0\t0\t57\t3491\t-\t{time}\tstress-ng\t-\n"
            for r, item, outcome in runs))
        return folder
    return write


@pytest.fixture
def runs(monkeypatch):
    """The arguments of every script run, without running it; a run is busy until the test ends it."""
    calls = []

    def start(self, args, block_sleep=False):
        calls.append((list(args), block_sleep))
        self._running = True
    monkeypatch.setattr(ScriptSession, "start", start)
    return calls


@pytest.fixture(autouse=True)
def notes(monkeypatch):
    """The desktop notifications the window sends, without sending them."""
    sent = []
    monkeypatch.setattr(main_window.notify, "notify", lambda summary, body: sent.append((summary, body)) or True)
    return sent


@pytest.fixture
def asked(monkeypatch):
    """The questions the window asks, each answered with Yes."""
    texts = []
    monkeypatch.setattr(QMessageBox, "question",
                        lambda parent, title, text, *a, **k: texts.append(text) or QMessageBox.StandardButton.Yes)
    return texts


def control(outcome="PASS", rounds=3):
    return [(r, "control", outcome) for r in range(1, rounds + 1)]


def cores(bad=(), rounds=3, upto=None):
    attempts = [(r, f"core{c}", "MCE" if c in bad else "PASS") for r in range(1, rounds + 1) for c in range(8)]
    return attempts[:upto] if upto is not None else attempts


def window():
    return main_window.MainWindow(SCRIPT)


def end(w, code=0):
    """The script ends."""
    w.session._running = False
    w._on_finished(code)


def test_the_suite_header(qapp):
    w = window()
    assert w.windowTitle().startswith("PS5 Cores and Threads")
    assert [box.caption.text() for box in w.boxes] == ["Cores on", "Threads on", "Threads off", "Top speed",
                                                       "Attempts done"]
    assert [pill.text() for pill in w.pills] == ["Test cores", "Stop", "Report", "Start over"]
    assert w.advanced.isHidden() and w.output.isHidden()


def test_cores_and_threads_without_a_test(qapp):
    w = window()
    assert w.state.text() == "8 cores, 16 threads" and w.state.kind == "ok"
    assert [box.value.text() for box in w.boxes] == ["8", "16", "0", "3200 MHz", "—"]
    assert w.core_map.states == {core: "on" for core in range(8)}
    assert w.core_map.cells[3].text() == "Core 3\nThreads 6 and 7\nOn"
    assert w.test_pill.isEnabled() and w.test_pill.caption.text() == "Click to start"
    assert not w.stop_pill.isEnabled() and not w.report_pill.isEnabled() and not w.reset_pill.isEnabled()
    assert "without a password" in w.hint.text() and "about 4 h 50 min" in w.hint.text()    # 27 attempts of 600 s


def test_another_cpu(qapp, cpu):
    """What the system reports is shown, whatever it is: 6 cores, one with a thread off, and no highest clock."""
    cpu["threads"] = {0: [0, 6], 1: [1, 7], 2: [2, 8], 4: [3, 9], 5: [4, 10], 6: [5]}
    cpu["offline"], cpu["speed"] = 1, 0
    w = window()
    assert w.state.text() == "6 cores, 11 threads" and w.state.kind == "warn"
    assert [box.value.text() for box in w.boxes] == ["6", "11", "1", "—", "—"]
    assert list(w.core_map.cells) == [0, 1, 2, 4, 5, 6]
    assert w.core_map.cells[6].text() == "Core 6\nThread 5\nOn"


def test_no_cores_read(qapp, cpu):
    cpu["threads"] = {}
    w = window()
    assert w.state.text() == "The cores could not be read" and not w.test_pill.isEnabled()


def test_without_the_load_tool(qapp, cpu):
    cpu["stress-ng"] = None
    w = window()
    assert not w.test_pill.isEnabled() and w.hint.text().startswith("stress-ng was not found.")


def test_test_cores_asks_first(qapp, runs, asked, cpu):
    w = window()
    w.test_pill.click()
    assert asked[0].startswith("Test the cores?\n\n")
    assert "All cores run a CPU load together, 3 rounds." in asked[0]
    assert asked[0].endswith("You won't be asked for your password.")
    assert runs == [(["-t", "600", "-r", "3"], True)]           # a test keeps the board awake
    assert w.testing and w.test_pill.text() == "Testing" and not w.test_pill.isEnabled()
    assert w.stop_pill.isEnabled() and not w.reset_pill.isEnabled()


def test_the_question_names_the_password(qapp, runs, asked, cpu):
    cpu["sudo"] = True
    window().test_pill.click()
    assert asked[0].endswith("You'll be asked for your password once.")


def test_no_starts_nothing(qapp, runs, monkeypatch):
    monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: QMessageBox.StandardButton.No)
    w = window()
    w.test_pill.click()
    assert runs == [] and not w.testing


def test_the_map_follows_the_test(qapp, runs, asked, results):
    w = window()
    w.test_pill.click()
    results(control()[:1])
    w._on_notice(["attempt", "2", "control"])
    assert set(w.core_map.states.values()) == {"now"}           # all cores together
    assert w.state.text() == "Testing all cores together, round 2 of 3"
    results(control() + cores(upto=3))
    w._on_notice(["attempt", "1", "core3"])
    w._on_notice(["phase", "stress-ng"])
    w._on_notice(["load", "40", "60", "61", "3491"])
    assert [w.core_map.states[c] for c in range(8)] == ["ok", "ok", "ok", "now", "wait", "wait", "wait", "wait"]
    assert w.state.text() == "Testing core 3, round 1 of 3"
    assert w.hint.text() == "Now: round 1, core 3 · stress-ng 40 of 60 s · 61 °C · 3491 MHz"
    assert w.count_box.value.text() == "6 of 27"


def test_stop_and_go_on(qapp, runs, asked, results, notes):
    w = window()
    w.test_pill.click()
    results(control() + cores(upto=2))
    end(w, 130)                                                 # Stop
    assert not notes and w.state.text() == "Paused, 5 of 27 attempts done"
    assert w.test_pill.text() == "Go on" and w.test_pill.isEnabled() and w.report_pill.isEnabled()
    assert w.hint.text() == "Stopped. The attempt runs again when you go on."
    w.refresh_button.click()
    assert w.hint.text() == "Stopped. The attempt runs again when you go on."
    w.test_pill.click()                                         # no second question
    assert len(asked) == 1 and len(runs) == 2 and runs[1] == (["-t", "60", "-r", "3"], True)


def test_every_core_healthy(qapp, runs, asked, results, notes):
    w = window()
    w.test_pill.click()
    results(control() + cores())
    end(w)
    assert w.state.text() == "Every core is healthy" and w.state.kind == "ok"
    assert set(w.core_map.states.values()) == {"ok"}
    assert w.hint.text() == "Every core passed every round, together and alone."
    assert notes == [("Core test passed", "Every core passed every round, together and alone.")]
    assert not w.test_pill.isEnabled() and w.test_pill.caption.text() == "Done" and w.reset_pill.isEnabled()


def test_a_core_that_fails(qapp, runs, asked, results, notes):
    w = window()
    w.test_pill.click()
    runs_done = control() + cores(bad=(5,))
    runs_done[runs_done.index((2, "core6", "PASS"))] = (2, "core6", "VERIFY-FAIL")
    results(runs_done)
    end(w)
    assert w.state.text() == "2 of 8 cores failed" and w.state.kind == "bad"
    assert w.core_map.states[5] == "bad" and w.core_map.states[6] == "random" and w.core_map.states[0] == "ok"
    assert w.hint.text() == ("Failed every time: core 5. That points to a bad core.<br>"
                             "Failed at random: core 6. That points to power or heat.")
    assert notes == [("Core test done", "Fails every time: core5. Fails at random: core6.")]


def test_all_cores_together_fail(qapp, runs, asked, results, notes):
    w = window()
    w.test_pill.click()
    results([(1, "control", "PASS"), (2, "control", "MCE"), (3, "control", "PASS")])
    w._on_notice(["control-failed"])
    end(w, 1)
    assert w.state.text() == "Stopped, all cores together failed"
    assert w.hint.text().startswith("Round 2 of all cores together ended with MCE: the kernel logged machine-check")
    assert "no core was tested on its own" in w.hint.text()
    assert notes[0][0] == "Core test stopped" and "All cores together failed with MCE" in notes[0][1]
    assert not w.test_pill.isEnabled()
    assert set(w.core_map.states.values()) == {"wait"}


def test_the_script_stops_with_an_error(qapp, runs, asked, notes):
    w = window()
    w.test_pill.click()
    w._on_line("ERROR: stress-ng not found. Install it, or use --load mprime.")
    end(w, 1)
    assert w.hint.text() == "ps5-cores.sh stopped: stress-ng not found. Install it, or use --load mprime."
    assert notes and notes[0][0] == "Core test stopped"


def test_a_core_of_the_run_that_is_off_now(qapp, results, cpu):
    cpu["threads"] = {core: threads for core, threads in EIGHT.items() if core != 7}
    results(control() + cores(upto=7))
    w = window()
    assert w.core_map.states[7] == "off" and w.core_map.cells[7].text() == "Core 7\nNo thread on\nOff"


def test_start_over_asks_and_resets(qapp, runs, asked, results):
    folder = results(control())
    (folder / "tools-wizard").write_text("warnings=busy\n")
    w = window()
    w.reset_pill.click()
    assert asked[0].startswith("Delete the core test results and start over?")
    assert runs == [(["--reset"], False)] and not (folder / "tools-wizard").exists()
    answers = []
    w.session.send = answers.append
    w._on_notice(["ask", "reset"])
    assert answers == ["y"]                                     # the window asked already


def test_report(qapp, runs, results):
    results(control())
    w = window()
    w.report_pill.click()
    assert runs == [(["--status"], False)] and not w.output.isHidden()
    w._on_line("Report and all logs copied to /home/you/Desktop/ps5-cores/")
    end(w)
    assert w.hint.text() == "The report is in /home/you/Desktop/ps5-cores/"


def test_the_scripts_questions(qapp, runs, asked, results):
    folder = results(control()[:1])
    (folder / "pending").write_text("2 control an-older-boot 0-15 60 stress-ng\n")
    w = window()
    answers = []
    w.session.send = answers.append
    w._on_notice(["ask", "crash"])
    assert asked[-1].startswith("Did the board freeze, crash or restart by itself?\n\nRound 2, all cores together")
    w._on_line("=== Before you start ===")
    w._on_line("- The system is busy (load 5). Background work on the tested cores muddies the result.")
    w._on_notice(["ask", "warnings"])
    assert "The system is busy (load 5)." in asked[-1]
    w._on_line("=== Before you start ===")
    w._on_line("- The system is busy (load 5). Background work on the tested cores muddies the result.")
    count = len(asked)
    w._on_notice(["ask", "warnings"])                           # asked once for this test
    assert len(asked) == count
    w._on_notice(["ask", "settings"])
    assert asked[-1].startswith("Go on with the new settings?")
    assert answers == ["y", "y", "y", "y"]


def test_a_started_test_keeps_its_settings(qapp, results):
    results(control(rounds=2)[:1], rounds=2, time=120)
    w = window()
    assert w.time_spin.value() == 120 and w.rounds_spin.value() == 2
    assert w.options().to_args() == ["-t", "120", "-r", "2"]


def test_advanced_reaches_the_script(qapp, runs, asked, cpu):
    cpu["mprime"] = "/usr/bin/mprime"
    w = window()
    w.show_advanced(True)
    w.time_spin.setValue(120)
    w.rounds_spin.setValue(1)
    w.load_combo.setCurrentText("both")
    w.ras_pill.setChecked(True)
    w.test_pill.click()
    assert asked[0].endswith("You'll be asked for your password once.")     # the hardware log needs it
    assert runs == [(["-t", "120", "-r", "1", "--load", "both", "--rasdaemon"], True)]
