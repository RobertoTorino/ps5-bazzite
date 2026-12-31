<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

![PS5 Bazzite Suite](assets/portal/ps5-bazzite-suite.webp){ .app-logo }

# Portal

The PS5 Bazzite Suite's front door: one fullscreen view that installs, opens, updates and removes the suite's
apps, for a TV and a controller as much as for a desk, as Steam's Big Picture is for Steam. It works with the
keyboard, the mouse or a controller alike. The [Portal Tour](portal-tour.md) shows it in a video.

The portal opens with a short animated intro, about three seconds, with its own sound: the suite's icon and its
name, **PS5 BAZZITE SUITE**, before the view appears. Press any key, click, or press any button on the controller
to skip it. When the intro has played to its end, a short welcome sound follows. A skipped intro gets none.

A TV on HDMI misses the first seconds of a sound when its audio was asleep. So while Sound or Music is on, the portal
plays silence the whole time it runs, which keeps the audio awake. When the audio was asleep as the portal opens,
the screen stays dark for a moment first, and then the intro starts with its sound.

The portal writes down what its sounds did at each start, in `~/.local/share/ps5-bazzite-suite/state/sound.log`. Use it
when a start had no sound. Each start begins with its date and time. The log shows:

- whether there was an audio output, and whether it was asleep
- whether the intro's sound, the welcome and the silence played
- the volume, and the portal's own streams on the output
- what the system's audio and screen drivers reported

The file keeps the last 50 starts and stays on your PS5. It holds the name of your TV, and no user name.

**The header**: the suite's name at the left edge with the stage, two white boxes and the orange notice of updates
beside it, and a line that says in a few words what the open category is for, with **☰ Settings** at the top right and, in the corner beside it, **✕ Exit**, which closes the portal.
Between them is **– Minimize**. It hides the portal in the system tray.
Left of **☰ Settings** is a battery for each connected device with one, such as a controller, a mouse, a keyboard
or a headset. The level is under it, and the fill turns orange at 20 % or less. A yellow bolt means the device is
charging. Hover a battery to see the device's name. Without such a device, no battery shows.

Under them is the status, one line. It starts with the weather, when you have chosen a place on the Settings page.
The weather reads as **Amsterdam 8°C Partly cloudy**, after its symbol. Then come the CPU's and the GPU's load and
temperature, as in **CPU 12% 54°C | GPU 3% 61°C**. The date and the time are last, as in **Thursday 11/5/26 |
07:44 PM CEST**.

Under the status is a row of nineteen big symbols. It starts with **Wiki**, **Portal Tour** and **Website** and
ends with **Changelog**. These four are described below. Four act on the apps: **Refresh** (two
circling arrows: look again at which apps are installed), **Sys info** (a chip), **Install all apps** (a grid of
apps with an arrow down) and **Install all updates** (a circular arrow around an arrow down). Eleven are shortcuts
to what is outside the suite: **Files** (a folder), **Steam**, **Discord** (a face with two eyes), **YouTube** (a screen with a play triangle),
**Twitch** (a speech bubble), **GitHub** (a cat in a disc),
**Bluetooth**, **Network**, **Volume** (a loudspeaker), **Screen** (a screen on its foot) and **Screenshot** (a camera). Each is described
below. Hover a symbol to see what it does. The one with the focus is framed in silver, as a tile is; a symbol that
has nothing to do is grayed out. On a screen 1280 pixels wide the symbols are drawn smaller when the row would not
fit otherwise. A thin white line runs under the row. The line at the bottom says what the keys and the controller's buttons
do.

**Beside the name.** The orange **In active development** says the suite's stage. Then come two white boxes, as
high as the orange box:

- **i**: the portal's version with the date and time of its release, the core's version, and where the apps
  install from
- The number of installed apps, for example **12/19 installed**

After the boxes is the orange notice of updates. It shows only when an app has an update or needs a reinstall.

**In the row of symbols**, four open something to read or watch:

- **Wiki**, a book, is the first symbol. It opens this wiki in the browser.
- **Portal Tour**, a play symbol in a circle, is the second symbol. It plays the [Portal Tour](portal-tour.md) over
  the whole screen. **A** or Space pauses the tour, and **B** or Esc closes it. Without a connection, the tour opens
  in the browser.
- **Website**, a globe, is the third symbol. It opens the suite's website in the browser.
- **Changelog**, an orange clock, is the last symbol. It opens the changelog window.

The changelog window lists what changed in the portal and in each installed app. It shows the entries that start
with Added, Fixed or Breaking. The portal comes first, then the apps, the one with the newest change first. An app
shows its changes when the portal installed it from a release.

