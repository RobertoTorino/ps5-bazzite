<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

<span class="page-icon">:material-shape-outline:</span>

# App categories

Every app in the suite belongs to one of five categories, and every app in a category has the same icon. The icon
tells you the kind of app:

- One that keeps the board running well
- One for graphics in games
- A system tool
- One that manages a device, a connection, files or passwords
- One for playing

## Why categories

- **You see at a glance what an app is for.** In the portal, the menu, on the Desktop and in Steam, the icon shows
  its kind before you read the name.
- **The suite looks like one suite.** Many apps with as many styles would look like a pile of separate tools; five
  icons look like one family.
- **One place to change them.** Each category's icon is kept once, in `icons/<category>/`. A new app picks a
  category and gets its icon; a new icon for a category reaches every app in it. How that works is in
  [Architecture and consistency](../development/architecture.md#icons).

The categories are also the [portal's](../portal.md) categories: an app's tile is under its category's name.

## Legend

| Icon | Category | What it stands for |
|---|---|---|
| ![](../assets/categories/sustainable.webp){ .app-icon } | **Sustainable** | The board itself. Test it, watch it, check its drives and keep it cool, so it runs well for a long time. |
| ![](../assets/categories/graphics.webp){ .app-icon } | **Graphics** | Better pictures in games: an upscaler put into the games that can use one. |
| ![](../assets/categories/system.webp){ .app-icon } | **System** | Small quickfixes for the board's system, one window for each job. |
| ![](../assets/categories/management.webp){ .app-icon } | **Management** | Manage what goes with the board. They include the TV over HDMI-CEC, Bluetooth devices paired at boot, the controllers and a PlayStation camera as a webcam. Others cover file transfer, the Turing Smart Screen and passwords. |
| ![](../assets/categories/gaming.webp){ .app-icon } | **Gaming** | Playing: emulators, Remote Play with your consoles, and PlayStation trivia. |

## Apps by category

Every app with its icon and its category.

| App | Category |
|---|---|
| ![](../assets/apps/board.webp){ .app-icon } [PS5 Board Test](board.md) | Sustainable |
| ![](../assets/apps/fan.webp){ .app-icon } [PS5 Fan Controller](fan.md) | Sustainable |
| ![](../assets/apps/compute.webp){ .app-icon } [PS5 Compute Units](compute.md) | Sustainable |
| ![](../assets/apps/cores.webp){ .app-icon } [PS5 Cores and Threads](cores.md) | Sustainable |
| ![](../assets/apps/gpu.webp){ .app-icon } [PS5 GPU Manager](gpu.md) | Sustainable |
| ![](../assets/apps/overlay.webp){ .app-icon } [PS5 System Overlay](overlay.md) | Sustainable |
| ![](../assets/apps/ssd.webp){ .app-icon } [PS5 SSD Check](ssd.md) | Sustainable |
| ![](../assets/apps/vram.webp){ .app-icon } [PS5 Memory Manager](vram.md) | Sustainable |
| ![](../assets/apps/flight.webp){ .app-icon } [PS5 Flight Recorder](flight.md) | Sustainable |
| ![](../assets/apps/upscaler.webp){ .app-icon } [PS5 Upscaler Manager](upscaler.md) | Graphics |
| ![](../assets/apps/quickfix.webp){ .app-icon } [PS5 Quickfix](quickfix.md) | System |
| ![](../assets/apps/garbage.webp){ .app-icon } [PS5 Garbage Remover](garbage.md) | System |
| ![](../assets/apps/bluetooth.webp){ .app-icon } [PS5 Bluetooth Manager](bluetooth.md) | Management |
| ![](../assets/apps/controller.webp){ .app-icon } [PS5 Controller Manager](controller.md) | Management |
| ![](../assets/apps/cec.webp){ .app-icon } [PS5 CEC Manager](cec.md) | Management |
| ![](../assets/apps/sftp.webp){ .app-icon } [PS5 SFTP Manager](sftp.md) | Management |
| ![](../assets/apps/webcam.webp){ .app-icon } [PS5 Webcam Manager](webcam.md) | Management |
| ![](../assets/apps/password.webp){ .app-icon } [PS5 Password Manager](password.md) | Management |
| ![](../assets/apps/turing.webp){ .app-icon } [PS5 Screen Manager](turing.md) | Management |
| ![](../assets/apps/datstation.webp){ .app-icon } [PS5 DatStation](datstation.md) | Gaming |
| ![](../assets/apps/pcsx2.webp){ .app-icon } [PS5 PCSX2 Manager](pcsx2.md) | Gaming |
| ![](../assets/apps/ppsspp.webp){ .app-icon } [PS5 PPSSPP Manager](ppsspp.md) | Gaming |
| ![](../assets/apps/remoteplay.webp){ .app-icon } [Remote Play](remoteplay.md) | Gaming |
| ![](../assets/apps/rpcs3.webp){ .app-icon } [PS5 RPCS3 Manager](rpcs3.md) | Gaming |
| ![](../assets/apps/shadps4.webp){ .app-icon } [PS5 shadPS4 Manager](shadps4.md) | Gaming |
| ![](../assets/apps/vita3k.webp){ .app-icon } [PS5 Vita3K Manager](vita3k.md) | Gaming |
| ![](../assets/apps/clb.webp){ .app-icon } [XBOX Remote Play](clb.md) | Gaming |
| ![](../assets/apps/xenia.webp){ .app-icon } [PS5 Xenia Manager](xenia.md) | Gaming |
| ![](../assets/apps/kytyps5.webp){ .app-icon } [PS5 KytyPS5 Manager](kytyps5.md) | Gaming |
| ![](../assets/apps/quiz.webp){ .app-icon } [PS5 PlayStation Quiz](quiz.md) | Gaming |
| ![](../assets/apps/loader.webp){ .app-icon } [PS5 Game Loader](loader.md) | Gaming |
