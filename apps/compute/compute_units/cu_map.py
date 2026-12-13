# SPDX-License-Identifier: GPL-3.0-or-later

"""The GPU's shader arrays as rows of WGPs, large, each cell with its state in color and in words: on, locked or not
read yet. At the right end of each row, the Mask column shows the row's mask (owner, 23-11-2026: see the values, not
only the cells): the hex value of the WGPs that are on, and the same bits under it, the highest WGP first, so
0x1f,0x0f,0x1f,0x0f reads off the map."""

from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QGridLayout, QLabel, QSizePolicy, QWidget

from .design import header_font, muted

# state -> (background, word)
CELLS = {
    "on": ("#2e7d32", "On"),
    "locked": ("#424242", "Locked"),
    "unknown": ("#303030", "Not read"),
}
LEGEND = ("<span style='color:#2e7d32'>■</span> on &nbsp; <span style='color:#757575'>■</span> locked or not read "
          "yet &nbsp; one WGP is 2 CUs")


class CuMap(QWidget):
    CELL_HEIGHT = 40

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
        self.grid = QGridLayout(self)
        self.grid.setContentsMargins(0, 0, 0, 0)
        self.grid.setHorizontalSpacing(8)
        self.grid.setVerticalSpacing(8)
        self.shape: tuple[tuple[str, ...], int] = ((), 0)
        self.cells: list[list[QLabel]] = []
        self.masks: list[QLabel] = []
        self.states: list[list[str]] = []

    def _build(self, rows: list[str], wgps: int) -> None:
        while self.grid.count():
            widget = self.grid.takeAt(0).widget()
            if widget is not None:
                widget.setParent(None)
                widget.deleteLater()
        self.cells, self.masks = [], []
        for r, row in enumerate(rows):
            name = QLabel(row)
            name.setStyleSheet(header_font() + "font-size:15px; font-weight:700;")
            self.grid.addWidget(name, r, 0)
            cells = []
            for b in range(wgps):
                cell = QLabel()
                cell.setAlignment(Qt.AlignmentFlag.AlignCenter)
                cell.setMinimumSize(110, self.CELL_HEIGHT)
                cell.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
                self.grid.addWidget(cell, r, b + 1)
                cells.append(cell)
            self.cells.append(cells)
            label = QLabel()
            label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            label.setMinimumWidth(90)
            self.grid.addWidget(label, r, wgps + 1)
            self.masks.append(label)
        for b in range(wgps):
            self.grid.setColumnStretch(b + 1, 1)
        self.shape = (tuple(rows), wgps)

    def set_units(self, rows: list[str], wgps: int, masks: list[int] | None) -> None:
        """*rows*: the shader arrays' names. *masks*: per row the WGPs that are on, or None while they are not read."""
        if self.shape != (tuple(rows), wgps):
            self._build(rows, wgps)
        self.states = []
        for r, row in enumerate(rows):
            if masks is None:
                states = ["unknown"] * wgps
            else:
                states = ["on" if masks[r] >> b & 1 else "locked" for b in range(wgps)]
            self.states.append(states)
            for b, state in enumerate(states):
                colour, word = CELLS[state]
                cell = self.cells[r][b]
                cell.setText(f"WGP{b}\n{word}")
                cell.setStyleSheet(f"background:{colour}; color:white; border-radius:6px; font-size:13px; "
                                   "font-weight:700;")
            if masks is None:
                self.masks[r].setText("<span style='font-size:17px; font-weight:800;'>—</span>")
                self.masks[r].setToolTip("Not read yet.")
                continue
            value = masks[r]
            bits = "".join("1" if value >> b & 1 else "0" for b in range(wgps - 1, -1, -1))
            self.masks[r].setText(f"<span style='font-size:17px; font-weight:800;'>0x{value:02x}</span><br><span "
                                  f"style='color:{muted()}; font-size:12px; font-family:monospace;'>{bits}</span>")
            self.masks[r].setToolTip(f"{row}: 0x{value:02x}, the green WGPs of this row. The bits read WGP{wgps - 1} "
                                     "first, WGP0 last.")
