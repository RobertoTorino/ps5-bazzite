# SPDX-License-Identifier: GPL-3.0-or-later

"""Where a core test stands, read from what ps5-cores.sh keeps in ~/.local/share/ps5-cores/: the
plan, the verdict of every item and the next attempt. The rules are the script's own (build_plan, item_verdict,
next_attempt and the verdict in summary). No Qt here, and nothing is written but the window's own file,
tools-wizard.

The script's items: "control" runs a load on all cores together, every round first. Then each core runs it on its
own (core0, core1, ...), the rounds interleaved. When a control round fails, the script stops before the cores."""

from __future__ import annotations

import os
import re
import shutil
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

FAIL_RE = re.compile(r"^(CRASH-LOAD|MCE|VERIFY-FAIL|LOAD-FAIL|OFFLINE|MPRIME-FAIL|RAS-ERROR)$")


def state_dir() -> Path:
    return Path(os.environ.get("XDG_DATA_HOME") or (Path.home() / ".local/share")) / "ps5-cores"


def boot_id() -> str:
    try:
        return Path("/proc/sys/kernel/random/boot_id").read_text().strip()
    except OSError:
        return "unknown"


def ids(text: str) -> list[int]:
    return [int(t) for t in text.split() if t.isdigit()]


@dataclass
class Attempt:
    round: int
    item: str
    outcome: str
    note: str = ""


def read_runs(path: Path) -> list[Attempt]:
    attempts = []
    try:
        text = path.read_text(errors="replace")
    except OSError:
        return attempts
    for line in text.splitlines():
        cols = line.split("\t")
        if len(cols) < 6:
            continue
        try:
            rnd = int(cols[2])
        except ValueError:
            continue
        attempts.append(Attempt(rnd, cols[3], cols[5], cols[10] if len(cols) > 10 else ""))
    return attempts


def read_config(path: Path) -> dict[str, str]:
    cfg: dict[str, str] = {}
    try:
        for line in path.read_text(errors="replace").splitlines():
            if "=" in line:
                key, value = line.split("=", 1)
                cfg.setdefault(key, value)          # cfg_get takes the first
    except OSError:
        pass
    return cfg


def verdict(attempts: list[Attempt], item: str) -> str:
    """none, good, bad or random, as item_verdict: aborted attempts don't count."""
    outs = [a.outcome for a in attempts if a.item == item and a.outcome != "ABORTED"]
    if not outs:
        return "none"
    fails = sum(1 for o in outs if FAIL_RE.match(o))
    if fails == 0:
        return "good"
    return "bad" if fails == len(outs) else "random"


def attempt_done(attempts: list[Attempt], rnd: int, item: str) -> bool:
    return any(a.round == rnd and a.item == item and a.outcome != "ABORTED" for a in attempts)


@dataclass
class Progress:
    started: bool = False
    cores: list[int] = field(default_factory=list)     # the cores of the run, as they were online at its start
    rounds: int = 3
    time_secs: int = 600
    load_tool: str = "stress-ng"
    attempts: list[Attempt] = field(default_factory=list)
    pending: list[str] = field(default_factory=list)   # round item boot cpus secs tool of an unfinished attempt
    ras: bool = False                        # --rasdaemon, kept by the script like the other settings

    @property
    def items(self) -> list[str]:
        """The items of the run, as build_plan."""
        return ["control", *(f"core{c}" for c in self.cores)]

    def total(self, only: str = "") -> int:
        return self.rounds * sum(1 for it in self.items if not only or it == only)

    def done(self, only: str = "") -> int:
        return sum(1 for r in range(1, self.rounds + 1) for it in self.items
                   if (not only or it == only) and attempt_done(self.attempts, r, it))

    def next_attempt(self, only: str = "") -> tuple[int, str] | None:
        """The first attempt without a result, as the script's: the control's rounds, then the cores' rounds."""
        for group in (["control"], self.items[1:]):
            for r in range(1, self.rounds + 1):
                for it in group:
                    if (not only or it == only) and not attempt_done(self.attempts, r, it):
                        return r, it
        return None

    def verdict(self, item: str) -> str:
        return verdict(self.attempts, item)

    @property
    def control(self) -> str:
        """none, running (rounds left, none failed), passed or failed."""
        if not self.started:
            return "none"
        v = self.verdict("control")
        if v in ("bad", "random"):
            return "failed"
        if self.next_attempt("control") is not None:
            return "none" if v == "none" else "running"
        return "passed"

    def control_failure(self) -> Attempt | None:
        """The first control attempt that failed."""
        return next((a for a in self.attempts if a.item == "control" and FAIL_RE.match(a.outcome)), None)

    @property
    def crashed(self) -> bool:
        """An attempt of an earlier boot did not finish: the script asks what happened."""
        return len(self.pending) >= 3 and self.pending[2] != boot_id()

    def bad(self) -> list[str]:
        return [it for it in self.items[1:] if self.verdict(it) == "bad"]

    def random(self) -> list[str]:
        return [it for it in self.items[1:] if self.verdict(it) == "random"]

    @property
    def stopped(self) -> bool:
        """The control failed, so the script tests no core on its own."""
        return self.control == "failed" and self.next_attempt("control") is None

    @property
    def finished(self) -> bool:
        return self.started and self.next_attempt() is None

    @property
    def healthy(self) -> bool:
        """Every item passed every round: the script's "Every core passed every round, together and alone"."""
        return self.finished and all(self.verdict(it) == "good" for it in self.items)


