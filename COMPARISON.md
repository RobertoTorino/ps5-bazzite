<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

# Comparison tables for PS5 Bazzite

Everything bc250-bazzite holds, with its counterpart in ps5-bazzite. Of the 33 apps, 28 have a counterpart on the
PS5 and 5 have none.

These tables are a first inventory. No row is settled yet. The owner goes through them app by app, and a row gets
its final place and its 🟢 only then.

The tables are there for five questions.

| Question | Where |
|---|---|
| What is ported to the PS5 | "Yes", a row with 🟢 |
| What is ported and not finished | "Yes", a row with 🔴 |
| What is not ported, with an alternative | "No, but there are alternatives" |
| What is not ported, and why | "No" |
| What has nothing on the PS5 to port to | "Nothing to port to" |

The Done column marks each item ported to the PS5. 🟢 means the port is finished. It does what the bc250-bazzite
item does, except what the PS5 does not have. 🔴 means the port is not finished, or not gone through yet with the
owner. Every row is 🔴 today.

## How it was taken

- **The code.** Both checkouts were compared on 13 December 2026, file by file, after the device names were made
  equal. The Notes column holds what that comparison found. It is a finding to go through, not a decision.
- **The PS5.** "Measured" means a read-only command on our PS5 on 13 December 2026. It is a CFI-1100A with GPU
  `1002:13fb`, on kernel 7.3.3 with our patches, started with `idle=halt`.
- **The design.** The Design column compares the code of 13 December 2026: every color, size, font, margin and drawn
  symbol in each app's own files, and core's `theme.py`, `widgets.py` and `symbols.py`. Core's design code is the
  same on both sides, apart from the name of the settings folder. "The same in code" does not say the windows look
  the same. No pictures were compared yet. When an app is gone through, its window is put next to bc250-bazzite's.
- **Leads.** A lead comes from another project or from reading code. It is untested on our PS5.
- **The place of a row.** The table a row is in is a first placement from those findings.

bc250-bazzite's and ps5-bazzite's version numbers count separately and say nothing here. Most apps were never tried
on a PS5, and the Notes say so where the suite itself records it.

**One gap in every row.** bc250-bazzite's window text, READMEs and wiki were rewritten to the writing standard from
22 November 2026 on. ps5-bazzite's were not (action list, row 11). The rows below do not repeat it.

## Yes

Has a counterpart in ps5-bazzite.

