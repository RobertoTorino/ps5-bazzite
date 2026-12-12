# SPDX-License-Identifier: GPL-3.0-or-later
"""The sessions: what each program asked of the memory while it ran, and how it ended (owner, 26-11-2026).

The watcher runs in the desktop session as a user service (service.py) while recording is on (owner, 26-11-2026:
recording on its own, not with the memory guard):

    python -m vram_manager.watch

Every SAMPLE_S seconds it reads the board's figures: the RAM in use (MemTotal minus MemAvailable), the RAM the GPU
borrows (amdgpu's mem_info_gtt_used), the VRAM in use (mem_info_vram_used), the swap in use, the memory pressure
("full avg10" in /proc/pressure/memory, the share of time every task waited for memory) and the CPU load since the
last look (/proc/stat, all cores together). The CPU load is for context only: nothing is decided on it. It also reads each program of the session:
the units under the user manager's app.slice, with their memory and swap (memory.current, memory.swap.current).

A program is a session when it took MIN_MIB or more at its peak, when it was killed, or when it is a game (owner,
26-11-2026: a PS2 game of 1001 MiB was left out). A session keeps the board's
peaks while it ran. When the program's unit is gone, the watcher writes the session to SESSIONS, newest last, and
keeps the last KEEP. How it ended:

    Closed                          the unit went without a kill
    Guard: swap full                systemd-oomd ended it: swap was over the guard's limit
    Guard: memory pressure          systemd-oomd ended it: memory pressure was over the guard's limit
    Killed: swap full               the kernel's OOM killer ended it, with the swap full at the peak
    Killed: GPU memory              the same, with the GPU borrowing half the RAM or more at the peak
    Killed: RAM full                the same, otherwise
    Crashed                         a process of it dumped core (systemd-coredump): not a lack of memory
    Running when the session ended  the watcher was stopped (log out, shut down) while it ran
    Board restarted while it ran    found open at the next boot: the board froze or lost power

systemd-oomd and the kernel say who they ended in the journal: oomd's "Marked … for killing due to memory used … and
swap used …" and "Memory pressure for … is …", the kernel's "oom-kill:… task_memcg=…", systemd-coredump an entry
with COREDUMP_USER_UNIT, the unit (owner's board, 26-11-2026: shadPS4 stopped on a trap and took 36 s to dump). A program's own oom_kill count
(memory.events) also tells a kernel kill.

The Programs window (owner, 26-11-2026) reads two more records. HISTORY holds one point a minute for HISTORY_S, with
the minute's peaks of the board's figures. PROGRAMS holds each program's runs, its own peak and average memory, and
how often a lack of memory ended it, for every program the watcher has seen.

The owner marks programs in that window to close for games (CLOSES). When a game's unit starts (a Steam shortcut or
game, steam-app<number>), the watcher stops each marked program that runs with `systemctl --user stop`: systemd sends
it SIGTERM, on which most programs save and quit. Steam and the games are never stopped. Each stop goes to
CLOSES_LOG, and the program's session ends as "Closed for a game". A game that runs when the watcher starts closes
nothing.

When a game freezes the board for lack of memory, the watcher ends it (owner, 26-11-2026: "end the game, then
notify"): when the memory pressure stays at STALL_PERCENT or more for STALL_S seconds while a game runs, it sends the
game's unit SIGKILL (systemctl --user kill), which frees its memory at once. The session ends as "Ended: memory
stall", a lack of memory, so the learning steps point to a change at once. A notification says so, with a button
that opens the window. The values are starting values to test on the board.

When a game starts, the watcher also asks which profile it wants (profiles.py: per manager, with a per-game override,
owner 28-11-2026). When the board lacks that profile, a notification says so once a boot, with a button that opens
the window on the profile's question. The watcher writes nothing: the profiles need a restart or the password.

When a program crashes, the session keeps what crashed: the process and its signal, from the crash report
(crash_report()). A program another one started runs in that one's unit, so the process can differ from the
program: Steam started from the suite crashed in the suite's unit (owner's board, 27-11-2026). A crash notification
names the process then, and says where it ran.

When a game crashes, systemd-coredump logs "Process <pid> (<name>) of user <uid> terminated abnormally" at once,
then writes the crash dump, which took 36 s for shadPS4 on the owner's board (26-11-2026); the game's window stays
frozen meanwhile. The watcher looks for that line while a game runs, finds the game by the process's cgroup, and
notifies at once with the memory figures of that moment (owner, 26-11-2026: "notify on crash").

The watcher also starts the memory review (review.py) at its start and every review.REVIEW_S seconds, as a program of
its own: the journal of every boot, read for the kernel's kills, the guard's, the crashes and the GPU's errors. The
review is written beside the sessions. It also starts it when a game ended, and then asks the learning steps for the
change the records point to (offer_change()): a notification names it once, and the window writes it.

A game an emulator manager starts outside Steam counts as a game too (owner, 12-12-2026): its unit's name says
nothing, so a new unit is asked for a manager's run script or emulator among its processes (game_of()). SESSIONS
keeps the last KEEP_GAMES games beside the last KEEP other programs, so desktop programs never push a game out.

Standard library and the app's own modules only, so the service starts without Qt."""

from __future__ import annotations

