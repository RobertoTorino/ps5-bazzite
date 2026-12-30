# SPDX-License-Identifier: GPL-3.0-or-later
"""The release tab (owner, 30-10-2026): the whole release as numbered steps in their order, from your own
changes to the portal published (owner: "if I open NRT I want to see exactly what has to be done in their logical
sequence"): Get up to date, Commit your changes, Push them, CI passes, Start new release (with what the release holds
on the Contents tab), the release on GitHub (Stop or Resume), Device test, Publish (or Not OK), Finishing, Finished
and Bring in the pin commit. The steps show as numbered pills in rows of five and nothing else (owner,
11-12-2026: "Just pills for the steps"), with a box for each step that has nothing to press, CI passes, Finishing and
Finished: the edge of a pill says where its step stands, only the step to do now has
its pill lit, and the line that stood beside a step is its pill's tooltip. The logic is flow.py's (current_step,
step_states); the window (main_window.py) holds the command line the commands run in and the GitHub runs the header
reads. It also places this page's three time boxes and its info symbol in the header, and its ticker under the
pills. Above the pills, an orange banner says when the wiki's Portal Tour is older than the portal
(flow.video_reason), with Record. Start new release waits for it (owner, 15-11-2026: the owner records the
video). A second one beside it says when the suite's website is behind (flow.website_reason). It holds nothing."""

from __future__ import annotations

import shlex
import sys
import time
from typing import TYPE_CHECKING

from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import (QComboBox, QFrame, QGridLayout, QHBoxLayout, QHeaderView, QLabel, QLineEdit, QMessageBox,
                             QPushButton, QSizePolicy, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget)

from ps5_core.nexus import RED   # Nexus keeps its red
from ps5_core.theme import GREEN, GREY, ORANGE, muted
from ps5_core.updates import UpdateChecker
from ps5_core.widgets import ActionPill, InfoButton, MetricBox, current_theme, same_width

from . import flow
from . import plan as rp
from .parts import StepLog, info_row
from .style import TEAL

if TYPE_CHECKING:
    from .main_window import ReleaseWindow

COLUMNS = ("Release", "Now", "New version", "Why", "Notes")
SEMVER_TIP = ("An entry that starts with Breaking. makes a major release. Added. makes a minor one and Fixed. a "
              "patch. With auto, Start works out the version when it writes the release.")
# The edge of a step's pills, by where the step stands
EDGES = {"done": GREEN, "now": ORANGE, "failed": RED, "later": GREY, "running": TEAL}
RUNS = "#2f5d7c"                       # dark blue: the whole pill of the step that runs now (owner, 30-12-2026; a
                                       # light blue hurt the eyes)
# The line of the step to do while a command runs (owner, 05-11-2026: Push stayed lit during its two minutes, which
# read as "push again"): what runs, and that its output is on the Commands tab.
RUNNING = {
    "pull": "git pull runs. Its output is on the Commands tab.",
    "commit": "Committing: the version and manifest checks run first, after the list of wiki sections to read "
              "again. Their output is on the Commands tab.",
    "ci": "Run CI again asks GitHub to start the failed jobs again. The output is on the Commands tab.",
    "push": ("Pushing. CI's jobs run here first, which takes a couple of minutes on Linux. Then git push runs. The "
             "output is on the Commands tab. The step is done when it ends."),
    "start": "The tool commits the release, pushes it and starts it on GitHub. The output is on the Commands tab.",
    "finish": "git pull runs. Its output is on the Commands tab.",
}
RUNNING_ELSE = "A command runs. Its output is on the Commands tab. The steps go on when it ends."
REJECTED_KEY = "release/rejected"     # "<run url>|<portal tag>" of each Not OK, the newest 20
DEFAULT_MESSAGE = "see changelog"      # every commit's message (owner, 11-12-2026: no field for it anymore)
BANNER_H = 28                         # the video's and the website's banner (owner, 15-12-2026: half the size)
PILLS_A_ROW = 5                       # the steps' pills: fourteen in three rows
WAITS = ("ci_box", "ready_box", "finished_box")     # the steps with nothing to press: a box, lit while it is the step


def pill_number(place: int) -> int:
    """The number of the pill at *place*, from 1. No pill is number 13 (owner, 11-12-2026: an unlucky number), so
    the thirteenth is 14 and the fourteenth 15."""
    return place if place < 13 else place + 1


class Filled:
    """A pill that can have one color all over: the step that runs now, and Finished."""
    filled = ""                                 # the color of the whole pill, "" for its own surface

    def paint(self, edge: str, fill: str = "") -> None:
        """The pill with *edge*, or *fill* all over."""
        self.filled = fill
        self.set_colour(fill or edge)

    def set_colour(self, colour: str) -> None:
        super().set_colour(colour)
        if self.filled:
            self.setStyleSheet(self.styleSheet() + f"QFrame {{ background:{self.filled}; }}"
                               f"QLabel, #pill QLabel:disabled {{ background:transparent; color:white; }}")


class StepPill(Filled, ActionPill):
    """A step to press."""


class StepBox(Filled, MetricBox):
    """A step with nothing to press, among the steps' pills: a pill's look, without its click, its hover edge and
    its place in the keyboard's order. Off, its text is muted as a pill's."""

    def __init__(self, text: str, caption: str, tooltip: str = ""):
        super().__init__(caption)
        self.set_value(text, tooltip)

    def text(self) -> str:
        return self.value.text()

    def set_colour(self, colour: str) -> None:
        super().set_colour(colour)
        if not self.filled:
            self.setStyleSheet(self.styleSheet() + f"QLabel:disabled {{ color:{muted(current_theme())}; }}")


def small_banner() -> tuple[QFrame, QLabel]:
    """An orange banner BANNER_H high and its line, hidden."""
    banner = QFrame()
    banner.setStyleSheet(f"QFrame {{ background:{ORANGE}; border-radius:6px; }}")
    banner.setFixedHeight(BANNER_H)
    row = QHBoxLayout(banner)
    row.setContentsMargins(10, 3, 4, 3)
    note = QLabel()
    note.setStyleSheet("QLabel { color:#1b1b1b; font-weight:700; background:transparent; }")
    row.addWidget(note, 1)
    banner.hide()
    return banner, note


def short_time(text: str) -> str:
    """A time for a box of the header's row (owner, 11-12-2026): 7m 03s where a line says 7 min 03 s."""
    return text.replace(" min", "m").replace(" s", "s").replace(" h", "h")
CLOCK_KEY = "release/clock"           # "<start> <end> <counted> <since>" of the release being made (flow.Clock)
                                      # while it is made