| # | Done | App | BC250 Bazzite | PS5 Bazzite | Description | Design | Notes |
|---|---|---|---|---|---|---|---|
| P1-1 | 🔴 | `check`, `board` | BC-250 Board Test | PS5 Board Test | Diagnostics, stress test and benchmarks | The same in code, without the two System score boxes | Gone through, see "P1-1, Board Test" below. A real port, with six tests of its own (54 to 59). The System score and the CPU Voltage test are left out (P2-4, P3-2). Open: the eleven `ps5-report` items (action list, row 10). Test 22 still runs `sensors` (`PS5-ANALYSIS.md`, a lead). |
| P1-2 | 🔴 | `gpu` | BC-250 GPU Manager | PS5 GPU Manager | Manages the GPU governor, with a sweep script | The same in code | A renamed copy. It manages the cyan-skillfish governor, which is not installed on the PS5, and PS5 Board Test's test 18 warns against it. The sweep asks for GPU `1002:13fe` and stops. Our PS5 has `1002:13fb` (measured). Nothing reads the PS5's own `ps5-gpufreq`. A port needs a part for `ps5-gpufreq` and `ps5_gpufreq.temp_limit` |
| P1-3 | 🔴 | `compute` | BC-250 CU Unlock | PS5 Compute Units | The BC-250's tests and applies a GPU CU unlock. The PS5's shows which CUs run and which are locked | Its own since 13 December 2026. Not released | Writing the CU registers on a running GPU hung it on our PS5 on 13 December 2026, so the test and the unlock are gone. The kernel's own `amdgpu.ps5_cu_unlock=3` turns the locked CUs on at boot, set by GPU CU Unlock in PS5 Quickfix. Our PS5 runs 40 of 40 CUs with it (measured 13 December 2026). The app reads the driver's count without a password and the masks with umr. The script no longer asks for `1002:13fe`. A Read with umr in the new window has not run yet. The window's design waits for the owner's OK. |
| P1-4 | 🔴 | `cores` | BC-250 Core Unlock | PS5 Cores and Threads | The BC-250's tests the 8-core unlock. The PS5's shows the cores and threads and tests each core | Its own since 13 December 2026. Not released | The PS5 runs 8 cores and 16 threads already (measured), so the unlock is gone. The map of the cores and the test per core stay. The script no longer asks for `1002:13fe`. It tests all cores together, then each core alone, in one boot. Tried on our PS5 on 13 December 2026 with one 60 s round of the control and of core 3. A full test has not run yet. The window's design waits for the owner's OK. |
| P1-5 | 🔴 | `fan` | BC-250 Fan Control | PS5 Fan Controller | The fan and a thermal guard | The same in code | A real port to `ps5_fan`. No fan speed and no stopped-fan alarm, as `ps5_fan` reports no RPM (measured). Open: editing the curve, the fan mode and a target temperature, which neither suite has (action list, rows 8 and 9). Not tried next to the `ps5fan` service |
| P1-6 | 🔴 | `vram` | BC-250 Memory Manager | PS5 Memory Manager | The VRAM split, GTT and swap | The same in code | A real port. The split is `vram.txt` of the loader, where the BC-250 has CMOS. The profiles' values are the BC-250's and are not tested on a PS5. The emulator profile's three driver options are not tested either |
| P1-7 | 🔴 | `cec` | BC-250 CEC Manager | PS5 CEC Manager | Controls the TV over HDMI-CEC | The same in code | A real port to the kernel's `ps5-cec`. The boot service and the converter workaround are left out (P3-3, P4-3). The PS5 has the Power button more (P5-4). Open are the wake-press bug in `cec.md` of the image, and the image's `ps5-cec-tv` next to it |
| P1-8 | 🔴 | `btpair`, `bluetooth` | BC-250 Bluetooth Manager | PS5 Bluetooth Manager | Pairs Bluetooth devices at boot | The same in code | The same code. Not tested is a controller paired in both systems, next to the image's `ps5-bt-sync`. `PS5-ANALYSIS.md` read that in the code |
| P1-9 | 🔴 | `overlay` | BC-250 System Overlay | PS5 System Overlay | CPU, GPU, fan and temperatures on top | The same in code | A real port. SoC, board and GPU limit in place of the BC-250's power, voltage and VRM rows (P3-1). The fan shows duty and mode |
| P1-10 | 🔴 | `ssd` | BC-250 SSD Check | PS5 SSD Check | The health of the SSDs | The same in code | The same code, with one thing missing. bc250-bazzite opens the folder after a screenshot is saved |
| P1-11 | 🔴 | `quickfix` | BC-250 Quickfix | PS5 Quickfix | Small windows for one job each | The same in code. The window of Boot Command Line is the PS5's own | A real port. It edits `cmdline.txt` where the BC-250 uses `rpm-ostree kargs`. Its quickfixes are the rows below. Open: it still offers `lm_sensors` (`PS5-ANALYSIS.md`, a lead) |
| P1-12 | 🔴 | `quickfix` | Quickfix | Quickfix | Installs the tools the apps use | The same in code | Knows `dnf` on a flattened image |
| P1-13 | 🔴 | `quickfix` | MangoHud Config | MangoHud Config | Edits MangoHud's config and its FPS log | The same in code | |
| P1-14 | 🔴 | `quickfix` | Game Memory Map | Game Memory Map | Raises `vm.max_map_count` | The same in code | |
| P1-15 | 🔴 | `quickfix` | Persistent Journal | Persistent Journal | Keeps the system journal on the disk | The same in code | |
| P1-16 | 🔴 | `quickfix` | Bluetooth ERTM On | Bluetooth ERTM On | `bluetooth.disable_ertm=0` | The same in code | Written to `cmdline.txt` |
| P1-17 | 🔴 | `clb` | BC-250 XB Remote Play | XBOX Remote Play | XBOX Remote Play and Cloud Gaming | The same in code | The window's Wiki link opens the README, not the wiki chapter |
| P1-18 | 🔴 | `consoles`, `remoteplay` | BC-250 PS Remote Play | Remote Play | PS4 and PS5 Remote Play | The same in code | The PS5 is one step ahead with FFmpeg 7.1.6, which is not tried. Not verified are HEVC and a VA-API decoder on the PS5 |
| P1-19 | 🔴 | `datstation` | Bazzite DatStation | PS5 DatStation | PlayStation history, guides and news | The same in code | |
| P1-20 | 🔴 | `quiz` | BC-250 PlayStation Quiz | PS5 PlayStation Quiz | A PlayStation quiz against the clock | The same in code | Beta in both suites. Not tried on a PS5 (action list, row 24) |
| P1-21 | 🔴 | `password` | BC-250 Password Manager | PS5 Password Manager | Makes a random password, keeps none | The same in code | |
| P1-22 | 🔴 | `pcsx2` | BC-250 PCSX2 Manager | PS5 PCSX2 Manager | PS2 games with PCSX2 | The same in code | Built, not tried on a PS5. See the action list, rows 19 to 22. The wiki's "tried on the board" is the BC-250's text |
| P1-23 | 🔴 | `ppsspp` | BC-250 PPSSPP Manager | PS5 PPSSPP Manager | PSP games with PPSSPP | The same in code | As P1-22 |
| P1-24 | 🔴 | `rpcs3` | BC-250 RPCS3 Manager | PS5 RPCS3 Manager | PS3 games with RPCS3 | The same in code | As P1-22 |
| P1-25 | 🔴 | `shadps4` | BC-250 shadPS4 Manager | PS5 shadPS4 Manager | PS4 games with shadPS4 | The same in code | Built, not tried on a PS5. See the action list, rows 19, 21 and 22 |
| P1-26 | 🔴 | `vita3k` | BC-250 Vita3K Manager | PS5 Vita3K Manager | PS Vita games with Vita3K | The same in code | As P1-25. The PS5 is one build ahead (4594) |
| P1-27 | 🔴 | `xenia` | BC-250 Xenia Manager | PS5 Xenia Manager | XBOX 360 games with Xenia | The same in code | As P1-25 |
| P1-28 | 🔴 | `kytyps5` | BC-250 KytyPS5 Manager | PS5 KytyPS5 Manager | PS5 games with KytyPS5 | The same in code | Missing: the Screen setting column of 1 December 2026 and its wiki section. The memory check uses the BC-250's values and says so in the window. The emulator was never run on a PS5 (action list, row 7) |
| P1-29 | 🔴 | `upscaler` | BC-250 Upscaler Manager | PS5 Upscaler Manager | Puts HelixSR into games | The same in code | Nothing records a try on a PS5. The CHANGELOG lacks the design entry of 5 December 2026, and the code has it |
| P1-30 | 🔴 | `turing` | BC-250 Screen Manager | PS5 Screen Manager | System values on a Turzx USB screen | The same in code | A real port, with 12 tiles where the BC-250 has 16. No power and VRM tiles (P3-1). SoC temperature and fan duty are added. To watch is that it reads `ps5_fan` every second, a lead from `PS5-ANALYSIS.md` |
| P1-31 | 🔴 | `controller` | BC-250 Controller Manager | PS5 Controller Manager | DualSense battery, firmware and profiles | The same in code | The app says itself it is not validated on a PS5. The firmware question promises a profile backup for every controller, and only an Edge has one. The idle-off service is installed only on request, where the BC-250 always has it |
| P1-32 | 🔴 | `sftp` | BC-250 SFTP Manager | PS5 SFTP Manager | Moves files over SFTP | The same in code | The PS5 has more (P5-5) |
| P1-33 | 🔴 | `webcam` | BC-250 Webcam Manager | PS5 Webcam Manager | The PS5 HD Camera as a webcam | The same in code | One thing is missing. bc250-bazzite opens the folder after a screenshot is saved. The app says itself it is not validated on a PS5. Not measured is whether the PS5's USB needs Reduced bandwidth |
| P1-34 | 🔴 | `portal` | BC250 Bazzite Suite | PS5 Bazzite Suite | Installs, updates and starts the apps | The same in code | The same modules |
| P1-35 | 🔴 | `portal` | The row of nineteen symbols | The row of nineteen symbols | Wiki, Portal Tour, Website, Changelog and the shortcuts | The same in code | |
| P1-36 | 🔴 | `portal` | Settings | Settings | Desktop icons, sound, music, theme, wallpaper, clock, weather and touchpad | The same in code | The text silver of 5 December 2026 is in core's `theme.py` on both sides |
| P1-37 | 🔴 | `portal` | Sys info | Sys info | What the board reports | The same in code | |
| P1-38 | 🔴 | `portal` | Changelog | Changelog | The portal's releases | The same in code | |
| P1-39 | 🔴 | `portal` | Portal update | Portal update | Finds and installs a newer portal | The same in code | |
| P1-40 | 🔴 | `portal` | Development tab | Development tab | One tile that starts Nexus Dashboard | The same in code | |
| P1-41 | 🔴 | `portal` | Portal Tour | Portal Tour | The video of the portal | The same in code | Needs a new recording or a stamp for the Quiz and KytyPS5 tiles (action list, rows 7 and 24) |
| P1-42 | 🔴 | `core` | `bc250_core` | `ps5_core` | The code every app shares | The same in code | `sensors.py` is a real port and has no test in core. `wifi.py` is not there: only BC-250 Board Test uses it |
| P1-43 | 🔴 | `dev/dash` | Nexus Dashboard for BC-250 | Nexus Dashboard for PS5 | One door to the development apps | The same in code | |
| P1-44 | 🔴 | `dev/dash` | Test local apps | Test local apps | Starts the portal and the apps from the checkout | The same in code | |
| P1-45 | 🔴 | `dev/dash` | Portal video tour | Portal video tour | Records the portal's tour | The same in code | |
| P1-46 | 🔴 | `dev/dash` | Apps video tour | Apps video tour | Records a short tour of each app | The same in code | |
| P1-47 | 🔴 | `dev/dash` | Convert icons | Convert icons | Makes a category's icons from images | The same in code | |
| P1-48 | 🔴 | `dev/deps` | Nexus Dependencies for BC-250 | Nexus Dependencies for PS5 | Packages, tools and their updates | The same in code | Its own catalog of 30 apps. The governor's entry still says "made for the BC-250's GPU" (with P1-2) |
| P1-49 | 🔴 | `dev/flight` | Nexus Flight Recorder | Nexus Flight Recorder | Records what the board does per second | The same in code | A real port: SoC, board, GPU limit and fan duty |
| P1-50 | 🔴 | `dev/garbage` | Nexus Garbage Remover | Nexus Garbage Remover | Finds and deletes garbage on the machine | The same in code | |
| P1-51 | 🔴 | `dev/improvements` | Nexus Improvements for BC-250 | Nexus Improvements for PS5 | Fills in `IMPROVEMENTS.md` | The same in code | The same code |
| P1-52 | 🔴 | `dev/itests` | Nexus Installer Tests | Nexus Installer Tests | Runs the installer tests | The same in code | |
| P1-53 | 🔴 | `dev/nrt` | Nexus Release Tool | Nexus Release Tool | The release front end | The same in code | The PS5 has more (P5-6) |
| P1-54 | 🔴 | `dev/sounds` | Nexus Sound Lab | Nexus Sound Lab | Makes short sound effects | The same in code | |
| P1-55 | 🔴 | `dev/studio` | Nexus Remix Studio | Nexus Remix Studio | Mixes a voice with a background | The same in code | |
| P1-56 | 🔴 | `dev/text` | Nexus TTS | Nexus TTS | Speaks a text and saves the speech | The same in code | |
| P1-57 | 🔴 | `dev/textcheck` | Nexus Text Check for BC-250 | Nexus Text Check for PS5 | Shows what the text check finds | The same in code | |
| P1-58 | 🔴 | `dev/website` | Nexus Website for BC-250 | Nexus Website for PS5 | Writes the article about the suite | The same in code | The owner's note: a better design, like bc250-bazzite's (`IMPROVEMENTS.md`, row 51) |
| P1-59 | 🔴 | `tools` | `app_tour.py`, `record-app-tour.sh` | The same files | The video tour of one app | - | |
| P1-60 | 🔴 | `tools` | `portal_tour.py`, `record-tour.sh` | The same files | The video tour of the portal | - | |
| P1-61 | 🔴 | `tools` | `check-release.sh` | `check-release.sh` | The portal checks of a release | - | |
| P1-62 | 🔴 | `tools` | 39 other files in `tools/` | The same 39 files | Checks, releases, icons, design and CI | - | No file is on one side only |
| P1-63 | 🔴 | `tools` | 50 installer tests | 45 installer tests | One test for each installer | - | The five without a test here belong to the five apps that are not ported |
| P1-64 | 🔴 | `wiki` | Covers from SteamGridDB | The same chapter | How the game managers get pictures | The wiki's style sheet is the same, except the rules for the BC-250's photos | |
| P1-65 | 🔴 | `wiki` | Recording and screenshots | The same chapter | Recording a game from a game manager | The wiki's style sheet is the same, except the rules for the BC-250's photos | |
| P1-66 | 🔴 | `wiki` | 10 development chapters | 6 development chapters | How the apps work inside | The wiki's style sheet is the same, except the rules for the BC-250's photos | Missing: `board-test.md`, `board-test-internals.md`, `board-test-plan.md` and `memory-manager.md`. Both apps are on the PS5 |
| P1-67 | 🔴 | `portal` | A test of the wiki's home picture | - | `test_wiki_picture.py` | - | The tool and the picture are there, the test is not |
| P1-68 | 🔴 | root | `DESIGN.md`, `design/colors` | The same files | Every color, font and size, with a block per color | 1023 lines against 968, with the same headings. The colors without a block here belong to the apps that are not ported and to the System score | |