import json
import os
import re
import shlex
import signal
import subprocess
import sys
import time
from collections.abc import Callable
from dataclasses import asdict, dataclass, field
from pathlib import Path

from . import APP_ID, swap, system

SAMPLE_S = 2
MIN_MIB = 1024                  # a program is a session when it took this much at its peak (memory and swap)
KEEP = 50                       # the sessions of other programs kept in SESSIONS
KEEP_GAMES = 200                # the games' sessions kept beside them: the learning steps and the review read these
LOOKS = 3                       # a new unit is asked this often whether an emulator manager's game runs in it
SWAP_FULL = 0.95                # a kill with the swap this full at the peak: "swap full"
GPU_SHARE = 0.5                 # a kill with the GPU borrowing this share of the RAM at the peak: "GPU memory"
SPARE_MIB = 2048                # the RAM the Smooth profile's GTT limit leaves the system
POINT_S = 60                    # one point of the history a minute
HISTORY_S = 24 * 3600           # the history kept
STALL_PERCENT = 40.0            # a game is ended when the memory pressure stays at this or more ...
STALL_S = 10                    # ... for this long (starting values, owner 26-11-2026)
CRASH = re.compile(r"Process (\d+) \((.*)\) of user \d+ terminated abnormally(?: with signal \d+/(\w+))?")
DUMPED = re.compile(r"Process \d+ \((.*)\) of user \d+ dumped core")

CLOSED = "Closed"
GUARD_SWAP = "Guard: swap full"
GUARD_PRESSURE = "Guard: memory pressure"
KILLED_SWAP = "Killed: swap full"
KILLED_GPU = "Killed: GPU memory"
KILLED_RAM = "Killed: RAM full"
CRASHED = "Crashed"
STALLED = "Ended: memory stall"
SESSION_ENDED = "Running when the session ended"
RESTARTED = "Board restarted while it ran"
CLOSED_FOR_GAME = "Closed for a game"
SHORT_OF_SWAP = (GUARD_SWAP, KILLED_SWAP)
SHORT = (GUARD_SWAP, GUARD_PRESSURE, KILLED_SWAP, KILLED_GPU, KILLED_RAM, STALLED)  # ended by a lack of memory


def data_dir() -> Path:
    from ps5_core.platform import data_home
    return data_home() / APP_ID


def sessions_path() -> Path:
    return data_dir() / "sessions.jsonl"


def open_path() -> Path:
    return data_dir() / "sessions-open.json"


def history_path() -> Path:
    return data_dir() / "history.jsonl"


def programs_path() -> Path:
    return data_dir() / "programs.json"


def closes_path() -> Path:
    return data_dir() / "close-for-games.json"


def choices_path() -> Path:
    return data_dir() / "profiles.json"


def closes_log_path() -> Path:
    return data_dir() / "close-for-games.log"


@dataclass
class Session:
    unit: str                       # the unit under app.slice
    program: str                    # its name for people
    start: float                    # epoch seconds
    boot_id: str
    own_mib: int = 0                # the program's own peak, memory and swap
    ram_mib: int = 0                # the board's peaks while it ran
    gtt_mib: int = 0
    swap_mib: int = 0
    swap_total_mib: int = 0
    ram_total_mib: int = 0
    pressure: float = 0.0
    oom_kills: int = 0              # memory.events oom_kill, last seen
    end: float = 0.0
    ended: str = ""
    vram_mib: int = 0               # the board's peak VRAM in use
    cpu: float = 0.0                # the board's peak CPU load, percent of all cores
    crash: str = ""                 # what crashed, from the crash report: "steam, SIGSEGV"
    game: bool = False              # a game started outside Steam (game_of()); a Steam game's unit says so itself


@dataclass
class Board:
    ram_mib: int = 0
    ram_total_mib: int = 0
    gtt_mib: int = 0
    swap_mib: int = 0
    swap_total_mib: int = 0
    pressure: float = 0.0
    vram_mib: int = 0
    cpu: float = 0.0


@dataclass
class Point:
    """One minute of the history: its start and the minute's peaks."""
    t: float
    ram_mib: int = 0
    gtt_mib: int = 0
    swap_mib: int = 0
    pressure: float = 0.0
    vram_mib: int = 0
    cpu: float = 0.0


@dataclass
class Stats:
    """One program, over every run the watcher saw."""
    program: str
    game: bool = False              # a Steam game, or Steam itself: never closed for a game
    runs: int = 0
    peak_mib: int = 0
    mib_seconds: float = 0.0        # its memory over time, for the average
    seconds: float = 0.0
    killed: int = 0                 # ended by a lack of memory
    last: float = 0.0

    @property
    def average_mib(self) -> int:
        return int(self.mib_seconds / self.seconds) if self.seconds else 0


# --- Reading ---------------------------------------------------------------------------------------------------

def cpu_times(proc_root: Path = Path("/proc")) -> tuple[int, int]:
    """All cores' busy and total time so far (the "cpu" line of /proc/stat, idle and iowait as idle); (0, 0) when
    it cannot be read."""
    try:
        fields = [int(v) for v in (proc_root / "stat").read_text().splitlines()[0].split()[1:]]
    except (OSError, ValueError, IndexError):
        return 0, 0
    total = sum(fields[:8])                     # guest time is counted in user time already
    return total - sum(fields[3:5]), total


