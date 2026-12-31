# SPDX-License-Identifier: GPL-3.0-or-later
"""The portal window: one fullscreen view (bigpicture.py; owner, 01-11-2026: Suite Desktop Mode, the window of
tabs, is gone), opened by a short animated intro with its own sound. The header, as an app's header, from the left
edge (owner, 04-12-2026: no icon): the name with the version and the stage, a line that says what the open category is
for, ☰, minimize (to the system tray; owner, 25-11-2026) and the close symbol at the top right, and under them a row
of big symbols (owner, 05-11-2026: in
place of the pills): Refresh, Sys info (a small window with what the system reports about the board, sysinfo.py),
Install all apps and Install all updates (the counts in their tooltips, the updates waiting on an orange badge), then
the shortcuts (owner, 12-11-2026; shortcuts.py): Files (the file manager), Steam, Discord (in Brave Browser;
owner, 25-11-2026), YouTube (in Brave Browser), Twitch (in Brave Browser;
owner, 25-11-2026), GitHub
(in the desktop's browser; owner, 18-11-2026), and the
desktop's Bluetooth, Network, Volume (sound) and Screen (display) settings, and Screenshot (the desktop's screenshot
app; owner, 02-12-2026). On the right of the symbols
how many apps are installed (installed / listed) and the running kernel (owner, 31-12-2026), and under it the status, a line each (owner, 12-11-2026): the
CPU's and the GPU's load and temperature, the date and time (status.py: the loads every 2 s, the clock every
second) and, with a place chosen, the weather (weather.py, from Open-Meteo every 30 minutes): its symbol, the
place's name, the temperature and the sky; a click opens its forecast at yr.no in Brave Browser. ☰ opens the Settings page (owner, 04-11-2026, as the earlier implementation's portal;
the ☰ button on the controller too, B back): the Desktop icons (Yes or No; a click switches), Sound, the theme (a
click goes to the next one), the wallpaper, the clock (12 or 24 hours, the seconds, the system's time zone, CET or
UTC), the weather's place, the two kinds of particles, the touchpad's speed and Start at login (autostart.py), each pill with a short line. Then a category strip (the category of the apps' icons, apps.toml) with the notice of updates beside it, and the tiles of
the open category; check is the first tile on Sustainable (owner, 20-10-2026). The portal always opens on the
first category (owner, 20-10-2026). Everything is reached with the keyboard, the mouse or a controller
(gamepad.py).

A tile: a click, Enter or A opens the app (an app with two windows asks which one), or offers to install one that is
not installed. An app that runs already comes to the front (kwin.py), also from behind the portal. Its menu (the
Menu key, M, a right click or the left button of the controller's four, SDL's X) holds every action: Open, Install
(Update, Reinstall), Uninstall and Shortcut to Desktop. Y updates (owner, 04-11-2026, as the earlier implementation's
portal): the portal itself while a newer one is out, else the app's update or reinstall. A right click opens the
menu, not the update (owner, 02-12-2026). Install, update and
uninstall run the app's own installer in a terminal window (they may ask for the sudo password and print what they
do); the portal watches for the exit file the terminal writes and then refreshes. A terminal whose installer ended
well closes by itself (owner, 26-10-2026); one that failed stays open with what happened until Enter is pressed. An
app that changes the board gets a warning before it is installed or opened.

Updates: an orange dot marks every tile whose installed app differs from the version this portal pins, an orange
circular arrow every installed app the portal has no record of (installed by hand, or under an earlier name of the app: its
version is unknown, so it needs a reinstall). An app installed from a checkout is recorded with the checkout's
version of it: a portal from a release compares that with the version it pins, as it does a tag (an older record
without the version needs a reinstall); a portal from a checkout shows it as installed, whatever the pin, since the
checkout is what it installs. The orange notice beside the installed count counts them; a click lists each one, and
choosing one goes to its tile. A category's name counts those on it, so none goes unseen on a category that is not
open. At start the portal looks for a newer portal release on GitHub (which is how newer app versions arrive): an
orange banner on the intro and beside the category strip says so, and Y (or a click on the banner) downloads it,
checks it, runs its install.sh in a terminal and starts the new portal.

Install all updates: every app the notice names (an update or a reinstall), one after the other, each in its own
terminal as a single install. An installer that asks for the sudo password waits for it in its terminal, and so
does the batch: the next one starts when it has ended. One question first, with the board warning when one of them
changes the board; one message at the end names those that failed. Install all apps (owner, 26-10-2026) installs
the same way every app of the open category that is not installed yet, so a portal installed for the first time
fills a category with one click.

Desktop icons: the portal's own icon is enough to reach every app, so the apps' icons on the Desktop are the user's
choice ("Icons on Desktop", desktop_icons.py). The first start asks when app icons are there; off, the portal
removes them at start and after each install (the installers write one), on, it adds one for every installed app.

Wallpaper: none until the user chooses one, the portal's example picture or one of their own, behind the view
(wallpaper.py), under a veil of the theme's window color so the text stays readable. The picker shows the pictures
in ~/Pictures/Wallpapers one at a time (owner, 14-12-2026), and the portal keeps a WebP copy of the one applied.
A slider in the Wallpaper pill's menu sets the veil, the picture's transparency (owner, 20-10-2026): a dark picture
can take a stronger one, so the icons on it stand out. A pill that is not active is half transparent, so the
picture shows through it.

Sound (owner, 21-10-2026): the intro plays with its sound, the welcome follows when the intro has ended (owner,
20-11-2026; not after a skip), and the Sound pill turns them off (the choice is kept; without an audio output the
pill is disabled and the portal silent). Every action plays a short sound (owner,
05-11-2026), whatever it comes from: a controller SDL reads, a key (a controller Steam turns into keys too) or a
click on something that acts (_input_sound, the window's filter over the whole application). While the sound or the
music is on, the portal loops silence so the audio output (a TV on HDMI) never sleeps; when it was asleep at the
start, the intro waits on its dark frame until it is awake, so the intro's sound is heard from its start.

Music (owner, 14-11-2026): a track plays quietly, over and over, while the portal is in front (music.py): the
portal's own, or one the user chooses in the Music track pill. The Music pill switches it, apart from the Sound
pill: either can be off while the other is on. It waits while the intro or the Portal Tour plays, while the portal
is minimized and while another window has the focus (_music_wanted).

The touchpad of a DualShock 4 or a DualSense moves the mouse pointer while the portal has the focus (gamepad.py, a
virtual mouse of pointer.py), as Steam Input does for the Steam Controller."""

from __future__ import annotations

import os
import shlex
import subprocess
import time
from html import escape
import tempfile
import uuid
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path, PurePath

from PyQt6.QtCore import QCoreApplication, QEvent, QProcess, QSize, QTimer, Qt, QUrl, pyqtSignal
from PyQt6.QtGui import (
    QActionGroup, QColor, QDesktopServices, QIcon, QImageReader, QKeyEvent, QKeySequence, QPainter, QPalette, QPixmap,
    QShortcut,
)
from PyQt6.QtWidgets import (
    QAbstractButton, QAbstractSpinBox, QApplication, QComboBox, QDialog, QDialogButtonBox, QFileDialog, QGridLayout,
    QHBoxLayout, QLabel, QLineEdit, QMainWindow, QMenu, QMessageBox, QPlainTextEdit, QPushButton, QSlider, QTabBar,
    QSystemTrayIcon, QTextBrowser, QTextEdit, QToolButton, QVBoxLayout, QWidget, QWidgetAction,
)

from ps5_core import SUITE_MANUAL_URL, __version__ as CORE_VERSION, upstream
from ps5_core.platform import bin_home, expand, launch_in_terminal, private
from ps5_core.settings import open_settings
from ps5_core.theme import BLUE, ORANGE, RED, muted, save_theme_name, theme_name
from ps5_core.theme import PORTAL_THEMES as THEMES   # the portal's own design (owner, 05-12-2026)
from ps5_core.updates import ReleaseInfo, UpdateChecker, failure_text, version_tuple
from ps5_core.app import switch_theme
from ps5_core.widgets import Pill, current_theme

from . import audio, batteries, desktop_icons, glyphs, keyboard, kwin, music, pointer, shortcuts, status, sysinfo, tour
from . import autostart, changelog, wallpaper, weather
from .bigpicture import INTRO_BANNER, UPDATE_BANNER, BigPicture, HeaderPill, Intro, SymbolButton
from .design import PREVIEW_SIZE, RESTART_FONT, SECTION_GAP, STEP_BUTTON, VALUE_PX
from .gamepad import TOUCH_SPEED, Gamepad
from .looks import VEIL
from . import APP_ICONS, APP_ID, APP_NAME, INFO, ROOT, STAGE, STAGE_BADGE, STAGE_NOTE, __version__
from .manifest import CATEGORIES, AppEntry
from .portal_update import PortalUpdate

PROGRESS_MS = 500                       # how often a download's size is shown (a 90 MB release looked like a hang)
# Asked only while a download or an install runs, with what exiting does to it; else the portal closes at once
# (owner, 12-11-2026: no question on exit).
EXIT_QUESTION = "Do you really want to exit the Portal?"
# B counts once the portal has had the focus this long (owner, 12-11-2026: B closes an app): the portal reads the
# controller too, and gets the focus back the moment the app closes, so the press that closed the app would close
# the portal with it.
BACK_GRACE_S = 0.5
# The header's shortcuts (owner, 12-11-2026): what a message calls each one, and what finds its program.
SHORTCUTS = {"files": ("The file manager", shortcuts.files), "steam": ("Steam", shortcuts.steam),
             "discord": ("Discord", shortcuts.discord),
             "youtube": ("YouTube", shortcuts.youtube), "twitch": ("Twitch", shortcuts.twitch),
             "github": ("GitHub", shortcuts.github),
             "bluetooth": ("The Bluetooth settings", shortcuts.bluetooth_settings),
             "network": ("The network settings", shortcuts.network_settings),
             "sound": ("The sound settings", shortcuts.sound_settings),
             "display": ("The display settings", shortcuts.display_settings),
             "screenshot": ("The screenshot app", shortcuts.screenshot)}
# A key for each controller action that has none of its own, so a pad Steam turns into keys (its desktop layout) can
# do all of them: map the buttons to these keys in Steam (owner, 05-11-2026).
ACTION_KEYS = {Qt.Key.Key_U: "update", Qt.Key.Key_S: "settings", Qt.Key.Key_K: "keyboard", Qt.Key.Key_M: "menu"}
# The keys that act, with the short sound as the controller's buttons (owner, 05-11-2026: every input, not only a
# controller SDL reads): the moves, Enter and Space, Escape, Tab, the category keys and the Menu key. ACTION_KEYS
# and Escape are shortcuts, which sound in their own slot (a shortcut's key press never reaches a widget).
SOUND_KEYS = {Qt.Key.Key_Up, Qt.Key.Key_Down, Qt.Key.Key_Left, Qt.Key.Key_Right, Qt.Key.Key_Return,
              Qt.Key.Key_Enter, Qt.Key.Key_Space, Qt.Key.Key_Escape, Qt.Key.Key_Tab, Qt.Key.Key_Backtab,
              Qt.Key.Key_PageUp, Qt.Key.Key_PageDown, Qt.Key.Key_Q, Qt.Key.Key_E, Qt.Key.Key_Menu}
TYPING_KEYS = {Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Escape, Qt.Key.Key_Tab, Qt.Key.Key_Backtab}
TEXT_INPUTS = (QLineEdit, QTextEdit, QPlainTextEdit, QAbstractSpinBox)     # where only TYPING_KEYS sound
from .sources import (Records, SourceError, Sources, fetch_portal, installed_from, is_installed, is_local, local_record,
                      local_version)

POLL_MS = 1000
STATUS_MS = 2000                # the status on the right of the symbols: load and temperatures this often,
CLOCK_MS = 1000                 # the date and time this often (the seconds may show)
WAIT_UPDATE = "The portal's update starts once the download or install that runs now has finished."
VEIL_MAX = 90                   # the slider's end: the picture still shows; "No wallpaper" takes it away
VEIL_STEP = 5
VEIL_KEY = "portal/wallpaper_transparency"
WALLPAPER_PREVIEW = QSize(*PREVIEW_SIZE)     # the Wallpaper picker's preview
DESKTOP_ICONS_KEY = "portal/desktop_icons"
# The shortcuts the user put on the Desktop with a tile's menu (owner, 02-12-2026), "<app key>|<file name>" each: the
# "Icons on Desktop" pill switched off leaves them, and the app's removal takes them along.
DESKTOP_SHORTCUTS_KEY = "portal/desktop_shortcuts"
SOUND_KEY = "portal/sound"
MUSIC_KEY = "portal/music"
PARTICLES_KEY = "portal/particles"         # the Particles pill (owner, 14-12-2026)
CLOCK_KEYS = ("portal/clock_hours", "portal/clock_seconds", "portal/clock_zone")
PLACE_KEY = "portal/weather_place"
TOUCH_KEY = "portal/touchpad_speed"
PARTICLES_TIP = ("Small orange particles that fall behind the main view. They move only while the portal is in "
                 "front. Click to switch.")
DRIFT_KEY = "portal/particles_2"            # the Particles II pill (owner, 16-12-2026)
DRIFT_TIP = ("Orange particles in different sizes that drift behind the main view. They follow a DualSense or a "
             "DualShock 4 as you move it, while the portal is in front. It turns Particles off. Click to switch.")
PARTICLES_OFF = "Only in the Gunmetal theme, without a wallpaper."
WEBSITE_URL = "https://robertotorino.github.io/ps5-bazzite-suite/"     # the suite's website (owner, 29-11-2026)
TOUCH_SPEEDS = (50, 75, 100, 125, 150)    # % of gamepad.TOUCH_SPEED: the Touchpad pill's steps, a click the next
SYSINFO_OPACITY = 85            # % of the window color behind the Sys info text: what lies behind shows through
LAUNCH_ICON_FILES: dict[tuple[str, str], str] = {}  # (key, label): an icon of one way to open an app; else the app's
# What each category holds (docs/apps/categories.md says the same): the tooltip of its tab.
CATEGORY_HINTS = {
    "sustainable": "Test and maintain the PlayStation 5 system.",
    "graphics": "Graphics features and tools for games.",
    "system": "System information and other board utilities.",
    "management": "Manage the TV, controllers, Bluetooth, files, the webcam, the Turing Smart Screen and passwords.",
    "gaming": "Games, emulators, streaming and controller tools.",
    "development": "Nexus Dashboard for PS5, the tools for working on the suite. It runs from a checkout of the "
                   "repository.",
}
# The Development tab's tile starts Nexus Dashboard by the launcher its dev/dash/install.sh writes (owner, 05-12-2026)
DASHBOARD_LAUNCHER = "nexus-dashboard-ps5"
DASHBOARD_FOUND = "Open Nexus Dashboard for PS5."
DASHBOARD_MISSING = ("Nexus Dashboard for PS5 is not installed. Run dev/dash/install.sh in a checkout of the "
                     "suite.")

BOARD_WARNING = (
    "<p><b>{name} changes the board.</b></p>"
    "<p>A wrong setting can make the system unstable or stop it from booting. Read the app's manual first and know "
    "how to undo the change.</p>"
    "<p>{action}?</p>")


@dataclass
class Pending:
    entry: AppEntry
    action: str                 # "install" | "uninstall"
    exit_file: Path
    tag: str


def shell_line(folder: PurePath, commands: tuple[str, ...]) -> str:
    """cd into the extracted app and run its commands in order, stopping at the first failure."""
    return " && ".join([f"cd {shlex.quote(str(folder))}", *commands])