## No, but there are alternatives

No counterpart in ps5-bazzite, and each has something on the PS5 for the same job.

| # | App | BC250 Bazzite | PS5 Bazzite | Description | Why not, and the alternative |
|---|---|---|---|---|---|
| P2-1 | `ace` | BC-250 ACE Queues | - | Async compute for games, with a patched RADV | The script asks for GPU `1002:13fe`. Its patch lifts Mesa's block on the compute queue of GFX1013. RADV names the PS5's GPU GFX1013 too (measured). Not measured: whether the same block and the same fix hold on the PS5. First test: read whether RADV offers a compute queue on the PS5, with `vulkaninfo` |
| P2-2 | `mesh` | BC-250 Mesh Shaders | - | Mesh shaders for games, with a patched RADV | The script knows the BC-250's GPUs only. RADV on the PS5 does not offer `VK_EXT_mesh_shader` (measured, Mesa 26.2.6). Lead, untested: ps5-bazzite-deck v3.0 ships DirectMesh as its Vulkan driver, with a `ps5-directmesh` tool |
| P2-3 | `led` | BC-250 LED Manager | - | Sets the Ethernet port's LEDs | It needs a network driver that puts its LEDs in `/sys/class/leds`. The PS5's driver, `mts`, puts none there (measured). The PS5's own light is there: 32 presets as `ps5:<preset>:indicator` (measured). PS5 CEC Manager's standby already sets one. A light bar app would be a new app, not a port |
| P2-4 | `check` | The System score in Board Test | - | The board against a stock BC-250, which scores 100 | The reference is a stock BC-250 with BIOS 5.00. On the PS5, the benchmark scores against a baseline saved on the same PS5. Dropped for the PS5 (owner, 13 December 2026) |
| P2-5 | `quickfix` | Fix GPU Metrics | - | The real GPU load in `gpu_metrics` | A setting of the BC-250's GPU governor. The PS5's kernel gives the load itself, in `gpu_busy_percent` (kernel 7.3.1 on). PS5 System Overlay and PS5 Board Test read it |
| P2-6 | `quickfix` | Sensors Module | - | Loads the SuperIO chip's driver at boot | For the BC-250's nct6683. The PS5's temperatures and fan duty come from `ps5_fan`, which the kernel loads itself (measured) |
| P2-7 | `quickfix` | IOMMU Off | - | `amd_iommu=off` | No tile of its own. Boot Command Line (P5-2) sets the same word in `cmdline.txt`. Our PS5 has 10 IOMMU groups, so its IOMMU is on (measured) |
| P2-8 | `quickfix` | CPU Mitigations Off | - | `mitigations=off` | No tile of its own. The PS5's `cmdline.txt` has it already (measured), and Boot Command Line (P5-2) shows and edits it |

