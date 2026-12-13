# SPDX-License-Identifier: GPL-3.0-or-later
"""ps5-cores.sh itself, run with results in a temp folder: the scan, the plan with the control's rounds
first, the stop after a failed control, and that nothing of an unlock is left in it. No load runs here."""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "ps5-cores.sh"
pytestmark = pytest.mark.skipif(not Path("/sys/devices/system/cpu/online").is_file(), reason="needs Linux's sysfs")


def run(home, *args, stdin="", gui=True):
    env = dict(os.environ, HOME=str(home), XDG_DATA_HOME=str(home / ".local" / "share"), NO_COLOR="1")
    if gui:
        env["PS5_GUI"] = "1"
    return subprocess.run(["bash", str(SCRIPT), *args], input=stdin, capture_output=True, text=True, env=env,
                          timeout=60)


def state(home, runs=(), rounds=1, cores="0 1"):
    folder = home / ".local" / "share" / "ps5-cores"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "config").write_text(f"CORES={cores}\nROUNDS={rounds}\nTIME=60\nLOAD_TOOL=stress-ng\nRAS=0\n")
    (folder / "runs.tsv").write_text("".join(
        f"2026-12-13 22:10:32\tbc5c8057\t{r}\t{item}\t0-3\t{outcome}\t0\t0\t57\t3491\t-\t60\tstress-ng\t-\n"
        for r, item, outcome in runs))
    return folder


def test_nothing_of_the_unlock_is_left():
    text = SCRIPT.read_text()
    for word in ("setpci", "smu_send", "0x5A870", "apply_unlock", "systemctl reboot", "--same-boot", "--auto"):
        assert word not in text, word


def test_the_scan_reads_only(home):
    result = run(home, "--scan")
    assert result.returncode == 0, result.stderr
    notes = dict(line.split(" ", 3)[2:] for line in result.stdout.splitlines() if line.startswith("@@ scan "))
    assert set(notes) == {"threads", "cores", "offline", "journal", "stress-ng", "load"}
    assert int(notes["threads"]) >= 1 and notes["journal"] in ("user", "sudo")
    folder = home / ".local" / "share" / "ps5-cores"
    assert not (folder / "config").exists()                 # a scan starts no run


def test_status_shows_the_plan(home):
    state(home, [(1, "control", "PASS")], rounds=2)
    result = run(home, "--status", gui=False)
    assert result.returncode == 0, result.stderr
    assert "control        1/2    GOOD   PASS" in result.stdout
    assert "core0          0/2    not tested yet" in result.stdout
    assert "- 1 of 6 attempts done. Run the script again to continue." in result.stdout


def test_a_finished_run_says_so(home):
    state(home, [(1, "control", "PASS"), (1, "core0", "PASS"), (1, "core1", "PASS")])
    result = run(home, "--status", gui=False)
    assert "- Every core passed every round, together and alone." in result.stdout


@pytest.mark.skipif(not shutil.which("stress-ng"), reason="the script asks for stress-ng before it reads the plan")
def test_a_failed_control_stops_before_the_cores(home):
    folder = state(home, [(1, "control", "VERIFY-FAIL")])
    result = run(home, stdin="y\ny\ny\n")
    assert result.returncode == 1, result.stdout + result.stderr
    assert "@@ control-failed" in result.stdout
    assert "@@ attempt" not in result.stdout                # no load was started
    assert "The script does not test the cores one by one." in result.stdout
    assert len((folder / "runs.tsv").read_text().splitlines()) == 1


def test_only_takes_an_item_of_the_run(home):
    state(home)
    result = run(home, "--only", "core9", stdin="y\n")
    if shutil.which("stress-ng"):
        assert result.returncode == 1 and "--only needs an item of this run" in result.stderr