def screens_in_use(window: QWidget | None = None) -> dict[str, sysinfo.Mode]:
    """The screens the desktop shows now, by output name, as Qt reports them: the resolution in pixels (its size
    times the scale), the refresh rate and the scale. The screen *window* is on takes the window's scale: a screen
    reports a fractional scale rounded up (175 % as 200 %), a shown window the real one."""
    found = {}
    handle = window.windowHandle() if window is not None else None
    for screen in QApplication.screens():
        scale, size = screen.devicePixelRatio(), screen.geometry().size()
        if handle is not None and handle.screen() is screen:
            scale = handle.devicePixelRatio()
        found[screen.name()] = (round(size.width() * scale), round(size.height() * scale), screen.refreshRate(), scale)
    return found


def short_name(name: str) -> str:
    """The name on a tile: the suite's name is understood in the portal."""
    return name.removeprefix("PS5 ")


class AppState:
    """What the portal knows of one app, as its tile shows it: its short name, whether it is installed, its state
    (Not installed, Installed, Update, Reinstall needed, App not available, or what runs on it), its mark on the icon,
    what its menu offers, and the text on hover."""

    def __init__(self, entry: AppEntry):
        self.entry = entry
        self.title = entry.short or short_name(entry.name)
        self.installed = False
        self.status = ""
        self.detail = ""
        self.busy = ""                      # "Downloading…", "Installing…", ...: what runs on it
        self.runs = ""                      # the same as its symbol: "updating", "installing" or "removing"
        self.update = False
        self.reinstall = False
        self.opens = False                  # installed, idle, a program: a click opens it
        self.action = "Install"             # the menu's install entry: Install, Update or Reinstall
        self.action_tip = ""
        self.tooltip = ""
        self.outside = ""                   # a newer program outside the suite the app can install: on its tile
        file = APP_ICONS / f"{entry.key}.webp"
        self.icon = QIcon(str(file)) if file.is_file() else QIcon()      # the small icon, for the menu's Open
        self.has_icon = not self.icon.isNull()

    def launch_icon(self, label: str) -> QIcon:
        """The icon of one way to open the app when LAUNCH_ICON_FILES names one, else the app's."""
        own = APP_ICONS / f"{LAUNCH_ICON_FILES.get((self.entry.key, label), '')}.webp"
        return QIcon(str(own)) if (self.entry.key, label) in LAUNCH_ICON_FILES and own.is_file() else self.icon

    def show_state(self, installed: bool, installed_tag: str, busy: str = "", from_checkout: bool = False,
                   removing: bool = False) -> str:
        """Take the app's state; "update" when an update is available, "reinstall" when a reinstall is needed, else
        "". *from_checkout*: this portal runs from a checkout. *removing*: what runs uninstalls the app."""
        entry = self.entry
        # An update needs a known, different version. An app installed some other way (by hand, or under an earlier
        # name of the app) has none recorded: its version is unknown, so it needs a reinstall. An app installed from
        # a checkout is recorded with the checkout's version of it: a portal from a release compares that with the
        # version it pins (a record from before the version was kept, "local" alone, is unknown too); a portal from
        # a checkout installs from the checkout, so what it installed is what it has.
        local = is_local(installed_tag)
        from_other_checkout = local and bool(entry.tag) and not from_checkout
        if from_other_checkout:
            version = local_version(installed_tag)
            differs, unknown = bool(version) and version != entry.version, not version
        else:
            differs, unknown = bool(installed_tag) and not local and installed_tag != entry.tag, not installed_tag
        update = installed and differs and bool(entry.tag) and not entry.withdrawn
        reinstall = installed and unknown and not entry.withdrawn
        self.update, self.reinstall = update, reinstall
        if busy:
            self.status, detail = busy, busy
        elif entry.withdrawn:
            self.status = "App not available"
            detail = (f"App not available: its release was withdrawn ({entry.withdrawn}). "
                      + ("The portal removes it from the system." if installed else "It cannot be installed."))
        elif not installed:
            self.status, detail = "Not installed", "Not installed: Install in its menu, or press it."
        elif update:
            self.status = "Update"
            detail = f"Update available: installed {installed_from(installed_tag)}, this portal pins {entry.tag}."
        elif reinstall:
            self.status = "Reinstall needed"
            detail = (("Reinstall needed: an earlier portal installed it from a suite checkout without recording "
                       "its version, so it is unknown. ") if from_other_checkout else
                      ("Reinstall needed: it is installed, but not by this portal (by hand, or under an earlier name "
                       "of the app), so its version is unknown. ")
                      ) + "Reinstall it from its menu."
        else:
            self.status = "Installed"
            detail = f"Installed {installed_from(installed_tag)}."
        self.detail = detail
        self.busy = busy
        # By the record, not by *installed*: an installer writes the launcher while it still runs
        self.runs = "" if not busy else "removing" if removing else "updating" if installed_tag else "installing"
        self.installed = installed
        self.opens = installed and not busy and bool(entry.launch) and not entry.withdrawn
        how = ("Press it to open it." if len(entry.launch) == 1 else
               "Press it to open: " + ", ".join(label for label, _ in entry.launch) + "." if entry.launch else
               "Not a program: nothing to open.")
        source = entry.tag or "runs from the suite checkout"
        # An app that changes the board says on hover what it touches and how that is undone (apps.toml's
        # board_change), in orange as the triangle on its tile.
        board = (f"<p style='color:{ORANGE};'><b>Changes the board.</b> {escape(entry.board_change)}</p>"
                 if entry.changes_board and entry.board_change else "")
        self.tooltip = (f"<p><b>{escape(entry.name)}</b></p><p>{escape(entry.summary)}</p>" + board
                        + f"<p style='color:gray;'>{escape(detail)}<br>{escape(source)}"
                        + (f"<br>{escape(how)}" if installed else "") + "</p>")
        self.action = "Update" if update else "Reinstall" if (reinstall or installed) else "Install"
        self.action_tip = (f"{self.action} {entry.release_name}" + (f" v{entry.version}" if entry.tag else "")
                           if not entry.withdrawn else f"App not available: {entry.withdrawn}")
        return "update" if update else "reinstall" if reinstall else ""

    def mark(self) -> str:
        """The mark at the lower right of the tile's icon: what runs, an update, a reinstall, or an update outside the
        suite, which has the update's dot."""
        if self.runs or self.entry.withdrawn:
            return self.runs
        return "update" if self.update else "reinstall" if self.reinstall else "update" if self.outside else ""

    def tip(self) -> str:
        """The text on hover, with the update outside the suite."""
        return self.tooltip + (f"<p style='color:{ORANGE};'>{escape(self.outside)}</p>" if self.outside else "")


class TogglePill(HeaderPill):
    """A pill that is on or off, Yes or No: a click switches it (as a check box, with its isChecked, setChecked and
    toggled)."""

    toggled = pyqtSignal(bool)

    def __init__(self, caption: str, tooltip: str = "", checked: bool = False):
        self.checked = checked
        super().__init__("Yes" if checked else "No", caption, tooltip)
        self.clicked.connect(lambda: self.setChecked(not self.checked))

    def isChecked(self) -> bool:  # noqa: N802 (as QCheckBox)
        return self.checked

    def setChecked(self, checked: bool) -> None:  # noqa: N802 (as QCheckBox)
        if checked == self.checked:
            return
        self.checked = checked
        self.set_value("Yes" if checked else "No", self.toolTip())
        self.toggled.emit(checked)


class SysInfoDialog(QDialog):
    """What the system reports about the board (sysinfo.py): a section per part in two columns of about the same
    length, the names muted, the values selectable; Copy puts it all on the clipboard as plain text. Its background
    is the window color at SYSINFO_OPACITY (owner, 20-10-2026); the text stays opaque, so it reads as well."""

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setWindowTitle(f"{APP_NAME}: Sys info")
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.sections: list[sysinfo.Section] = []
        layout = QVBoxLayout(self)
        self.grids = (QGridLayout(), QGridLayout())     # each column its own, so their rows need not line up
        columns = QHBoxLayout()
        columns.setSpacing(32)
        for grid in self.grids:
            grid.setHorizontalSpacing(16)
            grid.setVerticalSpacing(2)
            grid.setAlignment(Qt.AlignmentFlag.AlignTop)
            columns.addLayout(grid)
        layout.addLayout(columns)
        layout.addStretch(1)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        self.copy_button = buttons.addButton("Copy", QDialogButtonBox.ButtonRole.ActionRole)
        self.copy_button.setToolTip("Copy everything as text, for an issue or a forum post.")
        self.copy_button.clicked.connect(self.copy)
        buttons.rejected.connect(self.close)
        layout.addWidget(buttons)

    def fill(self, sections: list[sysinfo.Section]) -> None:
        self.sections = sections
        for grid in self.grids:
            while grid.count():
                item = grid.takeAt(0)
                if item.widget():
                    item.widget().deleteLater()
        half = sum(len(rows) + 1 for _, rows in sections) / 2
        grid, row = self.grids[0], 0
        for title, rows in sections:
            if grid is self.grids[0] and row and row + (len(rows) + 1) / 2 > half:     # the rest on the right
                grid, row = self.grids[1], 0
            heading = QLabel(title)
            heading.setStyleSheet("font-weight:700;" + (f" margin-top:{SECTION_GAP}px;" if row else ""))
            grid.addWidget(heading, row, 0, 1, 2)
            row += 1
            for key, value in rows:
                name = QLabel(key)
                name.setStyleSheet(f"color:{muted(current_theme())};")
                text = QLabel(value)
                text.setWordWrap(True)
                text.setFixedWidth(VALUE_PX)            # a long name wraps, at a height the layout knows
                text.setMinimumHeight(text.heightForWidth(VALUE_PX))
                text.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
                grid.addWidget(name, row, 0, Qt.AlignmentFlag.AlignTop)
                grid.addWidget(text, row, 1, Qt.AlignmentFlag.AlignTop)
                row += 1
        self.adjustSize()

    def copy(self) -> None:
        QApplication.clipboard().setText(sysinfo.as_text(self.sections))

    def paintEvent(self, event) -> None:  # noqa: N802 (Qt override)
        painter = QPainter(self)
        painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_Source)    # replace, not blend
        colour = QColor(self.palette().color(QPalette.ColorRole.Window))
        colour.setAlphaF(SYSINFO_OPACITY / 100)
        painter.fillRect(self.rect(), colour)
        painter.end()


class PlaceDialog(QDialog):
    """The weather's place: a name searched for at Open-Meteo (off the GUI thread), the places it finds in a list,
    and Use this place. With a controller: Tab between the field, Search, the list and the buttons, R3 for the
    keyboard."""

    def __init__(self, fetch: weather.Fetch, parent: QWidget | None = None):
        super().__init__(parent)
        self.setWindowTitle(f"{APP_NAME}: Weather")
        self.fetch = fetch
        self.places: list[weather.Place] = []
        self.chosen: weather.Place | None = None
        layout = QVBoxLayout(self)
        row = QHBoxLayout()
        self.name = QLineEdit()
        self.name.setPlaceholderText("City or town")
        self.name.returnPressed.connect(self.search)
        self.search_button = QPushButton("Search")
        self.search_button.setAutoDefault(False)
        self.search_button.clicked.connect(self.search)
        row.addWidget(self.name, 1)
        row.addWidget(self.search_button)
        layout.addLayout(row)
        self.results = QComboBox()
        self.results.setEnabled(False)
        layout.addWidget(self.results)
        self.note = QLabel("The name you search for goes to Open-Meteo, then the place's coordinates every 30 "
                           "minutes while the portal shows. Nothing else about you is sent.")
        self.note.setWordWrap(True)
        self.note.setStyleSheet(f"color:{muted(current_theme())};")
        layout.addWidget(self.note)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Cancel)
        self.use_button = buttons.addButton("Use this place", QDialogButtonBox.ButtonRole.AcceptRole)
        self.use_button.setEnabled(False)
        buttons.accepted.connect(self.use)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        self.job = UpdateChecker(self)
        self.job.finished.connect(self._found)
        self.job.failed.connect(self._search_failed)
        self.setMinimumWidth(520)

    def search(self) -> None:
        name = self.name.text().strip()
        fetch = self.fetch

        def find() -> list[weather.Place] | weather.WeatherError:
            try:
                return weather.search(name, fetch)
            except weather.WeatherError as exc:
                return exc
        if name and self.job.start(find):
            self.search_button.setEnabled(False)
            self.note.setText(f"Looking for {name}…")

    def _search_failed(self, error: BaseException) -> None:
        """The search raised (it is in the portal's log): said as Open-Meteo's own errors are."""
        self._found(weather.WeatherError(failure_text(error)))

    def _found(self, result: object) -> None:
        self.search_button.setEnabled(True)
        if isinstance(result, weather.WeatherError):
            self.note.setText(str(result))
            return
        self.places = list(result or [])
        self.results.clear()
        self.results.addItems([place.label for place in self.places])
        self.results.setEnabled(bool(self.places))
        self.use_button.setEnabled(bool(self.places))
        self.note.setText(f"{len(self.places)} found: choose one, then Use this place." if self.places else
                          "Nothing found by that name.")
        if self.places:
            self.results.setFocus()

    def use(self) -> None:
        if 0 <= self.results.currentIndex() < len(self.places):
            self.chosen = self.places[self.results.currentIndex()]
            self.accept()

    def done(self, result: int) -> None:  # Qt override: the search stops with the dialog
        self.job.stop(2000)
        super().done(result)


class ChangelogDialog(QDialog):
    """The changelog (owner, 29-11-2026): the Added, Fixed and Breaking entries of the portal and of each installed
    app, the portal first, then the apps with the newest change first."""

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setWindowTitle(f"{APP_NAME}: Changelog")
        layout = QVBoxLayout(self)
        self.view = QTextBrowser()
        layout.addWidget(self.view, 1)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.rejected.connect(self.close)
        layout.addWidget(buttons)
        self.resize(820, 680)

    def fill(self, sections: list[tuple[str, list[changelog.Entry]]]) -> None:
        """A heading per part, *sections* in their order, each with its entries."""
        grey = muted(current_theme())
        parts = []
        for title, entries in sections:
            parts.append(f"<h2>{escape(title)}</h2>")
            for entry in entries:
                kind, _, rest = entry.text.partition(" ")
                body = "<br><br>".join(escape(part) for part in rest.split("\n\n"))
                parts.append(f"<p><span style='color:{grey};'>{escape(entry.stamp)}</span><br>"
                             f"<b>{escape(kind)}</b> {body}</p>")
        self.view.setHtml("".join(parts))


