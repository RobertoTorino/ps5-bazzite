# SPDX-License-Identifier: GPL-3.0-or-later
"""CU Unlock on a PS5, up to the scan: the scripts read the GPU and write nothing. The steps after the scan are
bc250-bazzite's, made for the BC-250's masks, and stay closed until they are adapted and tried on a PS5."""
import re
import subprocess
import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.skipif(sys.platform == "win32", reason="runs the scripts' bash functions")

APP = Path(__file__).resolve().parents[1]
BISECT = APP / "ps5-cu-bisect.sh"
UNLOCK = APP / "ps5-cu-unlock.sh"


def _bash(script: str) -> subprocess.CompletedProcess:
    return subprocess.run(["bash", "-c", script], capture_output=True, text=True, timeout=30)


def test_the_bisect_script_stops_after_the_scan_before_any_write():
    text = BISECT.read_text()
    scan_end = text.index("ev scan tests no")
    guard = text.index('die "the test steps are not adapted to the PS5 yet.')
    assert scan_end < guard
    # Every call that writes a register comes after the guard: the functions are defined above it, never called.
    for call in re.finditer(r"^\s*(apply_masks|unlock_at_boot|reg_write) ", text, re.M):
        assert call.start() > guard, call.group(0)


def test_the_bisect_script_looks_for_the_ps5_gpu_not_the_bc250s():
    text = BISECT.read_text()
    assert 'GPU_ID="1002:13fb"' in text
    assert "13fe" not in text


def test_the_live_masks_leave_out_the_wgps_that_cc_marks_inactive():
    """Read on a PS5, 13-12-2026: SPI is 0xffff on every row, CC is 0xffe00000 on SH0 and 0xfff00000 on SH1."""
    body = re.search(r"^read_spi_all\(\) \{.*?^\}", BISECT.read_text(), re.S | re.M).group(0)
    script = f"""
        hex2() {{ printf '0x%02x' $(( $1 & 31 )); }}
        REG_SPI=spi REG_CC=cc
        reg_read() {{ if [[ $1 == spi ]]; then echo 0x0000ffff; elif (( $3 == 0 )); then echo 0xffe00000; else echo 0xfff00000; fi; }}
        {body}
        read_spi_all
    """
    assert _bash(script).stdout.strip() == "0x1f,0x0f,0x1f,0x0f"


@pytest.mark.parametrize("args", (["0x1f,0x1f,0x1f,0x1f"], ["--install", "0x1f,0x1f,0x1f,0x1f"]))
def test_the_unlock_script_writes_and_installs_nothing_on_a_ps5(args):
    run = subprocess.run(["bash", str(UNLOCK), *args], capture_output=True, text=True, timeout=30)
    assert run.returncode != 0
    assert "not adapted to the PS5 yet" in run.stdout + run.stderr
