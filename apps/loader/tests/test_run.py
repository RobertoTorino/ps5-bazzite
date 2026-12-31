# SPDX-License-Identifier: GPL-3.0-or-later
"""The command umu-run gets, and which processes are a game's."""

from __future__ import annotations

import os
import subprocess

import samples

from ps5_core import umu
from game_loader import games, run


def test_the_command_starts_the_game_in_its_folder(tmp_path):
    folder = samples.heroic(tmp_path)
    game, = games.find(tmp_path, [])
    command = run.command(game)
    assert command[:3] == ["env", "-C", str(folder / "bin/x64")]
    assert "MANGOHUD=1" in umu.command(game, "x") and "MANGOHUD=1" not in command
    assert {"MANGOHUD=0", "GAMEID=umu-1091500", "STORE=gog", f"WINEPREFIX={game.prefix}",
            f"PROTONPATH={game.proton}"} <= set(command)
    assert command[-4:] == [str(umu.WRAPPER), "Cyberpunk 2077", str(game.program), "--launcher-skip"]


def test_a_start_makes_the_prefix_folder(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "data"))
    game = games.added(tmp_path, [{"title": "A", "program": str(samples.put(tmp_path / "a.exe"))}])[0]
    started = []
    run.start(game, 7, started.append)
    command, = started
    assert game.prefix.is_dir() and command[-len(run.command(game)):] == run.command(game)
    assert command[4:8] == ["-m", "game_loader.session", "7", str(game.prefix)]


def test_a_game_runs_when_a_process_has_its_prefix(tmp_path):
    samples.heroic(tmp_path)
    game, = games.find(tmp_path, [])
    proc = tmp_path / "proc"
    samples.process(proc, 10, "bash", str(game.prefix))
    samples.process(proc, 11, "Cyberpunk2077.e", f"{game.prefix}/pfx/")
    samples.process(proc, 12, "notepad.exe", "/another/prefix")
    samples.process(proc, 13, "konsole")
    assert {key: sorted(pids) for key, pids in run.running([game], proc).items()} == {game.key: [10, 11]}


def test_stop_leaves_the_wrapper_to_write_the_log(tmp_path, monkeypatch):
    proc, ended = tmp_path / "proc", []
    samples.process(proc, 10, "bash", "/p")
    samples.process(proc, 11, "umu-run", "/p", parent=10)
    monkeypatch.setattr(run.processes, "end", lambda pids, _proc: ended.extend(pids))
    run.stop([10, 11, 99], proc)
    assert ended == [11]


def test_pause_holds_a_real_process_and_lets_it_go_on():
    game = subprocess.Popen(["python3", "-c", "input()"], stdin=subprocess.PIPE)
    try:
        run.pause([game.pid], True)
        os.waitpid(game.pid, os.WUNTRACED)
        assert run.paused([game.pid])
        run.pause([game.pid], False)
        os.waitpid(game.pid, os.WCONTINUED)
        assert not run.paused([game.pid])
    finally:
        game.kill()
        game.wait()
