# SPDX-License-Identifier: GPL-3.0-or-later

"""The one window of Compute Units (owner, 13-12-2026: the unlock is the kernel's own switch, set by GPU CU Unlock
in PS5 Quickfix, so the test and the unlock are gone here and the map stays). It shows how many of the GPU's compute
units run, as the GPU driver reports it, without a password. Which WGP is locked comes from the driver's own lines
while the switch is on. Otherwise Read asks for your password and reads the registers with ps5-compute-units.sh
(session.py). Nothing is written.

The layout: the header (the title, the state beside it, the refresh and info symbols), a row of status boxes, the
Read pill, the map of the WGPs with its legend, one or two short lines, and the Details pill (the script's output)
at the right end."""

from __future__ import annotations

from PyQt6.QtCore import QByteArray, QSettings, QTimer
from PyQt6.QtWidgets import QApplication, QFrame, QHBoxLayout, QLabel, QPlainTextEdit, QScrollArea, QVBoxLayout, QWidget

from ps5_core.widgets import about as about_text

from . import APP_NAME, __version__, units
from .cu_map import LEGEND, CuMap
from .design import ACCENT, BLUE, GREEN, GREY, ORANGE, header_font, muted
from .session import ScriptSession
from .widgets import InfoButton, MetricBox, Pill, RefreshButton, SudoDialog, same_width

TASKBAR = 80                            # the room kept free under the window, for a taskbar
WIDTH = 900                             # as the suite's other apps: it opens this wide, and is never narrower

