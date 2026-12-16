<!-- SPDX-License-Identifier: GPL-3.0-or-later -->
# Improvements per app

| Number | App name | Description | Improvements needed | Status |
|---|---|---|---|---|
| 1 | PS5 Board Test | Read-only system details for PlayStation 5 hardware running Bazzite. | | |
| 2 | PS5 Upscaler Manager | Deploy HelixSR (FSR 3.1 drop-in upscaler with DLSS-style networks) into games. | | |
| 3 | PS5 RPCS3 Manager | Install RPCS3 for PS3 games, manage game libraries, and add games to Game Mode. | | |
| 4 | Remote Play | Find, wake, and register PS4 and PS5 consoles on the network, and stream Remote Play. | | |
| 5 | XBOX Remote Play | Stream XBOX consoles or XBOX Cloud Gaming after signing in with a Microsoft account. | | |
| 6 | PS5 shadPS4 Manager | Install shadPS4 for PS4 games, manage game libraries, and add games to Game Mode. | | |
| 7 | PS5 DatStation | Explore PlayStation console history, system versions, region codes, manuals, and news. | | |
| 8 | PS5 PlayStation Quiz | Play a PlayStation quiz against the clock, and keep your scores and trophies. | | |
| 9 | PS5 PPSSPP Manager | Install PPSSPP for PSP games, manage game libraries, and add games to Game Mode. | | |
| 10 | PS5 PCSX2 Manager | Install PCSX2 for PS2 games, manage BIOS and game libraries, and add games to Game Mode. | | |
| 11 | PS5 Vita3K Manager | Install Vita3K for PS Vita games and add installed titles to Game Mode. | | |
| 12 | PS5 Xenia Manager | Install Xenia Canary for XBOX 360 games and add games to Game Mode. | | |
| 13 | PS5 SFTP Manager | Transfer files over SFTP and manage SSH servers on Bazzite hosts. | | |
| 14 | PS5 Webcam Manager | Use supported Sony PlayStation cameras as webcams on Bazzite. | The webcam app does not work in bazzite-console, it just does not show any picture. | |
| 15 | PS5 Controller Manager | Manage DualSense and DualSense Edge controllers on Bazzite. | | |
| 16 | PS5 SSD Check | Inspect drive health and information exposed by Bazzite; run an optional filesystem speed test. | | |
| 17 | PS5 System Overlay | A small always-on-top window with the PS5's live CPU, GPU, memory, fan and temperature values. | | |
| 18 | PS5 Fan Controller | The PS5's temperatures and fan, and a thermal guard that warns, cools and shuts down cleanly at a critical temperature. | | |
| 19 | PS5 Compute Units | See which compute units of the GPU run and which are locked. | | |
| 20 | PS5 Cores and Threads | See the CPU's cores and threads, and test each core under load. | | |
| 21 | PS5 GPU Manager | Manage the cyan-skillfish GPU governor, with tuning, safe points, profiles and backups. | | |
| 22 | PS5 CEC Manager | Turn the TV on and off with the PS5, switch its input and use its remote, over HDMI-CEC. | | |
| 23 | PS5 Bluetooth Manager | Pair your Bluetooth keyboard, mouse and controllers at boot, with no USB keyboard or mouse needed. | Service to disconnect the controller after ten minutes. Notification when controller is disconnected. Battery icon percentage in Bluetooth window. | |
| 24 | PS5 Quickfix | Small quickfixes for one job each: Board Test's optional tools, MangoHud's config, the memory map, the journal, Ethernet First and the boot command line. Always installed. | | |
| 25 | PS5 Quickfix: Quickfix | The optional tools Board Test's tests use: which are there, and their installer. | | |
| 26 | PS5 Quickfix: MangoHud Config | Open or create MangoHud's config, edit and save it; turn on the FPS log Board Test reads. | | |
| 27 | PS5 Quickfix: Game Memory Map | Raise vm.max_map_count, the number of memory areas a game may map. | | |
| 28 | PS5 Quickfix: Persistent Journal | Keep the system journal on the disk, so the logs of a boot that crashed can be read after it. | | |
| 29 | PS5 Quickfix: Ethernet First | Turn the Wi-Fi off while a network cable is connected, and on again when the cable is gone. | | |
| 30 | PS5 Quickfix: Boot Command Line | Edit cmdline.txt, the kernel command line the PS5 loader starts Linux with. | | |
| 31 | PS5 Quickfix: Bluetooth ERTM On | Turn on Bluetooth's ERTM mode, which sending files over Bluetooth needs (bluetooth.disable_ertm=0). | | |
| 32 | PS5 Password Manager | Makes a random password of 8 or 15 characters with a capital letter, a small letter, a number and a special character, and keeps it nowhere. | | |
| 33 | PS5 Screen Manager | CPU, GPU, memory, fan and temperatures on a Turzx USB IPS screen (Turing Smart Screen 3.5"). | | |
| 34 | PS5 KytyPS5 Manager | PS5 games with the KytyPS5-Native emulator. It sets up a tested KytyPS5-Native release, checks what the emulator needs from the board, finds your games and adds them to Steam. | | |
| 35 | PS5 Memory Manager | The VRAM split in the loader's vram.txt, with the GTT, TTM limit and swap layout that go with it. | | |
| 36 | Nexus Dashboard for PS5 | One door to the tools for working on the suite. Its tiles start the development apps of the checkout. | App to test the ui tester app like a user would use it.<br>A tool to write the release notes in CHANGELOG.md and set the date time correctly there. View and edit the CHANGELOG.md. Check the file and fix it if it is incorrect. | |
| 37 | Nexus Dashboard for PS5: Portal video tour | Records the portal's video tour from the checkout. It runs about three minutes, with a voice and music, at 1080p or 4K. | A video tour of the Nexus Dashboard similar to the portals tour. | |
| 38 | Nexus Dashboard for PS5: Apps video tour | Records a short video tour of each app you check, from the checkout. Each runs about 40 seconds, with music, at 1080p or 4K. | An app video tour for the Apps in Nexus Dashboard, similar to the apps video tour. | |
| 39 | Nexus Dashboard for PS5: Convert icons | Makes a category's icons from new images, and their copies in the suite's apps. | | |
| 40 | Nexus Dashboard for PS5: Close issues | Shows the open issues on GitHub and closes the ones you check. | | |
| 41 | Nexus Dependencies for PS5 | Shows the Python packages and external tools of the suite's apps installed on this machine, which apps use them, and what is missing or must be updated. | | |
| 42 | Nexus Flight Recorder | Writes down what the board does, one line per second, so the minutes before a fault are there afterward. | | |
| 43 | Nexus Garbage Remover | Finds the garbage on this machine and deletes the places you check. | | |
| 44 | Nexus Improvements for PS5 | Fills in this table: choose an app, type its improvements and status, and save them into its row. | | |
| 45 | Nexus Installer Tests | Runs the suite's installer tests one at a time, with their live output and each one's result. | | |
| 46 | Nexus Release Tool | The suite's release front end. It writes the versions, CHANGELOG entries, pins and portal bump of a release. | | |
| 47 | Nexus Sound Lab | Makes and tries short sound effects for the suite's windows. | | |
| 48 | Nexus Remix Studio | Mixes a voice with a synthesized background and saves the result as a sound file. | save settings in a preset.<br>save test recording as project, with sound, voice and settings. | |
| 49 | Nexus TTS | Speaks an English text in a natural voice and saves the speech as a sound file. | Check for updates.<br>Add male voices. | |
| 50 | Nexus Text Check for PS5 | Shows what the suite's text check finds, with the files worst first and their problems per check. | | |
| 51 | Nexus Website for PS5 | Writes an article that presents the portal and every app in it. | Better design similar to bc250-bazzite | |
