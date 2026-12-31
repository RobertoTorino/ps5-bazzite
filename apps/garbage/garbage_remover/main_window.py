# SPDX-License-Identifier: GPL-3.0-or-later
"""The window, full screen on core's FullWindow as PS5 Game Loader: every place that holds garbage, with its size and
the command that empties it, each row checked to go. Uncheck what you keep, then Delete empties the checked places after
a question."""

from __future__ import annotations

from pathlib import Path

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QFrame, QScrollArea, QVBoxLayout, QWidget

from ps5_core.full import cards, design, glyphs, popups
from ps5_core.full.view import CheckRow, InfoSymbol, SymbolButton
from ps5_core.full.window import FullWindow
from ps5_core.updates import UpdateChecker
from ps5_core.widgets import about

from . import APP_NAME, INFO, __version__
from .garbage import NOTIFY_FROM, Garbage, find, remove, size_text

WIKI = "https://robertotorino.github.io/ps5-bazzite/apps/garbage/"
ABOUT = ("PS5 Garbage Remover finds the files on this machine that nobody needs again. They are crash dumps, "
         "Steam's crash reports, the Trash and caches that fill up. It shows each place with its size and the "
         "command that empties it. Uncheck what you want to keep. <b>Delete</b> asks first, then empties the "
         "checked places. Crash dumps belong to the system, so deleting them asks for your password. An hourly "
         "check sends a notification when there is 1 GB of garbage or more. "
         f"<a href='{WIKI}'>Wiki</a>")
HINT = "Uncheck a place to keep it. Delete asks first."


def home_text(path: Path) -> str:
    """A path with the home folder written as ~."""
    home = str(Path.home())
    text = str(path)
    return "~" + text[len(home):] if text == home or text.startswith(home + "/") else text


class MainWindow(FullWindow):
    FULL_WIDTH = 1900                           # a row's four texts

    def __init__(self, finder=find, remover=remove) -> None:
        """*finder* and *remover*: garbage.find and garbage.remove, or a test's own."""
        super().__init__(INFO, WIKI, batteries=False)
        self.finder, self.remover = finder, remover
        self.found: list[Garbage] = []
        self.rows: list[CheckRow] = []
        self.worker = UpdateChecker(self)               # one job at a time off the window's thread
        self.worker.finished.connect(self._job_done)
        self._build()
        self.start_looking()
        self.tick()
        self.refresh()
        self.resize(1280, 800)

    def _build(self) -> None:
        self.delete_button = SymbolButton(glyphs.delete, "Delete: empty the checked places. It asks first")
        self.refresh_button = SymbolButton(glyphs.refresh, "Refresh: look for garbage again")
        self.info_button = InfoSymbol(about(APP_NAME, __version__, ABOUT))
        self.close_button.setToolTip("Close")
        self.delete_button.clicked.connect(lambda _checked=False: self.on_delete())
        self.refresh_button.clicked.connect(lambda _checked=False: self.refresh())
        self.total_card, self.checked_card, self.places_card = self.facts = [
            cards.FactCard(name) for name in ("Can be removed", "Checked", "Places")]
        self.fact_row = cards.in_a_row(self.facts)
        page = QWidget()
        self.list = QVBoxLayout(page)
        self.list.setContentsMargins(0, 0, 0, 0)
        self.list.addStretch(1)
        self.area = QScrollArea()
        self.area.setFrameShape(QFrame.Shape.NoFrame)
        self.area.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.area.setWidgetResizable(True)
        self.area.setWidget(page)
        self.contents = QWidget()
        self.whole_page = QVBoxLayout(self.contents)
        self.whole_page.setContentsMargins(0, 0, 0, 0)
        self.whole_page.addLayout(self.fact_row)
        self.whole_page.addWidget(self.area, 1)
        self.build([self.delete_button, self.refresh_button, self.info_button], self.contents)

    def first(self) -> QWidget:
        return self.rows[0] if self.rows else self.info_button

    def rescale(self, px) -> None:
        self.contents.setStyleSheet(cards.style(px))
        for part in (*self.facts, self.fact_row, self.whole_page):
            part.rescale(px) if isinstance(part, cards.FactCard) else part.setSpacing(px(design.CARD_GAP))
        self.list.setSpacing(px(design.CHECK_GAP))
        for row in self.rows:
            row.set_scale(self.scale)

    # --- looking ---------------------------------------------------------------------------------------------
    def refresh(self) -> None:
        if self.worker.start(lambda: ("found", self.finder())):
            self._busy("Looking")

    def _job_done(self, result: tuple[str, object]) -> None:
        kind, value = result
        if kind == "found":
            self._show(value)
            return
        self.say("Deleted." if not value else "Some places were not emptied:\n" + "\n".join(value))
        self.refresh()

    def _show(self, found: list[Garbage]) -> None:
        self.found = found
        for row in self.rows:
            self.list.removeWidget(row)
            row.hide()
            row.deleteLater()
        self.rows = []
        for number, place in enumerate(found):
            row = CheckRow(place.what, home_text(place.where), place.command_text.replace(str(Path.home()), "~"),
                           size_text(place.size))
            row.setToolTip(f"{place.why}\n{place.files} files. Removed with:\n{row.texts[2]}" +
                           ("\nIt asks for your password." if place.root else ""))
            row.set_scale(self.scale or 1.0)
            row.moved.connect(self.moved)
            row.toggled.connect(lambda _on: self._show_checked())
            self.list.insertWidget(number, row)
            row.show()                                  # now, or it cannot take the focus below
            self.rows.append(row)
        total = sum(place.size for place in found)
        self.total_card.set_value(size_text(total) if found else "Nothing",
                                  "good" if not found else "warn" if total >= NOTIFY_FROM else "value")
        self.hint = HINT if found else "No place holds 1 MB of garbage or more."
        self.show_message()
        self.refresh_button.setEnabled(True)
        self._show_checked()
        self.first().setFocus()

    def chosen(self) -> list[Garbage]:
        return [place for place, row in zip(self.found, self.rows) if row.isChecked()]

    def _show_checked(self) -> None:
        chosen = self.chosen()
        self.checked_card.set_value(size_text(sum(place.size for place in chosen)) if chosen else "None")
        self.places_card.set_value(f"{len(chosen)} of {len(self.found)}")
        self.delete_button.setEnabled(bool(chosen) and not self.worker.running)

    # --- deleting --------------------------------------------------------------------------------------------
    def on_delete(self) -> None:
        chosen = self.chosen()
        if not chosen or self.worker.running:
            return
        lines = [f"{place.what}: {size_text(place.size)} in {home_text(place.where)}" for place in chosen]
        if any(place.root for place in chosen):
            lines.append("You'll be asked for your password.")
        if not popups.confirm(self, "Delete the checked garbage?", "\n".join(lines), "Delete"):
            return
        remover = self.remover
        if self.worker.start(lambda: ("removed", remover(chosen))):
            self.say("")
            self._busy("Deleting")

    # --- the window ------------------------------------------------------------------------------------------
    def _busy(self, doing: str) -> None:
        self.total_card.set_value(doing)
        self.refresh_button.setEnabled(False)
        self.delete_button.setEnabled(False)
        for row in self.rows:                           # what is being deleted is not chosen anew
            row.setEnabled(False)

    def closeEvent(self, event) -> None:  # noqa: N802 (Qt override)
        self.worker.stop()
        super().closeEvent(event)