## No

No counterpart in ps5-bazzite, and no alternative is known.

| # | App | BC250 Bazzite | PS5 Bazzite | Description | Why not |
|---|---|---|---|---|---|
| P3-1 | `quickfix` | VRM Sensors | - | Builds and loads the regulator's module | The module reads the BC-250's regulator through its nct6687 chip. The PS5's sensors show no voltage, current or power. `ps5_fan`, `k10temp`, `amdgpu` and `nvme` give temperatures only (measured). Not measured is whether the PS5 has a regulator that Linux can read. With it go the power, voltage and VRM rows of System Overlay and Screen Manager |
| P3-2 | `check` | Test 46, CPU Voltage, in Board Test | - | The CPU's and GPU's voltage, and what each core asks for | The same reason as P3-1. The BC-250 reads `amdgpu`'s voltage files, and the PS5's `amdgpu` has none (measured) |
| P3-3 | `cec` | The converter workaround in CEC Manager | - | 8 bpc and a new handshake for the DP-to-HDMI converter | The PS5 has HDMI of its own. Our kernel patch 0001 holds the PS5's HDMI at 8 bpc |
| P3-4 | `core` | `wifi.py` | - | Reads every Wi-Fi adapter with its driver and firmware | Only BC-250 Board Test's test 53 uses it, for USB and PCIe sticks. PS5 Board Test reads the PS5's built-in Wi-Fi itself |

## Nothing to port to

What the item works on is not on the PS5. Each row names the reading. A row leaves this table when a reading
changes.

| # | App | BC250 Bazzite | PS5 Bazzite | Description | The reading on the PS5 |
|---|---|---|---|---|---|
| P4-1 | `bios` | BC-250 BIOS Reader | - | The BIOS settings, read-only | It reads the UEFI variable `AmdSetup` and the BIOS flash chip. The PS5 under Linux has no `/sys/firmware/efi` (measured). The PS5's loader starts Linux, and its settings are the files `cmdline.txt` and `vram.txt`. PS5 Board Test reads those (test 54) and the firmware versions (test 58) |
| P4-2 | `acpi` | BC-250 Persistent ACPI | - | CPU C-states and frequency scaling | It adds ACPI tables through GRUB. The PS5 under Linux has no ACPI tables and no GRUB (measured). What the app brings is there another way: our kernel has `ps5-cpufreq` with boost (measured). C-states are open. Our PS5 starts with `idle=halt` and has no cpuidle driver (measured). See `power.md` of the image, item 4 |
| P4-3 | `cec` | The boot service in CEC Manager | - | Names the board on the TV and wakes the TV before login | The PS5's kernel does it itself (`ps5_cec.one_touch_play`), so the app adds nothing |
| P4-4 | `tools` | Installer tests for ACE, ACPI, BIOS, LED and Mesh | - | One test for each installer | They follow their apps |

