# SPDX-License-Identifier: GPL-3.0-or-later
"""The window of the checkout it lives in, the suite: its steps, its withdrawals and its GitHub.

Nexus release: the release as numbered steps, from your own changes to the portal published, and Contents, what it
holds (release_page.py, flow.py). Retract app: a pinned release withdrawn in apps.toml, tested on a board (Test
withdrawal); the portal that removes it from the boards is the next release. Remove suite: what of the suite is
installed on this board, removed (check-release.sh remove). The release by hand, a tag at a time
(Release apps with its Apply, Pin and release Portal with its Pin and Bump, git tag and Test on this board), went on
15-11-2026 (owner: its Bump wrote a portal release while the release's draft waited for its device test, which then
went out as a second release of the same apps); tools/tag-release.sh still tags one release from a terminal. Each
page's explanation sits behind a round "i" in its first row (parts.py), not in a paragraph on the page (owner,
01-11-2026).
The header is a row of pills, as the apps' status boxes (owner, 20-10-2026): Refresh, whether GitHub built the last
push (CI, Release, Manual; it notifies when a build it saw running passes or fails), how many of GitHub's API
requests are left (green, orange under a tenth, red at none), GitHub status: green while githubstatus.com reports
GitHub up, red while it reports a problem; a click opens that page, Claude today: the tokens Claude Code on
this machine used, from its transcripts; a click opens Claude's usage page, and the release tab's three time boxes
(owner, 11-12-2026: one row). The release tab's info symbol is at the right end of the title row. Under the release
tab's pills, the ticker says where the newest push's workflow runs stand: each run with its jobs and their steps
(owner, 28-10-2026). The launchers that are no
release steps (the local apps and the wikis, the installer tests, the portal tour) are Nexus
Dashboard's since 04-11-2026 (owner: the release tool is the release, the dashboard the place for working on a
suite).
The Commands tab is a command line in the checkout (command_line.py), where the steps' pills run their commands and
what each step wrote shows under a line that names it (one output tab, owner, 01-11-2026); its Commands menu offers
the commands the last step showed."""

from __future__ import annotations

import os
import shlex
import shutil
import time
from pathlib import Path

from PyQt6.QtCore import QProcess, Qt, QTimer, QUrl
from PyQt6.QtGui import QDesktopServices, QIcon
from PyQt6.QtWidgets import (QApplication, QCheckBox, QComboBox, QFrame, QHBoxLayout, QLabel, QLineEdit, QMainWindow,
                             QMessageBox, QPushButton, QScrollArea, QSizePolicy, QSystemTrayIcon, QTabWidget,
                             QVBoxLayout, QWidget)

from ps5_core.platform import launch_in_terminal
from ps5_core.theme import BLUE, GREEN, GREY, ORANGE
from ps5_core.updates import UpdateChecker
from ps5_core.nexus import RED, header as nexus_header
from ps5_core.widgets import MetricBox, Pill, accent_button, same_width

from . import APP_NAME, CHECKOUT, HEADER_NAME, LOGO_PATH
from . import flow
from . import plan as rp
from .command_line import CommandLine
from .parts import StepLog, info_row
from .release_page import ReleasePage
from .style import CHECK_STYLESHEET, NEXUS

# every command line's output, a file a day (command_line.py)
COMMAND_LOG_DIR = Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache") / "nexus-release-tool" / "commands"
# A selected cell and the input field being typed in: a teal outline (Nexus's accent) with rounded corners on a
# transparent background, not the desktop's solid highlight. The line edit inside an editable combo box keeps the
# combo's frame. The tables' grid lines are the thin dimmed-silver edge of the theme, as the border around a table
# (owner, 26-10-2026: Qt's own lines were brighter and heavier).
SELECTION_STYLESHEET = (
    "QTableWidget { outline:0; selection-background-color:transparent; selection-color:palette(text); "
    f"gridline-color:{NEXUS.edge}; }}"
    "QTableWidget::item { border:2px solid transparent; border-radius:6px; }"
    f"QTableWidget::item:selected {{ background:transparent; color:palette(text); border-color:{NEXUS.accent}; }}"
    f"QLineEdit:focus {{ background:transparent; border:2px solid {NEXUS.accent}; border-radius:6px; }}"
    "QComboBox QLineEdit:focus { border:none; }"
)


