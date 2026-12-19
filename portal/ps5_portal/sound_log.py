# SPDX-License-Identifier: GPL-3.0-or-later
"""What the portal's sounds did at each start (owner, 16-12-2026: now and then a start has no intro sound and no
welcome, at random): state/sound.log, the last KEPT starts. A silent start can then be laid beside a good one.

A start begins with a line "=== " and its time. The lines under it say, in seconds since then, what the portal asked of
each sound, what Qt said of it, and what the system's audio looked like at that moment: PipeWire's output and the
portal's own streams (pactl), the kernel's playback devices and the TV on HDMI (/proc/asound), and the screen
(/sys/class/drm). look() reads those on a thread of its own, so the window never waits for them. The log only reads: it
changes no sound and no setting. A failure to write or read it never gets in the way.

The portal's streams are found by its process ID; nothing is read of other programs. The user's folders are masked."""

from __future__ import annotations

import json
import os
import subprocess
import threading
import time
from collections.abc import Callable
from datetime import datetime
from pathlib import Path

from ps5_core.platform import private

KEPT = 50                       # starts in the file
START = "=== "                  # a start's first line
ASOUND, DRM = Path("/proc/asound"), Path("/sys/class/drm")
MOVE_S = 0.2                    # between the two readings that tell whether a playback device moves
SERVICES = ("pipewire", "pipewire-pulse", "wireplumber")


def _run(*args: str) -> str:
    return subprocess.run(args, capture_output=True, text=True, timeout=5, check=False).stdout


def _volume(entry: dict) -> str:
    levels = [channel.get("value_percent", "?") for channel in entry.get("volume", {}).values()]
    return ("muted " if entry.get("mute") else "") + "volume " + "/".join(levels)


def pipewire_lines(run: Callable[..., str] = _run, pid: int | None = None) -> list[str]:
    """The outputs, the default one marked, and the portal's own streams on them."""
    default = run("pactl", "get-default-sink").strip()
    lines = [f"output {sink['name']}{' (default)' if sink['name'] == default else ''}: {sink['state']}, "
             f"{_volume(sink)}" for sink in json.loads(run("pactl", "-f", "json", "list", "sinks") or "[]")]
    pid = str(os.getpid() if pid is None else pid)      # PipeWire has it on a stream's client, not on the stream
    own = {str(client["index"]) for client in json.loads(run("pactl", "-f", "json", "list", "clients") or "[]")
           if client.get("properties", {}).get("application.process.id") == pid}
    for stream in json.loads(run("pactl", "-f", "json", "list", "sink-inputs") or "[]"):
        if str(stream.get("client")) in own:
            lines.append(f"stream {stream['index']} on output {stream['sink']}: "
                         f"{'paused' if stream.get('corked') else 'running'}, {_volume(stream)}, "
                         f"{stream.get('sample_specification', '')}")
    return lines or ["PipeWire names no output"]


def _fields(path: Path) -> dict[str, str]:
    """A file of /proc/asound: "name : value" or "name<tab>value" lines, or one word."""
    fields = {}
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        name, _, value = line.replace("\t", ":", 1).partition(":")
        fields[name.strip()] = value.strip(" :\t")
    return fields


def kernel_lines(asound: Path = ASOUND, drm: Path = DRM, pause: Callable[[float], None] = time.sleep) -> list[str]:
    """The playback devices in use and whether their position moves, the TVs the sound cards see, and the screens
    that are connected."""
    lines = []
    devices = sorted(asound.glob("card*/pcm*p/sub*/status"))
    before = {path: _fields(path) for path in devices}
    if any("state" in fields for fields in before.values()):
        pause(MOVE_S)
    for path, fields in before.items():
        if "state" in fields:
            after = _fields(path)
            moves = "moves" if after.get("hw_ptr") != fields.get("hw_ptr") else "stands still"
            lines.append(f"device {path.relative_to(asound).parent}: {after.get('state', 'closed')}, {moves}")
    if not any("state" in fields for fields in before.values()):
        lines.append(f"device: none of the {len(devices)} is open")
    for path in sorted(asound.glob("card*/eld*")):
        fields = _fields(path)
        if fields.get("monitor_present") == "1":
            lines.append(f"TV at {path.relative_to(asound)}: {fields.get('monitor_name', '?')}, sound information "
                         f"{'valid' if fields.get('eld_valid') == '1' else 'NOT valid'}")
    if not any(line.startswith("TV at") for line in lines):
        lines.append("TV: no sound card sees one")
    for path in sorted(drm.glob("card*-*/status")):
        if path.read_text(encoding="utf-8").strip() == "connected":
            state = [(path.parent / name).read_text(encoding="utf-8").strip() for name in ("enabled", "dpms")]
            lines.append(f"screen {path.parent.name}: {state[0]}, power {state[1]}")
    return lines


