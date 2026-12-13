# SPDX-License-Identifier: GPL-3.0-or-later

"""The one window of Cores and Threads (owner, 13-12-2026: the PS5 runs all its cores, so the unlock is gone and the
map and the test stay). It shows the cores and threads the system reports, without a password, and runs
ps5-cores.sh itself (session.py) to test them: all cores together first, then each core on its own.

Everything the window shows comes from sysfs and from the files the script keeps (progress.py), so it picks up where
the test was after it is closed or the board restarts.

The layout: the suite's header (the title, the state beside it, the share, refresh and info symbols), a row of status
boxes, a row with the actions as pills, the map of the cores with its legend, one or two short lines, and the
Details (the script's output) and Advanced (load, rounds, load tool, Hardware log) pills at the right end."""

from __future__ import annotations

import shutil
import time

from PyQt6.QtCore import QByteArray, QProcess, QProcessEnvironment, QSettings, Qt, QTimer, QUrl
from PyQt6.QtGui import QDesktopServices
from PyQt6.QtWidgets import (
    QApplication, QComboBox, QFrame, QHBoxLayout, QLabel, QMessageBox, QPlainTextEdit, QScrollArea, QSpinBox,
    QVBoxLayout, QWidget,
)

from ps5_core.theme import ACCENT, BLUE, GREEN, GREY, ORANGE, RED, muted
from ps5_core.widgets import (
    ActionPill, AppHeader, MetricBox, RefreshButton, ShareButton, StatusText, hint_label, same_width,
)

from . import APP_NAME, __version__, notify, progress, results, share
from .core_map import LEGEND, CoreMap
from .options import (
    DEFAULT_LOAD_TOOL, DEFAULT_ROUNDS, DEFAULT_TIME_SECS, LOAD_TIPS, LOAD_TOOLS, MAX_ROUNDS, MIN_ROUNDS, MIN_TIME_SECS,
    BisectOptions,
)
from .session import ScriptSession
from .widgets import SudoDialog, TogglePill

TASKBAR = 80                            # the room kept free under the window, for a taskbar
WIDTH = 900                             # it opens this wide, and is never narrower
COOL_DOWN = 30                          # the script's pause between two attempts, in seconds

ABOUT = ("Cores and Threads shows the CPU cores and threads your board runs, as the system reports them. It reads "
         "them without a password and changes nothing.<br><br><b>Test cores</b> runs a CPU load that checks its own "
         "results. All cores run it together first, as a check of the board itself. Then each core runs it on its "
         "own. The test also counts the hardware errors in the kernel log.<br><br>"
         "<a href='https://robertotorino.github.io/ps5-bazzite/apps/cores/'>Cores and Threads in the wiki</a>")

OUTCOMES = {
    "PASS": "passed",
    "CRASH-LOAD": "the system went down under load",
    "MCE": "the kernel logged machine-check errors",
    "VERIFY-FAIL": "stress-ng found wrong results",
    "LOAD-FAIL": "the load tool stopped early",
    "OFFLINE": "the core's threads were off",
    "MPRIME-FAIL": "mprime found wrong results",
    "RAS-ERROR": "rasdaemon recorded hardware errors",
}


def _minutes(attempts: int, secs: int, load_tool: str = DEFAULT_LOAD_TOOL) -> str:
    load = secs * (2 if load_tool == "both" else 1)
    total = attempts * (load + 20 + COOL_DOWN) // 60
    total = max(5, round(total / 5) * 5)
    if total < 60:
        return f"about {total} minutes"
    hours, minutes = divmod(total, 60)
    return f"about {hours} h {minutes} min" if minutes else f"about {hours} h"


def _item(item: str) -> str:
    """An item of the script in words: "all cores together", "core 3"."""
    return "all cores together" if item == "control" else item.replace("core", "core ", 1)


def _items(items: list[str]) -> str:
    """"core 3", "cores 3 and 7", "cores 1, 3 and 7"."""
    numbers = [it.removeprefix("core") for it in items]
    if len(numbers) == 1:
        return f"core {numbers[0]}"
    return "cores " + ", ".join(numbers[:-1]) + f" and {numbers[-1]}"


