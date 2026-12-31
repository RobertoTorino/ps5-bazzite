# SPDX-License-Identifier: GPL-3.0-or-later
"""The line under the title and the batteries of what is connected. Both are plain reads of core's sensors, /proc and
UPower: no program is started for them."""

from __future__ import annotations

import datetime
import re
from dataclasses import dataclass
from pathlib import Path

from ..sensors import Sensors

WEEKDAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
GB = 1024 ** 3
UPOWER = "org.freedesktop.UPower"
LINE_POWER, CHARGING = 1, 1             # UPower's Type of a power line, and its State while a battery charges
ANSWER_MS = 300                         # UPower answers at once or not at all: the window never waits for it


def free(meminfo: Path = Path("/proc/meminfo")) -> int | None:
    """The memory programs can still take, in MB."""
    try:
        found = re.search(r"^MemAvailable:\s*(\d+)", meminfo.read_text(), re.M)
    except OSError:
        return None
    return int(found[1]) // 1024 if found else None


def clock(now: datetime.datetime | None = None) -> str:
    """As the portal's: "Saturday 12/19/26 | 02:07 PM CET"."""
    now = now or datetime.datetime.now().astimezone()
    half = "AM" if now.hour < 12 else "PM"
    return f"{WEEKDAYS[now.weekday()]} {now.month}/{now.day}/{now:%y} | {now:%I:%M} {half} {now.tzname() or ''}".strip()


def _part(name: str, load: float | None, temperature: float | None) -> str:
    values = [f"{load:.0f}%" if load is not None else "", f"{temperature:.0f}°C" if temperature is not None else ""]
    return " ".join([name, *filter(None, values)]) if any(values) else ""


def line(sensors: Sensors) -> str:
    """What the board does now. What it does not report is left out."""
    vram, available = sensors.vram(), free()
    parts = (_part("CPU", sensors.cpu_load(), sensors.cpu_temp()), _part("GPU", sensors.gpu_load(), sensors.gpu_temp()),
             f"VRAM {vram[0] / GB:.1f} of {vram[1] / GB:.1f} GB" if vram else "",
             f"RAM {available / 1024:.1f} GB free" if available is not None else "", clock())
    return " | ".join(part for part in parts if part)


@dataclass(frozen=True)
class Battery:
    model: str
    percent: int
    charging: bool


def battery(properties: dict) -> Battery | None:
    """A connected device's battery from UPower's properties; None for the board's own supply or one without a level."""
    if (properties.get("PowerSupply") or properties.get("Type") == LINE_POWER or not properties.get("IsPresent", True)
            or not isinstance(properties.get("Percentage"), (int, float))):
        return None
    return Battery(str(properties.get("Model", "")).strip() or "Device", max(0, min(100, round(properties["Percentage"]))),
                   properties.get("State") == CHARGING)


def _call(path: str, interface: str, method: str, *arguments: str) -> list:
    from PyQt6.QtDBus import QDBus, QDBusConnection, QDBusMessage
    message = QDBusMessage.createMethodCall(UPOWER, path, interface, method)
    message.setArguments(list(arguments))
    reply = QDBusConnection.systemBus().call(message, QDBus.CallMode.Block, ANSWER_MS)
    return reply.arguments() if reply.type() == QDBusMessage.MessageType.ReplyMessage else []


def batteries(call=_call) -> list[Battery]:
    found = []
    for paths in call("/org/freedesktop/UPower", UPOWER, "EnumerateDevices")[:1]:
        for path in paths or []:
            name = path.path() if hasattr(path, "path") else str(path)
            for properties in call(name, "org.freedesktop.DBus.Properties", "GetAll", f"{UPOWER}.Device")[:1]:
                if one := battery(properties):
                    found.append(one)
    return found