class WithdrawPage(QWidget):
    """Withdrawing a release: marked in apps.toml (and, with the commands shown, on GitHub); tested on a board before
    the portal release that removes it from the boards."""

    def __init__(self, window: "ReleaseWindow"):
        super().__init__()
        self.release_window = window
        self.app_box = QComboBox()
        self.app_box.currentIndexChanged.connect(lambda _: self._show_state())
        self.state = QLabel()
        self.reason_edit = QLineEdit()
        self.reason_edit.setPlaceholderText("Why: what is wrong with this release (shown on the boards)")
        self.withdraw_button = accent_button("Retract", "Mark the pinned release withdrawn in apps.toml, with a "
                                             "CHANGELOG entry in the app")
        self.withdraw_button.clicked.connect(self.withdraw)
        self.back_button = QPushButton("Take back")
        self.back_button.setToolTip("Remove the mark again, after a test or a mistake")
        self.back_button.clicked.connect(self.take_back)
        # The withdrawal tested on a board with the app installed (the tab Test on this board until 15-11-2026, whose
        # other tests the release tab's Device test does)
        self.test_button = QPushButton("Test withdrawal")
        self.test_button.setToolTip("On a board with the app installed, install the portal from this checkout and "
                                    "start it (check-release.sh local). It must show the app as not available and "
                                    "remove it")
        self.test_button.clicked.connect(self.test)
        self.output = StepLog(self, "Retract app", window.step_wrote)       # shows in Commands
        row = QHBoxLayout()
        row.addWidget(QLabel("App:"))
        row.addWidget(self.app_box)
        row.addWidget(self.state, 1)
        reason_row = QHBoxLayout()
        reason_row.addWidget(self.reason_edit, 1)
        reason_row.addWidget(self.withdraw_button)
        reason_row.addWidget(self.back_button)
        reason_row.addWidget(self.test_button)
        lay = QVBoxLayout(self)
        lay.addLayout(info_row(
            "Retract marks a pinned release withdrawn, with the reason the boards show. Test it, then release the "
            "portal.",
            "Use these steps for a release that must not be used anymore, for privacy, security or any reason:<br>"
            "<b>1.</b> Retract. apps.toml marks the pinned release withdrawn, with the reason the boards show.<br>"
            "<b>2.</b> <b>Test withdrawal</b> on a PS5 that has the app installed. The portal from this checkout "
            "shows it as \"App not available\" and removes it. Take back undoes the mark.<br>"
            "<b>3.</b> Mark the release on GitHub with the command shown. The release stays, as a pre-release, so no "
            "update check offers it. Then release the portal on the release tab, from Commit your changes. That "
            "removes the app from the boards."))
        lay.addLayout(row)
        lay.addLayout(reason_row)
        lay.addStretch(1)
        self.units: list[rp.Unit] = []

    def fill(self, units: list[rp.Unit]) -> None:
        current = self.app_box.currentData()
        self.units = rp.withdrawable(self.release_window.root, units)
        self.app_box.blockSignals(True)
        self.app_box.clear()
        for unit in self.units:
            self.app_box.addItem(unit.pinned_tag, unit.key)
        if current in [u.key for u in self.units]:
            self.app_box.setCurrentIndex([u.key for u in self.units].index(current))
        self.app_box.blockSignals(False)
        self._show_state()

    def unit(self) -> rp.Unit | None:
        key = self.app_box.currentData()
        return next((u for u in self.units if u.key == key), None)

    def _show_state(self) -> None:
        unit = self.unit()
        reason = rp.withdrawn_reason(self.release_window.root, unit.key) if unit else ""
        self.state.setText(f"Withdrawn: {reason}" if reason else "Not withdrawn.")
        self.state.setStyleSheet(f"color:{ORANGE}; font-weight:600;" if reason else "")
        self.withdraw_button.setEnabled(unit is not None and not reason)
        self.back_button.setEnabled(bool(reason))

    def withdraw(self) -> None:
        unit = self.unit()
        reason = self.reason_edit.text().strip()
        if unit is None:
            return
        if not reason:
            QMessageBox.warning(self, "Retract", "Say why the release is withdrawn. The boards show the reason.")
            return
        root = self.release_window.root
        changed = rp.withdraw(root, unit, reason)
        commands = rp.withdraw_commands(unit.pinned_tag, reason)
        self.output.set_text("\n".join([f"{unit.pinned_tag}: withdrawn in " +
                                        ", ".join(p.relative_to(root).as_posix() for p in changed), "", commands]))
        self.release_window.offer(commands)
        self.reason_edit.clear()
        self.release_window.reload()

    def take_back(self) -> None:
        unit = self.unit()
        if unit is None:
            return
        rp.withdraw(self.release_window.root, unit, "")
        self.output.set_text(f"{unit.pinned_tag}: no longer withdrawn in portal/apps.toml (and a CHANGELOG entry). "
                             "Marked on GitHub already? Edit that release back: gh release edit "
                             f"{unit.pinned_tag} --prerelease=false --title {unit.pinned_tag}")
        self.release_window.reload()

    def test(self) -> None:
        """The suite's check-release script in a terminal: it installs the portal from this checkout and keeps it
        running there."""
        window = self.release_window
        path = rp.CHECK_SCRIPT
        if not (window.root / path).is_file():
            self.output.set_text(f"This suite has no {path}.")
            return
        try:
            window.launch(f"{shlex.quote(str(window.root / path))} local")
        except RuntimeError as exc:
            self.output.set_text(str(exc))
            return
        self.output.set_text("A terminal installs the portal from this checkout and starts it. With the app "
                             "installed, the portal says it is not available anymore and removes it. Its tile then "
                             "shows \"App not available\". Close the portal there to finish.")


class RemovePage(QWidget):
    """Remove suite: what of the suite is installed on this board, removed with each part's own uninstaller
    (check-release.sh remove, in a terminal). It was on the tab Test on this board, whose tests the release tab's
    Device test and Retract's Test withdrawal do since 15-11-2026."""

    def __init__(self, window: "ReleaseWindow"):
        super().__init__()
        self.release_window = window
        self.remove_button = QPushButton("Remove suite")
        self.remove_button.setToolTip("Show what of the suite is installed on this board and whether a test put it "
                                      "there. Then remove every app, the portal and Board Test, each with its own "
                                      "uninstaller (check-release.sh remove). Settings stay, unless the box "
                                      "beside it is ticked")
        self.remove_button.clicked.connect(self.remove)
        self.purge_box = QCheckBox("Also remove settings, history and results")
        self.purge_box.setToolTip("Leave nothing of the suite on this board (check-release.sh remove --purge). "
                                  "Every app's settings, history and results go too, with the SteamGridDB key and "
                                  "the theme, which the apps share. It cannot be undone")
        self.output = StepLog(self, "Remove suite", window.step_wrote, opens=False)   # lines while you click
        row = QHBoxLayout()
        row.addWidget(self.remove_button)
        row.addWidget(self.purge_box)
        row.addStretch(1)
        lay = QVBoxLayout(self)
        lay.addLayout(info_row(
            "Remove suite shows what of the suite is installed on this board and removes it all, in a terminal.",
            "<b>Remove suite</b> lists what of the suite is installed on this board and whether a test put it there "
            "(check-release.sh status). Then it removes every app, the portal and Board Test, each with its own "
            "uninstaller (check-release.sh remove). The cache of upstream versions the apps share goes too. "
            "Settings, history and results stay. Tick <b>Also remove settings, history and results</b> to leave "
            "nothing (<code>check-release.sh remove --purge</code>). Then those go too, with the SteamGridDB key and "
            "the theme, which the apps share. A test on a board without the suite removes what it "
            "installed when the portal closes. A board that had the suite gets its own install back then. "
            "<code>check-release.sh restore</code> does it by hand."))
        lay.addLayout(row)
        lay.addStretch(1)

    def remove(self) -> None:
        window = self.release_window
        path = rp.CHECK_SCRIPT
        purge = self.purge_box.isChecked()
        if not (window.root / path).is_file():
            self.output.appendPlainText(f"This suite has no {path}.")
            return
        try:
            window.launch(f"{shlex.quote(str(window.root / path))} remove{' --purge' if purge else ''}")
        except RuntimeError as exc:
            self.output.appendPlainText(str(exc))
            return
        self.output.appendPlainText("A terminal lists what of the suite is installed here. Then it removes every "
                                    "app, the portal and Board Test"
                                    + (", with their settings, history and results. " if purge else ". ")
                                    + "Board Test asks for the sudo password.")