def cpu_load(before: tuple[int, int], now: tuple[int, int]) -> float:
    """The CPU load between two cpu_times(), in percent."""
    busy, total = now[0] - before[0], now[1] - before[1]
    return round(100.0 * busy / total, 1) if total > 0 else 0.0


def read_board(sys_root: Path = Path("/sys"), proc_root: Path = Path("/proc")) -> Board:
    info = system._meminfo(proc_root)
    usage = system.read_usage(sys_root, proc_root)
    pressure = 0.0
    try:
        for line in (proc_root / "pressure/memory").read_text().splitlines():
            if line.startswith("full "):
                pressure = float(dict(w.split("=", 1) for w in line.split()[1:]).get("avg10", 0))
    except (OSError, ValueError):
        pass
    total = info.get("MemTotal", 0)
    return Board(ram_mib=(total - info.get("MemAvailable", total)) // 1024, ram_total_mib=total // 1024,
                 gtt_mib=usage.gtt_used_mib or 0, vram_mib=usage.vram_used_mib or 0,
                 swap_mib=(info.get("SwapTotal", 0) - info.get("SwapFree", 0)) // 1024,
                 swap_total_mib=info.get("SwapTotal", 0) // 1024, pressure=pressure)


def app_slice(proc_root: Path = Path("/proc"), cgroup_root: Path = Path("/sys/fs/cgroup")) -> Path | None:
    """The user manager's app.slice, from the watcher's own cgroup (it runs under the same user manager)."""
    try:
        line = (proc_root / "self/cgroup").read_text().splitlines()[0]
    except (OSError, IndexError):
        return None
    path = line.split("::", 1)[-1]
    match = re.match(r"(.*/user@[^/]+\.service)/", path + "/")
    return cgroup_root / match.group(1).lstrip("/") / "app.slice" if match else None


def _bytes(path: Path) -> int:
    try:
        return int(path.read_text().strip())
    except (OSError, ValueError):
        return 0


def read_programs(folder: Path | None) -> dict[str, tuple[int, int]]:
    """Each unit under app.slice: (its memory and swap in MiB, its oom_kill count)."""
    out: dict[str, tuple[int, int]] = {}
    if folder is None:
        return out
    try:
        units = [p for p in folder.iterdir() if p.is_dir()]
    except OSError:
        return out
    for unit in units:
        kills = 0
        try:
            for line in (unit / "memory.events").read_text().splitlines():
                if line.startswith("oom_kill "):
                    kills = int(line.split()[1])
        except (OSError, ValueError):
            pass
        mib = (_bytes(unit / "memory.current") + _bytes(unit / "memory.swap.current")) // (1024 * 1024)
        out[unit.name] = (mib, kills)
    return out


# --- Names -----------------------------------------------------------------------------------------------------

DESKTOP_DIRS = (Path.home() / ".local/share/applications", Path.home() / ".local/share/flatpak/exports/share/applications",
                Path("/var/lib/flatpak/exports/share/applications"), Path("/usr/share/applications"))


def shown_name(name: str) -> str:
    """A program's name as it goes on screen: systemd's escapes read back (\\x2f is /), and the home folder as ~. A
    program started by its path has that path as its name (owner's board, 11-12-2026: a run.sh in the home folder),
    and no user name goes on screen."""
    from ps5_core.platform import private
    return private(re.sub(r"\\x([0-9a-fA-F]{2})", lambda m: chr(int(m.group(1), 16)), name))


def desktop_id(unit: str) -> str:
    """The app a unit runs, as the desktop names it: app-org.kde.konsole-423093.scope is org.kde.konsole."""
    name = unit.replace("\\x2d", "-")
    name = re.sub(r"\.(scope|service)$", "", name)
    name = name.split("@", 1)[0]
    name = re.sub(r"^app-", "", name)
    name = re.sub(r"^flatpak-", "", name)
    return re.sub(r"-\d+$", "", name)


def is_game(unit: str) -> bool:
    """A Steam game's unit, a shortcut's too (the emulators' games): app-steam-app<number>-<n>.scope."""
    return re.fullmatch(r"steam-app\d+", desktop_id(unit)) is not None


def game_session(session: Session) -> bool:
    """A game's session: a Steam game's unit, or a game an emulator manager started outside Steam."""
    return session.game or is_game(session.unit)


EMULATOR = re.compile(r"/ps5-([a-z0-9]+?)(?:-manager)?/emulator/")   # where a manager keeps its emulator


def _arguments(pid: str, proc_root: Path) -> list[str]:
    try:
        return [a for a in (proc_root / pid / "cmdline").read_bytes().decode(errors="replace").split("\0") if a]
    except OSError:
        return []


def game_of(folder: Path, proc_root: Path = Path("/proc"), steam_dir: Path | None = None) -> tuple[str, str] | None:
    """The emulator manager's game that runs in a unit, as (the manager's key, the game's name); None when none
    does. A manager's Start game runs its run script in a scope of its own (core's processes.start), outside Steam,
    so the unit's name says nothing (owner, 12-12-2026: such a program counts as a game). A process of the unit
    tells: one of its arguments is a run script, ps5-<key>-run, or a path in a manager's emulator folder. The name
    is the Steam shortcut's that starts the same game file, else the file's name, else the manager's key."""
    from . import profiles
    try:
        pids = [pid for procs in folder.rglob("cgroup.procs") for pid in procs.read_text().split()]
    except OSError:
        return None
    for pid in pids:
        args = _arguments(pid, proc_root)
        key = next((k for k in map(profiles.manager_of, args) if k), "")
        if not key:
            match = next((m for m in map(EMULATOR.search, args) if m), None)
            key = match.group(1) if match else ""
        if not key:
            continue
        files = [a for a in args if a.startswith("/") and not profiles.manager_of(a) and not EMULATOR.search(a)]
        for item in profiles._shortcuts(steam_dir):
            if profiles.manager_of(str(profiles._field(item, "Exe"))) == key and any(
                    f in str(profiles._field(item, "LaunchOptions")) for f in files):
                return key, str(profiles._field(item, "AppName"))
        return key, (Path(files[-1]).name if files else f"{key} game")
    return None


def never_closed(unit: str) -> bool:
    """Steam and its games: closing them for a game would end the game."""
    return is_game(unit) or desktop_id(unit) == "steam"


def steam_name(number: int, steam_dir: Path | None) -> str:
    """A Steam game's name: a shortcut's by its appid, else the installed game's manifest; "" when neither."""
    if steam_dir is None:
        return ""
    try:
        from ps5_core import steam
        for item in steam.shortcuts(steam_dir):
            if int(steam.field(item, "appid", 0)) & 0xFFFFFFFF == number:
                return str(steam.field(item, "AppName"))
    except Exception:  # noqa: BLE001  (a name is a nicety: the unit's own stays)
        pass
    try:
        text = (steam_dir / "steamapps" / f"appmanifest_{number}.acf").read_text(errors="replace")
        match = re.search(r'"name"\s+"([^"]*)"', text)
        return match.group(1) if match else ""
    except OSError:
        return ""


def program_name(unit: str, steam_dir: Path | None = None, dirs: tuple[Path, ...] | None = None) -> str:
    """A unit's name for people: a Steam game's name, the Name of the app's desktop file, else the app's ID."""
    app = desktop_id(unit)
    match = re.fullmatch(r"steam-app(\d+)", app)
    if match:
        return steam_name(int(match.group(1)), steam_dir) or f"Steam game {match.group(1)}"
    for folder in DESKTOP_DIRS if dirs is None else dirs:
        try:
            for line in (folder / f"{app}.desktop").read_text(errors="replace").splitlines():
                if line.startswith("Name="):
                    return line[5:].strip()
        except OSError:
            continue
    return shown_name(app)


# --- How a program ended ---------------------------------------------------------------------------------------

def _journal(args: list[str]) -> str:
    try:
        return subprocess.run(["journalctl", "--no-pager", "-o", "cat", *args], capture_output=True, text=True,
                              timeout=30, check=False).stdout
    except (OSError, subprocess.SubprocessError):
        return ""


def ending(session: Session, journal: Callable[[list[str]], str] = _journal) -> str:
    """How the session's program ended, from the journal since it started and its own oom_kill count."""
    since = ["-b", "--since", f"@{int(session.start)}"]
    for line in journal([*since, "-u", "systemd-oomd.service"]).splitlines():
        if f"/{session.unit}" in line or line.endswith(session.unit):
            if line.startswith("Marked ") and "swap used" in line:
                return GUARD_SWAP
            if line.startswith("Memory pressure for "):
                return GUARD_PRESSURE
    killed = session.oom_kills > 0 or any(
        "oom-kill:" in line and f"/{session.unit}," in line for line in journal([*since, "-k"]).splitlines())
    if not killed:
        return CRASHED if journal([*since, f"COREDUMP_USER_UNIT={session.unit}"]).strip() else CLOSED
    if session.swap_total_mib and session.swap_mib >= session.swap_total_mib * SWAP_FULL:
        return KILLED_SWAP
    if session.ram_total_mib and session.gtt_mib >= session.ram_total_mib * GPU_SHARE:
        return KILLED_GPU
    return KILLED_RAM


def crash_report(session: Session, journal: Callable[[list[str]], str] = _journal) -> str:
    """What crashed in the session's unit, from systemd-coredump's entry: the process and its signal, as
    "steam, SIGSEGV". A program another one started runs in that one's unit (owner's board, 27-11-2026: Steam started
    from the suite crashed in the suite's unit). "" when the journal has no entry."""
    since = ["--since", f"@{int(session.start)}", f"COREDUMP_USER_UNIT={session.unit}"]
    match = DUMPED.search(journal(since))
    if not match:
        return ""
    signals = [v for v in journal([*since, "--output-fields=COREDUMP_SIGNAL_NAME"]).split() if v.startswith("SIG")]
    return ", ".join([match.group(1), *signals[:1]])


def crash_process(crash: str) -> str:
    return crash.split(",")[0].strip()


# --- The record ------------------------------------------------------------------------------------------------

def read_sessions(path: Path | None = None) -> list[Session]:
    """The recorded sessions, oldest first; a line that cannot be read is left out."""
    out = []
    try:
        lines = (path or sessions_path()).read_text(encoding="utf-8").splitlines()
    except OSError:
        return out
    for line in lines:
        try:
            out.append(Session(**json.loads(line)))
        except (ValueError, TypeError):
            continue
    return out


def write_session(session: Session, path: Path | None = None) -> None:
    path = path or sessions_path()
    before = read_sessions(path) + [session]
    games = {id(s) for s in [s for s in before if game_session(s)][-KEEP_GAMES:]}
    others = {id(s) for s in [s for s in before if not game_session(s)][-KEEP:]}
    kept = [s for s in before if id(s) in games or id(s) in others]     # in the order they ended
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text("".join(json.dumps(asdict(s)) + "\n" for s in kept), encoding="utf-8")
    tmp.replace(path)


def read_history(path: Path | None = None, since: float = 0.0) -> list[Point]:
    out = []
    try:
        lines = (path or history_path()).read_text(encoding="utf-8").splitlines()
    except OSError:
        return out
    for line in lines:
        try:
            point = Point(**json.loads(line))
        except (ValueError, TypeError):
            continue
        if point.t >= since:
            out.append(point)
    return out


def write_point(point: Point, path: Path | None = None) -> None:
    """Adds the point and keeps the last HISTORY_S."""
    path = path or history_path()
    kept = read_history(path, point.t - HISTORY_S) + [point]
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text("".join(json.dumps(asdict(p)) + "\n" for p in kept), encoding="utf-8")
    tmp.replace(path)


def read_stats(path: Path | None = None) -> dict[str, Stats]:
    try:
        data = json.loads((path or programs_path()).read_text(encoding="utf-8"))
        return {name: Stats(**value) for name, value in data.items()}
    except (OSError, ValueError, TypeError, AttributeError):
        return {}


def write_stats(stats: dict[str, Stats], path: Path | None = None) -> None:
    path = path or programs_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps({name: asdict(s) for name, s in stats.items()}), encoding="utf-8")
    tmp.replace(path)