## Only in PS5 Bazzite

What ps5-bazzite holds that bc250-bazzite does not.

| # | App | BC250 Bazzite | PS5 Bazzite | Description | Notes |
|---|---|---|---|---|---|
| P5-1 | `quickfix` | - | Ethernet First | Turns Wi-Fi off while a network cable is connected | Not in bc250-bazzite |
| P5-2 | `quickfix` | - | Boot Command Line | Edits `cmdline.txt` of the PS5 loader | The BC-250 boots with GRUB |
| P5-3 | `board` | - | Tests 54 to 59 in Board Test | The loader and its partition, HDMI, Bluetooth, ps5-linux-tools, firmware versions and USB storage | The PS5's own parts |
| P5-4 | `cec` | - | The Power button in CEC Manager | A press puts the TV in standby and the PS5 to sleep | With a standby unit for the light bar and the boost |
| P5-5 | `sftp` | - | A question before sshd starts or stops, and an install hint that knows `dnf` | In SFTP Manager | Can go back to bc250-bazzite |
| P5-6 | `dev/nrt` | - | An error box and a log for an error nobody caught | In Nexus Release Tool | Can go back to bc250-bazzite |
| P5-7 | `wiki` | - | The boot partition | The chapter `boot-partition.md` | The PS5 loader's files |
| P5-8 | `portal` | - | Uninstall with `--purge` removes the shared settings | In the portal's `install.sh` | |
| P5-9 | root | - | `PS5-ANALYSIS.md`, `ACTION-LIST.md`, `COMPARISON.md` | The analysis, the open work and these tables | |
| P5-10 | `quickfix` | - | GPU CU Unlock | Turns on the GPU's locked compute units from the next boot, with `amdgpu.ps5_cu_unlock=3` on `cmdline.txt` | Built on 13 December 2026 like Bluetooth ERTM On, not released. The PS5 unlocks at driver start. The BC-250's way, `umr` writes while the system runs, hung the GPU on a PS5. Its window does not follow the design rules yet (owner, 13 December 2026) |

## App by app

Each app of the "Yes" table gets its own part here when it is gone through. The row above keeps the short form.

### P1-1, Board Test

Gone through on 13 December 2026. Not settled: the owner decides on the open points at the end.

| | BC250 lines | PS5 lines | Difference |
|---|---|---|---|
| Board Test, script and window code | 12468 | 12032 | -436 |

**How it was taken**

- **The script.** `apps/check/test-board.sh` against `apps/board/test-board.sh`, split per test. The tables give
  the lines on each side and the difference. A line is any line of the file.
- **The window.** Both windows were started from the two checkouts on our PS5, without a screen, with an empty home
  folder. Each page was saved as a picture, 16 for bc250-bazzite and 17 for ps5-bazzite.

**The tests**

bc250-bazzite has 55 tests and ps5-bazzite has 60. 54 are on both sides. Test 46 is only on the BC-250, and tests 54
to 59 are only on the PS5.