NOTIFY_MS = 10_000                      # how long a notification from the tray icon shows
_tray: QSystemTrayIcon | None = None    # made at the first notification, kept while the app runs


def tray_notify(summary: str, body: str) -> bool:
    """A notification from the app's icon in the notification area, Qt's QSystemTrayIcon, for a desktop without
    notify-send. A click on it, or on the icon, brings the window to the front. False without a notification area."""
    global _tray
    app = QApplication.instance()
    if app is None or not QSystemTrayIcon.isSystemTrayAvailable():
        return False
    if _tray is None:
        _tray = QSystemTrayIcon(QIcon(str(LOGO_PATH)), app)
        _tray.setToolTip(APP_NAME)
        _tray.messageClicked.connect(_raise_window)
        _tray.activated.connect(lambda _reason: _raise_window())
    _tray.show()
    _tray.showMessage(summary, body, _tray.icon(), NOTIFY_MS)
    return True


def _raise_window() -> None:
    for widget in QApplication.topLevelWidgets():
        if isinstance(widget, ReleaseWindow) and widget.isVisible():
            if widget.isMinimized():
                widget.showNormal()
            widget.raise_()
            widget.activateWindow()


def desktop_notify(summary: str, body: str) -> bool:
    """A desktop notification through notify-send; without it, from the tray icon (tray_notify).
    False when the desktop has neither."""
    exe = shutil.which("notify-send")
    if not exe:
        return tray_notify(summary, body)
    ok, _pid = QProcess.startDetached(exe, ["--app-name", APP_NAME, "--icon", str(LOGO_PATH), summary, body])
    return ok


BUILD_BUSY_MS = 15_000                  # how often to look while a build runs (30 s until 17-11-2026)
BUILD_IDLE_MS = 300_000                 # and otherwise (unchanged answers do not count against GitHub's limit)
BUILD_SOON_MS = 10_000                  # while a pushed HEAD has no run yet: GitHub starts its CI seconds after a push
EXPECT_S = 60                           # after Publish: GitHub starts its last runs, such as the wiki's, moments later
BUILD_LOOK = {"running": (BLUE, "Building"), "passed": (GREEN, "Passed"), "failed": (RED, "Failed"),
              "": (GREY, "No builds")}

