<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

![PS5 Cores and Threads](../assets/cores/ps5-cores.webp){ .app-logo }

# PS5 Cores and Threads

PS5 Cores and Threads shows the CPU cores and threads your PS5 runs. It also tests each core under load.

The app reads the cores from the system, without a password. It changes nothing on the board. The PS5 runs all its
cores from the start, so the app unlocks nothing.

> **Warning:** the test runs a heavy CPU load. A bad core can freeze the system or corrupt data. Save your work
> first. Use at your own risk.

## The window

![The window of PS5 Cores and Threads](../assets/cores/ps5-cores-gui.webp)

The state beside the title says what the app found, for example **8 cores, 16 threads**. During a test it says what
runs, for example **Testing core 3, round 1 of 3**.

Five boxes under the title show the numbers:

- **Cores on** shows how many cores have a thread that is on.
- **Threads on** shows how many threads are on.
- **Threads off** shows how many threads the system has turned off.
- **Top speed** shows the highest clock the system reports for a thread. The clock of the moment can read higher.
- **Attempts done** shows how far the test is, for example **6 of 27**.

The map shows one cell per core, with its threads. Each cell shows its state in words and in color:

- green, **On**: the core is on, and no test has started
- dark gray, **Off**: a core of the test that has no thread on now
- gray, **Not tested**: a core without a result yet
- yellow, **Testing**: the core under test now
- blue, **Healthy**: the core passed every round so far
- orange, **Fails**: the core failed every round
- orange, **Random**: the core failed some rounds and passed others

One or two lines under the map say what the map shows, or what the test found.

Three round symbols sit at the right end of the title row:

- The share symbol shares the test's results as one file. See [Share the results](#share-the-results).
- The refresh symbol reads the cores, the threads and the test's results again.
- The info symbol shows the version and what the app does.

The pills under the boxes are the actions:

- The pill **Test cores** asks first, then starts the test. Once a test has started, the pill is **Go on**.
- **Stop** stops the attempt that runs now. The attempt runs again when you go on.
- **Report** writes the results so far to a text file on your Desktop.
- **Start over** asks first, then deletes the test's results and logs.
- **Details** shows or hides what the script prints.
- **Advanced** shows or hides the test's settings.

The window opens 900 pixels wide. It never opens higher than your screen. When the page is higher than the window,
the page scrolls.

## The test

The test runs `ps5-cores.sh` inside the window. No terminal opens. It runs these items:

| Item | What runs |
|------|-----------|
| `control` | All cores run the load together. This checks the board itself. |
| `core0`, `core1`, ... | Each core runs the load on its own. The load is pinned to only its threads. |

Every item runs several rounds. The control's rounds run first. Then the rounds of the cores take turns, so heat
favors no core. The script waits 30 seconds between two attempts.

The test finds failures in three ways:

- `stress-ng --verify` checks its own results. So a wrong result counts, and not only a crash.
- The script reads the machine-check events in the kernel log.
- After a freeze, the next run records the crash.

When a control round fails, the test stops before the cores. The board, its power or its heat is at fault then.
A test of the single cores would say little.

The pill **Test cores** asks one question first. It says how long the test takes and whether you'll be asked for your
password. The test needs your password in two cases:

- Your user can't read the kernel log.
- **Hardware log** is on.

While the test runs, the board stays awake. You can leave it running. A notification tells you when the test ends.
The results are kept, so you can close the window or stop the test. **Go on** runs the attempts that are left.

After a freeze, turn the board off and on, and open the window. Click **Go on**. The window asks whether the board
froze. **Yes** records the attempt as a crash.

## The verdict

- **Every core is healthy.** Every core passed every round, together and alone.
- **Stopped, all cores together failed.** The board, its power, its heat or the load tool is at fault. Fix that
  first, then click **Start over**.
- **A core fails every time.** That points to a bad core.
- **A core fails at random.** That points to power or heat. Improve the cooling, close other programs and test again.

The outcomes of an attempt:

