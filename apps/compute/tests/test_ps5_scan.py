# SPDX-License-Identifier: GPL-3.0-or-later
"""ps5-compute-units.sh reads the GPU and writes nothing: no register, no file in your home folder. Its functions run in
bash here against a fake umr."""
import re
import subprocess
import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.skipif(sys.platform == "win32", reason="runs the script's bash functions")

SCRIPT = Path(__file__).resolve().parents[1] / "ps5-compute-units.sh"


def _bash(script: str) -> subprocess.CompletedProcess:
    return subprocess.run(["bash", "-c", script], capture_output=True, text=True, timeout=30)


def test_the_script_writes_nothing():
    text = SCRIPT.read_text()
    assert " -w " not in text and "reg_write" not in text
    for word in ("ps5-cu-unlock", "systemctl", "reboot", "STATE_DIR", "memtest_vulkan", "--same-boot", "--auto"):
        assert word not in text, word


def test_the_script_looks_for_the_ps5_gpu_not_the_bc250s():
    text = SCRIPT.read_text()
    assert 'GPU_ID="1002:13fb"' in text
    assert "13fe" not in text


def test_the_live_masks_leave_out_the_wgps_that_cc_marks_inactive():
    """Read on a PS5, 13-12-2026: SPI is 0xffff on every row, CC is 0xffe00000 on SH0 and 0xfff00000 on SH1."""
    text = SCRIPT.read_text()
    body = re.search(r"^read_spi_all\(\) \{.*?^\}", text, re.S | re.M).group(0)
    hexm = re.search(r"^hexm\(\) \{.*?\}$", text, re.M).group(0)
    script = f"""
        SES=2 SHS=2 WGPS=5
        {hexm}
        REG_SPI=spi REG_CC=cc
        reg_read() {{ if [[ $1 == spi ]]; then echo 0x0000ffff; elif (( $3 == 0 )); then echo 0xffe00000; else echo 0xfff00000; fi; }}
        {body}
        read_spi_all
    """
    assert _bash(script).stdout.strip() == "0x1f,0x0f,0x1f,0x0f"


def test_the_layout_line_is_read_as_the_driver_prints_it():
    text = SCRIPT.read_text()
    line = re.search(r"^read -r .*$", text, re.M).group(0)
    script = f"""
        LAYOUT="SE 2, SH per SE 2, CU per SH 10, active_cu_number 36"
        {line}
        echo "$SES $SHS $CU_PER_SH $DRIVER_CUS"
    """
    assert _bash(script).stdout.strip() == "2 2 10 36"


def test_help_and_an_unknown_option():
    assert subprocess.run(["bash", str(SCRIPT), "--help"], capture_output=True, text=True).stdout.startswith(
        "ps5-compute-units.sh - reads which compute units")
    run = subprocess.run(["bash", str(SCRIPT), "--write"], capture_output=True, text=True, timeout=30)
    assert run.returncode != 0 and "unknown option: --write" in run.stderr
