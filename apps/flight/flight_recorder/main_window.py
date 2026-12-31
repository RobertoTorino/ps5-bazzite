# SPDX-License-Identifier: GPL-3.0-or-later
"""The window, full screen on core's FullWindow as PS5 Game Loader: whether the recorder runs, since when and how much
it holds, and each value now, its lowest and its highest in the last minutes or around a time you choose."""

from __future__ import annotations

import datetime
from pathlib import Path

from PyQt6.QtWidgets import QHBoxLayout, QLabel, QVBoxLayout, QWidget

from ps5_core.full import cards, design, glyphs, popups
from ps5_core.full.view import InfoSymbol, SymbolButton
from ps5_core.full.window import FullWindow
from ps5_core.platform import private, xdg_open
from ps5_core.updates import UpdateChecker
from ps5_core.widgets import about

from . import APP_NAME, INFO, __version__, reader, service
from .recorder import KEEP_DAYS, OUT
from .time_dialog import NOW, TimeDialog

WIKI = "https://robertotorino.github.io/ps5-bazzite/apps/flight/"
ABOUT = ("PS5 Flight Recorder writes down what the board does, one line per second. Each line holds the load, the "
         "temperatures, the GPU clock, the fan, the memory and the busiest program. A system "
         "service does the recording, so it also runs before you log in. A line is on the disk within 2 seconds, so a "
         f"freeze keeps the last moments. The newest {KEEP_DAYS} days are kept.<br><br>"
         "After a crash, choose its time with the clock symbol. The cards then show the minutes around it. "
         f"<a href='{WIKI}'>Wiki</a>")
COLUMNS = ("Now", "Lowest", "Highest")
# Each card with its values: the recorder's name of one, and what the card calls it
GROUPS = (("CPU", {"cpu_load": "Load", "cpu_temp": "Temperature", "soc_temp": "SoC", "threads": "Threads online"}),
          ("GPU", {"gpu_load": "Load", "gpu_temp": "Temperature", "gpu_mhz": "Clock", "gpu_limit": "Limit"}),
          ("Board", {"board_temp": "Temperature", "fan_duty": "Fan", "ram_used": "Memory", "swap_used_kb": "Swap",
                     "mem_pressure": "Pressure"}))
BUSIEST = 5                                     # programs
OLDER = "The installed recorder is from another version. Stop it, then Start installs this one."