class BuildIndicator(Pill):
    """Whether GitHub built the newest push: CI, Release and Manual on its commit. Looks every 15 s while a build
    runs, every 10 s while the pushed HEAD has no run yet, and every 5 minutes otherwise; a run seen running that
    finishes gives a desktop notification. A click opens the run that failed (or still runs), else the Actions page. When GitHub's hourly limit is used up
    it says until when and waits till then. Requests carry the token of a gh login when there is one
    (plan.github_token)."""

    def __init__(self, window: "ReleaseWindow", source, notify):
        super().__init__("—", "GitHub build")
        self.release_window = window
        self.source = source            # rp.fetch_runs(etag, head): (runs | None when unchanged, etag)
        self.notify = notify
        self.etag = ""
        self.head = ""                          # the checkout's HEAD at the last look
        self.runs: list[rp.BuildRun] = []
        self.seen: dict[str, rp.BuildRun] = {}
        self.known = True                       # GitHub answered the last look
        self.expected = 0.0                     # until when new runs may still come (expect_runs), monotonic
        self.clicked.connect(self.open)
        self.checker = UpdateChecker(self)
        self.checker.finished.connect(self.checked)
        self.timer = QTimer(self, singleShot=True)
        self.timer.timeout.connect(self.check)
        self.rate = MetricBox("GitHub API left")    # GitHub's hourly limit: placed beside it by the window
        self.rate.setVisible(source is not None)
        self.signed_in = False                  # the last answer came with a token: the ticker reads the jobs
        self.show_state("", "Not looked yet.")
        self.show_rate(None)
        self.setVisible(source is not None)

    def check(self) -> None:
        if self.source is None:
            return
        etag, head = self.etag, (rp.git(self.release_window.root, "rev-parse", "HEAD") or "").strip()
        self.head = head
        self.checker.start(lambda: self._fetch(etag, head))

    def _fetch(self, etag: str, head: str) -> object:
        """Worker thread: the runs (those of HEAD complete, rp.fetch_runs), or the error to show."""
        try:
            return self.source(etag, head)
        except (OSError, ValueError) as exc:
            return exc

    def checked(self, result: object) -> None:
        self.known = not isinstance(result, Exception)
        if not self.known:
            self.release_window.release_page.show_state()       # Finished is not green on an old answer
        if isinstance(result, rp.RateLimited):
            self.show_rate(result.rate)
            back = time.strftime("%H:%M", time.localtime(result.reset))
            hint = "" if result.signed_in else \
                "\n\nSigned in with gh (gh auth login), GitHub allows 5,000 requests an hour instead of 60."
            self.show_state("", f"{result}; looking again then.{hint}", limited=back)
            self.timer.start(max(BUILD_IDLE_MS, int((result.reset - time.time()) * 1000) + 5_000))
            return
        if isinstance(result, Exception):
            self.show_state("", f"GitHub could not be reached: {result}", unreachable=True)
            self.timer.start(BUILD_IDLE_MS)
            return
        runs, self.etag, *rate = result         # the limit as a third value (rp.fetch_runs); tests may leave it out
        if rate:
            self.show_rate(rate[0])
        finished: list[rp.BuildRun] = []
        if runs is not None:
            finished = rp.just_finished(self.seen, runs)
            self.runs, self.seen = runs, {r.url: r for r in runs}
        if finished:
            self.announce(finished)
        self.release_window.release_page.show_state()   # the release's run, from the same runs
        self.release_window.release_page.check_times()  # and how long it takes
        latest = rp.latest_push(self.runs)
        ticker = self.release_window.ticker
        if self.awaiting_head():
            # Pushed, and GitHub has no run of it yet: its newest runs are the commit's before, which say nothing
            # of this one (owner, 15-11-2026: after a commit that failed, the next push showed as failed, then
            # passed once GitHub had started its runs).
            waiting = f"Pushed {self.head[:7]}: waiting for GitHub to start its runs."
            self.show_state("running", waiting + "\n\nThe runs listed last are the commit's before it.")
            if not self.release_window.commands.is_running():
                ticker.show_local(waiting)
        else:
            self.show_state(rp.build_state(latest), self.details(latest))
            if ticker.local.startswith("Pushed "):
                ticker.show_local("")
        ticker.show_runs(latest, self.signed_in)
        running = any(not r.done for r in self.runs)
        self.timer.start(BUILD_SOON_MS if self.awaiting_head() else BUILD_BUSY_MS if running else
                         BUILD_SOON_MS if time.monotonic() < self.expected else BUILD_IDLE_MS)

    def expect_runs(self) -> None:
        """GitHub is about to start runs: look again soon, and nothing is quiet until EXPECT_S passed."""
        self.expected = time.monotonic() + EXPECT_S

    def quiet(self) -> bool:
        """Nothing runs on GitHub, as far as the last look knows, and nothing is about to: Finished turns green only
        then (owner, 28-12-2026). Not known, as offline, is not quiet."""
        return (self.known and all(r.done for r in self.runs)
                and time.monotonic() >= self.expected and not self.awaiting_head())

    def awaiting_head(self) -> bool:
        """HEAD is pushed and GitHub has no run of it yet (owner, 05-11-2026: CI ran on GitHub while the CI passes
        step said it had none, as the look right after the push came before GitHub started it, and the next one
        came 5 minutes later)."""
        if not self.head or any(r.sha == self.head for r in self.runs):
            return False
        window = self.release_window
        return rp.git(window.root, "merge-base", "--is-ancestor", self.head, window.base()) is not None

    def details(self, latest: list[rp.BuildRun]) -> str:
        if not latest:
            return "No workflow runs on GitHub."
        head = f"{latest[0].sha[:7]} {latest[0].title}"
        return "\n".join([head, *(f"{r.label}: {'replaced by a later run' if rp.superseded(r, latest) else r.outcome}"
                                  for r in latest), "", "Click to open it on GitHub."])

    def show_state(self, state: str, tooltip: str, unreachable: bool = False, limited: str = "") -> None:
        if limited:
            color, text, self.state = ORANGE, "Limited", "limited"
            tooltip = f"GitHub's limit is reached, back at {limited}.\n\n{tooltip}"
        else:
            color, text = (GREY, "Offline") if unreachable else BUILD_LOOK[state]
            self.state = "unreachable" if unreachable else state
        self.set_colour(color)
        self.set_value(text, tooltip)

    def show_rate(self, rate: "rp.RateInfo | None") -> None:
        """How many of GitHub's requests are left this hour: none left is GitHub's limit, not a fault here."""
        if rate is None:
            value, color, now = "—", GREY, "The limit is not known yet."
        else:
            self.signed_in = rate.signed_in
            value, now = f"{rate.remaining:,}", f"{rate.text}."
            color = RED if rate.remaining == 0 else ORANGE if rate.remaining < rate.limit / 10 else GREEN
        sign_in = "" if rate is not None and rate.signed_in else \
            " Signed in with gh (gh auth login), it is 5,000 an hour instead of 60."
        self.rate.set_colour(color)
        self.rate.set_value(value, f"{now}\n\n"
            "GitHub's API answers a limited number of requests an hour; answers that did not change since the last "
            "look do not count. The limit is shared by everything on this network that asks GitHub without signing "
            f"in.{sign_in} When none are left, nothing is broken: GitHub answers again after the time shown.")

    def announce(self, finished: list[rp.BuildRun]) -> None:
        failed = [r for r in finished if not r.passed and not rp.superseded(r, self.runs)]
        summary = f"GitHub build {'failed' if failed else 'passed'}"
        body = "\n".join(f"{r.label}: {r.outcome}" for r in (failed or finished))
        self.notify(summary, body)
        QApplication.alert(self.release_window)

    def target(self) -> str:
        latest = rp.latest_push(self.runs)
        pick = next((r for r in latest if r.done and not r.passed and not rp.superseded(r, latest)), None) or \
            next((r for r in latest if not r.done), None)
        return pick.url if pick else rp.ACTIONS_URL.format(repo_url=rp.pin_app.REPO_URL)

    def open(self) -> None:
        QDesktopServices.openUrl(QUrl(self.target()))

    def stop(self) -> None:
        self.timer.stop()
        self.checker.stop(2000)


