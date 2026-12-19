<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

<span class="page-icon">:material-sitemap-outline:</span>

# Architecture and consistency

Every app of the suite is built the same way: the same folders, the same files, the same start-up, the same window
header, the same installer and the same tests. Once you know one app, you can find your way in all of them, and a
new app starts as a copy of that structure. This chapter describes the structure and lists the checks that keep it
in place.

## Principles

- **One layout.** Every app folder looks the same; nothing is wrapped in an extra folder.
- **One way to do a thing.** Shared code lives in `ps5_core`. An app adds only what is its own.
- **Our tools, not Bazzite.** The suite answers for the portal and its apps. A Bazzite system package is in scope
  only where one of our apps uses it; its updates are Bazzite's.
- **Not limited to one setup.** Apps read what the hardware reports and offer every option it supports. The
  owner's board and TV are test data, not the target.
- **Released code is the baseline.** Moving code must not change what an app does. Prove it with the tests, the
  installer tests and screenshots.
- **Checked by CI.** Each rule below names the check that enforces it, so a mistake fails a test instead of
  waiting for a review.

## The app folder

The repository is the suite, with `core/` and its tools in `tools/`; paths here are written from the root of the
repository. The folder name is the app's key: the same name is used in `portal/apps.toml`, the release tag
(`ps5-<name>-v<x.y.z>`), the installer test and the wiki chapter.

```
apps/<name>/
├── <package>/                 the Python package, directly in the app folder
│   ├── __init__.py            APP_NAME, APP_ID, __version__, ROOT, LOGO_PATH, INFO
│   ├── __main__.py            start-up: python -m <package>
│   ├── main_window.py         the window
│   └── ...                    the app's own modules, and data it reads (a catalog, tables)
├── images/                    <app-id>.webp (512 px) and <app-id>-128.png for the menu entry
├── native/                    only an app with a native core (remoteplay): a Rust crate, see below
├── tests/                     conftest.py and test_*.py
├── install.sh                 install, update and uninstall for your own user
├── requirements.txt           runtime Python packages (PyQt6, ...)
├── requirements-dev.txt       -r requirements.txt plus pytest
├── VERSION                    the version: the single source
├── CHANGELOG                  the history, newest first
├── LICENSE                    GPL-3.0-or-later (remoteplay: AGPL-3.0-or-later)
├── .gitignore
└── README.md                  title, one paragraph, link to the manual, license
```