| Outcome | Meaning |
|---------|---------|
| `PASS` | The attempt passed. |
| `CRASH-LOAD` | The system went down under load. |
| `MCE` | The kernel logged machine-check events. |
| `VERIFY-FAIL` | stress-ng found wrong results. |
| `LOAD-FAIL` | The load tool stopped early. |
| `OFFLINE` | The core's threads were off. |
| `MPRIME-FAIL` | mprime found wrong results. |
| `RAS-ERROR` | rasdaemon recorded hardware errors. |
| `ABORTED` | The attempt was stopped. It runs again and doesn't count. |

## How long does it take?

A full test is `rounds × (cores + 1)` attempts. Each attempt runs the load, and about 50 seconds more.

| Settings | Attempts on 8 cores | Time |
|----------|---------------------|------|
| 60 s, 1 round | 9 | about 15 minutes |
| 600 s, 3 rounds, the default | 27 | about 4 h 50 min |

With the load tool **both**, an attempt runs the load twice.

## Advanced

**Advanced** opens the settings of the test:

- **Load per attempt** is how long the load runs in each attempt. It is at least 60 seconds, and 600 by default.
- **Rounds per item** is how often each item runs, from 1 to 9. The default is 3.
- **Load tool** is `stress-ng`, `mprime` or `both`. Hover a choice to see what it does.
- **Hardware log** also counts the hardware errors that rasdaemon records. It needs rasdaemon and your password.

A test that has started keeps its settings. When you change them during a test, the script asks first.

### Longer burn-in (`mprime` / `rasdaemon`)

`stress-ng --verify` is the default load. For a harder, longer burn-in you can add two optional tools.

- **`mprime`** runs Prime95's torture test with `StressTester=1` and no PrimeNet. It is pinned to the same threads
  as stress-ng. It runs from a working folder of its own under `~/.local/share/ps5-cores/mprime/<item>/`.
  A torture error gives the attempt the outcome **`MPRIME-FAIL`**.
- With **`both`** the two tools run one after the other, never at the same time.
- **Hardware log** reads `ras-mc-ctl --errors` before and after every attempt. Any new hardware error makes the
  attempt **`RAS-ERROR`**. It needs a running `rasdaemon` service.

#### Installing mprime

