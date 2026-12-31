<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

<span class="page-icon">:material-view-grid-outline:</span>

# Apps

**Closing an app.** In every app's window **Escape** closes the window, as its close button does, and so does **B** on a
controller (Circle on a PlayStation controller): first an open menu, then a question or a dialog, then the window
itself. Where Escape already has a meaning in an app (back to the tiles in PS5 DatStation), that comes first. An app
that is busy asks before it closes, as always. The controller's B needs the app to have the focus, and is left out where
the controller belongs to something else: in the two Remote Play apps (a stream's window keeps all its keys too, Escape
among them), in PS5 Controller Manager and in PS5 System Overlay. A controller Steam Input owns sends what its desktop layout
says, by default Escape for B. PS5 Password Manager does not close on Escape or B.

**The controller in an app.** You can work every app with a controller, as you work the portal:

- The d-pad and the left stick move the focus to the nearest control in that direction. Hold a direction to repeat
  it. In a list they move through its rows first, and in an open menu through its entries.
- **A** presses what has the focus. It presses a button or a pill, checks a box, opens a list or picks the entry of
  an open menu.
- **LB** and **RB** open the tab before or after. They pass over a tab that acts at once, such as **Clear logs**.
- **B** closes an open menu, then a question or a dialog, then the window.
- The touchpad of a DualShock 4, a DualSense or a DualSense Edge moves the mouse pointer. Press the pad to click,
  and press it with two fingers on it for a right click. **Touchpad** on the portal's Settings page sets the speed.

The controller only works in the app that has the focus, and only after a moment. So the press that opened an app
never acts in it. The same apps as above leave the controller to what they do, and PS5 Password Manager has none
of it.

**Sustainable**: system and device information, and what keeps the board cool.

| App | What it does |
|---|---|
| ![](../assets/apps/board.webp){ .app-icon } [PS5 Board Test](board.md) | Read-only system details for PlayStation 5 hardware running Bazzite. |
| ![](../assets/apps/fan.webp){ .app-icon } [PS5 Fan Controller](fan.md) | The PS5's temperatures and fan, and a thermal guard that warns, cools and shuts down cleanly at a critical temperature. |
| ![](../assets/apps/compute.webp){ .app-icon } [PS5 Compute Units](compute.md) | See which compute units of the GPU run and which are locked. |
| ![](../assets/apps/cores.webp){ .app-icon } [PS5 Cores and Threads](cores.md) | See the CPU's cores and threads, and test each core under load. |
| ![](../assets/apps/gpu.webp){ .app-icon } [PS5 GPU Manager](gpu.md) | Manage the cyan-skillfish GPU governor, with tuning, safe points, profiles and backups. **Changes the board.** |
| ![](../assets/apps/overlay.webp){ .app-icon } [PS5 System Overlay](overlay.md) | A small always-on-top window with the PS5's live CPU, GPU, memory, fan and temperature values. |
| ![](../assets/apps/ssd.webp){ .app-icon } [PS5 SSD Check](ssd.md) | Inspect storage health and drive information when supported. |
| ![](../assets/apps/vram.webp){ .app-icon } [PS5 Memory Manager](vram.md) | The VRAM split in the loader's vram.txt, with the GTT, TTM limit and swap layout that go with it. **Changes the board.** |
| ![](../assets/apps/flight.webp){ .app-icon } [PS5 Flight Recorder](flight.md) | What the board does, one line per second, kept for the minutes before a crash or a freeze. **Changes the board.** |

**Graphics**: Graphics features and tools for games.

| App | What it does |
|---|---|
| ![](../assets/apps/upscaler.webp){ .app-icon } [PS5 Upscaler Manager](upscaler.md) | Deploy HelixSR (FSR 3.1 drop-in upscaler with DLSS-style networks) into games. |

**System**: Small quickfixes for the board's system.

| App | What it does |
|---|---|
| ![](../assets/apps/quickfix.webp){ .app-icon } [PS5 Quickfix](quickfix.md) | Small quickfixes for one job each: Board Test's optional tools, MangoHud's config, the memory map, the journal, Ethernet First, the boot command line and Bluetooth's ERTM. Always installed. |
| ![](../assets/apps/garbage.webp){ .app-icon } [PS5 Garbage Remover](garbage.md) | Finds crash dumps, the Trash and caches that fill up, and deletes what you check. |

**Management**: Manage devices, connections, files and passwords.

