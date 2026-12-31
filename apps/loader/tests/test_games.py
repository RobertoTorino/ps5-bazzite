# SPDX-License-Identifier: GPL-3.0-or-later
"""The games are found with what Heroic starts them with."""

from __future__ import annotations

import pytest
import samples

from ps5_core import umu
from game_loader import games


@pytest.mark.parametrize("place", umu.HEROIC)
def test_a_gog_game_runs_as_heroic_set_it(tmp_path, place):
    folder = samples.heroic(tmp_path, place)
    game, = games.find(tmp_path, [])
    assert (game.title, game.source, game.problem) == ("Cyberpunk 2077", "GOG", "")
    assert game.program == folder / "bin/x64/Cyberpunk2077.exe"     # the game, not its launcher, in Linux's own case
    assert game.arguments == ["--launcher-skip"] and game.variables == {"MANGOHUD": "1"}
    assert game.prefix == tmp_path / "Games/Heroic/Prefixes/Cyberpunk 2077"
    assert game.proton.name == "Proton-CachyOS-latest" and game.umu_id == "umu-1091500"


def test_a_game_heroic_never_started_has_no_prefix(tmp_path):
    samples.heroic(tmp_path, settings=False)
    assert games.find(tmp_path, [])[0].problem == "Start it once in Heroic first"


def test_a_game_whose_files_are_gone_says_so(tmp_path):
    (samples.heroic(tmp_path) / "bin/x64/Cyberpunk2077.exe").unlink()
    assert games.find(tmp_path, [])[0].problem == "Its program is not there"


def test_dlc_and_linux_games_are_left_out(tmp_path):
    samples.heroic(tmp_path)
    samples.put(tmp_path / umu.HEROIC[0] / "gog_store/installed.json", {"installed": [
        {"platform": "linux", "install_path": "/x", "appName": "1"},
        {"platform": "windows", "install_path": "/x", "appName": "2", "is_dlc": True}]})
    assert games.find(tmp_path, []) == []


def test_files_that_cannot_be_read_give_no_games(tmp_path):
    samples.put(tmp_path / umu.HEROIC[0] / "gog_store/installed.json", "{ half")
    assert games.find(tmp_path, []) == []


def test_an_added_game_gets_a_prefix_of_its_own_and_the_newest_proton(tmp_path):
    samples.heroic(tmp_path)
    program = samples.put(tmp_path / "Old/game.exe")
    game = games.added(tmp_path, [{"title": "Old: The Game", "program": str(program)}])[0]
    assert game.prefix == tmp_path / games.PREFIXES / "Old The Game" and game.problem == ""
    assert game.proton.name == "Proton-CachyOS-latest" and game.umu_id == umu.NO_ID


def test_without_a_proton_umu_run_brings_its_own(tmp_path):
    assert games.added(tmp_path, [{"title": "A", "program": "/a.exe"}])[0].proton is None


@pytest.mark.parametrize(("text", "expected"), [
    ('-a "two words"', ["-a", "two words"]), (r"-path C:\Games\x", ["-path", r"C:\Games\x"]),
    ('-a "open', ["-a", '"open']), (None, []), ("", [])])
def test_arguments_are_split_as_windows_paths(text, expected):
    assert umu.words(text) == expected