JOBS_BUSY_MS = 10_000                   # how often the ticker reads the jobs while a run runs
TICKER_MARGINS = (11, 7, 11, 7)         # 12, 8, 12, 8 inside the border, as a pill's
TICK_MS = 1000                          # and counts its time


class CopyLabel(QLabel):
    """Text to select with the mouse and copy (Ctrl+C, or the right-click menu's Copy). show_text() leaves selected
    text as it is, or a text that is written anew every second could not be copied. The selection ends with a click in
    the text, or when the keyboard goes elsewhere, so the text never stays behind for long."""

    def __init__(self):
        super().__init__()
        self.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)

    def show_text(self, text: str) -> bool:
        """False while the new *text* waits for the selection to end."""
        if text == self.text():
            return True
        if self.hasSelectedText():
            return False
        self.setText(text)
        return True

    def focusOutEvent(self, event) -> None:  # noqa: N802 (Qt override)
        super().focusOutEvent(event)
        if event.reason() != Qt.FocusReason.PopupFocusReason and self.hasSelectedText():    # not the Copy menu
            self.setSelection(0, 0)


class WorkflowTicker(QFrame):
    """Under the release tab's pills, a box over the page's width (owner, 11-12-2026; between the header's pills and
    the tabs before): where GitHub's workflows on the newest push stand (owner, 28-10-2026: no switching to the
    browser for it). The commit, then each run with its state, the time since it started, counted every second, and
    every job with the step it is at (plan.ticker_details). Signed in with gh it reads the jobs of every run that runs every 10 seconds, and of a run
    that failed once (unchanged answers do not count against GitHub's limit); without a token, the 60 requests an
    hour are the build pill's, so it shows the runs only. The text can be selected and copied, and a click opens nothing (owner, 15-12-2026: a
    click opened GitHub, so the text could not be copied). The GitHub build pill is the way to GitHub.
    While a run shown has failed, Run again starts its failed jobs again (gh run rerun --failed; owner, 06-11-2026).
    Hidden until GitHub shows a run. A line wraps to as many lines as it needs, never wider than the window
    (owner, 01-11-2026: cut off at one line, the end was not visible). More lines than the box is high scroll inside
    it."""

    def __init__(self, source):
        super().__init__()
        self.source = source            # rp.fetch_jobs(url, etag): (jobs | None when unchanged, etag, rate)
        self.pushed: list[rp.BuildRun] = []     # every run of the newest push
        self.runs: list[rp.BuildRun] = []       # the runs shown
        self.jobs: dict[str, list[rp.BuildJob]] = {}    # by the run's url
        self.etags: dict[str, str] = {}
        self.final: set[str] = set()            # the runs whose jobs were read after they finished
        self.signed_in = False
        self.line = ""
        self.local = ""                         # a pushed HEAD GitHub has no run of yet, in place of GitHub's runs
        self.on_rerun = None                    # the window's: runs a command in the Commands tab
        self.rerun_asked: set[tuple[str, int]] = set()  # the window's: the runs Run again was pressed for
        self.setObjectName("ticker")
        self.setStyleSheet(f"#ticker {{ border:1px solid {NEXUS.edge}; border-radius:6px; }}")
        self.dot = QLabel("●")
        self.text = CopyLabel()
        self.text.setTextFormat(Qt.TextFormat.PlainText)                        # the jobs keep their indent
        self.text.setWordWrap(True)                                             # wrapped, never wider
        self.text.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
        self.text.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        # The lines scroll inside the box (owner, 11-12-2026: many jobs made the window higher)
        self.scroll = QScrollArea()
        self.scroll.setWidget(self.text)
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll.setStyleSheet("QScrollArea, QScrollArea > QWidget > QWidget { background:transparent; }")
        lay = QHBoxLayout(self)
        lay.setContentsMargins(*TICKER_MARGINS)
        lay.addWidget(self.dot, 0, Qt.AlignmentFlag.AlignTop)
        lay.addWidget(self.scroll, 1)
        self.rerun_button = accent_button("Run again")
        self.rerun_button.clicked.connect(self.rerun)
        self.rerun_button.setVisible(False)
        lay.addWidget(self.rerun_button, 0, Qt.AlignmentFlag.AlignTop)
        self.checker = UpdateChecker(self)
        self.checker.finished.connect(self.fetched)
        self.timer = QTimer(self, singleShot=True)
        self.timer.timeout.connect(self.fetch)
        self.clock = QTimer(self, interval=TICK_MS)
        self.clock.timeout.connect(self.render)
        self.setVisible(False)

    def show_runs(self, runs: list[rp.BuildRun], signed_in: bool) -> None:
        """The build pill looked: these are the newest push's runs, which the ticker shows."""
        self.pushed, self.signed_in = runs, signed_in
        self.runs = list(runs)
        urls = {r.url for r in self.runs}
        self.jobs = {url: jobs for url, jobs in self.jobs.items() if url in urls}
        self.etags = {url: etag for url, etag in self.etags.items() if url in urls}
        self.fetch()
        self.render()

    def wanted(self) -> list[rp.BuildRun]:
        """The runs whose jobs to read: those that run, and a failed one not read since it finished."""
        if self.source is None or not self.signed_in:
            return []
        return [r for r in self.runs if r.jobs_url and (not r.done or (not r.passed and r.url not in self.final))]

    def fetch(self) -> None:
        wanted = [(r.url, r.jobs_url, self.etags.get(r.url, ""), r.done) for r in self.wanted()]
        if wanted:
            self.checker.start(lambda: self._fetch(wanted))

    def _fetch(self, wanted: list[tuple[str, str, str, bool]]) -> dict:
        """Worker thread: each run's jobs (None when unchanged) with its ETag; a run GitHub did not answer for keeps
        what was read before."""
        found = {}
        for url, jobs_url, etag, done in wanted:
            try:
                jobs, etag, *_rate = self.source(jobs_url, etag)
            except (OSError, ValueError):
                continue
            found[url] = (jobs, etag, done)
        return found

    def fetched(self, found: dict) -> None:
        urls = {r.url for r in self.runs}
        for url, (jobs, etag, done) in found.items():
            if url not in urls:                 # a newer push meanwhile
                continue
            if jobs is not None:
                self.jobs[url] = jobs
            self.etags[url] = etag
            if done:
                self.final.add(url)
        self.render()

    def show_local(self, line: str) -> None:
        """A line of this computer's own in place of GitHub's runs, which know nothing of the push yet (owner,
        15-11-2026: the line showed the last push as passed). "" goes back to GitHub's runs."""
        self.local = line
        self.render()

    def render(self) -> None:
        if self.local:
            self.setVisible(True)
            self.rerun_button.setVisible(False)
            self.dot.setStyleSheet(f"color:{BLUE};")
            self.line = self.local
            self.show_text(self.local)
            self.setToolTip("GitHub has not started its runs of this push yet.")
            return
        now = time.time()
        self.setVisible(bool(self.runs))
        state = rp.build_state(self.runs)
        running = state == "running"
        if running and not self.clock.isActive():
            self.clock.start()
        elif not running:
            self.clock.stop()
        if running and self.wanted() and not self.timer.isActive():
            self.timer.start(JOBS_BUSY_MS)
        failed = flow.not_asked(flow.failed_runs(self.runs), self.rerun_asked)
        self.rerun_button.setVisible(bool(failed))
        if failed:
            self.rerun_button.setToolTip("Start the failed jobs of " + ", ".join(r.label for r in failed) + " again, on "
                                         "the same commit: " + flow.rerun_ci_command(failed))
        if not self.runs:
            return
        self.dot.setStyleSheet(f"color:{BUILD_LOOK[state][0]};")
        self.line = rp.ticker_line(self.runs, self.jobs, now)
        # Every run with its jobs, which was the tooltip while the ticker was one line (owner, 11-12-2026). A run
        # that passed shows without them: its jobs are not read again once it finished, so they are as it ran.
        passed = {r.url for r in self.runs if r.passed}
        self.show_text(rp.ticker_details(self.runs, {url: jobs for url, jobs in self.jobs.items()
                                                     if url not in passed}, now))
        self.setToolTip("" if self.signed_in or self.source is None else
                        "Signed in with gh (gh auth login), the ticker shows each job and the step it is at too.")

    def show_text(self, text: str) -> None:
        """The text now, or a second after the selection in it ends: the clock looks again until then."""
        if not self.text.show_text(text) and not self.clock.isActive():
            self.clock.start()

    def rerun(self) -> None:
        failed = flow.not_asked(flow.failed_runs(self.runs), self.rerun_asked)
        if failed and self.on_rerun is not None:
            self.rerun_asked.update((r.url, r.attempt) for r in failed)
            self.on_rerun(flow.rerun_ci_command(failed))
            self.render()

    def stop(self) -> None:
        self.timer.stop()
        self.clock.stop()
        self.checker.stop(2000)