# "<release commit>:<seconds>" of each release timed here, the newest 20: the time from the first step to
# Finished, without the device test (release/worked held the time up to the device test until 15-12-2026, release/recorded the times before)
RECORDED_KEY = "release/took"
# The pills in their order: the attribute, the steps whose lines its tooltip gives, its name, its caption and what
# it does. The number before a name is its place here (pill_number). CI passes and Finished are boxes, not pills
# (WAITS).
PILLS = (
    ("pull_button", ("pull",), "Git pull", "Get up to date", "Bring in what GitHub has that this checkout lacks"),
    ("commit_button", ("commit",), "Commit", "Your changes",
     f"Stage every change and new file and commit them, after the version and manifest checks. The commit's message "
     f"is \"{DEFAULT_MESSAGE}\""),
    ("push_button", ("push",), "Push", "Your commits",
     "Push your commits to GitHub. What GitHub has that this checkout lacks comes in under them first. Then CI's "
     "jobs run here"),
    ("ci_box", ("ci",), "CI passes", "Nothing to press",
     "Nothing to press. This step waits until GitHub's CI passed on the commit you pushed"),
    ("rerun_ci_button", ("ci",), "Run CI again", "CI on GitHub",
     "Start CI's failed jobs on this commit again. This is for a failure of GitHub's own. When the code is wrong, "
     "fix it and commit"),
    ("start_button", ("start",), "Start release", "After CI passes",
     "Write the release, commit it, push it and start the release on GitHub"),
    ("stop_button", ("run",), "Stop run", "The release on GitHub",
     "Stop the release on GitHub (gh run cancel). This is safe until a portal is published, because the portals see "
     "only portal tags"),
    ("resume_button", ("run",), "Resume run", "The failed jobs",
     "Start the jobs that failed or were stopped again (gh run rerun --failed). What is out already is skipped, and "
     "the draft is made anew"),
    ("test_button", ("test",), "Device test", "The draft portal",
     "Install the draft portal on this device from GitHub and start it (check-release draft). Test it as a user "
     "would"),
    ("publish_button", ("publish",), "Publish", "The test passed",
     "The device test passed. Publish the draft, which makes the portal tag. The portals offer it from then on"),
    ("reject_button", ("publish",), "Not OK", "The test failed", "The device test failed. The draft stays unpublished"),
    # Finishing while GitHub still runs the release's last runs, Finished once every one of them ended (owner,
    # 15-12-2026: "Finished" was lit while things still ran). Green all over then, and gray as long as anything runs
    # (owner, 28-12-2026: the last pill, Open run, was lit during a release, which looked finished; it is gone)
    ("ready_box", ("ready",), "Finishing", "Nothing to press",
     "Nothing to press. This step waits until GitHub runs nothing more. Finished follows it"),
    ("finished_box", (), "Finished", "Nothing to press",
     "Nothing to press. It turns green when the release is out and nothing runs on GitHub anymore"),
    ("finish_button", ("finish",), "Pull", "The pin commit", "Bring in the release's Pin ... commit"),
)


