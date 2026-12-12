# SPDX-License-Identifier: GPL-3.0-or-later
"""The review: what the journal of the last DAYS days says about the memory, over every boot (owner, 12-12-2026:
"analyze the logs for unexpected program ends or other crashes", automated).

The sessions (watch.py) keep the last 200 games and 50 other programs of the desktop session. The journal keeps more: every boot, and
the kernel's own figures at each kill. The review reads four things from it:

    kills       the kernel's OOM killer: who was ended, and where the memory was at that moment
    guard       systemd-oomd's kills
    crashes     systemd-coredump's entries, counted for each program and signal
    GPU         "Failed to pin framebuffer" (the screen got no VRAM) and ring timeouts (the GPU hung)

The kernel prints a report before each kill: the pages the programs hold (active_anon, inactive_anon, with the
shared memory in them), the file cache, the kernel's slabs, the page tables, the free pages, the swap left and the
RAM. What the RAM holds beyond those is outside every program: the memory the GPU borrows (GTT) and zram's store
are there. A kill ends a program, so it frees nothing of that. What a kill was short of (cause()):

    its own limit   the kill was inside a memory limit of the program's group (a container), not the board's
    swap full       under SWAP_LEFT of the swap was free
    outside         OUTSIDE_SHARE of the RAM or more was outside the programs, with swap left: more swap would not
                    have helped, a lower GTT limit leaves the system room
    programs        otherwise: the programs filled the RAM

Kills within EVENT_S seconds are one event: the kernel goes on ending programs until an allocation succeeds (owner's
board, 28-11-2026: seven kills in one second, with 2.5 GiB of swap free).

    python -m vram_manager.review               the review in words
    python -m vram_manager.review --json        the same as one JSON object
    python -m vram_manager.review --write       written to REVIEW beside the sessions, for the window

The watcher starts the --write form on its own, at its start and every REVIEW_S seconds (watch.py), so the review is
there without anyone asking. Reading the journal needs no root: the user is in the wheel group on Bazzite, and
without that the journal holds the user's own entries only, which the review says. Standard library only."""

from __future__ import annotations

import json
import re
import subprocess
import sys
import time
from collections import Counter
from collections.abc import Callable
from dataclasses import asdict, dataclass, field
from pathlib import Path

DAYS = 30
EVENT_S = 120                   # kills this close together are one event
SWAP_LEFT = 0.05                # a kill with less than this share of the swap free: "swap full"
OUTSIDE_SHARE = 0.5             # a kill with this share of the RAM outside the programs: "outside"
LOOP = 20                       # a program with this many crashes on one day crashed in a loop
REVIEW_S = 6 * 3600             # the watcher reviews again after this long
COREDUMP = "fc2e22bc6ee647b6b90729ab34a250b1"   # systemd-coredump's message ID
KERNEL = ("invoked oom-killer|oom-kill:|Free swap|Total swap|pages RAM|pages reserved|active_anon:|active_file:|"
          r"slab_reclaimable:|shmem:|free:|Failed to pin framebuffer|ring \S+ timeout")

OWN_LIMIT, SWAP_FULL, OUTSIDE, PROGRAMS = "its own limit", "swap full", "outside", "programs"
CAUSES = {
    OWN_LIMIT: "the program's group reached its own memory limit",
    SWAP_FULL: "the swap was full",
    OUTSIDE: "the RAM was held outside the programs, with swap left",
    PROGRAMS: "the programs filled the RAM",
}

Journal = Callable[[list[str]], str]


def review_path() -> Path:
    from . import watch
    return watch.data_dir() / "review.json"


@dataclass
class Kill:
    t: float                        # epoch seconds
    boot: str
    task: str                       # the process the kernel ended
    unit: str                       # the last part of its cgroup: the program's unit, or a container
    board: bool = True              # a kill for the whole board; False: inside a group's own limit
    programs_kib: int = 0           # active_anon + inactive_anon: the programs' memory, shared memory included
    files_kib: int = 0              # the file cache
    kernel_kib: int = 0             # slabs and page tables
    free_kib: int = 0
    ram_kib: int = 0                # the RAM, less the kernel's reserved pages
    swap_free_kib: int = 0
    swap_total_kib: int = 0

    @property
    def outside_kib(self) -> int:
        """The RAM no program, cache or slab holds: the GPU's borrowed memory and zram's store are there."""
        return max(self.ram_kib - self.programs_kib - self.files_kib - self.kernel_kib - self.free_kib, 0)

    @property
    def cause(self) -> str:
        if not self.board:
            return OWN_LIMIT
        if self.swap_total_kib and self.swap_free_kib < self.swap_total_kib * SWAP_LEFT:
            return SWAP_FULL
        if self.ram_kib and self.outside_kib >= self.ram_kib * OUTSIDE_SHARE:
            return OUTSIDE
        return PROGRAMS


