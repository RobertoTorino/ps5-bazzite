# SPDX-License-Identifier: GPL-3.0-or-later
"""The dashboard's window, in the portal's Big Picture design (bigview.py): two tabs, Development (the development
apps of the checkout, then the suite's tours and icons) and Test local apps (the suite's portal and apps from the
checkout, and its wiki), and what happened below. A click on an app's tile starts it with its run.sh,
in its own session, and says where its log is; a click on a tool's tile opens its dialog on the checkout. A tile is
greyed out where it does not run here: an app without its run.sh, the tours without their scripts, the icons without
icons/categories.toml. Test local apps came from Nexus Release Tool's Test on this board (owner, 04-11-2026: the
release tool is the release, the dashboard the place for working on the suite)."""

from __future__ import annotations

import os
import socket
import subprocess
from pathlib import Path

from PyQt6.QtCore import QEvent, Qt, QTimer, QUrl
from PyQt6.QtGui import QDesktopServices, QPixmap
from PyQt6.QtNetwork import QLocalSocket
from PyQt6.QtWidgets import (QAbstractButton, QCheckBox, QFrame, QGridLayout, QHBoxLayout, QLabel, QMainWindow,
                             QMessageBox, QScrollArea, QTabWidget, QVBoxLayout, QWidget)

from ps5_core.exit_keys import ExitKeys
from ps5_core.instance import server_name
from ps5_core.nexus import checkout_stamp
from ps5_core.theme import header_font, muted
from ps5_core.widgets import InfoButton, Terminal, current_theme

from . import APP_ID, APP_NAME, CHECKOUT, LOGO_PATH
from . import local
from .bigview import (GAP, HEADER_GAP, HINT_FONT, KEYS_FONT, MARGIN, MARGIN_BOTTOM, MARGIN_TOP, OUTPUT_H, ROW_GAP,
                      TILE_W, TITLE_FONT, BigTile, SymbolButton, close_glyph, minimize_glyph, rule_style, scale_for,
                      tab_style)
from .checkout import DevApp, dev_apps, start
from .icons import IconsDialog, has_category_icons
from .tours import RECORD_APP_TOUR, RECORD_TOUR, AppsTourDialog, PortalTourDialog

# Each local app's output, a log per app (the Nexus apps' logs are in checkout.LOG_DIR)
LOCAL_LOG_DIR = Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache") / APP_ID / "local"
ABOUT = ("<p>One place for the tools for working on the suite.</p>"
         "<p>The first tiles are the development apps of this checkout. Each opens a window of its own, which keeps "
         "running when the dashboard closes.</p><ul>"
         "<li>Nexus Release Tool works on a release's versions, CHANGELOG entries, pins and the board checks.</li>"
         "<li>Nexus Dependencies for PS5 shows the suite's packages and tools on this machine, and its updates.</li>"
         "<li>Nexus Flight Recorder records what the board does, one line per second, for after a fault.</li>"
         "<li>Nexus Garbage Remover shows the garbage on this machine and deletes what you check.</li>"
         "<li>Nexus Improvements for PS5 keeps the issues of every app: open, done and to copy.</li>"
         "<li>Nexus Installer Tests runs the suite's installer tests one at a time.</li>"
         "<li>Nexus Sound Lab makes short sound effects for the windows from sliders and saves them as WAV.</li>"
         "<li>Nexus TTS speaks an English text in a natural voice and saves it as a sound file.</li>"
         "<li>Nexus Text Check for PS5 runs the suite's text check and lists the files worst first.</li>"
         "<li>Nexus Website for PS5 writes an article that presents the portal and its apps.</li>"
         "<li>Nexus Remix Studio mixes a voice with a synthesized background and saves it.</li></ul>"
         "<p>The other tiles work on this checkout.</p><ul>"
         "<li><b>Portal video tour</b> and <b>Apps video tour</b> record the suite's tours with "
         "tools/record-tour.sh and record-app-tour.sh.</li>"
         "<li><b>Convert icons</b> makes a category's icons from your images with tools/sync_icons.py.</li></ul>"
         "<p>A tile turns gray where it does not run here.</p>"
         "<p>The <b>Test local apps</b> tab starts the suite's portal and apps as they are in this "
         "checkout, so you can try them before their release. Its last icon serves the suite's wiki from the "
         "checkout.</p>")