| Test | Name | BC250 lines | PS5 lines | Difference | What differs |
|---|---|---|---|---|---|
| - | The part before the first test | 449 | 469 | +20 | Options, helpers and the lines the log leaves out |
| 00 | Platform Identification | 76 | 64 | -12 | The BIOS check is gone. New are the `ps5-linux` drivers, the kernel package, and that the loader's `bzImage` is the running kernel |
| 01 | Check All Running Services | 7 | 7 | +0 |  |
| 02 | Failed Units | 14 | 23 | +9 | More on the PS5. Two units that fail on a flattened image are named as expected, not as a fault |
| 03 | System Uptime | 7 | 7 | +0 |  |
| 04 | Network Connectivity | 12 | 12 | +0 |  |
| 05 | DNS Resolution | 18 | 18 | +0 |  |
| 06 | Public Internet Access | 13 | 13 | +0 |  |
| 07 | Open Ports | 15 | 15 | +0 |  |
| 08 | System Clock NTP Synchronization | 12 | 12 | +0 |  |
| 09 | Disk Configuration | 8 | 8 | +0 |  |
| 10 | NVMe Devices | 203 | 203 | +0 |  |
| 11 | Resource Consumption | 7 | 7 | +0 |  |
| 12 | Boot Time | 15 | 15 | +0 |  |
| 13 | Security Configuration | 23 | 23 | +0 |  |
| 14 | Memory and Swap | 130 | 130 | +0 |  |
| 15 | Boot Logs | 16 | 16 | +0 |  |
| 16 | System Journal | 22 | 22 | +0 |  |
| 17 | amdgpu Driver | 22 | 22 | +0 |  |
| 18 | GPU Governor (ps5-gpufreq) | 45 | 33 | -12 | Rewritten. The BC-250 checks the governor service. The PS5 reads `ps5-gpufreq`, and warns when a governor made for other hardware runs |
| 19 | GPU Frequency Scaling | 29 | 52 | +23 | Rewritten. `pp_dpm_sclk` on the BC-250, the steps of `ps5-gpufreq` on the PS5. New is a warning when the GPU runs a higher clock than `ps5-gpufreq` says |
| 20 | Vulkan / Mesa | 62 | 62 | +0 |  |
| 21 | Compute Unit (CU) Count | 121 | 28 | -93 | Rewritten. The BC-250 reads the live registers with `umr`, 24 to 40 CUs. The PS5 reads the kernel and RADV, 36 CUs |
| 22 | Hardware Sensors | 114 | 65 | -49 | Rewritten. nct6683 and fan speed on the BC-250. `ps5_fan`, `k10temp`, `amdgpu` and NVMe on the PS5. Both run `sensors` when it is installed |
| 23 | IOMMU | 24 | 13 | -11 | Reworded. The BC-250 fails with the IOMMU on. The PS5 only reports it |
| 24 | CPU Mitigations | 37 | 36 | -1 |  |
| 25 | CPU Core and Thread Count | 81 | 64 | -17 | The unlock advice of the BC-250 is gone. The machine-check part is the same |
| 26 | CPU Power Management | 33 | 24 | -9 | Rewritten. The BC-250 checks cpufreq and C-states from the ACPI fix. The PS5 reports the clock, the boost service and `idle=halt`. |
| 46 | CPU Voltage | 78 | 0 | -78 | Not on the PS5 (P3-2) |
| 27 | Handheld Daemon | 7 | 7 | +0 |  |
| 28 | Suspend Targets | 39 | 35 | -4 | More on the PS5 are the sleep hooks and a check that hibernate is masked. |
| 29 | Display Session, DisplayPort and HDMI | 28 | 48 | +20 | More on the PS5 is the HDMI state, with recovery status, HDCP and FRL |
| 30 | SSH Service | 14 | 14 | +0 |  |
| 31 | File and Directory Integrity | 14 | 14 | +0 |  |
| 32 | OSTree Deployment | 29 | 31 | +2 |  |
| 33 | Update and Patch | 34 | 50 | +16 | More on the PS5 is `dnf` on a flattened image |
| 45 | Installed Packages | 84 | 84 | +0 |  |
| 34 | Previous Boot Shutdown Integrity | 49 | 49 | +0 |  |
| 35 | GPU Hang and Reset History | 26 | 26 | +0 |  |
| 36 | Kernel Panic, Lockup and Crash Dump | 66 | 66 | +0 |  |
| 37 | Unified Memory and VRAM Pressure | 87 | 88 | +1 | The same test |
| 38 | Steam and Gaming Stack | 35 | 35 | +0 |  |
| 39 | Audio Stack | 21 | 21 | +0 |  |
| 40 | Power Delivery and Throttling | 65 | 18 | -47 | Shorter. The BC-250 reads the GPU's power cap and draw. The PS5's `amdgpu` has neither, so it reads the clock ceiling and the temperature limit |
| 41 | Combined CPU + GPU Stress and Telemetry | 535 | 521 | -14 | The same test. The PS5 records the SoC temperature and the fan's duty where the BC-250 records power and fan speed |
| 42 | Performance Benchmark (CPU and GPU score) | 250 | 245 | -5 | The same test. The baseline is this PS5 where the BC-250 has a stock board |
| 60 | VKCube (Vulkan on the screen) | 60 | 60 | +0 |  |
| 43 | Disk Speed (read, write, SLC cache) | 203 | 203 | +0 |  |
| 44 | Internet Speed (download, upload, latency under load) | 128 | 128 | +0 |  |
| 47 | Vulkan Futureproof Matrix | 69 | 69 | +0 |  |
| 48 | Real-Game Frametime Analysis (MangoHud logs) | 84 | 84 | +0 |  |
| 49 | CPU Memory Bandwidth | 42 | 42 | +0 |  |
| 50 | Video Decode and Encode Matrix (VCN) | 57 | 60 | +3 | The same test, with the PS5's VCN notes |
| 51 | HDMI-CEC | 50 | 50 | +0 | The same test, on the kernel's `ps5-cec` |
| 52 | HDMI-CEC Services | 99 | 77 | -22 | Shorter. The BC-250 also checks CEC Manager's boot service, which the PS5 does not have |
| 53 | Wi-Fi Adapter | 87 | 38 | -49 | Rewritten. Every USB and PCIe adapter on the BC-250, through core's `wifi.py`. The built-in IW620 or a MediaTek card on the PS5 |
| 54 | Loader and Boot Partition | 0 | 76 | +76 |  |
| 55 | HDMI Output (ps5-linux) | 0 | 44 | +44 |  |
| 56 | Bluetooth (IW620 / MediaTek) | 0 | 50 | +50 |  |
| 57 | ps5-linux-tools | 0 | 27 | +27 |  |
| 58 | Firmware Versions | 0 | 31 | +31 |  |
| 59 | USB Storage | 0 | 107 | +107 |  |
| | **`test-board.sh` in all** | **3955** | **3961** | **+6** | |

**The window**

| Part | BC250 Bazzite | PS5 Bazzite | What differs |
|---|---|---|---|
| Pages | 16 | 17 | The PS5 has a page "PS5" for tests 54 to 59 |
| Boxes at the top | 11 | 9 | Base System and Extended System are not on the PS5 (P2-4) |
| Boxes of the system overview | BIOS version, Unlocked CUs | Model, Active CUs | The PS5 shows the model from DMI and the kernel |
| Stress test | Power and fan speed | SoC temperature and fan duty | In the samples and in the graph |
| Benchmark | Against a stock BC-250 | Against a baseline saved on this PS5 | |
| GPU load | Four readings of `gpu_metrics`, averaged, in hundredths of a percent | The same | The PS5 reads the kernel's `gpu_busy_percent` first |
| Game details | The same code | The same code | The action list's row 5 says the PS5 has no such page. It has |
| History, Help, Settings, Results, Cleanup | The same code | The same code | |

