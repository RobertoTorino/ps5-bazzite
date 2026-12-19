# SPDX-License-Identifier: GPL-3.0-or-later
"""The GTT limit on the kernel command line: ttm.pages_limit in the PS5 loader's cmdline.txt, read without a password
and changed by the loader helper (loader.py) as root.

The loader starts Linux with the one line in /boot/efi/cmdline.txt (the wiki's boot-partition chapter), so the next
boot's arguments are that line. A change is a new line, written after a dated backup, and takes effect at the next
boot. The helper reads the file back, and the window reads the line again: it must hold what was asked. The limit is
in 4 KiB pages: amdgpu sizes the GTT from it and caps it at the RAM, and without the argument the kernel takes half
the RAM.

The PS5 emulator profile (owner, 27-11-2026) also puts three GPU driver options in the line, DRIVER. The other
profiles remove exactly these three words again, and leave the same options with other values alone. The limit and
the options go in one helper call, so one password."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from . import loader

KEY = "ttm.pages_limit"
PAGES_PER_MIB = 256                     # 4 KiB pages
NOT_INSTALLED = -2                      # privileged.run_command: the command is not on this system

# The limits the app offers: (label, pages); None is the kernel's default, the argument removed.
PRESETS: tuple[tuple[str, int | None], ...] = (
    ("Kernel default: half the RAM", None),
    ("11.5 GiB, the suite's value (Board Test, test 37)", 3014656),
    ("16 GiB: all the RAM, whatever the split", 4194304),
)

# The PS5 emulator profile's GPU driver options (owner, 27-11-2026): not tested on a board yet
DRIVER: tuple[str, ...] = loader.DRIVER

Run = Callable[[list[str]], tuple[int, str, str]]   # (exit code, stdout, stderr)
Helper = Callable[[list[str]], Any]                 # the loader helper as root: a privileged.Result


def pages_in(arguments: str | None) -> int | None:
    """The ttm.pages_limit of a kernel argument line (/proc/cmdline, cmdline.txt); the last one counts, as
    for the kernel. None when it is absent or not a number."""
    found = None
    for word in (arguments or "").split():
        if word.startswith(KEY + "="):
            try:
                found = int(word[len(KEY) + 1:])
            except ValueError:
                found = None
    return found


def driver_in(arguments: str | None) -> tuple[str, ...]:
    """The words of an argument line whose key is one of DRIVER's, as they are written: "amdgpu.cwsr_enable=1"."""
    keys = {word.split("=", 1)[0] for word in DRIVER}
    return tuple(word for word in (arguments or "").split() if word.split("=", 1)[0] in keys)


def has_driver(present: tuple[str, ...]) -> bool:
    """Whether the arguments hold all of DRIVER's words."""
    return set(DRIVER) <= set(present)


def mib(pages: int | None) -> int | None:
    return pages // PAGES_PER_MIB if pages is not None else None


@dataclass(frozen=True)
class NextBoot:
    pages: int | None = None            # ttm.pages_limit in the next boot's kernel arguments; None: not set
    driver: tuple[str, ...] = ()        # the words of DRIVER's keys in them, as written (driver_in)
    error: str = ""                     # why they could not be read: cmdline.txt unreadable, not there


def read_next_boot(boot: Path = loader.BOOT) -> NextBoot:
    """The next boot's limit and driver options, from the loader's cmdline.txt."""
    path = boot / loader.CMDLINE_FILE
    text = loader.read_file(path)
    if text is None:
        return NextBoot(error=f"Your user may not read {path}, so the app cannot change the limit.")
    if not text.strip():
        return NextBoot(error=f"{path} is not there. Is the loader's partition mounted?")
    problem = loader.line_problem(text)
    if problem:
        return NextBoot(error=problem)
    return NextBoot(pages_in(text), driver_in(text))


def driver_change(driver: bool | None, present: tuple[str, ...]) -> list[str]:
    """DRIVER's words in (True) or out (False) of the arguments; None leaves them. Out removes only DRIVER's own
    words; in replaces a key written with another value."""
    if driver is None:
        return []
    if not driver:
        return [f"--delete={word}" for word in DRIVER if word in present]
    written = {word.split("=", 1)[0]: word for word in present}
    changes = []
    for word in DRIVER:
        key = word.split("=", 1)[0]
        if key not in written:
            changes.append(f"--append-if-missing={word}")
        elif written[key] != word:
            changes.append(f"--replace={word}")
    return changes


def apply(runner: Helper, boot: Path, pages: int | None, present: int | None, driver: bool | None = None,
          driver_present: tuple[str, ...] = ()) -> str:
    """Changes the next boot's line to *pages*, and DRIVER's words in or out with *driver*, in one helper call, and
    checks that the line holds it; "" when done (or nothing to change), else why not."""
    if pages == present and not driver_change(driver, driver_present):
        return ""
    args = ["--kargs", "none" if pages is None else str(pages)]
    if driver_change(driver, driver_present):
        args += ["--driver", "on" if driver else "off"]
    result = runner(args)
    if not result.ok:
        return result.error or "The helper could not change cmdline.txt."
    after = read_next_boot(boot)
    if after.error:
        return after.error
    wrong = []
    if after.pages != pages:
        wrong.append(f"{KEY}={after.pages}" if after.pages is not None else f"no {KEY}")
    if driver is not None and driver_change(driver, after.driver):
        wrong.append(" ".join(after.driver) or "none of the GPU driver options")
    if wrong:
        return f"The helper wrote cmdline.txt, but it still has {' and '.join(wrong)}."
    return ""