[Quickfix](quickfix.md#quickfix) installs mprime with its **Prime95** pill. To install it by hand, download it from
[mersenne.org](https://www.mersenne.org/download/), because no package installs it. Then unpack it into a folder.
These commands do that for version 30.19 build 20, for 64-bit Linux:

```bash
mkdir -p ~/mprime && cd ~/mprime
curl -O https://download.mersenne.ca/gimps/v30/30.19/p95v3019b20.linux64.tar.gz
echo "4ce2377e03deb4cf189523136e26401ba08f67857a128e420dd030d00cdca601  p95v3019b20.linux64.tar.gz" | sha256sum -c
tar -xzf p95v3019b20.linux64.tar.gz
```

The third line compares the download with the SHA-256 that mersenne.org's download page lists, and prints
`p95v3019b20.linux64.tar.gz: OK`. You need nothing more. PS5 Cores and Threads and Nexus Dependencies look for
`mprime` in these places, in this order:

1. `$PATH`
2. `~/mprime/mprime`
3. `~/.local/bin/mprime`
4. `/opt/mprime/mprime`
5. `/usr/local/bin/mprime`

## Share the results

The share symbol stays gray until there are results. A click opens the share window. It stays above the other
windows and has no button in the taskbar. It offers three ways:

- **Google Drive** opens Google Drive in the browser. Upload and share the file there.
- **Copy to Clipboard** copies the file. Paste it where you want it, for example in Dolphin or a chat.
- **Send via Bluetooth** sends the file to a paired phone or computer. Pick the device in the window, then accept the
  file on the device.

After Google Drive and Copy to Clipboard, the window says what was done and closes after a few seconds. After
Bluetooth, Bluetooth's own window shows how it went.

Sending via Bluetooth needs the Bluetooth mode ERTM. The kernel argument `bluetooth.disable_ertm=1` turns ERTM off.
Sending then fails with "Unable to find service record". `cat /sys/module/bluetooth/parameters/disable_ertm` shows
`Y` when ERTM is off. [Bluetooth ERTM On](quickfix.md#bluetooth-ertm-on) in PS5 Quickfix turns ERTM on and off
again.

When the system has no share list, the folder with the file opens. Send the file from there. The window writes the
file in `~/.cache/ps5-cores/share/`.

The file is `ps5-cores-results-<computer name>.json`, for example `ps5-cores-results-ps5-1.json`. The whole
file is plain text. It holds every result file and one sha256 of them all. The logs and the files tied to one boot stay
out.

## In a terminal

The window runs `ps5-cores.sh`. You can also run it yourself, as your normal user:

```bash
/opt/ps5-cores/ps5-cores.sh --scan            # read the cores and what a run needs
/opt/ps5-cores/ps5-cores.sh                   # run the test, or go on with it
/opt/ps5-cores/ps5-cores.sh -t 1800 -r 5      # 1800 s per attempt, 5 rounds
/opt/ps5-cores/ps5-cores.sh --only core3      # only the attempts of one item
/opt/ps5-cores/ps5-cores.sh --status          # the results so far, and the report
/opt/ps5-cores/ps5-cores.sh --reset           # delete the results and start over
```

| Option | What it does |
|--------|--------------|
| `-t`, `--time SECS` | The load per attempt. The default is 600, the minimum 60. |
| `-r`, `--rounds N` | The attempts per item, from 1 to 9. The default is 3. |
| `--load TOOL` | The load tool: `stress-ng`, `mprime` or `both`. |
| `--mprime-bin PATH` | A binary of mprime in another place. |
| `--rasdaemon` | Also count hardware errors with `ras-mc-ctl`. |
| `--only ITEM` | Run only the attempts of one item. |
| `--scan` | Read the cores and what a run needs, then exit. |
| `--status` | Show the results so far and write the report, then exit. |
| `--reset` | Delete the results and start over. |

The script and the window share their results. So a test started in one goes on in the other.

## Files

| Path | What it holds |
|------|---------------|
| `~/.local/share/ps5-cores/config` | The test's cores and settings. |
| `~/.local/share/ps5-cores/runs.tsv` | One line per attempt. |
| `~/.local/share/ps5-cores/logs/` | What the load tool printed, per attempt. |
| `~/Desktop/ps5-cores/` | The report and a copy of the logs. |
| `~/.config/ps5-cores/` | The window's settings. |

## Requirements

- Linux with bash 4 or newer. Tested on Bazzite.
- `stress-ng` and `taskset`.
- Optional: `mprime` for the torture test, and `rasdaemon` for the hardware log.

## Installing

Install the app from the portal. To install it by hand, run `install.sh` from a clone or the extracted release
folder, as your own user. It installs these parts:

* a root-owned copy of the app in `/opt/ps5-cores-v<version>`, with `/opt/ps5-cores` pointing at it
* a private PyQt6 venv in `~/.local/share/ps5-cores-app/venv`
* the launcher `~/.local/bin/ps5-cores-threads`
* an app menu entry and a Desktop icon

Only the copy to `/opt` asks for the sudo password.

```bash
./install.sh                         # install or update
./install.sh --no-desktop-shortcut   # app menu entry only, no Desktop icon
ps5-cores-threads                    # or launch it from the app menu
./install.sh --uninstall             # remove the app; keeps results, settings and logs
./install.sh --uninstall --purge     # also remove results, settings and logs
```

Per-user alternative, no `/opt` and nothing root-owned:

```bash
bash packaging/bazzite/install-app.sh     # venv + launcher + menu entry "PS5 Cores and Threads"
bash packaging/bazzite/uninstall-app.sh   # removes all of that again (keeps your results)
```

An update over PS5 Core Unlock removes the app under that name. Its results move to `~/.local/share/ps5-cores/`, and
its settings to `~/.config/ps5-cores/`.

**From a venv (development):**

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python -m cores_threads   # --script PATH to use another script
```

## License

GNU GPLv3, see [LICENSE](https://github.com/RobertoTorino/ps5-bazzite/blob/main/apps/cores/LICENSE).