| Module | BC250 lines | PS5 lines | Difference |
|---|---|---|---|
| `__init__.py` | 31 | 31 | +0 |
| `__main__.py` | 52 | 52 | +0 |
| `bench.py` | 220 | 220 | +0 |
| `catalog.py` | 166 | 182 | +16 |
| `cleanup.py` | 172 | 172 | +0 |
| `dashboard.py` | 314 | 288 | -26 |
| `disk.py` | 79 | 78 | -1 |
| `findings.py` | 169 | 169 | +0 |
| `gamecfg.py` | 118 | 118 | +0 |
| `gamecheck.py` | 321 | 321 | +0 |
| `gamemon.py` | 398 | 422 | +24 |
| `graph.py` | 485 | 486 | +1 |
| `history.py` | 411 | 411 | +0 |
| `ingame.py` | 706 | 703 | -3 |
| `integrity.py` | 97 | 97 | +0 |
| `livestatus.py` | 130 | 130 | +0 |
| `logstore.py` | 86 | 86 | +0 |
| `main_window.py` | 820 | 808 | -12 |
| `monitor.py` | 389 | 390 | +1 |
| `notify.py` | 20 | 20 | +0 |
| `overlay.py` | 236 | 236 | +0 |
| `pages.py` | 225 | 225 | +0 |
| `privacy.py` | 92 | 92 | +0 |
| `readme.py` | 252 | 252 | +0 |
| `results_dialog.py` | 157 | 157 | +0 |
| `runhistory.py` | 453 | 453 | +0 |
| `runner.py` | 267 | 267 | +0 |
| `settings.py` | 462 | 463 | +1 |
| `speedtest.py` | 40 | 40 | +0 |
| `steamlines.py` | 138 | 138 | +0 |
| `sysoverview.py` | 250 | 248 | -2 |
| `sysscore.py` | 443 | 0 | -443 |
| `widgets.py` | 314 | 314 | +0 |
| **`board_test/` in all** | **8513** | **8071** | **-442** |

**The design**

The pictures of the shared pages show the same window: the same colors, fonts, sizes, boxes, tiles and navigation.
Three pages were put side by side, Overview, CPU and firmware, and the PS5 page. The other pages come from modules
that are the same in code. The only difference in the picture is the two System score boxes. Not looked at yet with
the owner. The pictures are in the scratch folder and can be made again.

**Open points for the owner**

| # | Point | What is known |
|---|---|---|
| 1 | A System score for the PS5 | Dropped (owner, 13 December 2026): PS5 Board Test gets no System score. bc250-bazzite scores against a stock BC-250 with BIOS 5.00, 24 CUs and 6 cores, and its factors are the BC-250's unlocks |
| 2 | The eleven `ps5-report` items | Action list, row 10. Not looked at again here |
| 3 | The `umr` helper in the PS5 script | Left from the BC-250. Not traced whether anything still calls it |

**Done on 13 December 2026, not released**

| Point | What changed in PS5 Board Test |
|---|---|
| Test 28, a failed suspend | It warns when a suspend failed since boot, as bc250-bazzite does |
| Test 26, its first line | It no longer says the PS5 has no cpufreq. The catalog and the wiki say the same |
| Test 37, its texts | "The PS5" where it said "the board", and `vram.txt` named for the framebuffer check |
| GPU load from `gpu_metrics` | bc250-bazzite's reading, four readings averaged, in hundredths of a percent, with its test. Not read on a PS5: the kernel's `gpu_busy_percent` comes first |

**What Board Test needs from other apps**

Nothing stops the comparison of Board Test itself. Two of its parts lean on other apps.

- Test 18 warns against the governor that PS5 GPU Manager installs (P1-2).
- Test 21 and the Active CUs box report 36 CUs. What they should say after a CU unlock depends on PS5 CU Unlock
  (P1-3).
- A System score for the PS5 is dropped (owner, 13 December 2026), so nothing waits for it.

### P1-3, CU Unlock

Gone through on 13 December 2026. Not settled: the owner decides on the open points at the end.

| | BC250 lines | PS5 lines | Difference |
|---|---|---|---|
| CU Unlock, scripts and window code | 4809 | 4893 | +84 |

**The files**

| File | BC250 lines | PS5 lines | Difference |
|---|---|---|---|
| `ps5-cu-bisect.sh` | 796 | 865 | +69 |
| `ps5-cu-unlock.sh` | 240 | 248 | +8 |
| `install.sh` | 96 | 96 | 0 |
| `cu_bisect/__init__.py` | 21 | 21 | 0 |
| `cu_bisect/__main__.py` | 65 | 65 | 0 |
| `cu_bisect/cu_map.py` | 86 | 86 | 0 |
| `cu_bisect/design.py` | 44 | 44 | 0 |
| `cu_bisect/gate.py` | 149 | 149 | 0 |
| `cu_bisect/help_page.py` | 105 | 105 | 0 |
| `cu_bisect/main_window.py` | 1540 | 1547 | +7 |
| `cu_bisect/notify.py` | 25 | 25 | 0 |
| `cu_bisect/options.py` | 53 | 53 | 0 |
| `cu_bisect/progress.py` | 351 | 351 | 0 |
| `cu_bisect/results.py` | 111 | 111 | 0 |
| `cu_bisect/resume.py` | 56 | 56 | 0 |
| `cu_bisect/runner.py` | 100 | 100 | 0 |
| `cu_bisect/session.py` | 192 | 192 | 0 |
| `cu_bisect/share.py` | 284 | 284 | 0 |
| `cu_bisect/widgets.py` | 495 | 495 | 0 |

Both sides have the same 13 test files. The PS5 has one more since 13 December 2026, `test_ps5_scan.py`.

**The logic**

The PS5 copy was bc250-bazzite's code with the names changed. Since 13 December 2026 the scan is written for the
PS5, see "Done on 13 December 2026, not released" below. The table shows the code as it was compared.