class WallpaperDialog(QDialog):
    """The Wallpaper picker (owner, 14-12-2026): the pictures in the Wallpapers folder one at a time, a preview of
    WALLPAPER_PREVIEW with its name, ◀ ▶ (Left and Right, on the controller too) for the one before or after, and a
    click on the preview (A) to apply it after Apply this wallpaper? A picture that breaks the rules says why and
    cannot be applied, the current one says so. Open folder shows the folder in the file manager."""

    applied = pyqtSignal(Path)
    open_folder = pyqtSignal()

    def __init__(self, folder: Path, current: Path | None = None, parent: QWidget | None = None):
        super().__init__(parent)
        self.setWindowTitle(f"{APP_NAME}: Wallpapers")
        self.folder, self.current = folder, current
        self.pictures: list[Path] = []
        self.index = 0
        layout = QVBoxLayout(self)
        self.preview = QToolButton()
        self.preview.setIconSize(WALLPAPER_PREVIEW)
        self.preview.setFixedSize(WALLPAPER_PREVIEW + QSize(8, 8))
        self.preview.setToolTip("Click to apply this wallpaper.")
        self.preview.clicked.connect(self.ask)
        layout.addWidget(self.preview, 0, Qt.AlignmentFlag.AlignHCenter)
        row = QHBoxLayout()
        self.back_button = QPushButton("◀")
        self.back_button.setToolTip("The picture before. Left does the same.")
        self.next_button = QPushButton("▶")
        self.next_button.setToolTip("The next picture. Right does the same.")
        for button, step in ((self.back_button, -1), (self.next_button, 1)):
            button.setFixedWidth(STEP_BUTTON)
            button.setAutoDefault(False)
            button.clicked.connect(lambda _=False, s=step: self.step(s))
        self.name = QLabel()
        self.name.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.name.setStyleSheet("font-weight:700;")
        row.addWidget(self.back_button)
        row.addWidget(self.name, 1)
        row.addWidget(self.next_button)
        layout.addLayout(row)
        self.hint = QLabel()
        self.hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.hint.setWordWrap(True)
        self.hint.setStyleSheet(f"color:{muted(current_theme())};")
        layout.addWidget(self.hint)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        self.folder_button = buttons.addButton("Open folder", QDialogButtonBox.ButtonRole.ActionRole)
        self.folder_button.setToolTip(f"Open {private(str(folder))} in the file manager, to add your own pictures.")
        self.folder_button.setAutoDefault(False)
        self.folder_button.clicked.connect(self.open_folder)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        for key, step in ((Qt.Key.Key_Left, -1), (Qt.Key.Key_Right, 1)):
            shortcut = QShortcut(QKeySequence(key), self)
            shortcut.activated.connect(lambda s=step: self.step(s))
        self.fill()

    def fill(self) -> None:
        """The folder read again, on the current wallpaper when it is there, else on the first picture."""
        self.pictures = wallpaper.pictures(self.folder)
        self.index = self.pictures.index(self.current) if self.current in self.pictures else 0
        self.show_picture()
        self.preview.setFocus()

    def step(self, step: int) -> None:
        """The picture *step* places on, round the end."""
        if self.pictures:
            self.index = (self.index + step) % len(self.pictures)
            self.show_picture()

    def arrow(self, direction: str) -> None:
        """Left or right on the controller: the picture before or after (other dialogs move the focus)."""
        self.step(-1 if direction == "left" else 1)

    def show_picture(self) -> None:
        many = len(self.pictures) > 1
        self.back_button.setEnabled(many)
        self.next_button.setEnabled(many)
        if not self.pictures:
            self.preview.setIcon(QIcon())
            self.preview.setEnabled(False)
            self.name.setText("No pictures")
            self.hint.setText(f"Put PNG, JPEG or WebP pictures in {private(str(self.folder))}.")
            return
        path = self.pictures[self.index]
        reader = QImageReader(str(path))
        reader.setScaledSize(reader.size().scaled(WALLPAPER_PREVIEW, Qt.AspectRatioMode.KeepAspectRatio))
        reason = wallpaper.problem(path)
        self.preview.setIcon(QIcon() if reason else QIcon(QPixmap.fromImage(reader.read())))
        self.name.setText(f"{path.name}   {self.index + 1} of {len(self.pictures)}")
        self.preview.setEnabled(not reason and path != self.current)
        self.hint.setText(reason or ("This is the wallpaper now." if path == self.current else
                                     "Click the picture or press A to apply it. ◀ ▶ or left and right for the next."))

    def ask(self) -> None:
        """Apply this wallpaper? for the picture shown; Yes applies it."""
        if not self.pictures:
            return
        path = self.pictures[self.index]
        answer = QMessageBox.question(self, APP_NAME, f"Apply this wallpaper?\n\n{path.name} goes behind the "
                                      "portal.\nThe portal keeps its own copy of it.",
                                      QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if answer == QMessageBox.StandardButton.Yes:
            self.applied.emit(path)


PORTAL_TOUR_URL = SUITE_MANUAL_URL + "portal-tour/"     # the wiki's Portal Tour page
PORTAL_TOUR_VIDEO_URL = SUITE_MANUAL_URL + "videos/portal-tour.mp4"     # its video, which the portal plays itself


class MainWindow(QMainWindow):
    def __init__(self, entries: list[AppEntry], sources: Sources, records: Records,
                 portal_check: Callable[[], ReleaseInfo] | None = None, local_build: Path | None = None,
                 desktop: Path | None = None, menu: Path | None = None, parent: QWidget | None = None,
                 installed: Path | None = None, launch: Callable[[list[str]], bool] | None = None,
                 sounds: audio.Sounds | None = None, gamepad: Gamepad | None = None, build: str | None = None,
                 weather_fetch: weather.Fetch | None = None, raiser: kwin.Raiser | None = None,
                 mouse: pointer.VirtualMouse | None = None, music_player: music.Player | None = None):
        """*portal_check* returns the newest portal release (run once, off the GUI thread); None: no check. *build*
        is the sha256 of the tarball this portal was installed from (portal_update.running_build), "" when not
        known, None from a checkout: a release built again under this portal's own version is offered when it
        differs.
        *local_build* is the suite checkout this portal runs from or was installed from: a banner says so.
        *desktop* and *menu* are the Desktop folder and the app menu entries' folder (default: the user's).
        *installed* is where the installed portal is (installed_copy()): a newer one there offers a restart; None: no
        check. *launch* starts a program detached (default QProcess.startDetached; tests pass a fake). *sounds* and
        *gamepad* are the portal's sound player and controller reader, *weather_fetch* asks Open-Meteo, *raiser* brings
        a running app to the front and *mouse* is the touchpad's pointer (tests pass fakes)."""
        super().__init__(parent)
        self.entries = entries
        self.desktop = desktop or desktop_icons.desktop_dir()
        self.menu = menu or desktop_icons.menu_dir()
        self.sources = sources
        self.records = records
        self.build = build
        self.pending: Pending | None = None
        self.exit_confirmed = False                     # the exit was decided already: close without asking
        self.progress_timer = QTimer(self)              # while a release downloads: its size on the tile
        self.progress_timer.setInterval(PROGRESS_MS)
        self.progress_timer.timeout.connect(self.refresh)
        self.worker = UpdateChecker(self)               # generic: runs one job off the GUI thread
        self.worker.finished.connect(self._prepared)
        self.worker.failed.connect(self._prepare_failed)
        self._job: tuple[AppEntry, str] | None = None
        self._withdrawal_tried: set[str] = set()        # withdrawn apps the portal tried to remove this time
        self.portal_update: PortalUpdate | None = None  # a newer portal release, or a new build of this version
        self.portal_stage = ""                          # its own update: "download", "install" or "" (none runs)
        self.portal_exit: Path | None = None            # the exit file of its install.sh's terminal
        self.portal_fetcher = UpdateChecker(self)       # downloads and checks it off the GUI thread
        self.portal_fetcher.finished.connect(self._portal_fetched)
        self.portal_fetcher.failed.connect(self._portal_fetch_failed)
        self.batch: list[AppEntry] | None = None        # Install all updates: the apps still to go; None: no batch
        self.batch_what = "updates"                     # the batch's word: "updates" or "apps" (Install all apps)
        self.batch_button: SymbolButton | None = None   # the symbol that shows the batch's progress
        self.batch_size = 0
        self.batch_failed: list[str] = []
        self.settings = open_settings(INFO, self)
        self.sounds = sounds or audio.Sounds()
        self.sounds.enabled = self.settings.value(SOUND_KEY, True, type=bool)
        self.music = music_player or music.Player()     # the background music, with a switch of its own
        self.music_on = self.settings.value(MUSIC_KEY, True, type=bool)
        self.music.set_track(music.track())
        self.tour: tour.TourPlayer | None = None
        self.gamepad = gamepad or Gamepad(self)
        self.keyboard = keyboard.OnScreenKeyboard()                       # R3 (tests give it a fake bus)
        self.gamepad.action.connect(self._gamepad_action)
        self.active_since = 0.0                         # when the portal last got the focus (BACK_GRACE_S)
        QApplication.instance().applicationStateChanged.connect(self._focus_changed)
        self.mouse = mouse or pointer.VirtualMouse()                     # made at the first touch
        self.gamepad.pointer_moved.connect(self._pointer_moved)
        self.gamepad.pointer_pressed.connect(self._pointer_pressed)
        self.raiser = raiser or kwin.Raiser()
        self.started: dict[str, subprocess.Popen] = {}  # each launch command: the process the portal started for it
        self.weather_fetch = weather_fetch or weather.http_fetch(INFO.user_agent)
        self.place = weather.Place.from_json(self.settings.value(PLACE_KEY, "", type=str))
        self.weather: weather.Weather | None = None
        self.weather_error = ""
        self.weather_at = ""                            # when the weather shown came: "14:32"
        self.weather_skipped = False                    # a time to ask came while the portal was minimized
        self.intro: Intro | None = None
        self.started_up = False                         # start_up() ran and the window is not closing
        self.installed = installed
        self.launch = launch or (lambda argv: QProcess.startDetached(argv[0], argv[1:])[0])
        self.setWindowTitle(INFO.display_name)
        self.resize(1600, 900)                          # the portal runs fullscreen; this when it is not

        # A tile each: an app's, or one per quickfix of an app made of quickfixes (AppEntry.tiles); its state by its key.
        self.tile_entries = [tile for entry in entries for tile in entry.tiles()]
        self.by_key = {entry.key: entry for entry in entries}
        self.states: dict[str, AppState] = {tile.tile: AppState(tile) for tile in self.tile_entries}
        self.big = BigPicture(self.tile_entries, CATEGORIES, CATEGORY_HINTS, STAGE_BADGE, STAGE_NOTE)
        self.big.set_veil(self.transparency())
        self.big.open_requested.connect(self._open_tile)
        self.big.menu_requested.connect(self._tile_menu)
        self.big.update_banner.clicked.connect(self.portal_update_action)
        self.big.wiki_requested.connect(self.open_wiki)
        self.big.website_requested.connect(self.open_website)
        self.big.changelog_requested.connect(self.show_changelog)
        self.changelog_window: ChangelogDialog | None = None
        self.big.tour_requested.connect(self.open_tour)
        self.big.weather_requested.connect(self.open_weather)
        self.big.dashboard_requested.connect(self.open_dashboard)
        self.big.bar.currentChanged.connect(self._category_changed)
        self.big.notice.clicked.connect(self._notice_menu)
        self.big.installEventFilter(self)               # the intro follows its size
        self.setCentralWidget(self.big)
        # Escape closes the portal (owner, 01-11-2026), as B does; a menu or a question takes it first, and during
        # the intro it skips the intro.
        self.escape_shortcut = QShortcut(QKeySequence(Qt.Key.Key_Escape), self, self._escape_key)
        self.action_shortcuts = {QShortcut(QKeySequence(key), self, self._action_key): action
                                 for key, action in ACTION_KEYS.items()}      # a bound method: no lambda keeps self
        if local_build is not None:
            self.big.set_banner(f"Local build: this portal comes from the checkout {local_build}, "
                                "not from a published release.")
        source = ("Development: apps install from the local checkout " + str(sources.checkout) if sources.local
                  else "Apps are installed from the releases pinned by this portal version and verified using checksums.")
        self.source_text = source
        released = changelog.release_stamp(changelog.read(ROOT / "CHANGELOG"), __version__)
        self.big.set_about(f"<p><b>{APP_NAME} {__version__}</b>" + (f" · {released}" if released else "")
                           + f" · core {CORE_VERSION}"
                           + (f"<br>{escape(STAGE_NOTE)}" if STAGE else "") + f"</p><p>{escape(source)}</p>")

        # The title row's orange button: a restart into a portal installed while this one runs (a newer portal release
        # on GitHub is the orange banner beside the category strip).
        self.restart_button = QPushButton()
        self.restart_button.setStyleSheet(f"color:{RED}; font-weight:700; font-size:{RESTART_FONT}px;")
        self.restart_button.clicked.connect(self.restart_portal)
        self.restart_button.hide()
        self.big.add_title_widget(self.restart_button)

        self.refresh_button = SymbolButton(glyphs.refresh, "Refresh: look again at which apps are installed.")
        self.refresh_button.clicked.connect(self._on_refresh)
        self.sysinfo_button = SymbolButton(glyphs.chip, "Sys info: hardware, memory, drives and OS, as the system "
                                           "reports them.")
        self.sysinfo_button.clicked.connect(self.show_sysinfo)
        self.sysinfo_window: SysInfoDialog | None = None
        self.apps_button = SymbolButton(glyphs.install_apps)                 # the counts in the tooltips (owner,
        self.apps_button.clicked.connect(self.install_missing)               # 01-11-2026)
        self.updates_button = SymbolButton(glyphs.install_updates)
        self.updates_button.clicked.connect(self.install_all)
        self.settings_button = SymbolButton(glyphs.menu, "Settings: Desktop icons, sound, music, theme, wallpaper, clock, "
                                            "weather, touchpad and start at login. The ☰ button on the controller opens them too.")
        self.settings_button.clicked.connect(self.toggle_settings)
        self.close_button = SymbolButton(glyphs.close, "Exit: close the portal. B on the controller and Escape close "
                                         "it too.")
        self.close_button.clicked.connect(self.exit_portal)
        # Left of the close symbol (owner, 25-11-2026): the portal hides in the system tray, its icon there brings it
        # back. The tray icon shows only while the portal is hidden.
        self.minimize_button = SymbolButton(glyphs.minimize, "Minimize: hide the portal in the system tray. Click "
                                            "its icon there to bring it back.")
        self.minimize_button.clicked.connect(self.hide_to_tray)
        self.tray: QSystemTrayIcon | None = None       # made on the first minimize
        self.tray_fullscreen = True                     # how the window comes back from the tray
        # The shortcuts (owner, 12-11-2026): programs outside the suite, started from the header (shortcuts.py).
        self.files_button = SymbolButton(glyphs.folder, "Files: open the file manager on your home folder.")
        self.steam_button = SymbolButton(glyphs.steam, "Steam: open Steam.")
        self.discord_button = SymbolButton(glyphs.discord, "Discord: open Discord in a maximized window of Brave "
                                           "Browser, which must be installed as a Flatpak.")
        self.youtube_button = SymbolButton(glyphs.youtube, "YouTube: open YouTube in a maximized window of Brave "
                                           "Browser, which must be installed as a Flatpak.")
        self.twitch_button = SymbolButton(glyphs.twitch, "Twitch: open Twitch in a maximized window of Brave "
                                          "Browser, which must be installed as a Flatpak.")
        self.github_button = SymbolButton(glyphs.github, "GitHub: open github.com in your browser.")
        self.bluetooth_button = SymbolButton(glyphs.bluetooth, "Bluetooth: open the desktop's Bluetooth settings.")
        self.network_button = SymbolButton(glyphs.network, "Network: open the desktop's network settings.")
        self.volume_button = SymbolButton(glyphs.volume, "Volume: open the desktop's sound settings.")
        self.screen_button = SymbolButton(glyphs.screen, "Screen: open the desktop's display settings.")
        self.screenshot_button = SymbolButton(glyphs.camera, "Screenshot: open the desktop's screenshot app.")
        # In the row's order: Files before Steam (owner, 12-11-2026), Discord after Steam (owner, 25-11-2026),
        # Twitch after YouTube (owner, 25-11-2026), GitHub after them (owner, 18-11-2026), Screenshot last, before
        # the changelog (owner, 02-12-2026)
        self.shortcuts = {self.files_button: "files", self.steam_button: "steam", self.discord_button: "discord",
                          self.youtube_button: "youtube", self.twitch_button: "twitch",
                          self.github_button: "github", self.bluetooth_button: "bluetooth",
                          self.network_button: "network",
                          self.volume_button: "sound", self.screen_button: "display",
                          self.screenshot_button: "screenshot"}
        for button in self.shortcuts:
            button.clicked.connect(self._shortcut_clicked)      # a bound method: no lambda keeps self
        self.icons_box = TogglePill(
            "Icons on Desktop", "On: every installed app gets an icon on the Desktop. Off: only the portal's icon and "
            "the shortcuts you added are there, and you start the apps from here. The apps stay in the app menu either "
            "way. Click to switch.",
            self.settings.value(DESKTOP_ICONS_KEY, False, type=bool))
        self.icons_box.toggled.connect(self._show_icons)
        self.sound_tip = ("The sound of the intro when the portal opens, and a short one for each action. Click to "
                          "switch.")
        self.sound_box = TogglePill("Sound", self.sound_tip, self.sounds.enabled)
        self.sound_box.toggled.connect(self._set_sound)
        self.music_tip = ("Music that plays quietly, over and over, while the portal is in front. It has its own "
                          "switch, apart from Sound: either can be off while the other is on. Click to switch.")
        self.music_box = TogglePill("Music", self.music_tip, self.music_on)
        self.music_box.toggled.connect(self._set_music)
        self.track_pill = HeaderPill("Built-in", "Music track")
        self.track_pill.clicked.connect(self._track_menu)
        self.theme_pill = HeaderPill(THEMES[theme_name()].label, "Theme switcher",
                                     "The look of every app in the suite. Click for the next theme: the portal "
                                     "shows it at once, each app the next time it starts.")
        self.theme_pill.clicked.connect(self._next_theme)
        self.wallpaper_pill = HeaderPill("None", "Wallpaper")
        self.wallpaper_pill.clicked.connect(self._wallpaper_menu)
        # Particles (owner, 14-12-2026): falling orange particles behind the view, in Gunmetal without a wallpaper
        self.particles_on = self.settings.value(PARTICLES_KEY, False, type=bool)
        self.particles_box = TogglePill("Particles", PARTICLES_TIP, self.particles_on)
        self.particles_box.toggled.connect(self._set_particles)
        # Particles II (owner, 16-12-2026): they follow the controller's motion; one of the two is on at a time
        self.drift_on = self.settings.value(DRIFT_KEY, False, type=bool)
        self.drift_box = TogglePill("Particles II", DRIFT_TIP, self.drift_on)
        self.drift_box.toggled.connect(self._set_drift)
        self.big.drift.motion = self.gamepad.turning
        self.clock_pill = HeaderPill("12 h", "Clock")
        self.clock_pill.clicked.connect(self._clock_menu)
        self.weather_pill = HeaderPill("None", "Weather")
        self.weather_pill.clicked.connect(self._weather_menu)
        self.touch_pill = HeaderPill("100 %", "Touchpad")
        self.touch_pill.clicked.connect(self._next_touch_speed)
        # Start at login (owner, 14-12-2026, as Steam's Big Picture Mode): the autostart entry itself is the setting
        self.login_box = TogglePill(
            "Start at login", "On: the portal opens fullscreen when you log in to the desktop. Click to switch.",
            autostart.enabled())
        self.login_box.toggled.connect(autostart.set_enabled)
        # The settings have a page of their own behind ☰ (owner, 04-11-2026, as the earlier implementation's portal);
        # what acts on the apps stays in the header, as big symbols (owner, 05-11-2026), ☰ at the top right, and
        # the close symbol in the corner itself (owner, 12-11-2026), minimize left of it (owner, 25-11-2026).
        self.shortcut_buttons = list(self.shortcuts)
        self.header_buttons = [self.refresh_button, self.sysinfo_button, self.apps_button, self.updates_button,
                               *self.shortcut_buttons]
        self.big.place_symbols(self.header_buttons, [self.settings_button, self.minimize_button, self.close_button])
        self.status = status.Status()
        self.loads = self.status.loads()                # the first line at once, the load from the next sample
        self.loads_at = time.monotonic()
        self.status_timer = QTimer(self)                # the clock every second, the loads every STATUS_MS
        self.status_timer.setInterval(CLOCK_MS)
        self.status_timer.timeout.connect(self.show_status)
        self.status_timer.start()
        self._show_clock()
        # The devices' batteries left of ☰ (owner, 22-11-2026): read from UPower every BATTERY_MS (batteries.py)
        self.battery_timer = QTimer(self)
        self.battery_timer.setInterval(batteries.BATTERY_MS)
        self.battery_timer.timeout.connect(self.show_batteries)
        self.battery_timer.start()
        self.show_batteries()
        self.weather_timer = QTimer(self)
        self.weather_timer.setInterval(weather.INTERVAL_S * 1000)
        self.weather_timer.timeout.connect(self.update_weather)
        self.weather_job = UpdateChecker(self)
        self.weather_job.finished.connect(self._weather_came)
        self.weather_job.failed.connect(self._weather_failed)
        self.setting_pills = [self.icons_box, self.sound_box, self.music_box, self.track_pill, self.theme_pill,
                              self.wallpaper_pill, self.particles_box, self.drift_box, self.clock_pill,
                              self.weather_pill, self.touch_pill, self.login_box]
        self.big.place_settings(self.setting_pills)

        self._show_sound()
        self._show_music()
        self._show_wallpaper()
        self._show_weather()
        self.update_weather()
        self._show_touch_speed()
        self.poll = QTimer(self)
        self.poll.setInterval(POLL_MS)
        self.poll.timeout.connect(self._check_pending)
        self.portal_poll = QTimer(self)                 # the portal's own install.sh, in its terminal
        self.portal_poll.setInterval(POLL_MS)
        self.portal_poll.timeout.connect(self._check_portal_install)
        self.marked: list[tuple[AppEntry, str]] = []
        self.notice_lines: list[tuple[str, str]] = []       # the notice's menu: the app's key, its line
        self.refresh()
        self.portal_checker = UpdateChecker(self)
        self.portal_checker.finished.connect(self._portal_checked)
        self.portal_checker.failed.connect(self._portal_check_failed)
        if portal_check is not None:
            self.portal_checker.start(portal_check)
        QTimer.singleShot(0, self.settle_icons)          # once the window shows: it may ask
        QTimer.singleShot(0, self.remove_withdrawn)
        self._last_press = -1                           # the mouse press that sounded: once as it goes up the parents
        QApplication.instance().installEventFilter(self)    # the short sound on a key or a click (_input_sound)

    # ------------------------------------------------------------------------------------------- layout
    def show_app(self, key: str) -> None:
        """Open the category of the app and put the focus on its tile: a line of the notice."""
        self.big.show_app(key)

    def eventFilter(self, watched, event) -> bool:
        kind = event.type()
        if kind in (QEvent.Type.KeyPress, QEvent.Type.MouseButtonPress) and event.spontaneous():
            self._input_sound(watched, event)
        elif self.intro is not None and watched is self.big and kind == QEvent.Type.Resize:
            self.intro.setGeometry(self.big.rect())
        return super().eventFilter(watched, event)

    # ------------------------------------------------------------------------------------------- sound
    def _input_sound(self, watched, event) -> None:
        """The short sound on a key that acts or a click on something that acts, in the portal or one of its menus
        and questions: the same as a controller's button, for a mouse, a keyboard and a controller Steam turns into
        keys. Only what the user did (spontaneous): the keys _gamepad_action sends to a menu have sounded already.
        Silent while the intro plays: the press that skips it stays silent, as the controller's button does."""
        if self.intro is not None or not isinstance(watched, QWidget) or not self._mine(watched):
            return
        if event.type() == QEvent.Type.KeyPress:
            key = event.key()
            if event.isAutoRepeat() or key not in SOUND_KEYS:
                return
            if isinstance(QApplication.focusWidget(), TEXT_INPUTS) and key not in TYPING_KEYS:
                return                                  # typing in a text field
            self.sounds.play(audio.ACTION)
            return
        if event.button() not in (Qt.MouseButton.LeftButton, Qt.MouseButton.RightButton):
            return
        if event.timestamp() == self._last_press:      # the same press, handed on to a parent
            return
        if self._clickable(watched, event.globalPosition().toPoint()):
            self._last_press = event.timestamp()
            self.sounds.play(audio.ACTION)

    def _mine(self, widget: QWidget) -> bool:
        """Whether *widget* is the portal's: in its window, or in a menu or a question it opened."""
        while widget is not None:
            if widget is self:
                return True
            widget = widget.parentWidget()
        return False

    @staticmethod
    def _clickable(widget: QWidget, where) -> bool:
        """Whether a press at *where* (global) on *widget* acts: a tile, a pill, a button, a category or an entry of a
        menu, not the empty room around them or a pill that only shows."""
        while widget is not None:
            if isinstance(widget, QMenu):
                action = widget.actionAt(widget.mapFromGlobal(where))
                return action is not None and action.isEnabled() and not action.isSeparator()
            if isinstance(widget, QTabBar):
                return widget.tabAt(widget.mapFromGlobal(where)) >= 0
            if isinstance(widget, (QAbstractButton, QComboBox)):
                return widget.isEnabled()
            if isinstance(widget, Pill):
                return widget.isEnabled() and widget.focusPolicy() != Qt.FocusPolicy.NoFocus
            if widget.isWindow():
                return False
            widget = widget.parentWidget()
        return False

    def _key_sound(self) -> None:
        """A shortcut's key (Escape, U, S, K, M): the short sound, but not when it skips the intro."""
        if self.intro is None:
            self.sounds.play(audio.ACTION)

    # ------------------------------------------------------------------------------------------- state
    def busy(self) -> bool:
        return self.pending is not None or self._job is not None or bool(self.portal_stage)

    def downloading(self) -> bool:
        return self._job is not None or self.portal_stage == "download"

    def terminal_open(self) -> bool:
        """An install, uninstall or portal update runs in a terminal the portal opened."""
        return self.pending is not None or self.portal_stage == "install"

    def refresh(self) -> None:
        marked: list[tuple[AppEntry, str]] = []
        for entry in self.entries:
            busy, action = "", ""
            if self._job and self._job[0] is entry:
                action = self._job[1]
                busy = f"Downloading…{self.downloaded_text(entry)}" if not self.sources.local else "Preparing…"
            elif self.pending and self.pending.entry is entry:
                action = self.pending.action
                busy = "Installing…" if action == "install" else "Removing…"
            shown = [tile.show_state(is_installed(entry), self.records.get(entry.key), busy,
                                     from_checkout=self.sources.local, removing=action == "uninstall")
                     for tile in self.tile_states(entry)]
            state = shown[0] if shown else ""
            if state:
                marked.append((entry, state))
        self.marked = marked
        self.show_notice(marked)
        self.show_dashboard()
        self.show_counts()
        self.check_installed()
        self.show_update_banner()

    def tile_states(self, entry: AppEntry) -> list[AppState]:
        """The states of an app's tiles: its own, or one per quickfix."""
        return [self.states[tile.tile] for tile in entry.tiles() if tile.tile in self.states]

    def state_of(self, entry: AppEntry) -> AppState:
        """The state of the tile *entry* is (an app's, or one quickfix's); for an app made of quickfixes, its first."""
        return self.states.get(entry.tile) or self.tile_states(entry)[0]

    def app_of(self, entry: AppEntry) -> AppEntry:
        """The app a tile belongs to: what is installed, updated and recorded."""
        return self.by_key.get(entry.key, entry)

    def downloaded_text(self, entry: AppEntry) -> str:
        """How much of the release has come in: " 40 MB", or "" before the first bytes (the part file the download
        writes, sources.prepare)."""
        try:
            size = (self.sources.work / f".{entry.tag}.part" / entry.asset).stat().st_size
        except OSError:
            return ""
        return f" {size / 1_000_000:.0f} MB" if size else ""

    def show_counts(self) -> None:
        """The installed apps (installed / listed, a withdrawn app not counted), the Install all updates symbol
        (enabled when the notice names any, how many on its badge; during its batch, which one of how many) and the
        Install all apps symbol."""
        listed = [entry for entry in self.entries if not entry.withdrawn]
        installed = sum(is_installed(entry) for entry in listed)
        self.big.set_installed(f"{installed}/{len(listed)} installed", f"{installed} of the {len(listed)} apps in "
                               "this portal are installed.")
        if self.batch is not None and self.batch_button is self.updates_button:
            self._show_batch()
        else:
            count = len(self.marked)
            self.updates_button.set_badge(str(count) if count else "")
            self.updates_button.setToolTip("Install all updates. " + ((
                f"Click to install {'all ' * (count > 1)}{count} the notice names (updates and reinstalls), one after "
                "the other. When an installer asks for your password, the next one waits "
                "until you typed it in its terminal and it has ended.") if count else
                "No updates: every installed app is the version this portal pins."))
            self.updates_button.setEnabled(bool(count) and not self.busy())
        self._show_apps_button()

    def _show_batch(self) -> None:
        """The batch's progress, on its symbol's badge: Install all updates or Install all apps."""
        assert self.batch is not None and self.batch_button is not None
        done = self.batch_size - len(self.batch)
        self.batch_button.set_badge(f"{done}/{self.batch_size}", BLUE)
        self.batch_button.setToolTip(
            f"Installing {self.batch_what[:-1]} {done} of {self.batch_size}, each in its own terminal. When one asks "
            "for your password, type it there: the next one starts when it has ended.")
        self.batch_button.setEnabled(False)

    def shown_category(self) -> str:
        """The category that is open."""
        return self.big.current_category()

    def _category_changed(self, _index: int) -> None:
        # A bound method, not a lambda over self: a lambda would keep the window in a reference cycle, alive until
        # the interpreter's shutdown, where Qt is gone already (tools/portal_screenshot.py crashed at exit).
        self._show_apps_button()

    def _show_apps_button(self) -> None:
        """The Install all apps symbol: enabled when the open category has apps not installed yet (how many, in its
        tooltip), disabled when every app of the category is installed; during its batch, which one of how many."""
        if self.batch is not None and self.batch_button is self.apps_button:
            self._show_batch()
            return
        category = self.shown_category()
        label = CATEGORIES.get(category, category)
        count = len(self.missing(category))
        if count:
            tip = (f"Install all apps. Click to install {'all ' * (count > 1)}{count} app{'s' * (count != 1)} on {label} not installed "
                   "yet, one after the other, each in its own terminal. When an installer asks for your password, the "
                   "next one waits until you typed it there and it has ended.")
        else:
            tip = f"Install all apps. Every app on {label} is installed."
        self.apps_button.set_badge("")
        self.apps_button.setToolTip(tip)
        self.apps_button.setEnabled(bool(count) and not self.busy())

    def missing(self, category: str) -> list[AppEntry]:
        """Install all apps: the listed apps of *category* that are not installed."""
        return [entry for entry in self.entries if entry.category == category and not entry.withdrawn
                and not is_installed(entry)]

    def outside_updates(self) -> list[tuple[AppEntry, upstream.Outside]]:
        """Updates outside the suite that an installed app can install now, as the apps last recorded them
        (ps5_core.upstream), in the order of the tiles."""
        recorded = upstream.read_all()
        return [(entry, outside) for entry in self.entries if entry.key in recorded and is_installed(entry)
                for outside in recorded[entry.key]]

    def show_notice(self, marked: list[tuple[AppEntry, str]]) -> None:
        """The orange notice beside the installed count: how many apps have an update or need a reinstall; its menu
        names each one, and choosing one goes to its tile. On each category's name the number of them on it. An
        update outside the suite that an installed app can install now is on the app's tile (owner, 02-12-2026: its
        orange notice is gone)."""
        updates = sum(state == "update" for _, state in marked)
        reinstalls = len(marked) - updates
        self.notice_lines = []
        for entry, state in marked:
            where = f" ({CATEGORIES[entry.category]})" if entry.category in CATEGORIES else ""
            what = (f"update to v{entry.version}, installed {installed_from(self.records.get(entry.key))}"
                    if state == "update" else "reinstall needed, its version is unknown")
            self.notice_lines.append((entry.key, f"{entry.short or short_name(entry.name)}{where}: {what}"))
        count = ", ".join([f"{updates} update{'s' if updates != 1 else ''}"] * bool(updates)
                          + [f"{reinstalls} reinstall{'s' if reinstalls != 1 else ''}"] * bool(reinstalls))
        self.big.notice.set_notice(f"● {count}" if marked else "", (
            "Updates are apps whose installed version differs from the one this portal pins. Each has an orange dot in "
            "its icon, and Update in its menu installs the pinned version. Reinstalls are apps the portal did not "
            "install, so their version is unknown. They were installed by hand, or under an earlier name of the app. "
            "Each has an orange circular arrow in its icon, and Reinstall in its menu. Click to list them, then choose "
            "one to go to its tile.")
            if marked else "")
        for state in self.states.values():
            state.outside = ""
        for entry, update in self.outside_updates():
            for tile in self.tile_states(entry):
                tile.outside = f"{update.name} {update.latest} is out"
        counts: dict[str, int] = {}
        for entry, _ in marked:
            counts[entry.category] = counts.get(entry.category, 0) + 1
        self.big.set_counts(counts)
        self.big.sync(self.states)

    def notice_menu(self) -> QMenu:
        """The notice's list: each app with an update or a reinstall; choosing one goes to its tile."""
        return self._lines_menu(self.notice_lines)

    def _lines_menu(self, lines: list[tuple[str, str]]) -> QMenu:
        menu = QMenu(self)
        for key, line in lines:
            menu.addAction(self.states[key].icon, line).setData(("show", key, ""))
        menu.triggered.connect(self._menu_action)
        return menu

    def _notice_menu(self) -> None:
        self._show_menu(self.notice_menu(), self.big.notice)

    def _show_menu(self, menu: QMenu, under: QWidget) -> None:
        menu.exec(under.mapToGlobal(under.rect().bottomLeft()))
        menu.deleteLater()

    def _portal_check_failed(self, _error: BaseException) -> None:
        self._portal_checked(None)                      # in the log: no newer one

    def _portal_checked(self, result: object) -> None:
        """A newer portal release (newer pinned app versions come with it), or a new build of this version: the
        orange banner, on the intro too while it plays."""
        update = result if isinstance(result, PortalUpdate) else PortalUpdate(result) \
            if isinstance(result, ReleaseInfo) else None
        release = update.release if update else None
        if release is None or release.error or not release.version or not release.tag:
            return                                      # offline or no release yet: nothing to announce
        if version_tuple(release.version) < version_tuple(__version__):
            return
        new_build = version_tuple(release.version) == version_tuple(__version__)
        if new_build and not (self.build is not None and update.sha256 and update.sha256 != self.build):
            return                                      # this version, and the build this portal came from
        self.portal_update = update
        if self.intro is not None:
            self.intro.set_banner(INTRO_BANNER)
        self.show_update_banner()

    def update_available(self) -> bool:
        """A newer portal is out, and was not installed by hand meanwhile (that one offers the restart)."""
        return self.portal_update is not None and self.restart_button.isHidden()

    def portal_tooltip(self) -> str:
        update = self.portal_update
        assert update is not None
        release = update.release
        new_build = version_tuple(release.version) == version_tuple(__version__)
        what = (f"Portal {release.version}: a new build of this version" if new_build
                else f"Portal {release.version}: {update.summary()}" if update.summary()
                else f"Portal {release.version} is available")
        released = f" Released {release.published}." if release.published else ""
        if update.changes:
            brings = ("App updates come with the portal: once it is updated, the installed apps among these show "
                      f"Update.\n\n{update.details()}")
        elif update.changes == []:
            brings = "It pins the same app versions as this portal."
        else:
            brings = "A new portal version pins newer app versions."
        return (f"{what}.{released} {brings}\n\nPress Y, or click here, to update: the portal downloads it, checks "
                "it, runs its installer in a terminal (it asks for your password there) and starts again.")

    def show_update_banner(self) -> None:
        """The banner beside the category strip: while a newer portal is out, UPDATE_BANNER; while it downloads and
        installs, how far it is; else none."""
        if self.portal_stage == "download":
            size = self.portal_downloaded()
            self.big.update_banner.set_banner(f"DOWNLOADING THE UPDATE…{size}", "The portal's update downloads.")
        elif self.portal_stage == "install":
            self.big.update_banner.set_banner("INSTALLING THE UPDATE…", "The portal's installer runs in its terminal "
                                              "window; when it asks for your password, type it there. The portal "
                                              "starts again when it has ended.")
        elif self.update_available():
            self.big.update_banner.set_banner(UPDATE_BANNER, self.portal_tooltip())
        else:
            self.big.update_banner.set_banner("")

    def portal_work(self) -> Path:
        return self.sources.work.parent / "portal-update"

    def portal_downloaded(self) -> str:
        """How much of the portal's tarball has come in: " 40 MB", or "" before the first bytes."""
        tag = self.portal_update.release.tag if self.portal_update else ""
        try:
            size = (self.portal_work() / f"{tag}.tar.gz.part").stat().st_size
        except OSError:
            return ""
        return f" {size / 1_000_000:.0f} MB" if size else ""

    def portal_update_action(self) -> None:
        """Y or a click on the banner while a newer portal is out: its download and install. While an
        app is downloaded or installed it waits, and says so."""
        if not self.update_available() or self.portal_stage:
            return
        if self.busy():
            QMessageBox.information(self, APP_NAME, WAIT_UPDATE)
            return
        self.install_portal_update()

    def install_portal_update(self) -> None:
        """Download the newer portal and check it as an app's release (its sha256 from the release's SHA256SUMS),
        then run its install.sh in a terminal; when that ends well, the new portal starts (owner, 04-11-2026: as the
        earlier implementation's portal, no browser needed)."""
        update, download = self.portal_update, self.sources.download
        if update is None or download is None:
            return
        tag, want, work, repo = update.release.tag, update.sha256, self.portal_work(), self.sources.repo_url
        self.portal_stage = "download"
        self.progress_timer.start()
        self.refresh()

        def fetch() -> Path | Exception:
            try:
                return fetch_portal(download, repo, tag, work, want)
            except (SourceError, OSError) as exc:
                return exc
        self.portal_fetcher.start(fetch)

    def _portal_fetch_failed(self, error: BaseException) -> None:
        """The download raised (it is in the portal's log): said as an update that could not be prepared."""
        self._portal_fetched(RuntimeError(failure_text(error)))

    def _portal_fetched(self, result: object) -> None:
        if self.portal_stage != "download":
            return
        if self._job is None:                           # no app's download to count either
            self.progress_timer.stop()
        if isinstance(result, Exception) or result is None:
            self.portal_stage = ""
            QMessageBox.critical(self, APP_NAME, f"The portal's update could not be prepared:\n\n{result}")
            self.refresh()
            return
        folder = Path(result)
        exit_file = Path(tempfile.gettempdir()) / f"ps5-bazzite-portal-update-{uuid.uuid4().hex}.exit"
        try:
            launch_in_terminal(shell_line(folder, ("./install.sh",)), exit_file=exit_file, keep_open="on_error")
        except (RuntimeError, OSError) as exc:
            self.portal_stage = ""
            QMessageBox.critical(self, APP_NAME, f"Could not open a terminal for the portal's installer:\n\n{exc}"
                                 f"\n\nRun it by hand instead:\n{shell_line(folder, ('./install.sh',))}")
            self.refresh()
            return
        self.portal_stage, self.portal_exit = "install", exit_file
        self.portal_poll.start()
        self.refresh()

    def _check_portal_install(self) -> None:
        """The portal's install.sh ended: start the new portal; when it failed, its terminal shows why."""
        if self.portal_exit is None:
            self.portal_poll.stop()
            return
        try:
            status = self.portal_exit.read_text(encoding="utf-8").strip()
        except OSError:
            return                                      # still running
        self.portal_poll.stop()
        self.portal_exit.unlink(missing_ok=True)
        self.portal_exit, self.portal_stage = None, ""
        if status == "0":
            self.restart_portal()
            return
        self.refresh()
        QMessageBox.warning(self, APP_NAME, f"The portal's update ended with exit status {status or '?'}. Its "
                            "terminal window shows what happened; Y tries again.")

    def check_installed(self) -> None:
        """A newer portal installed while this one runs (its install.sh, in a terminal): this window still runs the
        old one, with the old pins, and starting the portal again only brings this window to the front. So offer to
        restart into the new one; not while an install or uninstall runs."""
        try:
            version = (self.installed / "VERSION").read_text(encoding="utf-8").strip() if self.installed else ""
        except OSError:
            version = ""
        if not version or version == __version__:
            self.restart_button.hide()
            return
        self.restart_button.setText(f"● Restart: portal {version} is installed")
        busy = self.busy()
        self.restart_button.setEnabled(not busy)
        self.restart_button.setToolTip(
            f"Portal {version} was installed while this window runs portal {__version__}. Restart to use it. "
            "Then you get its app versions, and the orange dot on the apps it updates."
            + ("\n\nAfter the install or uninstall that is running now." if busy else ""))
        self.restart_button.show()

    def restart_portal(self) -> None:
        """Start the portal again, after this one is gone (it allows one window), and close this one."""
        if self.busy():
            return
        launcher = bin_home() / APP_ID
        # The portal's own update replaced the folder this one was started in: a shell started there says it
        # cannot read its current directory. The launcher's folder is still there.
        try:
            os.chdir(launcher.parent)
        except OSError:
            pass
        if not self.launch(["sh", "-c", 'sleep 1; exec "$0"', str(launcher)]):
            QMessageBox.warning(self, APP_NAME, f"The portal could not be started again ({launcher}). Close this "
                                "window and start it from the app menu.")
            return
        self.close()
        QCoreApplication.quit()

    def show_status(self) -> None:
        """The status on the right of the symbols: the clock every CLOCK_MS, the loads sampled every STATUS_MS;
        none while the portal is minimized or hidden, so it costs nothing behind a game."""
        if self.isMinimized() or not self.isVisible():
            return
        now = time.monotonic()
        if now - self.loads_at >= STATUS_MS / 1000 - 0.1:
            self.loads, self.loads_at = self.status.loads(), now
        self.big.set_status(self.loads, status.clock_text(style=self.clock_style()))

    def show_batteries(self) -> None:
        """A battery left of ☰ for each connected device with one; none read while the portal is minimized or in
        the tray."""
        if not self.isMinimized() and not self.in_tray():
            self.big.set_batteries(batteries.read())

    # -------------------------------------------------------------------------------------------- the tray
    def hide_to_tray(self) -> None:
        """The minimize symbol: the portal hides, and its icon in the system tray brings it back. A desktop without
        a system tray gets a plain minimize to its taskbar."""
        if not QSystemTrayIcon.isSystemTrayAvailable():
            self.showMinimized()
            return
        if self.tray is None:
            self.tray = QSystemTrayIcon(QApplication.windowIcon(), self)
            self.tray.setToolTip(f"{APP_NAME}: click to show the portal.")
            self.tray.activated.connect(self._tray_activated)
            menu = QMenu(self)
            menu.addAction("Show the portal", self.show_from_tray)
            menu.addAction("Exit", self._exit_from_tray)
            self.tray.setContextMenu(menu)
        self.tray_fullscreen = self.isFullScreen()
        self.tray.show()
        self.hide()

    def in_tray(self) -> bool:
        """Whether the portal is hidden in the system tray."""
        return self.tray is not None and self.tray.isVisible()

    def _exit_from_tray(self) -> None:
        """Exit in the tray icon's menu: as the close symbol, and the application ends too, as a hidden window's
        close does not end it by itself."""
        if self.confirm_exit():
            self.exit_confirmed = True
            self.close()
            QCoreApplication.quit()

    def _tray_activated(self, reason) -> None:
        if reason in (QSystemTrayIcon.ActivationReason.Trigger, QSystemTrayIcon.ActivationReason.DoubleClick):
            self.show_from_tray()

    def show_from_tray(self) -> None:
        """The portal back from the tray, as it was: fullscreen or not, in front, the tray icon gone."""
        if self.tray_fullscreen:
            self.showFullScreen()
        else:
            self.showNormal()
        self.raise_()
        self.activateWindow()

    def showEvent(self, event) -> None:  # noqa: N802 (Qt override)
        """Shown again, from the tray or by a second launch: the tray icon goes, and what waited goes on."""
        super().showEvent(event)
        if self.tray is not None:
            self.tray.hide()
        if self.weather_skipped:
            self.update_weather()
        if self.started_up:                             # the first show comes before the intro
            self._sync_music()

    def hideEvent(self, event) -> None:  # noqa: N802 (Qt override)
        super().hideEvent(event)
        if self.started_up:                             # closing: the music stopped already
            self._sync_music()                          # in the tray: the music waits

    def changeEvent(self, event) -> None:  # noqa: N802 (Qt override)
        if event.type() == QEvent.Type.WindowStateChange and not self.isMinimized() and self.weather_skipped:
            self.update_weather()                       # restored: the weather skipped while it was minimized
        if event.type() == QEvent.Type.WindowStateChange and self.started_up:
            self._sync_music()                          # minimized: the music waits
        if event.type() == QEvent.Type.ActivationChange and self.isActiveWindow():
            self.check_installed()                      # back from the terminal that installed a new portal
            self.show_notice(self.marked)               # back from an app that checked its program's newest
        super().changeEvent(event)

    @staticmethod
    def open_wiki() -> None:
        """The wiki's home page, from the book beside the title."""
        QDesktopServices.openUrl(QUrl(SUITE_MANUAL_URL))

    @staticmethod
    def open_website() -> None:
        """The suite's website, from the globe beside the title."""
        QDesktopServices.openUrl(QUrl(WEBSITE_URL))

    def changelog_sections(self) -> list[tuple[str, list[changelog.Entry]]]:
        """The portal's changes, then each installed app's, from the release folder the portal kept for it; an app
        without such a folder (installed with the portal itself, or by hand) has none to show."""
        apps = []
        for key, record in self.records.tags().items():
            entry = self.by_key.get(key)
            if entry is None or not record or not is_installed(entry):
                continue
            folder = self.sources.work / (f"local-{key}" if is_local(record) else record)
            entries = changelog.changes(changelog.read(folder / "CHANGELOG"))
            if entries:
                apps.append((entry.name, entries))
        apps.sort(key=lambda section: section[1][0].when, reverse=True)
        return [(APP_NAME, changelog.changes(changelog.read(ROOT / "CHANGELOG"))), *apps]

    def show_changelog(self) -> None:
        """The changelog window, read again each time it opens."""
        if self.changelog_window is None:
            self.changelog_window = ChangelogDialog(self)
        self.changelog_window.fill(self.changelog_sections())
        self.changelog_window.show()
        self.changelog_window.raise_()
        self.changelog_window.activateWindow()

    def open_tour(self) -> None:
        """The Portal Tour, played over the portal (tour.py), from a click on the play symbol; its sound follows
        the Sound setting, and the portal's music waits until it closes. When it cannot be played here, the wiki's
        Portal Tour page opens in the browser."""
        self.tour = tour.TourPlayer(PORTAL_TOUR_VIDEO_URL, self.sounds.enabled and self.sounds.available(), self)
        self.tour.failed.connect(lambda _reason: QDesktopServices.openUrl(QUrl(PORTAL_TOUR_URL)))
        self.tour.finished.connect(self._sync_music)
        self.tour.start()
        self._sync_music()

    # ----------------------------------------------------------------------------------------- actions
    def _confirm_board_change(self, entry: AppEntry, action: str) -> bool:
        if not entry.changes_board:
            return True
        answer = QMessageBox.warning(
            self, APP_NAME, BOARD_WARNING.format(name=entry.name, action=action),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel, QMessageBox.StandardButton.Cancel)
        return answer == QMessageBox.StandardButton.Yes

    def settle_icons(self) -> None:
        """At start: ask the first time, when app icons are on the Desktop, whether to keep them; then, when they are
        switched off, remove the ones installers added since (an update of the portal puts Board Test's back)."""
        if not self.settings.contains(DESKTOP_ICONS_KEY):
            show = bool(desktop_icons.on_desktop(self.desktop, self.menu)) and QMessageBox.question(
                self, APP_NAME, "Keep the app icons on the Desktop?\n\nThe portal starts every app, so its own icon "
                "is enough. The apps stay in the app menu either way, and you can change this any time with the "
                "\"Icons on Desktop\" pill on the portal's Settings page (☰).",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.Yes) == QMessageBox.StandardButton.Yes
            self.settings.setValue(DESKTOP_ICONS_KEY, show)
            self.icons_box.blockSignals(True)
            self.icons_box.setChecked(show)
            self.icons_box.blockSignals(False)
        if not self.icons_box.isChecked():
            desktop_icons.remove(self.desktop, self.menu, self.kept_shortcuts())

    def _next_theme(self) -> None:
        """The theme pill: the next theme, for every app. The portal shows it at once and stays open (owner,
        14-11-2026: a click must show the theme, and must not close the portal); an app takes it the next time it
        starts."""
        names = list(THEMES)
        name = names[(names.index(theme_name()) + 1) % len(names)]
        save_theme_name(name)
        switch_theme(THEMES[name])
        self.big.restyle()
        self.big.sync(self.states)
        self.theme_pill.set_value(THEMES[name].label, self.theme_pill.toolTip())
        self._show_particles()

    def _show_wallpaper(self) -> None:
        shown = wallpaper.shown()
        self.big.set_picture(shown)
        self._show_particles()
        value, what = ("None", "No picture behind the portal. ") if shown is None else \
            ("Example", "The portal's example picture behind it. ") if wallpaper.current() is None else \
            ("Custom", "Your own picture behind the portal. ")
        if shown is not None:
            what += f"Transparency {self.big.veil} %. "
        self.wallpaper_pill.set_value(value, what + "Click to choose one from your Wallpapers folder, the example, "
                                      "or none, or to set its transparency. " + wallpaper.RULES)

    def transparency(self) -> int:
        """The wallpaper's transparency in %: how much of the theme's window color lies over it."""
        value = self.settings.value(VEIL_KEY, VEIL, type=int)
        return min(max(value, 0), VEIL_MAX)

    def set_transparency(self, percent: int) -> None:
        self.settings.setValue(VEIL_KEY, percent)
        self.big.set_veil(percent)
        self._show_wallpaper()

    def _transparency_action(self, menu: QMenu) -> QWidgetAction:
        """The menu's slider for the wallpaper's transparency, which changes the window while it moves."""
        row = QWidget()
        line = QHBoxLayout(row)
        line.setContentsMargins(12, 4, 12, 4)
        line.addWidget(QLabel("Transparency"))
        slider = self.transparency_slider = QSlider(Qt.Orientation.Horizontal)
        slider.setRange(0, VEIL_MAX)
        slider.setSingleStep(VEIL_STEP)
        slider.setPageStep(VEIL_STEP * 2)
        slider.setTickInterval(VEIL_STEP * 2)
        slider.setTickPosition(QSlider.TickPosition.TicksBelow)
        slider.setMinimumWidth(160)
        slider.setValue(self.big.veil)
        slider.setToolTip("More: the theme's color over the picture, for a dark or busy one. Less: more of the "
                          "picture.")
        shown = QLabel(f"{slider.value()} %")
        shown.setMinimumWidth(shown.fontMetrics().horizontalAdvance("100 %"))
        line.addWidget(slider, 1)
        line.addWidget(shown)

        def moved(value: int) -> None:
            value = round(value / VEIL_STEP) * VEIL_STEP
            shown.setText(f"{value} %")
            self.set_transparency(value)

        slider.valueChanged.connect(moved)
        action = QWidgetAction(menu)
        action.setDefaultWidget(row)
        action.setText("Transparency")
        action.setEnabled(wallpaper.shown() is not None)
        return action

    def show_sysinfo(self) -> None:
        """The Sys info window, read again each time it opens; one at a time."""
        if self.sysinfo_window is None:
            self.sysinfo_window = SysInfoDialog(self)
        self.sysinfo_window.fill(sysinfo.collect(in_use=screens_in_use(self)))
        self.sysinfo_window.show()
        self.sysinfo_window.raise_()
        self.sysinfo_window.activateWindow()

    def _wallpaper_menu(self) -> None:
        self.wallpaper_menu().exec(self.wallpaper_pill.mapToGlobal(self.wallpaper_pill.rect().bottomLeft()))

    def wallpaper_menu(self) -> QMenu:
        """The Wallpaper pill's menu: the picker for the Wallpapers folder, the example, none, and the slider."""
        menu = QMenu(self)
        menu.addAction("Choose a wallpaper…", self.choose_wallpaper)
        example = menu.addAction("Example wallpaper", self.example_wallpaper)
        example.setCheckable(True)
        example.setChecked(wallpaper.current() is None and wallpaper.shown() is not None)
        example.setEnabled(wallpaper.EXAMPLE.is_file() and not example.isChecked())
        menu.addAction("No wallpaper", self.remove_wallpaper).setEnabled(wallpaper.shown() is not None)
        menu.addSeparator()
        menu.addAction(self._transparency_action(menu))
        return menu

    def wallpaper_picker(self) -> WallpaperDialog:
        """The picker on the Wallpapers folder (made with the shipped pictures when it is not there), on the current
        wallpaper."""
        try:
            folder = wallpaper.prepare()
        except OSError:
            folder = wallpaper.pictures_folder()
        dialog = WallpaperDialog(folder, wallpaper.source(), self)
        dialog.applied.connect(lambda path: self._picked(dialog, path))
        dialog.open_folder.connect(lambda: self.open_folder(folder))
        return dialog

    def choose_wallpaper(self) -> None:
        self.wallpaper_picker().exec()

    def _picked(self, dialog: WallpaperDialog, path: Path) -> None:
        if self.apply_wallpaper(path):
            dialog.current = wallpaper.source()
            dialog.show_picture()

    def open_folder(self, folder: Path) -> None:
        """*folder* in the desktop's file manager, as the Files shortcut opens the home folder."""
        try:
            start = shortcuts.files(home=folder)
        except shortcuts.Missing as exc:
            QMessageBox.information(self, APP_NAME, str(exc))
            return
        if not self.launch(start.argv):
            QMessageBox.critical(self, APP_NAME, f"The file manager could not be started ({shlex.join(start.argv)}).")
            return
        self.raiser.bring_to_front(start.app_ids)

    def apply_wallpaper(self, path: Path) -> bool:
        """*path* as the wallpaper, saved as WebP when it can be; a warning and False when it cannot be."""
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)       # a 4K picture takes a second as WebP
        try:
            wallpaper.choose(path)
        except ValueError as exc:
            QApplication.restoreOverrideCursor()
            QMessageBox.warning(self, APP_NAME, f"This picture cannot be the wallpaper:\n\n{exc}")
            return False
        except OSError as exc:
            QApplication.restoreOverrideCursor()
            QMessageBox.warning(self, APP_NAME, f"The wallpaper could not be saved:\n\n{exc}")
            return False
        QApplication.restoreOverrideCursor()
        self._show_wallpaper()
        return True

    def remove_wallpaper(self) -> None:
        wallpaper.remove()
        self._show_wallpaper()

    def example_wallpaper(self) -> None:
        wallpaper.use_example()
        self._show_wallpaper()

    # ------------------------------------------------------------------------------------- clock and weather
    def clock_style(self) -> status.ClockStyle:
        """The clock as the Settings page sets it; the clock as it always was until it is set."""
        hours, seconds, zone = CLOCK_KEYS
        style = status.ClockStyle()
        zone_key = self.settings.value(zone, style.zone, type=str)
        return status.ClockStyle(24 if self.settings.value(hours, style.hours, type=int) == 24 else 12,
                                 self.settings.value(seconds, style.seconds, type=bool),
                                 zone_key if zone_key in status.ZONES else style.zone)

    def _show_clock(self) -> None:
        """The Clock pill and the status in the clock's style."""
        style = self.clock_style()
        zone = status.ZONES[style.zone]
        self.clock_pill.set_value(f"{style.hours} h", (
            f"The clock in the header: {style.hours} hours, {'with' if style.seconds else 'without'} the seconds, in "
            + ("the system's own time zone" if style.zone == "local" else zone) + ". Click to change it."))
        self.big.set_status(self.loads, status.clock_text(style=style))

    def clock_menu(self) -> QMenu:
        """The Clock pill's menu: 12 or 24 hours, the seconds, and the time zone (the system's, CET or UTC)."""
        style = self.clock_style()
        menu = QMenu(self)
        hours = QActionGroup(menu)
        for value in (12, 24):
            action = menu.addAction(f"{value}-hour clock" + (" (AM/PM)" if value == 12 else ""))
            action.setCheckable(True)
            action.setChecked(style.hours == value)
            action.setData(("hours", value))
            hours.addAction(action)
        menu.addSeparator()
        seconds = menu.addAction("Seconds")
        seconds.setCheckable(True)
        seconds.setChecked(style.seconds)
        seconds.setData(("seconds", not style.seconds))
        menu.addSection("Time zone")
        zones = QActionGroup(menu)
        local = status.clock_text(style=status.ClockStyle()).rpartition(" ")[2]
        for key, label in status.ZONES.items():
            text = {"local": f"The system's own ({local})", "cet": "CET, Central European Time (CEST in summer)",
                    "utc": "UTC"}[key]
            action = menu.addAction(text)
            action.setCheckable(True)
            action.setChecked(style.zone == key)
            action.setData(("zone", key))
            zones.addAction(action)
        menu.triggered.connect(self._clock_action)
        return menu

    def _clock_menu(self) -> None:
        self._show_menu(self.clock_menu(), self.clock_pill)

    def _clock_action(self, action) -> None:
        what, value = action.data()
        self.settings.setValue(CLOCK_KEYS[("hours", "seconds", "zone").index(what)], value)
        self._show_clock()

    def weather_menu(self) -> QMenu:
        """The Weather pill's menu: choose a place, the weather again now, or none."""
        menu = QMenu(self)
        menu.addAction("Choose a place…").setData("choose")
        menu.addAction("Update the weather now").setData("update")
        menu.addAction("No weather").setData("none")
        for action in menu.actions()[1:]:
            action.setEnabled(self.place is not None)
        menu.triggered.connect(self._weather_action)
        return menu

    def _weather_menu(self) -> None:
        self._show_menu(self.weather_menu(), self.weather_pill)

    def _weather_action(self, action) -> None:
        what = action.data()
        if what == "choose":
            self.choose_place()
        elif what == "update":
            self.update_weather()
        elif what == "none":
            self.set_place(None)

    def choose_place(self) -> None:
        dialog = PlaceDialog(self.weather_fetch, self)
        if dialog.exec() == QDialog.DialogCode.Accepted and dialog.chosen is not None:
            self.set_place(dialog.chosen)
        dialog.deleteLater()

    def set_place(self, place: weather.Place | None) -> None:
        """The weather's place, kept; None: no weather, and nothing goes to Open-Meteo any more."""
        self.place, self.weather, self.weather_error = place, None, ""
        self.settings.setValue(PLACE_KEY, place.to_json() if place else "")
        self._show_weather()
        self.update_weather()

    def update_weather(self) -> None:
        """The weather of the place, off the GUI thread; every INTERVAL_S, and not while the portal is minimized.
        Without a place nothing is asked."""
        if self.place is None:
            self.weather_timer.stop()
            return
        self.weather_timer.start()
        self.weather_skipped = self.isMinimized() or self.in_tray()
        if self.weather_skipped:
            return
        place, fetch = self.place, self.weather_fetch

        def ask() -> weather.Weather | weather.WeatherError:
            try:
                return weather.current(place, fetch)
            except weather.WeatherError as exc:
                return exc
        self.weather_job.start(ask)

    def _weather_failed(self, _error: BaseException) -> None:
        self._weather_came(None)                        # in the log: the last weather stays

    def _weather_came(self, result: object) -> None:
        if self.place is None:
            return
        if isinstance(result, weather.WeatherError):
            # Open-Meteo busy or down, or no network: the last weather stays, the tooltip says why it is old
            self.weather_error = str(result)
        elif isinstance(result, weather.Weather):
            self.weather, self.weather_error = result, ""
            self.weather_at = time.strftime("%H:%M")
        self._show_weather()

    def _show_weather(self) -> None:
        """The Weather pill (the place, or None) and the status' third line: the sky's symbol, the place's name, the
        temperature and the sky, the wind, the humidity and the time it came in its tooltip; no line without a
        place."""
        place, now = self.place, self.weather
        name = place.name if place else ""
        self.weather_pill.set_value(name or "None",
            (f"The weather at {place.label} from Open-Meteo, under the date and time at the top. " if place else
             "No weather: nothing is sent to Open-Meteo. ")
            + "Click to choose a place, to update the weather now, or for no weather.")
        if place is None:
            self.big.set_weather("", "", None, False, "")
            return
        if now is not None:
            sky = now.description or f"weather code {now.code}"
            wind = f", wind {now.wind_kmh:.0f} km/h" if now.wind_kmh is not None else ""
            humidity = f", humidity {now.humidity} %" if now.humidity is not None else ""
            tip = f"{place.label}: {sky}, {now.temperature:.0f}°C{wind}{humidity}. From Open-Meteo at {self.weather_at}."
            detail, glyph = f"{now.temperature:.0f}°C  {sky}", glyphs.weather(now.symbol, now.is_day)
        else:
            tip, glyph = f"{place.label}: the weather is on its way from Open-Meteo.", glyphs.weather("cloudy")
            detail = ""
        if self.weather_error:
            tip += f"\n\n{self.weather_error} Asked again in {weather.INTERVAL_S // 60} minutes."
        self.big.set_weather(name, detail, glyph, now is not None,
                             tip + "\n\nClick for the forecast at yr.no in Brave Browser. The Weather pill on the "
                             "Settings page updates it or changes the place.")

    # ------------------------------------------------------------------------------------------- the touchpad
    def touch_speed(self) -> int:
        """The touchpad's speed in % of gamepad.TOUCH_SPEED, one of TOUCH_SPEEDS; 100 until it is set."""
        value = self.settings.value(TOUCH_KEY, 100, type=int)
        return value if value in TOUCH_SPEEDS else 100

    def _show_touch_speed(self) -> None:
        percent = self.touch_speed()
        self.gamepad.touch_speed = TOUCH_SPEED * percent / 100
        self.touch_pill.set_value(f"{percent} %", (
            f"The touchpad of a DualShock 4 or a DualSense moves the mouse pointer at {percent} % of its normal "
            "speed. Click for the next speed: " + ", ".join(f"{p} %" for p in TOUCH_SPEEDS) + "."))

    def _next_touch_speed(self) -> None:
        """The Touchpad pill: the next speed, at once, and kept."""
        steps = TOUCH_SPEEDS
        self.settings.setValue(TOUCH_KEY, steps[(steps.index(self.touch_speed()) + 1) % len(steps)])
        self._show_touch_speed()

    def _pointer_moved(self, dx: float, dy: float) -> None:
        """A finger on the controller's touchpad: the mouse pointer moves, while the portal has the focus."""
        if QApplication.activeWindow() is not None and self.intro is None:
            self.mouse.move(dx, dy)

    def _pointer_pressed(self, right: bool, down: bool) -> None:
        """The touchpad pressed: a click (with two fingers on it, a right click). A release always goes through, so
        no button stays down."""
        if down and (QApplication.activeWindow() is None or self.intro is not None):
            return
        self.mouse.press(pointer.BTN_RIGHT if right else pointer.BTN_LEFT, down)

    def _show_icons(self, show: bool) -> None:
        self.settings.setValue(DESKTOP_ICONS_KEY, show)
        try:
            if show:
                desktop_icons.add(self.desktop, self.menu)
            else:
                desktop_icons.remove(self.desktop, self.menu, self.kept_shortcuts())
        except OSError as exc:
            QMessageBox.warning(self, APP_NAME, f"The Desktop icons could not be changed:\n\n{exc}")

    # --------------------------------------------------------------------------------- sound and the intro
    def _show_sound(self) -> None:
        """The Sound pill: the user's choice, or No and disabled without an audio output."""
        available = self.sounds.available()
        on = self.sounds.enabled and available
        self.sound_box.blockSignals(True)
        self.sound_box.setChecked(on)
        self.sound_box.blockSignals(False)
        self.sound_box.set_value("Yes" if on else "No", self.sound_tip if available else audio.NO_OUTPUT)
        self.sound_box.setEnabled(available)

    def _set_sound(self, on: bool) -> None:
        self.sounds.enabled = on
        self.settings.setValue(SOUND_KEY, on)
        if not on:
            self.sounds.stop()
        self._show_sound()
        self._sync_wake()

    def _sync_wake(self) -> int:
        """Keep the audio output awake while the sound or the music is on (audio.Sounds.wake()); returns how many
        ms a sound needs before it is heard."""
        if self.sounds.enabled or self.music_on:
            return self.sounds.wake()
        self.sounds.sleep()
        return 0

    # ------------------------------------------------------------------------------------------- music
    def _music_wanted(self) -> bool:
        """Whether the music plays now: switched on, the portal shown and in front, and neither the intro nor the
        Portal Tour playing; never without an audio output."""
        return (self.music_on and self.intro is None and self.isVisible() and not self.isMinimized()
                and QApplication.applicationState() == Qt.ApplicationState.ApplicationActive
                and not (self.tour is not None and self.tour.isVisible()) and self.sounds.available())

    def _sync_music(self, *_args) -> None:
        """Play the music or let it wait, as _music_wanted says."""
        if self._music_wanted():
            self.music.play()
        else:
            self.music.pause()

    def _show_music(self) -> None:
        """The Music pill: the user's choice, or No and disabled without an audio output; and the Music track pill:
        Built-in for the portal's own track, Custom for the user's."""
        available = self.sounds.available()
        on = self.music_on and available
        self.music_box.blockSignals(True)
        self.music_box.setChecked(on)
        self.music_box.blockSignals(False)
        self.music_box.set_value("Yes" if on else "No", self.music_tip if available else audio.NO_OUTPUT)
        self.music_box.setEnabled(available)
        value, what = ("Custom", "Your own track. ") if music.current() is not None else \
            ("Built-in", "The portal's own track. ")
        self.track_pill.set_value(value, what + "Click to choose a track of your own, or the portal's again. "
                                  + music.RULES)

    def _set_music(self, on: bool) -> None:
        self.music_on = on
        self.settings.setValue(MUSIC_KEY, on)
        self._show_music()
        self._sync_music()
        self._sync_wake()

    def _show_particles(self) -> None:
        """The Particles and Particles II pills: the user's choice, or No and grayed out in a theme without them or
        with a wallpaper, the tooltip saying why. The view's particles follow them."""
        theme, plain = current_theme(), wallpaper.shown() is None
        for pill, look, chosen, tip, show in (
                (self.particles_box, theme.particles, self.particles_on, PARTICLES_TIP, self.big.set_particles),
                (self.drift_box, theme.drift, self.drift_on, DRIFT_TIP, self.big.set_drift)):
            available = look is not None and plain
            on = chosen and available
            pill.blockSignals(True)
            pill.setChecked(on)
            pill.blockSignals(False)
            pill.set_value("Yes" if on else "No", tip if available else PARTICLES_OFF)
            pill.setEnabled(available)
            show(on)

    def _set_particles(self, on: bool) -> None:
        self._choose_particles(on, self.drift_on and not on)

    def _set_drift(self, on: bool) -> None:
        self._choose_particles(self.particles_on and not on, on)

    def _choose_particles(self, particles: bool, drift: bool) -> None:
        """One kind at a time: turning one on turns the other off (owner, 16-12-2026)."""
        self.particles_on, self.drift_on = particles, drift
        self.settings.setValue(PARTICLES_KEY, particles)
        self.settings.setValue(DRIFT_KEY, drift)
        self._show_particles()

    def _track_menu(self) -> None:
        self.track_menu().exec(self.track_pill.mapToGlobal(self.track_pill.rect().bottomLeft()))

    def track_menu(self) -> QMenu:
        """The Music track pill's menu: choose a track, or the portal's own (ticked while it is the one)."""
        menu = QMenu(self)
        menu.addAction("Choose a track…", self.choose_track)
        own = menu.addAction("The portal's track", self.remove_track)
        own.setCheckable(True)
        own.setChecked(music.current() is None)
        own.setEnabled(not own.isChecked())
        return menu

    def choose_track(self) -> None:
        file, _ = QFileDialog.getOpenFileName(self, "Choose a music track", str(Path.home()), music.FILTER)
        if file:
            self.apply_track(Path(file))

    def apply_track(self, path: Path) -> None:
        """*path* as the music's track, played from its start; a warning when it cannot be."""
        try:
            music.choose(path)
        except ValueError as exc:
            QMessageBox.warning(self, APP_NAME, f"This file cannot be the music's track:\n\n{exc}")
            return
        except OSError as exc:
            QMessageBox.warning(self, APP_NAME, f"The track could not be saved:\n\n{exc}")
            return
        self._track_changed()

    def remove_track(self) -> None:
        music.remove()
        self._track_changed()

    def _track_changed(self) -> None:
        self.music.set_track(music.track())
        self._show_music()
        self._sync_music()

    def start_up(self) -> None:
        """Once the window is shown: the intro over it, with its sound, and the controller; when the intro ends,
        the focus is on the first tile, the welcome plays (not after a skip), and the music starts. When the audio
        output was asleep, the intro first waits on its dark frame until it is awake (audio.WAKE_MS)."""
        self._show_sound()
        self._show_music()
        self.gamepad.start()
        self.started_up = True
        wait = self._sync_wake()                        # an output that slept: the intro waits on its dark frame
        self.intro = Intro(self.big)
        self.intro.started.connect(lambda: self.sounds.play(audio.INTRO))
        self.intro.finished.connect(self._intro_done)
        self.intro.skipped.connect(self.sounds.stop)
        self.sounds.prepare(audio.WELCOME)
        self.intro.begin(wait)

    def _intro_done(self) -> None:
        intro, self.intro = self.intro, None
        if intro is not None and not intro.was_skipped:
            self.sounds.play(audio.WELCOME)
        self._sync_music()
        self.big.focus_first()

    def toggle_keyboard(self) -> None:
        """R3: Bazzite's on-screen keyboard shown or hidden; when the desktop has none, the window says what to do."""
        try:
            self.keyboard.toggle()
        except keyboard.KeyboardError as exc:
            QMessageBox.information(self, APP_NAME, str(exc))

    def toggle_settings(self) -> None:
        """The ☰ symbol or the controller's ☰ button: the Settings page, or back to the tiles."""
        self.big.show_settings(not self.big.in_settings())

    def escape(self) -> None:
        """Escape, or B with nothing open: skip the intro while it plays, leave the Settings page, else close the
        portal."""
        if self.intro is not None:
            self.intro.skip()
        elif self.big.in_settings():
            self.big.show_settings(False)               # B on the Settings page goes back to the tiles
        else:
            self.exit_portal()

    def exit_portal(self) -> None:
        """The close symbol, and B or Escape with nothing open: the portal closes."""
        if self.confirm_exit():
            self.exit_confirmed = True
            self.close()

    def confirm_exit(self) -> bool:
        """The exit asks nothing (owner, 12-11-2026: the question on every exit, of 05-11-2026, is gone). Only while a
        download or an install runs it asks, No the default, and says what exiting does to it: the download stops,
        or the installer finishes in its terminal, unrecorded."""
        if not self.busy():
            return True
        text = EXIT_QUESTION + ("\n\nThe download stops." if self.downloading() else
                                "\n\nThe installer finishes in its terminal window, but the portal does not record it.")
        answer = QMessageBox.question(self, APP_NAME, text,
                                      QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                                      QMessageBox.StandardButton.No)
        return answer == QMessageBox.StandardButton.Yes

    def closeEvent(self, event) -> None:  # noqa: N802 (Qt override)
        """The window closed by the desktop (its close button, Alt+F4) closes as Escape, B and the close symbol do:
        at once, or after the question while a download or an install runs; a close of the portal's own (a restart)
        never asks."""
        if event.spontaneous() and not self.exit_confirmed and not self.confirm_exit():
            event.ignore()
            return
        self._close_window(event)

    # ---------------------------------------------------------------------------------------- the tiles
    def _open_tile(self, entry: AppEntry) -> None:
        """A tile pressed: open the app (one with two windows asks which one), or offer to install one that is not
        installed."""
        state = self.state_of(entry)
        if entry.withdrawn or state.busy:
            return
        if not state.installed:
            self.install_from_tile(entry)
            return
        if not entry.launch:
            return
        if len(entry.launch) == 1:
            self.open_app(entry, entry.launch[0][1])
            return
        menu = QMenu(self)
        for label, command in entry.launch:
            menu.addAction(state.launch_icon(label), label).setData(("open", entry.tile, command))
        menu.triggered.connect(self._menu_action)
        tile = self.big.tiles[entry.tile]
        menu.exec(tile.mapToGlobal(tile.rect().bottomLeft()))
        menu.deleteLater()

    def install_from_tile(self, entry: AppEntry) -> None:
        """A tile of an app that is not installed: install it after one question; for an app that changes the board
        the board warning is that question."""
        if self.busy() or entry.withdrawn:
            return
        entry = self.app_of(entry)
        if entry.changes_board:
            self.install(entry)
            return
        answer = QMessageBox.question(
            self, APP_NAME, f"Install {entry.name}?\n\nIts installer runs in a terminal window; the portal refreshes "
            "when it has ended.", QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.Yes)
        if answer == QMessageBox.StandardButton.Yes:
            self._start(entry, "install")

    def tile_menu(self, entry: AppEntry) -> QMenu:
        """A tile's menu, every action on the app: Open (each window of an app with two), Install (Update,
        Reinstall), for every app but check Uninstall, and Shortcut to Desktop (owner, 02-12-2026). What cannot be
        done now is grayed out, as a shortcut that is on the Desktop already."""
        # The actions carry what to do as data and one bound method does it (_menu_action): a lambda over self in
        # a menu that is the window's child would keep the window in a reference cycle.
        state = self.state_of(entry)
        ink = self.palette().color(QPalette.ColorRole.WindowText).name()
        menu = QMenu(self)
        colors = menu.palette()                         # the window's black, not the lists' gray (owner, 05-12-2026)
        colors.setColor(QPalette.ColorRole.Base, QColor(current_theme().window))
        menu.setPalette(colors)
        if entry.launch:
            for label, command in entry.launch:
                action = menu.addAction(state.launch_icon(label), label if len(entry.launch) > 1 else "Open")
                action.setData(("open", entry.tile, command))
                action.setEnabled(state.opens)
            menu.addSeparator()
        install = menu.addAction(glyphs.reinstall(RED) if state.reinstall else
                                 glyphs.install(RED if state.update else ink), state.action)
        install.setData(("install", entry.tile, ""))
        install.setToolTip(state.action_tip)
        install.setEnabled(not self.busy() and not entry.withdrawn)
        if not entry.required:                          # Board Test and the quickfixes go with the portal (install.sh)
            uninstall = menu.addAction(glyphs.uninstall(ink), "Uninstall")
            uninstall.setData(("uninstall", entry.tile, ""))
            uninstall.setEnabled(state.installed and not self.busy())
        if entry.launch:
            menu.addSeparator()
        for label, command in entry.launch:
            found = desktop_icons.shortcut(command, self.menu) if state.installed else None
            shortcut = menu.addAction(glyphs.screen(ink), "Shortcut to Desktop" if len(entry.launch) == 1
                                      else f"Shortcut to Desktop: {label}")
            shortcut.setData(("shortcut", entry.tile, command))
            shortcut.setEnabled(found is not None and not (self.desktop / found[0]).is_file())
        menu.setToolTipsVisible(True)
        menu.triggered.connect(self._menu_action)
        return menu

    def _menu_action(self, action) -> None:
        """What an entry of a tile's menu, the launch menu or a notice's menu does, from the entry's data."""
        kind, key, command = action.data()
        if kind == "show":                              # a notice's line: the app's key
            self.show_app(key)
            return
        entry = self.states[key].entry
        if kind == "open":
            self.open_app(entry, command)
        elif kind == "install":
            self.install(entry)
        elif kind == "uninstall":
            self.uninstall(entry)
        elif kind == "shortcut":
            self.add_shortcut(entry, command)

    def kept_shortcuts(self) -> tuple[str, ...]:
        """The file names of the shortcuts the user put on the Desktop."""
        return tuple(one.partition("|")[2] for one in self.settings.value(DESKTOP_SHORTCUTS_KEY, [], type=list))

    def add_shortcut(self, entry: AppEntry, command: str) -> None:
        """The app's icon on the Desktop, which the portal then leaves there; a quickfix's tile gets one that opens
        the quickfix."""
        found = desktop_icons.shortcut(command, self.menu)
        if found is None:
            return
        name, text = found
        try:
            desktop_icons.add_shortcut(self.desktop, name, text, entry.name if entry.quickfix else "")
        except OSError as exc:
            QMessageBox.warning(self, APP_NAME, f"The shortcut could not be put on the Desktop:\n\n{exc}")
            return
        kept = self.settings.value(DESKTOP_SHORTCUTS_KEY, [], type=list)
        if f"{entry.key}|{name}" not in kept:
            self.settings.setValue(DESKTOP_SHORTCUTS_KEY, [*kept, f"{entry.key}|{name}"])

    def drop_shortcuts(self, entry: AppEntry) -> None:
        """A removed app's shortcuts: off the Desktop, and forgotten."""
        kept = self.settings.value(DESKTOP_SHORTCUTS_KEY, [], type=list)
        for one in kept:
            key, _, name = one.partition("|")
            if key == entry.key:
                (self.desktop / name).unlink(missing_ok=True)
        self.settings.setValue(DESKTOP_SHORTCUTS_KEY, [one for one in kept if one.partition("|")[0] != entry.key])

    def update_action(self, entry: AppEntry | None) -> bool:
        """Y: the portal's own update while a newer portal is out, else the app's update
        or reinstall (with the board warning for an app that changes the board). False when there is nothing to
        update."""
        if self.update_available():
            self.portal_update_action()
            return True
        state = self.state_of(entry) if entry is not None else None
        if state is None or not (state.update or state.reinstall) or entry.withdrawn:
            return False
        if not state.busy:
            self.install(entry)
        return True

    def _tile_menu(self, entry: AppEntry) -> None:
        tile = self.big.tiles[entry.tile]
        menu = self.tile_menu(entry)
        menu.exec(tile.mapToGlobal(tile.rect().bottomLeft()))
        menu.deleteLater()

    def _focus_changed(self, state) -> None:
        if state == Qt.ApplicationState.ApplicationActive:
            self.active_since = time.monotonic()
        self._sync_music()                              # behind a game or an app the music waits

    def _gamepad_action(self, action: str) -> None:
        """What the controller does reaches the portal as the keys it would press: in a menu or a dialog the keys
        Qt knows, in the view its own moves. Only while the portal's window has the focus, and B only once it has
        had it for a moment (BACK_GRACE_S). R3 also while a terminal the portal opened still runs: its installer
        may ask for the password there (owner, 03-12-2026)."""
        if QApplication.activeWindow() is None:
            if action == "keyboard" and self.terminal_open():
                self.toggle_keyboard()
            return
        if action == "back" and time.monotonic() - self.active_since < BACK_GRACE_S:
            return
        if self.intro is not None:
            self.intro.skip()
            return
        self.sounds.play(audio.ACTION)                  # every controller action (owner, 05-11-2026)
        if action == "keyboard":                        # R3, in a dialog too: where text is typed
            self.toggle_keyboard()
            return
        popup, dialog = QApplication.activePopupWidget(), QApplication.activeModalWidget()
        if popup is not None or dialog is not None:
            target = popup or QApplication.focusWidget() or dialog
            keys = {"up": Qt.Key.Key_Up, "down": Qt.Key.Key_Down, "left": Qt.Key.Key_Left,
                    "right": Qt.Key.Key_Right, "back": Qt.Key.Key_Escape,
                    "accept": Qt.Key.Key_Return if popup is not None else Qt.Key.Key_Space}
            if popup is None and action in ("left", "right") and isinstance(dialog, WallpaperDialog):
                dialog.arrow(action)                    # the picker: the picture before or after
                return
            if popup is None:                           # a dialog's buttons: the focus moves with Tab
                keys.update(up=Qt.Key.Key_Backtab, left=Qt.Key.Key_Backtab, down=Qt.Key.Key_Tab,
                            right=Qt.Key.Key_Tab)
            key = keys.get(action)
            if key is not None and target is not None:
                for kind in (QEvent.Type.KeyPress, QEvent.Type.KeyRelease):
                    QApplication.sendEvent(target, QKeyEvent(kind, key, Qt.KeyboardModifier.NoModifier))
            return
        self.act(action)

    def _action_key(self) -> None:
        self._key_sound()
        self.act(self.action_shortcuts[self.sender()])

    def _escape_key(self) -> None:
        self._key_sound()
        self.escape()

    def act(self, action: str) -> None:
        """An action in the view, from the controller or from its key (ACTION_KEYS)."""
        if action == "keyboard":
            self.toggle_keyboard()
        elif action in ("up", "down", "left", "right"):
            self.big.move_focus(action)
        elif action == "accept":
            item = self.big.focused_item()
            if item is not None:
                item.click()
            else:
                self.big.focus_first()
        elif action == "menu":
            tile = self.big.focused_tile()
            if tile is not None:
                self._tile_menu(self.states[tile.key].entry)
        elif action == "settings":
            self.toggle_settings()
        elif action == "update":
            tile = self.big.focused_tile()
            self.update_action(self.states[tile.key].entry if tile is not None else None)
        elif action in ("previous", "next"):
            self.big.change_category(-1 if action == "previous" else 1)
        elif action == "back":
            self.escape()

    def remove_withdrawn(self) -> None:
        """A withdrawn app still on the system goes, one at a time, with its own uninstaller (the portal's uninstall,
        without the question): the next one when this one has ended. One that cannot be removed stays listed with
        Uninstall in its menu."""
        if self.busy():
            return
        for entry in self.entries:
            if entry.withdrawn and is_installed(entry) and entry.key not in self._withdrawal_tried:
                self._withdrawal_tried.add(entry.key)
                QMessageBox.information(
                    self, APP_NAME, f"{entry.name} is not available anymore: its release was withdrawn.\n\n"
                    f"{entry.withdrawn}\n\nThe portal removes it now; its uninstaller runs in a terminal.")
                self._start(entry, "uninstall")
                return

    def install(self, entry: AppEntry) -> None:
        entry = self.app_of(entry)                      # a quickfix's tile installs its app
        if self.busy() or not self._confirm_board_change(entry, f"Install {entry.name}"):
            return
        self._start(entry, "install")

    def uninstall(self, entry: AppEntry) -> None:
        entry = self.app_of(entry)
        if self.busy():
            return
        answer = QMessageBox.question(self, APP_NAME, f"Uninstall {entry.name}? Its own uninstaller runs in a "
                                      "terminal; settings and results are kept unless it asks otherwise.")
        if answer == QMessageBox.StandardButton.Yes:
            self._start(entry, "uninstall")

    def install_all(self) -> None:
        """Install all updates: every app the notice names, after one question (with the board warning when one of
        them changes the board), one after the other."""
        self._start_batch([entry for entry, _ in self.marked], "updates", self.updates_button)

    def install_missing(self) -> None:
        """Install all apps: every app of the open category that is not installed yet, the same way (owner,
        26-10-2026); its symbol shows the batch's progress."""
        category = self.shown_category()
        self._start_batch(self.missing(category), "apps", self.apps_button, CATEGORIES.get(category, ""))

    def _start_batch(self, entries: list[AppEntry], what: str, button: SymbolButton, where: str = "") -> None:
        if self.busy() or not entries:
            return
        names = "".join(f"<li>{escape(entry.name)}"
                        + (f" <b style='color:{ORANGE};'>(changes the board)</b>" if entry.changes_board else "")
                        + "</li>" for entry in entries)
        board = [entry.name for entry in entries if entry.changes_board]
        warning = ("<p><b>Some of them change the board.</b> A wrong setting can make the system "
                   "unstable or stop it from booting. Read their manuals first.</p>") if board else ""
        answer = QMessageBox.question(
            self, APP_NAME, f"<p>Install these {len(entries)} {what}{f' on {where}' if where else ''}, one after the "
            f"other?</p><ul>{names}</ul>{warning}<p>Each runs its installer in a terminal. When one asks for your "
            "password, type it there: the next one waits until it has ended.</p>",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel, QMessageBox.StandardButton.Cancel)
        if answer != QMessageBox.StandardButton.Yes:
            return
        self.batch, self.batch_size, self.batch_failed = entries, len(entries), []
        self.batch_what, self.batch_button = what, button
        self._next_in_batch()

    def _next_in_batch(self) -> None:
        """The batch's next install; at its end, the ones that failed in one message."""
        if self.batch is None:
            return
        if self.batch:
            self._start(self.batch.pop(0), "install")
            return
        failed, self.batch = self.batch_failed, None
        self.refresh()
        if failed:
            QMessageBox.warning(self, APP_NAME, f"{len(failed)} of the {self.batch_size} {self.batch_what} did not "
                                "install:\n\n" + "\n".join(failed) + "\n\nTheir terminal windows show what happened; "
                                "Install in each tile's menu tries again.")
        self.remove_withdrawn()

    def _start(self, entry: AppEntry, action: str) -> None:
        self._job = (entry, action)
        if not self.sources.local:
            self.progress_timer.start()
        self.refresh()
        self.worker.start(lambda: self._prepare(entry))

    def _prepare(self, entry: AppEntry) -> Path | Exception:
        """Worker thread: fetch or stage the app. Returns the folder, or the error to show."""
        try:
            return self.sources.prepare(entry)
        except (SourceError, OSError) as exc:
            return exc

    def _prepare_failed(self, error: BaseException) -> None:
        """Preparing raised (it is in the portal's log): said as an app that could not be prepared."""
        self._prepared(RuntimeError(failure_text(error)))

    def _prepared(self, result: object) -> None:
        entry, action = self._job or (None, "")
        self._job = None
        self.progress_timer.stop()
        if entry is None:
            return
        if isinstance(result, Exception):
            if self.batch is not None:
                self.batch_failed.append(f"{entry.name}: could not be prepared ({result})")
                self._next_in_batch()
                return
            QMessageBox.critical(self, APP_NAME, f"{entry.name} could not be prepared:\n\n{result}")
            self.refresh()
            return
        folder = Path(result)
        commands = entry.install if action == "install" else entry.uninstall
        # A fresh name; the terminal creates the file when the commands end.
        exit_file = Path(tempfile.gettempdir()) / f"ps5-bazzite-portal-{entry.key}-{uuid.uuid4().hex}.exit"
        try:
            launch_in_terminal(shell_line(folder, commands), exit_file=exit_file, keep_open="on_error")
        except (RuntimeError, OSError) as exc:
            self.batch = None                           # no terminal for the next one either
            QMessageBox.critical(self, APP_NAME, f"Could not open a terminal for the installer:\n\n{exc}\n\n"
                                 f"Run it by hand instead:\n{shell_line(folder, commands)}")
            self.refresh()
            return
        self.pending = Pending(entry, action, exit_file, self._record_for(entry, folder))
        self.poll.start()
        self.refresh()

    def _record_for(self, entry: AppEntry, folder: Path) -> str:
        """What a finished install records: the release's tag; from a checkout, "local" with the staged app's
        version."""
        if not self.sources.local:
            return entry.tag
        try:
            return local_record((folder / "VERSION").read_text(encoding="utf-8").strip())
        except OSError:
            return local_record()

    def _check_pending(self) -> None:
        pending = self.pending
        if pending is None:
            self.poll.stop()
            return
        try:
            status = pending.exit_file.read_text(encoding="utf-8").strip()
        except OSError:
            return                                      # still running (or the terminal was closed: see Refresh)
        self.poll.stop()
        self.pending = None
        pending.exit_file.unlink(missing_ok=True)
        entry = pending.entry
        ok = status == "0"
        if ok and pending.action == "install":
            self.records.set(entry.key, pending.tag)
            self.sources.prune(entry)                   # an update: the previous release's folder goes
            if not self.icons_box.isChecked():          # the installer put its icon on the Desktop
                desktop_icons.remove(self.desktop, self.menu, self.kept_shortcuts())
        elif ok:
            self.records.remove(entry.key)
            self.sources.forget(entry)
            self.drop_shortcuts(entry)
        if self.batch is not None:
            if not ok:
                self.batch_failed.append(f"{entry.name}: exit status {status or '?'}")
            self._next_in_batch()
            return
        self.refresh()
        if not ok:
            QMessageBox.warning(self, APP_NAME, f"The {pending.action} of {entry.name} ended with exit status "
                                f"{status or '?'}. Its terminal window shows what happened.")
        self.remove_withdrawn()                         # the next withdrawn app, if any

    def _on_refresh(self) -> None:
        if self.pending is not None:
            rest = f" The rest of the batch ({len(self.batch)}) is not installed then." if self.batch else ""
            answer = QMessageBox.question(
                self, APP_NAME, f"Still waiting for the {self.pending.action} of {self.pending.entry.name} to end in "
                f"its terminal window. Stop waiting (for example because that window was closed)?{rest}")
            if answer == QMessageBox.StandardButton.Yes:
                self.cancel_pending()
                return
        self.refresh()

    def cancel_pending(self) -> None:
        """Stop waiting for a terminal that was closed before its installer finished, and for the rest of a batch."""
        self.batch = None
        if self.pending is not None:
            self.pending.exit_file.unlink(missing_ok=True)
            self.pending = None
            self.poll.stop()
        self.refresh()

    def open_app(self, entry: AppEntry, command: str) -> None:
        """Start the app. One that runs already gets its window to the front (owner, 05-11-2026): its second start
        asks it to show itself, and KWin, asked by the portal, makes it the active window (kwin.py): Wayland does not
        let the app take the focus by itself."""
        argv = shlex.split(command)
        argv[0] = str(expand(argv[0]))
        running = self.started.get(command)
        if not (running is not None and running.poll() is None) and \
                not self._confirm_board_change(entry, f"Open {entry.name}"):
            return
        try:
            process = subprocess.Popen(argv, start_new_session=True, stdin=subprocess.DEVNULL,
                                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except OSError as exc:
            QMessageBox.critical(self, APP_NAME, f"{entry.name} could not be started:\n\n{exc}")
            return
        if running is None or running.poll() is not None:
            self.started[command] = process             # the app's own process: its launcher execs it
        own = self.started[command]
        self.raiser.bring_to_front([PurePath(argv[0]).name], [own.pid] if own.poll() is None else [])

    def dashboard_launcher(self) -> Path | None:
        """Nexus Dashboard's launcher in ~/.local/bin; None when it is not installed."""
        launcher = bin_home() / DASHBOARD_LAUNCHER
        return launcher if launcher.is_file() and os.access(launcher, os.X_OK) else None

    def show_dashboard(self) -> None:
        """The Development tab's tile: gray, and its tooltip says how to install it, while the launcher is missing."""
        found = self.dashboard_launcher() is not None
        self.big.set_dashboard(found, DASHBOARD_FOUND if found else DASHBOARD_MISSING)

    def open_dashboard(self) -> None:
        """The Development tab's tile pressed: start Nexus Dashboard, its window to the front (kwin.py). An open
        dashboard closes and the new one takes its place, as every start of it does. Without its launcher, say how to
        install it."""
        launcher = self.dashboard_launcher()
        if launcher is None:
            self.show_dashboard()
            QMessageBox.information(self, APP_NAME, DASHBOARD_MISSING)
            return
        if not self.launch([str(launcher)]):
            QMessageBox.critical(self, APP_NAME,
                                 f"Nexus Dashboard for PS5 could not be started ({private(launcher)}).")
            return
        self.raiser.bring_to_front([DASHBOARD_LAUNCHER])

    def _shortcut_clicked(self) -> None:
        self.open_shortcut(self.shortcuts[self.sender()])

    def open_shortcut(self, which: str) -> None:
        """A shortcut's symbol pressed: start its program, and bring its window to the front when it runs already
        (kwin.py). One whose program is missing says what is needed."""
        name, find = SHORTCUTS[which]
        try:
            start = find()
        except shortcuts.Missing as exc:
            QMessageBox.information(self, APP_NAME, str(exc))
            return
        if not self.launch(start.argv):
            QMessageBox.critical(self, APP_NAME, f"{name} could not be started ({shlex.join(start.argv)}).")
            return
        self.raiser.bring_to_front(start.app_ids)

    def open_weather(self) -> None:
        """A click on the weather: the place's forecast at yr.no in Brave Browser, or what is needed for it."""
        if self.place is None:
            return
        try:
            start = shortcuts.weather(self.place.latitude, self.place.longitude)
        except shortcuts.Missing as exc:
            QMessageBox.information(self, APP_NAME, str(exc))
            return
        if not self.launch(start.argv):
            QMessageBox.critical(self, APP_NAME, f"The weather could not be opened ({shlex.join(start.argv)}).")
            return
        self.raiser.bring_to_front(start.app_ids)

    def _close_window(self, event) -> None:
        if self.intro is not None:
            self.intro.skip()
        try:
            self.keyboard.restore()                     # the user's keyboard mode back, when R3 changed it
        except keyboard.KeyboardError:
            pass
        QApplication.instance().removeEventFilter(self)
        self.gamepad.stop()
        self.mouse.close()
        self.raiser.close()
        if self.tray is not None:
            self.tray.hide()
        self.weather_timer.stop()
        self.weather_job.stop(2000)
        self.sounds.stop()
        self.started_up = False
        self.music.stop()
        self.worker.stop(2000)
        self.portal_checker.stop(2000)
        self.portal_fetcher.stop(2000)
        super().closeEvent(event)
