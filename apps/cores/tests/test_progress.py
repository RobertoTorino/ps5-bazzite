# SPDX-License-Identifier: GPL-3.0-or-later
"""progress.py reads where a core test stands from the script's files, by the script's own rules, and the cores and
threads from sysfs."""

from __future__ import annotations

from cores_threads import progress


def write(folder, runs=(), rounds=2, cores="0 1 2 3"):
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "config").write_text(f"CORES={cores}\nROUNDS={rounds}\nTIME=60\nLOAD_TOOL=stress-ng\nRAS=0\n")
    (folder / "runs.tsv").write_text("".join(
        f"2026-12-13 22:10:32\tbc5c8057\t{r}\t{item}\t0-7\t{outcome}\t0\t0\t57\t3491\t-\t60\tstress-ng\t-\n"
        for r, item, outcome in runs))
    return folder


def sysfs(folder, cores, online, offline=""):
    """A sysfs CPU folder: *cores* is {core: [threads]}."""
    for core, threads in cores.items():
        for thread in threads:
            topology = folder / f"cpu{thread}" / "topology"
            topology.mkdir(parents=True)
            (topology / "core_id").write_text(f"{core}\n")
            freq = folder / f"cpu{thread}" / "cpufreq"
            freq.mkdir()
            (freq / "cpuinfo_max_freq").write_text("3200000\n")
    (folder / "online").write_text(online + "\n")
    (folder / "offline").write_text(offline + "\n")
    (folder / "cpufreq").mkdir()                  # a folder that is no CPU
    return folder


def test_nothing_started(tmp_path):
    p = progress.load(tmp_path / "none")
    assert not p.started and p.control == "none" and not p.finished and not p.stopped
    assert p.items == ["control"]


def test_the_controls_rounds_come_first(tmp_path):
    p = progress.load(write(tmp_path / "a"))
    assert p.started and p.items == ["control", "core0", "core1", "core2", "core3"]
    assert p.total() == 10 and p.done() == 0
    assert p.next_attempt() == (1, "control")
    p = progress.load(write(tmp_path / "a", [(1, "control", "PASS")]))
    assert p.next_attempt() == (2, "control") and p.control == "running"
    p = progress.load(write(tmp_path / "a", [(1, "control", "PASS"), (2, "control", "PASS"), (1, "core0", "PASS")]))
    assert p.control == "passed" and p.next_attempt() == (1, "core1") and p.done() == 3
    assert p.next_attempt("core0") == (2, "core0")


def test_an_aborted_attempt_runs_again(tmp_path):
    p = progress.load(write(tmp_path / "a", [(1, "control", "ABORTED")]))
    assert p.next_attempt() == (1, "control") and p.verdict("control") == "none"


def test_a_failed_control_stops_the_test(tmp_path):
    p = progress.load(write(tmp_path / "a", [(1, "control", "PASS"), (2, "control", "MCE")]))
    assert p.control == "failed" and p.stopped and not p.finished
    assert p.control_failure().round == 2
    p = progress.load(write(tmp_path / "a", [(1, "control", "MCE")]))
    assert p.control == "failed" and not p.stopped          # the script still runs the control's other round


def test_the_verdicts(tmp_path):
    runs = [(r, "control", "PASS") for r in (1, 2)]
    runs += [(r, f"core{c}", "PASS") for r in (1, 2) for c in (0, 1)]
    runs += [(1, "core2", "MCE"), (2, "core2", "VERIFY-FAIL"), (1, "core3", "PASS"), (2, "core3", "CRASH-LOAD")]
    p = progress.load(write(tmp_path / "a", runs))
    assert p.finished and not p.healthy and not p.stopped
    assert p.bad() == ["core2"] and p.random() == ["core3"]
    good = [(r, item, "PASS") for r in (1, 2) for item in p.items]
    p = progress.load(write(tmp_path / "a", good))
    assert p.finished and p.healthy


def test_cores_and_threads_from_sysfs(tmp_path):
    cpu = sysfs(tmp_path / "cpu", {0: [0, 1], 1: [2, 3], 3: [6]}, "0-3,6", "4-5,7")
    assert progress.core_threads(cpu) == {0: [0, 1], 1: [2, 3], 3: [6]}
    assert progress.online_cores(cpu) == [0, 1, 3]
    assert progress.online_threads(cpu) == 5 and progress.offline_threads(cpu) == 3
    assert progress.top_speed(cpu) == 3200
    empty = tmp_path / "empty"
    empty.mkdir()
    assert progress.core_threads(empty) == {} and progress.online_threads(empty) == 0
    assert progress.offline_threads(empty) == 0 and progress.top_speed(empty) == 0


def test_the_windows_own_file(tmp_path):
    progress.write_wizard({"warnings": "busy"}, tmp_path)
    assert progress.read_wizard(tmp_path) == {"warnings": "busy"}
    progress.forget(tmp_path)
    assert progress.read_wizard(tmp_path) == {}
