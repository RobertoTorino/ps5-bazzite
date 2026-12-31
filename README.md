<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

![Status: Beta](https://img.shields.io/badge/status-Beta-8b4fd8)
[![CI](https://github.com/RobertoTorino/ps5-bazzite/actions/workflows/ci.yml/badge.svg)](https://github.com/RobertoTorino/ps5-bazzite/actions/workflows/ci.yml)
[![License: GPL-3.0-or-later](https://img.shields.io/badge/license-GPL--3.0--or--later-blue)](LICENSE)
![Platform: PS5 · Bazzite](https://img.shields.io/badge/platform-PS5%20%C2%B7%20Bazzite-8b4fd8)

# PS5 Bazzite Suite

Control your PlayStation 5 running Bazzite. The portal installs and opens the suite's apps. Board Test is always installed and listed first; it is the only required app.

**Beta:** The suite is in active development. Features and layout may still change between releases.

**Sustainable**: system and device information, and what keeps the board cool.

- <img src="portal/images/apps/board.webp" width="20" height="20" alt=""/> **[PS5 Board Test](apps/board)**: Read-only system details for PlayStation 5 hardware running Bazzite.
- <img src="portal/images/apps/overlay.webp" width="20" height="20" alt=""/> **[PS5 System Overlay](apps/overlay)**: A small always-on-top window with the PS5's live CPU, GPU, memory, fan and temperature values.
- <img src="portal/images/apps/fan.webp" width="20" height="20" alt=""/> **[PS5 Fan Controller](apps/fan)**: The PS5's temperatures and fan, and a thermal guard that warns, cools and shuts down cleanly at a critical temperature.
- <img src="portal/images/apps/compute.webp" width="20" height="20" alt=""/> **[PS5 Compute Units](apps/compute)**: See which compute units of the GPU run and which are locked.
- <img src="portal/images/apps/cores.webp" width="20" height="20" alt=""/> **[PS5 Cores and Threads](apps/cores)**: See the CPU's cores and threads, and test each core under load.
- <img src="portal/images/apps/gpu.webp" width="20" height="20" alt=""/> **[PS5 GPU Manager](apps/gpu)**: Manage the cyan-skillfish GPU governor, with tuning, safe points, profiles and backups.
- <img src="portal/images/apps/ssd.webp" width="20" height="20" alt=""/> **[PS5 SSD Check](apps/ssd)**: Inspect storage health and drive information when supported.
- <img src="portal/images/apps/vram.webp" width="20" height="20" alt=""/> **[PS5 Memory Manager](apps/vram)**: The VRAM split in the loader's vram.txt, with the GTT, TTM limit and swap layout that go with it.
- <img src="portal/images/apps/flight.webp" width="20" height="20" alt=""/> **[PS5 Flight Recorder](apps/flight)**: What the board does, one line per second, kept for the minutes before a crash or a freeze.

**Graphics**: Graphics features and tools for games.

- <img src="portal/images/apps/upscaler.webp" width="20" height="20" alt=""/> **[PS5 Upscaler Manager](apps/upscaler)**: Deploy HelixSR (FSR 3.1 drop-in upscaler with DLSS-style networks) into games.

**System**: Small quickfixes for the board's system.

- <img src="portal/images/apps/quickfix.webp" width="20" height="20" alt=""/> **[PS5 Quickfix](apps/quickfix)**: Small quickfixes for one job each: Board Test's optional tools, MangoHud's config, the memory map, the journal and the boot command line. Always installed.
- <img src="portal/images/apps/garbage.webp" width="20" height="20" alt=""/> **[PS5 Garbage Remover](apps/garbage)**: Finds crash dumps, the Trash and caches that fill up, and deletes what you check.

**Management**: Manage devices, connections, files and passwords.

- <img src="portal/images/apps/sftp.webp" width="20" height="20" alt=""/> **[PS5 SFTP Manager](apps/sftp)**: Transfer files over SFTP and manage SSH servers on Bazzite hosts.
- <img src="portal/images/apps/webcam.webp" width="20" height="20" alt=""/> **[PS5 Webcam Manager](apps/webcam)**: Use a compatible PlayStation camera as a webcam.
- <img src="portal/images/apps/controller.webp" width="20" height="20" alt=""/> **[PS5 Controller Manager](apps/controller)**: Manage DualSense and DualSense Edge controllers.
- <img src="portal/images/apps/cec.webp" width="20" height="20" alt=""/> **[PS5 CEC Manager](apps/cec)**: Turn the TV on and off with the PS5, switch its input and use its remote, over HDMI-CEC.
- <img src="portal/images/apps/bluetooth.webp" width="20" height="20" alt=""/> **[PS5 Bluetooth Manager](apps/bluetooth)**: Pair your Bluetooth keyboard, mouse and controllers at boot, with no USB keyboard or mouse needed.
- <img src="portal/images/apps/password.webp" width="20" height="20" alt=""/> **[PS5 Password Manager](apps/password)**: Makes a random password of 8 or 15 characters with a capital letter, a small letter, a number and a special character, and keeps it nowhere.
- <img src="portal/images/apps/turing.webp" width="20" height="20" alt=""/> **[PS5 Screen Manager](apps/turing)**: CPU, GPU, memory, fan and temperatures on a Turzx USB IPS screen (Turing Smart Screen 3.5").

**Gaming**: Emulators and console tools for games.

- <img src="portal/images/apps/rpcs3.webp" width="20" height="20" alt=""/> **[PS5 RPCS3 Manager](apps/rpcs3)**: Install RPCS3 for PS3 games, manage game libraries, and add games to Game Mode.
- <img src="portal/images/apps/remoteplay.webp" width="20" height="20" alt=""/> **[Remote Play](apps/remoteplay)**: Find, wake, and register PS4 and PS5 consoles on the network, and stream Remote Play.
- <img src="portal/images/apps/clb.webp" width="20" height="20" alt=""/> **[XBOX Remote Play](apps/clb)**: Stream XBOX consoles or XBOX Cloud Gaming after signing in with a Microsoft account.
- <img src="portal/images/apps/shadps4.webp" width="20" height="20" alt=""/> **[PS5 shadPS4 Manager](apps/shadps4)**: Install shadPS4 for PS4 games, manage game libraries, and add games to Game Mode.
- <img src="portal/images/apps/datstation.webp" width="20" height="20" alt=""/> **[PS5 DatStation](apps/datstation)**: Explore PlayStation console history, system versions, region codes, manuals, and news.
- <img src="portal/images/apps/quiz.webp" width="20" height="20" alt=""/> **[PS5 PlayStation Quiz](apps/quiz)**: Play a PlayStation quiz against the clock, and keep your scores and trophies.
- <img src="portal/images/apps/ppsspp.webp" width="20" height="20" alt=""/> **[PS5 PPSSPP Manager](apps/ppsspp)**: Install PPSSPP for PSP games, manage game libraries, and add games to Game Mode.
- <img src="portal/images/apps/pcsx2.webp" width="20" height="20" alt=""/> **[PS5 PCSX2 Manager](apps/pcsx2)**: Install PCSX2 for PS2 games, manage BIOS and game libraries, and add games to Game Mode.
- <img src="portal/images/apps/vita3k.webp" width="20" height="20" alt=""/> **[PS5 Vita3K Manager](apps/vita3k)**: Install Vita3K for PS Vita games and add installed titles to Game Mode.
- <img src="portal/images/apps/xenia.webp" width="20" height="20" alt=""/> **[PS5 Xenia Manager](apps/xenia)**: Install Xenia Canary for XBOX 360 games and add games to Game Mode.
- <img src="portal/images/apps/kytyps5.webp" width="20" height="20" alt=""/> **[PS5 KytyPS5 Manager](apps/kytyps5)**: PS5 games with the KytyPS5-Native emulator. It sets up a tested KytyPS5-Native release, checks what the emulator needs from the board, finds your games and adds them to Steam.
- <img src="portal/images/apps/loader.webp" width="20" height="20" alt=""/> **[PS5 Game Loader](apps/loader)**: Starts your GOG and other Windows games directly, without Steam or Heroic open.

The tools for working on the suite run from a checkout of the repository. They are not portal tiles.
The portal's Development tab opens **[Nexus Dashboard for PS5](dev/dash)**, which opens them all.

- Nexus Release Tool
- Nexus Improvements for PS5
- Nexus Installer Tests
- Nexus Sound Lab
- Nexus TTS
- Nexus Text Check for PS5
- Nexus Website for PS5
- Nexus Remix Studio
- The video tours and the icons

## Install

You install one thing, the portal; it installs the apps. The
[Install page of the wiki](https://robertotorino.github.io/ps5-bazzite/install/) has the few lines to paste into a
terminal. The download itself is the [latest release](https://github.com/RobertoTorino/ps5-bazzite/releases/latest),
which is always the portal's; the other releases are the apps', which the portal downloads for you.

How to use the suite: [the wiki](https://robertotorino.github.io/ps5-bazzite/).

## License

GPL-3.0-or-later, see [LICENSE](LICENSE).

## Disclaimer

PS5 Bazzite is an independent community project, not affiliated with or endorsed by AMD, ASRock, the Bazzite / Universal Blue project, Sony, Microsoft, Valve, or the makers of the emulators and the other programs the apps work with. Bazzite is developed by the Universal Blue project. PlayStation, PS4, PS5, PS3, PS2, PSP, PS Vita, PSN, DualSense and Remote Play are Sony's; XBOX, XBOX 360, XBOX Cloud Gaming, Game Pass and Windows are Microsoft's; Steam, Steam Deck and Big Picture are Valve's; the names of the emulators (shadPS4, KytyPS5-Native, RPCS3, PPSSPP, PCSX2, Vita3K, and Xenia) belong to their owners. The project uses their names only to say what its apps work with.