**Board Test** and **Quickfix** are always installed with the portal; every other app is optional. Below the header is a strip
with a name for each [category](apps/categories.md): Sustainable, Graphics, System, Management and Gaming. The
Development tab comes last. The open category's name has a white frame with 4 rounded corners. Each app is a large tile under its category, left to right in the order of `apps.toml`
and as many to a row as the screen fits; Board Test is always the first tile on Sustainable. The tile with the
focus is framed in silver; move it with the arrow keys, the d-pad or the joystick, or point at a tile with the
mouse:

- **The icon**, its category's, drawn from a 512 px picture so it stays sharp on a 4K screen. It is gray while
  the app is not installed. Hover over the tile to see what the app does, its state and the release this portal
  pins.
- **The name** of the app, without the suite's "PS5" prefix.
- **Press the tile** (click it, Enter, or A on the controller) to open the app. An app with two windows asks which one. Pressing a tile that is not installed offers to install it. An app that is open
  already, also one behind the portal or minimized, comes to the front instead, without the board warning again;
  that needs KDE's desktop (KWin), which Bazzite's desktop is.
- **Update** installs the tile's update or reinstall at once. Press Y on the controller, or U on the keyboard. An
  app that changes the board asks first. While a newer portal is out, Y updates the portal instead, as
  **Updates** below describes.
- **The tile's menu** holds every action. It is black, as the window is. Right-click the tile, or press the Menu key or M. On the controller, press
  the left button of the four. That is X on an XBOX controller and Square on a PlayStation one. The menu has
  **Open**, or the app's two windows. It has **Install**, an arrow into a tray. That entry reads **Update**, in orange, when an update is
  waiting. It reads **Reinstall** for an installed app, in orange with a circular arrow when its version is unknown.
  Then comes **Uninstall**, a bin. Last comes **Shortcut to Desktop**, which puts this one app's icon on the
  Desktop. What you cannot do now is grayed out, such as a shortcut that is on the Desktop already. Board Test and
  the quickfixes have no Uninstall. The portal's own uninstall removes them.
- **A quickfix**: [PS5 Quickfix](apps/quickfix.md) is an app of small quickfixes for one job each, and each quickfix is a
  tile of its own on System (Quickfix, MangoHud Config, Game Memory Map, ...). Pressing one opens that
  quickfix's window; a quickfix that changes the board has the orange triangle and asks first. Its menu's Reinstall
  reinstalls the whole app, as every quickfix's tile shows the app's state.
- **The marks** in the icon's lower corners are all orange. A tile has no text for them. Hover over the tile to read
  what its mark means.
- **An orange triangle** with an exclamation mark, at the lower left, marks an app that changes how the board's system
  runs. Its popup says what the app touches and what stays after a restart or a power off. It also says how you undo
  the change. It is the same text that opens the app's chapter of this wiki.
- **An orange dot** at the lower right means that an update is available.
- **A symbol** at the lower right shows what runs on the app. It takes the dot's place until that is done:
    - an arrow into a tray while the app installs
    - an arrow down in a circular arrow while it updates
    - a bin while it is removed
- **An orange circular arrow** at the lower right means that you should reinstall the app. It is
  installed, but not by this portal (by hand, or under an earlier name of the app), so the portal does not know its
  version. Reinstall in its menu installs the version this portal pins. An app installed from a checkout of the
  repository without its version recorded shows it too.
- **App not available** has a gray icon without a mark. The release of this app was withdrawn because of a problem. The
  problem may be privacy, security or another reason. Hover over the tile to read which. It cannot be installed or opened. When
  it is installed, the portal says so at start and removes it with the app's own uninstaller in a terminal. If that
  fails, Uninstall stays in its menu, to try again.
- **Installing…**, **Removing…** or **Downloading…** shows in the popup while that runs on the app. A download counts
  its megabytes as they come in, as in **Downloading… 40 MB**.

**The categories.** The line under the title says what the open category is for, and [The apps](apps/index.md)
lists the apps by category. Click a name in the strip, press LB or RB on the controller, or Page Up and Page Down
on the keyboard, to change the category. The portal always opens on the first one, Sustainable.

**The Development tab** is the last one in the strip. Its line under the title reads **Dashboard for development
only.** It holds one tile, **Development Board**, with the Nexus icon. The tile is not an app. It has no menu, no
Update and no state. Press it to open [Nexus Dashboard for PS5](development/dashboard.md). The portal starts the
dashboard's launcher, `~/.local/bin/nexus-dashboard-ps5`. The dashboard's `install.sh` writes that launcher. Without
it, the icon is gray. Then a press says to run `dev/dash/install.sh` in a checkout of the suite. That installer
also makes the checkout's development venv when there is none, so the dashboard starts.