class ReleasePage(QWidget):
    """The release: what it holds, and its steps in order, each with its pills."""

    def __init__(self, window: "ReleaseWindow"):
        super().__init__()
        self.release_window = window
        self.rejected_here: dict[str, list[str]] = {}     # Not OK without settings: by run url
        self.push_failed: tuple[str, str] = ("", "")       # HEAD and why, when its last Push ended badly
        self.recorded_here: list[str] = []                 # the releases timed, without settings
        self.table = QTableWidget(0, len(COLUMNS))
        self.table.setHorizontalHeaderLabels(COLUMNS)
        self.table.verticalHeader().setVisible(False)
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(len(COLUMNS) - 1, QHeaderView.ResizeMode.Stretch)
        for place, (attribute, _steps, name, caption, tip) in enumerate(PILLS, 1):
            kind = StepBox if attribute in WAITS else StepPill
            setattr(self, attribute, kind(f"{pill_number(place)}. {name}", caption, tip))
        self.pull_button.clicked.connect(self.pull)
        self.commit_button.clicked.connect(self.commit)
        self.push_button.clicked.connect(self.release_window.push)
        self.rerun_ci_button.clicked.connect(self.rerun_ci)
        self.start_button.clicked.connect(self.start)
        self.stop_button.clicked.connect(self.stop_run)
        self.resume_button.clicked.connect(self.resume_run)
        self.test_button.clicked.connect(self.device_test)
        self.publish_button.clicked.connect(self.publish)
        self.reject_button.clicked.connect(self.reject)
        self.finish_button.clicked.connect(self.pull)
        # Two small banners side by side (owner, 15-12-2026), each with its reason in its tooltip. The portal video's
        # (owner, 15-11-2026): orange while the wiki's Portal Tour is older than the portal. The website's: orange
        # while the suite's website is behind this checkout. It has no button: Nexus Website publishes it.
        self.video_banner, self.video_note = small_banner()
        self.record_button = QPushButton("Record")
        self.record_button.setStyleSheet("QPushButton { background:#1b1b1b; color:white; border:none; "
                                         "border-radius:4px; padding:2px 14px; font-weight:700; }"
                                         "QPushButton:disabled { color:#8a8a8a; }")
        self.record_button.setToolTip(f"Record the wiki's Portal Tour from this checkout ({flow.RECORD_VIDEO}). It "
                                      "takes a few minutes, with the voice of Nexus TTS's speech engine. The output is on the Commands tab")
        self.record_button.clicked.connect(self.record_video)
        self.video_banner.layout().addWidget(self.record_button)
        self.website_banner, self.website_note = small_banner()
        self.reminders = QHBoxLayout()
        self.reminders.setSpacing(8)
        self.reminders.addWidget(self.video_banner, 1)
        self.reminders.addWidget(self.website_banner, 1)
        self.video_reason = ""                  # why the video must be recorded first; read with the checkout
        # How long the previous release took from its first step to Finished, the one being made and the deviation between
        # the two (owner, 20-11-2026); a deviation over the limit also shows in an orange banner. The window places
        # the three in its header, after its own pills (owner, 11-12-2026).
        self.time_before = MetricBox("Previous release")
        self.time_now = MetricBox("Current release")
        self.time_deviation = MetricBox("Deviation")
        self.time_boxes = [self.time_before, self.time_now, self.time_deviation]
        for box in self.time_boxes:
            box.hide()
        self.slow_banner = QFrame()
        self.slow_banner.setStyleSheet(f"QFrame {{ background:{ORANGE}; border-radius:6px; }}")
        slow = QHBoxLayout(self.slow_banner)
        self.slow_note = QLabel()
        self.slow_note.setWordWrap(True)
        self.slow_note.setStyleSheet("color:#1b1b1b; font-weight:700; background:transparent;")
        slow.addWidget(self.slow_note, 1)
        self.slow_banner.hide()
        self.times: list[flow.ReleaseTime] = []
        self.clock = self.kept_clock()          # the release being made: when its first step was pressed, and its end
        self.clock_sha = ""                     # its release commit, once its run passed
        self.ticking = QTimer(self, interval=1000)      # the Current release box counts while its release is made
        self.ticking.timeout.connect(self.show_times)
        self.time_checker = UpdateChecker(self)
        self.time_checker.finished.connect(self.times_checked)
        self.why_not = QLabel()                 # why Start cannot go yet
        self.why_not.setWordWrap(True)
        self.why_not.setStyleSheet(f"color:{ORANGE}; font-weight:600;")
        self.portal_choice = QComboBox()        # the run's portal draft waiting for its device test
        # Room before the tag (owner, 04-11-2026: this field only, not the theme every app shares)
        self.portal_choice.setStyleSheet("QComboBox { padding-left: 8px; }")
        self.portal_choice.currentIndexChanged.connect(self.show_state)     # Device test follows the draft picked
        self.output = StepLog(self, "Nexus release", window.step_wrote)     # shows in Commands
        self.picks: list[flow.Pick] = []
        self.rows: list[tuple[flow.Pick, QComboBox, QLineEdit]] = []
        self.facts = flow.Facts()
        self.head = ""                          # the checkout's HEAD when the steps were read last
        self.ci_waited = ""                     # the HEAD that CI passes was the step to do on: Start follows by itself

        self.pills: list[MetricBox] = [getattr(self, attribute) for attribute, *_rest in PILLS]
        self.states: dict[str, str] = {}        # where each step stands, as shown: flow.step_states and "running"
        self.lines: dict[str, str] = {}         # each step's line, which its pills' tooltips give
        self.edges: dict[MetricBox, str] = {}   # the edge each pill has
        same_width(self.pills)
        steps = QGridLayout()
        for place, pill in enumerate(self.pills):
            # As wide as each other, and together as wide as the page
            pill.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
            steps.addWidget(pill, place // PILLS_A_ROW, place % PILLS_A_ROW)
        for column in range(PILLS_A_ROW):
            steps.setColumnStretch(column, 1)
        # What the release holds is a tab of its own, Contents (owner, 01-11-2026: with the steps on one tab the
        # table was squeezed); the steps have this tab, each with its pill.
        self.contents = QWidget()
        contents = QVBoxLayout(self.contents)
        contents.addLayout(info_row(
            "What the release holds. The versions offered follow the CHANGELOG entries. Type another to override.",
            "One release of the suite holds each app that ships something new since its last release. It also holds "
            "the portal, and core when it changed since its last version. The version offered first follows the "
            "CHANGELOG entries since the last tag. <b>Breaking.</b> makes a major release, <b>Added.</b> a minor one "
            "and <b>Fixed.</b> a patch. Type another version to override it. The portal's version says <b>auto</b>. "
            "The tool works out that version when it writes the release. That version is at least what the app "
            "releases need, and you can type it too. Notes become the release notes on GitHub."))
        contents.addWidget(self.table, 1)
        # The steps' explanation, behind the round "i" the window puts at the right end of its header (owner,
        # 11-12-2026: no line of text above the pills).
        self.info = InfoButton(
            "The release's steps in their order, as numbered pills. The current step's pill is lit.<br>"
            "<b>1.</b> Git pull gets this checkout up to date.<br>"
            "<b>2.</b> Commit commits your changes.<br>"
            "<b>3.</b> Push sends them to GitHub.<br>"
            "<b>4.</b> CI passes has nothing to press. It waits until GitHub's CI passed.<br>"
            "<b>5.</b> Run CI again is for a CI failure of GitHub's own.<br>"
            "<b>6.</b> Start release starts the new release. What it holds is on the Contents tab.<br>"
            "<b>7.</b> Stop run stops the release on GitHub.<br>"
            "<b>8.</b> Resume run starts its failed jobs again.<br>"
            "<b>9.</b> Device test installs the draft portal here.<br>"
            "<b>10.</b> Publish publishes the portal after a good test.<br>"
            "<b>11.</b> Not OK leaves it a draft.<br>"
            "<b>12.</b> Finishing has nothing to press. It waits until GitHub runs nothing more.<br>"
            "<b>14.</b> Finished has nothing to press. It turns green when nothing runs on GitHub "
            "anymore. No pill is number 13.<br>"
            "<b>15.</b> Pull brings in the pin commit. This is the last step.<br>"
            "The edge of a pill says where its step stands. Orange is the step to do now. Green is done. Red "
            "failed. A pill that is blue all over runs now. Hover over a pill to read what it "
            "does and what there is to do. Only a lit pill "
            "does anything, so you never need a command or another tab. The new release starts by itself when CI "
            "passes while this window is open. The box under the pills shows GitHub's runs on "
            "the newest push, each with its jobs.", "What the release tab does")
        # The banners' place is kept while none shows (owner, 11-12-2026: the pills must not move up and down
        # with a banner): one banner high, and higher only while more than one shows.
        self.banners = QWidget()
        banners = QVBoxLayout(self.banners)
        banners.setContentsMargins(0, 0, 0, 0)
        banners.addLayout(self.reminders)
        banners.addWidget(self.slow_banner)
        banners.addWidget(self.why_not)
        banners.addStretch(1)
        self.banners.setMinimumHeight(BANNER_H)
        # Never higher than its banners: until GitHub's runs are in, the ticker is hidden, and this place took half
        # of its height, so the pills jumped up when the window opened (owner, 11-12-2026).
        self.banners.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
        lay = QVBoxLayout(self)
        lay.addWidget(self.banners)
        lay.addLayout(steps)
        choice = QHBoxLayout()                  # the draft to test, shown only when more than one waits
        choice.addWidget(self.portal_choice)
        choice.addStretch(1)
        lay.addLayout(choice)
        # GitHub's runs on the newest push with their jobs, in a box over the page's width under the pills (owner,
        # 11-12-2026: it was a line under the header). The box takes the height that is left.
        lay.addWidget(window.ticker, 1)
        lay.addStretch(0)                       # holds the pills at the top while the ticker is hidden

    # --- how long the release takes -------------------------------------------------------------------------------

    def check_times(self) -> None:
        """Reads the releases' times from GitHub off the GUI thread; the build indicator asks with each of its looks."""
        source, root = self.release_window.times_source, self.release_window.root
        if source is None or self.time_checker.running:
            return

        def read() -> object:
            try:
                return source(root)
            except (OSError, ValueError) as exc:      # offline, or GitHub's limit used up: the times stay as they are
                return exc
        self.time_checker.start(read)

    def deviation_limit(self) -> int:
        settings = self.release_window.settings
        try:
            return int(settings.value(flow.DEVIATION_KEY, flow.DEVIATION_LIMIT)) if settings is not None \
                else flow.DEVIATION_LIMIT
        except (TypeError, ValueError):
            return flow.DEVIATION_LIMIT

    def times_checked(self, result: object) -> None:
        if isinstance(result, list):
            self.times = result
        self.show_times()

    def kept_clock(self) -> flow.Clock:
        """The clock a window before this one left running, so a restart of the tool in the middle of a release keeps
        its time, the time the tool was closed included (only the device test is not counted). One that ended is over (owner,
        20-11-2026: "If I open NRT to start a new release ... everything before it is previous"), as is one that is
        too old to be a release still being made, and one kept in the form of before (start and end alone)."""
        settings = self.release_window.settings
        try:
            start, end, counted, since = (float(x) for x in str(settings.value(CLOCK_KEY, "") or "").split()) \
                if settings is not None else flow.NO_CLOCK
        except ValueError:
            return flow.NO_CLOCK
        return (start, 0.0, counted, since) if start and not end and time.time() - start < flow.CLOCK_STALE \
            else flow.NO_CLOCK

    def recorded(self) -> dict[str, float]:
        """The releases this tool timed, by release commit: the seconds from their first step to Finished."""
        settings = self.release_window.settings
        marks = str(settings.value(RECORDED_KEY, "") or "").split() if settings is not None else self.recorded_here
        found = {}
        for mark in marks:
            sha, _, seconds = mark.partition(":")
            try:
                found[sha] = float(seconds)
            except ValueError:
                continue
        return found

    def run_clock(self, step: str, running: bool, facts: flow.Facts, starts: bool = True) -> None:
        """The clock after a look at the steps (flow.clock_step), kept in the settings; a release whose run passed
        is written down with its time, for the Previous release box of the next one."""
        clock = flow.clock_step(self.clock, step, running, facts, time.time(), starts)
        if clock == self.clock:
            return
        if clock[0] != self.clock[0]:           # a new round: the release before is the previous one now
            self.clock_sha = ""
        self.clock = clock
        settings = self.release_window.settings
        if settings is not None:
            settings.setValue(CLOCK_KEY, " ".join(str(value) for value in clock))
        if clock[1] and facts.run is not None:
            self.clock_sha = facts.run.sha
            mark = f"{facts.run.sha}:{round(clock[2])}"
            if settings is not None:
                kept = str(settings.value(RECORDED_KEY, "") or "").split()
                settings.setValue(RECORDED_KEY, " ".join([*kept, mark][-20:]))
            else:
                self.recorded_here.append(mark)
        self.show_times()

    def show_times(self) -> None:
        """Previous release, Current release and the deviation (owner, 20-11-2026). Previous: the last release that
        went out before the one being made, with the time this tool measured for it, or GitHub's own (its CI and its
        release run) for a release it did not time. Current: the release being made, from the first step pressed to
        Finished, counting while it is made; a dash while none is. The banner when the current one takes more
        than the limit longer; while it is made a deviation says nothing yet unless it is over the limit already."""
        times, limit = self.times, self.deviation_limit()
        start, end = self.clock[:2]
        for box in self.time_boxes:
            box.setVisible(bool(times) or bool(start))
        self.slow_banner.hide()
        if bool(start and not end) != self.ticking.isActive():
            self.ticking.start() if start and not end else self.ticking.stop()
        # The previous one: out, and not the one the clock times (its commit is younger than the clock's start)
        before = next((t for t in times if not t.running and t.sha != self.clock_sha
                       and (not start or t.at < start)), None)
        previous = measured = None
        if before is None:
            self.time_before.set_value("—", "No release before this one on GitHub.")
        else:
            measured = self.recorded().get(before.sha)
            previous = measured if measured is not None else before.total
            self.time_before.set_value(
                short_time(flow.duration_text(previous)), f"Release commit {before.sha[:7]}. " + (
                    "Measured here: from the first step pressed to Finished, without the device test."
                    if measured is not None else
                    "Not timed by this tool, so this is GitHub's own time. " + (
                        f"Its CI before Start took {flow.duration_text(before.before)}. " if before.before else
                        "The time of its CI before Start is not known. ") +
                    f"From Start to the end of the release on GitHub took {flow.duration_text(before.release)}. "
                    "Nothing of this computer is in it, such as the push with CI's jobs here or the waiting."))
        current, counting = None, False
        if start:
            current, counting = flow.clock_time(self.clock, time.time()), not end
            self.time_now.set_value(short_time(flow.duration_text(current)),
                                    "The time this release takes, on this computer's clock, from the first step "
                                    "pressed (Commit, Push or Start new release) to Finished. It stands still "
                                    "during the device test only.")
        elif times and times[0].running:        # started elsewhere, or before this window: GitHub's time so far
            current, counting = times[0].total, True
            self.time_now.set_value(short_time(flow.duration_text(current)),
                                    f"Release commit {times[0].sha[:7]}, not started from this window. This is "
                                    "GitHub's own time so far, its CI before Start and its release run.")
        else:
            self.time_now.set_value("—", "No release is being made. The time starts with the first step you press. "
                                         "That is Commit, Push or Start new release.")
        # Only against a time measured the same way: GitHub's own leaves out this computer and the waiting. A push
        # with nothing to release ended without a release to compare.
        more = None if end and not self.clock_sha else \
            flow.deviation(current, measured) if start else flow.deviation(current, previous)
        over = more is not None and round(more) > limit
        known = more is not None and (over or not counting)
        self.time_deviation.set_value(short_time(flow.deviation_text(more)) if known else "—",
                                      f"The current release against the previous one. Over "
                                      f"{flow.duration_text(limit)} longer shows an orange banner.")
        self.time_deviation.set_colour(ORANGE if over else GREY)
        if over:
            self.slow_note.setText(
                f"This release {'is taking' if counting else 'took'} {flow.duration_text(more)} longer than the "
                f"previous one ({flow.duration_text(current)} against "
                f"{flow.duration_text(previous)}).")
            self.slow_banner.show()

    # --- what the release holds -----------------------------------------------------------------------------------

    def fill(self) -> None:
        """The rows of the release as the checkout is now; what was typed in a row that is still there stays."""
        # What the owner typed stays; a version only offered does not (owner, 31-10-2026: after the tags were
        # fetched, the old offer 5.3.0 stayed in the table as if typed, and Start refused it)
        typed = {pick.label: (combo.currentText() if combo.currentText() != pick.choices[0] else "", notes.text())
                 for pick, combo, notes in self.rows}
        root = self.release_window.root
        self.picks = flow.picks(root) if flow.releases_on_github(root) else []
        self.table.setRowCount(len(self.picks))
        self.rows = []
        for i, pick in enumerate(self.picks):
            for col, text in ((0, pick.label), (1, pick.unit.version), (3, pick.why)):
                item = QTableWidgetItem(text)
                item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                item.setToolTip(pick.why)
                if col == 0 and pick.unit.kind == "app":
                    item.setForeground(QColor(ORANGE))
                self.table.setItem(i, col, item)
            combo = QComboBox()
            combo.setEditable(True)
            combo.addItems(pick.choices)
            combo.setToolTip(f"{pick.choices[0]}: {pick.why}.\n\n{SEMVER_TIP}")
            notes = QLineEdit()
            notes.setPlaceholderText("What this release brings (optional)")
            if pick.label in typed:
                if typed[pick.label][0]:
                    combo.setEditText(typed[pick.label][0])
                notes.setText(typed[pick.label][1])
            self.table.setCellWidget(i, 2, combo)
            self.table.setCellWidget(i, 4, notes)
            self.rows.append((pick, combo, notes))
        self.portal_choice.clear()
        self.portal_choice.addItems(flow.waiting_portals(root))
        self.show_video(flow.video_reason(root))
        self.show_website(flow.website_reason(root))

    def chosen(self) -> list[flow.Pick]:
        for pick, combo, notes in self.rows:
            pick.version, pick.notes = combo.currentText().strip(), notes.text()
        return [pick for pick, _combo, _notes in self.rows]

    # --- the steps ------------------------------------------------------------------------------------------------

    def read_facts(self) -> flow.Facts:
        """What the steps stand on, from git and the runs the header fetched (it costs no request)."""
        window = self.release_window
        root, base = window.root, window.base()
        runs = window.build.runs
        head = self.head = (rp.git(root, "rev-parse", "HEAD") or "").strip()
        run = flow.cycle_run(root, runs, self.rejected(flow.release_run(runs)))
        unstaged, staged, ahead = rp.git_state(root, base)
        return flow.Facts(
            behind=rp.behind(root, base) or int(flow.pushed_elsewhere(root, runs) is not None), dirty=unstaged or staged, ahead=ahead,
            ci=flow.ci_state(runs, head) if window.build.source is not None else "unknown",
            unpushed=flow.unpushed_release(root, base), something=bool(self.picks), run=run,
            drafts=[t for t in flow.waiting_portals(root, run.sha) if not flow.published(root, runs, t)]
            if run else [],
            restart=run is not None and run.sha != head, rejected=self.rejected(run),
            push_failed=self.push_failed[1] if ahead and self.push_failed[0] == head else "",
            building=flow.still_running(runs))

    def pushing(self) -> bool:
        """Whether the command that runs is the Push step's."""
        return self.release_window.commands.running == rp.push_command()

    def command_output(self, _data: str) -> None:
        """A piece of the running command's output: while Push runs, its step and the header's ticker say how far
        CI's jobs here are."""
        if not self.pushing():
            return
        progress = flow.local_ci(self.release_window.commands.output_of_run)
        if progress.started:
            self.release_window.ticker.show_local(progress.line(), failed=bool(progress.failed))
            self.show_state()

    def command_ended(self) -> None:
        """A command ended: when it was the recording of the portal video, whether the video is current now; when it
        was Push, how (push_failure), kept for this HEAD until it is pushed or changes; the ticker goes back to
        GitHub's runs."""
        commands = self.release_window.commands
        if commands.last_command == flow.RECORD_VIDEO:      # the video may be current now, the status unchanged
            self.show_video(flow.video_reason(self.release_window.root))
            return
        if commands.last_command.startswith(flow.PUBLISH):
            self.release_window.build.expect_runs()
        if commands.last_command != rp.push_command():
            return
        head = (rp.git(self.release_window.root, "rev-parse", "HEAD") or "").strip()
        why = flow.push_failure(commands.output_of_run, commands.last_code)
        self.push_failed = (head, why) if why else ("", "")
        self.release_window.ticker.show_local("")

    def rejected(self, run: rp.BuildRun | None) -> list[str]:
        """The drafts of *run* the owner said Not OK to, kept in NRT's settings by the run (a run made again makes its
        draft anew, untested); without settings, for this session."""
        if run is None:
            return []
        settings = self.release_window.settings
        if settings is None:
            return list(self.rejected_here.get(run.url, []))
        marks = str(settings.value(REJECTED_KEY, "") or "").split()
        return [mark.split("|", 1)[1] for mark in marks if mark.startswith(f"{run.url}|")]

    def show_state(self) -> None:
        """Each step's state and line, shown by its pills (their edge and their tooltip), and only the pills of the
        step to do now lit (none while a command runs)."""
        window = self.release_window
        idle = not window.commands.is_running() and bool(window.commands.bash)
        facts = self.facts = self.read_facts()
        self.choose_drafts(facts.drafts)              # before the lines, which name where the chosen one is tested
        states = flow.step_states(facts)
        now = flow.current_step(facts)
        running = window.commands.is_running()
        if running and now:
            states[now] = "running"
        self.run_clock(now, running, facts, flow.starts_clock(window.commands.running))
        self.states = states
        # The release is out and nothing at all runs on GitHub
        through = states["ready"] == "done" and facts.run is not None and not facts.building and window.build.quiet()
        working = self.working(now, facts)
        titles = {}
        for key, title, what in flow.STEPS:
            titles[key] = title
            self.lines[key] = self.detail(key, states[key], facts) or what
        for pill, (_attribute, keys, _name, _caption, tip) in zip(self.pills, PILLS):
            state = states[keys[0]] if keys else "later"
            if pill is self.rerun_ci_button and state == "now":
                state = "later"                 # the wait is the CI passes box's; this pill's turn is a failure
            if pill is self.finished_box:       # done with Finishing, never the step to do itself
                state = "done" if through else "later"
            fill = RUNS if pill is working else GREEN if pill is self.finished_box and through else ""
            if self.edges.get(pill) != EDGES[state] or pill.filled != fill:
                self.edges[pill] = EDGES[state]
                pill.paint(EDGES[state], fill)
            pill.setToolTip("\n\n".join([*(f"{titles[key]}: {self.lines[key]}" for key in keys), tip]))
        reasons = flow.ready(window.root, window.base()) if self.picks and not facts.unpushed else []
        self.why_not.setText("Nothing to release: no app changed since its last release." if not self.picks and not now
                             else "")
        self.why_not.setVisible(bool(self.why_not.text()))
        self.pull_button.setEnabled(idle and now == "pull")
        self.commit_button.setEnabled(idle and now == "commit")
        files = len(flow.dirty_paths(window.root)) if now == "commit" else 0
        self.commit_button.caption.setText(f"{files} file{'s' if files != 1 else ''} changed" if files else
                                           "Your changes")
        self.push_button.setEnabled(idle and now == "push")
        # CI passes: lit while GitHub's CI on the commit is what the release waits for, and its caption says where
        # that CI stands.
        self.ci_box.setEnabled(now == "ci")
        self.ci_box.caption.setText({"building": "CI is running", "failed": "CI failed"}.get(facts.ci, "Waiting for CI")
                                    if now == "ci" else "CI passed" if facts.ci == "passed" else "Nothing to press")
        self.rerun_ci_button.setEnabled(idle and now == "ci" and facts.ci == "failed" and bool(self.rerunnable()))
        # A pill keeps its name. What it does now is its caption (owner, 11-12-2026: the pills' names).
        going = working is self.start_button and now == "run"
        self.start_button.caption.setText("The release is running" if going else
                                          "Push and start" if facts.unpushed else "After CI passes")
        self.start_button.setEnabled(idle and now == "start" and not self.video_reason
                                     and (bool(facts.unpushed) or not reasons))
        self.record_button.setEnabled(idle)
        run = facts.run
        self.stop_button.setEnabled(idle and now == "run" and run is not None and not run.done)
        self.resume_button.setEnabled(idle and now == "run" and run is not None and run.done and not run.passed)
        self.resume_button.caption.setText("Start again on this commit" if facts.restart else "The failed jobs")
        self.portal_choice.setVisible(self.portal_choice.count() > 1)
        self.test_button.setEnabled(idle and now == "test" and bool(facts.drafts))
        self.publish_button.setEnabled(idle and now == "test")
        self.reject_button.setEnabled(now == "test")
        self.finish_button.setEnabled(idle and now == "finish")
        # Finishing: lit while GitHub's runs are what the release waits for. Its caption counts them, its tooltip
        # names them. Finished: green all over once nothing runs on GitHub anymore, gray until then.
        self.ready_box.setEnabled(now == "ready")
        runs = len(facts.building)
        self.ready_box.caption.setText(f"Waiting for {runs} run{'s' if runs != 1 else ''}" if now == "ready" else
                                       "Nothing to press")
        self.finished_box.setEnabled(through)
        self.finished_box.caption.setText("All runs finished" if through else "Nothing to press")
        # CI passed on the commit this window waited for: Start new release follows by itself (owner, 20-11-2026),
        # once nothing holds it (a command that runs, the portal video, a tree not ready). After the steps are
        # drawn, never from inside them.
        if now == "ci":
            self.ci_waited = self.head
        elif now != "start" or self.ci_waited != self.head:
            self.ci_waited = ""
        elif idle and self.autostart_on() and not self.video_reason and not reasons \
                and flow.autostart(facts, self.ci_waited, self.head):
            self.ci_waited = ""
            QTimer.singleShot(0, self.auto_start)

    def working(self, now: str, facts: flow.Facts) -> QWidget | None:
        """The pill of the step that runs now: its command here, or GitHub at work on it. None while the release waits
        for the owner, and for a command that is no step, such as one typed on the Commands tab."""
        command = self.release_window.commands.running if self.release_window.commands.is_running() else ""
        if command:
            if command.startswith(flow.PUBLISH):
                return self.publish_button
            if command.startswith("gh run cancel "):
                return self.stop_button
            if command.startswith("gh run rerun "):
                return self.rerun_ci_button if now == "ci" else self.resume_button
            if command == rp.pull_command():
                return self.finish_button if now == "finish" else self.pull_button
            if command == rp.push_command():
                return self.push_button
            if command == flow.restart_command():
                return self.resume_button
            if command.endswith(flow.push_and_start_command()):
                return self.start_button
            return self.commit_button if "git commit" in command else None
        if now == "ci":
            return self.ci_box if facts.ci != "failed" else None
        if now == "run":                        # GitHub makes the release. Stop run would read as if it stops
            return self.start_button if facts.run is not None and not facts.run.done else None
        return self.ready_box if now == "ready" else None

    def autostart_on(self) -> bool:
        """Start new release follows CI by itself unless NRT's settings say release/autostart=false."""
        settings = self.release_window.settings
        kept = str(settings.value(flow.AUTOSTART_KEY, "true")) if settings is not None else "true"
        return kept.strip().lower() not in ("false", "0", "no", "off")

    def auto_start(self) -> None:
        """Start new release without its pill and its question, when it is still the step to do."""
        window = self.release_window
        if window.commands.is_running() or flow.current_step(self.read_facts()) != "start":
            return
        self.start(asked=False)

    def detail(self, key: str, state: str, facts: flow.Facts) -> str:
        """The step's line while it is the one to do or failed: what is there to do, in words; "" for its usual
        line."""
        if state == "running":
            if key == "push":                   # CI's jobs here, as they end (owner, 15-11-2026: it seemed to hang)
                progress = flow.local_ci(self.release_window.commands.output_of_run)
                if progress.started:
                    return progress.line() + " Then git push; the output is on the Commands tab."
            return RUNNING.get(key, RUNNING_ELSE)
        if key == "push" and state == "failed" and facts.push_failed:
            return facts.push_failed
        if key == "test" and state == "later" and facts.drafts and flow.current_step(facts) in (
                "pull", "commit", "push", "ci", "start"):
            # After Not OK, or after a restart of NRT, which keeps nothing of its own: the draft says it is still there
            return (f"{', '.join(facts.drafts)} is still a draft, not published: Start new release replaces it with "
                    "a new one.")
        if key == "finish" and state == "done" and facts.run is not None:
            return flow.READY                   # a release is out, GitHub runs nothing more and it is pulled in
        if state not in ("now", "failed"):
            return ""
        window = self.release_window
        if key == "ready":
            return (f"GitHub still runs {', '.join(facts.building)}. Wait until "
                    f"{'it finishes' if len(facts.building) == 1 else 'they finish'}. Nothing to press"
                    + (". The git pull comes after it." if facts.behind else "."))
        if key == "pull":
            return f"{facts.behind} commit{'s' if facts.behind != 1 else ''} on GitHub that this checkout lacks."
        if key == "commit":
            files = len(flow.dirty_paths(window.root))
            return f"{files} file{'s' if files != 1 else ''} changed. Press Commit."
        if key == "push":
            return f"{facts.ahead} commit{'s' if facts.ahead != 1 else ''} to push."
        if key == "ci":
            if facts.ci == "failed" and not self.rerunnable():
                return ("Run CI again asked GitHub to start the failed jobs again. Wait until GitHub shows them "
                        "running. When a test failed, running it again does not help. Fix it, then Commit and Push.")
            if facts.ci == "failed":
                return ("CI failed on this commit. When GitHub had trouble of its own, such as an error of its "
                        "servers or a job that never started, press Run CI again. When a test failed, fix it, then "
                        "Commit and Push.")
            then = " Start new release follows by itself." if facts.something and self.autostart_on() else ""
            return (f"CI is running on this commit. Wait until it passes.{then}" if facts.ci == "building" else
                    f"GitHub has no CI run on this commit yet. Wait a moment.{then}")
        if key == "start":
            if self.video_reason:
                return "Record a new portal video first, with the orange banner. The release waits for it."
            return (f"The release commit is not pushed yet ({facts.unpushed}). Push and start." if facts.unpushed
                    else "Check the versions on the Contents tab, then Start new release.")
        if key == "run" and facts.run is not None:
            link = " The GitHub build pill opens it on GitHub."     # a tooltip has no link to click
            if not facts.run.done:
                return (f"{flow.WORKFLOW_NAME} is {facts.run.outcome} on {facts.run.sha[:7]}. Its first job waits until "
                        f"CI passed on that commit, then it builds. Device test and Publish come after it. Wait, or "
                        f"Stop run.{link}")
            if facts.restart:
                return (f"{flow.WORKFLOW_NAME} ended {facts.run.outcome} on {facts.run.sha[:7]}. The fix is pushed and "
                        f"passed CI. Start again on this commit. The release is not written anew.{link}")
            return (f"{flow.WORKFLOW_NAME} ended {facts.run.outcome}. When it failed on something of GitHub's, Resume "
                    f"run. When the code must change, fix it, then Commit, Push, and start it again here.{link}")
        if key == "test" and state == "failed":
            return (f"Not OK: {', '.join(facts.drafts)} stays a draft, and no portal sees it. Fix what the test "
                    "showed. Then Commit your changes and Push them. Once CI passes, Start new release. It builds the "
                    "portal anew and skips the apps already out. Device test tests this draft again. Publish still "
                    "publishes it.")
        if key == "test" and facts.drafts:
            return f"{', '.join(facts.drafts)} is a draft: Device test, then Publish when it works or Not OK."
        if key == "publish" and facts.drafts:
            return "After the device test: Publish, or Not OK."
        if key == "finish":
            return "The release is out and GitHub runs nothing more. Press git pull to bring in its Pin ... commit."
        return ""

    def choose_drafts(self, drafts: list[str]) -> None:
        """Only the portals still drafts in the choice, the chosen one kept while it is one (owner, 05-11-2026: after
        the board's Publish it stayed on portal-v15.2.0, so Publish published it again and the other draft stayed)."""
        if not drafts:
            return
        items = [self.portal_choice.itemText(i) for i in range(self.portal_choice.count())]
        if items == drafts:
            return
        chosen = self.portal_choice.currentText()
        self.portal_choice.blockSignals(True)          # its change re-reads the steps: not while it is filled here
        self.portal_choice.clear()
        self.portal_choice.addItems(drafts)
        if chosen in drafts:
            self.portal_choice.setCurrentText(chosen)
        self.portal_choice.blockSignals(False)

    # --- the pills ------------------------------------------------------------------------------------------------

    def rerun_ci(self) -> None:
        window = self.release_window
        head = (rp.git(window.root, "rev-parse", "HEAD") or "").strip()
        failed = flow.not_asked(flow.failed_ci(window.build.runs, head), window.rerun_asked)
        if failed:
            window.rerun_asked.update((r.url, r.attempt) for r in failed)
            window.run_git(flow.rerun_ci_command(failed))

    def rerunnable(self) -> list[rp.BuildRun]:
        """The failed CI runs of HEAD that Run CI again has not asked for yet."""
        window = self.release_window
        head = (rp.git(window.root, "rev-parse", "HEAD") or "").strip()
        return flow.not_asked(flow.failed_ci(window.build.runs, head), window.rerun_asked)

    def pull(self) -> None:
        self.release_window.run_git(rp.pull_command())

    def commit(self) -> None:
        window = self.release_window
        try:
            window.commands.clear_logs()        # before the portal's bump, which the new log names
            if not self.offer_portal_bumps():
                return
            window.run_git(flow.commit_work_command(window.root, DEFAULT_MESSAGE, window.base(),
                                                    shlex.quote(sys.executable)))
        except Exception as exc:                # NRT keeps running: the Commands tab says the commit failed
            self.output.set_text(f"Commit failed: {exc}")

    def offer_portal_bumps(self) -> bool:
        """An apps.toml that changed since the last portal release needs a portal bump, or the commit's
        manifest check refuses the commit (owner, 02-11-2026: the step only refused): the bump is offered here
        (plan.portal_offer), and written with its CHANGELOG entry on a yes. False when a no leaves the commit
        where it is."""
        window = self.release_window
        root, base = window.root, window.base()
        offer = rp.portal_offer(root, base)
        if offer is not None:
            version, reason, why = offer
            name = rp.suite_name(root)
            answer = QMessageBox.question(
                self, "Commit", f"{name}: apps.toml changed since its last portal release ({why}), so the commit's "
                f"manifest check refuses the commit until the portal is bumped.\n\nBump the portal to {version} "
                f"({reason}) and write its CHANGELOG entry, then commit?")
            if answer != QMessageBox.StandardButton.Yes:
                self.output.set_text(f"Not committed. {name}'s portal needs a bump first, because apps.toml "
                                     f"changed ({why}). Say yes here to write it.")
                return False
            changed, text = rp.write_portal_bump(root, base, version)
            self.output.set_text(f"{name}: portal {version} in " + ", ".join(p.relative_to(root).as_posix()
                                 for p in changed) + f" and CHANGELOG entry \"{text}\" ({reason}): apps.toml changed "
                                 f"({why}), so the commit's manifest check needs this bump. The portal release itself "
                                 "follows in the release.")
            window.reload()
        return True

    def show_video(self, reason: str) -> None:
        """The portal video's banner: shown with *reason* while the video must be recorded first."""
        self.video_reason = reason
        self.video_note.setText("Record new video" if reason == flow.VIDEO_STALE else "Video check failed")
        self.video_note.setToolTip(reason)
        self.video_banner.setVisible(bool(reason))
        self.show_state()

    def show_website(self, reason: str) -> None:
        """The website's banner: shown with *reason* in its tooltip while the website is behind. It holds nothing."""
        self.website_note.setText("Website check failed" if "could not run" in reason else "Release the website")
        self.website_note.setToolTip(f"{reason}\n\nPublish it with Nexus Website, then Refresh here." if reason else "")
        self.website_banner.setVisible(bool(reason))

    def record_video(self) -> None:
        """Records the wiki's Portal Tour on the Commands tab; when it ends, the checkout is read again and the
        banner goes."""
        self.release_window.run_git(flow.RECORD_VIDEO)

    def start(self, asked: bool = True) -> None:
        """Start new release. *asked* False: started by itself after CI passed (auto_start), so without the
        question; what holds a release still shows in its message."""
        window = self.release_window
        self.show_video(flow.video_reason(window.root))        # again, right before: the banner may be minutes old
        if self.video_reason:
            QMessageBox.warning(self, "Start new release", self.video_reason)
            return
        pending = flow.unpushed_release(window.root, window.base())
        if pending:                             # the release commit is made; its push stopped: push and start
            command = flow.push_and_start_command()
            if window.confirm_git("Push and start", f"Push the release commit and start it on GitHub:\n\n{pending}",
                                  command):
                window.run_git(command)
            return
        # The last releases are read from the tags here: GitHub's first, so a portal published since counts; what
        # main has that this checkout lacks (the last release's Pin ... commit) comes in first, then the versions
        # are read again and shown in the question below (owner, 31-10-2026: no second Start, nothing by hand)
        fetched = flow.fetch_tags(window.root)
        if isinstance(fetched, flow.FetchFailed):
            QMessageBox.warning(self, "Start new release", fetched.explain())
            return
        pulled = flow.catch_up(window.root, window.base())
        if pulled is None:
            QMessageBox.warning(self, "Start new release", f"{window.base()} has commits this checkout lacks, and "
                                "git pull --rebase could not bring them in: Get up to date first.")
            return
        if fetched or pulled:
            window.reload()
        reasons = flow.ready(window.root, window.base())
        chosen = self.chosen()
        problems = flow.problems(chosen)
        if reasons or problems or not chosen:
            QMessageBox.warning(self, "Start new release", "\n".join(reasons + problems) or "Nothing to release.")
            return
        rows = "\n".join(f"{p.label}: {p.unit.version} -> {p.version or p.choices[0]}" for p in chosen)
        if asked and not window.confirm_git("Start new release", "Write this release, commit it, push it to main "
                                            f"and start it on GitHub:\n\n{rows}",
                                            flow.start_command("Release ...")):
            return
        log, tags = flow.write(window.root, chosen, window.base())
        message = flow.commit_message(tags)
        log = ([] if asked else ["CI passed: the release starts by itself.", rows, ""]) + log
        log += ["", f"This commits \"{message}\", pushes it and starts {flow.RELEASE_WORKFLOW} on GitHub. "
                "The Commands tab shows the output."]
        self.output.set_text("\n".join(log))
        window.run_git(flow.start_command(message))

    def run(self) -> rp.BuildRun | None:
        return flow.release_run(self.release_window.build.runs)

    def stop_run(self) -> None:
        run = self.run()
        if run is not None and QMessageBox.question(
                self, "Stop run", f"Stop {flow.WORKFLOW_NAME} on {run.sha[:7]}? What is published stays. The "
                                  "stopped run publishes no portal.") == QMessageBox.StandardButton.Yes:
            self.release_window.run_git(flow.stop_command(run))

    def resume_run(self) -> None:
        """Resume run: the failed jobs again on the same commit; with a fix on top (restart), the release started
        again on HEAD, written as it is."""
        run = self.run()
        if run is None:
            return
        if self.facts.restart:
            window = self.release_window
            if window.confirm_git("Start again on this commit", f"Start {flow.WORKFLOW_NAME} again on HEAD, the fix on "
                                  f"top of {run.sha[:7]}. It runs the release as written and writes nothing new.",
                                  flow.restart_command()):
                window.run_git(flow.restart_command())
            return
        self.release_window.run_git(flow.resume_command(run))

    def device_test(self) -> None:
        tag = self.portal_choice.currentText()
        if not tag:
            return
        try:
            self.release_window.launch(flow.device_test_line(self.release_window.root, tag))
        except RuntimeError as exc:
            self.output.set_text(str(exc))
            return
        self.output.set_text(f"A terminal downloads the draft of {tag}, checks it against its SHA256SUMS, installs "
                             "it and starts it. Test it as a user would. Then Publish, or Not OK.")

    def publish(self) -> None:
        tag = self.portal_choice.currentText()
        if tag and self.release_window.confirm_git(
                "Publish", f"The device test of {tag} passed. Publish it. Its tag is made. The portals offer it "
                           "from now on. It becomes GitHub's Latest release.", flow.publish_command(tag)):
            self.release_window.run_git(flow.publish_command(tag))

    def reject(self) -> None:
        """Not OK: the draft stays unpublished, and the Device test step says so in red until the fix is committed
        (owner, 30-10-2026: it only wrote a line below, which looked like nothing)."""
        tag = self.portal_choice.currentText()
        run = self.run()
        if tag and run is not None:
            settings = self.release_window.settings
            if settings is not None:
                kept = str(settings.value(REJECTED_KEY, "") or "").split()
                settings.setValue(REJECTED_KEY, " ".join([*kept, f"{run.url}|{tag}"][-20:]))
            else:
                self.rejected_here.setdefault(run.url, []).append(tag)
        self.output.set_text(f"{tag} stays a draft: no portal sees it. Fix what the device test showed, then do the "
                             "steps again from Commit your changes: the apps already out are skipped and the portal "
                             "is built anew.")
        self.release_window.tabs.setCurrentWidget(self)
        self.show_state()