def load(folder: Path | None = None) -> Progress:
    folder = folder or state_dir()
    cfg = read_config(folder / "config")

    def number(key: str, default: int) -> int:
        try:
            return int(cfg.get(key, "") or default)
        except ValueError:
            return default
    pending: list[str] = []
    try:
        pending = (folder / "pending").read_text().split()
    except OSError:
        pass
    return Progress(bool(cfg), ids(cfg.get("CORES", "")), number("ROUNDS", 3), number("TIME", 600),
                    cfg.get("LOAD_TOOL") or "stress-ng", read_runs(folder / "runs.tsv"), pending,
                    cfg.get("RAS") == "1")


# ------------------------------------------------------------------------------------------- the cores online now
# Read from sysfs, which needs no root: the threads online, the core of each, the threads that are off and the
# highest clock the CPU reports.
CPU_DIR = Path("/sys/devices/system/cpu")


def core_threads(cpu_dir: Path | None = None) -> dict[int, list[int]]:
    """The online threads of each core, by core ID: {0: [0, 1], 1: [2, 3], ...}. A thread that is off has no
    topology in sysfs, so it is not here."""
    found: dict[int, list[int]] = {}
    for topology in (cpu_dir or CPU_DIR).glob("cpu[0-9]*/topology/core_id"):
        try:
            core = int(topology.read_text().strip())
            thread = int(topology.parent.parent.name[3:])
        except (OSError, ValueError):
            continue
        found.setdefault(core, []).append(thread)
    return {core: sorted(threads) for core, threads in sorted(found.items())}


def online_cores(cpu_dir: Path | None = None) -> list[int]:
    """The core IDs of the online threads, sorted and once each, as the script's online_core_ids."""
    return list(core_threads(cpu_dir))


def _count(text: str) -> int:
    """How many CPUs a sysfs list such as "0-11" or "0-3,6" names; 0 when it can't be read."""
    count = 0
    for part in filter(None, text.strip().split(",")):
        first, _, last = part.partition("-")
        try:
            count += int(last or first) - int(first) + 1
        except ValueError:
            return 0
    return count


def online_threads(cpu_dir: Path | None = None) -> int:
    """The threads online now, from the "0-11" list in sysfs; 0 when it can't be read."""
    try:
        return _count(((cpu_dir or CPU_DIR) / "online").read_text())
    except OSError:
        return 0


def offline_threads(cpu_dir: Path | None = None) -> int:
    """The threads the system has turned off, from sysfs's "offline" list."""
    try:
        return _count(((cpu_dir or CPU_DIR) / "offline").read_text())
    except OSError:
        return 0


def top_speed(cpu_dir: Path | None = None) -> int:
    """The highest clock the system reports for a thread, in MHz, from cpufreq's cpuinfo_max_freq; 0 when it has none."""
    best = 0
    for path in (cpu_dir or CPU_DIR).glob("cpu[0-9]*/cpufreq/cpuinfo_max_freq"):
        try:
            best = max(best, int(path.read_text().strip()) // 1000)
        except (OSError, ValueError):
            continue
    return best


def log_needs_password() -> bool:
    """Whether the script needs sudo to read the kernel log, as its own check: your user reads it, or not."""
    exe = shutil.which("journalctl")
    if not exe:
        return True
    try:
        out = subprocess.run([exe, "-k", "-n", "1", "--no-pager", "-q"], capture_output=True, text=True,
                             timeout=10).stdout
    except (OSError, subprocess.SubprocessError):
        return True
    return not out.strip()


# ------------------------------------------------------------------------------------------------ the window's own
# tools-wizard: key=value lines. warnings: the warnings you accepted for this test, so they are asked once.

def wizard_file(folder: Path | None = None) -> Path:
    return (folder or state_dir()) / "tools-wizard"


def read_wizard(folder: Path | None = None) -> dict[str, str]:
    return read_config(wizard_file(folder))


def write_wizard(values: dict[str, str], folder: Path | None = None) -> None:
    path = wizard_file(folder)
    path.parent.mkdir(parents=True, exist_ok=True)
    data = read_wizard(folder)
    data.update(values)
    path.write_text("".join(f"{k}={v}\n" for k, v in data.items() if v != ""))


def forget(folder: Path | None = None) -> None:
    """Start over: the window's own file goes with the script's --reset."""
    wizard_file(folder).unlink(missing_ok=True)