class MainWindow(FullWindow):
    FULL_WIDTH = 1900                           # the three cards side by side

    def __init__(self, out: Path = OUT, state=service.state, run=service.run) -> None:
        """*out*: the folder with the recordings; *state* and *run*: service.state and service.run, or a test's."""
        super().__init__(INFO, WIKI, batteries=False)
        self.out, self.read_state, self.run_action = out, state, run
        self.now = service.State()
        self.days: list[str] = []
        self.chosen: tuple[str, tuple[int, int]] | None = None      # the day and the time to show; None: the last minutes
        self.worker = UpdateChecker(self)               # one root action at a time off the window's thread
        self.worker.finished.connect(self._action_done)
        self._build()
        self.start_looking()
        self.tick()
        self.resize(1280, 800)

    def _build(self) -> None:
        self.run_button = SymbolButton(glyphs.play, "Start")                    # its symbol and tooltip: _show_state()
        self.boot_button = SymbolButton(glyphs.power, "At boot")
        self.time_button = SymbolButton(glyphs.clock, "Time: show the minutes around a crash")
        self.folder_button = SymbolButton(glyphs.folder, "Folder: open the folder with the recordings")
        self.refresh_button = SymbolButton(glyphs.refresh, "Refresh: read the recording again")
        self.info_button = InfoSymbol(about(APP_NAME, __version__, ABOUT))
        self.close_button.setToolTip("Close: the recorder goes on")
        for button, action in ((self.run_button, self.on_run), (self.boot_button, self.on_boot),
                               (self.time_button, self.choose_time), (self.folder_button, self.open_folder),
                               (self.refresh_button, self.refresh)):
            button.clicked.connect(lambda _checked=False, action=action: action())
        self.state_card, self.since_card, self.today_card, self.days_card, self.shown_card = self.facts = [
            cards.FactCard(name) for name in ("Recorder", "Since", "Today's file", "Days kept", "Minutes shown")]
        self.tables = [cards.TableCard(title, COLUMNS, tuple(names.values())) for title, names in GROUPS]
        self.busiest_card, self.busiest = cards.Card(), QLabel()
        self.busiest.setProperty("part", "")
        self.busiest_row = QHBoxLayout(self.busiest_card)
        self.busiest_row.addWidget(cards.label("Busiest programs", "group"))
        self.busiest_row.addWidget(self.busiest, 1)
        self.contents = QWidget()
        self.whole_page = QVBoxLayout(self.contents)
        self.whole_page.setContentsMargins(0, 0, 0, 0)
        self.rows = cards.in_a_row(self.facts), cards.in_a_row(self.tables)
        self.whole_page.addLayout(self.rows[0])
        self.whole_page.addLayout(self.rows[1], 1)
        self.whole_page.addWidget(self.busiest_card)
        self.build([self.run_button, self.boot_button, self.time_button, self.folder_button, self.refresh_button,
                    self.info_button], self.contents)

    def first(self) -> QWidget:
        return self.run_button

    def rescale(self, px) -> None:
        self.contents.setStyleSheet(cards.style(px))
        for card in (*self.facts, *self.tables):
            card.rescale(px)
        for row in (*self.rows, self.whole_page):
            row.setSpacing(px(design.CARD_GAP))
        self.busiest_row.setContentsMargins(px(24), px(14), px(24), px(14))
        self.busiest_row.setSpacing(px(28))

    # --- reading ---------------------------------------------------------------------------------------------
    def look(self) -> None:
        """The last minutes move on while the window has the focus, at every other look."""
        if self.looks % 2 and not self.worker.running and self.chosen is None:
            self.refresh()

    def refresh(self) -> None:
        self.now, self.days = self.read_state(), reader.days(self.out)
        if self.chosen and self.chosen[0] not in self.days:
            self.chosen = None
        self._show_state()
        self.show_minutes()

    def _show_state(self) -> None:
        now, busy = self.now, self.worker.running
        if not now.installed:
            self.state_card.set_value("Not installed")
        elif now.running:
            self.state_card.set_value("Recording", "good")
        else:
            self.state_card.set_value("Stopped", "warn")
        self.since_card.set_value(now.since or "—")
        today = self.out / f"{datetime.date.today():%Y-%m-%d}.csv"
        self.today_card.set_value(reader.size_text(today.stat().st_size) if today.is_file() else "None")
        self.days_card.set_value(f"{len(self.days)} of {KEEP_DAYS}")
        if not now.installed:
            text = "Install: the recorder becomes a system service and starts. It asks for your password"
        elif now.running:
            text = "Stop: end the recording. It asks for your password"
        else:
            text = "Start: begin the recording. It asks for your password"
        if self.run_button.toolTip() != text:
            self.run_button.set_glyph(glyphs.stop if now.running else glyphs.play)
            self.run_button.set_scale(self.scale or 1.0)
            self.run_button.setToolTip(text)
            self.run_button.setAccessibleName(text.partition(":")[0])
            self.run_button.update()
        self.boot_button.set_lit(now.at_boot)
        self.boot_button.setToolTip("At boot: on, the recorder starts with the board" if now.at_boot
                                    else "At boot: off, the recorder does not start with the board")
        self.run_button.setEnabled(not busy)
        self.boot_button.setEnabled(now.installed and not busy)
        self.time_button.setEnabled(bool(self.days))
        older = now.installed and not now.current
        if older and not self.said or not older and self.said == OLDER:
            self.say(OLDER if older else "")

    def show_minutes(self) -> None:
        day, at = self.chosen or (self.days[0] if self.days else "", None)
        window = reader.around(day, at, self.out)
        found = {column: stat for (column, *_rest), stat in zip(reader.VALUES, window.stats)}
        for table, (_title, names) in zip(self.tables, GROUPS):
            table.heads[0].setText("Now" if at is None else "Last")
            for row, column in enumerate(names):
                stat = found[column]
                table.set_row(row, (stat.text(stat.last), stat.text(stat.low), stat.text(stat.high)))
        self.shown_card.set_value(f"{window.start[:5]} to {window.end[:5]}" if window.lines else "None")
        if not window.lines:
            self.busiest.setText("No lines were recorded in these minutes.")
            return
        top = "     ".join(f"{name}  {seconds} s" for name, seconds in window.busiest[:BUSIEST])
        boots = "" if window.boots <= 1 else f"     The board restarted {window.boots - 1} time(s) in them."
        self.busiest.setText(top + boots)

    def choose_time(self) -> None:
        time = datetime.datetime.now()
        day, at = self.chosen or (self.days[0], (time.hour, time.minute))
        dialog = TimeDialog(self.days, day, at, self)
        answer = popups.ask(dialog)
        if answer == NOW:
            self.chosen = None
        elif answer == TimeDialog.DialogCode.Accepted:
            self.chosen = dialog.chosen()
        else:
            return
        self.refresh()

    def open_folder(self) -> None:
        if not xdg_open(self.out):
            self.say(f"The folder {private(self.out)} did not open.")

    # --- the service -----------------------------------------------------------------------------------------
    def _start(self, action: str, doing: str) -> None:
        run = self.run_action
        if self.worker.start(lambda: (action, run(action))):
            self.say("")
            self.state_card.set_value(doing)
            self.run_button.setEnabled(False)
            self.boot_button.setEnabled(False)

    def on_run(self) -> None:
        if self.worker.running:
            return
        if not self.now.installed:
            if popups.confirm(self, "Install the flight recorder?",
                              "It becomes a system service that starts with the board.\n"
                              f"It writes one line per second to {self.out}.\n"
                              f"The newest {KEEP_DAYS} days are kept, about 13 MB a day.\n"
                              "You'll be asked for your password.", "Install"):
                self._start("install", "Installing")
        elif self.now.running:
            self._start("stop", "Stopping")
        else:
            self._start("install" if not self.now.current else "start", "Starting")

    def on_boot(self) -> None:
        if not self.worker.running and self.now.installed:
            self._start("boot-off" if self.now.at_boot else "boot-on", "Changing")

    def _action_done(self, result: tuple[str, str]) -> None:
        _action, problem = result
        self.refresh()
        self.say(problem or (OLDER if self.now.installed and not self.now.current else ""))
        if self.active and self.focusWidget() is None:
            self.first().setFocus()

    def closeEvent(self, event) -> None:  # noqa: N802 (Qt override)
        self.timer.stop()
        self.worker.stop()
        super().closeEvent(event)
