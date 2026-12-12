<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

![PS5 Memory Manager](../assets/vram/ps5-memory-manager.webp){ .app-logo }

# PS5 Memory Manager

!!! warning "Changes the board"
    The app writes the VRAM split into vram.txt and the GTT limit into cmdline.txt. Both files are on the PS5
    loader's partition, /boot/efi. In cmdline.txt it changes only ttm.pages_limit and its own three GPU driver
    options. Every other word of the line stays. Before each write, the app keeps a dated copy of the old file beside
    it. The loader reads both files at the next boot. They stay across reboots and power offs until they are written
    again. The app never writes a command line without root=. Nothing else on the partition is written. Undo writes
    the previous split back. The Default profile writes 512 MB and removes ttm.pages_limit. Both take effect after a
    restart. When Linux does not start after a change, put the dated copy back on another computer. The partition is
    FAT, so any computer can open it.
    The PS5 emulator profile also writes three GPU driver options into cmdline.txt. They
    change the GPU driver for every program. The other profiles remove exactly these three. They take effect after a
    restart. The swap layout is a few files of the app's own
    in /etc. They are a zram-generator drop-in, a sysctl file, a tmpfiles line for zswap and a swap unit. The zswap
    layout also makes the swap file /var/swap/swapfile. They stay across reboots and power offs. Nothing is started or
    stopped before the next boot. Bazzite's own layout removes the files, and the Delete pill removes the swap file.
    The memory guard is four systemd-oomd drop-ins of the app's own in /etc. They take effect at once, because
    systemd-oomd restarts with them. They stay across reboots and power offs. Bazzite's own guard removes them.
    Recording is a user service that writes the sessions in the app's own folder. The app turns it on and off without a
    password. A learning step that needs a restart restarts the board after a countdown of 15 seconds. Until that
    restart, an autostart entry of the app's own opens the window after the login. The app removes it after the restart.
    While a game runs and the board stalls for memory, the recording service ends the game with SIGKILL.

PS5 Memory Manager sets up the memory of the **PlayStation 5** on **Bazzite**. It sets four things:

- the **VRAM split** in the loader's `vram.txt`
- the **GTT limit** in the loader's `cmdline.txt`
- the **swap layout**
- the **memory guard**, which ends a program before the board freezes

It also shows the memory figures that go with them, such as the GTT, the TTM limit, the system RAM and the swap.
It records how much memory each game needed, and how it ended. From those records, five steps learn the settings
that suit the games you play.

## The split, GTT and RAM

The PS5 has 16 GB of GDDR6, shared by the CPU and the GPU. When the PS5 loader starts Linux, it divides it in two
parts:

- **The split (VRAM):** the part the GPU keeps for itself, from 512 MB up.
- **System RAM:** the rest. Linux and the games run in it.

The loader takes the split from `vram.txt` and the kernel command line from `cmdline.txt`. Both files are on the
loader's FAT partition, `/boot/efi`. The [boot partition](../boot-partition.md) chapter describes them. `vram.txt`
holds one hex number. `0x20000000` is 512 MiB, the loader's default.

The GPU can also borrow system RAM on top of the split. That is the **GTT**. amdgpu sizes it from
`ttm.pages_limit` on the kernel command line. By default, the limit is half the RAM. amdgpu never makes the GTT
larger than the RAM.

A small split leaves the most RAM, and the GPU grows into GTT when it needs more. But the screen's framebuffers
must fit in the split itself. When a game fills a 512 MB split, the GPU cannot show the next frame, and the session
ends. Board Test reports this as a framebuffer pin failure (test 37). A 6 GB split fixes it. That is why the app
marks 6 GB as recommended for games.

## The overview

The window's header has the app's name and one line under it. The refresh and info symbols are at its right end.
The info symbol shows the version and explains the learning steps.