ABOUT = ("Compute Units shows how many of your GPU's compute units (CUs) run, and which are locked. Two CUs make a "
         "WGP. The count comes from the GPU driver, without a password.<br><br><b>Read</b> reads the GPU's registers "
         "to show which WGP is locked. It asks for your password and writes nothing.<br><br>To turn the locked CUs "
         "on, use <b>GPU CU Unlock</b> in PS5 Quickfix.<br><br>"
         "<a href='https://robertotorino.github.io/ps5-bazzite/apps/compute/'>Compute Units in the wiki</a>")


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

        self.scan: dict[str, str] = {}               # the script's "@@ scan" lines of the read that runs
        self.read_masks: list[int] | None = None     # the masks of the last read in this window
        self.errors: list[str] = []                  # the script's ERROR lines of the last read
        self._wrong_password = False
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
        self.cu_map = CuMap()
        root.addWidget(self.cu_map)
        self.legend = QLabel(LEGEND)
        self.legend.setStyleSheet(f"font-size:12px; color:{muted()};")
        root.addWidget(self.legend)
        bottom = QHBoxLayout()
        bottom.setSpacing(16)
        self.hint = QLabel()
        self.hint.setWordWrap(True)
        self.hint.setStyleSheet(f"font-size:12px; color:{muted()};")
        bottom.addWidget(self.hint, 1)
        self.details_button = Pill("Details", "Show", "Shows or hides what the script prints.", GREY)
        self.details_button.clicked.connect(lambda: self.show_details(self.output.isHidden()))
        bottom.addWidget(self.details_button)
        root.addLayout(bottom)
        self.output = QPlainTextEdit()
        self.output.setReadOnly(True)
        self.output.setMaximumBlockCount(4000)
        self.output.setMinimumHeight(200)
        self.output.setPlaceholderText("What ps5-compute-units.sh prints appears here.")
        self.output.hide()
        root.addWidget(self.output, 1)
        root.addStretch(0)

        self.setMinimumWidth(WIDTH)
        self._restore_geometry()
        self.refresh()

    # ------------------------------------------------------------------ UI
    def _build_header(self) -> QHBoxLayout:
        header = QHBoxLayout()
        right = QVBoxLayout()
        right.setSpacing(6)
        title_row = QHBoxLayout()
        title = QLabel(APP_NAME)                        # the version is in the info symbol (owner, 05-12-2026)
        title.setStyleSheet(header_font() + "font-size:24px; font-weight:800;")
        title_row.addWidget(title)
        self.state = QLabel()
        title_row.addSpacing(6)
        title_row.addWidget(self.state)
        title_row.addStretch(1)
        self.refresh_button = RefreshButton("Reads the GPU driver's count and the switch again")
        self.refresh_button.clicked.connect(self.refresh)
        title_row.addWidget(self.refresh_button)
        self.info = InfoButton(about_text(APP_NAME, __version__, ABOUT), "The version and what Compute Units does")
        title_row.addWidget(self.info)
        right.addLayout(title_row)
        boxes = QHBoxLayout()
        boxes.setSpacing(8)
        self.on_box = MetricBox("CUs on", GREY)
        self.locked_box = MetricBox("CUs locked", GREY)
        self.switch_box = MetricBox("Unlock at boot", GREY)
        self.boxes = [self.on_box, self.locked_box, self.switch_box]
        for box in self.boxes:
            boxes.addWidget(box)
        same_width(self.boxes)
        boxes.addStretch(1)
        right.addLayout(boxes)
        pills = QHBoxLayout()
        pills.setSpacing(8)
        self.read_pill = Pill("Read", "With your password", "Reads the GPU's registers to show which WGP is locked. "
                              "It writes nothing.", ACCENT)
        self.read_pill.clicked.connect(self._read)
        pills.addWidget(self.read_pill)
        pills.addStretch(1)
        right.addLayout(pills)
        header.addLayout(right, 1)
        return header

    def show_details(self, shown: bool) -> None:
        self.output.setVisible(shown)
        self.details_button.caption.setText("Hide" if shown else "Show")
        self._fit()

    def _fit(self) -> None:
        """The window as high as its page, at its width, but never higher than the screen leaves room for."""
        self.body.layout().activate()
        self.resize(self.width(), min(self.body.sizeHint().height() + 2, self._room()))

    def _room(self) -> int:
        """The screen's free height, less room for a taskbar (Wayland doesn't say where it is)."""
        screen = self.screen() or QApplication.primaryScreen()
        return screen.availableGeometry().height() - TASKBAR if screen else 800

    def _restore_geometry(self) -> None:
        geometry = QSettings().value("main_window/geometry")
        if isinstance(geometry, QByteArray):
            self.restoreGeometry(geometry)                  # where it was; its size comes from the page
        self.resize(WIDTH, min(self.height(), self._room()))
        QTimer.singleShot(0, self._fit)

    def closeEvent(self, event) -> None:  # noqa: N802 (Qt override)
        self.session.close()
        QSettings().setValue("main_window/geometry", self.saveGeometry())
        super().closeEvent(event)

    # ---------------------------------------------------------------- state
    def refresh(self) -> None:
        """Reads the driver's count, its lines and the switch again, and shows them."""
        self.units = units.read()
        if self.units.masks is None and self.read_masks is not None and units.masks_fit(self.read_masks, self.units):
            self.units.masks, self.units.source = list(self.read_masks), "read"
        self._render()

    def _set_state(self, text: str, colour: str) -> None:
        self.state.setText(f"<span style='color:{colour};'>●</span> {text}")
        self.state.setStyleSheet(f"font-size:14px; font-weight:700; color:{colour};")

    def _render(self) -> None:
        u = self.units
        layout = u.layout
        if layout.known:
            self.cu_map.set_units(layout.rows, layout.wgps, u.masks)
        self.cu_map.setVisible(layout.known)
        self.legend.setVisible(layout.known)
        if u.active is None:
            self._set_state("The GPU driver's count could not be read", ORANGE)
            for box in (self.on_box, self.locked_box):
                box.set_value("—", "The GPU driver's line is not in this boot's kernel log, or your user can't "
                              "read the log.")
                box.set_colour(GREY)
        else:
            self._set_state(f"{u.active} of {layout.total} CUs", GREEN if not u.locked else BLUE)
            self.on_box.set_value(str(u.active), "The compute units that run, as the GPU driver counts them.")
            self.on_box.set_colour(GREEN)
            self.locked_box.set_value(str(u.locked), "The compute units the GPU has but doesn't run.")
            self.locked_box.set_colour(BLUE if u.locked else GREEN)
        if u.switch is None:
            self.switch_box.set_value("No switch", "This kernel has no switch for the locked CUs "
                                      "(amdgpu.ps5_cu_unlock).")
            self.switch_box.set_colour(GREY)
        else:
            self.switch_box.set_value("On" if u.switch else "Off",
                                      f"The kernel's switch amdgpu.ps5_cu_unlock is {u.mode} in this boot. GPU CU "
                                      "Unlock in PS5 Quickfix sets it for the next boot.")
            self.switch_box.set_colour(GREEN if u.switch else GREY)
        busy = self.session.busy
        self.read_pill.setEnabled(layout.known and not busy and u.source != "log")
        self.read_pill.caption.setText("Reading..." if busy else "Not needed" if u.source == "log"
                                       else "With your password")
        self.hint.setText(self.note or self._hint())

    def _hint(self) -> str:
        """One or two short lines under the map: where the map's values come from."""
        u = self.units
        unlock = "To turn locked CUs on, use GPU CU Unlock in PS5 Quickfix."
        if u.active is None:
            return "The count comes from the GPU driver's line in this boot's kernel log. It is not there."
        if self.session.busy:
            return "Reading the GPU's registers. Nothing is written."
        if u.source == "log":
            return "Read from the GPU driver, without a password. Nothing is changed."
        if u.source == "read":
            return f"The count is the GPU driver's. The map was read from the GPU's registers.<br>{unlock}"
        return ("The count is the GPU driver's, read without a password. Click <b>Read</b> to see which WGP is "
                f"locked.<br>{unlock}")

    # -------------------------------------------------------------- actions
    def _read(self) -> None:
        if self.session.busy:
            return
        self.scan, self.errors, self.note = {}, [], ""
        self._log("$ ps5-compute-units.sh --scan")
        try:
            self.session.start(["--scan"])
        except OSError as exc:
            self.note = f"Could not start ps5-compute-units.sh: {exc}"
        self._render()

    def _log(self, text: str) -> None:
        self.output.appendPlainText(text)

    def _on_line(self, text: str) -> None:
        self._log(text)
        if text.startswith("ERROR:"):
            self.errors.append(text[6:].strip())
        if "Sorry, try again" in text:
            self._wrong_password = True

    def _on_notice(self, words: list[str]) -> None:
        if words[0] == "scan" and len(words) > 1:
            self.scan[words[1]] = " ".join(words[2:])

    def _on_password(self) -> None:
        message = "Incorrect password, try again." if self._wrong_password else ""
        self._wrong_password = False
        entered = SudoDialog.ask(self, message) if message else SudoDialog.ask(self)
        if entered is None:
            self.session.cancel()
        else:
            self.session.send(entered)

    def _on_finished(self, code: int) -> None:
        self._log(f"(exit code {code})")
        if code != 0:
            self.note = ("The read stopped: " + self.errors[-1]) if self.errors else (
                f"The read stopped with exit code {code}. Details says why.")
            self.refresh()
            return
        try:
            masks = units.scan_masks(self.scan.get("live", ""))
        except ValueError:
            masks = []
        self.units = units.read()
        if masks and units.masks_fit(masks, self.units):
            self.read_masks = masks
        else:
            self.read_masks = None
            self.note = ("The registers don't match the GPU driver's count, so the map is not shown. Details has "
                         "the values.")
        self.refresh()
