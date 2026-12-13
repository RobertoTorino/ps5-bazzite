# SPDX-License-Identifier: GPL-3.0-or-later

"""The GPU's compute units (CUs) as the system reports them, without a password. No Qt here, and nothing is written.

The GPU driver prints one line at its start, "SE 2, SH per SE 2, CU per SH 10, active_cu_number 36": the shader
engines, the shader arrays of each, the CUs of each array and how many CUs run. A WGP is a pair of 2 CUs. A kernel with
the switch amdgpu.ps5_cu_unlock also prints one line per shader array when the switch is on, with the two mask
registers before and after: "ps5-40cu-enable: mode=3 se=0 sh=1 CC=0xfff00000->0xffe00000 SPI=0x0000ffff->0x0000001f".
Mode 2 and 3 keep what they write, so those lines say which WGPs run. Without them, which WGP is locked takes a read
of the registers, with your password (ps5-compute-units.sh).

A WGP runs when its SPI bit is set and CC does not mark it inactive (from bit 16 up)."""

from __future__ import annotations

import re
import shutil
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

LAYOUT_RE = re.compile(r"SE (\d+), SH per SE (\d+), CU per SH (\d+), active_cu_number (\d+)")
UNLOCK_RE = re.compile(r"ps5-40cu-enable: mode=(\d+) se=(\d+) sh=(\d+) CC=0x[0-9a-fA-F]+->(0x[0-9a-fA-F]+) "
                       r"SPI=0x[0-9a-fA-F]+->(0x[0-9a-fA-F]+)")
KEEPS = ("2", "3")                       # the modes of the switch that keep what they write
PARAMETER = Path("/sys/module/amdgpu/parameters/ps5_cu_unlock")
CUS_PER_WGP = 2


def popcount(n: int) -> int:
    return bin(n).count("1")


@dataclass
class Layout:
    ses: int = 0                         # shader engines
    shs: int = 0                         # shader arrays per engine
    wgps: int = 0                        # WGPs per shader array

    @property
    def known(self) -> bool:
        return self.ses > 0 and self.shs > 0 and self.wgps > 0

    @property
    def rows(self) -> list[str]:
        """The shader arrays by name, in the registers' order: SE0.SH0, SE0.SH1, SE1.SH0, ..."""
        return [f"SE{se}.SH{sh}" for se in range(self.ses) for sh in range(self.shs)]

    @property
    def total(self) -> int:
        return self.ses * self.shs * self.wgps * CUS_PER_WGP

    @property
    def full(self) -> int:
        """A row's mask with every WGP on."""
        return (1 << self.wgps) - 1


@dataclass
class Units:
    layout: Layout = field(default_factory=Layout)
    active: int | None = None            # the CUs the driver counts; None when its line is not in the kernel log
    masks: list[int] | None = None       # per row, the WGPs that run; None until they are known
    source: str = ""                     # where the masks come from: "log" (the driver's lines) or "read" (umr)
    mode: str | None = None              # the switch's value in the running driver; None on a kernel without it

    @property
    def locked(self) -> int | None:
        return None if self.active is None else self.layout.total - self.active

    @property
    def switch(self) -> bool | None:
        """The running driver turned the locked CUs on; None on a kernel without the switch."""
        return None if self.mode is None else self.mode in KEEPS


def live_mask(spi: int, cc: int, layout: Layout) -> int:
    """The WGPs of one row that run: the SPI bits that CC does not mark inactive."""
    return spi & ~(cc >> 16) & layout.full


def masks_fit(masks: list[int], units: Units) -> bool:
    """One mask per row, and together as many CUs as the driver counts."""
    if len(masks) != len(units.layout.rows):
        return False
    return units.active is None or sum(popcount(m) for m in masks) * CUS_PER_WGP == units.active


def parse(log: str, mode: str | None = None) -> Units:
    """What the kernel log of this boot says. The last layout line counts: the driver prints it again when it starts
    again."""
    units = Units(mode=mode)
    found = LAYOUT_RE.findall(log)
    if not found:
        return units
    ses, shs, per_sh, active = map(int, found[-1])
    units.layout = Layout(ses, shs, per_sh // CUS_PER_WGP)
    units.active = active
    rows: dict[tuple[int, int], int] = {}
    for line_mode, se, sh, cc, spi in UNLOCK_RE.findall(log):
        if line_mode in KEEPS:
            rows[(int(se), int(sh))] = live_mask(int(spi, 16), int(cc, 16), units.layout)
    wanted = [(se, sh) for se in range(ses) for sh in range(shs)]
    if units.switch and all(key in rows for key in wanted):
        masks = [rows[key] for key in wanted]
        if masks_fit(masks, units):
            units.masks, units.source = masks, "log"
    return units


def kernel_log() -> str:
    """This boot's kernel log, or nothing when your user can't read it."""
    exe = shutil.which("journalctl")
    if not exe:
        return ""
    try:
        return subprocess.run([exe, "-k", "-b", "--no-pager", "-q", "--grep", "active_cu_number|ps5-40cu-enable"],
                              capture_output=True, text=True, timeout=20).stdout
    except (OSError, subprocess.SubprocessError):
        return ""


def switch_mode(path: Path | None = None) -> str | None:
    try:
        return (path or PARAMETER).read_text().strip()
    except OSError:
        return None


def read() -> Units:
    return parse(kernel_log(), switch_mode())


def scan_masks(text: str) -> list[int]:
    """The masks of the script's "@@ scan live 0x1f,0x0f,0x1f,0x0f" line."""
    return [int(part, 16) for part in text.split(",") if part.strip()]
