# SPDX-License-Identifier: GPL-3.0-or-later
"""tools/record-tour.sh: a recording by hand goes to ~/Videos, as before; --wiki-only, Nexus Release Tool's
recording, makes the wiki's copy only and leaves nothing in ~/Videos (owner, 14-12-2026: a release makes one video).
A stand-in for the venv's Python says what it got, so nothing is recorded."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

SUITE = Path(__file__).resolve().parents[2]
SCRIPT = SUITE / "tools" / "record-tour.sh"


def run(tmp_path: Path, *args: str) -> tuple[subprocess.CompletedProcess, Path]:
    home = tmp_path / "home"
    home.mkdir()
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    (bin_dir / "ffmpeg").write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
    (bin_dir / "ffmpeg").chmod(0o755)
    python = tmp_path / "python"
    python.write_text('#!/bin/sh\necho "got: $*"\n', encoding="utf-8")
    python.chmod(0o755)
    env = {**os.environ, "HOME": str(home), "PYTHON": str(python), "PATH": f"{bin_dir}:{os.environ['PATH']}"}
    result = subprocess.run(["bash", str(SCRIPT), *args], capture_output=True, text=True, timeout=30, env=env,
                            check=False)
    return result, home


def test_a_recording_by_hand_goes_to_the_videos_folder(tmp_path):
    result, home = run(tmp_path, "--wiki")
    assert result.returncode == 0, result.stderr
    version = (SUITE / "portal" / "VERSION").read_text(encoding="utf-8").strip()
    prefix = (SUITE / "TAG_PREFIX").read_text(encoding="utf-8").strip()
    out = home / "Videos" / f"{prefix}portal-tour-v{version}.mp4"
    assert out.parent.is_dir() and f"got: {SUITE}/tools/portal_tour.py {out} --wiki" in result.stdout


def test_the_release_recording_makes_only_the_wikis_copy(tmp_path):
    result, home = run(tmp_path, "--wiki-only")
    assert result.returncode == 0, result.stderr
    assert not (home / "Videos").exists()
    assert "--wiki-only" in result.stdout
    assert f"Done: {SUITE.name}/docs/videos/portal-tour.mp4, the wiki's copy in this checkout." in result.stdout


def test_nrt_records_the_release_video_with_wiki_only():
    flow = (SUITE / "dev" / "nrt" / "nexus_release_tool" / "flow.py").read_text(encoding="utf-8")
    assert 'RECORD_VIDEO = "tools/record-tour.sh --wiki-only"' in flow


def test_wiki_only_leaves_the_full_video_in_the_temporary_folder(tmp_path, monkeypatch):
    """portal_tour.py --wiki-only: the full video goes to the tour's temporary folder, the wiki's copy is made from
    it before that folder goes, and OUT is not written."""
    sys.path[:0] = [str(SUITE / "tools")]
    import portal_tour

    made = []

    class Tour:
        def __init__(self, out, fps, home, speaker=None):
            self.frames, self.fps, self.cues, self.music_at, self.events = 30, fps, [], 0.0, []

        def run(self):
            pass

        def finish(self):
            return 0

    def mix(silent, out, *rest):
        out.write_bytes(b"video")
        return 0

    def wiki_copy(video):
        made.append((video, video.read_bytes()))
        return 0

    monkeypatch.setattr(portal_tour, "Tour", Tour)
    monkeypatch.setattr(portal_tour, "prepare_home", lambda home: None)
    monkeypatch.setattr(portal_tour.tour_frames, "mix", mix)
    monkeypatch.setattr(portal_tour, "wiki_copy", wiki_copy)
    monkeypatch.setattr(portal_tour, "write_stamp", lambda: made.append("stamp"))
    monkeypatch.setattr(portal_tour.shutil, "which", lambda name: "/usr/bin/" + name)
    out = tmp_path / "out.mp4"
    monkeypatch.setattr(sys, "argv", ["portal_tour.py", str(out), "--no-voice", "--no-music", "--wiki-only"])
    assert portal_tour.main() == 0
    video, data = made[0]
    assert data == b"video" and video.name == "portal-tour.mp4" and video.parent != tmp_path
    assert not video.exists() and not out.exists() and made[1] == "stamp"