@dataclass
class Event:
    """The kills of one shortage: the first one's figures say where the memory was."""
    kills: list[Kill]

    @property
    def first(self) -> Kill:
        return self.kills[0]

    @property
    def cause(self) -> str:
        return self.first.cause

    @property
    def tasks(self) -> list[str]:
        return list(dict.fromkeys(k.task for k in self.kills))


@dataclass
class Review:
    since: float
    until: float
    events: list[Event] = field(default_factory=list)
    guard_kills: int = 0                                        # systemd-oomd's
    crashes: dict[str, int] = field(default_factory=dict)       # "steamwebhelper, SIGSEGV" -> how often
    loops: dict[str, int] = field(default_factory=dict)         # the same, for LOOP or more on one day: that day's
    pin_failures: int = 0                                       # "Failed to pin framebuffer"
    pin_last: float = 0.0
    gpu_timeouts: int = 0
    gpu_last: float = 0.0
    whole_journal: bool = True                                  # False: only the user's own entries could be read


# --- Reading ---------------------------------------------------------------------------------------------------

def _journal(args: list[str]) -> str:
    try:
        return subprocess.run(["journalctl", "--no-pager", "-o", "json", *args], capture_output=True, text=True,
                              timeout=120, check=False).stdout
    except (OSError, subprocess.SubprocessError):
        return ""


def _entries(text: str) -> list[dict]:
    """journalctl's JSON lines; an entry whose message is not text (the journal gives bytes as a list) is left out."""
    out = []
    for line in text.splitlines():
        try:
            entry = json.loads(line)
        except ValueError:
            continue
        if isinstance(entry, dict) and isinstance(entry.get("MESSAGE", ""), str):
            out.append(entry)
    return out


def _time(entry: dict) -> float:
    try:
        return int(entry.get("__REALTIME_TIMESTAMP", 0)) / 1e6
    except (TypeError, ValueError):
        return 0.0


def _numbers(message: str) -> dict[str, int]:
    """The name:number pairs of a line of the kernel's report: "active_anon:19410 inactive_anon:8669"."""
    return {name: int(value) for name, value in re.findall(r"(\w+):(\d+)", message)}


def _kib(message: str) -> int:
    match = re.search(r"=\s*(\d+)kB", message)
    return int(match.group(1)) if match else 0


def read_kernel(entries: list[dict]) -> tuple[list[Kill], list[float], list[float]]:
    """The kills, with the figures of the report before each, and the times of the framebuffer pin failures and
    the GPU ring timeouts. Pages are 4 KiB. Two reports printed at once share their figures: they are of the same
    second."""
    kills, pins, hangs = [], [], []
    seen: dict[str, int] = {}
    for entry in entries:
        message = entry.get("MESSAGE", "").strip()
        if "Failed to pin framebuffer" in message:
            pins.append(_time(entry))
        elif re.search(r"ring \S+ timeout", message):
            hangs.append(_time(entry))
        elif "invoked oom-killer" in message:
            seen = {}
        elif message.startswith(("active_anon:", "active_file:", "slab_reclaimable:", "mapped:", "free:")):
            seen.update(_numbers(message))
        elif message.startswith("Free swap"):
            seen["swap_free_kib"] = _kib(message)
        elif message.startswith("Total swap"):
            seen["swap_total_kib"] = _kib(message)
        elif message.endswith("pages RAM"):
            seen["ram"] = int(message.split()[0])
        elif message.endswith("pages reserved"):
            seen["reserved"] = int(message.split()[0])
        elif message.startswith("oom-kill:"):
            parts = dict(p.split("=", 1) for p in message[len("oom-kill:"):].split(",") if "=" in p)
            page = 4
            kills.append(Kill(
                t=_time(entry), boot=str(entry.get("_BOOT_ID", "")), task=parts.get("task", ""),
                unit=parts.get("task_memcg", "").rstrip("/").rsplit("/", 1)[-1],
                board=parts.get("constraint", "CONSTRAINT_NONE") != "CONSTRAINT_MEMCG",
                programs_kib=(seen.get("active_anon", 0) + seen.get("inactive_anon", 0)) * page,
                files_kib=(seen.get("active_file", 0) + seen.get("inactive_file", 0)) * page,
                kernel_kib=(seen.get("slab_reclaimable", 0) + seen.get("slab_unreclaimable", 0)
                            + seen.get("pagetables", 0)) * page,
                free_kib=seen.get("free", 0) * page,
                ram_kib=max(seen.get("ram", 0) - seen.get("reserved", 0), 0) * page,
                swap_free_kib=seen.get("swap_free_kib", 0), swap_total_kib=seen.get("swap_total_kib", 0)))
    return kills, pins, hangs