LOCAL_ABOUT = (
    "Click an app to start it from this checkout, to try it before its release: <code>python -m</code> with this "
    "venv and the checkout's core, as <code>run.sh</code> starts a development app. An app that changes how the "
    "board runs (an orange <b>!</b> on its icon) asks first; it uses the scripts in the checkout. Each app writes its "
    f"output to <code>{LOCAL_LOG_DIR}</code>; when it stops with an error, the end of that log shows below. The "
    "suite's portal is the first icon; when a portal is already open it warns instead, as a second one would only "
    "show the open one. The last icon is the suite's wiki: it is served with <code>mkdocs serve</code> and opens in "
    "the browser with its design panel; it rebuilds on every save. With <b>Wiki on the network</b> it is served "
    "for the other devices too, on a port of its own; the addresses show below.")
TAB_LABELS = ("Development", "Test local apps")
LOCAL_TAB = 1
LEGEND = "A / Enter  Open    LB / RB  Tab    B / Esc  Close"     # as the portal's line of the keys
ARROWS = {Qt.Key.Key_Up: "up", Qt.Key.Key_Down: "down", Qt.Key.Key_Left: "left", Qt.Key.Key_Right: "right"}
TAB_KEYS = {Qt.Key.Key_PageUp: -1, Qt.Key.Key_Q: -1, Qt.Key.Key_PageDown: 1, Qt.Key.Key_E: 1}
# A development app's tile drops what its icon already says (owner, 11-12-2026): Nexus Website for PS5 is Website
NAME_PREFIX, NAME_SUFFIX = "Nexus ", " for PS5"
TAB_HINTS = ("Click a tile: an app opens in a window of its own, a tool on the suite.",
             "Click an app to start it from this checkout, to try it before its release; the last icon serves the "
             "wiki.")


def short_name(name: str) -> str:
    """*name* on its tile: without Nexus before it and for PS5 after it."""
    return name.removeprefix(NAME_PREFIX).removesuffix(NAME_SUFFIX)


def instance_running(app_id: str) -> bool:
    """Whether *app_id* is open for this user: something listens on its instance socket (core's instance.py). It only
    connects and lets go, so the open window is not asked to show itself."""
    connection = QLocalSocket()
    connection.connectToServer(server_name(app_id))
    found = connection.waitForConnected(500)
    connection.abort()
    return found


def answers(url: str) -> bool:
    """True when something listens at the host and port of *url* (a local server that is up)."""
    address = QUrl(url)
    try:
        with socket.create_connection((address.host(), address.port(80)), timeout=0.2):
            return True
    except OSError:
        return False


def open_url(url: str) -> None:
    QDesktopServices.openUrl(QUrl(url))


def log_tail(log: Path, lines: int = 20) -> str:
    try:
        return "\n".join(log.read_text(encoding="utf-8", errors="replace").splitlines()[-lines:])
    except OSError:
        return ""


def start_local(command: list[str], env: dict[str, str], cwd: Path, log: Path) -> subprocess.Popen:
    """Starts a local app in its own session, so it keeps running when this window closes; its output goes to *log*."""
    log.parent.mkdir(parents=True, exist_ok=True)
    with open(log, "wb") as out:
        return subprocess.Popen(command, cwd=cwd, env=env, stdin=subprocess.DEVNULL, stdout=out,
                                stderr=subprocess.STDOUT, start_new_session=True)
LOGO_ICON = LOGO_PATH


class Tile:
    """One tile: an app of dev/ or a tool of the suite, with why it is greyed out when it is."""

    def __init__(self, key: str, name: str, icon: Path | None, tooltip: str, app: DevApp | None = None,
                 off: str = ""):
        self.key, self.name, self.icon, self.tooltip, self.app, self.off = key, name, icon, tooltip, app, off