def read_closes(path: Path | None = None) -> set[str]:
    """The programs marked to close for games, by name."""
    try:
        return {str(name) for name in json.loads((path or closes_path()).read_text(encoding="utf-8"))}
    except (OSError, ValueError, TypeError):
        return set()


def write_closes(names: set[str], path: Path | None = None) -> None:
    path = path or closes_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(sorted(names)), encoding="utf-8")


def _stop(unit: str) -> int:
    try:
        return subprocess.run(["systemctl", "--user", "--no-block", "stop", unit], capture_output=True,
                              timeout=30, check=False).returncode
    except (OSError, subprocess.SubprocessError):
        return 1


def _kill(unit: str) -> int:
    try:
        return subprocess.run(["systemctl", "--user", "kill", "--signal=SIGKILL", unit], capture_output=True,
                              timeout=30, check=False).returncode
    except (OSError, subprocess.SubprocessError):
        return 1


def _notify(summary: str, body: str, open_app: bool = False, profile: str = "") -> None:
    """A desktop notification through notify-send that stays until clicked; with *open_app*, a button that opens the
    window; with *profile*, a button that opens it on that profile's question. notify-send waits for the button, so
    it runs on its own, in a shell that starts the app."""
    from . import APP_NAME, ROOT
    args = ["notify-send", "--app-name", APP_NAME, "--icon", str(ROOT / "images" / f"{APP_ID}-128.png"),
            "--urgency", "critical", "--expire-time", "0", summary, body]
    if open_app or profile:
        action, extra = ("write=Write the profile…", ["--profile", profile]) if profile else (
            "open=Open Memory Manager", [])
        args += ["--action", action]
        command = (f'[ "$({shlex.join(args)})" = {action.split("=")[0]} ] && cd {shlex.quote(str(ROOT))} && '
                   f"exec {shlex.quote(sys.executable)} -m vram_manager {shlex.join(extra)}".rstrip())
        args = ["sh", "-c", command]
    try:
        subprocess.Popen(args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    except OSError:
        pass


def boot_id(proc_root: Path = Path("/proc")) -> str:
    return system._read(proc_root / "sys/kernel/random/boot_id") or ""


@dataclass
class Watcher:
    """One look every SAMPLE_S seconds (tick()); the open sessions are kept in OPEN, so a restart of the watcher
    goes on with them, and a new boot finds the ones the board left."""
    sys_root: Path = Path("/sys")
    proc_root: Path = Path("/proc")
    folder: Path | None = None
    steam_dir: Path | None = None
    record: Path | None = None
    open_file: Path | None = None
    journal: Callable[[list[str]], str] = _journal
    clock: Callable[[], float] = time.time
    open: dict[str, Session] = field(default_factory=dict)
    history: Path | None = None
    programs: Path | None = None
    closes: Path | None = None
    closes_log: Path | None = None
    stopper: Callable[[str], int] = _stop
    killer: Callable[[str], int] | None = None      # _kill, looked up at the start (tests replace it)
    notifier: Callable[..., None] | None = None     # _notify, the same
    choices: Path | None = None                     # the profiles the games want (profiles.py)
    board_reader: Callable[[], object] | None = None    # _board: the board's next boot, as a profile goes

    def __post_init__(self) -> None:
        self.record = self.record or sessions_path()
        self.open_file = self.open_file or open_path()
        self.history = self.history or history_path()
        self.programs = self.programs or programs_path()
        self.closes = self.closes or closes_path()
        self.closes_log = self.closes_log or closes_log_path()
        self.killer = self.killer or _kill
        self.notifier = self.notifier or _notify
        self.choices = self.choices or choices_path()
        self.board_reader = self.board_reader or _board
        self.offered: set[str] = set()          # the profiles a notification named this boot
        self.games: dict[str, str] = {}         # the units of games started outside Steam -> their manager's key
        self.looks: dict[str, int] = {}         # how often a unit was asked for such a game
        self.review_due = False                 # a game ended: main() reviews the journal again
        self.stats = read_stats(self.programs)
        self.point: Point | None = None
        self.first = True                       # the first look: a game that runs already closes nothing
        self.closed: set[str] = set()           # the units stopped for a game
        self.ended: set[str] = set()            # the games ended for a memory stall
        self.crashed: set[str] = set()          # the games whose crash was told already
        self.stall_since: float | None = None   # since when the memory pressure is at STALL_PERCENT or more
        self.crash_seen = self.clock()          # the journal is read for crashes from here on
        self.boot = boot_id(self.proc_root)
        self.cpu = cpu_times(self.proc_root)    # the CPU load is the busy share since the last look
        try:
            left = {k: Session(**v) for k, v in json.loads(self.open_file.read_text(encoding="utf-8")).items()}
        except (OSError, ValueError, TypeError):
            left = {}
        for unit, session in left.items():
            if session.boot_id == self.boot:
                self.open[unit] = session
                if session.game:
                    self.games[unit] = ""
            elif session.own_mib >= MIN_MIB or game_session(session):
                session.ended, session.end = RESTARTED, session.end or session.start
                write_session(session, self.record)
        self.save_open()

    def save_open(self) -> None:
        self.open_file.parent.mkdir(parents=True, exist_ok=True)
        self.open_file.write_text(json.dumps({k: asdict(v) for k, v in self.open.items()}), encoding="utf-8")

    def is_game(self, unit: str) -> bool:
        return is_game(unit) or unit in self.games

    def find_game(self, unit: str) -> tuple[str, str] | None:
        """Asks a unit that is no Steam game for an emulator manager's game, its first LOOKS looks."""
        if self.folder is None or is_game(unit) or unit in self.games or self.looks.get(unit, 0) >= LOOKS:
            return None
        self.looks[unit] = self.looks.get(unit, 0) + 1
        found = game_of(self.folder / unit, self.proc_root, self.steam_dir)
        if found:
            self.games[unit] = found[0]
        return found

    def tick(self) -> None:
        board = read_board(self.sys_root, self.proc_root)
        cpu, self.cpu = self.cpu, cpu_times(self.proc_root)
        board.cpu = cpu_load(cpu, self.cpu)
        programs = read_programs(self.folder)
        now = self.clock()
        started_game = started_unit = ""
        for unit, (mib, kills) in programs.items():
            session = self.open.get(unit)
            found = self.find_game(unit)
            if session is None:
                name = found[1] if found else program_name(unit, self.steam_dir)
                session = self.open[unit] = Session(unit, name, now, self.boot, game=bool(found))
                stats = self.stats.setdefault(session.program, Stats(session.program, self.never_closed(unit)))
                stats.runs += 1
                if self.is_game(unit) and not self.first:
                    started_game, started_unit = session.program, unit
            elif found:                             # the game showed after the unit: the session takes its name
                session.program, session.game = found[1], True
                self.stats.setdefault(session.program, Stats(session.program, True)).runs += 1
                if not self.first:
                    started_game, started_unit = session.program, unit
            stats = self.stats.setdefault(session.program, Stats(session.program, self.never_closed(unit)))
            stats.mib_seconds += mib * max(now - session.end, 0) if session.end else 0
            stats.seconds += max(now - session.end, 0) if session.end else 0
            stats.peak_mib, stats.last = max(stats.peak_mib, mib), now
            session.own_mib = max(session.own_mib, mib)
            session.oom_kills = kills
            session.ram_mib = max(session.ram_mib, board.ram_mib)
            session.gtt_mib = max(session.gtt_mib, board.gtt_mib)
            session.swap_mib = max(session.swap_mib, board.swap_mib)
            session.pressure = max(session.pressure, board.pressure)
            session.vram_mib, session.cpu = max(session.vram_mib, board.vram_mib), max(session.cpu, board.cpu)
            session.swap_total_mib, session.ram_total_mib = board.swap_total_mib, board.ram_total_mib
            session.end = now
        for unit in [u for u in self.open if u not in programs]:
            session = self.open.pop(unit)
            session.end = now
            session.ended = ending(session, self.journal)
            if session.ended == CLOSED and unit in self.closed:
                session.ended = CLOSED_FOR_GAME
            if unit in self.ended:
                session.ended = STALLED
            if session.ended == CRASHED and not session.crash:
                session.crash = crash_report(session, self.journal)
            if session.ended == CRASHED and unit not in self.crashed:
                self.tell_crash(session)            # missed while it ran
            self.closed.discard(unit)
            self.ended.discard(unit)
            self.crashed.discard(unit)
            self.looks.pop(unit, None)
            if session.ended in SHORT and session.program in self.stats:
                self.stats[session.program].killed += 1
            if session.own_mib >= MIN_MIB or session.ended != CLOSED or self.is_game(unit):
                write_session(session, self.record)
            if self.is_game(unit):
                self.review_due = True
            self.games.pop(unit, None)
        if started_game:
            self.close_for(started_game)
            self.offer_profile(started_unit, started_game)
        games = [u for u in self.open if self.is_game(u)]
        if games:
            self.watch_crashes(games, now)
        self.watch_stall(games, board, now)
        self.first = False
        self.add_point(board, now)
        self.save_open()

    def never_closed(self, unit: str) -> bool:
        return never_closed(unit) or unit in self.games

    def close_for(self, game: str) -> None:
        """Stops each running program marked to close for games, and says so in CLOSES_LOG."""
        marked = read_closes(self.closes)
        for unit, session in self.open.items():
            if session.program in marked and not self.never_closed(unit) and unit not in self.closed:
                code = self.stopper(unit)
                said = "Closed" if code == 0 else f"Could not close (exit code {code})"
                if code == 0:
                    self.closed.add(unit)
                stamp = time.strftime("%d-%m-%Y %H:%M:%S", time.localtime(self.clock()))
                self.closes_log.parent.mkdir(parents=True, exist_ok=True)
                with self.closes_log.open("a", encoding="utf-8") as log:
                    log.write(f"{stamp} {said} {session.program} for {game}.\n")

    def offer_profile(self, unit: str, game: str) -> None:
        """A game that wants a profile the board lacks: a notification, once a boot for that profile, with a button
        that opens the window on its question (profiles.py). Nothing is written here."""
        from . import profiles
        number = re.fullmatch(r"steam-app(\d+)", desktop_id(unit))
        choices = profiles.read_choices(self.choices)
        key = profiles.wanted(game, int(number.group(1)) if number else None, self.steam_dir, choices)
        if not key and self.games.get(unit):        # started outside Steam: its manager's choice
            key = choices.managers.get(self.games[unit], "")
        if not key or key in self.offered:
            return
        missing = profiles.lacks(key, self.board_reader())
        if not missing:
            return
        self.offered.add(key)
        name = profiles.PROFILES[key][0]
        listed = missing[0] if len(missing) == 1 else f"{', '.join(missing[:-1])} and {missing[-1]}"
        later = any(step != "the suite's memory guard" for step in missing)
        self.notifier(f"{game} wants the {name}", f"Memory Manager can write {listed}."
                      + (" A restart then puts it to use." if later else ""), profile=key)

    def offer_change(self, learn_file: Path | None = None, review_file: Path | None = None) -> None:
        """The change the records point to, in a notification with a button that opens the window, once for each
        change (owner, 12-12-2026: the service prepares the change and asks once). Nothing is written here but the
        change it named: the window's step 4 asks and writes."""
        from . import learn, review
        state = learn.read_state(learn_file)
        memory = system.read_memory(self.sys_root, self.proc_root)
        compressor = next((z.algorithm for z in system.read_usage(self.sys_root, self.proc_root).zram
                           if z.algorithm), "zstd")
        change = learn.pending(state, read_sessions(self.record),
                               review.written_events(review.read_written(review_file)), memory.ram_mib or 0,
                               compressor, memory.swappiness, memory.boot_id)
        if change is None or learn.change_key(change) == state.told:
            return
        state.told = learn.change_key(change)
        learn.write_state(state, learn_file)
        self.notifier("Memory Manager has a change to try",
                      f"{change.reason} The change is {change.label}. The window asks once before it writes it.",
                      open_app=True)

    def watch_crashes(self, games: list[str], now: float) -> None:
        """A crash of a running game, told at once: systemd-coredump's first line names the process, the game's
        cgroup holds it while the dump is written."""
        text = self.journal(["-b", "--since", f"@{int(self.crash_seen)}", "-t", "systemd-coredump"])
        self.crash_seen = now - SAMPLE_S                  # a line logged during this look is read again next time
        for match in CRASH.finditer(text):
            pid, name, sig = match.groups()
            for unit in games:
                if unit not in self.crashed and self.holds(unit, pid):
                    self.open[unit].crash = ", ".join([name, *([f"SIG{sig}"] if sig else [])])
                    self.tell_crash(self.open[unit])

    def holds(self, unit: str, pid: str) -> bool:
        if self.folder is None:
            return False
        try:
            return any(pid in procs.read_text().split() for procs in (self.folder / unit).rglob("cgroup.procs"))
        except OSError:
            return False

    def tell_crash(self, session: Session) -> None:
        self.crashed.add(session.unit)
        short = session.pressure >= STALL_PERCENT or (
            session.swap_total_mib and session.swap_mib >= session.swap_total_mib * SWAP_FULL)
        figures = (f"The board waited for memory {session.pressure:.0f}% of the time at most, and the swap held "
                   f"{system.mib_text(session.swap_mib)} of {system.mib_text(session.swap_total_mib)}.")
        game = game_session(session)
        process = crash_process(session.crash)
        other = bool(process) and not game and process.casefold() != session.program.casefold()
        said = f"{process} ended on {session.crash.split(', ')[1]}." if ", " in session.crash else ""
        self.notifier(f"{process if other else session.program} crashed",
                      " ".join(filter(None, [
                          said,
                          f"It ran under {session.program}, which started it." if other else "",
                          "The crash report takes a moment, then the game closes." if game else "",
                          figures,
                          "Memory was short, so watch the learning steps." if short else
                          "Memory was not short, so no memory setting points to a change."])))

    def watch_stall(self, games: list[str], board: Board, now: float) -> None:
        """The board stalls for memory while a game runs: after STALL_S seconds, the game is ended and told."""
        if not games or board.pressure < STALL_PERCENT:
            self.stall_since = None
            return
        if self.stall_since is None:
            self.stall_since = now
            return
        if now - self.stall_since < STALL_S:
            return
        self.stall_since = None
        for unit in games:
            if unit in self.ended:
                continue
            session = self.open[unit]
            code = self.killer(unit)
            if code != 0:
                continue
            self.ended.add(unit)
            self.notifier(f"{session.program} was ended",
                          f"The board waited for memory {board.pressure:.0f}% of the time for {STALL_S} s, and froze. "
                          "Memory Manager ended the game to free the board. Its learning steps have a change to try.",
                          open_app=True)

    def add_point(self, board: Board, now: float) -> None:
        """The minute's peaks; a finished minute goes to HISTORY, and the statistics with it."""
        if self.point is not None and now - self.point.t >= POINT_S:
            write_point(self.point, self.history)
            write_stats(self.stats, self.programs)
            self.point = None
        if self.point is None:
            self.point = Point(now)
        p = self.point
        p.ram_mib, p.gtt_mib = max(p.ram_mib, board.ram_mib), max(p.gtt_mib, board.gtt_mib)
        p.swap_mib, p.pressure = max(p.swap_mib, board.swap_mib), max(p.pressure, board.pressure)
        p.vram_mib, p.cpu = max(p.vram_mib, board.vram_mib), max(p.cpu, board.cpu)

    def stop(self) -> None:
        """The watcher stops (log out, shut down): the open sessions are written as still running then."""
        for unit, session in self.open.items():
            if session.own_mib >= MIN_MIB or self.is_game(unit):
                session.ended = SESSION_ENDED
                write_session(session, self.record)
        self.open.clear()
        self.save_open()
        if self.point is not None:
            write_point(self.point, self.history)
        write_stats(self.stats, self.programs)


# --- What the learning steps write (learn.py) ----------------------------------------------------------------

def gtt_pages(ram_mib: int) -> int:
    """The Smooth profile's GTT limit: the RAM less SPARE_MIB, in 4 KiB pages."""
    return max(ram_mib - SPARE_MIB, 1024) * 256


def bigger_zram(setup: swap.Setup) -> str:
    """The next zram size up from the layout written; "" when there is none (twice the RAM, or zswap)."""
    sizes = [size for _label, size, _factor in swap.ZRAM_SIZES]
    if setup.layout == swap.BAZZITE:
        return "ram"                                # Bazzite's own is half the RAM
    if setup.layout == swap.ZRAM and setup.zram_size in sizes[:-1]:
        return sizes[sizes.index(setup.zram_size) + 1]
    return ""


# --- The service -----------------------------------------------------------------------------------------------

def _pending_mb() -> int:
    """The split the window wrote to vram.txt for the next boot, from its settings file; 0 for none. Read as text: the
    watcher needs no Qt."""
    import configparser
    from ps5_core.platform import config_home
    from . import INFO
    parser = configparser.ConfigParser(interpolation=None)
    try:
        parser.read(config_home() / INFO.org / f"{INFO.settings_name}.ini", encoding="utf-8")
        return parser.getint("General", "pending_mb", fallback=0)
    except (configparser.Error, ValueError, OSError):
        return 0


def _board():
    from . import profiles
    return profiles.read_board(_pending_mb())


def start_review(before: subprocess.Popen | None = None) -> subprocess.Popen | None:
    """Starts the memory review on its own (review.py --write), so a look never waits for the journal; None when
    the one before still runs, or it cannot start."""
    from . import ROOT
    if before is not None and before.poll() is None:
        return None
    try:
        return subprocess.Popen([sys.executable, "-m", "vram_manager.review", "--write"], cwd=ROOT,
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except OSError:
        return None


def main() -> int:
    from ps5_core import steam
    from . import review
    watcher = Watcher(folder=app_slice(), steam_dir=steam.find_steam())
    running = True
    reviewed, reviewing = 0.0, None             # the memory review: at the start, then every REVIEW_S

    def stop(_signum, _frame) -> None:
        nonlocal running
        running = False
    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    while running:
        if reviewing is not None and reviewing.poll() is not None:
            reviewing = None                    # the review is written: the change it points to, if any
            watcher.offer_change()
        if time.time() - reviewed >= review.REVIEW_S or (watcher.review_due and reviewing is None):
            reviewed, reviewing, watcher.review_due = time.time(), start_review(reviewing) or reviewing, False
        try:
            watcher.tick()
        except OSError as error:                # a look that fails: the next one tries again
            print(f"watch: {error}", file=sys.stderr)
        time.sleep(SAMPLE_S)
    watcher.stop()
    return 0


if __name__ == "__main__":
    os.nice(5)                                  # a look every two seconds never competes with a game
    sys.exit(main())