class MainWindow(QWidget):
    def __init__(self, script: str, parent: QWidget | None = None):
        super().__init__(parent)
        self.script = script
        self.setWindowTitle(f"{APP_NAME} {__version__}")
        self.session = ScriptSession(script, self)
        self.session.line.connect(self._on_line)
        self.session.notice.connect(self._on_notice)
        self.session.password.connect(self._on_password)
        self.session.finished.connect(self._on_finished)

        self.job = ""                                # what the session runs: test, reset, report
        self.live: dict[str, str] = {}               # the attempt that runs now: round, item, phase, load
        self.errors: list[str] = []                  # the script's ERROR lines of the last job
        self.warnings: list[str] = []                # the lines under "Before you start"
        self._in_warnings = False
        self._wrong_password = False
        self._control_failed = False                 # the script stopped because all cores together failed
        self.note = ""                               # a line about what just happened, in place of the hint

        # The page scrolls when the window is lower than it, so the window can always shrink to fit the screen.
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.body = QWidget()
        self.scroll.setWidget(self.body)
        outer.addWidget(self.scroll)
        root = QVBoxLayout(self.body)
        root.setSpacing(10)
        root.addLayout(self._build_header())
        self.core_map = CoreMap()
        root.addWidget(self.core_map)
        self.legend = QLabel(LEGEND)
        self.legend.setStyleSheet(f"font-size:12px; color:{muted()};")
        root.addWidget(self.legend)
        # What the map shows or what the test found on the left, and Details and Advanced at the right end.
        bottom = QHBoxLayout()
        bottom.setSpacing(16)
        side = QVBoxLayout()
        side.setSpacing(4)
        # While a script runs: a turning symbol, what runs and for how long.
        self.running = QLabel()
        self.running.setStyleSheet(f"font-size:14px; font-weight:700; color:{ORANGE};")   # orange stands out
        self.running.hide()
        self._spin = QTimer(self)
        self._spin.setInterval(250)
        self._spin.timeout.connect(self._on_spin)
        self._spin_frame = 0
        self._busy_since = 0.0
        self.hint = hint_label("")
        side.addStretch(1)
        side.addWidget(self.running)
        side.addWidget(self.hint)
        side.addStretch(1)
        bottom.addLayout(side, 1)
        bottom.addLayout(self._build_buttons())
        root.addLayout(bottom)
        self.advanced = self._build_advanced()
        self.advanced.hide()
        root.addWidget(self.advanced)
        self.output = QPlainTextEdit()
        self.output.setReadOnly(True)
        self.output.setMaximumBlockCount(4000)
        self.output.setMinimumHeight(200)
        self.output.setPlaceholderText("What ps5-cores.sh prints appears here.")
        self.output.hide()
        root.addWidget(self.output, 1)
        root.addStretch(0)

        self.setMinimumWidth(WIDTH)
        self._restore_geometry()
        self.refresh()

    # ------------------------------------------------------------------ UI
    def _build_header(self) -> AppHeader:
        header = AppHeader(APP_NAME, __version__, ABOUT, "The version and what Cores and Threads does")
        self.state = StatusText()
        header.add_state(self.state)
        # The results as one file, for Google Drive, email or a phone: KDE's share list.
        self.share_button = ShareButton("Shares the test's results as one file")
        self.share_button.clicked.connect(self._share)
        self._share_held = False                        # KWin holds a share window (_hold_share)
        header.add_action(self.share_button)
        self.refresh_button = RefreshButton("Reads the cores, the threads and the test's results again")
        self.refresh_button.clicked.connect(self.refresh)
        header.add_action(self.refresh_button)
        self.cores_box = MetricBox("Cores on", GREY)
        self.threads_box = MetricBox("Threads on", GREY)
        self.off_box = MetricBox("Threads off", GREY)
        self.speed_box = MetricBox("Top speed", GREY)
        self.count_box = MetricBox("Attempts done", GREY)
        self.boxes = [self.cores_box, self.threads_box, self.off_box, self.speed_box, self.count_box]
        for box in self.boxes:
            header.add_second(box)
        same_width(self.boxes)
        header.second_row.addStretch(1)
        row = header.add_row()
        self.test_pill = ActionPill("Test cores", "Click to start", colour=ACCENT)
        self.test_pill.clicked.connect(self._test)
        self.stop_pill = ActionPill("Stop", "This attempt", "Stops the attempt as Ctrl+C does. It runs again later.",
                                    RED)
        self.stop_pill.clicked.connect(self._stop)
        self.report_pill = ActionPill("Report", "Save as a text file",
                                      "Writes the results so far to a text file on your Desktop.", BLUE)
        self.report_pill.clicked.connect(self._report)
        self.reset_pill = ActionPill("Start over", "Delete results",
                                     "Asks first. Then deletes the test's results and logs.", RED)
        self.reset_pill.clicked.connect(self._start_over)
        self.pills = [self.test_pill, self.stop_pill, self.report_pill, self.reset_pill]
        for pill in self.pills:
            row.addWidget(pill)
        same_width(self.pills)
        row.addStretch(1)
        return header

    def _build_buttons(self) -> QHBoxLayout:
        row = QHBoxLayout()
        row.setSpacing(8)
        self.details_button = ActionPill("Details", "Show", "Shows or hides what the script prints.")
        self.details_button.clicked.connect(lambda: self.show_details(self.output.isHidden()))
        self.advanced_button = ActionPill("Advanced", "Show", "Load time, rounds, the load tool and the hardware log.")
        self.advanced_button.clicked.connect(lambda: self.show_advanced(self.advanced.isHidden()))
        row.addWidget(self.details_button)
        row.addWidget(self.advanced_button)
        same_width([self.details_button, self.advanced_button])
        return row

    def _build_advanced(self) -> QWidget:
        """Load per attempt, Rounds per item, Load tool and Hardware log on one line."""
        panel = QWidget()
        row = QHBoxLayout(panel)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(8)
        settings = QSettings()
        self.time_spin = QSpinBox()
        self.time_spin.setRange(MIN_TIME_SECS, 36000)
        self.time_spin.setSingleStep(60)
        self.time_spin.setSuffix(" s")
        self.time_spin.setValue(int(settings.value("advanced/time", DEFAULT_TIME_SECS)))
        self.time_spin.setToolTip(f"How long the load runs in each attempt (-t). At least {MIN_TIME_SECS} s, "
                                  f"{DEFAULT_TIME_SECS} s by default.")
        self.rounds_spin = QSpinBox()
        self.rounds_spin.setRange(MIN_ROUNDS, MAX_ROUNDS)
        self.rounds_spin.setValue(int(settings.value("advanced/rounds", DEFAULT_ROUNDS)))
        self.rounds_spin.setToolTip("Attempts per item (-r). The cores' rounds are interleaved, so heat favors none.")
        self.load_combo = QComboBox()
        self.load_combo.addItems(LOAD_TOOLS)
        for index, tool in enumerate(LOAD_TOOLS):
            self.load_combo.setItemData(index, LOAD_TIPS[tool], Qt.ItemDataRole.ToolTipRole)
        self.load_combo.setCurrentText(str(settings.value("advanced/load_tool", DEFAULT_LOAD_TOOL)))
        self.load_combo.setToolTip("The load tool (--load). " + " ".join(LOAD_TIPS.values()))
        for caption, field in (("Load per attempt", self.time_spin), ("Rounds per item", self.rounds_spin),
                               ("Load tool", self.load_combo)):
            label = QLabel(caption)
            label.setStyleSheet("font-weight:600;")
            label.setBuddy(field)
            label.setToolTip(field.toolTip())
            row.addWidget(label)
            row.addWidget(field)
            row.addSpacing(10)
        self.ras_pill = TogglePill("Hardware log", "--rasdaemon: also count hardware errors with ras-mc-ctl. It "
                                   "needs rasdaemon and your password.",
                                   settings.value("advanced/rasdaemon", "false") == "true")
        row.addWidget(self.ras_pill)
        row.addStretch(1)
        for signal in (self.time_spin.valueChanged, self.rounds_spin.valueChanged, self.load_combo.currentTextChanged,
                       self.ras_pill.toggled):
            signal.connect(self._save_advanced)
        return panel

    def show_details(self, shown: bool) -> None:
        self.output.setVisible(shown)
        self.details_button.caption.setText("Hide" if shown else "Show")
        self._fit()

    def show_advanced(self, shown: bool) -> None:
        self.advanced.setVisible(shown)
        self.advanced_button.caption.setText("Hide" if shown else "Show")
        self._fit()

    def _fit(self) -> None:
        """The window as high as its page, at its width, but never higher than the screen leaves room for."""
        self.body.layout().activate()
        self.resize(self.width(), min(self.body.sizeHint().height() + 2, self._room()))

    def _room(self) -> int:
        """The screen's free height, less room for a taskbar (Wayland doesn't say where it is)."""
        screen = self.screen() or QApplication.primaryScreen()
        return screen.availableGeometry().height() - TASKBAR if screen else 800

    # --------------------------------------------------------------- window
    def _restore_geometry(self) -> None:
        geometry = QSettings().value("main_window/geometry")
        if isinstance(geometry, QByteArray):
            self.restoreGeometry(geometry)                  # where it was; its size comes from the page
        # As wide as the map's rows need, and as high as the page once it shows: before that, the page doesn't
        # know its height yet.
        self.resize(WIDTH, min(self.height(), self._room()))
        QTimer.singleShot(0, self._fit)

    def closeEvent(self, event) -> None:  # noqa: N802 (Qt override)
        if self.session.busy and self.job == "test":
            answer = QMessageBox.question(self, APP_NAME, "An attempt is still running. Close anyway?\n\n"
                                          "The attempt stops and runs again later.")
            if answer != QMessageBox.StandardButton.Yes:
                event.ignore()
                return
            self.session.stop()
        self.session.close()
        if self._share_held:
            self._kwin("unloadScript", [share.KWIN_PLUGIN])      # the share window's script
        QSettings().setValue("main_window/geometry", self.saveGeometry())
        super().closeEvent(event)

    # ------------------------------------------------------------- advanced
    def _save_advanced(self) -> None:
        settings = QSettings()
        settings.setValue("advanced/time", self.time_spin.value())
        settings.setValue("advanced/rounds", self.rounds_spin.value())
        settings.setValue("advanced/load_tool", self.load_combo.currentText())
        settings.setValue("advanced/rasdaemon", "true" if self.ras_pill.isChecked() else "false")
        self._render()

    def _take_run_settings(self) -> None:
        """A test that has started keeps its own load, rounds and load tool: the fields show them, so going on
        doesn't change them. The script asks first when you change them during a run."""
        p = self.p
        if not p.started or self.session.busy:
            return
        for field, value in ((self.time_spin, p.time_secs), (self.rounds_spin, p.rounds)):
            field.setValue(value)
        self.load_combo.setCurrentText(p.load_tool if p.load_tool in LOAD_TOOLS else DEFAULT_LOAD_TOOL)
        self.ras_pill.setChecked(p.ras)

    def options(self) -> BisectOptions:
        return BisectOptions(time_secs=self.time_spin.value(), rounds=self.rounds_spin.value(),
                             load_tool=self.load_combo.currentText(), rasdaemon=self.ras_pill.isChecked())

    # ---------------------------------------------------------------- state
    def refresh(self) -> None:
        """Reads the cores, the threads and the test's files again, and shows them."""
        self.p = progress.load()
        self.wizard = progress.read_wizard()
        self._read_cpu()
        self._take_run_settings()
        self._render()

    def _read_cpu(self) -> None:
        self.threads = progress.core_threads()          # the online threads of each core
        self.online = progress.online_threads()
        self.offline = progress.offline_threads()
        self.speed = progress.top_speed()

    def _cores(self) -> dict[int, list[int]]:
        """The cores of the map: the ones online now, and the run's cores that are off now."""
        cores = dict(self.threads)
        for core in self.p.cores:
            cores.setdefault(core, [])
        return dict(sorted(cores.items()))

    @property
    def testing(self) -> bool:
        return self.session.busy and self.job == "test"

    def _map(self) -> dict[int, str]:
        """The state of each core: on, off, not tested, testing, healthy, fails or random."""
        current = self.live.get("item", "") if self.testing else ""
        states = {}
        for core, threads in self._cores().items():
            if not threads:
                states[core] = "off"
            elif current in ("control", f"core{core}"):
                states[core] = "now"
            elif not self.p.started:
                states[core] = "on"
            else:
                states[core] = {"good": "ok", "bad": "bad", "random": "random"}.get(
                    self.p.verdict(f"core{core}"), "wait")
        return states

    def _missing_tool(self) -> str:
        """The load tool the test can't start without, or nothing."""
        tool = self.load_combo.currentText()
        if tool in ("stress-ng", "both") and not shutil.which("stress-ng"):
            return "stress-ng"
        return ""

    def _estimate(self, attempts: int) -> str:
        opts = self.options()
        return _minutes(attempts, opts.time_secs, opts.load_tool)

    # --------------------------------------------------------------- render
    def _render(self) -> None:
        p = self.p
        self.core_map.set_cores(self._cores(), self._map())
        self._render_boxes()
        self._render_state()
        busy = self.session.busy
        missing = self._missing_tool()
        if self.testing:
            self.test_pill.set_value("Testing", "")
            self.test_pill.caption.setText("It runs by itself")
        elif not p.started:
            self.test_pill.set_value("Test cores", "Asks first. Then tests all cores together, and each core alone.")
            self.test_pill.caption.setText("Click to start")
        elif p.finished or p.stopped:
            self.test_pill.set_value("Test cores", "The test is done. Start over to test again.")
            self.test_pill.caption.setText("Done")
        else:
            self.test_pill.set_value("Go on", "Runs the attempts that are left in this window.")
            self.test_pill.caption.setText("Run the next attempt")
        self.test_pill.setEnabled(not busy and not missing and bool(self.threads)
                                  and not (p.started and (p.finished or p.stopped)))
        self.stop_pill.setEnabled(self.testing)
        self.report_pill.setEnabled(p.started and not busy)
        has_results = results.has_results()
        self.reset_pill.setEnabled(has_results and not busy)
        self.share_button.setEnabled(has_results)
        self.hint.setText(self.note or self._hint(missing))

    def _render_boxes(self) -> None:
        cores = [core for core, threads in self.threads.items() if threads]
        if cores:
            self.cores_box.set_value(str(len(cores)), f"Cores online now: {' '.join(map(str, cores))}")
            self.cores_box.set_colour(GREEN)
            self.threads_box.set_value(str(self.online), "Threads online now, as the system reports them.")
            self.threads_box.set_colour(GREEN)
        else:
            for box in (self.cores_box, self.threads_box):
                box.set_value("—", "The cores could not be read.")
                box.set_colour(GREY)
        self.off_box.set_value(str(self.offline), "Threads the system has turned off.")
        self.off_box.set_colour(ORANGE if self.offline else GREEN)
        if self.speed:
            self.speed_box.set_value(f"{self.speed} MHz", "The highest clock the system reports for a thread "
                                     "(cpuinfo_max_freq). The clock of the moment can read higher.")
            self.speed_box.set_colour(GREEN)
        else:
            self.speed_box.set_value("—", "The system reports no highest clock.")
            self.speed_box.set_colour(GREY)
        if self.p.started:
            self.count_box.set_value(f"{self.p.done()} of {self.p.total()}",
                                     "Attempts done of the test: all cores together, then each core alone.")
            self.count_box.set_colour(BLUE)
        else:
            self.count_box.set_value("—", "No test has started yet.")
            self.count_box.set_colour(GREY)

    def _render_state(self) -> None:
        """The state beside the title."""
        p = self.p
        cores = len([c for c, threads in self.threads.items() if threads])
        if self.testing and self.live.get("item"):
            self.state.set_status(f"Testing {_item(self.live['item'])}, round {self.live.get('round', '?')} of "
                                  f"{p.rounds}", "warn")
        elif self.testing:
            self.state.set_status("Testing", "warn")
        elif p.stopped:
            self.state.set_status("Stopped, all cores together failed", "bad")
        elif p.finished and p.healthy:
            self.state.set_status("Every core is healthy", "ok")
        elif p.finished:
            self.state.set_status(f"{len(p.bad()) + len(p.random())} of {len(p.cores)} cores failed", "bad")
        elif p.started:
            self.state.set_status(f"Paused, {p.done()} of {p.total()} attempts done", "info")
        elif not cores:
            self.state.set_status("The cores could not be read", "bad")
        else:
            self.state.set_status(f"{cores} cores, {self.online} threads", "warn" if self.offline else "ok")

    def _hint(self, missing: str) -> str:
        """One or two short lines under the map: what it shows, or what the test found."""
        p = self.p
        if self.testing:
            return self._live_hint() or "The test runs by itself. A notification tells you when it ends."
        if missing:
            return f"{missing} was not found. Install it, then click the refresh symbol."
        if not p.started:
            attempts = self.options().rounds * (1 + len(self.threads))
            return ("Read from the system, without a password. Nothing is changed.<br>"
                    f"The test takes {self._estimate(attempts)} with these settings.")
        if p.stopped:
            bad = p.control_failure()
            return (f"Round {bad.round} of all cores together ended with {bad.outcome}: "
                    f"{OUTCOMES.get(bad.outcome, 'it failed')}.<br>"
                    "The board, its power or its heat is at fault. So no core was tested on its own.")
        if p.finished:
            lines = []
            if p.bad():
                lines.append(f"Failed every time: {_items(p.bad())}. That points to a bad core.")
            if p.random():
                lines.append(f"Failed at random: {_items(p.random())}. That points to power or heat.")
            return "<br>".join(lines) or "Every core passed every round, together and alone."
        left = p.total() - p.done()
        nxt = p.next_attempt()
        return (f"{left} attempts left, {self._estimate(left)}.<br>"
                f"Next: round {nxt[0]}, {_item(nxt[1])}.")

    def _live_hint(self) -> str:
        if not self.live:
            return ""
        parts = [f"Now: round {self.live.get('round', '?')}, {_item(self.live.get('item', '?'))}"]
        if "load" in self.live:
            secs, total, temp, clock = (self.live["load"].split() + ["?"] * 4)[:4]
            parts += [f"{self.live.get('phase', 'load')} {secs} of {total} s", f"{temp} °C", f"{clock} MHz"]
        return " · ".join(parts)

    # -------------------------------------------------------------- actions
    def _test(self) -> None:
        """Test cores, or Go on once the test has started."""
        if self.session.busy:
            return
        if self.p.started:
            self._run_test()
            return
        opts = self.options()
        errors = opts.validate()
        if errors:
            QMessageBox.warning(self, APP_NAME, "\n".join(errors))
            return
        attempts = opts.rounds * (1 + len(self.threads))
        password = ("You'll be asked for your password once." if opts.rasdaemon or progress.log_needs_password()
                    else "You won't be asked for your password.")
        answer = QMessageBox.question(
            self, APP_NAME,
            "Test the cores?\n\n"
            f"All cores run a CPU load together, {opts.rounds} rounds.\n"
            f"Then each core runs it on its own, {opts.rounds} rounds each.\n"
            f"That takes {self._estimate(attempts)}. Nothing on the board is changed.\n"
            "A bad core can freeze the board. Save your work in other apps first.\n"
            "After a freeze, turn the board off and on, and open this window. It asks what happened.\n"
            f"{password}")
        if answer != QMessageBox.StandardButton.Yes:
            return
        progress.forget()
        self._run_test()

    def _run_test(self) -> None:
        self.live = {}
        self._control_failed = False
        self._run("test", self.options().to_args())

    def _stop(self) -> None:
        if self.testing:
            self.session.stop()

    def _start_over(self) -> None:
        answer = QMessageBox.question(
            self, APP_NAME,
            "Delete the core test results and start over?\n\n"
            "This deletes every result and log in ~/.local/share/ps5-cores.")
        if answer != QMessageBox.StandardButton.Yes:
            return
        progress.forget()
        self._run("reset", ["--reset"])

    def _share(self) -> None:
        path = results.pack()
        if share.available():
            argv, env = share.command(path, results.share_dir().parent / "share-list")
            proc = QProcess(self)
            proc.setProgram(argv[0])
            proc.setArguments(argv[1:])
            environment = QProcessEnvironment()
            for key, value in env.items():
                environment.insert(key, value)
            proc.setProcessEnvironment(environment)
            started, pid = proc.startDetached()
            if started:
                self._hold_share(pid)
                return
        QMessageBox.information(self, APP_NAME, f"The system has no share list, so the folder with {path.name} "
                                "opens.\n\nSend the file from there.")
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(path.parent)))

    def _hold_share(self, pid: int) -> None:
        """KWin keeps the share window above the others and out of the taskbar (share.KWIN_SCRIPT). Without KWin
        the window stays as plasmawindowed opens it."""
        try:
            path = share.kwin_script(pid, results.share_dir().parent / "share-list")
        except OSError:
            return
        self._kwin("unloadScript", [share.KWIN_PLUGIN])
        number = self._kwin("loadScript", [str(path), share.KWIN_PLUGIN])
        if number is not None and int(number) >= 0:
            self._kwin("run", [], f"/Scripting/Script{int(number)}", "org.kde.kwin.Script")
            self._share_held = True

    @staticmethod
    def _kwin(method: str, arguments: list, path: str = "/Scripting",
              interface: str = "org.kde.kwin.Scripting"):
        """One call to KWin on the session bus: its answer, or None without KWin."""
        from PyQt6.QtDBus import QDBusConnection, QDBusMessage
        bus = QDBusConnection.sessionBus()
        if not bus.isConnected():
            return None
        message = QDBusMessage.createMethodCall("org.kde.KWin", path, interface, method)
        message.setArguments(arguments)
        reply = bus.call(message)
        if reply.type() == QDBusMessage.MessageType.ErrorMessage or not reply.arguments():
            return None
        return reply.arguments()[0]

    def _report(self) -> None:
        self.show_details(True)
        self._run("report", ["--status"])

    # -------------------------------------------------------------- session
    def _run(self, job: str, args: list[str]) -> None:
        if self.session.busy:
            return
        self.job = job
        self.errors = []
        self.note = ""
        self._log(f"$ ps5-cores.sh {' '.join(args)}")
        try:
            self.session.start(args, block_sleep=job == "test")    # a test keeps the board awake until it ends
            self._start_spin()
        except OSError as exc:
            self.job = ""
            self.note = f"Could not start ps5-cores.sh: {exc}"
        self._render()

    RUNNING = {"test": "the test", "reset": "deleting the results", "report": "the report"}

    def _on_spin(self) -> None:
        """Turns the symbol and counts the seconds while the script runs."""
        busy = self.session.busy
        self.running.setVisible(busy)
        if not busy:
            self._spin.stop()
            return
        self._spin_frame = (self._spin_frame + 1) % 4
        what = self.RUNNING.get(self.job, "the script")
        if self.job == "test" and self.live.get("item"):
            what = f"round {self.live.get('round', '?')}, {_item(self.live['item'])}"
        secs = int(time.monotonic() - self._busy_since)
        self.running.setText(f"{'◐◓◑◒'[self._spin_frame]}  Running: {what} · {secs} s")

    def _start_spin(self) -> None:
        self._busy_since = time.monotonic()
        self._spin.start()
        self._on_spin()

    def _log(self, text: str) -> None:
        self.output.appendPlainText(text)

    def _follow(self) -> None:
        """Reads the test's files again during a run, so the map and the boxes show what runs now."""
        self.p = progress.load()
        self._read_cpu()

    def _on_line(self, text: str) -> None:
        self._log(text)
        if text.startswith("ERROR:"):
            self.errors.append(text[6:].strip())
        if text.startswith("=== Before you start"):
            self._in_warnings, self.warnings = True, []
        elif self._in_warnings and text.startswith("- "):
            self.warnings.append(text[2:])
        if "Sorry, try again" in text:
            self._wrong_password = True

    def _on_notice(self, words: list[str]) -> None:
        name, args = words[0], words[1:]
        if name == "attempt":
            self.live = {"round": args[0], "item": args[1]}
            self._follow()
        elif name == "phase":
            self.live["phase"] = args[0]
            self.live.pop("load", None)
        elif name == "load":
            self.live["load"] = " ".join(args)
        elif name == "result":
            self.live = {}
            self._follow()
        elif name == "control-failed":
            self._control_failed = True
        elif name == "ask":
            self._answer(args[0] if args else "question")
            return
        self._render()

    def _answer(self, question: str) -> None:
        yes, no = QMessageBox.StandardButton.Yes, QMessageBox.StandardButton.No
        if question == "reset":
            self.session.send("y")                  # the window asked already
        elif question == "crash":
            pending = self.p.pending
            what = f"Round {pending[0]}, {_item(pending[1])}" if len(pending) >= 2 else "The last attempt"
            answer = QMessageBox.question(
                self, APP_NAME, "Did the board freeze, crash or restart by itself?\n\n"
                f"{what} did not finish.\n"
                "Yes records it as a crash of that attempt.\n"
                "No means you restarted it by hand. Then the attempt runs again.", yes | no, yes)
            self.session.send("y" if answer == yes else "n")
        elif question == "warnings":
            self._in_warnings = False
            text = " | ".join(self.warnings)
            if self.wizard.get("warnings") == text:
                self.session.send("y")
                return
            answer = QMessageBox.question(self, APP_NAME, "Go on despite these warnings?\n\n" + "\n".join(
                self.warnings) + "\n\nYou are asked once for this test.", yes | no, yes)
            if answer == yes:
                progress.write_wizard({"warnings": text})
                self.wizard = progress.read_wizard()
            self.session.send("y" if answer == yes else "n")
        elif question == "settings":
            answer = QMessageBox.question(self, APP_NAME, "Go on with the new settings?\n\n"
                                          "You changed the load, the rounds or the load tool during the test.\n"
                                          "The earlier attempts still count with their old settings.", yes | no, no)
            self.session.send("y" if answer == yes else "n")
        else:
            self.session.send("")

    def _on_password(self) -> None:
        message = "Incorrect password, try again." if self._wrong_password else ""
        self._wrong_password = False
        entered = SudoDialog.ask(self, message) if message else SudoDialog.ask(self)
        if entered is None:
            self.session.cancel()
        else:
            self.session.send(entered)

    def _on_finished(self, code: int) -> None:
        job, self.job = self.job, ""
        self._log(f"(exit code {code})")
        self.live = {}
        self.refresh()
        if job == "test" and self._control_failed:
            self._notify_end()                      # the script's own stop: the hint under the map says why
            return
        if job == "test" and code == 130:           # Stop, which you pressed yourself
            self.note = "Stopped. The attempt runs again when you go on."
            self._render()
            return
        if code != 0 and job != "report":
            self.note = ("ps5-cores.sh stopped: " + self.errors[-1]) if self.errors else (
                f"ps5-cores.sh stopped with exit code {code}. Details says why.")
            self._render()
            if job == "test":
                notify.notify("Core test stopped", self.note)
            return
        if job == "report":
            report = next((line.strip() for line in reversed(self.output.toPlainText().splitlines())
                           if line.startswith("Report and all logs copied to")), "")
            self.note = report.replace("Report and all logs copied to", "The report is in", 1)
            self._render()
            return
        if job == "test":
            self._notify_end()

    def _notify_end(self) -> None:
        """The desktop notification when a test has ended: all cores together failed, or every core has its
        verdict. Nothing while attempts are left, so a pause stays quiet."""
        p = self.p
        if p.stopped:
            bad = p.control_failure()
            notify.notify("Core test stopped", f"All cores together failed with {bad.outcome}: "
                          f"{OUTCOMES.get(bad.outcome, 'it failed')}. No core was tested on its own.")
        elif p.finished and p.healthy:
            notify.notify("Core test passed", "Every core passed every round, together and alone.")
        elif p.finished:
            bad = ", ".join(p.bad()) or "none"
            random = ", ".join(p.random()) or "none"
            notify.notify("Core test done", f"Fails every time: {bad}. Fails at random: {random}.")