def events(kills: list[Kill]) -> list[Event]:
    """The kills in order, those of one boot within EVENT_S of the one before together."""
    out: list[Event] = []
    for kill in sorted(kills, key=lambda k: k.t):
        last = out[-1].kills[-1] if out else None
        if last is not None and last.boot == kill.boot and kill.t - last.t <= EVENT_S:
            out[-1].kills.append(kill)
        else:
            out.append(Event([kill]))
    return out


def read_crashes(entries: list[dict]) -> tuple[dict[str, int], dict[str, int]]:
    """How often each program crashed on each signal, most first, and the programs that crashed LOOP times or more
    on one day, with that day's count."""
    total: Counter[str] = Counter()
    days: Counter[tuple[str, str]] = Counter()
    for entry in entries:
        name = str(entry.get("COREDUMP_COMM", "")).strip()
        if not name:
            continue
        key = ", ".join(filter(None, [name, str(entry.get("COREDUMP_SIGNAL_NAME", ""))]))
        total[key] += 1
        days[(key, time.strftime("%Y-%m-%d", time.localtime(_time(entry))))] += 1
    loops: dict[str, int] = {}
    for (key, _day), count in days.items():
        if count >= LOOP:
            loops[key] = max(loops.get(key, 0), count)
    return dict(total.most_common()), loops


def read(now: float | None = None, days: int = DAYS, journal: Journal = _journal) -> Review:
    now = time.time() if now is None else now
    since = now - days * 86400
    window = ["--since", f"@{int(since)}", "--until", f"@{int(now)}"]
    kernel = _entries(journal([*window, "--output-fields=MESSAGE,_BOOT_ID", "_TRANSPORT=kernel", "-g", KERNEL]))
    kills, pins, hangs = read_kernel(kernel)
    crashes, loops = read_crashes(_entries(journal(
        [*window, "--output-fields=COREDUMP_COMM,COREDUMP_SIGNAL_NAME", f"MESSAGE_ID={COREDUMP}"])))
    guard = _entries(journal([*window, "--output-fields=MESSAGE", "-u", "systemd-oomd.service", "-g", "^Killed "]))
    # A user outside the journal's groups reads no kernel entry at all: one line of any boot tells.
    whole = bool(kernel) or bool(_entries(journal(["--output-fields=MESSAGE", "_TRANSPORT=kernel", "-n", "1"])))
    return Review(since, now, events(kills), len(guard), crashes, loops, len(pins), max(pins, default=0.0),
                  len(hangs), max(hangs, default=0.0), whole)


# --- In words --------------------------------------------------------------------------------------------------

def _gib(kib: int) -> str:
    return f"{kib / 1024 / 1024:.1f} GiB"


def _day(t: float) -> str:
    return time.strftime("%d-%m-%Y", time.localtime(t))


def _stamp(t: float) -> str:
    return time.strftime("%d-%m-%Y %H:%M", time.localtime(t))


def event_text(event: Event) -> str:
    """One event as a line: when, who was ended, and where the memory was."""
    k = event.first
    ended = ", ".join(event.tasks[:4]) + (" and more" if len(event.tasks) > 4 else "")
    count = f"{len(event.kills)} kills" if len(event.kills) > 1 else "1 kill"
    figures = (f"Programs {_gib(k.programs_kib)}, outside the programs {_gib(k.outside_kib)} of {_gib(k.ram_kib)}, "
               f"swap free {_gib(k.swap_free_kib)} of {_gib(k.swap_total_kib)}.") if k.ram_kib else ""
    return f"{_stamp(k.t)}: {count} ({ended}). {CAUSES[event.cause][0].upper() + CAUSES[event.cause][1:]}. {figures}"


