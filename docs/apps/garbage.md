<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

![PS5 Garbage Remover](../assets/garbage/ps5-garbage-remover.webp){ .app-logo }

# PS5 Garbage Remover

PS5 Garbage Remover shows the garbage on this machine and deletes what you check. Garbage is
files nobody needs again, which fill up a disk over time.

## Install

Install it from the portal, on the **System** tab. You can also install it from a checkout of the repository:

```bash
ps5-bazzite/apps/garbage/install.sh                         # the app, its launcher, a menu entry and a Desktop icon
ps5-bazzite/apps/garbage/install.sh --no-desktop-shortcut   # without the Desktop icon
ps5-bazzite/apps/garbage/install.sh --uninstall             # remove it; --purge removes its settings too
```

The launcher is `~/.local/bin/ps5-garbage-remover`. The app runs on the suite's shared Python environment.

## What it finds

The table lists each place that holds 1 MB of garbage or more, the largest first. The Trash shows whenever it holds
a file, however small:

| What | Where | Removed with |
|---|---|---|
| **Crash dumps** | `/var/lib/systemd/coredump` | `sudo find /var/lib/systemd/coredump -mindepth 1 -delete` |
| **Steam's crash reports** | `config/htmlcache/BrowserMetrics` in Steam's folder | `find <that folder> -mindepth 1 -delete` |
| **Trash** | `~/.local/share/Trash` | `find ~/.local/share/Trash -mindepth 1 -not -path ~/.local/share/Trash/files -not -path ~/.local/share/Trash/info -delete` |
| **Picture previews** | `~/.cache/thumbnails` | `find ~/.cache/thumbnails -mindepth 1 -delete` |
| **pip's download cache** | `~/.cache/pip` | `find ~/.cache/pip -mindepth 1 -delete` |
| **Homebrew's downloads** | `~/.cache/Homebrew` | `brew cleanup --prune=all` |
| **uv's download cache** | `~/.cache/uv` | `find ~/.cache/uv -mindepth 1 -delete` |
| **dnf's cache** | `~/.cache/libdnf5` | `find ~/.cache/libdnf5 -mindepth 1 -delete` |
| **VS Code's extension downloads** | `~/.config/Code/CachedExtensionVSIXs` | `find ~/.config/Code/CachedExtensionVSIXs -mindepth 1 -delete` |
| **The local CI's cache** | each `~/.cache/*-ci-local` folder | `find <that folder> -mindepth 1 -delete` |

The size of Homebrew's row leaves out three folders, `api`, `bootsnap` and `tool-selection`. `brew cleanup` keeps
them, because Homebrew needs them to run.

The local CI's cache is there only on a machine that runs the suite's tests. It has a row for each suite, such as
`ps5-ci-local`. It holds the venvs and the downloads the
local CI keeps between runs. `tools/clean_caches.py` only removes a venv that no run used for a week. This row
removes all of it, and the next run builds it again. Leave the row unchecked while a run is going.

Claude Code's conversations are not garbage, so the app never lists them. Without them an old conversation cannot be
continued. Claude Code deletes old ones itself, after the days in its `cleanupPeriodDays` setting.

## Delete garbage

The window fills the screen, and a controller can do everything in it. **Full screen** in the menu at the top right
turns that off.

Each row shows a place, the command that empties it and its size. Its tooltip says what the files are and shows the
whole command. Every row is checked at first. Uncheck a row to keep that place. **Can be removed** shows the total, and **Checked** shows what **Delete** would remove.
**Places** counts the checked rows. **Delete**
asks first and lists each place with its size. The crash dumps belong to the system, so for them the app asks for
your password once. The folders themselves stay, and only their content goes. The **Refresh** symbol
looks again.

## The hourly notification

Every hour, or at the next login when the machine was off, the app measures the garbage without a window. From
1 GB on, a desktop notification says how much there is, with the largest places. It says so once a day, or sooner
when the garbage grew by another GB. **Open** opens the window. The notification deletes nothing. It is a systemd
user timer, `ps5-garbage-remover-reminder.timer`, that `install.sh` adds and `--uninstall` removes.
`systemctl --user disable --now ps5-garbage-remover-reminder.timer` switches it off.
