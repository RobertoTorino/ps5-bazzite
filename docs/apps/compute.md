<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

![PS5 Compute Units](../assets/compute/ps5-compute-units.webp){ .app-logo }

# PS5 Compute Units

PS5 Compute Units shows how many compute units (CUs) of the PS5's GPU run, and which are locked.

A CU is a compute unit of the GPU. CUs come in pairs, and a pair is a WGP. The PS5's GPU has 40 CUs in its layout.
Some consoles run fewer, because a few CUs are locked.

The app only reads. It writes no GPU register and changes nothing on the board. To turn the locked CUs on, use
[GPU CU Unlock](quickfix.md#gpu-cu-unlock) in PS5 Quickfix. It sets the kernel's own switch for the next boot.

## The window

![The window of PS5 Compute Units](../assets/compute/ps5-compute-units-gui.webp)

The state beside the title says how many CUs run, for example **36 of 40 CUs**.

Three boxes under the title show the numbers:

- **CUs on** shows the CUs that run, as the GPU driver counts them.
- **CUs locked** shows the CUs the GPU has but doesn't run.
- **Unlock at boot** says whether the kernel's switch `amdgpu.ps5_cu_unlock` is on in this boot. It says
  **No switch** when the kernel has none.

The counts come from the GPU driver's line in this boot's kernel log. The app reads them without a password.

The map shows the GPU's shader arrays as rows, with their WGPs. Each cell shows its state in words and in color:

- green, **On**: a WGP the GPU runs
- dark gray, **Locked**: a WGP the GPU doesn't run
- gray, **Not read**: a WGP whose state is not read yet

At the right end of each row, the **Mask** column shows that row's mask. A mask is the hex value of the green WGPs,
such as `0x1f`. Under it are the same bits, for example `11111`, read from the last WGP on the left to WGP0 on the
right.

When the switch is on, the GPU driver writes each row's mask in the kernel log. The map then shows without a password,
and **Read** says **Not needed**.

When the switch is off, the map says **Not read** at first. **Read** asks for your password, because umr needs root.
It then reads the GPU's registers with `ps5-compute-units.sh --scan`. The map shows only when the registers match the
driver's count. **Details** then has the values.

Two round symbols sit at the right end of the title row:

- The refresh symbol reads the driver's count and the switch again.
- The info symbol shows the version and what the app does.

**Details** shows or hides what the script prints.

The window is black with silver text. The theme you choose in the portal doesn't change it.

## The script

`ps5-compute-units.sh` reads which CUs run and which are locked. It reads two GPU registers per shader array with umr:

- `CC_GC_SHADER_ARRAY_CONFIG`
- `SPI_PG_ENABLE_STATIC_WGP_MASK`

It also reads `RLC_PG_ALWAYS_ON_WGP_MASK` once. It writes no register and keeps no file in your home folder.

Run it as your desktop user. It uses sudo only for umr.

```bash
./ps5-compute-units.sh            # read the masks, the same as --scan
./ps5-compute-units.sh --scan     # read the masks, then exit
./ps5-compute-units.sh -V         # show the version
./ps5-compute-units.sh -h         # show the help
```

umr's database does not know the PS5's GPU. So the script makes a corrected copy of it in `/run/ps5-cu-umr-db`, as
root. That folder is gone after a restart.

## Requirements

- `umr`, only for **Read**. It comes with `sudo dnf install umr` on an image without `rpm-ostree`.
- `journalctl`, which every Bazzite has.
- Python 3 with PyQt6, for the window.

## Install

Run it straight from a clone, on any distribution:

```bash
cd ps5-bazzite/apps/compute
python3 -m venv _python && _python/bin/pip install -r requirements.txt && _python/bin/python -m compute_units
```

On Bazzite, `install.sh` installs it for your user. You get:

- a private venv under `~/.local`
- a launcher
- an app-menu entry
- an icon
- a Desktop icon

It layers nothing with `rpm-ostree`. Run it as your own user, not with sudo:

```bash
./install.sh                         # install or update
./install.sh --no-desktop-shortcut   # app-menu entry only, no Desktop icon
ps5-compute-units                    # or launch it from the app menu
./install.sh --uninstall             # removes the app
./install.sh --uninstall --purge     # also removes the settings, logs and the results of earlier versions
```

`install.sh` runs `packaging/bazzite/install-app.sh`, which also works on its own.

An update over PS5 CU Unlock removes the app under that name. Its settings move to `~/.config/ps5-compute-units/`.

## Releases

Releases have the tag `ps5-compute-v<x.y.z>` in the suite repository. You find them on its
[releases](https://github.com/RobertoTorino/ps5-bazzite/releases) page as `ps5-compute-v<x.y.z>.tar.gz`, with
a `SHA256SUMS` file. The tarball holds these files:

- `ps5-compute-units.sh`
- the window
- `packaging/`
- images and docs

The portal installs it for you too.

## Related

[GPU CU Unlock](quickfix.md#gpu-cu-unlock) in PS5 Quickfix turns the locked CUs on from the next boot.

[PS5 Cores and Threads](cores.md) is the sibling app. It shows the CPU's cores and threads, and tests each core.

[Board Test](board.md) holds the diagnostics for the board on Bazzite. Its test number 21 reads the live CU
masks from the same registers, read-only.

## License

GNU GPLv3, see [LICENSE](https://github.com/RobertoTorino/ps5-bazzite/blob/main/apps/compute/LICENSE). This
keeps the project free and open source, with any forks or redistributions of it. Anyone can use, study and
change it. A closed-source or proprietary fork isn't allowed. Derivatives must stay under the same license and
keep their source available too.