def findings(review: Review) -> list[str]:
    """What the review points to, one sentence or two each, the most pressing first. Empty when nothing happened."""
    out = []
    by_cause: dict[str, list[Event]] = {}
    for event in review.events:
        by_cause.setdefault(event.cause, []).append(event)

    def times(found: list[Event]) -> str:
        return f"{len(found)} time{'s' if len(found) != 1 else ''}, last on {_day(found[-1].first.t)}"

    if OUTSIDE in by_cause:
        found = by_cause[OUTSIDE]
        most = max(found, key=lambda e: e.first.outside_kib).first
        out.append(f"The kernel ended programs while the RAM was held outside the programs: {times(found)}. "
                   f"At most {_gib(most.outside_kib)} of {_gib(most.ram_kib)} was there, and "
                   f"{_gib(most.swap_free_kib)} of swap was free. The GPU's borrowed memory is there, and no kill "
                   "frees it. More swap does not help here. A lower GTT limit leaves the system room.")
    if SWAP_FULL in by_cause:
        found = by_cause[SWAP_FULL]
        out.append(f"The kernel ended programs with the swap full: {times(found)}. A larger swap helps here.")
    if PROGRAMS in by_cause:
        found = by_cause[PROGRAMS]
        out.append(f"The kernel ended programs while the programs filled the RAM, with swap left: {times(found)}.")
    if OWN_LIMIT in by_cause:
        found = by_cause[OWN_LIMIT]
        out.append(f"A program reached its own group's memory limit: {times(found)}. The board had memory left.")
    if review.guard_kills:
        out.append(f"The memory guard ended a program {review.guard_kills} time"
                   f"{'s' if review.guard_kills != 1 else ''}.")
    if review.pin_failures:
        out.append(f"The screen got no VRAM {review.pin_failures} time{'s' if review.pin_failures != 1 else ''} "
                   f"(Failed to pin framebuffer), last on {_day(review.pin_last)}. A larger VRAM split gives the "
                   "screen room.")
    if review.gpu_timeouts:
        out.append(f"The GPU hung {review.gpu_timeouts} time{'s' if review.gpu_timeouts != 1 else ''} "
                   f"(ring timeout), last on {_day(review.gpu_last)}. That is not a lack of memory.")
    for key, count in sorted(review.loops.items(), key=lambda kv: -kv[1]):
        out.append(f"{key.split(', ')[0]} crashed {count} times on one day ({key.split(', ')[-1]}). "
                   "A crash is not a lack of memory.")
    if not review.whole_journal:
        out.append("Only your own journal entries could be read, so the kernel's kills are not in this review.")
    return out


def text(review: Review) -> str:
    days = round((review.until - review.since) / 86400)
    lines = [f"The memory review of the last {days} days", ""]
    found = findings(review)
    lines += [f"- {line}" for line in found] if found else ["Nothing ended for a lack of memory, and nothing crashed."]
    if review.events:
        lines += ["", "Each time the kernel ended programs:"] + [f"- {event_text(e)}" for e in review.events]
    if review.crashes:
        lines += ["", "Crashes:"] + [f"- {key}: {count}" for key, count in review.crashes.items()]
    return "\n".join(lines) + "\n"


def as_dict(review: Review) -> dict:
    data = asdict(review)
    data["events"] = [{"cause": e.cause, "text": event_text(e), "kills": [asdict(k) for k in e.kills]}
                      for e in review.events]
    data["findings"] = findings(review)
    return data


def write(review: Review, path: Path | None = None) -> None:
    path = path or review_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(as_dict(review), indent=1), encoding="utf-8")
    tmp.replace(path)


def read_written(path: Path | None = None) -> dict | None:
    """The review the watcher wrote last; None when there is none yet."""
    try:
        data = json.loads((path or review_path()).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def written_events(data: dict | None) -> list[Event]:
    """The events of a written review, for the learning steps (learn.with_events())."""
    out = []
    for event in (data or {}).get("events", []):
        try:
            kills = [Kill(**kill) for kill in event["kills"]]
        except (KeyError, TypeError):
            continue
        if kills:
            out.append(Event(kills))
    return out


def main(argv: list[str] | None = None) -> int:
    import argparse
    parser = argparse.ArgumentParser(prog="review", description="PS5 Memory Manager: the memory review")
    parser.add_argument("--days", type=int, default=DAYS)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--json", action="store_true")
    group.add_argument("--write", action="store_true")
    args = parser.parse_args(argv)
    review = read(days=max(args.days, 1))
    if args.write:
        write(review)
    elif args.json:
        print(json.dumps(as_dict(review), indent=1))
    else:
        print(text(review), end="")
    return 0


if __name__ == "__main__":
    sys.exit(main())