class GitHubStatusIndicator(Pill):
    """GitHub status: green while githubstatus.com reports every part of GitHub working, red while it
    reports a problem (a build that waits in "queued" may be GitHub's), gray while it is not known. Looks every 5
    minutes; a click opens the status page."""

    def __init__(self, source):
        super().__init__("—", "GitHub status")
        self.source = source            # rp.fetch_github_status
        self.clicked.connect(lambda: QDesktopServices.openUrl(QUrl(rp.STATUS_PAGE)))
        self.checker = UpdateChecker(self)
        self.checker.finished.connect(self.checked)
        self.timer = QTimer(self, singleShot=True)
        self.timer.timeout.connect(self.check)
        self.show_state("", "Not looked yet.")
        self.setVisible(source is not None)

    def check(self) -> None:
        if self.source is not None:
            self.checker.start(self._fetch)

    def _fetch(self) -> object:
        """Worker thread: the status, or the error to show."""
        try:
            return self.source()
        except (OSError, ValueError) as exc:
            return exc

    def checked(self, result: object) -> None:
        self.timer.start(BUILD_IDLE_MS)
        if isinstance(result, Exception):
            self.show_state("", f"githubstatus.com could not be reached: {result}")
            return
        lines = [result.description or "No status given.", *result.incidents, *result.affected]
        self.show_state("up" if result.up else "down", "\n".join(lines))

    def show_state(self, state: str, details: str) -> None:
        self.state = state
        self.set_colour({"up": GREEN, "down": RED}.get(state, GREY))
        self.set_value({"up": "Up", "down": "Problem"}.get(state, "Unknown"),
                       f"{details}\n\nClick to open {rp.STATUS_PAGE}")

    def stop(self) -> None:
        self.timer.stop()
        self.checker.stop(2000)


