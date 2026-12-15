# SPDX-License-Identifier: GPL-3.0-or-later
"""Projects (owner, 15-12-2026): a remix saved so it can be opened and changed again. Each project is a folder in
~/Music/Nexus Remix Studio/ with project.json (the background, the mix, the silence level and where the voice came
from: a file, or a text with its voice and speed) and voice.wav (the voice as it was, silence removed or not), so a
project opens after its voice file moved or another text was spoken. Many projects sit side by side."""

from __future__ import annotations

import json
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path

import numpy as np
from PyQt6.QtCore import QStandardPaths

from . import audio
from .audio import AudioError

FOLDER = "Nexus Remix Studio"           # in the Music folder
FILE = "project.json"
VOICE = "voice.wav"
FORMAT = 1                              # project.json's own version
NO_NAME = "Give the project a name."
BAD_NAME = "A project's name cannot start with a dot or hold / or \\."


@dataclass
class Voice:
    """Where the voice came from: "file" (its *path*), "text" (*text* spoken by *speaker* at *speed*) or "" (no
    voice); *cut* when Remove silence took something off."""
    kind: str = ""
    path: str = ""
    text: str = ""
    speaker: str = ""
    speed: float = 0.0
    cut: bool = False


@dataclass
class Project:
    pad: dict[str, object] = field(default_factory=dict)
    mix: dict[str, object] = field(default_factory=dict)
    silence: str = ""
    voice: Voice = field(default_factory=Voice)
    saved: str = ""                     # when, as DD-MM-YYYY HH:MM


def projects_folder() -> Path:
    music = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.MusicLocation)
    return (Path(music) if music else Path.home() / "Music") / FOLDER


def check_name(name: str) -> str:
    """The name as it is used, or ValueError saying what is wrong with it."""
    name = name.strip()
    if not name:
        raise ValueError(NO_NAME)
    if name.startswith(".") or "/" in name or "\\" in name:
        raise ValueError(BAD_NAME)
    return name


def names(folder: Path) -> list[tuple[str, str]]:
    """The projects in *folder*: (name, when it was saved), the last saved first."""
    found = []
    try:
        places = [p for p in folder.iterdir() if (p / FILE).is_file()]
    except OSError:
        return []
    for place in places:
        try:
            saved = str(json.loads((place / FILE).read_text(encoding="utf-8")).get("saved", ""))
        except (OSError, ValueError, AttributeError):
            saved = ""
        found.append((place.name, saved, (place / FILE).stat().st_mtime))
    return [(name, saved) for name, saved, _when in sorted(found, key=lambda item: -item[2])]


def save(folder: Path, name: str, project: Project, voice: np.ndarray | None) -> Path:
    """*project* and its *voice* as the project *name* in *folder*; its own folder. AudioError or OSError when it
    cannot be written."""
    place = folder / check_name(name)
    place.mkdir(parents=True, exist_ok=True)
    if voice is not None:
        audio.save(place / VOICE, voice)
    else:
        (place / VOICE).unlink(missing_ok=True)
    project.saved = time.strftime("%d-%m-%Y %H:%M")
    data = {"format": FORMAT, **asdict(project)}
    part = place / (FILE + ".part")
    part.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    part.replace(place / FILE)
    return place


def load(folder: Path, name: str) -> tuple[Project, np.ndarray | None]:
    """The project *name* in *folder*, and its voice (None without one). AudioError when it cannot be read."""
    place = folder / name
    try:
        data = json.loads((place / FILE).read_text(encoding="utf-8"))
        known = {key: data[key] for key in ("pad", "mix", "silence", "saved") if key in data}
        voice = Voice(**{key: value for key, value in dict(data.get("voice") or {}).items()
                         if key in Voice.__dataclass_fields__})
        project = Project(**known, voice=voice)
    except (OSError, ValueError, TypeError, AttributeError) as error:
        raise AudioError(f"The project {name} could not be read.") from error
    sound = audio.load(place / VOICE) if voice.kind and (place / VOICE).is_file() else None
    if voice.kind and sound is None:
        project.voice = Voice()
    return project, sound


__all__ = ["BAD_NAME", "FILE", "FOLDER", "NO_NAME", "VOICE", "Project", "Voice", "check_name", "load", "names",
           "projects_folder", "save"]
