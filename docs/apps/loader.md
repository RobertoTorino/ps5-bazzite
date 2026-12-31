<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

![PS5 Game Loader](../assets/loader/ps5-loader.webp){ .app-logo }

# PS5 Game Loader

PS5 Game Loader starts your GOG games and other Windows games without Steam or Heroic open. That leaves more memory
for the game. It uses `umu-run`, a small program that is part of Bazzite. `umu-run` runs a game with Proton, as Steam
does.

## Install

Install it from the portal, on the **Gaming** tab. You can also install it from a checkout of the repository:

```bash
ps5-bazzite/apps/loader/install.sh                         # the app, its launcher, a menu entry and a Desktop icon
ps5-bazzite/apps/loader/install.sh --no-desktop-shortcut   # without the Desktop icon
ps5-bazzite/apps/loader/install.sh --uninstall             # remove it; --purge removes its settings too
```

The launcher is `~/.local/bin/ps5-loader`. The app runs on the suite's shared Python environment. Your games and their
saves stay when you remove the app.

## Which games it starts

| Game | Does it start here? |
|---|---|
| A GOG game that Heroic installed | Yes. It is in the list by itself. |
| Another Windows game that needs no store | Yes. Choose **Add** and pick its `.exe` file. |
| A game that needs Steam | No. Start it from Steam. |
| An Epic game | No. Start it from Heroic, which signs you in. |

The app does not install games. Use Heroic for that, and close Heroic when it is done.

## Play a game

1. Click the game, or press A on the controller. **Play** does the same for the chosen game, the orange one.
2. The app may ask which open programs to close first. See [Before a game starts](#before-a-game-starts).
3. The first start can take a few minutes, because `umu-run` may download what it needs.

The window minimizes when the game starts, and comes back when the game ends. You can also close it while you play. The
game goes on. One game runs at a time.

To pause a game, hold **PS** and **Options** on the controller for a second. Hold them again to go on. On another
controller these are the Home and Start buttons. The game itself sees the two buttons too.

You can also go back to the window with Alt+Tab or the taskbar:

- Click the game to pause it, and click it again to go on.
- Right-click the game to stop it. The app asks first.

A paused game keeps its memory. An online game can lose its connection while it is paused.

## Before a game starts

The app looks for programs that the game can do without. It asks when one of these is open:

- a web browser
- Steam, Heroic, Lutris or Bottles
- Nexus Flight Recorder

The list then also has every other open program that uses 200 MB or more. Such a program starts unchecked, because it may
hold work you did not save.

| Button | What it does |
|---|---|
| Close and play | Closes the checked programs, then starts the game. The app remembers what you checked. |
| Just play | Starts the game and closes nothing |
| Cancel | Starts nothing |

The app waits up to 15 seconds for the programs to close. It never lists the terminal it was started from.

Nexus Flight Recorder stops only for the game, and starts again when the game ends. The system asks for your password once.
There is no recording of a crash during that game. Without the password, the game does not start. Uncheck the recorder to
play without a password.

## The window

The window fills the screen. The line under the title shows the load, the temperatures, the memory and the time. A
value that the board does not report is left out. The batteries of connected devices are at the top right.

| Symbol | What it does |
|---|---|
| Play | Starts the chosen game |
| Pause | Holds the chosen game where it is. Choose it again to go on. |
| Stop | Asks, then ends the chosen game at once. What it did not save is lost. |
| Add | Adds a game that is not in the list |
| Remove | Takes an added game off the list. Its files stay. |
| Refresh | Reads the games again |
| Info | Says what the app does |
| Log | Opens the log of the last games |
| Exit | Closes the app. It asks first when a game runs, and ends that game without saving. |
| ☰ | Opens the settings: full screen or a window, and the wiki |
| Minimize | Hides the window |
| Close | Closes the app. A game that runs goes on. |

A symbol that can do nothing now is gray. Use the game's own menu to quit when you can, because **Stop** and **Exit** do
not save.

| Controller | Keyboard | What it does |
|---|---|---|
| D-pad or left stick | Arrow keys | Moves to another game or symbol |
| A | Enter | Starts the game, pauses it or lets it go on |
| Y | | Stops the chosen game, after a question |
| PS and Options, for a second | | Pauses the game or lets it go on, also while you play |
| ☰ | | Opens the settings |
| B | Esc | Closes the app |

The window reads nothing while another window has the focus, so it takes almost nothing from a game. It watches only a
game that it just started. A small helper of the app waits for **PS** and **Options** until the game ends. It sleeps until
one of these two buttons is pressed.

## A game from Heroic

The app reads Heroic's files and changes nothing in them. The game runs with what you set in Heroic:

- its saves and settings, which are in the same folder
- its Proton version
- its launch arguments
- its environment variables

Three things are different from a start in Heroic:

- MangoHud stays off, because it costs time on every frame.
- Heroic's cloud saves are not synced. Start the game in Heroic when you want to sync them.
- Heroic's other options, such as GameMode, are not used.

A game that you never started in Heroic has no folder for its saves yet. The list then says **Start it once in Heroic
first**.

## A game you add

**Add** asks for the game's program and a name. The game gets a folder of its own for its saves and Windows files, in
`~/Games/ps5-loader`. It runs with the newest Proton that Heroic or Steam's compatibility tools have. Without one,
`umu-run` downloads its own.

**Remove** takes the game off the list. It deletes no files.

## When a game does not start

Choose **Log**. It shows what the game ran with, what it printed and how it ended. It also says when the system ended the
game because the memory was full, and names a GPU reset or a crash. The app reads all this after the game, so it costs the
game nothing. A game that you ended with **Stop** shows as `SIGKILL`.

## Files

- `~/.config/ps5-loader`: the settings, with the games you added
- `~/.local/share/ps5-loader/emulator.log`: the log
- `~/Games/ps5-loader`: the saves and Windows files of the games you added