class ClaudeUsageIndicator(Pill):
    """Claude today: the tokens Claude Code on this machine used since midnight, read from its own transcripts
    (plan.fetch_claude_usage), blue once known; the tooltip adds the last 5 hours (Claude's usage window), the kinds
    and the models. Hidden without Claude Code here. Looks every 5 minutes; a click opens Claude's usage page, which
    shows the plan's limits (they are not on this machine)."""

    def __init__(self, source):
        super().__init__("\u2014", "Claude today")
        self.source = source            # rp.fetch_claude_usage: (today, last 5 hours) | None
        self.clicked.connect(lambda: QDesktopServices.openUrl(QUrl(rp.CLAUDE_USAGE_PAGE)))
        self.checker = UpdateChecker(self)
        self.checker.finished.connect(self.checked)
        self.timer = QTimer(self, singleShot=True)
        self.timer.timeout.connect(self.check)
        self.set_value("\u2014", f"Not looked yet.\n\nClick to open {rp.CLAUDE_USAGE_PAGE}")
        self.setVisible(source is not None)

    def check(self) -> None:
        if self.source is not None:
            self.checker.start(self._fetch)

    def _fetch(self) -> object:
        """Worker thread: the usage, None without Claude Code, or the error to show."""
        try:
            return self.source()
        except (OSError, ValueError) as exc:
            return exc

    def checked(self, result: object) -> None:
        self.timer.start(BUILD_IDLE_MS)
        if result is None:
            self.setVisible(False)
            return
        if isinstance(result, Exception):
            self.set_colour(GREY)
            self.set_value("\u2014", f"Claude Code's transcripts could not be read: {result}")
            return
        today, recent = result
        self.set_colour(BLUE)
        self.set_value(rp.short_count(today.total), "\n".join([
            f"Today: {today.total:,} tokens in {today.messages:,} answers.",
            f"Last 5 hours: {recent.total:,} tokens in {recent.messages:,} answers.", "",
            f"Input {today.input:,}, output {today.output:,}, cache written {today.cache_write:,}, "
            f"cache read {today.cache_read:,}.",
            *(f"{model}: {tokens:,}" for model, tokens in today.models), "",
            "This counts Claude Code on this machine, from its transcripts. Other machines and claude.ai are not "
            "in it.",
            f"Click to open {rp.CLAUDE_USAGE_PAGE} for the plan's limits."]))

    def stop(self) -> None:
        self.timer.stop()
        self.checker.stop(2000)