| Part | What the code does | On the PS5 |
|---|---|---|
| The GPU check | Both scripts ask for GPU `1002:13fe` and stop without it | Our PS5 has `1002:13fb` (measured), so both scripts stop |
| The method | Writes three registers with `umr`, while the system runs: `CC_GC_SHADER_ARRAY_CONFIG`, `SPI_PG_ENABLE_STATIC_WGP_MASK` and `RLC_PG_ALWAYS_ON_WGP_MASK` | The PS5's kernel writes the same three registers itself, with `amdgpu.ps5_cu_unlock` in `cmdline.txt` (read in the kernel patch of our kernel). `umr` as it is does not know the PS5's GPU (measured, open point 1) |
| The layout | 2 shader engines of 2 arrays, 5 WGPs of 2 CUs each, 40 CUs | The same layout: the kernel logs "SE 2, SH per SE 2, CU per SH 10" (measured) |
| The start | 24 CUs on, so 8 WGPs to test. The start comes from the SPI masks | 36 CUs on, so 2 WGPs to test (measured). The PS5's SPI masks are all `0xffff`, so the start has to come from CC |
| One WGP at a time | Tests each locked WGP on its own, then the chosen count as a whole | The kernel's switch knows only all WGPs, or all of the first array. It has no mask for one WGP |
| A restart per attempt | `systemctl reboot`, and the test goes on after the login | A restart of the PS5 goes through the loader, or through our image's kexec. Not tried with the test |
| The governor | Reads the governor's ceiling and advises 1500 MHz for the test | The PS5 has no such governor. Its clock is `ps5-gpufreq` |
| The GPU clock | Reads `pp_dpm_sclk` | The PS5's `amdgpu` has no `pp_dpm_sclk`. The clock is in `ps5-gpufreq` |
| Installing `umr` | Says `rpm-ostree install umr` | A flattened PS5 image uses `dnf` |
| The unlock at boot | A systemd service repeats the writes with `umr` at every boot | The same would work only if `umr` works. The kernel's own switch is the other way |
| The texts | 24 CUs stock, 24, 32 or 40 to choose, "the board" | The wiki and `apps.toml` carry the same BC-250 numbers |
| Results, share, load | The same code | Not tied to the hardware |

**The kernel's own unlock**

Read in the patch our kernel 7.3.3 is built from. Not tried on our PS5.

| Value of `amdgpu.ps5_cu_unlock` | What the kernel does at the start of the driver |
|---|---|
| 0, the default | Nothing. Our PS5 runs this (measured) |
| 1 | Writes the three registers of the first array, reads them back, puts them back and logs the values |
| 2 | Unlocks every WGP of the first array |
| 3 | Unlocks every WGP of all four arrays |
| 4 | As 1, for all four arrays |

The kernel also has `amdgpu.disable_cu`, which turns single CUs off. Read in the code only: it is applied in the
same function, after the unlock. Whether 3 together with `disable_cu` leaves one WGP out is not tried.

**The design**

The same since 13 December 2026, not released. The design of 3 December 2026 was copied from bc250-bazzite:
`widgets.py`, `design.py`, `share.py` and the two tests of it. The three round symbols and the lines of `#333333`
are now as in bc250-bazzite. The pictures of the two windows show no difference.

**Done on 13 December 2026, not released**

The first step of the port: everything up to and including the scan. No register is written.

| Part | What changed in the PS5 app |
|---|---|
| The GPU check | `ps5-cu-bisect.sh` looks for `1002:13fb` |
| Reading with `umr` | The script tries `umr` as it is. If that fails it has root make a corrected copy of `umr`'s database in `/run` and reads with that. It finds the block name itself |
| The start | The live masks are SPI without the WGPs that CC marks inactive. Our PS5's readings give `0x1f,0x0f,0x1f,0x0f`, 36 CUs |
| The GPU clock | The scan shows the ceiling of `ps5-gpufreq`. The governor's file is gone from the script |
| Installing `umr` | Says `dnf` on an image without `rpm-ostree` |
| After the scan | The script stops before the first step that writes. `ps5-cu-unlock.sh` writes and installs nothing. The window says the test steps are not adapted to the PS5 yet and offers no test |

The app's 164 tests pass, six of them new. The scan ran on our PS5 on 13 December 2026, from a terminal
(measured): masks `0x1f,0x0f,0x1f,0x0f`, 36 CUs, read with the corrected copy, block `gfx1010`, clock ceiling
2230 MHz. The window is seen in a picture, filled with those masks. The scan is not run from the window yet.

**Open points for the owner**

| # | Point | What is known |
|---|---|---|
| 1 | Can `umr` read the three registers on the PS5 | Yes, measured on 13 December 2026, with a corrected copy of `umr`'s list. `umr` as packaged does not know the PS5's GPU, and its list lacks one file. The readings: 36 CUs run. Two WGPs are locked, WGP4 of SE0.SH1 and WGP4 of SE1.SH1. They are marked in `CC_GC_SHADER_ARRAY_CONFIG` only. `SPI_PG_ENABLE_STATIC_WGP_MASK` is `0xffff` on every array, where the BC-250 has `0x07`. The GPU block's name is `gfx1010`, where the scripts say `gfx1013`. Not measured: whether `umr` can write them. All readings are in the image's `docs/cu-unlock.md` |
| 2 | The way to unlock | With `umr`, as on the BC-250: one WGP at a time, while the system runs, and the app stays close to bc250-bazzite's. Or with the kernel's switch: no `umr`, but all or nothing and a restart for every change. To decide on the answer of point 1 |
| 3 | The texts, the wiki and `apps.toml` | Partly done on 13 December 2026: the wiki's box, a note on top of the chapter, the summary, `apps.toml` and the website's line say that the PS5 version only scans. The rest of the chapter still has the BC-250's 24 CUs and 8 WGPs. After point 2 |
| 4 | The restart between attempts | How the test goes on after a restart of the PS5. After point 2 |
| 5 | Steam's autostart during a test, and the results file | Action list, rows 2 and 4. Built in both suites, and the same code |

**What CU Unlock needs from other apps**

- PS5 GPU Manager (P1-2): the test wants the GPU clock held down. On the PS5 that is `ps5-gpufreq`, which GPU Manager
  does not handle yet. `ps5-gpufreq` has a `max_freq` file (measured), which a test script can write with root, so
  this does not stop the port.
- PS5 Board Test (P1-1): its test 21 and its Active CUs box must show the count after an unlock. The helper for the
  live count is still in its script (open point 3 there).
  Measured on 13 December 2026 with the unlock on: the kernel reports `active_cu_number 40`. Test 21 calls 36 the
  full configuration and warns on any other count, so it needs the unlocked count as a good result.
- PS5 Quickfix's Boot Command Line (P5-2) and PS5 Memory Manager already edit `cmdline.txt` with a backup. The
  kernel's switch would go the same way.
