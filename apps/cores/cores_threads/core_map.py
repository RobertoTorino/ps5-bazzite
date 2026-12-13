# SPDX-License-Identifier: GPL-3.0-or-later

"""The CPU's cores as the system reports them, large, each cell with its threads and its state in color and in
words: on, off, not tested yet, testing, healthy, fails every time or fails at random."""

from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QGridLayout, QLabel, QSizePolicy, QWidget

# state -> (background, word)
CELLS = {
    "on": ("#2e7d32", "On"),
    "off": ("#303030", "Off"),
    "wait": ("#424242", "Not tested"),
    "now": ("#f9a825", "Testing"),
    "ok": ("#1565c0", "Healthy"),
    "bad": ("#ef6c00", "Fails"),
    "random": ("#ef6c00", "Random"),
}
LEGEND = ("<span style='color:#2e7d32'>■</span> on &nbsp; <span style='color:#757575'>■</span> off or not "
          "tested yet &nbsp; <span style='color:#f9a825'>■</span> testing &nbsp; <span style='color:#1565c0'>■</span> "
          "healthy &nbsp; <span style='color:#ef6c00'>■</span> fails every time or at random")
COLUMNS = 4


def threads_text(threads: list[int]) -> str:
    """"Thread 6", "Threads 6 and 7", "Threads 6, 7 and 8"; "No thread on" for a core that is off."""
    if not threads:
        return "No thread on"
    if len(threads) == 1:
        return f"Thread {threads[0]}"
    return "Threads " + ", ".join(map(str, threads[:-1])) + f" and {threads[-1]}"


class CoreMap(QWidget):
    CELL_HEIGHT = 72

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
        self.grid = QGridLayout(self)
        self.grid.setContentsMargins(0, 0, 0, 0)
        self.grid.setHorizontalSpacing(8)
        self.grid.setVerticalSpacing(8)
        for column in range(COLUMNS):
            self.grid.setColumnStretch(column, 1)
        self.cells: dict[int, QLabel] = {}
        self.states: dict[int, str] = {}

    def set_cores(self, cores: dict[int, list[int]], states: dict[int, str]) -> None:
        """*cores*: the threads of each core, by core ID. *states*: the state of each, a key of CELLS."""
        if list(cores) != list(self.cells):
            for cell in self.cells.values():
                self.grid.removeWidget(cell)
                cell.setParent(None)
                cell.deleteLater()
            self.cells = {}
            for place, core in enumerate(cores):
                cell = QLabel()
                cell.setAlignment(Qt.AlignmentFlag.AlignCenter)
                cell.setMinimumSize(96, self.CELL_HEIGHT)
                cell.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
                self.grid.addWidget(cell, place // COLUMNS, place % COLUMNS)
                self.cells[core] = cell
        self.states = dict(states)
        for core, cell in self.cells.items():
            colour, word = CELLS[states.get(core, "off")]
            cell.setText(f"Core {core}\n{threads_text(cores[core])}\n{word}")
            cell.setStyleSheet(f"background:{colour}; color:white; border-radius:6px; font-size:14px; "
                               "font-weight:700;")