class ReleaseWindow(QMainWindow):
    def __init__(self, root: Path = CHECKOUT, launch=launch_in_terminal,
                 runs_source=rp.fetch_runs, notify=desktop_notify, settings=None,
                 status_source=rp.fetch_github_status, claude_source=rp.fetch_claude_usage,
                 jobs_source=rp.fetch_jobs, times_source=None, later: bool = False):
        """*runs_source* reads the GitHub Actions runs (None: no build indicator and no ticker); *jobs_source* the
        jobs of a run, for the ticker (None: the runs only); *notify* shows a desktop
        notification; *settings* keeps the command line's history (None: this session only); *status_source* reads
        githubstatus.com (None: no GitHub status); *claude_source* reads Claude Code's usage (None: no Claude pill);
        *times_source* reads how long the last two releases took (flow.release_times when the runs come from GitHub,
        else none). *later*: the checkout is read in a thread once the window shows (read_in); until then no step can
        be pressed."""
        super().__init__()
        self.reading = later                    # the checkout is not read yet
        self.times_source = times_source or (flow.release_times if runs_source is rp.fetch_runs else None)
        self.root = root
        self.settings = settings
        self.base_ref = "origin/main"           # the last push, which the steps compare with (tests use another)
        self.launch = launch
        self.units: list[rp.Unit] = []
        self.setWindowTitle(APP_NAME)
        self.resize(1224, 640)              # five of the steps' pills wide; the pills and some of GitHub's runs high
        self.setStyleSheet(SELECTION_STYLESHEET + CHECK_STYLESHEET)
        # Never released: the commit says which code runs. The name says which suite (owner, 17-11-2026: the two
        # suites' windows looked the same).
        header = self.header = nexus_header(HEADER_NAME, root)
        # The header's pills, all as wide as the widest (owner, 20-10-2026).
        self.refresh_pill = Pill("Refresh", "Click to refresh", "Read the checkout and its tags again, for changes "
                                 "made in a terminal. What you entered stays")
        self.refresh_pill.clicked.connect(self.refresh)
        self.build = BuildIndicator(self, runs_source, notify)
        self.build.checker.finished.connect(self.refreshed)     # after the build's own slot: the steps are drawn
        self.ticker = WorkflowTicker(jobs_source)       # under the release tab's pills, fed by the build's looks
        self.ticker.on_rerun = self.run_git
        self.rerun_asked = self.ticker.rerun_asked      # Run CI again and the ticker's Run again, one memory
        self.github_status = GitHubStatusIndicator(status_source)
        self.claude = ClaudeUsageIndicator(claude_source)
        self.tabs = QTabWidget()
        # The release is one action, Start new release (owner, 30-10-2026), and its steps; the release by hand, a tag
        # at a time (the tabs Release apps, Pin and release Portal and Test on this board), went on 15-11-2026
        # (owner: its Bump made a portal release while the release tab's draft waited for its device test).
        self.release_page = ReleasePage(self)
        self.tabs.addTab(self.release_page, "Nexus release")
        # One row: the window's pills, then the release's three time boxes (owner, 11-12-2026). Eight on a row is
        # this window's exception to the header's five on a row at most (owner, 11-12-2026).
        pills = [self.refresh_pill, self.build, self.build.rate, self.github_status, self.claude,
                 *self.release_page.time_boxes]
        for pill in pills:
            header.add_second(pill)
        same_width(pills)
        header.second_row.addStretch(1)
        header.add_action(self.release_page.info)       # the steps' explanation, at the right end of the title row
        # What the release holds, a tab of its own (owner, 01-11-2026: with the steps it was squeezed)
        self.tabs.addTab(self.release_page.contents, "Contents")
        self.withdraw_page = WithdrawPage(self)
        self.tabs.addTab(self.withdraw_page, "Retract app")
        self.remove_page = RemovePage(self)
        self.tabs.addTab(self.remove_page, "Remove suite")
        self.commands = CommandLine(root, settings, finished=self.command_finished,   # a commit or push: read it again
                                    log_dir=COMMAND_LOG_DIR if settings is not None else None, terminal=self.launch)
        # One output tab (owner, 01-11-2026: Logs was mostly empty): Commands is the command line with its output,
        # where what a step wrote (the release, Retract) shows too, under a line
        # that names the step (step_wrote()).
        self.commands_tab = self.tabs.addTab(self.commands, "Commands")
        self.tabs.setTabToolTip(self.commands_tab, "Runs a command in the checkout and shows its output, with what "
                                                   "each step wrote. Its Commands menu offers what the last step "
                                                   "showed")
        self.seen = ""                          # the checkout as last read: fingerprint()
        central = QWidget()
        lay = QVBoxLayout(central)
        lay.addLayout(header)
        self.bad_tags = QLabel()
        self.bad_tags.setWordWrap(True)
        self.bad_tags.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.bad_tags.setStyleSheet("color:#c62828; font-weight:600;")
        lay.addWidget(self.bad_tags)
        columns = QHBoxLayout()
        # Twice the layout's spacing between the header's pills and the tabs (owner, 28-10-2026: too close).
        columns.setContentsMargins(0, lay.spacing(), 0, 0)
        columns.addWidget(self.tabs, 1)
        lay.addLayout(columns, 1)
        self.setCentralWidget(central)
        self.reader = UpdateChecker(self)
        self.reader.finished.connect(self.read_in)
        self.reader.failed.connect(lambda _error: self.read_in(None))      # read here then, where the error shows
        if later:
            self.refresh_pill.caption.setText("Reading…")
            self.refresh_pill.setEnabled(False)
            self.tabs.setEnabled(False)
            self.reader.start(lambda: flow.read_ahead(root, self.base_ref))
        else:
            self.reload()
        self.build.check()
        self.github_status.check()
        self.claude.check()

    def read_in(self, answers: dict | None) -> None:
        """The checkout is read: the window fills, and the steps can be pressed."""
        self.reading = False
        with rp.one_reading(answers):
            self.reload()
        self.tabs.setEnabled(True)
        self.refresh_pill.setEnabled(True)
        self.refresh_pill.caption.setText("Click to refresh")

    def offer(self, commands: str) -> None:
        """A step showed the commands to run next: the Commands menu lists them."""
        self.commands.offer(commands)

    def step_wrote(self, page: QWidget, name: str, text: str, opens: bool) -> None:
        """A step's log (StepLog): it shows in Commands under the step's name, and Commands opens when the step
        that wrote it is the tab open (*opens*)."""
        self.commands.note(name, text)
        if opens and self.tabs.currentWidget() is page and text.strip():
            self.tabs.setCurrentIndex(self.commands_tab)

    def run_git(self, command: str) -> None:
        if self.commands.run_now(command):
            self.tabs.setCurrentIndex(self.commands_tab)
        self.release_page.show_state()          # the pills rest while the command runs

    def confirm_git(self, title: str, what: str, command: str) -> bool:
        """Push and tag reach GitHub: they ask first, with the command and what it sends, and say when the token on
        this machine reaches more than this repository."""
        warning = rp.token_warning(rp.github_token())
        text = f"{what}\n\n{command}" + (f"\n\n\u26a0 {warning}" if warning else "") + "\n\nGo ahead?"
        return QMessageBox.question(self, title, text) == QMessageBox.StandardButton.Yes

    def push(self) -> None:
        commits = (rp.git(self.root, "log", "--oneline", f"{self.base()}..HEAD") or "").strip()
        if self.confirm_git("git push", f"Push to GitHub:\n\n{commits}", rp.push_command()):
            self.run_git(rp.push_command())

    def fingerprint(self) -> str:
        return rp.fingerprint(self.root, self.base())

    def command_finished(self) -> None:
        """A command ended: the checkout is read again when it changed anything, else only the steps' pills and
        GitHub's state."""
        self.release_page.command_ended()
        if self.fingerprint() != self.seen:
            self.refresh()
            return
        self.release_page.show_state()
        self.build.check()
        self.github_status.check()
        self.claude.check()

    def base(self) -> str:
        return self.base_ref

    def refresh(self) -> None:
        """reload(), keeping what was entered (the release's versions and notes: ReleasePage.fill). The pill says it is at it until GitHub's runs are in (owner, 05-11-2026:
        it seemed to do nothing, or to be very slow): the checkout is read here, GitHub's runs in a thread."""
        self.refresh_pill.caption.setText("Refreshing…")
        self.refresh_pill.caption.repaint()             # drawn before the checkout is read, which holds the window
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            self.reload()
        finally:
            QApplication.restoreOverrideCursor()
        if self.build.source is None:
            self.refreshed()
        self.build.check()                      # a push from a terminal: its build; refreshed() when it is in
        self.github_status.check()
        self.claude.check()

    def refreshed(self, _result: object = None) -> None:
        """GitHub's runs are in (or could not be had: the build pill says so): the time of this refresh."""
        if self.refresh_pill.caption.text() == "Refreshing…":
            self.refresh_pill.caption.setText(f"Refreshed {time.strftime('%H:%M')}")

    def reload(self) -> None:
        with rp.one_reading():
            self._reload()

    def _reload(self) -> None:
        units = self.units = rp.load_units(self.root)
        self.release_page.fill()
        self.withdraw_page.fill(units)
        problems = rp.bad_tags(self.root, units)
        self.bad_tags.setText("\n".join(
            f"\u26a0 {p}: release.yml cannot build it. Delete it (git tag -d {p.split()[0]} && git push origin "
            f":refs/tags/{p.split()[0]}), commit and push the bump, then tag again with {rp.TAG_SCRIPT} "
            f"{p.split()[0]}." for p in problems))
        self.bad_tags.setVisible(bool(problems))
        self.seen = self.fingerprint()

    def closeEvent(self, event) -> None:
        self.reader.stop()
        self.build.stop()
        self.release_page.time_checker.stop(2000)       # a look at the releases' times still under way
        self.ticker.stop()
        if _tray is not None:                           # no icon left behind in the notification area
            _tray.hide()
        self.github_status.stop()
        self.claude.stop()
        self.commands.shutdown()
        super().closeEvent(event)
