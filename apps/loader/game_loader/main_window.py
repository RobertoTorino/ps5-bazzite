# SPDX-License-Identifier: GPL-3.0-or-later
"""The window, full screen and in the portal's look (owner, 19-12-2026), on core's FullWindow: the big symbols and the
games in wide boxes. Only a game that was just started is still watched while another window has the focus."""

from __future__ import annotations

import json
import os
import time
from pathlib import Path

from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import QFileDialog, QFrame, QGridLayout, QInputDialog, QScrollArea, QWidget

from ps5_core import window_title
from ps5_core.full import design, glyphs, popups
from ps5_core.full.view import GameBox, InfoSymbol, SymbolButton
from ps5_core.full.window import EVERY, FullWindow
from ps5_core.platform import xdg_open
from ps5_core.widgets import about

from . import APP_NAME, INFO, LOGO_PATH, __version__, check, games, memory, run

WIKI = "https://robertotorino.github.io/ps5-bazzite/apps/loader/"
ABOUT = ("Starts a Windows game with umu-run, which runs Proton without Steam. The list has the GOG games Heroic "
         "installed and the programs you add.<br>A game from Heroic keeps its saves and settings. Heroic's cloud saves "
         "are not synced.<br>A game that needs Steam does not start here.<br>You can close this window while you play."
         f'<br><a href="{WIKI}">The wiki</a> has the details.')
LEGEND = "A / Enter  Play or pause    Y  Stop    PS + Options  Pause in the game    ☰  Settings    B / Esc  Close"
LOST = "What it did not save is lost."
GAMES_KEY = "games"                     # the added games: a JSON list of titles and programs
CLOSING = 15                            # seconds a program gets to close before the game starts anyway
STEP = 300                              # ms between two looks at what closes
SHORT = 60                              # seconds: a game that ended sooner may not have started well