| Keyboard | Controller | Mouse | Does |
|---|---|---|---|
| Arrow keys | D-pad or left joystick | Point | Move the focus between the tiles, the symbols and the notice |
| Enter | A | Click | Open the app, press a symbol, open the notice |
| U | Y | | Update: the portal while a newer one is out, else the tile's app (update or reinstall) |
| Menu key, M | X (Square on a PlayStation controller) | Right click | The tile's menu: Open, Install, Update, Reinstall, Uninstall, Shortcut to Desktop |
| Page Up, Page Down (or Q, E) | LB, RB | Click a name | The category before and after |
| S | ☰ (Start) | Click ☰ | The Settings page, and back from it |
| K | R3 (the right joystick pressed) | | Bazzite's on-screen keyboard (Plasma Keyboard), and away again; R3 works in a question or the file dialog too |
| Escape | B | Click ✕ | Close a menu or a question; on the Settings page, go back to the apps; else exit the portal |

**The TV remote.** Your TV's remote moves the focus in the portal too, over HDMI, with no setup. Its arrows
work as the arrow keys do.

**Exiting.** The **✕** symbol in the top right corner closes the portal, and so do B and Escape with no menu,
question or Settings page open. The portal closes at once, without a question. Only while a download or an install
runs it asks *Do you really want to exit the Portal?* first, and says what exiting does to it: the download stops,
or the installer finishes in its terminal window without the portal recording it. **No** has the focus there: move
to **Yes** with the arrow keys, the d-pad or the joystick, and press Enter or A; B or Escape answers No.

**Questions.** In a question (Yes and No, Install and Cancel) the arrow keys, the d-pad and the joystick move between
the buttons, and Enter or A presses the one with the focus.

**The on-screen keyboard.** R3 shows Plasma Keyboard, the desktop's virtual keyboard, so you can type with the
controller, for example a file name when you choose a wallpaper. Bazzite shows it only after touch or pen input,
which a controller is not, so while it shows the portal sets it to show for any input, and R3 again (or closing the
portal) hides it and sets your own choice back. When no virtual keyboard is chosen for the desktop, R3 says where to
choose it: System Settings, Keyboard, Virtual Keyboard, Plasma Keyboard.
R3 also works while an app installs, an app is removed or the portal updates in a terminal.
Type the password there with the keyboard.