The window opens on the **Overview** tab. Its top row shows the split, the GTT limit and the swap of this boot,
whether recording is on, and the round. A word at the right end says **Reboot to apply** while a change waits for
a restart.

Under that row, each card says one thing:

- **This board runs the … profile:** the profile whose values this boot has, with those values in words. It says
  **your own settings** when no profile fits. The line under it says whether a restart waits and whether
  recording is on.
- **The app has a change to try:** the learning steps have a change ready. **Show** opens the Learning tab.
- **Recording is off:** the app learns and reviews only while it records.
- **What the memory review found:** a card for each finding of [the memory review](#the-memory-review) in the
  last 30 days. Their titles are The GPU's memory left the system no room, The swap ran full, The programs filled
  the RAM and The screen got no VRAM.
- **Not a lack of memory:** programs that crashed 20 times or more on one day, and a GPU that hung.
- **The swap has room:** the most the swap held in the last 24 hours. It also says how much the disk has free for
  a swap file.

A card's button opens the place where you change that setting. A card never writes anything itself.

## Learning the settings

The window has six tabs under its header. **Overview** is described above. **Learning** has five steps.
**Profiles**, **GPU memory** and **System memory** hold the settings, as described below. **Log** lists what the
recording kept, as described under [Log](#log). The window is as high as the Learning tab.

The first card of the Learning tab says where the learning stands. Its title names what the current step asks, and
the line under it says what to do. The current step's pill is on this card. The second card lists the five steps, a
line each. Done steps have a green check mark, and the current step is bold.

1. **Start point:** **Write** writes the Games profile, with the 6 GB split and the 11.5 GiB GTT limit. It also brings
   back Bazzite's own swap layout and memory guard, and turns on recording. It writes only what differs from the
   board. It asks once, and each part asks for your password.
2. **Restart:** **Restart** restarts the board after a countdown of 15 seconds. **Restart now** does not wait, and
   **Cancel** stops the countdown. The window opens again after you log in. The step is done at once when nothing
   waits for a restart.
3. **Play and record:** Play your games as usual. The window can stay closed. After 3 game sessions, the step is
   done. When a game runs out of memory or freezes the board, the step is done at once. The card under the steps
   shows the sessions so far. Only games count, not other programs.
4. **Try one change:** The app proposes one change, from what it measured. The card under the steps shows the
   measurements. **Write** writes the change, and the board restarts after the countdown.
5. **Play and compare:** Play the same games again. The app compares the two rounds after 3 sessions. It does so
   sooner when each game that ran out of memory has been played again. **Keep**
   keeps the change. **Undo** writes back the setting from before, and the board restarts after the countdown. The
   pill on the first card is the one the app advises. The other one is in the bottom row.

Then step 4 comes again with the next change. When nothing measured asks for a change, the first card turns green and
says **The learning is done**. The settings the board then runs are the Learned profile. You have
nothing to save, because each step wrote its settings to the board. A card compares the start point with the
Learned profile, a line for each setting, with the reason for each change. When no change stayed, the card says so. Keep playing.
Recording stays on. When a game runs out of memory again, step 4 proposes a new change.

What points to a change, in this order:

- **zram one size up:** a session ended with the swap full, or the board froze or stalled with the swap full.
- **A GTT limit of the RAM less 2 GiB:** a game ran out of memory while the GPU borrowed half the RAM or more.
- **The suite's memory guard:** the kernel ended a program, or the board froze, with Bazzite's guard.

The app tries each change once. A larger zram keeps the compressor and `vm.swappiness` the board runs. The split
stays at 6 GB, because nothing measured yet tells when another split is better.

How the app compares two rounds:

- It counts only the games played in both rounds. Step 5 names a game you have not played again yet.
- A round is better when fewer of its sessions ended for lack of memory or a freeze.
- When those are equal, a round is better when the peak wait for memory is 5 points lower.
- Otherwise, the change is no better, and the app advises you to undo it.

The CPU load is in the cards for context only. It never decides anything.

The memory review counts too. The kernel sometimes ends other programs while the game goes on. When that happens
during a game, the app counts it as that game's ending. The RAM held outside the programs counts as GPU memory.

While recording is on, the service prepares the change. When a game ended and the records point to a change, a
notification says so once, with a button that opens the window. Step 4 then asks once and writes it.

**Start over** deletes the rounds and their verdicts, and goes back to step 1. The recorded sessions stay, and so
do the board's settings. **Programs** opens the memory over time.

## Using it

Three tabs hold the settings, each on its own card:

- **Profiles:** a card for each profile, and **A profile for each game**
- **GPU memory:** **The memory now**, **VRAM split** and **GTT limit**
- **System memory:** **Swap**, **Memory guard** and **Recording**

A setting's card says what the setting is, and where it is written. Under that is the choice, with its pills and a
round **i** that explains it.

The top row of the Overview tab shows the **VRAM split**, the GTT limit, **ttm.pages_limit**, and the **swap**
layout that the kernel got at this boot. On **The memory now** card are the **GTT** and the **system RAM**.

The GTT limit box is marked default when the limit is not on the command line. When the limit is above the RAM,
the GTT box says so. The GTT is then all the RAM, and a higher limit has no effect. While a new limit waits for a
restart, the GTT limit box's caption names it ("next boot 16.0 GiB"). Hover over a box for the details.

Beside them is `vm.swappiness`. It says how readily Linux moves pages out of the RAM into swap, from 0 to 200. 60
is the kernel's default. A higher value prefers swap to the file cache, which is usual with zram. The **Swap** card
sets it for the next boot.

The **memory map** under it draws the 16 GB as one bar. It follows the memory live, every two seconds. The bar
shows these parts:

- **The split:** the VRAM in use and the VRAM that is free.
- **The system RAM:** what the GPU borrows from it now (GTT), what zram or zswap take, what Linux and the apps use,
  and what is still available.
- **What the firmware and the kernel keep** at boot, the last part of the bar.

The bracket under the RAM is the GTT limit. It shows how much RAM the GPU may borrow, and what the TTM limit does to
it. The line under the bracket names the parts that are too narrow for a label. Under the bar is the swap. For zram,
it shows the pages zram holds and the RAM they cost, in light and dark. It also shows whether zswap or disk swap is
in use. Hover over any part to see what it is.

When you pick a split on the **VRAM split** card, or a limit on the **GTT limit** card, the map draws the next
boot under the bar. It shows the new split, the RAM that leaves, and about how much the GPU may then borrow.

- **The split** and **Apply:** Pick a split and apply it. The app asks first and shows how much RAM the system
  keeps. Then it asks for your password. The Overview tab then says **Reboot to apply**. Apply is off
  while the split you picked is the one the board has, or the one that waits for the restart.
- **Reboot.** After the restart the app says whether the kernel got the new split.
- **Undo:** Writes back the split from before the last change. The line under Undo names that split. This also
  takes effect after a restart.
- **Read:** Shows `vram.txt` and `cmdline.txt`, with the split `vram.txt` asks for. It asks for your
  password, so it also works when your user may not read the partition. It saves the same text as a copy. This only
  reads.

Before each write, the app keeps a dated copy of the old file beside it, such as `vram.txt.bak-20261130-120000`.

## The GTT limit

The GTT limit is how much RAM the GPU may borrow on top of the split. amdgpu takes it from `ttm.pages_limit` on
the kernel command line, in 4 KiB pages. Without the argument, the kernel takes half the RAM. Whatever the argument
says, the GTT never grows past the RAM. Take a 6 GB split with 9.4 GB of RAM. A limit of 11.5 GiB already means all
the RAM, and a higher one changes nothing. The argument matters with a small split. With 512 MB, the kernel's default
stops the GPU at half of the 15 GB of RAM.

The limit does not fix the framebuffer pin failures (Board Test, test 37). Those need a larger split.

On the **GTT limit** card:

- **The limit** and **Apply:** Pick a limit and apply it. Apply is off while the limit you picked is already the
  next boot's. The app asks first and says what the GTT will be after the restart with this split. With a limit
  above the RAM, the GTT stays where it is, since the kernel caps it at the RAM. Then the app asks for your
  password and writes the argument into `cmdline.txt`. It keeps a dated copy of the old file beside it. When it is
  done, the app says so, and the Overview tab says **Reboot to apply**. The restart is yours to do. The app never restarts the board. Use `systemctl reboot`, or the menu.
  The choices:
    - **Kernel default: half the RAM.** The app removes the argument.
    - **11.5 GiB, the suite's value (Board Test, test 37).** What Board Test advises. With a 6 GB split, it is all
      the RAM.
    - **16 GiB: all the RAM, whatever the split.** The kernel caps it at the RAM. So this is the most the GPU can
      borrow with any split.
    - A limit set by hand that is none of these appears as a fourth choice, **as set now**.
- **Reboot.** After the restart the app says whether the kernel got the new limit. When the loader started another
  command line, it says that instead.

The split and the limit are independent. You apply each on its own, and either can wait for the restart. The
round **i** at the end of each row explains the split or the limit, with a link to this chapter.

## Profiles

A profile sets several settings at once. The **Profiles** tab has a card for each profile. The card names what the
profile sets, and says in one line what it is for. **Write** on the card writes the profile. The card of the
profile this boot runs has a green edge, and its pill says **Runs now**. The pill is off while the profile has
nothing to write.

- **Default profile:** The loader's 512 MB split and the kernel's GTT limit, half the RAM. A PS5 runs this with
  `vram.txt` at `0x20000000` and a `cmdline.txt` without `ttm.pages_limit`.
- **Games profile:** The 6 GB split that prevents the framebuffer pin failures (Board Test, test 37), and the
  11.5 GiB limit. The limit is all the RAM with that split.
- **Smooth profile:** The 6 GB split, and a GTT limit of the RAM less 2 GiB. With 9.4 GiB of RAM, that is 7.4 GiB.
  It also sets zram the size of the RAM with zstd and `vm.swappiness` 180, and the suite's memory guard.
- **PS5 emulator profile:** The 512 MB split, the 14 GiB limit (`ttm.pages_limit=3670016`) and three GPU driver
  options for KytyPS5-Native: `amdgpu.sched_policy=2`, `amdgpu.vm_update_mode=0` and `amdgpu.cwsr_enable=0`.

The Default and Games profiles leave the swap layout and the guard as they are.

The PS5 emulator profile is for big PS5 games in KytyPS5-Native. Its split and limit come from the BC-250 suite's
tests. The three driver options are not tested on a board yet. They change the GPU driver for every program, not only the emulator.
The other three profiles remove exactly these options. An option you set yourself with another value stays.

The question of the PS5 emulator profile also says to set the screen to 1920x1080 before a big PS5 game. On the
owner's BC-250 board, the first start with the desktop at 3840x2160 hung the GPU.

The GTT limit of the Smooth profile keeps 2 GiB of RAM for the system. When a program's GPU work fills the rest, that
program gets an error, and the board keeps running. Without the room, the GPU can take all the RAM. Swap cannot hold
what the GPU borrows, so the board then stalls.

A profile writes only what differs from the board. The split goes to `vram.txt`. The limit and the driver options go
to `cmdline.txt`, in one write. The swap layout and the guard go to files in /etc. The profile asks once and names what it will write.
Each part it writes then asks for your password. A profile the board already has is off. The split, the limit and the
swap take effect after you restart the board, which stays yours to do. The guard takes effect at once.

### A profile for each game

On the **A profile for each game** card, pick the profile that each kind of game wants:

- **Steam games:** the games of Steam itself
- each emulator manager on the board, such as **PS5 PCSX2 Manager**, for the games its shortcuts start

A row starts at **No profile**. Such a game runs with what the board has. In [Programs](#programs), a single game can
get a profile of its own. That choice comes before its manager's.

The recording service checks the profile when a game starts, so recording must be on. When the board lacks the
profile, a notification names the game and the profile, and what the profile would write. It comes once a boot for
each profile. **Write the profile…** opens this window on the profile's question. After writing it, the window asks to
restart the board.

The service writes nothing by itself. The split, the limit and the swap take effect after a restart, and each part
asks for your password.

The app knows an emulator manager's game by the program its Steam shortcut starts, the manager's run script in
`~/.local/bin`, such as `ps5-pcsx2-run`. Every other shortcut wants no profile.

## The swap layout

Swap is where Linux puts pages that do not fit in the RAM.
On the **Swap** card you pick how the board swaps from the next boot on.
Each of the three layouts is a complete setup:

- **Bazzite's own: zram as the image sets it.** The app removes its own files.
- **zram with your size and compressor.** Swapped-out pages stay in the RAM, compressed.
- **zswap with a swap file on disk, zram off.** Linux first compresses the pages in the RAM. The oldest move to a
  swap file on the disk.

zram is fast, but what it holds still takes RAM.
zswap with a swap file holds more than the RAM can, at the cost of disk writes.

The second row belongs to the layout you picked:

- **zram size:** half the RAM, the RAM, one and a half times the RAM or twice the RAM. The size follows the RAM at
  every boot, so it follows a new split by itself.
- **Swap file:** 4, 8 or 16 GiB, or as large as the RAM. The file is `/var/swap/swapfile`.
- **Compressor:** For zram, the ones the board's zram device offers. For zswap, zstd, lz4 or lzo.
- **vm.swappiness:** How readily Linux swaps, from 0 to 200. The app proposes 180 for zram and 60 for zswap.

**Apply** asks first, names what it will write, and then asks for your password.
Apply is off while the layout you picked is the one already written.
The Overview tab then says **Reboot to apply**.
Nothing changes before you restart the board, and the restart is yours to do.
After the restart the app says whether the board's swap is the layout you applied.

A swap file needs room on the disk.
When the size you picked does not fit, Apply is off and the line under the row says why.
The size of a swap file that is in use cannot change.
Apply another layout and restart first, then apply the new size.

After you leave the zswap layout, the swap file stays on the disk.
**Delete** then appears beside Apply and removes it.
The pill is off until the board has restarted, because the file is in use until then.

The round **i** at the end of the row explains the terms, with a link to this chapter.

## The memory guard

When the RAM and the swap run out, the board stalls. Games freeze, and the desktop stops answering. The kernel ends a
program only at the end, which can take minutes. systemd-oomd ends the program that uses the most memory before
that.

On the **Memory guard** card you pick when systemd-oomd acts:

- **The suite's guard:** when memory pressure stays above 60% for 10 seconds, or when the swap is 90% full.
- **Bazzite's own:** when memory pressure stays above 80% for 20 seconds. Bazzite does not watch the swap.

Memory pressure is the share of time the programs wait for memory. The suite's values are starting values. We test
them on the suite's boards.

**Apply** asks first, names what will change, and then asks for your password. The guard takes effect at once,
without a restart. Apply is off while the guard you picked is the one already written.

The guard does not turn recording on or off.

## Recording

On the **Recording** card, **Turn on** starts a user service that records the sessions. **Turn off** stops it. It
needs no password. Step 1 of the learning steps turns it on. The card says whether recording is on, and so does the
**Recording** box on the Overview tab.

The service looks every two seconds. It records these figures of the board:

- the RAM in use
- the VRAM in use
- what the GPU borrows, the GTT in use
- the swap in use
- the wait for memory
- the CPU load of all cores

The CPU load is for context only.

While a game runs, the service also does two things:

- **A memory stall:** the wait for memory stays at 40% or more for 10 seconds. The service then ends the game, to
  free the board. A notification says so, with a button that opens the window. Step 4 then has a change to try.
- **A crash:** a notification says so at once, with the memory figures of that moment. The crash report can take
  half a minute, and the game's window stays frozen until it is written.

A program other than a game that crashes gets a notification when it ends. The notification names the process that
crashed and its signal, such as SIGSEGV. A program another one started runs under that one's name. Steam started
from the suite runs under BC250 Bazzite Suite, for example. The notification then names both.

The 40% and the 10 seconds are starting values. We test them on the suite's boards.

A game counts as a game when Steam started it. A game that an emulator manager's **Start game** started counts
too. The service finds it by the manager's run script or emulator among the program's processes. Its name is the
name of the Steam shortcut for the same game file, or else the file's name.

## Sessions

While recording is on, a service watches the programs of your desktop session. It looks every two seconds. A
program that takes 1 GiB or more, its memory and swap together, becomes a session. A game always becomes one,
whatever its size. A program that is killed always becomes one too. A game is a Steam game, or a game of the suite's
emulators started from Steam.

During step 3, a card under the steps shows the sessions of round 1, the newest first. Each line has the game's
name in Steam, or the app's name, and how it ended. After that come these figures:

- **RAM:** the board's peak RAM in use while it ran
- **VRAM:** the board's peak VRAM in use
- **GPU borrows:** the board's peak GTT in use
- **Swap:** the board's peak swap in use
- **Waited:** the highest memory pressure, as the share of time every task waited for memory
- **CPU:** the board's peak CPU load, for context only

How it ended is one of these:

- **Closed:** the program ended by itself, or you closed it.
- **Guard: swap full:** systemd-oomd ended it, because the swap was over the guard's limit.
- **Guard: memory pressure:** systemd-oomd ended it, because memory pressure stayed over the guard's limit.
- **Killed: swap full:** the kernel ended it, and the swap was 95% full or more.
- **Killed: GPU memory:** the kernel ended it, and the GPU borrowed half the RAM or more.
- **Killed: RAM full:** the kernel ended it otherwise.
- **Crashed:** the program crashed and wrote a crash dump. A crash is not a lack of memory.
- **Ended: memory stall:** the app ended the game, because the board stalled for memory.
- **Running when the session ended:** you logged out or shut down while it ran.
- **Board restarted while it ran:** the board froze or lost power while it ran.

## The memory review

The sessions keep the last 200 games and the last 50 other programs. The board's journal keeps more, over every restart. While recording is on,
the app reads the journal of the last 30 days on its own. It does so when recording starts and every six hours.
You can read the review in a terminal:

```
cd ~/.local/share/ps5-memory-manager/app
~/.local/share/ps5-bazzite-suite/venv/bin/python -m vram_manager.review
```

The review counts four things:

- each time the kernel ended programs for a lack of memory
- each time the memory guard ended a program
- the crashes of each program
- the GPU's errors, which are a screen that got no VRAM and a GPU that hung

The kernel prints where the memory was before it ends a program. The review reads those figures and names what was
short:

- **The swap was full:** less than 5% of the swap was free. A larger swap helps.
- **The RAM was held outside the programs:** half the RAM or more belonged to no program, and swap was left. The
  memory the GPU borrows is there. Ending a program frees none of it, and more swap does not help. A lower GTT
  limit leaves the system room.
- **The programs filled the RAM:** the other cases.
- **Its own limit:** the program ran in a group with a memory limit of its own, such as a container.

Kills within two minutes count as one time. A program that crashed 20 times or more on one day is named apart. A
crash is not a lack of memory.

## Log

The **Log** tab lists each session the recording kept, the newest first, under the day it ended. It keeps the last
200 games and the last 50 other programs. Each row has these parts:

- the time the program ended
- the game's name in Steam, or the app's name
- how it ended, as in the list above
- for a crash, a line with the process that crashed and its signal
- the board's peak RAM in use, swap in use and wait for memory while it ran

A row of something that went wrong has an orange edge.

**Only what went wrong** hides the programs that closed as usual. It is checked when the window opens. Uncheck it
to see every program. The line at the right says how many programs are kept, and how many went wrong. A crash of a
program started by another program shows both names. The crash report comes from systemd-coredump.

## Programs

**Programs** in the bottom row opens a window with the memory over time and every program the service has seen. It
shows only what the service recorded while recording was on.

**Memory over time** draws three lines, against the RAM as a dashed line:

- **RAM in use**
- **GPU borrows,** the GTT in use
- **Swap in use**

Each point is the peak of one minute. An orange line marks where a lack of memory ended a program, with its name. Pick
the last hour, the last 4 hours or the last 24 hours. The service keeps 24 hours.

The table lists the programs, the largest first:

- **Runs:** how often the program ran
- **Peak** and **Average:** the program's own memory, swap included
- **Killed:** how often a lack of memory ended it
- **Close for games:** your mark
- **Profile:** the profile a game wants, for games only. **Its manager's** takes the one picked for its emulator
  manager or for Steam games. See [A profile for each game](#a-profile-for-each-game).

### Closing programs for games

Check **Close for games** for a program you do not need while you play. When a game starts, each checked program that
runs gets systemd's stop signal, SIGTERM. A game is a Steam game or a game of the suite's emulators, started from
Steam. Most programs save and quit on the stop signal. Some do not ask about unsaved files the way their close button
does. Save your work before you start a game.

The app checks no program by itself. Steam and the games say **Never** and cannot be checked, because closing them
would end the game. When the service starts during a game, it closes nothing for that game. The programs stay closed
after the game.

Each close goes to `close-for-games.log`, with the program and the game. The program's session ends as **Closed for a
game**.

## When it refuses

The app writes the loader's files only when the checks below pass. Otherwise, the buttons are off, or the app stops
before it changes anything. Either way, it gives the reason.

- **The loader's partition is mounted.** `/boot/efi` must be there.
- **The app offers the split.** It offers 512 MB to 10 GB, in steps of 16 MB.
- **`cmdline.txt` is one line with `root=`.** Without `root=`, the board would not start Linux. The app never writes
  such a line.
- **Your user may read `cmdline.txt`.** The app reads the next boot's limit from it without a password. When it
  cannot, the **Apply** of the limit is off, with the reason.

After every change the app reads the file back. When it does not hold what you asked for, the app says so, and
nothing counts as written.

## Undoing a change

The split:

- **In the app:** Undo, then restart.
- **Without the app:** copy the dated backup over `vram.txt`, or write `0x20000000` in it for the loader's 512 MB.
  Then restart.
- **When Linux does not start:** open the partition on another computer and fix `vram.txt` there.

The GTT limit:

- **In the app:** pick the limit you had before, or the kernel default, and apply it. Then restart.
- **Without the app:** copy the dated backup over `cmdline.txt`, or remove `ttm.pages_limit=N` from it. Then
  restart. [Boot Command Line](quickfix.md#boot-command-line) in PS5 Quickfix edits the line too.
- **When Linux does not start:** open the partition on another computer and fix `cmdline.txt` there.

The swap layout:

- **In the app:** pick **Bazzite's own: zram as the image sets it**, apply it and restart. Then use
  **Delete** when a swap file is left.
- **Without the app:** remove the files below with `sudo rm`. When the swap unit is there, run
  `sudo systemctl disable var-swap-swapfile.swap` first. Then restart.

The memory guard:

- **In the app:** pick **Bazzite's own** under Memory guard and apply it. This takes effect at once.
- **Without the app:** remove the four guard files below with `sudo rm`. Then run `sudo systemctl daemon-reload`,
  `sudo systemctl restart systemd-oomd` and `systemctl --user daemon-reload`.

The learning steps:

- **A change:** **Undo** in step 5 writes back the setting from before.
- **All of it:** each setting above undoes on its own. **Start over** only deletes the rounds.
- **Recording:** **Turn off** on the Recording card, on the System memory tab.

## Files

- `~/.config/ps5-memory-manager/ps5-memory-manager.ini`: the pending changes and the split to undo to. The
  pending changes are the split, the GTT limit and the swap layout.
- `~/.local/share/ps5-memory-manager/backups/`: the split before and after every change (`vram-<time>.json`), and
  every read of the loader's files (`loader-files-<time>.txt`).
- `/boot/efi/vram.txt` and `/boot/efi/cmdline.txt`: the split and the kernel command line the loader reads.
- `/boot/efi/vram.txt.bak-<time>` and `/boot/efi/cmdline.txt.bak-<time>`: the file before each change.

- `/etc/systemd/zram-generator.conf.d/90-ps5-memory-manager.conf`: zram's size and compressor, or size 0 for
  the zswap layout.
- `/etc/sysctl.d/90-ps5-memory-manager.conf`: `vm.swappiness`.
- `/etc/tmpfiles.d/ps5-memory-manager-zswap.conf`: turns zswap on at boot, with its compressor.
- `/etc/systemd/system/var-swap-swapfile.swap`: the swap file's unit.
- `/var/swap/swapfile`: the swap file.

- `/etc/systemd/oomd.conf.d/90-ps5-memory-manager.conf`: the guard's limits and duration.
- `/etc/systemd/system/-.slice.d/90-ps5-memory-manager.conf`: the swap, watched for the whole board.
- `/etc/systemd/system/user@.service.d/90-ps5-memory-manager.conf`: memory pressure, watched for your session.
- `/etc/systemd/user/slice.d/90-ps5-memory-manager.conf`: the limit for the apps and games in your session.
- `~/.config/systemd/user/ps5-memory-watch.service`: the service that records the sessions.
- `~/.local/share/ps5-memory-manager/sessions.jsonl`: the last 200 games' sessions and the last 50 others, with the oldest first.
- `~/.local/share/ps5-memory-manager/sessions-open.json`: the sessions of the programs that run now.
- `~/.local/share/ps5-memory-manager/history.jsonl`: one point a minute for the last 24 hours.
- `~/.local/share/ps5-memory-manager/programs.json`: each program's runs, peak, average and kills.
- `~/.local/share/ps5-memory-manager/review.json`: the memory review of the last 30 days.
- `~/.local/share/ps5-memory-manager/close-for-games.json`: the programs checked to close for games.
- `~/.local/share/ps5-memory-manager/close-for-games.log`: each program closed for a game.
- `~/.local/share/ps5-memory-manager/profiles.json`: the profile picked for each emulator manager, for Steam games
  and for single games.
- `~/.local/share/ps5-memory-manager/learn.json`: the learning steps' rounds, their settings and verdicts.
- `~/.config/autostart/ps5-memory-manager-resume.desktop`: opens the window after the next login while a learning
  step waits for a restart.

## Install

Install it from the PS5 Bazzite Suite portal, or from a clone or release folder, as your own user:

```bash
./install.sh                         # app menu entry and Desktop icon
./install.sh --no-desktop-shortcut   # app menu entry only
./install.sh --uninstall             # remove the app and the sessions service; keeps its settings and records
./install.sh --uninstall --purge     # also remove its settings, records of the split and memory records
```

Writing the loader's files needs `pkexec` and the system `python3`. Bazzite has both. Removing the app changes neither
`vram.txt` nor `cmdline.txt`.

## License

GPL-3.0-or-later. See [LICENSE](https://github.com/RobertoTorino/ps5-bazzite/blob/main/apps/vram/LICENSE).