def service_lines(since: float, run: Callable[..., str] = _run) -> list[str]:
    """What PipeWire, WirePlumber and the kernel's sound and screen drivers wrote to the journal from *since* on."""
    when = f"--since=@{int(since)}"
    units = [f"--user-unit={name}" for name in SERVICES]
    text = run("journalctl", "--user", "-q", "-o", "cat", "-n", "20", when, *units).splitlines()
    kernel = [line for line in run("journalctl", "-k", "-q", "-o", "cat", "-n", "200", when).splitlines()
              if any(word in line.lower() for word in ("hdmi", "snd", "audio", "drm", "amdgpu"))]
    return [f"journal: {line}" for line in text + kernel[-20:]]


class SoundLog:
    def __init__(self, path: Path, clock: Callable[[], float] = time.monotonic):
        self.path = path
        self.clock = clock
        self.started = clock()
        self.since = time.time()
        self.lock = threading.Lock()

    def begin(self, facts: str) -> None:
        """A new start, with *facts* about it; the oldest ones beyond KEPT go."""
        self.started, self.since = self.clock(), time.time()
        try:
            text = self.path.read_text(encoding="utf-8", errors="replace") if self.path.is_file() else ""
            starts = [START + part for part in ("\n" + text).split("\n" + START)[1:]]
            starts = [start.rstrip("\n") + "\n" for start in starts[-(KEPT - 1):]]
            starts.append(f"{START}{datetime.now():%d-%m-%Y %H:%M:%S} {private(facts)}\n")
            self.path.parent.mkdir(parents=True, exist_ok=True)
            fresh = self.path.with_name(self.path.name + ".new")
            fresh.write_text("\n".join(starts), encoding="utf-8")
            fresh.replace(self.path)
        except OSError:
            pass

    def note(self, *lines: str, at: float | None = None) -> None:
        """*lines* with the seconds since the start: now, or at the clock's *at*."""
        seconds = (self.clock() if at is None else at) - self.started
        try:
            with self.lock, self.path.open("a", encoding="utf-8") as out:
                out.writelines(f"{seconds:8.3f} {private(line)}\n" for line in lines)
        except OSError:
            pass

    def look(self, when: str, journal: bool = False) -> threading.Thread:
        """The system's audio now, read on a thread of its own; *when* says at which moment."""
        thread = threading.Thread(target=self._look, args=(when, self.clock(), journal), daemon=True)
        thread.start()
        return thread

    def _look(self, when: str, at: float, journal: bool) -> None:
        readers = [pipewire_lines, kernel_lines] + ([lambda: service_lines(self.since - 10)] if journal else [])
        lines = []
        for reader in readers:
            try:
                lines += reader()
            except Exception as exc:  # noqa: BLE001  (what cannot be read is said, and never gets in the way)
                lines.append(f"not read: {type(exc).__name__}: {exc}")
        self.note(*(f"[{when}] {line}" for line in lines), at=at)


def facts(version: str, sound: bool, music: bool, steam: bool) -> str:
    """The first line's facts: the versions, the switches, and how long the system and PipeWire run."""
    from PyQt6.QtCore import qVersion
    parts = [f"portal {version}", f"Qt {qVersion()}", f"Sound {'on' if sound else 'off'}",
             f"Music {'on' if music else 'off'}", f"started by Steam {'yes' if steam else 'no'}"]
    try:
        up = float(Path("/proc/uptime").read_text(encoding="utf-8").split()[0])
        parts.append(f"system up {up:.0f} s")
        socket = Path(os.environ.get("XDG_RUNTIME_DIR") or f"/run/user/{os.getuid()}") / "pipewire-0"
        parts.append(f"PipeWire up {time.time() - socket.stat().st_mtime:.0f} s")
    except (OSError, ValueError, IndexError):
        pass
    return ", ".join(parts)