class MainWindow(QMainWindow):
    def __init__(self, root: Path = CHECKOUT, starter=start, open_file=None, start_local=start_local):
        """*root*: the checkout, which is the suite; *starter* starts a dev app (checkout.start); *open_file* opens a
        video (the system's player); *start_local* starts an app or a wiki under Test local apps."""
        super().__init__()
        self.root = root
        self.starter = starter
        self.start_local = start_local
        self.open_file = open_file or (lambda path: QDesktopServices.openUrl(QUrl.fromLocalFile(str(path))))
        self.setWindowTitle(APP_NAME)
        self.resize(1280, 800)
        self.apps = dev_apps(root)
        self.scale = 1.0
        self.columns = 0                        # the tiles' columns, from the open tab's width

        # The portal's Big Picture structure (owner, 11-12-2026): the title and the line under it from the left edge,
        # minimize and close at the top right, a line, the tabs, the tiles; what happened under them
        central = QWidget()
        outer = self.outer = QVBoxLayout(central)
        top = self.top = QHBoxLayout()
        heading = QVBoxLayout()
        heading.setSpacing(2)
        title_row = self.title_row = QHBoxLayout()
        self.title = QLabel(APP_NAME)
        title_row.addWidget(self.title)
        self.stamp = QLabel(checkout_stamp(CHECKOUT))   # the checkout's commit, never a version
        title_row.addWidget(self.stamp, 0, Qt.AlignmentFlag.AlignVCenter)
        self.info = InfoButton(ABOUT, "What this app does")
        title_row.addWidget(self.info, 0, Qt.AlignmentFlag.AlignVCenter)
        title_row.addStretch(1)
        heading.addLayout(title_row)
        self.hint = QLabel()
        heading.addWidget(self.hint)
        top.addLayout(heading, 1)
        self.minimize_button = SymbolButton(minimize_glyph, "Minimize the dashboard.")
        self.minimize_button.clicked.connect(self.showMinimized)
        self.close_button = SymbolButton(close_glyph, "Close the dashboard. The apps it started keep running.")
        self.close_button.clicked.connect(self.close)
        for button in (self.minimize_button, self.close_button):
            top.addWidget(button, 0, Qt.AlignmentFlag.AlignTop)
        outer.addLayout(top)
        self.rule = QFrame()
        self.rule.setFixedHeight(1)
        outer.addWidget(self.rule)

        # The tabs: the tiles, and Test local apps (owner, 11-12-2026: a tab of its own), a QTabWidget so core's
        # exit_keys changes them on LB and RB; in its corner, on Test local apps, its "i" and Wiki on the network
        self.tabs = QTabWidget()
        self.tabs.setDocumentMode(True)
        self.tabs.tabBar().setDrawBase(False)
        self.tabs.tabBar().setExpanding(False)
        self.tabs.tabBar().setFocusPolicy(Qt.FocusPolicy.NoFocus)
        corner = QWidget()
        corner_row = QHBoxLayout(corner)
        corner_row.setContentsMargins(0, 0, 0, 0)
        self.local_info = InfoButton(LOCAL_ABOUT, "Test local apps")
        corner_row.addWidget(self.local_info, 0, Qt.AlignmentFlag.AlignVCenter)
        self.network_box = QCheckBox("Wiki on the network")
        self.network_box.setToolTip("Serve the wiki on every address of this computer, on a port of its own, so the "
                                    "other devices on the network (a handheld, a laptop, the TV) open it too; its "
                                    "addresses show below once it started")
        self.network_box.toggled.connect(lambda _on: self.fill_local())
        corner_row.addWidget(self.network_box, 0, Qt.AlignmentFlag.AlignVCenter)
        self.tabs.setCornerWidget(corner, Qt.Corner.TopRightCorner)
        self.grids: list[QGridLayout] = []
        for label in TAB_LABELS:
            content = QWidget()
            column = QVBoxLayout(content)
            column.setContentsMargins(4, 8, 4, 8)
            grid = QGridLayout()
            grid.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
            column.addLayout(grid)
            column.addStretch(1)
            page = QScrollArea()
            page.setWidgetResizable(True)
            page.setFrameShape(QFrame.Shape.NoFrame)
            page.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            page.setStyleSheet("QScrollArea, QScrollArea > QWidget > QWidget { background:transparent; }")
            page.setWidget(content)
            page.installEventFilter(self)       # laid out again when the page itself gets its new width
            self.grids.append(grid)
            self.tabs.addTab(page, label)
        outer.addWidget(self.tabs, 1)
        self.tabs.currentChanged.connect(self._tab_changed)
        self.tiles: list[BigTile] = []
        self.local_apps: list[BigTile] = []
        self.running: list[tuple[local.Launch, subprocess.Popen, Path]] = []
        self.waiting: list[str] = []            # servers started, whose page opens once they answer
        self.timer = QTimer(self, interval=1000)
        self.timer.timeout.connect(self.poll)

        self.output = Terminal()
        self.output.setMaximumBlockCount(2000)
        outer.addWidget(self.output)
        self.keys = QLabel(LEGEND)                      # what the keys and the buttons do, as the portal's line
        self.keys.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        outer.addWidget(self.keys)
        self.setCentralWidget(central)
        for control in (self.info, self.minimize_button, self.close_button, self.local_info, self.network_box):
            control.installEventFilter(self)            # the arrow keys move on from it, Enter presses it
        self.fill()
        self._tab_changed(0)
        self.set_scale(1.0)

    # --- the view -----------------------------------------------------------------------------------------
    def _tab_changed(self, index: int) -> None:
        self.hint.setText(TAB_HINTS[index])
        self.tabs.cornerWidget().setVisible(index == LOCAL_TAB)
        self.reflow()
        self.focus_first()

    def current_tiles(self) -> list[BigTile]:
        return self.local_apps if self.tabs.currentIndex() == LOCAL_TAB else self.tiles

    def focus_first(self) -> None:
        """The open tab's first tile that runs here, as the portal puts the focus on its first tile."""
        found = next((tile for tile in self.current_tiles() if tile.isEnabled()), None)
        if found is not None:
            found.setFocus(Qt.FocusReason.TabFocusReason)

    def change_tab(self, step: int) -> None:
        self.tabs.setCurrentIndex((self.tabs.currentIndex() + step) % self.tabs.count())

    def move_focus(self, from_widget: QWidget, direction: str) -> None:
        """The arrow keys: the focus to the nearest control that way, as the controller moves it (core's
        exit_keys)."""
        target = ExitKeys.nearest(self, from_widget, direction)
        if target is not None:
            target.setFocus(Qt.FocusReason.TabFocusReason)
            if target in self.current_tiles():
                self.tabs.currentWidget().ensureWidgetVisible(target, 0, 24)

    def set_scale(self, scale: float) -> None:
        """Everything at *scale* of the portal's size: a lower window shows the same view smaller."""
        self.scale = s = scale
        theme = current_theme()
        self.outer.setContentsMargins(round(MARGIN * s), round(MARGIN_TOP * s), round(MARGIN * s),
                                      round(MARGIN_BOTTOM * s))
        self.outer.setSpacing(round(ROW_GAP * s))
        self.top.setSpacing(round(HEADER_GAP * s))
        self.title_row.setSpacing(round(HEADER_GAP * s))
        self.title.setStyleSheet(header_font() + f"font-size:{TITLE_FONT.at(s)}px; font-weight:800;")
        self.stamp.setStyleSheet(f"color:{muted(theme)}; font-size:{HINT_FONT.at(s)}px; font-weight:700;")
        self.hint.setStyleSheet(f"color:{theme.text}; font-weight:700; font-size:{HINT_FONT.at(s)}px;")
        self.rule.setStyleSheet(rule_style())
        self.tabs.tabBar().setStyleSheet(tab_style(s))
        self.tabs.setStyleSheet("QTabWidget::pane { border:none; }")
        self.keys.setStyleSheet(f"color:{muted(theme)}; font-size:{KEYS_FONT.at(s)}px; font-weight:700;")
        self.network_box.setStyleSheet(f"font-size:{HINT_FONT.at(s)}px; font-weight:700;")
        self.output.setFixedHeight(round(OUTPUT_H * s))
        for button in (self.minimize_button, self.close_button):
            button.set_scale(s)
        for grid in self.grids:
            grid.setSpacing(round(GAP * s))
        for tile in (*self.tiles, *self.local_apps):
            tile.set_scale(s)
        self.columns = 0
        self.reflow()

    def reflow(self, force: bool = False) -> None:
        """The open tab's tiles in as many columns as its width holds."""
        page = self.tabs.currentWidget()
        tile, gap = round(TILE_W * self.scale), round(GAP * self.scale)
        width = page.width() - page.verticalScrollBar().sizeHint().width() - 8
        columns = max(1, (width + gap) // (tile + gap))
        grid = self.grids[self.tabs.currentIndex()]
        if columns == self.columns and grid.count() and not force:
            return
        self.columns = columns
        for one in self.grids:
            while one.count():
                one.takeAt(0)
        for i, found in enumerate(self.current_tiles()):
            grid.addWidget(found, i // columns, i % columns)
        # One height for the tab, that of its tile that shows the most: no empty room under a short name
        height = max((found.needed_height() for found in self.current_tiles()), default=0)
        for found in self.current_tiles():
            found.setFixedHeight(height)

    def eventFilter(self, watched, event) -> bool:  # noqa: N802 (Qt override)
        if event.type() == QEvent.Type.Resize and watched is self.tabs.currentWidget():
            self.reflow()
        elif event.type() == QEvent.Type.KeyPress and isinstance(watched, QWidget) and watched.window() is self:
            # As the portal's view: the arrow keys move the focus, Enter presses, Page Up and Page Down (Q and E)
            # change the tab
            key = event.key()
            if key in ARROWS:
                self.move_focus(watched, ARROWS[key])
                return True
            if key in TAB_KEYS:
                self.change_tab(TAB_KEYS[key])
                return True
            if key in (Qt.Key.Key_Return, Qt.Key.Key_Enter) and isinstance(watched, QAbstractButton):
                watched.click()
                return True
        return super().eventFilter(watched, event)

    def resizeEvent(self, event) -> None:  # noqa: N802 (Qt override)
        super().resizeEvent(event)
        scale = scale_for(event.size().height())
        if scale != self.scale:
            self.set_scale(scale)
        else:
            self.columns = 0
            self.reflow()

    # --- the tiles -----------------------------------------------------------------------------------------
    def tile_list(self) -> list[Tile]:
        """The tiles in their order: the development apps, then the suite's tools; each with why it is off, when it
        is."""
        found = [Tile(app.key, app.name, app.icon, f"{app.name}: {app.script.name} in {app.folder}", app,
                      "" if app.runs_here else f"{app.name} has no {app.script.name}.") for app in self.apps]
        root = self.root
        off_tours = "" if (root / RECORD_TOUR).is_file() else f"This checkout has no {RECORD_TOUR.as_posix()}."
        off_icons = "" if has_category_icons(root) else "This checkout's apps take no category icons."
        found += [
            Tile("portal-tour", "Portal video tour", LOGO_ICON, "Record the portal's video tour from this checkout: "
                 "about three minutes, with a voice and music, at 1080p or 4K, and the copy on the wiki's Portal "
                 "Tour page if you like", off=off_tours),
            Tile("apps-tour", "Apps video tour", LOGO_ICON, "Record a short video tour of each app you check, from "
                 "this checkout: about 40 seconds each, with music, at 1080p or 4K", off=off_tours or (
                     "" if (root / RECORD_APP_TOUR).is_file() else
                     f"This checkout has no {RECORD_APP_TOUR.as_posix()}.")),
            Tile("icons", "Convert icons", LOGO_ICON, "Make a category's icons from new images, and their copies "
                 "in the suite's apps", off=off_icons),
        ]
        return found

    def fill(self) -> None:
        old, self.tiles = self.tiles, [self._tile(tile) for tile in self.tile_list()]
        self._swap(old, self.tiles)
        self.fill_local()

    def _tile(self, tile: Tile) -> BigTile:
        found = BigTile(short_name(tile.name), QPixmap(str(tile.icon)) if tile.icon else QPixmap(), tile)
        found.setToolTip(tile.off or tile.tooltip)
        found.setEnabled(not tile.off)
        found.clicked.connect(lambda _=False, t=tile: self.click(t))
        found.installEventFilter(self)
        return found

    def fill_local(self) -> None:
        """The icons under Test local apps: the suite's portal, its apps and its wiki, from the checkout."""
        found = []
        for target in local.targets(self.root, self.network_box.isChecked()):
            tile = BigTile(target.name, QPixmap(str(target.icon)) if target.icon else QPixmap(), target,
                           target.version, target.changes_board)
            tile.setToolTip(("\u26a0 Changes how the board runs: it asks first.\n" if target.changes_board else "") +
                            " ".join(("python -m", target.module, *target.args)) + f" in {target.folder}" +
                            (f"\nopens {target.url}" if target.url else ""))
            tile.clicked.connect(lambda _=False, t=target: self.run_local(t))
            tile.installEventFilter(self)
            found.append(tile)
        old, self.local_apps = self.local_apps, found
        self._swap(old, found)

    def _swap(self, old: list[BigTile], new: list[BigTile]) -> None:
        """*new* tiles laid out in place of *old*, at the view's scale."""
        for tile in old:
            tile.deleteLater()
        for tile in new:
            tile.set_scale(self.scale)
        self.reflow(force=True)

    # --- a click ----------------------------------------------------------------------------------------------
    def click(self, tile: Tile) -> None:
        if tile.off:
            self.output.appendPlainText(tile.off)
            return
        if tile.app is not None:
            self.run(tile.app)
        elif tile.key == "portal-tour":
            PortalTourDialog(self.root, self.open_file, self).exec()
        elif tile.key == "apps-tour":
            AppsTourDialog(self.root, self.open_file, self).exec()
        elif tile.key == "icons":
            IconsDialog(self.root, self).exec()

    def run(self, app: DevApp) -> None:
        """Starts *app* in a window of its own."""
        try:
            self.starter(app)
        except OSError as exc:
            self.output.appendPlainText(f"{app.name}: could not start ({exc})")
            return
        self.output.appendPlainText(f"{app.name} started from {app.folder} (log: {app.log})")

    # --- Test local apps --------------------------------------------------------------------------------------
    def run_local(self, target: local.Launch) -> None:
        if target.changes_board and QMessageBox.question(
                self, "Local app test",
                f"{target.name} changes how the board runs. Like every app of the suite it is software-only and "
                f"reversible; started from the checkout it uses the scripts in {target.folder}.\n\nStart it?") \
                != QMessageBox.StandardButton.Yes:
            return
        if target.app_id and instance_running(target.app_id):
            QMessageBox.warning(
                self, "Local app test",
                f"{target.name} is already open (the installed one, or one started here).\n\nA second one never "
                "opens: starting it again only brings the open window to the front, so the checkout would not be "
                f"tested. Close {target.name} first, then click its icon again.")
            return
        if target.url and answers(target.url):
            # Already up (started here or before): mkdocs would only fail on the taken port.
            open_url(target.url)
            self.output.appendPlainText(f"{target.label} is already running: opened {target.url}" +
                                        (f"\n{target.note}" if target.note else ""))
            return
        command, env = local.launch_command(self.root, target)
        log = LOCAL_LOG_DIR / target.log_name
        try:
            process = self.start_local(command, env, target.folder, log)
        except OSError as exc:
            self.output.appendPlainText(f"{target.label}: could not start ({exc})")
            return
        self.running.append((target, process, log))
        if target.url:
            self.waiting.append(target.url)
        self.timer.start()
        self.output.appendPlainText(f"{target.label} started from {target.folder} (log: {log})" +
                                    (f"; {target.url} opens once it is up" if target.url else "") +
                                    (f"\n{target.note}" if target.note else ""))

    def poll(self) -> None:
        for entry in list(self.running):
            target, process, log = entry
            code = process.poll()
            if code is None:
                if target.url in self.waiting and answers(target.url):
                    self.waiting.remove(target.url)
                    open_url(target.url)
                continue
            self.running.remove(entry)
            if target.url in self.waiting:
                self.waiting.remove(target.url)
            if code == 0:
                self.output.appendPlainText(f"{target.label} closed.")
            else:
                tail = log_tail(log)
                self.output.appendPlainText(f"{target.label} stopped with exit code {code}" +
                                            (f"; the end of {log}:\n{tail}" if tail else "."))
        if not self.running:
            self.timer.stop()