| App | What it does |
|---|---|
| ![](../assets/apps/bluetooth.webp){ .app-icon } [PS5 Bluetooth Manager](bluetooth.md) | Pair your Bluetooth keyboard, mouse and controllers at boot, with no USB keyboard or mouse needed. |
| ![](../assets/apps/controller.webp){ .app-icon } [PS5 Controller Manager](controller.md) | Manage DualSense and DualSense Edge controllers. |
| ![](../assets/apps/cec.webp){ .app-icon } [PS5 CEC Manager](cec.md) | Turn the TV on and off with the PS5, switch its input and use its remote, over HDMI-CEC. |
| ![](../assets/apps/sftp.webp){ .app-icon } [PS5 SFTP Manager](sftp.md) | Transfer files over SFTP and manage SSH servers on Bazzite hosts. |
| ![](../assets/apps/webcam.webp){ .app-icon } [PS5 Webcam Manager](webcam.md) | Use a compatible PlayStation camera as a webcam. |
| ![](../assets/apps/password.webp){ .app-icon } [PS5 Password Manager](password.md) | Makes a random password of 8 or 15 characters with a capital letter, a small letter, a number and a special character, and keeps it nowhere. |
| ![](../assets/apps/turing.webp){ .app-icon } [PS5 Screen Manager](turing.md) | CPU, GPU, memory, fan and temperatures on a Turzx USB IPS screen (Turing Smart Screen 3.5"). |

**Gaming**: Emulators and console tools for games.

| App | What it does |
|---|---|
| ![](../assets/apps/datstation.webp){ .app-icon } [PS5 DatStation](datstation.md) | Explore PlayStation console history, system versions, region codes, manuals, and news. |
| ![](../assets/apps/pcsx2.webp){ .app-icon } [PS5 PCSX2 Manager](pcsx2.md) | Install PCSX2 for PS2 games, manage BIOS and game libraries, and add games to Game Mode. |
| ![](../assets/apps/ppsspp.webp){ .app-icon } [PS5 PPSSPP Manager](ppsspp.md) | Install PPSSPP for PSP games, manage game libraries, and add games to Game Mode. |
| ![](../assets/apps/remoteplay.webp){ .app-icon } [Remote Play](remoteplay.md) | Find, wake, and register PS4 and PS5 consoles on the network, and stream Remote Play. |
| ![](../assets/apps/rpcs3.webp){ .app-icon } [PS5 RPCS3 Manager](rpcs3.md) | Install RPCS3 for PS3 games, manage game libraries, and add games to Game Mode. |
| ![](../assets/apps/shadps4.webp){ .app-icon } [PS5 shadPS4 Manager](shadps4.md) | Install shadPS4 for PS4 games, manage game libraries, and add games to Game Mode. |
| ![](../assets/apps/vita3k.webp){ .app-icon } [PS5 Vita3K Manager](vita3k.md) | Install Vita3K for PS Vita games and add installed titles to Game Mode. |
| ![](../assets/apps/clb.webp){ .app-icon } [XBOX Remote Play](clb.md) | Stream XBOX consoles or XBOX Cloud Gaming after signing in with a Microsoft account. |
| ![](../assets/apps/xenia.webp){ .app-icon } [PS5 Xenia Manager](xenia.md) | Install Xenia Canary for XBOX 360 games and add games to Game Mode. |
| ![](../assets/apps/kytyps5.webp){ .app-icon } [PS5 KytyPS5 Manager](kytyps5.md) | PS5 games with the KytyPS5-Native emulator. It sets up a tested KytyPS5-Native release, checks what the emulator needs from the board, finds your games and adds them to Steam. |
| ![](../assets/apps/quiz.webp){ .app-icon } [PS5 PlayStation Quiz](quiz.md) | Play a PlayStation quiz against the clock, and keep your scores and trophies. |
| ![](../assets/apps/loader.webp){ .app-icon } [PS5 Game Loader](loader.md) | Starts your GOG and other Windows games directly, without Steam or Heroic open. |

The tools for working on the suite run from a checkout of the repository. They are not portal tiles. The portal's
Development tab opens [Nexus Dashboard for PS5](../development/dashboard.md), which opens them all.

- Nexus Release Tool
- Nexus Improvements for PS5
- Nexus Installer Tests
- Nexus Sound Lab
- Nexus TTS
- Nexus Website for PS5
- Nexus Remix Studio
- The video tours and the icons

Apps that change the board must explain their changes and ask before applying them.
