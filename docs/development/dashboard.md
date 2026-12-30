<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

<span class="page-icon">:material-view-dashboard-outline:</span>

# Dashboard

The **Nexus Dashboard for PS5** (`dev/dash/` in the repository) is the one door to the tools for working on the suite.
Its tiles start the development apps of the checkout, each in a window of its own, and open the suite's tools.
The Test local apps tab starts the suite's own apps and its wiki from the checkout. Like every development app
it runs from the checkout it lives in, takes Nexus's design and icon, and has no releases of its own: nothing of it
is in the portal.

Like every development app, the dashboard runs from the checkout it lives in. The portal never installs it. The
portal's Development tab has one tile, **Development Board**, that opens the dashboard. That tile needs the launcher
that `dev/dash/install.sh` writes.

The suite's own scripts stay in `tools/`: the dashboard runs them there. A tile is grayed out where it does not run
on this system, and says why in its tooltip.

## Start it

From the repository's root, with the checkout's venv (`.venv-linux`, see
[Set up and test](index.md#set-up-and-test)). Nothing is copied when you install it: the menu entry always
starts the app of the checkout you installed it from. After moving the checkout, install it again.

```bash
dev/dash/run.sh                             # open it
dev/dash/install.sh                         # app menu entry and Desktop icon; makes .venv-linux when there is none
dev/dash/install.sh --no-desktop-shortcut   # app menu entry only
dev/dash/install.sh --uninstall             # remove them; the checkout stays
dev/dash/install.sh --uninstall --purge     # also remove the settings
```

Run the installer as your own user, not with sudo. Then a double-click on **Nexus Dashboard for PS5** on the Desktop, or
its menu entry, opens the dashboard.

Opening the dashboard while it is already open closes the open window and opens a new one: the app runs from the
checkout, so the new window has the code as it is now. An open dashboard that does not answer within 5 seconds is
ended.

## The window

The dashboard opens fullscreen and looks like the portal. Its colors stay Nexus's teal and silver. The icons
and the title have the portal's sizes. A tile is higher than the portal's, for the line under its name. A lower screen
shows the same view smaller, as the portal does.

The header holds the name and the checkout's last commit with its time. It has no icon. A development app has no
version. The line under the title says what the open tab is for. Minimize and close sit at the top right.

Two tabs sit under the header:

- **Development** holds the tiles below
- **Test local apps** holds the suite's apps from the checkout ([below](#test-local-apps))

Under the tabs, a box answers each click. It says which app started and where its log is, or why a tile is off.

The keyboard and a controller work the dashboard as they work the portal. The line at the bottom names the keys.

| Key | Controller | What it does |
|---|---|---|
| Arrow keys | D-pad or left stick | Move to the nearest tile or button |
| Enter | A | Open the tile with the focus |
| Page Up and Page Down, or Q and E | LB and RB | Open the other tab |
| Esc | B | Close the dashboard |

The first tiles are the development apps of the checkout. A tile leaves out Nexus and for PS5, because its icon says
Nexus already. Nexus Website for PS5 shows as Website. A click starts the app with its run script, in a window
of its own that keeps running when the dashboard closes.

| Tile | What it opens |
|---|---|
| **Nexus Release Tool** | The release front end: a release's versions, CHANGELOG entries, pins and portal bump, and the board checks ([Releases](releases.md)). |
| **Nexus Dependencies for PS5** | The suite's Python packages and tools on this machine, what is missing or outdated, and Fix for it ([below](#deps)). |
| **Nexus Flight Recorder** | What the board does, one line per second, kept for after a fault ([below](#flight-recorder)). |
| **Nexus Garbage Remover** | The garbage on this machine, with its size, and Delete for it ([below](#garbage-remover)). |
| **Nexus Improvements for PS5** | The issues of every app, with the open ones, the done ones and what another suite still needs ([below](#improvements)). |
| **Nexus Installer Tests** | The suite's installer tests, one at a time ([below](#installer-tests)). |
| **Nexus Remix Studio** | Mixes a voice with a synthesized background and saves the result ([below](#remix-studio)). |
| **Nexus Sound Lab** | Short sound effects for the suite's windows, made from sliders ([below](#sound-lab)). |
| **Nexus TTS** | Speaks an English text in a natural voice and saves it as a sound file ([below](#nexus-tts)). |
| **Nexus Text Check for PS5** | The suite's text check, with the files worst first and each file's problems ([below](#text-check)). |
| **Nexus Website for PS5** | Writes an article that presents the portal and its apps, as a web page to share ([below](#website)). |

The other tiles work on the suite:

| Tile | What it opens |
|---|---|
| **Portal video tour** | Records the portal's tour ([below](#video-tours)). |
| **Apps video tour** | Records a short tour of each app you check ([below](#video-tours)). |
| **Convert icons** | Makes a category's icons from your images ([below](#convert-icons)). |

## Test local apps

Under **Test local apps** are the suite's portal and every app window of it in the checkout, each as a tile with its
version under the name. The portal comes first. A click starts that app from the checkout, to try a change before its release. They start as
`python -m <package>` with the checkout's venv and its `core`, as `run.sh` starts a development app. When the
portal is already open, its icon warns instead of starting: a second portal never opens (starting it only brings
the open window to the front), so close it first. An app that changes how the board runs (an orange **!**
on its icon) asks first, as in the portal; started from the checkout it uses the scripts in the checkout. Each app
writes its output to `~/.cache/nexus-dashboard-ps5/local/<package>.log`. When an app stops with an error, the end of its log
shows below. The apps keep running when you close the dashboard. The round **i** beside **Wiki on the network** says the
same.

The last icon is the wiki: **PS5 Bazzite Suite wiki (local)** serves it from the checkout with `mkdocs serve`
(the development venv has MkDocs) and opens it in the browser at `http://127.0.0.1:8775/ps5-bazzite/`, with its
design panel open. It rebuilds on every save; its log is `mkdocs-root-local.log` there. When it is already
running, a click only opens the page again. The wiki, like the apps, keeps running when you close the dashboard,
which has no button that stops it. A wiki started before the checkout changed (after a pull, or a change to
`mkdocs.yml` or the design panel) can still show the old setup: stop it, then click its icon again.
`pkill -f "mkdocs serve"` stops it.

With **Wiki on the network** checked, the icon serves the wiki on every address of the computer, at port 8795, so a
handheld, a laptop or the TV opens it too: the addresses for those devices show below once the wiki started. The
computer's firewall has to let them in.

## Video tours

The tours are recorded from the checkout as it is now, from the real windows, offscreen: nothing shows on the
screen while they record. They go to your Videos folder, with music under them that fades out over the last two
seconds (uncheck **Music under the video, faded out over the last two seconds** for a video without sound).
**Size** is 1080p (1920 × 1080) by default, the wiki's; choose 2160p (4K, 3840 × 2160) for a video for YouTube,
which shows a 4K upload far sharper than a 1080p one: the same tour, drawn at twice the scale so the text stays
crisp, about four times the time, and `-2160p` before `.mp4` in its name (1440p is the step between). A recording runs in the background; its output shows in the dialog,
**Stop** ends it, and **Play** opens the video in your video player.

In **Portal video tour**, **Play** opens the newest video there is, also when you recorded it another time.
**Open folder** opens the folder that video is in. [Nexus Release Tool](releases.md) records only the wiki's copy,
so after a release that folder is `docs/videos` in the checkout.

- **Portal video tour** records the portal's tour, about five minutes: `ps5-portal-tour-v<portal version>.mp4`.
  The dialog checks **A voice reads the captions out, with Nexus TTS's speech engine** at first. Uncheck it for a
  tour without the voice.
  **Also write the copy on the wiki's Portal Tour page** is checked too. It writes `docs/videos/portal-tour.mp4` and
  its poster in the checkout, for you to review and commit. Uncheck it for a video that is not for the wiki.
- **Apps video tour** lists every app of the suite. Check the apps (**All**, **None**), set the **Length** (40
  seconds by default) and choose **Record**: each tour takes a few seconds,
  `ps5-<app>-tour-v<version>.mp4`. Double-click an app to play its video. What an app reads from the board is
  real, so watch a video before you publish it.

The dialogs run `tools/record-tour.sh` and `tools/record-app-tour.sh` with the checkout's development environment;
they need ffmpeg. The same scripts run from a terminal:
[The wiki's pictures and tours](index.md#the-wikis-pictures-and-tours) says how. The music under every tour is in
`tools/sounds/`.

## Convert icons

Every app in a category shares the category's icon, kept in `icons/<category>/` at 1024, 512, 256 and 128 px.
**Convert icons** makes a category's icons from your images: one image for every size, or an image for a single
size. They are scaled, saved under the category's names as WebP (the 128 px icon as PNG), and copied to every app
of the category, the portal's tiles and the wiki, as `icons/categories.toml` says. Images must be square.

The dialog shows the current icons of the chosen category; **Convert and copy to the apps** runs
`tools/sync_icons.py`, whose output shows in the dialog; the icons and their copies are changed in the checkout, for
you to review and commit.

## Installer tests

**Nexus Installer Tests** (`dev/itests/`) runs the suite's installer tests, `tools/installer-tests/*.sh`, one at a
time (bash, with fakeroot), with their live output on the right and each one's result at the end of its row. Check
the tests and **Run selected**, or **Run all**; **Stop** ends the one that runs and skips the rest. Each test
installs an app from the checkout as its installer does on a board and removes it again, in a temporary home:
nothing of yours is touched. The tests use fixed temporary folders under `/tmp`, so the same test is never run
twice at once. `dev/itests/run.sh` and `dev/itests/install.sh` start and install it on their own.

## Sound Lab

**Nexus Sound Lab** (`dev/sounds/`) makes and tries the short sound effects a window plays, such as the tick when
the controller moves the focus in the portal. Choose a **Preset** to start from (Tick, High tick, Blip, Thock, Click,
Select, Back, Error, Tick after silence) and a **Waveform** (sine, triangle, square, saw or noise), then shape the
sound with the sliders: the pitch at the start and the end of a tone (a sweep when they differ), the length of a
tone, the attack (the rise to full volume) and the decay (how fast it dies away, per second), the number of tones
and the interval between them in semitones (two tones a fifth apart make a blip), the noise over the tone and its
own decay, the silence before the sound, and the volume (its peak). The sound is drawn beside the sliders and plays
each time a slider is let go, with **Play**, or when the focus moves between the buttons of **Try it: move
between the buttons** (Tab, the arrow keys or a controller's d-pad; A plays it again), the way a window plays it
while you navigate. Once a slider
has left the preset the box says Custom. **Save as WAV…** writes the sound as 16-bit mono at 44.1 kHz, for the
portal's sounds folder (`portal/ps5_portal/sounds/`, where it plays a sound by its file name). The last
sound, the preset and the save folder are remembered.

**Keep the audio link awake**, on by default, plays a silent loop while the window is open. Without it a short
sound can stay silent on a TV: PipeWire pauses the output when nothing plays, and an HDMI TV mutes a moment after
the stream stops and needs time to unmute when it starts again, so a 50 ms tick is over before it is heard. The
preset Tick after silence shows the same from the other side: with the link asleep, only its tick comes through. A
window that plays such sounds needs the same loop while it is open. `dev/sounds/run.sh` and
`dev/sounds/install.sh` start and install it on their own, and the dashboard's tile does the same.

## Nexus TTS

**Nexus TTS** speaks an English text in a natural voice and saves the speech as a sound file. Use it for a video's
voice-over or a spoken note. The voices run on the machine itself, and nothing of your text leaves it. The app is in
`dev/text/`.

Type or paste the text, choose a **Voice** and a **Speed**, and click **Speak**. Ctrl+Enter does the same. The first
sentence plays while the app makes the next ones. An empty line in the text gives a longer pause. **Stop** ends the
speech, and so does Esc.

- **Voice** lists the 15 English female voices of the Kokoro model. Each one shows whether it is American or
  British. The list opens on Heart. The model's male voices and its voices in other languages are not offered.
- **Speed** goes from 0.50 to 2.00. At 1.00 the voice speaks at its own pace. The app opens on 0.85.
- **Save as…** writes the speech as an Ogg Vorbis, MP3, FLAC or WAV file, at 24 kHz mono. The file's suffix sets the
  format. You do not have to click **Speak** first. A text you just heard is saved as you heard it.

The text must be English. The app does not speak a text with letters of another script, such as Cyrillic or
Chinese, and says so in the status line. It cannot tell another language in Latin letters from English, and reads
such a text with English sounds.

The app remembers the text, the voice, the speed, the save folder and the format.

### The speech engine

The speech engine is the program that makes the speech. It is not in the repository, so the app downloads it once.
The first time, the window shows **Set up the speech engine** in place of the text. Click it, and the window shows
each step. The download is about 350 MB, and it goes to `~/.local/share/nexus-text-to-speech/`. After that, the
window opens on the text.

The setup needs one of these:

- [uv](https://docs.astral.sh/uv/), which brings the right Python by itself. Install it with `brew install uv`.
- A Python from 3.10 to 3.13 on the PATH

The engine has its own Python because onnxruntime, one of its packages, has no build for the Python of the
checkout's venv. The app checks each model file against its SHA-256 before it keeps the file. When a step fails, the
window says so. Click **Set up the speech engine** again to retry.

The app uses the half-precision model, `kokoro-v1.0.fp16.onnx`, a file of 164 MB. On the test machine it makes speech
about three times faster than the voice speaks it. It is as fast as the full model, at half the download. The engine
starts with the window and stays, so the model loads once. When the engine stops by itself, the window says so, and
**Speak** starts it again. The engine's own messages are in the app's log. The dashboard names that log when it
starts the app.

`dev/text/run.sh` starts the app without the dashboard, and `dev/text/install.sh` gives it a menu entry.
`dev/text/install.sh --uninstall --purge` removes the speech engine and the settings.

## Remix Studio

**Nexus Remix Studio** mixes a voice with a synthesized background and saves the result as a sound file. Use it to
put a soft pad under a voice-over. Everything is made on the machine itself. The app is in `dev/studio/`.

The window has three parts, from top to bottom.

### Voice

- **Open a sound file…** takes a WAV, Ogg Vorbis, FLAC or MP3 file as the voice.
- **From a text…** opens a small window. Type an English text, choose a voice and a speed, and click **Make the
  voice**. [Nexus TTS](#nexus-tts) speaks it, so its speech engine must be set up first.
- **Remove** takes the voice out. The mix is then the background alone.
- **Remove silence** cuts the silence at the start and the end of the voice. A pause inside the voice stays.
- **Save a copy…** writes the voice alone, as it is now, as an Ogg Vorbis, MP3, FLAC or WAV file.

The voice is drawn below the buttons.

**Silence below** sets what counts as silence, from -60 dB to -20 dB. The app opens with -40 dB. A higher level cuts
further into a soft start or end. Choose -20 dB to cut a slow fade-in up to the first loud sound. The status line
says how much was removed.

**Remove silence** changes only the voice in the window. The sound file stays as it is. Open the file again to get
the whole voice back. To trim a sound file, open it, click **Remove silence** and then **Save a copy…**. The copy
gets a name of its own, because the app never writes over the voice's file.

### Background

The background is a sustained sound, a pad or a drone, that the app makes itself.

- **Preset** is a sound to start from. There are six: Warm pad, Soft strings, Drone, Glass, Choir and Dark. The box
  says Custom once you change a control.
- **Key**, **Octave** and **Chord** set the notes that sound together.
- **Tone** goes from dark and soft to bright.
- **Movement** sets how much the sound drifts and swells over time. With the slider at 0, the sound stands still.
- **Space** is the reverb, from a dry sound to a large hall.

**Try background** plays 12 seconds of it alone.

### Mix

- **Voice volume** and **Background volume** set how loud each track is. The app opens with the background at 40 %,
  so the voice stays clear.
- **Lead-in** is how long the background plays before the voice starts, and **Tail** how long it goes on after.
- **Fade** is the background's fade in at the start and its fade out at the end.
- **Length** is how long the mix lasts. Without a voice you set it freely, from 5 to 600 seconds. With a voice it
  is the lead-in, the voice and the tail together, and moving it changes the tail.

The pills at the top work on the mix. **Play** makes the mix and plays it. Ctrl+Enter does the same. **Stop** ends
it, and so does Esc. The mix is drawn
below the sliders, with its length. A minute of mix takes about five seconds to make.

**Save as** writes the mix as an Ogg Vorbis, MP3, FLAC or WAV file, at 48 kHz stereo. The file's suffix sets the
format. You do not have to click **Play** first. A mix you just heard is saved as you heard it. The same settings
always give the same sound.

**Reset** puts the background and the mix back on the values the app starts with. The voice stays.

When both tracks together are too loud for the file, the app turns the whole mix down. It says by how much under
the drawing. Nothing is clipped.

### Projects

A project keeps a remix, so you can open it later and change it again. You can have as many projects as you like.

- **Save project** keeps the voice, the background and the mix under a name. The first time, it asks for the name.
  After that it saves to the same project, whose name shows under the pill and in the title bar. When another
  project has the name you type, the app asks before it replaces that one.
- **Open project** lists your projects, the last saved first, each with when you saved it. Choose one and click
  **Open**, or double-click it. The voice, the background, the mix and the silence level come back as you saved
  them.

A project keeps the voice as it sounded, with the silence removed or not. So it opens even after you moved the
voice's file or spoke another text. For a voice from a text, it also keeps the text, the voice and the speed.
**From a text…** then opens with them, so you can change a word and make the voice again. When a word sounds wrong,
write it the way it is said, with a space in it if needed: "En joy" in place of "enjoy".

Each project is a folder in `~/Music/Nexus Remix Studio/`, with `project.json` and `voice.wav` in it. Copy the
folder to back a project up.

The app remembers the voice file, the silence level, the background, the mix, the project open, the save folder and
the format.

`dev/studio/run.sh` starts the app without the dashboard, and `dev/studio/install.sh` gives it a menu entry.

## Dependencies {#deps}

**Nexus Dependencies for PS5** (`dev/deps/`) lists the Python packages and external tools of the suite's apps installed on this
machine, which apps and features use them, and what is missing or must be updated; **Fix** installs that. On top,
it shows whether a Bazzite update waits for you and every update the machine has: Bazzite's image, the Flatpaks,
Homebrew, Rust, the development venv, Prime95's mprime when it is in `~/mprime` and Xtreme Download Manager when it
is in `~/.local/opt/xdm-app`. It also shows when Nexus Flight Recorder's installed service is not this checkout's. It runs from the checkout, like every development app; its catalog of the
suite is `dev/deps/nexus_deps/catalogs/ps5-bazzite.toml`. The catalog lists the programs that the portal, the
apps and core run. Every app carries core, so core's programs count while any app is installed. The catalog also
lists what Nexus Release Tool needs, such as Nexus TTS's speech engine for the Portal Tour's voice. A development
app runs from the checkout, so its programs count while its folder is there.

```bash
dev/deps/run.sh                             # open it
dev/deps/run.sh --fix                       # open it and offer Fix as soon as the check is done
dev/deps/run.sh --remind                    # no window: the hourly check once, from a terminal
dev/deps/run.sh --sync-upstreams            # the list of firmware and emulators in line with the apps again
dev/deps/install.sh                         # app menu entry, Desktop icon and the hourly reminder
dev/deps/install.sh --no-desktop-shortcut   # the same without the Desktop icon
dev/deps/install.sh --uninstall             # remove them and the reminder; --purge also the settings
```

Installing it removes the development machine's hourly `nexus-dev-updates.timer`: Nexus Dependencies takes its place.

**Bazzite**, the first card, shows the Bazzite image the machine runs (its version and build date), whether a newer
one is installed and waits for a reboot, and when Bazzite's updater last ran. That updater, `uupd`, runs every
night by itself and updates the image, Flatpaks, Homebrew and distroboxes; a new image takes effect at the next
boot, so an update can wait unnoticed for days. The card turns to **Reboot to update** then. It also warns when
the updater failed on its last run or has not run for over a week. This card only reads (from `rpm-ostree status`
and `systemctl`, without root or the network).

On a flattened image (one that does not boot from ostree, such as a PS5 image, where `rpm-ostree` refuses with "not
booted via libostree") the card shows the version from `/etc/os-release` and the running kernel instead. Nothing
waits for a reboot there: dnf updates the packages in place, in the System packages card below. The updater line
stays, since `uupd` still updates the Flatpaks, Homebrew and distroboxes.

Nexus Dependencies asks every source at the same time, with the firmware, the emulators and each pinned release. A
card shows as soon as its own answer is in. A slow source, such as `brew update`, holds back only its own card.
**Updates** in the header shows … until it finds an update. With none, it waits for every answer.

**The machine's updates** follow, a card per source the machine has, each with what is newer (installed → new):

| Card | Asked with | Update runs |
|---|---|---|
| Bazzite image | `rpm-ostree upgrade --check` | `rpm-ostree upgrade`: the new image is used after a restart |
| System packages (dnf), on a flattened image instead of Bazzite image | `dnf -q check-update` | `pkexec dnf upgrade -y` with the packages checked in its question; a new kernel is used after a restart |
| Flatpak | `flatpak remote-ls --updates` | `flatpak update -y --noninteractive` |
| Homebrew | `brew update`, then `brew outdated` (formulae and casks) | `brew upgrade` |
| Rust | `rustup check` (the toolchains and rustup) | `rustup update` |
| Python venv (.venv-linux) | `pip list --outdated` and a dry run of `requirements-dev.txt` | `pip install --upgrade` of the outdated packages within `requirements-dev.txt` |
| Xtreme Download Manager, when it is in `~/.local/opt/xdm-app` | GitHub's latest release of `subhra74/xdm`, against the version in `lib/app/xdm-app.cfg` | `xdm_update.sh`: the release's Linux x64 archive, checked against GitHub's SHA-256, in place of the folder |
| Nexus Flight Recorder, when its service is installed | the copies in `/usr/local/lib/nexus-flight-recorder`, against this checkout's `recorder.py` and core's `sensors.py` | `pkexec` with the recorder's `helper.py update`. A running recorder restarts. Start and At boot stay as they were. |

Xtreme Download Manager (XDM) is no package. Its Linux release is one folder. Unpack the whole folder into
`~/.local/opt/xdm-app` and link `~/.local/bin/xdm-app` to its `bin/xdm-app`. The card shows up when that folder is
there. Quit XDM before **Update**, from its tray icon too. Update stops while XDM runs. XDM keeps its settings in
`~/.local/share/xdm-app`, which Update leaves alone.

The Flight Recorder's service runs copies of its files. A new commit in the checkout leaves the copies behind. Both
Bazzite suites install their recorder as the same service. So the other suite's checkout can install its recorder on
this console. The card then lists the files that differ. Its note also goes in the hourly notification.

**Update** on a card asks with its command and runs it in a window with its output; **Fix** runs every card's with
the packages' and tools' fixes. A source whose tool is missing has no card; one that could not be checked (offline)
says why. The venv card lists the packages `requirements-dev.txt` holds back (MkDocs below 2, say), which no
Update installs, and the packages missing from the venv: its `python` links to Bazzite's `/usr/bin/python3`, so a
Bazzite image with a newer Python leaves the venv without its packages, and the card says so. Bazzite's updater
still installs the image, the Flatpaks and Homebrew's packages every night by itself; Update only does it sooner.
**Updates** in the header counts them, with the firmware's, the emulators' and the pinned releases' below.

The **i** beside each card's name says what its Update does and how to handle what goes wrong (going back to the
version before, keeping one package where it is). What needs care is said on the card itself, in orange: a new
**major** version (marked on its row: it can change how a tool behaves), a Bazzite image that is used after a
restart, a venv left on an older Python. An update that should not be installed by a click has no Update and shows
**By hand**: a Bazzite image of a new Fedora release (44 → 45, say) changes the kernel, Mesa and the system's
Python at once, so its i gives the steps instead: read its release notes, `ujust update` in a terminal, restart,
open Nexus Dependencies again for what the new Python left without packages, and how to roll back.

**Firmware** follows. This is the firmware the suite's apps work with. Each is on a card with the latest version
and an i that says how to handle it. None of it is installed from here.

| Card | Asked | What an update means |
|---|---|---|
| DualSense firmware (and the Edge's) | Sony's firmware list | A new version since the last look: connect the controller with a USB cable and update it in PS5 Controller Manager. |
| PS4 system software | Sony's PS4 update list | A new version since the last look: update on the console. |
| PS5 system software | Sony's PS5 system software page | A new version since the last look. Update it on the console. |
| PlayStation Portal | Sony's PlayStation Portal system software page | A new version since the last look. The Portal updates itself when it is online. |
| Webcam firmware | each firmware file at its pinned commit on GitHub, and on the repository's default branch | A file that is gone, replaced, or changed on the default branch. A new pin comes with a release of PS5 Webcam Manager. |

Sony's versions are news once. The first look learns them, and a later one shows what changed.

Each card's i links to Sony's pages for it. For the controllers, these are Sony's steps to update them on a PC.

**Emulators** follow. Each emulator manager installs the build it was tested with on a board. Its card shows
that build and the latest release on GitHub.

| Card | Asked | What an update means |
|---|---|---|
| PCSX2, PPSSPP, RPCS3, shadPS4 | the latest stable release on GitHub | A newer release. It comes with a release of the manager, after a test on a board. |
| KytyPS5, Vita3K, Xenia | the latest build on GitHub | These publish builds only, with no stable releases. A newer build comes with a release of the manager, after a test on a board. |

A card always shows both kinds of release where the emulator publishes both:

- KytyPS5: the latest release and the latest nightly
- PCSX2 and shadPS4: the latest nightly and the latest stable release
- RPCS3: the latest stable release and the latest build

PPSSPP, Vita3K and Xenia publish one kind. The second kind is shown only. It never marks a card as newer.

Nothing is installed from here. The card shows a newer build until the manager's release has it. The hourly
reminder names it once. Each card's i links to the release on GitHub.

A card with a newer build has a **Move pin** button. It runs `tools/move_pin.py` for that emulator, after the same
question as **Fix**. The tool writes the newest build into the app's `emulator.py` in this checkout. It also adds the
entry to the app's CHANGELOG. **Fix** and the hourly reminder never move a pin. Afterward, run the app's tests and try
the build on a board. [Upstream releases an app pins or follows](index.md#upstream-releases-an-app-pins-or-follows)
describes the tool.

GitHub answers 60 requests an hour without a sign-in. Signed in with `gh auth login`, it answers 5,000. Nexus
Dependencies sends the token of that sign-in to GitHub's API only and stores none of it.

The **Emulator downloads** card checks the files the managers download. For KytyPS5, Vita3K and Xenia, the pinned
release must still have its file, with the pinned SHA-256. For shadPS4, the newest nightly must have the Linux SDL
zip with a SHA-256, or **Install** fails.

The list is `dev/deps/nexus_deps/catalogs/upstreams.json`. It is written by hand. The names and launchers of the apps
in it are read from the portal's `apps.toml`. An emulator's repository and tested build are read from its
manager's `emulator.py`. After an app is renamed or a pin changes, `dev/deps/run.sh --sync-upstreams` brings
the list in line. CI fails until it is.

**Pinned releases** follow: the other releases the apps pin, each read from the app's own file in the checkout and
asked at its upstream (`dev/deps/nexus_deps/pins.py`).

| Card | Asked | What moved means |
|---|---|---|
| HelixSR | the latest stable release on GitHub, its notes and the fallback release | A newer release or major version, another fallback in the notes, or a fallback without its zip |
| FFmpeg and libva | FFmpeg's release tags and libva's latest release on GitHub | A newer FFmpeg on the pinned branch, or a newer libva |
| speedtest CLI | Ookla's Homebrew formula | A newer release than Board Test's development tool installs |

A card that moved shows **By hand**, with a row per thing that moved, as pinned → new. Its i says what to do for
each and where the pin is written. Nothing is installed from here. A new pin comes with a release of the app, after
a try on a console. The FFmpeg and libva card has a **Move pin** button when FFmpeg's pinned branch has a newer
release. It runs `tools/move_pin.py ffmpeg` after the same question as **Fix**. The tool checks the release's
signature, then writes the new pin into this checkout. A newer FFmpeg branch is no row and has no Move pin. The card's i names it. The hourly reminder names what moved once. An app that is not in the checkout has no
card. [Upstream releases an app pins or follows](index.md#upstream-releases-an-app-pins-or-follows) describes each pin.

**Python packages** are checked where each app runs: Nexus Dependencies finds every installed app by its launcher and
reads the package versions in that app's Python environment (the suite's shared one, or the app's own). A card
shows the version in each environment, whether it meets the app's requirement, and the latest version on PyPI.
A package that no installed app uses is shown as **Not needed**.
A card whose latest version on PyPI is above an app's cap (the upper bound in its requirement, the end of
`cryptography>=42,<52`) has a **Move cap** button. It runs `tools/move_requirement.py` for that package, after the
same question as **Fix**. The tool raises the caps in the apps' requirements and in the catalog of Nexus
Dependencies, in this checkout, adds the entry to each app's CHANGELOG, then runs the tests of what changed. A
failing test shows in the window. **Fix** and the hourly reminder never move a cap. Afterward, try the apps with the
new version on a console.
 Each installed version is also looked up in
[OSV.dev](https://osv.dev), which collects the GitHub, PyPA and NVD advisories: a green **✓ CVE** means no known
vulnerability, a red **✗ CVE** lists each one by its CVE ID, linked to
[Snyk's vulnerability database](https://security.snyk.io/), with the release that fixes it, and **CVE ?** means the
check could not run (no network) or no installed app has the package.

**External tools** are checked for availability, on your PATH and in `~/.local/bin` and Homebrew, where the apps
also look. Each app says whether it needs the tool (required) or uses it when it is there (optional); the links
open the app's chapter in the wiki. Tools that do their work only as root are marked **Needs root.**; the apps run
them through sudo or pkexec. Remote Play's FFmpeg, inside its native core, is asked for its version through the
app's own Python.

### Fix

**Fix**, beside the check button, is on when something can be fixed; its tooltip says what. A click lists every
command it will run and asks first; **No** changes nothing. **Yes** runs them one after the other in a window that
shows their output and stops at the first that fails. When the commands are over, the check runs again at once,
while that window is still open.

- A Python package that is **Missing**, at a **Wrong version** or that **Needs update** is installed with pip into
  the environment of the app that needs it, at the version the apps in that environment allow (and at least the
  release that fixes a known vulnerability). One command per environment.
- A missing tool an installed app **needs** is installed with Homebrew when Homebrew has it (no restart), else
  layered into the Bazzite image with `rpm-ostree install`, which may ask for your password. A layered package is
  there after a restart: the window says so and gives the command (`systemctl reboot`); Nexus Dependencies never restarts
  by itself. On a flattened image the same package is installed with `pkexec dnf install -y` and is there at once.
- The machine's updates: each card's **Update** command (above), after the packages and the tools.
- A dnf step lists each of its packages with a checkbox in the question, all checked: only the checked ones are
  installed or updated. **All of …** checks them all, or clears them when all were checked; **Yes** is off when
  nothing is left to run. Uncheck the kernel (`linux-ps5`, `kernel`) to keep the one you have.
- Optional tools are left out: the apps work without them. A tool neither Homebrew nor Fedora has (`ujust`, Steam,
  a tool an app brings itself) is left to the app's chapter, which says how to get it.

The catalog says how each tool is installed: `brew` (the Homebrew formula) and `rpm` (the Fedora package).

### The hourly reminder

Every hour (or at the next login, when the machine was off then) Nexus Dependencies runs its check
without a window and, when something needs you, says so in a desktop notification: a Bazzite update waiting for a
reboot, Bazzite's updater failing or not running, the machine's updates (per source, with how many), a venv left
on an older Python, the firmware with news (each piece of news once), a newer emulator build (once), a pinned release that moved (once), Python packages missing or to
update, tools an installed app needs. **Fix…** opens the window and asks to fix it, the same question as the
button; **Open Nexus Dependencies** opens the window. When all is well it says nothing. It is a systemd user timer,
`nexus-deps-reminder.timer`, that `install.sh` adds and `--uninstall` removes;
`systemctl --user disable --now nexus-deps-reminder.timer` switches it off.

### What the statuses mean

Each card has one status, the most urgent that applies. The boxes at the top count them.

| Status | For | Meaning |
|---|---|---|
| **Up to date** | package | Installed where the apps need it, at PyPI's latest version, no known vulnerability. |
| **Update available** | package | PyPI has a newer version. Nothing is wrong. Newer versions come with an app release, after a test. **Move cap** shows when an app's cap leaves the newer version out. Fix leaves it. |
| **Needs update** | package | An installed app needs a newer version, or a newer release fixes a known vulnerability. Fix updates it. |
| **Vulnerable** | package | An installed version has a known vulnerability that no release fixes yet. |
| **Wrong version** | package | An installed version does not meet an app's requirement. Fix installs one that does. |
| **Missing** | package | Not in the Python environment of an installed app that uses it. Fix installs it. |
| **Missing** | tool | Not found, and an installed app needs it. Fix installs it when the catalog says how. |
| **Not installed** | tool | Not found, but the installed apps only use it when it is there. |
| **Available** | tool | Found; the card shows where (and the version, where the check can read one). |
| **Unsupported build** | tool | Found, but in a form the app cannot use. |
| **Not needed** | both | No installed app uses it. |
| **Check failed** | package | PyPI could not be reached (no network). |

The check sends the names and versions of the Python packages to PyPI and OSV.dev, nothing else.

## Flight Recorder

**Nexus Flight Recorder** (`dev/flight/`) writes down what the board does, one line per second. After a crash or a
freeze, the minutes before it are on the disk. A test afterward often cannot bring a fault back, and the recording
shows what the board was doing when it happened.

A system service does the recording, `nexus-flight-recorder.service`. It also runs before you log in. Its files are
in `/var/log/nexus-flight-recorder`, one per day, and the newest 7 days are kept. A day is about 13 MB. A line
reaches the disk within 2 seconds. Each line holds:

- the time, the boot it belongs to and the threads online
- the CPU load and temperature
- the SoC temperature and the warmest board temperature
- the GPU load, clock and temperature, and the GPU's temperature limit
- the fan's duty
- the memory, the GPU memory and the swap in use, and the memory pressure
- the name of the program that used the most CPU in that second

The window shows the service's state in its header. **Recording since** is the time it started. **Today's file** is
its size, and **Days kept** counts the days on the disk. Three pills follow:

- **Install**, **Start** or **Stop** does that with the recorder. It asks for your password.
- **At boot** turns starting with the board on or off. It asks for your password.
- **Open** opens the folder with the files.

Type a time after **Show the minutes around**, such as `00:46`, and pick the day. The table then shows each value's
last, lowest and highest between 5 minutes before and 5 minutes after that time. Without a time it shows the last
10 minutes and follows the recording. The line under the table names the programs that were busiest in those
minutes, and says when the board restarted in them.

The recorder reads the console's own sensors and files in `/proc`. It writes nowhere but its folder. It uses about
2 percent of one thread.

The service runs copies of `recorder.py` and core's `sensors.py`. When the copies are not this checkout's, the
window says so. Nexus Dependencies says so too, in its hourly notification. Its **Nexus Flight Recorder** card
installs this checkout's copies. Both Bazzite suites use the same service and folder. Start the recorder from the
suite of the device it runs on.

`dev/flight/install.sh --uninstall` removes the menu entry and says how to remove the
service.

## Garbage Remover

**Nexus Garbage Remover** (`dev/garbage/`) shows the garbage on this machine and deletes what you check. Garbage is
files nobody needs again, which fill up a disk over time. `tools/clean_caches.py` removes our tools' old leftovers
before every local CI run.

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
| **Claude Code's conversations** | `~/.claude/projects` | `find ~/.claude/projects -mindepth 2 -not -path '~/.claude/projects/*/memory' -not -path '~/.claude/projects/*/memory/*' -delete` |

The size of Homebrew's row leaves out the folders `api`, `bootsnap` and `tool-selection`. `brew cleanup` keeps
them, because Homebrew needs them to run.

The local CI's cache has a row for each suite, such as `ps5-bazzite-ci-local`. It holds the venvs and the downloads the
local CI keeps between runs. `tools/clean_caches.py` only removes a venv that no run used for a week. This row
removes all of it, and the next run builds it again. Leave the row unchecked while a run is going.

Claude Code's conversations are the history of each conversation. Without it an old conversation cannot be
continued. The `memory` folder of each project stays and is not counted. Leave the row unchecked while a
conversation is open.

Each row shows its size, and its tooltip says what the files are. Every row is checked at first. Uncheck a row to
keep that place. **Can be removed** shows the total, and **Checked** shows what **Delete** would remove. **Delete**
asks first and lists each place with its size. The crash dumps belong to the system, so for them the app asks for
your password once. The folders themselves stay, only their content goes. The round symbol at the right of the
title looks again.

Every hour, or at the next login when the machine was off, the app measures the garbage without a window. From
1 GB on, a desktop notification says how much there is, with the largest places. It says so once a day, or sooner
when the garbage grew by another GB. **Open** opens the window. The notification deletes nothing. It is a systemd
user timer, `nexus-garbage-remover-reminder.timer`, that `install.sh` adds and `--uninstall` removes.
`systemctl --user disable --now nexus-garbage-remover-reminder.timer` switches it off.

## Website

**Nexus Website for PS5** (`dev/website/`) writes an article that presents the portal and every app in it.
The article is a web page to share, in the suite's own design. It covers the portal and its apps only, never the
development apps. It has these parts:

- a hero with the headline and the buttons
- the board's numbers, when `copy.md` has them
- the number of apps, categories and quickfixes
- the portal, with a picture of its Settings page
- each category with a picture of its tab and a card per app
- **And more...**, the small touches of the portal and the apps
- the Portal Tour, the four steps to get it, and the links
- the license and the disclaimer from the suite's README, then the notes on the board's numbers

The board's numbers come from the **Specs** part of `copy.md`. Each line is a number, a space and its label.
A label that ends in `*` or `**` gets a small mark. Its note under **Spec notes** starts with the same mark.
The notes show at the bottom of the page.

The links go to the latest release, the wiki, the Portal Tour and the repository on GitHub. **Watch the tour**
and the video's picture play the video itself. Only the footer's link opens the Portal Tour page. Each app's card
opens its chapter of the wiki. An app that changes the board carries **Changes the board** on its card, in the portal's orange.

The article keeps up with the suite by itself. The apps, their order, their categories and their marks come from
`portal/apps.toml`. The words come from `dev/website/nexus_website/copy.md`, with a line for each category and
each app. The window lists every app of the portal with its line. **Apps with a line** turns red when an app has
none. The app's tests fail then too. The pencil after the line under the table opens `copy.md` in your
text editor. Write the new line there, then click the round symbol to read it again.

The pictures of the portal are stills of the real portal from this checkout, in `dev/website/images/shots/`.
`tools/portal_shots.py` takes them offscreen, the way `tools/portal_tour.py` records the Portal Tour. **Screenshots** shows whether they
are **Current**. It says **Out of date** when the portal changed since. Then the **Screenshots** pill takes them
again. For the hero's background, put a picture named `hero.webp` in the app's `images` folder. Without one, the
article draws a purple placeholder.

The pills:

- **Preview** opens the article in the browser. It is one file with the pictures and fonts inside, so a browser
  in a Flatpak shows it whole.
- **Export** writes the article to a new folder in the folder you choose. The folder holds `index.html` with its
  pictures and fonts. An export never writes over a folder that is there already.
  A git checkout, such as the website's folder, is the exception. There, Export writes the files straight into it,
  over the old ones. It removes nothing. Publish then commits and pushes them.
- **Screenshots** takes the stills of the portal again.
- **Text check** runs `tools/text_check.py` on `copy.md`. Its output shows below the table.
- **Publish** sends the article to the website. Its caption counts the files that GitHub doesn't have yet,
  or says **Up to date**. These are files that differ from the website's folder. Files written there but not
  committed or pushed yet count too. The first click asks for the website's folder, the checkout of its repository. The app
  takes only a checkout of `RobertoTorino/ps5-bazzite-suite`, this suite's website, and remembers it.
  Then Publish asks first. It writes the article into the folder and removes the pictures it no
  longer has. It commits only the article's files as "see the changelog" and pushes to GitHub. When the
  commit is there already, it only pushes. The website shows
  the new article a minute or two later. Other files in the folder, such as `.nojekyll`, stay as they are.
  **Other folder…** in the question takes another folder. The pill is off while the website is up to date.

The globe beside the round **i** opens the website in the browser. Its address comes from the website's folder. A
`CNAME` file there gives a domain of your own. Without one, the address is GitHub Pages' address of the repository,
in the form `https://robertotorino.github.io/<repository>/`. The globe is off until Publish knows the folder.

`python -m nexus_website --check` says why the website is behind this checkout, a line each, and exits with 1. It
exits with 0 when the website is up to date. [Nexus Release Tool](releases.md) runs it for its orange banner
**Release the website**.

## Text Check

**Nexus Text Check for PS5** (`dev/textcheck/`) shows what the suite's text check finds. The text check is
`tools/text_check.py`. It reads the text a person reads, such as the wiki, the READMEs and the text in the apps'
windows. Three checks read it:

- **rules**, the rules of `.claude/writing.md`
- **LanguageTool**, for spelling, grammar and American English
- **Vale**, for style and readability

The app runs the tool as a program of its own and shows its results. It checks nothing itself. It reads the
results from the tool's `--json` file and the order of the files from the table the tool prints.

The pills:

- **Check all** checks the whole suite.
- **Check…** opens a menu. **A file…** and **A folder…** check one file or folder of this checkout.
- **Start** keeps one LanguageTool server running for many checks. It runs the tool with `--server start`.
- **Stop** ends that server with `--server stop`.

**Start** is off while the server runs. **Stop** is off while the server is off. Only one run goes at a time, so
the pills are off during a check. The round symbol at the right of the title looks at the server again.

**LanguageTool server** shows the server's state:

| State | What it means |
|---|---|
| **Running** | The shared server runs. Every check uses it. |
| **Off** | Each check starts LanguageTool for itself and stops it afterward. |
| **Not downloaded** | LanguageTool is not on this machine yet. The first check or **Start** downloads it, about 250 MB, once. Then the tool builds its image. |
| **No podman** | The text check needs podman, so every pill is off. Install podman, then click the round symbol. |

The upper table lists the files with problems. The worst file comes first. It has the most problems to fix per
1000 words, as the tool orders them. The columns:

- **To fix**, the problems to fix
- **Per 1000 words**, the problems to fix per 1000 words of the file
- **Advice**, Vale's style hints, such as passive voice
- **Rules**, **LanguageTool** and **Vale**, the problems each check found

Take Vale's advice where the sentence reads better for it. Select a file to see its problems in the lower table.
Each row has the line, the check, the kind, the problem, the text and a suggestion. Hold the pointer over a cell
to read a long text in full.

The line at the bottom says what runs. During a check, it shows the tool's last line, such as how many files it
reads. After the check, it shows the tool's summary. When the tool stops with an error, the line shows the end of
its output in red. Without Vale, for example, it says `This tool needs Vale: brew install vale`.

A long check never holds up the window. When you close the window during a check, the app ends the tool. The tool
then stops the LanguageTool it started for that check.

## Improvements

**Nexus Improvements for PS5** (`dev/improvements/`) keeps the issues of every app of the suite. Each fix of
PS5 Quickfix and each tool of the dashboard has a place of its own in the list, named after the app.

Three pills show the lists. Each pill shows how many issues its list has. A click opens the list:

- **Open issues**: what still has to be done
- **Done issues**: what is finished
- **To copy**: what another suite still needs from this one

The apps are on the left, with the number of their issues. Choose an app to see its issues on the right. **Done
issues** and **To copy** list only the apps that have something in them.

- Check an issue when it is done. The app asks first. **Yes** moves it to **Done issues** with today's date. **No** and
  **Cancel** leave it open.
- Uncheck it there to open it again.
- Click **Add issue** for a new one. Choose its app, type the issue and click **Save**. A note is optional.
- The number of an open issue is its priority in its app. Number 1 is the highest, and a new issue comes last.
- Drag an issue by the dots at its left to change its priority. A line shows where it lands, and Esc stops the drag.
- A word at the right of an issue, such as bc250-windows, says which suite it is for.
- The round i at the right of an issue opens its note. **Edit** changes the note and **Save** keeps it.

Right-click an issue for its menu:

| Choice | Keys | What it does |
|---|---|---|
| **Bold**, **Italic**, **Strikethrough** | Ctrl+B, Ctrl+I, Ctrl+Shift+X | Formats the words you selected. Without a selection, it formats the whole issue. |
| **Edit** | F2 | Changes the text in place. Enter saves it, Shift+Enter starts a new line and Esc brings the old text back. |
| **Note…** | | Opens the note, or an empty one to type. |
| **Move to top**, **Move up**, **Move down** | | Changes the priority of an open issue. |
| **Mark as done** or **Open again** | | Does the same as the check box. |
| **Delete…** | | Deletes the issue and its note. The app asks first. |

Every change is saved at once, in `dev/improvements/issues.json`. The file is in git, so each computer with the
checkout has the same issues. Each suite has a file of its own. The app reads the file again before each change, so a
change made elsewhere in the meantime stays. The round symbol at the right of the title reads the file again.

The file has a list of apps, and each app has a list of issues. An issue has these values:

- `id`: its number, which is not used again. `next` at the top of the file is the next one.
- `text`: the issue, with `**bold**`, `*italic*` and `~~strikethrough~~`
- `note`: a longer text in Markdown
- `tag`: the word at its right
- `copy`: `true` for an issue that belongs under **To copy**
- `done`: the day it was done, as DD-MM-YYYY

Only `id` and `text` are always there. The open issues of an app stand in the order of their priority.