- The **package** sits directly in `apps/<name>/`, never in a wrapper folder such as `apps/<name>/<name>/<package>`.
  `<name>` is a short name for the app and the package is the app's name without its PS5 or Bazzite prefix, as
  a Python identifier: `apps/fan/fan_controller/` for PS5 Fan Controller, `apps/datstation/datstation/` for PS5
  DatStation (the two names may be the same word), `apps/board/board_test/` for PS5 Board Test (a short name chosen
  apart from the app's, so that no folder is called test). Apps from before this convention still have a
  `ps5_<something>` package (`apps/bluetooth/ps5_bluetooth/`) or another name of their own
  (`apps/clb/console_linkb/`); they move to it one at a time.
- **Data** the package reads ships inside the package (PS5 PlayStation Quiz's `data/questions.json`) or next to it in
  the app folder. Never one folder up from where the installer copies the app.
- An app with a shell script as its engine keeps that script in the app folder too (`apps/board/test-board.sh`,
  and the emulator managers' start scripts, such as `apps/shadps4/ps5-shadps4-run`).
- **No placeholder folders** for future work. Plans and status stay out of the app and the wiki.
- **A native core** (only Remote Play so far) is a Rust crate in `native/`, with PyO3 for Python. Its protocol code
  builds and tests without Python (`cargo test`); maturin builds the Python module from `native/pyproject.toml` as a
  wheel for Python 3.10 and newer. Its version equals the app's VERSION (`tools/check_versions.py` reads
  `Cargo.toml` and `pyproject.toml`). Cargo's build output, `native/target/`, is never installed or staged. CI's
  `native` job runs the Rust tests, clippy and the module's Python tests. Remote Play's video decoder (cargo feature
  `decoder`) links FFmpeg statically, built by `native/ffmpeg/build.sh` from pinned sources; the release workflow
  builds the wheel with it into `native/wheel/`, which ships in the tarball (`tools/build_release.py` refuses the
  release without it), and `install.sh` installs that wheel, so users need no compiler.

Checked by `tools/tests/test_layout.py` (packages and `images/` at the app root, no wrapper folder) and by CI's
shell job (`VERSION`, `CHANGELOG`, `LICENSE` and `.gitignore` in every folder, LF line endings, executable `.sh`
files).

## The package

`__init__.py` holds the app's constants and nothing that needs Qt:

```python
APP_NAME = "PS5 Example"
APP_ID = "ps5-example"
__version__ = "0.1.0"                     # equal to VERSION; tools/check_versions.py checks it

from pathlib import Path

from ps5_core import AppInfo

ROOT = Path(__file__).resolve().parent.parent
LOGO_PATH = ROOT / "images" / f"{APP_ID}.webp"
INFO = AppInfo(app_id=APP_ID, name=APP_NAME, version=__version__, logo=LOGO_PATH, tag_prefix="ps5-example-v",
               settings_ini=True)
```

`__main__.py` starts the app the same way in every app: `create_app()` sets the names, style, fonts, icon and the
wheel guard; `instance.already_running()` brings an open window to the front instead of opening a second one;
`exec_app()` runs the event loop and handles SIGTERM.

```python
def main() -> int:
    app = create_app(INFO, sys.argv[1:])
    if instance.already_running(INFO.app_id):
        return 0
    window = MainWindow()
    window.show()
    server = instance.serve(INFO.app_id, window)  # noqa: F841 (kept alive while the app runs)
    return exec_app(app)
```

An app that opens what it is given on the command line (a file from its menu entry's `%f`, a host and port) hands
those arguments to the open window instead of losing them: `instance.already_running(INFO.app_id, args)` sends them
along, and `instance.serve(INFO.app_id, window, on_args=...)` gives them to the running window, which opens them as
it would at start-up (the PS5 shadPS4 Manager opens the package in Extract PKG).

`--version` prints the app's version and the core it runs on.

## The window

Every window starts with the same header. It starts at the left edge and has no icon. The first row has the name,
then the app's states. Its right end holds the actions and the info symbol. The title shows no version. A click on
the info symbol shows the version and what the app does. The second row has the status boxes and the action pills.

A row holds five boxes and pills at most.
The rest goes on a row under it, which `header.add_row()` gives.
No action pill stands alone in the first row.

```
PS5 Example   ● Ready                              (↻) (i)
┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐
│  52 °C   │ │   on     │ │  1.0.0.0 │ │    —     │
└──────────┘ └──────────┘ └──────────┘ └──────────┘
```

Apps on core build it with `AppHeader`:

```python
from ps5_core.widgets import AppHeader, MetricBox, StatusText

header = AppHeader(APP_NAME, __version__, ABOUT)   # the info symbol: the version, then ABOUT
self.badge = StatusText()
header.add_state(self.badge)               # beside the title
header.add_action(self.refresh_button)     # at the right end, before the info symbol
for box in (self.cpu_box, self.gpu_box):
    header.add_second(box)                 # the second row, left to right
header.add_second(self.apply_pill)         # the action pills after the boxes
more = header.add_row()                    # a row under it, when the second holds five already
layout.addLayout(header)
```

### The card

A small window with a few boxes and pills is a card. `CardWindow` in core's `card.py` is its template:

```
PS5 Example   ● Ready                              (↻) (i)
┌────────┐ ┌────────┐ ┌────────┐ ┌────────┐ ┌────────┐
│  box   │ │  box   │ │  pill  │ │  pill  │ │  pill  │
└────────┘ └────────┘ └────────┘ └────────┘ └────────┘
the page: what the card holds
```

- **The title row** holds the name and the state. The refresh symbol and the info symbol sit at its right end.
- **The info symbol** shows the version and what the app does. In other windows it holds a text the window has no
  room for.
- **The rows** hold five boxes and pills at most. They are all as wide as the widest.
- **The width** is exactly a full row, so the fifth place ends at the right border. A place is 120 px at least.
- **The height** is what the page holds.
- **Hover texts:** a box or pill takes its tooltip when its value is set.

```python
from ps5_core.card import CardWindow

class Window(CardWindow):
    def __init__(self):
        super().__init__(APP_NAME, __version__, "What the app does.")
        self.set_rows([self.one_box, self.two_box, self.on_pill, self.off_pill])   # a second list is a second row
        self.page.addWidget(self.note)

    def refresh(self):                      # the refresh symbol calls it
        ...
```

A card that needs another layout or width is an exception, and the owner's decision.
Quickfix's Tools window is one. Its pills stand on the left with the text beside them.

Compute Units, GPU Manager and Upscaler build the same layout in their own code, with
the same sizes:

- no icon, the title at the left edge
- a 24 px bold title without the version
- the info symbol with the version in the title row
- 6 px between the rows

Below the header, the rest of the window uses core's widgets:

- `MetricBox` shows figures.
- `StatusPill` and `StatusText` show states: `ok`, `warn`, `bad`, `info` and `neutral`, in the theme's colors.
  There is no red. A failure is orange, `#ef6c00`, and `RED` in `theme.py` is that orange. `LED_RED` is for a
  real color, such as a red LED. `ALARM_RED` is the one exception. It is the second step of a state that has two,
  such as a temperature from 90 °C in System Overlay.
- `hint_label()` gives a short line under a control.
- `InfoButton` holds an explanation that would take up too much room. It is a round "i" in a thin ring, 28 px, at
  the end of the control's row. `RefreshButton` and `ShareButton` have the same look, which is Compute Units'.
  A click opens the text below it, with its links. The text stays until you click elsewhere.
- `ActionPill` is an action. It shows the action in large type and what it works on under it, as the status boxes
  look. An action is never a small button.
- `accent_button()` is the page's main action.

A window carries no long lines of text. What needs more than a line goes behind the info symbol. The wiki chapter
has the rest. An action that is applied already is not offered again. Its button is off until you pick another
value. Secondary windows get their title from `window_title()`.

Every app has the suite's theme. The theme is gunmetal (the default), gunmetal-waves, silver or warm. You make one
choice for all the apps, in the portal. The portal keeps it in `~/.config/ps5-bazzite/theme`.
`create_app()` applies it.
An app that makes its own application calls core's `apply_theme()`. Compute Units and the emulator managers are the
exceptions. Compute Units' own `design.py` gives it a black theme with silver text, built on core's `theme.py`. The
emulator managers take the same design from core's `gaming.py`. The window is black
in gunmetal, gunmetal-waves and warm. PlayStation Quiz has its own black window. It takes its muted text from the gray window
from before, `GRAY_WINDOW` in `theme.py`. The theme gives their colors to these parts:

- the window
- the buttons
- the tabs
- the fields

The text of the dark themes is silver, `#c0c0c0`. `THEMES` holds the apps' themes. In the dark themes their
pills and buttons have Compute Units' black sheen, and every menu is black, a right-click menu too. `PORTAL_THEMES`
holds the portal's themes. The portal keeps its own pills and Qt's own menus. It passes its theme to `create_app()`
and `switch_theme()`. Nexus's development apps keep their own design, with its red and its filled symbols.

Gunmetal Waves is Gunmetal with slow wave lines behind the portal's main view. The apps look as in Gunmetal. Its
lines are `WAVES`, a `WaveLook` in `theme.py`. They hold the lines' colors, the glow, the opacity, the speed and the
frame rate. Core's `WaveSurface` in `waves.py` draws them on one widget. The portal's view has one, and hides it
while a wallpaper shows. It draws each line's glow once, as a strip one column wide. Each frame stamps that strip
along the wave. That keeps a frame at about 5 ms on a 1920 x 1080 window. Frames come 10 times a second, and only
while the portal has the focus. Otherwise the view keeps its last frame. An app without a `WaveSurface` filters and
draws nothing.

Gunmetal also has falling particles, which the portal's **Particles** pill turns on. They are `PARTICLES`, a
`ParticleLook` in `theme.py`. They hold the colors, the glow, the tail, the size, the speed and the frame rate.
Gunmetal Waves, Silver and Warm have none. Core's `ParticleSurface` in `particles.py` draws them on one widget.
The portal's view has one. It shows the particles only while the pill is on and no wallpaper shows. Each particle
is a picture drawn once, its head under a tail of soft puffs. A frame only moves the pictures and draws them.
Frames come 20 times a second, and only while the portal has the focus. Otherwise the view keeps its last frame.

Gunmetal's second kind is the drifting particles, which the **Particles II** pill turns on. They are `DRIFT`, a
`DriftLook` in `theme.py`. They hold the colors, the sizes and the share of each. They also hold how much the
particles follow the controller. Core's `DriftSurface` in `drift.py` is a `ParticleSurface`, so the same rules stop
its frames. Frames come 30 times a second. Each frame asks its `motion` how fast the controller turns. In the portal,
that is `Gamepad.turning()` in `gamepad.py`. pygame-ce has no call for the motion sensor. So `gamepad.py` asks the
SDL that pygame-ce has loaded, through ctypes. The sensor goes on at the first question. It goes off half a second
after the last one.

Every color of the portal is in `PORTAL_THEMES`. Its own colors are `PORTAL_COLORS`, the same in each of its
themes. They hold the white boxes, the tab strip's frame, the marks on a tile and the intro's and the tour's colors.
The portal reads them with `colors()` in its `looks.py`. No color is written into the portal's code.

The portal's sizes and fonts sit in one file, `portal/ps5_portal/design.py`. That file is the portal's default
design, beside its colors in `PORTAL_THEMES`. It holds the tiles, the symbols, the tabs, the pills, the margins and
every font size. Each size is in pixels on a window 1000 pixels high or higher. A lower window draws the view smaller.
A font never shrinks below its own minimum, so it stays readable on a handheld. Change a size there, and the whole
portal follows.

A status box, pill or banner is the theme's surface, with its state or color as a thick left edge
(`MetricBox.set_colour()`, `surface_style()`). It is never a filled box with white text. That way it reads in a
light and a dark theme alike. Text takes the theme's colors (`THEME.text`, `muted()`), not white or a fixed gray.

Some borders show only at certain times:

- under the mouse
- with the keyboard or controller focus
- on what is chosen, such as a tab or a page in a list

Each of those borders is silver. It is the theme's outline, `OUTLINE` in `theme.py`, or `outline()` in the widgets.
The outline is light silver on the dark themes. It is a darker silver on the light silver theme. A `style.py` keeps
its own color for fills and edges that are always there. It uses `OUTLINE` for those borders too.

Escape and a controller's B close every app's window. The controller also works the app. `__main__.py` calls
`exit_keys.install(app)` right after it makes the application. That is core's `exit_keys`, in every app. The
controller works like this:

- The d-pad and the left stick move the focus to the nearest control in that direction (`ExitKeys.nearest()`). They
  move through a list's rows and an open menu first.
- A sends Space to what has the focus. It sends Enter to an open menu, and to a list row without a box.
- LB and RB change the tab of the `QTabWidget` around the focus. They pass over an `ActionTab`.
- The touchpad moves a uinput mouse of the app's own. That mouse is `VirtualMouse`, as in the portal's
  `pointer.py`. It moves at the speed of the portal's **Touchpad** setting (`portal_touch_speed()`).

A key that the window or one of its widgets takes for itself comes first. So an app's own Escape, such as back from
a page, keeps working. The window closes through its `closeEvent`, which still asks what it asks. In some apps the
controller belongs to something else. Such an app installs it with `controller=False`. A window that must keep every
key, such as a stream, sets the class attribute `exit_keys = False`.

An app may have its own color, taken from its icon. The color is set in a `style.py` beside its window. The
emulator managers share one look, core's `gaming.py`. Their `style.py` takes it from there and holds only what
is the app's own. The managers pass its black theme to `create_app()`, so they stay black whatever theme is chosen.
Their states are round symbols from core's `symbols.py` at the right end of the title row. The app's version is
behind the info symbol after them, not in the title. These parts take the color, over the theme:

- the main buttons
- the table headers
- the selection
- the links

White text on the color reads at 4.5:1 or more. Links on a dark window use a lighter shade of it. The color stays
easy on the eye. Without a `style.py`, the app takes the theme's accent.

### Icons

Every app in a category has the same icon. Each category's icon is kept once, in `icons/<category>/`, at 1024, 512,
256 and 128 px. `icons/categories.toml` gives each app its category and names its copies: `images/<app-id>.webp`
(512 px) and `images/<app-id>-128.png` in the app, and its tile in `portal/images/apps/<name>.webp` (256 px). The
copies stay in the repository, so the installers, the portal and the wiki find them where they always did.

The icons are WebP, a fraction of the size of PNG, which the apps (through Qt) and the wiki show. Only the 128 px one
is PNG: the menu entry, the Desktop icon, a Steam shortcut and a notification use it, because a desktop or Steam may
not read WebP. In code, `LOGO_PATH` is the WebP icon; `steam.shortcut_icon()` gives the PNG beside it.

To give a category a new icon, drop the new images in `icons/<category>/` and run `python3 tools/sync_icons.py`.
An image named `<category>-<size>` (any extension) replaces that size only; an image by any other name replaces all
four. The tool scales each to its size, saves it as WebP (the 128 px one as PNG) under the category's names, removes
the dropped file, then writes the copies. Images must be square. An image elsewhere works too:

```bash
python3 tools/sync_icons.py --category sustainable --from ~/Pictures/leaf.png              # all four sizes
python3 tools/sync_icons.py --category sustainable --from ~/Pictures/leaf-small.png --size 128
```

[Nexus Dashboard for PS5](dashboard.md#convert-icons) does the same from a window.
`python3 tools/sync_icons.py --check` lists what is not converted or copied yet, and `tools/tests/test_icons.py`
fails when a copy is out of date or an app icon has no category.

In the wiki, every page starts with an icon above its heading: an app's chapter with the app's icon
(`![Name](../assets/<app>/<app-id>.webp){ .app-logo }`), every other page with a symbol from Material Design Icons
(`<span class="page-icon">:material-<name>:</span>`); the Home page starts with its pictures.
`tools/tests/test_mkdocs_hooks.py` fails on a page without one.

## Shared code: ps5_core

`core/ps5_core` holds what more than one app needs: theme, widgets, start-up, settings, help, update
checks and platform helpers. Nothing in it imports an app; each app passes its constants in as `AppInfo`. The
module table is in [Development](index.md#ps5_core).

Core is **bundled per app**. `tools/stage_app.py` copies `ps5_core/` next to the package of every app
that imports it, so each release runs on the core it was tested with. From a checkout, the installer bundles the
checkout's core the same way. The shared venv holds only PyQt6 and pygame-ce (the portal's controller reader).

Before you write a helper in an app, look in core. If two apps need the same code, move it into core and give it a
test. No app keeps a copy of a core module. `tools/tests/test_no_core_copies.py` fails on one.

## Steam shortcuts and their artwork

Apps that add something to Steam's library for Game Mode do it through core's `steam` module: the shortcut in
`shortcuts.vdf` and its four pictures in `grid/` (portrait, wide, banner and the logo Steam lays over the banner).
Where the pictures come from depends on what the app has:

| App | What the Steam card shows |
|---|---|
| Remote Play | Drawn from the app's icon (`steam_art`), with the console's name and model |
| PS5 PCSX2 Manager | Drawn from the app's icon (`steam_art`), with the game's title: a PS2 disc has no pictures |
| PS5 DatStation | Drawn from the app's icon (`steam_art`), with the app's name |
| PS5 PlayStation Quiz | Drawn from the app's icon (`steam_art`), with the app's name |
| PS5 shadPS4 Manager | The game's own pictures (`icon0.png`, `pic1.png`), its icon as the logo |
| PS5 RPCS3 Manager | The game's own pictures (`ICON0.PNG`, `PIC1.PNG`), its icon as the logo |
| PS5 Xenia Manager | Drawn from the app's icon (`steam_art`), with the game's title |
| PS5 PPSSPP Manager | The game's own pictures (`ICON0.PNG`, `PIC1.PNG`), its icon as the logo |
| PS5 Vita3K Manager | The game's own pictures (`icon0.png`, `pic0.png`), its icon as the logo |

The emulator managers can start a game through Steam too. Their **Start in Steam** tab is core's `ActionTab`, a
tab that acts on a click. It leaves the open page open. It looks up the chosen game's shortcut in Steam's file
(`steam.shortcut_number()`). Then it opens `steam.play_url()` for it.

Their **Start game** tab, beside **Your games**, starts the game directly instead, with core's `processes.start()`.
It runs the run wrapper with the arguments of the game's Steam shortcut. The wrapper runs in a session of its own,
with `systemd-run --user --scope` and nothing as the game's input.

The emulator managers record a game with core's `recording`. Its `find_window()` finds the emulator's X11
window by its class. Its `start()` starts `ffmpeg` on that window and leaves a state file. Its `stop()` reads that
file, so another program can stop the recording. The processor encodes the video, so the recording takes no video
memory. `screenshot()` saves one picture of the same window, for the screenshot key.

Core's `recorder` is the command behind the keys. Its `Recorder` takes the app's ID and name, the class of the
emulator's window and a function that finds the game that runs. Each manager's `record` module gives it that
function and nothing more. The function reads the game from the emulator's command line and names it with the
manager's own game reader. A `record` module loads no Qt, so a key answers at once.

The keys belong to the suite, not to one app. An installer sources core's `record_keys.sh` and calls
`record_keys_add`. That writes `ps5-record`, the four hidden menu entries and a file for the app in the suite's
`recorders` folder. `record_keys_remove` takes the keys out with the last app.
[Recording and screenshots](../apps/recording.md#how-it-works) has the details.

`steam_art.draw_icon_art()` is for an app with no pictures of its own: the background is near black in the icon's
own color with a glow of it, the portrait and the wide picture show the icon with a title and a line under it, the
banner shows the title centered, and the icon file itself is the logo. A new icon changes the cards by itself. The
emulator managers keep the games' own pictures and draw only what a game lacks.

## Inside an app, and code style

### The technical layout of an app

Each module of a package has one job, so the logic can be tested without a window and the window stays small:

| Module | What it holds |
|---|---|
| `__init__.py` | The app's constants (`APP_NAME`, `APP_ID`, `__version__`, paths, `INFO`). No Qt. |
| `__main__.py` | Start-up only: arguments, `create_app()`, single instance, the window, `exec_app()`. |
| `main_window.py` | The window: layout, signals, and turning results into text and states. Little logic of its own. |
| Logic modules | Reading the board, parsing, deciding, building command lines: `cec.py`, `guard.py`, `firmware.py`, `modes.py`, `speedtest.py`. No Qt, so they are tested on their own. |
| `runner.py`, `privileged.py` | The one place that runs commands. Steps that need root go through pkexec or sudo here. The result comes back as a small object (exit code, output) or, for a running `QProcess`, as signals; never as an exception the window has to guess about. |

- **The outside world comes in as parameters.** A window or function takes its folders and command runner as
  arguments with the real ones as defaults: `MainWindow(sys_root=Path("/sys"), runner=privileged.run)`. Tests pass
  a fake `/sys` and a fake runner; nothing in a test touches the board.
- **Nothing blocks the window.** Network checks and long jobs run off the GUI thread (core's `UpdateChecker`) or
  as a `QProcess`, and report back with a signal. A job that raises an error emits `UpdateChecker`'s `failed`
  signal instead of `finished`. The error goes to the app's log, and the app keeps running. The window passes the
  error to its own failure path, with core's `failure_text` as the message.
- **State lives in the XDG folders:** settings in `~/.config/` (through `AppInfo` and core's settings helpers),
  results and data in `~/.local/share/`, each in a folder named after the app. `install.sh --uninstall --purge`
  removes exactly those.
- **Scripts that do the board's work** (`test-board.sh`) stand on their own: the window builds their command line
  and shows their output, and the script can be run by hand with the same result.

### Code style

- **Read like the code around it:** the same comment density, naming and idiom as the file you change.
- **Python:** 3.10 or newer (Bazzite ships 3.13 or newer), `from __future__ import annotations`, type hints on
  functions, `dataclass` for results, `pathlib` for paths, f-strings. Lines up to about 120 characters.
- **Every file** starts with its SPDX line (`# SPDX-License-Identifier: GPL-3.0-or-later`); a module or script
  starts with a docstring or comment that says what it is for.
- **Comments say why,** not what the next line does: the reason for a choice, a hardware quirk, a finding on the
  owner's board with its date.
- **Core imports no app;** logic modules import no Qt; an app imports core, never another app.
- **Text in the window** is plain, short sentences for the person using the app, in English. The apps are not
  translated: no `self.tr()`, and Qt's own dialog buttons stay English too. Errors say what happened and what to
  do next.
- **Shell:** `#!/usr/bin/env bash`, `set -euo pipefail`, `info`/`die` helpers, the usage text in the header
  comment (shown by `--help`), quoted variables, and no shellcheck warnings.
- **Files** use LF line endings; scripts are executable (`tools/fix-modes.sh` sets the bit in the index).

## The installer

`install.sh` sits in the app folder. It runs as your own user and refuses to run with sudo; it uses sudo or pkexec
only for the steps that need root. Every installer takes these options, and `--help` shows them (an app may add
its own, such as `--enable-idle-service` for PS5 Controller Manager):

```
./install.sh                         install or update
./install.sh --no-desktop-shortcut   app menu entry only, no icon on the Desktop
./install.sh --uninstall             remove the app; keeps its settings and results
./install.sh --uninstall --purge     also remove its settings and results
```

It installs:

- **The app** under `~/.local/share/<app-id>/`, or root-owned under `/opt/<app-id>-v<version>` (with a link
  `/opt/<app-id>`) when the app runs scripts as root (Board Test), so a normal user cannot change code that sudo
  runs.
- **Python:** PyQt6 in the suite's shared venv `~/.local/share/ps5-bazzite-suite/venv`. An app with its own
  packages has its own venv. The shared venv goes when the last app that uses it is removed. pip runs with
  `--upgrade`, so installing again brings every package to the newest version the requirements allow, a security
  fix within that range included.
- **A launcher** `~/.local/bin/<app-id>` that changes into the app folder and runs
  `exec "<venv>/bin/python" -m <package>`. An app that takes file or folder paths on its command line (the
  PS5 shadPS4 Manager) stays in the folder it is started from, so a relative path means what it
  says: `exec "<venv>/bin/python" -c '$RUN_MODULE' "<app folder>" <package> "$@"`, which puts the app folder first
  on `sys.path` instead (see its `install.sh`), and its `__main__.py` makes the path absolute before it uses or
  hands it on. Keep the `exec "<venv>/bin/python"` start of that line: Nexus Dependencies reads it to find the
  app's Python environment.
- **A menu entry and a Desktop icon,** both pointing at the launcher by its full path.

The installer checks that its files are there before it changes anything, works the same from a checkout and from
an extracted release, and needs no network except for pip.

## Tests

- **`apps/<name>/tests/`:** pytest, offscreen. `conftest.py` puts core from the checkout on the path, provides a
  `qapp` fixture, and points QSettings and the XDG folders at a temp folder, so tests never touch your settings.
  Fake `/sys`, `/proc` and command runners stand in for the board; data recorded on a real board makes good
  fixtures. Tests also cover other setups.
- **PyQt6 modules first:** `conftest.py` imports every PyQt6 module the folder uses before a widget exists.
  The modules are in its `for module in (...)` line. A PyQt6 module imported for the first time while widgets
  exist can crash Python. `tools/tests/test_qt_imports.py` names each module a `conftest.py` misses.
- **Every app has `tests/`** and a `requirements-dev.txt` (its `requirements.txt` plus pytest); CI's pytest matrix
  is read from the folders with `tests/` (`tools/ci_matrix.py`), so the app is in it at once.
- **The installer test:** `tools/installer-tests/<name>.sh` installs from the checkout and from a staged release,
  with and without the Desktop icon, and uninstalls. It runs without root or network: `shims.sh` turns sudo into
  fakeroot and pip into a stub. Its `busctl` only writes what it was asked to a log, so a test never changes the
  real session's keys. CI runs the installer tests side by side, each in a group of its own in the log.
  [Nexus Installer Tests](dashboard.md#installer-tests) lists the scripts in that folder by itself.
- **`./test.sh`** runs every test folder in the repository: core, tools, `dev/`, the portal and the apps.

`tools/tests/test_installer_tests.py` fails when an app or a portal entry has no installer test, or when CI does
not run one.

## Versions, changelogs and releases

- `VERSION` is the single source of an app's version. Copies (`__version__`, shell `VERSION=`, pyproject) must
  match it: `tools/check_versions.py`.
- Every change gets a `CHANGELOG` entry in the folder it changes (the app, core, the portal, or the root for
  suite-wide changes): a `Changelog: DD-MM-YYYY HH:MM:SS` line in Europe/Amsterdam time, a blank line, then plain
  sentences, newest first.
- Versions follow semantic versioning. In an app's, core's or the portal's `CHANGELOG`, each entry starts with the
  kind of change it is, and a release takes the highest kind since its last tag:

  | The entry starts with | What changed                                                     | Release | Example         |
  |-----------------------|------------------------------------------------------------------|---------|-----------------|
  | `Breaking.`           | something removed, or no longer working as before (settings, options, files) | major | 1.2.3 → 2.0.0 |
  | `Added.`              | a new feature, everything that worked still works                | minor   | 1.2.3 → 1.3.0   |
  | `Fixed.`              | a bug or security fix                                            | patch   | 1.2.3 → 1.2.4   |

  An app at 0.x follows the same table: a new feature takes 0.1.4 to 0.2.0, a breaking change to 1.0.0. The portal
  moves at least as far as the largest app release it pins, and a minor step when an app is added or removed.
  Nexus Release Tool offers that version first.
- Each app is released on its own tag, `ps5-<name>-v<x.y.z>`. The portal pins one release of each app in
  `portal/apps.toml`. The steps are in [Releases](releases.md).

## Adding a new app

`tools/new_app.py` writes a new app from this chapter and lists it wherever the suite lists its apps, so the
template cannot drift from the checks; it then runs the checks on it:

```bash
python3 tools/new_app.py fan2 "PS5 Fan Two" --category sustainable --summary "What it does."
python3 tools/new_app.py --help     # --id, --package: the app id and the package, when the defaults are not yours
```

It writes `apps/<name>/` (the package with `__main__.py` and a window on the card, `images/`,
`tests/`, `install.sh`, the requirements, `VERSION` 0.1.0, `CHANGELOG`, `LICENSE`, `.gitignore`, `README.md`),
the installer test `tools/installer-tests/<name>.sh` and the chapter `docs/apps/<name>.md`,
and adds the app to `portal/apps.toml`, `icons/categories.toml` (with the icon copies), `mkdocs.yml`, the apps
overview and categories tables, the home page (a line at the end of its last card, to work into the cards' text),
the suite README, the bug report's App dropdown, the root `requirements-dev.txt` and Nexus Dependencies' catalog of the
suite. Its `install.sh --uninstall` says the app is not installed, and removes nothing, when nothing of it is
there. CI needs no edit, as its
pytest matrix, its installer tests and its shellcheck come from the folders. What it does by hand, step by step,
for an app that does not fit the template (the owner's decision):

1. Copy the folder of the app closest to yours, rename the package, and set `APP_NAME`, `APP_ID`, `VERSION`
   (0.1.0) and `__version__`. Clear its `CHANGELOG` and start it with one entry.
2. Add the app to `icons/categories.toml` with its category and run `python3 tools/sync_icons.py`: it writes the
   icons in `images/` and the portal's tile ([Icons](#icons)).
3. Build the window on the card (`CardWindow`) or, for a larger window, on `AppHeader` and core's widgets.
4. Write `install.sh` from the copied one, with the same options and launcher.
5. Write `tests/` and `requirements-dev.txt`, and `tools/installer-tests/<name>.sh`: CI finds both
   by itself (every folder with `tests/`, every script in `installer-tests/`), and shellchecks `install.sh`. Add
   the app's `requirements-dev.txt` to the root's, for the development venv.
6. Add the app to `portal/apps.toml` (name, summary, `changes_board`, `category` (its icon's: the portal's tab for
   it), install, uninstall, detect, launch). An app that changes the board also gets a `board_change`: what it
   touches, what stays after a reboot or a power off, what it never touches and how it is undone, in a few plain
   sentences; the tile's popup shows it. An app made of small quickfixes, as PS5 Quickfix, lists each one as an
   `[[apps.<name>.quickfixes]]` table instead (key, name, summary, launch, and the same `changes_board` and
   `board_change` per quickfix): the portal shows a tile per quickfix. A new quickfix of PS5 Quickfix is a window in
   its `windows.py`, an entry in its `catalog.py` and a table in `apps.toml`, kept the same by its tests.
7. Add the app to Nexus Dependencies' catalog of the suite (`[app.<name>]` with its launchers), its Python packages and
   the external tools it runs, with the Homebrew formula (`brew`) or Fedora package (`rpm`) that installs a tool
   (`dev/deps/nexus_deps/catalogs/ps5-bazzite.toml`).
8. Write its wiki chapter, `docs/apps/<name>.md`, add it to `mkdocs.yml`, and give it a row in the apps overview,
   `docs/apps/index.md`, a link on the home page (`docs/index.md`) and an option in the bug report's App
   dropdown (`.github/ISSUE_TEMPLATE/bug_report.yml`, in the manifest's order). An app that changes the board
   opens its chapter, right after the title, with
   a `!!! warning "Changes the board"` box holding its `board_change` text word for word
   (`tools/check_manifest.py` compares the two).
9. Run the checks from [Development](index.md) and every installer test.

The tests in step 9 tell you what you missed: an app without an installer test, a catalog that does not match
the requirements files, a version copy that does not match `VERSION`, a package in a wrapper folder. After the
generator, what is left is the app itself: its window and tests, its chapter, its CHANGELOG entries, the catalog
for a package or tool beyond PyQt6, and the portal bump the new entry asks for.

## The checks at a glance

| Rule | Checked by |
|---|---|
| Packages and `images/` at the app root, no wrapper folder | `tools/tests/test_layout.py` |
| `install.sh` at the app root, with the standard options, refusing root | `tools/tests/test_layout.py` |
| Every app has `tests/` and `requirements-dev.txt`, and CI runs them | `tools/tests/test_layout.py` |
| `VERSION`, `CHANGELOG`, `LICENSE`, `.gitignore` in every folder; LF; executable scripts | CI shell job |
| Version copies equal `VERSION` | `tools/check_versions.py` |
| Every app and portal entry has an installer test, and CI runs it | `tools/tests/test_installer_tests.py` |
| No app carries a copy of a core module | `tools/tests/test_no_core_copies.py` |
| Every `conftest.py` imports its folder's PyQt6 modules before a widget exists | `tools/tests/test_qt_imports.py` |
| Nexus Dependencies' catalog matches the requirements files, the portal's apps, and the tools the apps, core and the portal use | `dev/deps/tests/test_dependencies.py` |
| `portal/apps.toml` rules and version bumps | `tools/check_manifest.py` |
| The wiki builds with no broken link | `mkdocs build --strict` |