class MainWindow(FullWindow):
    def __init__(self, home: Path | None = None, proc: Path = Path("/proc")) -> None:
        super().__init__(INFO, WIKI, LEGEND)
        self.home, self.proc = home or Path.home(), proc
        self.games: list[games.Game] = []
        self.boxes: list[GameBox] = []
        self.selected = ""                                          # the chosen game's key
        self.runs: dict[str, list[int]] = {}
        self.held = ""                                              # the paused game's key
        self.started: tuple[games.Game, float] | None = None        # the game this window started, and when
        self.preparing = False                                      # programs close before a game
        self.columns = 0
        self._build()
        self.start_looking()
        self.refresh()
        self.resize(1280, 800)

    def _build(self) -> None:
        self.play_button = SymbolButton(glyphs.play, "Play: start the chosen game")
        self.pause_button = SymbolButton(glyphs.pause, "Pause: hold the chosen game, or let it go on")
        self.stop_button = SymbolButton(glyphs.stop, "Stop: end the chosen game, without saving")
        self.add_button = SymbolButton(glyphs.add, "Add: a game that is not in the list")
        self.remove_button = SymbolButton(glyphs.remove, "Remove: take an added game off the list, its files stay")
        self.refresh_button = SymbolButton(glyphs.refresh, "Refresh: read the games again")
        self.info_button = InfoSymbol(about(APP_NAME, __version__, ABOUT))
        self.log_button = SymbolButton(glyphs.log, "Log: what the last games printed")
        self.exit_button = SymbolButton(glyphs.leave, "Exit: end the game that runs, without saving, and close")
        row = [self.play_button, self.pause_button, self.stop_button, self.add_button, self.remove_button,
               self.refresh_button, self.info_button, self.log_button, self.exit_button]
        for button, action in ((self.play_button, self.start_game), (self.pause_button, self.pause_game),
                               (self.stop_button, self.stop_game), (self.add_button, self.add_game),
                               (self.remove_button, self.remove_game), (self.refresh_button, self.refresh),
                               (self.log_button, self.open_log), (self.exit_button, self.exit)):
            button.clicked.connect(lambda _checked=False, action=action: action())
        self.page = QWidget()
        self.grid = QGridLayout(self.page)
        self.grid.setContentsMargins(0, 0, 0, 0)
        self.grid.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
        self.scroll = QScrollArea()
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll.setWidgetResizable(True)
        self.scroll.setWidget(self.page)
        self.build(row, self.scroll)

    # --- The window -------------------------------------------------------------------------------------------

    def first(self) -> QWidget:
        return self.boxes[0] if self.boxes else self.add_button

    def set_scale(self, scale: float) -> None:
        super().set_scale(scale)
        self.place_boxes()

    def rescale(self, px) -> None:
        self.grid.setSpacing(px(design.GAP))
        for box in self.boxes:
            box.set_scale(self.scale)

    def place_boxes(self, again: bool = False) -> None:
        """The boxes in as many columns as fit."""
        gap = self.grid.spacing()
        room = self.width() - 2 * round(design.MARGIN * self.scale) + gap
        columns = max(1, room // (round(design.BOX.w * self.scale) + gap))
        if again or columns != self.columns:
            self.columns = columns
            for number, box in enumerate(self.boxes):
                self.grid.addWidget(box, number // columns, number % columns)

    def pad_button(self, name: str) -> None:
        super().pad_button(name)
        if name == "y":
            self.stop_button.click()                # does nothing while the symbol is off

    # --- The games --------------------------------------------------------------------------------------------

    def entries(self) -> list[dict]:
        try:
            found = json.loads(self.settings.value(GAMES_KEY, "[]"))
        except (TypeError, ValueError):
            return []
        return [entry for entry in found if isinstance(entry, dict)] if isinstance(found, list) else []

    def keep(self, entries: list[dict]) -> None:
        self.settings.setValue(GAMES_KEY, json.dumps(entries))
        self.settings.sync()

    def game(self) -> games.Game | None:
        """The chosen game."""
        return next((game for game in self.games if game.key == self.selected), None)

    def select(self, key: str) -> None:
        self.selected = key
        for game, box in zip(self.games, self.boxes):
            box.set_selected(game.key == key)
        self.show_buttons()

    def refresh(self) -> None:
        """Reads the games again."""
        self.games = games.find(self.home, self.entries())
        for box in self.boxes:
            self.grid.removeWidget(box)
            box.hide()
            box.deleteLater()
        self.boxes = []
        for game in self.games:
            box = GameBox(game.title, game.source, QIcon(str(game.icon or LOGO_PATH)), direct=True)
            box.set_scale(self.scale or 1.0)
            box.moved.connect(self.moved)
            box.focused.connect(lambda key=game.key: self.select(key))
            box.play.connect(lambda key=game.key: self.play(key))
            box.right_clicked.connect(lambda key=game.key: self.right_click(key))
            self.boxes.append(box)
        self.place_boxes(again=True)
        self.select(self.selected if self.game() else self.games[0].key if self.games else "")
        if not run.available():
            self.say("umu-run is missing. It is part of Bazzite.")
        else:
            self.say("" if self.games else "No games yet. Install a GOG game in Heroic, or choose Add.")
        self.looks = 0                              # the batteries again too
        self.tick()

    # --- What the games do ------------------------------------------------------------------------------------

    def watching(self) -> bool:
        return bool(self.started)

    def look(self) -> None:
        """What runs now."""
        self.runs = run.running(self.games, self.proc)
        self.held = next((key for key, pids in self.runs.items() if run.paused(pids, self.proc)), "")
        for game, box in zip(self.games, self.boxes):
            running = game.key in self.runs
            proton = game.proton.name if game.proton else "umu-run's own Proton"
            box.set_state("Paused" if game.key == self.held else "Running" if running else game.problem or proton, running)
        if self.started and self.started[0].key not in self.runs:
            game, seconds = self.started[0], round(time.monotonic() - self.started[1])
            if seconds * 1000 >= EVERY:             # its first process can take a moment
                self.started = None
                self.say(f"{game.title} ended after {seconds} seconds. Choose Log to see why." if seconds < SHORT else "")
                self.come_back()
        self.hint = memory.text([] if self.runs else memory.programs())
        self.show_message()
        self.show_buttons()

    def show_buttons(self) -> None:
        game = self.game()
        held = bool(game and game.key == self.held)
        self.play_button.setEnabled(held or bool(
            game and not game.problem and not self.runs and not self.preparing and run.available()))
        self.pause_button.setEnabled(bool(game and game.key in self.runs))
        self.pause_button.set_lit(held)
        self.stop_button.setEnabled(bool(game and game.key in self.runs))
        self.remove_button.setEnabled(bool(game and game.source == "Added" and game.key not in self.runs))
        self.log_button.setEnabled(run.log_file().is_file())

    # --- The symbols ------------------------------------------------------------------------------------------

    def play(self, key: str) -> None:
        """A click on a game, or A: it starts, is held, or goes on."""
        self.select(key)
        game = self.game()
        if key in self.runs:
            self.pause_game()
        elif self.runs:
            self.say("Another game runs. Stop it first.")
        elif game and game.problem:
            self.say(f"{game.title} does not start. {game.problem}.")
        else:
            self.start_game()

    def right_click(self, key: str) -> None:
        self.select(key)
        self.stop_game()

    def start_game(self) -> None:
        game = self.game()
        if not self.play_button.isEnabled() or not game:
            return
        if game.key == self.held:
            self.pause_game()
            return
        programs = check.found()
        if not check.worth_asking(programs):
            self.launch(game)
            return
        dialog = check.CheckDialog(game.title, programs, self.settings, self)
        answer = popups.ask(dialog)
        if answer == check.PLAY:
            self.launch(game)
        elif answer == check.CLOSE:
            self.prepare(game, dialog.chosen())

    def prepare(self, game: games.Game, chosen: list[memory.Program]) -> None:
        """Closes what was *chosen*, then starts the game."""
        self.preparing = True
        self.show_buttons()
        programs = [program for program in chosen if program.units]
        recorder = len(programs) < len(chosen)
        if programs:
            check.close(programs)
            self.say(f"Closing {', '.join(program.name for program in programs)}.")
        self._closing(game, programs, recorder, time.monotonic() + CLOSING)

    def _closing(self, game: games.Game, programs: list[memory.Program], recorder: bool, until: float) -> None:
        if self.closed:
            return
        if check.still_open(programs) and time.monotonic() < until:
            QTimer.singleShot(STEP, lambda: self._closing(game, programs, recorder, until))
        elif recorder:
            self._stop_recorder(game)
        else:
            self.launch(game)

    def _stop_recorder(self, game: games.Game) -> None:
        try:
            lock = check.take_lock()
            helper = check.stop_recorder()
        except OSError as error:
            self._not_started(f"{check.RECORDER_NAME} did not stop: {error.strerror}.")
            return
        self.say(f"Give your password to stop {check.RECORDER_NAME} for the game.")
        self._recorder_stops(game, lock, helper)

    def _recorder_stops(self, game: games.Game, lock: int, helper) -> None:
        if self.closed:
            os.close(lock)                          # the helper starts the recorder again
        elif not check.recorder_runs():
            self.launch(game, lock)
            os.close(lock)                          # session.py has its own by now
        elif helper.poll() is not None:
            os.close(lock)
            self._not_started(f"{check.RECORDER_NAME} still runs, so {game.title} did not start.")
        else:
            QTimer.singleShot(STEP, lambda: self._recorder_stops(game, lock, helper))

    def _not_started(self, why: str) -> None:
        self.preparing = False
        self.say(why)
        self.show_buttons()

    def launch(self, game: games.Game, lock: int | None = None) -> None:
        self.preparing = False
        try:
            run.start(game, lock)
        except OSError as error:
            self.say(f"{game.title} did not start: {error.strerror}.")
            self.show_buttons()
            return
        self.started = (game, time.monotonic())
        self.play_button.setEnabled(False)          # until the next look finds it
        self.say(f"{game.title} is starting. This can take a minute.")
        self.step_aside()

    def pause_game(self) -> None:
        """Holds the chosen game, or lets a held one go on, with the window out of its way again."""
        game = self.game()
        if not game or game.key not in self.runs:
            return
        hold = game.key != self.held
        run.pause(self.runs[game.key], hold, self.proc)
        self.say(f"{game.title} is paused." if hold else "")
        self.look()
        if not hold:
            self.step_aside()

    def stop_game(self) -> None:
        game = self.game()
        if game and game.key in self.runs and popups.confirm(self, f"Stop {game.title}?", LOST, "Stop"):
            self.started = None
            run.stop(run.running([game], self.proc).get(game.key, []), self.proc)       # read again: it was a while
            self.say(f"{game.title} was ended.")
            QTimer.singleShot(EVERY // 2, self.look)

    def exit(self) -> None:
        """Ends what runs, read again at this moment, and closes. Close leaves a game running."""
        runs = run.running(self.games, self.proc)
        titles = " and ".join(game.title for game in self.games if game.key in runs)
        if titles and not popups.confirm(self, f"Stop {titles} and close?", LOST, "Stop"):
            return
        for pids in run.running(self.games, self.proc).values():
            run.stop(pids, self.proc)
        self.close()

    def add_game(self) -> None:
        program, _filter = QFileDialog.getOpenFileName(self, window_title("Add a game"), str(self.home),
                                                       "Windows programs (*.exe *.EXE)")
        if not program:
            return
        entries = self.entries()
        if any(entry.get("program") == program for entry in entries):
            self.say("This game is in the list already.")
            return
        dialog = QInputDialog(self)
        dialog.setWindowTitle("Add a game")
        dialog.setLabelText("The game's name")
        dialog.setTextValue(Path(program).stem)
        chosen, title = popups.ask(dialog), dialog.textValue().strip()
        if not chosen or not title:
            return
        if any(game.title.lower() == title.lower() for game in self.games):
            self.say("Another game has this name. Choose another one.")     # its name is its prefix's folder too
            return
        self.keep([*entries, {"title": title, "program": program}])
        self.refresh()
        self.select(f"added:{program}")

    def remove_game(self) -> None:
        game = self.game()
        if game and self.remove_button.isEnabled():
            self.keep([entry for entry in self.entries() if entry.get("program") != str(game.program)])
            self.refresh()

    def open_log(self) -> None:
        if not xdg_open(run.log_file()):
            self.say("The log did not open: xdg-open is missing.")
