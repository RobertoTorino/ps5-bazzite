<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

![PS5 Flight Recorder](../assets/flight/ps5-flight-recorder.webp){ .app-logo }

# PS5 Flight Recorder

!!! warning "Changes the board"
    The recorder is a root system service, installed from the app's window with your password. It is
    nexus-flight-recorder.service, with its files in /usr/local/lib/nexus-flight-recorder. It reads the sensors and /proc
    once per second and writes one line to /var/log/nexus-flight-recorder. The newest 7 days are kept. The service starts
    at every boot until you turn At boot off, also after a power off. It changes no setting of the console. Nothing
    is written to the firmware or the kernel's arguments. Stop stops the recording. Uninstalling the app
    removes the service and its files. The recordings stay.

PS5 Flight Recorder writes down what the board does, one line per second. After a crash or a
freeze, the minutes before it are on the disk. A test afterward often cannot bring a fault back, and the recording
shows what the board was doing when it happened.

## Install

Install it from the portal, on the **Sustainable** tab. You can also install it from a checkout of the repository:

```bash
ps5-bazzite/apps/flight/install.sh                         # the app, its launcher, a menu entry and a Desktop icon
ps5-bazzite/apps/flight/install.sh --no-desktop-shortcut   # without the Desktop icon
ps5-bazzite/apps/flight/install.sh --uninstall             # remove it; --purge removes its settings too
```

The launcher is `~/.local/bin/ps5-flight-recorder`. The app runs on the suite's shared Python environment.

## What it records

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

## The window

The window fills the screen, and a controller can do everything in it. **Full screen** in the menu at the top right
turns that off. The symbols under the title are:

- **Install**, **Start** or **Stop** does that with the recorder. It asks for your password.
- **At boot** turns starting with the board on or off. It is orange when it is on. It asks for your password.
- **Time** shows the minutes around a crash.
- **Folder** opens the folder with the files.
- **Refresh** reads the recording again.
- **Info** says what the app does.

The first row of cards shows whether the recorder runs and since when. It also shows the size of today's file, the days
on the disk and the minutes shown. The cards **CPU**, **GPU** and **Board** show each value now, with its lowest and its
highest. **SoC** is the SoC's temperature, and **Limit** is the GPU's temperature limit. The values cover the last 10
minutes and follow the recording while the window has the focus.

To see a crash, choose **Time**, then the day, the hour and the minute. The cards then show the values from 5 minutes
before to 5 minutes after that time. **Last minutes** in the same question goes back to now.

**Busiest programs** names the programs that used the most CPU in those minutes, and in how many seconds. It also says
when the board restarted in them.

The recorder reads the console's own sensors and files in `/proc`. It writes nowhere but its folder. It uses about
2 percent of one thread.

The service runs copies of two files of the app, `recorder.py` and `sensors.py`. After an update of the app the copies
can be from another version. The window then says so. Choose **Stop**, then **Start**, and the new ones are used.

## Remove it

Removing the app also stops and removes the service, which asks for your password. The recordings stay in
`/var/log/nexus-flight-recorder`. To delete them too, run `sudo rm -r /var/log/nexus-flight-recorder`.

The app was Nexus Flight Recorder before. The service and its folders keep that name, so a recorder you installed then
goes on recording. Both Bazzite suites use the same service and folder.
