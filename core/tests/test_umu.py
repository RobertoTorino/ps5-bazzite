# SPDX-License-Identifier: GPL-3.0-or-later
"""umu.py: the wrapper starts umu-run and writes the app's log. The games of Heroic's are tested in PS5 Game Loader."""

from __future__ import annotations

import os
import subprocess

from ps5_core import umu


def test_the_wrapper_runs_umu_run_and_logs_it(tmp_path, monkeypatch):
    run = tmp_path / "bin/umu-run"
    run.parent.mkdir()
    run.write_text('#!/bin/sh\necho "got $*"\nexit 3\n', encoding="utf-8")
    run.chmod(0o755)
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "data"))
    program = tmp_path / "a game.exe"
    program.touch()
    game = umu.Game("gog:1", "A Game", "GOG", program, tmp_path / "prefix", ["-x"], proton=tmp_path / "Proton-X")
    env = {**os.environ, "PATH": f"{run.parent}:{os.environ['PATH']}", "HOME": str(tmp_path), "GAMELOG_WAIT": "0"}
    ended = []
    umu.start(game, "ps5-an-app", lambda command: ended.append(subprocess.run(command, env=env, timeout=60).returncode))
    log = umu.log_file("ps5-an-app").read_text(encoding="utf-8")
    assert ended == [3] and game.prefix.is_dir()
    assert "Game: A Game, from ~/a game.exe." in log and "got ~/a game.exe -x" in log and "Proton: Proton-X." in log
    assert str(tmp_path) not in log