The controller is read with [pygame-ce](https://pypi.org/project/pygame-ce/), which the portal's installer adds to
the suite's venv; it takes any controller SDL knows (XBOX, PlayStation, Switch Pro and most others). The portal
listens to the controller only while its own window has the focus, so a game's input never moves it. R3 in the
portal's terminals is the only exception. Without a controller, the keyboard and the mouse work as always.

**The touchpad as the mouse.** On a DualShock 4, a DualSense or a DualSense Edge the touchpad moves the mouse
pointer, as Steam does for the Steam Controller: slide a finger to move it, press the pad to click, and press it
with two fingers on it for a right click. **Touchpad** on the Settings page sets how fast the pointer goes. Like the
rest of the controller it works while the portal has the focus, in its menus and questions too. In an app the portal opened, the app's own touchpad mouse takes over, at the same speed. The portal makes a
mouse of its own for it (Wayland lets no program move the pointer), which the desktop lists as **PS5 Bazzite Suite
touchpad** while the portal runs; Bazzite gives you the access it needs. A controller Steam Input owns has the
touchpad of Steam's desktop layout instead.

**The motion sensor.** The particles of **Particles II** on the Settings page follow the controller as you move it.
The portal reads the motion sensor only while they show and the portal has the focus.

**The Steam Controller, and any controller Steam Input owns.** While Steam runs, it takes the controllers it has
Steam Input on for (always the Steam Controller and a Steam Deck's own controls): outside a game, its desktop layout
turns their buttons into keys and the mouse, and the portal sees only those keys. By default that layout gives the
d-pad the arrow keys, A Enter and B Escape, but LB, RB, R3, the back buttons and others have no key, so they do
nothing in the portal. There are two ways to get every button:

- **Start the portal from Steam.** In Steam, choose **Games**, **Add a Non-Steam Game to My Library**, and pick
  **PS5 Bazzite Suite** (or browse to `~/.local/bin/ps5-bazzite-suite`). Started from Steam, the portal reads
  the controller as an XBOX controller, with the buttons in the table above. Steam's controller settings for that
  entry can give the back buttons, the touchpads and the other extras any button or key you like.
- **Give the buttons keys in the desktop layout.** In Steam, open **Settings**, **Controller**, **Desktop Layout**
  (Edit), and set LB to Page Up, RB to Page Down, Y to U, X to M, ☰ to S and R3 to K (the keyboard column of the
  table). The back buttons can take any of these keys too. The layout is Steam's and applies to every program
  outside a game.

The tools for working on the suite are not portal tiles, and the portal never installs them. They are in `dev/` of
the repository, run from a checkout and have no release. [Nexus Dashboard for PS5](development/dashboard.md) opens
them all. Start it from the checkout, or give it a menu entry with its `install.sh`. After that install, the
Development tab's tile opens it too.

- **Nexus Release Tool** prepares and starts a release.
- **Nexus Dependencies for PS5** shows the suite's packages and tools on this machine.
- **Nexus Improvements for PS5** keeps the issues of every app.
- **Nexus Website for PS5** writes an article that presents the portal and its apps.
- **Nexus Installer Tests** runs the installer tests one at a time.
- **Nexus Sound Lab** makes short sound effects for the windows.
- **Nexus TTS** speaks a text aloud.
- **Nexus Remix Studio** mixes a voice with a synthesized background.
- The video tours and the icons have a tile each.

- Install, update and uninstall run **the app's own installer** in a terminal window, which opens over the portal,
  because installers may ask for the sudo password and print what they do. The portal watches for the result and
  refreshes. A terminal whose installer ended well closes by itself; one that failed stays open with what happened
  until you press Enter.
- Apps that change how the board's system runs (for example Fan Controller's thermal guard, Webcam Manager's camera
  rule, the SSH server of SFTP Manager) are marked with an orange triangle. The portal warns before installing or opening them,
  and the tile's popup says what each one changes and how that is undone.
- Each portal release pins one tested release of every app in [`apps.toml`](https://github.com/RobertoTorino/ps5-bazzite/blob/main/portal/apps.toml). The portal downloads
  exactly those tarballs from the suite's GitHub releases and checks each against the SHA-256 pinned there, or
  against the release's `SHA256SUMS` until one is pinned. Then it unpacks the tarball without ever writing
  outside its folder.
- **Updates:** an orange dot marks every app whose installed version differs from the one this portal pins; Update in
  its menu installs the pinned version. An app installed from a checkout of the repository counts as well:
  the portal records the checkout's version of it and compares that with the one it pins. A portal that runs from a
  checkout shows what it installed from there as installed, whatever it pins. The orange notice beside the name
  counts them and the apps that need a reinstall, for example **● 2 updates, 1 reinstall**. Press it to list
  each one with its category and versions, and choose one to go to its tile. A category with such an app shows
  their number in orange after its name, so none goes unseen on a category that is not open. Press Y on a tile with
  an update to install it. You can also choose **Update** in its menu.
- **Portal updates:** newer app versions come with a newer portal release. At start the portal looks for one on
  GitHub; when there is one, an orange **PORTAL UPDATE AVAILABLE** shows under the name on the intro, and an
  orange **UPDATE AVAILABLE, PRESS Y TO UPDATE** beside the category strip. Its tooltip says what the release
  brings, for example **Portal 1.0.1: updates Fan Controller and Remote Play**, with each app's old and new
  version. Press Y or click the banner (Enter or A with the focus on it) to update: the portal
  downloads the release, checks it against the release's `SHA256SUMS`, and runs its `install.sh` in a terminal,
  as your own user. The banner says **DOWNLOADING THE UPDATE…** and then
  **INSTALLING THE UPDATE…**. When the installer has ended well, the portal starts again as the new version, and
  the installed apps it updates show the orange dot. When it fails, the terminal stays open with what happened, and
  Y tries again. While an app installs, the portal update waits for it. A release built again under the portal's
  own version is offered too (the tooltip says **a new build of this version**): the installer keeps the checksum
  of the tarball it installed from (`build.sha256` beside the program, when the tarball is next to the unpacked
  folder, as the install steps and the portal's own update leave it), and the portal compares it with the newest
  release's. A portal installed from a checkout is not offered the release of its own version (it would replace
  the checkout's portal); a newer version still is. The unpacked release is kept in `~/.local/share/ps5-bazzite-suite/state/portal-update/` until the next one; its tarball and `SHA256SUMS` are removed once it is installed.
- **Outside the suite:** a tile has the orange dot too when a program outside the suite has a newer release. Its popup
  names the program, for example **HelixSR 1.9.3 is out**. Each is a program that an installed app installs in its
  newest version, so the app can install it now. This covers HelixSR, in the PS5 Upscaler Manager. The portal shows
  what the app found the last time it looked, so open the app now and then. When you come back to the portal, the
  tile follows. The tile leaves out the programs an app pins. These are shadPS4, KytyPS5, PPSSPP, RPCS3, Vita3K,
  PCSX2's stable release and Xenia. A newer one of those comes with a new version of the app, as an update above.
- **Restart: portal x.y.z is installed:** a portal window that is open while you install a newer portal by hand
  (its `install.sh` in a terminal) keeps running the old one, with its old app versions, and starting the portal again only brings that window to the
  front. When you come back to the window, it sees the newer portal and shows this orange button: click it to restart
  into the new portal, which then shows the orange dot on the apps it updates. While an app installs or uninstalls,
  the button waits for it to end.
- **Installed apps**, in the white box beside the **i**: how many of the portal's apps are installed, for example
  **12/19 installed**. An app that is not available anymore is not counted.
- **Kernel**, in the white box beside it: the version of the kernel the system runs, for example **Kernel 7.3.8**.
  Its tooltip adds when that kernel was built.
- **The status**, the line over the symbols, has three parts:

    - The first part shows the weather's symbol, the place, the temperature and the sky. It needs a place chosen
      under **Weather** on the Settings page. Without a place, the line starts with the second part.
    - The second part shows the CPU's load and temperature and the GPU's load and temperature. The portal reads
      them every two seconds.
    - The third part shows the day, the date (month/day/year) and the time with its time zone. The portal reads
      them every second. **Clock** on the Settings page sets how the time reads.

    Nothing is read while the portal is minimized. The load is the share of the last two seconds. What the
    system does not report is left out of the line.
- **Install all updates**, a symbol at the top, enabled when the notice names any app; an orange badge on it says how
  many, and its tooltip what it does.
  Click it to install them all, updates and reinstalls, one after the other. The portal asks once, with the list, and warns when one of them changes
  the system. Each app's installer runs in its own terminal, as a single install does. When one asks for your
  password, type it in that terminal: the next one waits until it has ended. While it runs, its badge shows which
  one of how many it is at, for example **2/5**. An install that fails does not stop the others; at the end the portal
  names those that failed, and Install in their tiles' menus tries again. **Refresh**, while it waits for a
  terminal that was closed, can stop waiting, and then stops the rest too.
- **Install all apps**, a symbol at the top, enabled when the open category has apps that are not installed yet
  (its tooltip says how many). Click it to install them, one after the other, the same way as **Install all updates**: one question with the
  list and the board warning, each installer in its own terminal, its badge showing which one of how many. It is
  disabled once every app of the category is installed. A portal installed for the first time fills a category with
  one click. On the Development tab it is always disabled, since that tab holds no apps.
- **Files**, a symbol at the top: opens the desktop's file manager (Dolphin on Bazzite's KDE Plasma) on your home
  folder.
- **Steam**, a symbol at the top: opens Steam, or brings its window to the front when it runs already.
- **Discord**, a symbol at the top, opens Discord in a maximized window of Brave Browser.
  Brave Browser must be installed as a Flatpak, `com.brave.Browser`. Get it from Bazzite's software store, or with
  `flatpak install flathub com.brave.Browser`. Without it, the portal says so and opens nothing.
- **YouTube**, a symbol at the top, opens YouTube in a maximized window of Brave Browser.
  Brave Browser must be installed as a Flatpak, `com.brave.Browser`. Get it from Bazzite's software store, or with
  `flatpak install flathub com.brave.Browser`. Without it, the portal says so and opens nothing.
- **Twitch**, a symbol at the top, opens Twitch in a maximized window of Brave Browser.
  Brave Browser must be installed as a Flatpak, `com.brave.Browser`. Get it from Bazzite's software store, or with
  `flatpak install flathub com.brave.Browser`. Without it, the portal says so and opens nothing.
- **GitHub**, a symbol at the top: opens github.com in the desktop's own browser, in a normal window with its tabs
  and address bar; a browser that runs already comes to the front with a new tab.
- **Bluetooth**, **Network**, **Volume** and **Screen**, four symbols at the top: open the desktop's Bluetooth
  settings (pair or remove a controller, a headset), its network settings (the connections, Wi-Fi), its sound
  settings (the volume, the output and the input) and its display settings (the resolution, the refresh rate, the
  scaling). On KDE Plasma that is System Settings on that page, on GNOME its Settings.
- **Screenshot**, a camera, is the last symbol before **Changelog**. It opens the desktop's screenshot app. On KDE
  Plasma, that is Spectacle. On GNOME, it is GNOME's Screenshot. Without either, the portal says so and opens
  nothing.
- **✕ Exit**, the symbol in the top right corner: closes the portal, as B and Escape do. See **Exiting** above.
- **– Minimize**, left of **✕ Exit**, hides the portal in the system tray, next to the clock on the taskbar.
  The portal's icon shows there while it is hidden. Click that icon to bring the portal back. Starting the
  portal again from the menu or the Desktop brings it back too. Right-click the icon for **Show the portal**
  and **Exit**. While the portal is hidden, its music waits. It reads no status, batteries or weather until it
  comes back. On a desktop without a system tray, the portal goes to the taskbar instead.
- **☰ Settings**, the symbol at the top right, or the ☰ button on the controller (Start, Options on a PlayStation
  controller): the Settings page, in place of the category strip and the tiles, under the same header. It holds
  the twelve settings below, as pills in rows of five. Hold the pointer over a pill to read what it does. On a small
  screen the page scrolls, following the focus. Move between them with the arrow keys, the
  d-pad or the joystick, and press A or Enter to change one. B, Escape or ☰ again goes back to the apps.
- **Icons on Desktop**, on the Settings page (Yes or No; click it to switch): on, every installed app has an icon on the Desktop; off, only the
  portal's icon is there and you start the apps from the portal. The apps stay in the app menu either way, so KDE's
  search and Steam's **Add a Non-Steam Game** still find them. The first time the portal starts with app icons on
  the Desktop, it asks whether to keep them. While the switch is off, the portal removes the icons the apps'
  installers put there, at start and after each install. It only touches the icons of the suite's apps, never its
  own or anything else on the Desktop. A shortcut you put there with **Shortcut to Desktop** in a tile's menu
  stays, also while the switch is off. Removing the app removes its shortcut.
- **Sound**, on the Settings page (Yes or No; click it to switch): the intro plays its sound when the portal opens,
  the welcome sound follows it, and every action gives a short sound: each move and button on a controller, each key that acts (the arrow keys,
  Enter, Space, Escape, Tab, Page Up and Page Down, Q, E, U, S, K, M and the Menu key) and each click on a tile, a
  symbol, a pill, a button, a category or a menu entry. Any controller works, also one Steam turns into keys. A key held down
  sounds once, and typing in a text field stays silent. No switches both off. The portal remembers the choice.
  When the board has no audio output, the pill says No and is disabled, and the portal stays silent.
- **Music**, on the Settings page (Yes or No; click it to switch): a track plays quietly, over and over, while the
  portal is in front. It has its own switch, apart from Sound: with Sound off the music plays on, and with Music
  off the intro and the actions keep their sound. The music waits while the intro or the Portal Tour plays, while
  the portal is minimized and while another window has the focus (a game, an app), and plays on from where it was
  when you are back. The portal remembers the choice. When the board has no audio output, the pill says No and
  is disabled.
- **Music track**, on the Settings page: which track the music plays. **Built-in** is the portal's own. Click the
  pill, then **Choose a track…** for one of your own (**Custom**): an Ogg, Opus, MP3, FLAC, WAV or M4A sound file,
  which plays at once, from its start; the portal refuses another file and says why. **The portal's track** brings
  the portal's own back. The portal keeps a copy of your track in `~/.local/share/ps5-bazzite-suite/state/`, so the
  original may be moved or deleted; the portal's `--purge` removes it.
- **Theme switcher**, on the Settings page, showing the theme; click it for the next one: the look of every app in
  the suite. **Gunmetal** (dark, cool blue-gray on a black window, the default), **Silver** (light) or **Warm** (dark
  warm gray with a bronze accent, on a black window). **Gunmetal Waves** is Gunmetal with slow purple and orange
  lines that glow behind the portal. Compute Units and the emulator managers keep their own black design. It is one
  choice for all the apps, kept in `~/.config/ps5-bazzite/theme`: the portal shows it at once and stays open, and
  each app takes it the next time it starts. The lines of Gunmetal Waves show only on the portal's main view, and
  only when it has no wallpaper. The apps look as in Gunmetal. The lines move only while the portal has the focus. A
  game takes the focus, so they stand still while you play.
- **Wallpaper**, on the Settings page, sets a picture behind the portal. You see it through the pills that are not
  active. The portal starts without a wallpaper, on the theme's window color. Click the pill for these choices:

    - **Choose a wallpaper…** for a picture from your wallpaper folder, shown as **Custom**
    - **Example wallpaper** for the picture that comes with the portal
    - **No wallpaper** for none

    The portal remembers that choice. Your wallpaper folder is `~/Pictures/Wallpapers`. The portal makes it when
    it starts, with two pictures in it. They are the example and a photo of Christmas lights in Brăila. Put your
    own pictures there too. The portal never deletes or changes anything in that folder. If you delete a picture
    from it, that picture stays gone.

    **Choose a wallpaper…** opens the picker. It shows one picture of the folder at a time, with its name. Use
    **◀** and **▶** to go to the picture before or after. Left and right on the keyboard or the controller do the
    same. Click the picture, or press A, to apply it. The portal asks **Apply this wallpaper?** first. **Open
    folder** opens the wallpaper folder in the file manager.

    A wallpaper must be a PNG, JPEG or WebP of at least 1920 x 1080 pixels, in 16:9. Examples are 1920 x 1080,
    2560 x 1440 and 3840 x 2160. The picker says why it can't use a picture that breaks these rules. The picture
    fills the window, under a veil of the theme's color, so the text stays readable. **Transparency**, a slider in
    the same menu, sets that veil from 0 to 90 %. It starts at 60 %. Move it up for a dark or busy picture, so the
    icons stand out. Move it down to see more of the picture. The window changes while you move the slider, and the
    portal remembers it.

    The portal keeps a copy of your picture in `~/.local/share/ps5-bazzite-suite/state/`, so you may move or
    delete the original. It saves that copy as WebP at quality 85 when it can, and as the file itself when it
    can't. A WebP picture is copied as it is. The portal's `--purge` removes the copy. It leaves your wallpaper
    folder alone.

- **Particles**, on the Settings page, says Yes or No. Click it to switch. With Particles on, small orange
  particles fall behind the portal's main view. Each one glows and pulls a tail of smoke. They move 20 times a
  second, only while the portal has the focus. A game takes the focus, so they stand still while you play. The
  portal remembers the choice. The pill is No and grayed out in another theme than Gunmetal. It is also grayed out
  while a wallpaper shows. Your choice comes back with Gunmetal and without a wallpaper.

- **Particles II**, on the Settings page, says Yes or No. Click it to switch. With Particles II on, glowing orange
  particles in different sizes drift behind the portal's main view. They follow the controller as you move it:

    - Turn or tilt it, and the particles go the same way.
    - Roll it, and they turn around the middle of the view.
    - Hold it still, and they glide on for a moment, then drift slowly again.

    Big particles move more than small ones. This works with a DualSense, a DualSense Edge, a DualShock 4 and any
    other controller whose motion sensor SDL can read. With another controller, or without one, the particles only
    drift. They only drift too when Steam Input owns the controller.

    The particles move 30 times a second, only while the portal has the focus. A game takes the focus, so they
    stand still while you play. The portal then turns the motion sensor off too. One kind of particles shows at a
    time, so turning on Particles II turns off Particles, and the other way around. The pill follows the same rules as
    Particles. It works in the Gunmetal theme alone, without a wallpaper, and the portal remembers your choice.

- **Clock**, on the Settings page, showing **12 h** or **24 h**: how the time in the status reads. Click it for
  its menu: **12-hour clock (AM/PM)** or **24-hour clock**, **Seconds** on or off, and the time zone: **The system's
  own** (the system's, as at first), **CET** (Central European Time, CEST in summer) or **UTC**. The date follows
  the zone too. The portal remembers the choice.
- **Weather**, on the Settings page, showing the place or **None**: the weather in the status at the top, from
  [Open-Meteo](https://open-meteo.com/), free and without an account. Click it, then **Choose a place…**: type a
  city or town (R3 brings the on-screen keyboard), **Search**, pick the right one from the list and **Use this
  place**. Its symbol (sun or moon, clouds, fog, rain, snow or thunder), its name, the temperature and the sky then
  show at the start of the status, before the loads. Hover over the weather for the wind and the humidity too.
  Click the weather to open the forecast for the place at [Yr](https://www.yr.no/en) in Brave Browser. Brave Browser must be installed as a Flatpak. Without it, the portal says so.
  The weather comes again every 30 minutes while the portal is not minimized, and **Update the weather now** asks at
  once. When Open-Meteo cannot be reached, the last weather stays and its tooltip says why. **No weather** removes
  it, and nothing goes to Open-Meteo anymore. Until you choose a place nothing is sent; see
  [Privacy](privacy.md).
- **Touchpad**, on the Settings page, showing the speed: how fast the touchpad of a DualShock 4 or a DualSense moves
  the mouse pointer. Click it for the next speed: 50, 75, 100 (the normal speed, at first), 125 and 150 %, then 50
  again. The new speed applies at once, and the portal remembers it.
- **Start at login**, on the Settings page, says Yes or No. Click it to switch. When it is on, the portal opens
  fullscreen with its intro each time you log in to the desktop. The setting is an autostart entry,
  `~/.config/autostart/ps5-bazzite-suite.desktop`. Turning it off removes that entry. When the portal already
  runs, a second start brings it to the front.
- **Sys info**, a symbol at the top: a small window with what the system reports about the board: the mainboard, the
  BIOS (with UEFI and Secure Boot), the CPU (model, cores and threads online, top clock, the clock of the fastest core now, microcode), each GPU (name,
  driver, VRAM, shared memory, clock levels, VBIOS, PCIe link), the memory and whether the GPU's VRAM comes out of it,
  the drives with the free space in your
  home folder, the displays (each output, the monitor's name and its preferred mode), the resolution, refresh rate and scale
  of each screen in use, the sound cards, the network
  adapters and Bluetooth controllers (driver and link), the USB devices, the input devices (keyboards, mice and
  controllers, each with the bus it is on: USB, Bluetooth, PS/2), the sensors (temperatures, fan speeds,
  power, voltages and currents at that moment) and the OS (version, Bazzite image, kernel, desktop). It is read each time the
  window opens; what a system does not report is left out. **Copy** puts it all on the clipboard as text, for an
  issue or a forum post. It holds nothing personal: no host or user name, no serial numbers, no MAC or IP
  addresses.

## Install

[Install](install.md) has the lines to paste into a terminal: they download the portal's release, check it and run
its `install.sh`, as your own user. Later versions install from the portal itself: press Y when it says **UPDATE
AVAILABLE** (see **Portal updates** above).

What it installs:

| What | Where | Why there |
|---|---|---|
| The portal, its `apps.toml` and the shared code it was tested with | `~/.local/share/ps5-bazzite-suite/portal` | In your home folder: the portal needs no root |
| What the portal remembers: the apps it installed and their releases, the wallpaper, a downloaded portal update | `~/.local/share/ps5-bazzite-suite/state` | Apart from the program, so an update of the portal keeps it |
| Board Test (bundled in the portal release) | `/opt/ps5-board-test`, through its own installer, which asks for the sudo password | Its tests run as root, so its test files are root-owned |
| PS5 Quickfix (bundled in the portal release) | `~/.local/share/ps5-quickfix/app`, through its own installer | An app of your own; a quickfix asks for your password when it changes the board |
| The suite's shared venv with PyQt6 | `~/.local/share/ps5-bazzite-suite/venv` | One copy of the ~100 MB of Qt for all suite apps |
| Launcher, menu entry, Desktop icon | `~/.local/bin/ps5-bazzite-suite`, `~/.local/share/applications/`, the Desktop | The portal's icon is the one way in; the apps' own icons are optional (**Icons on Desktop**) |

Uninstall: `~/.local/share/ps5-bazzite-suite/portal/install.sh --uninstall`. This removes the portal,
Board Test and Quickfix, and the autostart entry of **Start at login**. It keeps settings and the wallpaper; add `--purge` to remove those too. First it asks about each other
suite app that is installed: `y` uninstalls it, `s` skips it (it stays installed), `c` cancels the whole uninstall
before anything is removed. The list has every app this portal lists and the apps an earlier portal installed that
this one no longer lists, each removed with its own uninstaller. Those apps keep their own settings, also with
`--purge`. Of what the portal remembers, only the records of the apps you kept stay, with the release each one's
uninstaller needs. The download of the portal's last update goes too. With no other suite app left, the apps' shared
cache of upstream versions goes as well (`~/.local/share/ps5-bazzite/`). With `--purge`, the SteamGridDB key and
the theme that the apps share go too (`~/.config/ps5-bazzite/`). To remove the whole suite at once, `--uninstall --all` asks one question instead of one per app,
after a warning that names every app it will remove; with `--purge` the apps' own settings and results go as well.

When nothing of the suite is installed, the uninstall says so and removes nothing, without asking for a password.
Each app's own `install.sh --uninstall` does the same when the app is not installed.

### What stays after an uninstall

Uninstalling an app removes the app. Two things can stay: **changes it made to the system**, which you undo in the
app before you uninstall it, and **your settings and results**, which `--purge` removes.

| App | Still active after its uninstall | Undo it with |
|---|---|---|
| SFTP Manager | An SSH server you started: `sshd` enabled at boot, and the firewall's rule for SSH | Stop the server in the app; review the firewall's rule yourself |
| Memory Manager | The VRAM split in `vram.txt` and the GTT limit in `cmdline.txt` | Set them back in the app, or press **Undo**. Then restart |

Fan Controller's uninstall removes its thermal guard, and Webcam Manager's removes its camera rule.

Flight Recorder's uninstall removes its service. Its recordings stay in `/var/log/nexus-flight-recorder`.

Settings live in `~/.config/<app>`, data and logs in `~/.local/share/<app>`. Each app's
`install.sh --uninstall --purge` removes them.
