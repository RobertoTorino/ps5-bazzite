# SPDX-License-Identifier: GPL-3.0-or-later
"""Starting a GOG game with umu-run, without Steam or Heroic open (owner, 19-12-2026: the lowest load on the system).
gog() reads the GOG games Heroic installed from Heroic's own files. A game of Heroic's keeps its prefix, its Proton, its
launch arguments and its variables, so it runs on the same saves and settings as from Heroic. Nothing of Heroic's is
changed. Epic games are left out: Heroic signs them in at every start. start() runs a game in a scope of its own
(processes.start), through umu_run.sh, which writes the app's emulator log. PS5 Game Loader uses it."""

from __future__ import annotations

import json
import shlex
import shutil
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

from . import processes
from .applog import EMULATOR_LOG
from .platform import data_home

HEROIC = (".var/app/com.heroicgameslauncher.hgl/config/heroic", ".config/heroic")      # the Flatpak's, the package's
STEAM_TOOLS = ".local/share/Steam/compatibilitytools.d"
NO_ID = "umu-default"                   # umu-run's own name for a game it has no fixes for
WRAPPER = Path(__file__).resolve().parent / "umu_run.sh"        # writes the log and starts umu-run


@dataclass
class Game:
    key: str
    title: str
    source: str                         # "GOG" or "Added"
    program: Path | None
    prefix: Path | None
    arguments: list[str] = field(default_factory=list)
    folder: Path | None = None          # where it starts; its program's folder when not given
    proton: Path | None = None          # None: umu-run downloads a Proton of its own
    variables: dict[str, str] = field(default_factory=dict)
    umu_id: str = NO_ID
    icon: Path | None = None

    @property
    def problem(self) -> str:
        """Why it cannot start, as the list says it; "" when it can."""
        if self.program is None or not self.program.is_file():
            return "Its program is not there"
        if self.prefix is None:
            return "Start it once in Heroic first"
        return ""


def _json(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8", errors="replace"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def _dicts(value: object) -> list[dict]:
    return [entry for entry in value if isinstance(entry, dict)] if isinstance(value, list) else []


def words(text: object) -> list[str]:
    """A line of arguments as a list. Quotes keep words together; a backslash is a Windows path's, not an escape."""
    if not isinstance(text, str):
        return []
    lexer = shlex.shlex(text, posix=True)
    lexer.whitespace_split, lexer.escape, lexer.commenters = True, "", ""
    try:
        return list(lexer)
    except ValueError:                  # a quote without its end
        return text.split()


def find_file(folder: Path, windows_path: str) -> Path | None:
    """A Windows path under *folder*, in any case: Windows does not tell Bin from bin, Linux does."""
    place = folder
    for part in windows_path.replace("\\", "/").split("/"):
        if part in ("", "."):
            continue
        if not (place / part).exists():
            try:
                part = next(entry.name for entry in place.iterdir() if entry.name.lower() == part.lower())
            except (OSError, StopIteration):
                return None
        place = place / part
    return place


def _task(folder: Path, number: str) -> dict:
    """GOG's own line for the game's program: the game itself before a launcher, then the main one."""
    tasks = [task for task in _dicts(_json(folder / f"goggame-{number}.info").get("playTasks"))
             if task.get("type") == "FileTask" and str(task.get("path", "")).lower().endswith(".exe")]
    tasks.sort(key=lambda task: (task.get("category") != "game", not task.get("isPrimary")))
    return tasks[0] if tasks else {}


def protons(home: Path) -> list[Path]:
    """The Protons of Heroic and Steam's compatibility tools, the newest first."""
    places = [*(home / folder / "tools/proton" for folder in HEROIC), home / STEAM_TOOLS]
    found = [path.parent for place in places for path in place.glob("*/proton")]
    return sorted(found, key=lambda path: (path / "proton").stat().st_mtime, reverse=True)


def gog(home: Path) -> list[Game]:
    """The GOG games for Windows that Heroic installed, as Heroic starts them."""
    games: dict[str, Game] = {}
    newest = next(iter(protons(home)), None)
    for place in HEROIC:
        heroic = home / place
        titles = {game.get("app_name"): game.get("title")
                  for game in _dicts(_json(heroic / "store_cache/gog_library.json").get("games"))}
        umu_ids = _json(heroic / "store_cache/umu.json")
        for entry in _dicts(_json(heroic / "gog_store/installed.json").get("installed")):
            number, where = entry.get("appName"), entry.get("install_path")
            if not number or not where or entry.get("is_dlc") or entry.get("platform") != "windows":
                continue
            folder = Path(where)
            task = _task(folder, number)
            settings = _json(heroic / "GamesConfig" / f"{number}.json").get(number)
            settings = settings if isinstance(settings, dict) else {}
            prefix = settings.get("winePrefix")
            wine = settings.get("wineVersion") if isinstance(settings.get("wineVersion"), dict) else {}
            proton = Path(str(wine.get("bin", ""))).parent
            umu_id = umu_ids.get(f"gog_{number}")
            icon = folder / f"goggame-{number}.ico"
            games.setdefault(number, Game(
                key=f"gog:{number}", title=titles.get(number) or folder.name, source="GOG",
                program=find_file(folder, task["path"]) if task else None,
                prefix=Path(prefix) if isinstance(prefix, str) and prefix else None,
                arguments=words(task.get("arguments")) + words(settings.get("launcherArgs")),
                folder=find_file(folder, task["workingDir"]) if task.get("workingDir") else None,
                proton=proton if wine.get("type") == "proton" and (proton / "proton").is_file() else newest,
                variables={str(option["key"]): str(option.get("value", ""))
                           for option in _dicts(settings.get("enviromentOptions")) if option.get("key")},
                umu_id=umu_id if isinstance(umu_id, str) and umu_id else NO_ID,
                icon=icon if icon.is_file() else None))
    return list(games.values())


def available() -> bool:
    return shutil.which("umu-run") is not None


def log_file(app_id: str) -> Path:
    return data_home() / app_id / EMULATOR_LOG


def command(game: Game, app_id: str) -> list[str]:
    """The game's command. Its own variables come first, so none of them can replace the app's."""
    variables = {**game.variables, "WINEPREFIX": str(game.prefix), "GAMEID": game.umu_id,
                 "EMULATOR_LOG": str(log_file(app_id))}
    if game.source == "GOG":
        variables["STORE"] = "gog"
    if game.proton:
        variables["PROTONPATH"] = str(game.proton)
    return ["env", "-C", str(game.folder or game.program.parent), *(f"{name}={value}" for name, value in variables.items()),
            "bash", str(WRAPPER), game.title, str(game.program), *game.arguments]


def start(game: Game, app_id: str, starter: Callable[[list[str]], None] = processes.start) -> None:
    game.prefix.mkdir(parents=True, exist_ok=True)
    log_file(app_id).parent.mkdir(parents=True, exist_ok=True)
    starter(command(game, app_id))
