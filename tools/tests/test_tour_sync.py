# SPDX-License-Identifier: GPL-3.0-or-later
"""The Portal Tour's picture, caption and voice keep together (owner, 06-12-2026: the pointer went on while the voice
still spoke, and a menu opened after the voice had named it). tools/tour_frames.py's out_of_sync() reads a tour's
events, and tools/portal_tour.py --timeline runs the real tour for them without recording it."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

TOOLS = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(TOOLS))

import tour_frames  # noqa: E402

FPS = 10


def say(second: float, text: str, seconds: float = 0.0) -> dict:
    return {"frame": round(second * FPS), "kind": "say", "what": text, "until": round((second + seconds) * FPS)}


def event(second: float, kind: str, what: str) -> dict:
    return {"frame": round(second * FPS), "kind": kind, "what": what}


def test_a_caption_with_its_picture_is_in_sync():
    events = [say(0, "The book opens the wiki.", 4), event(0, "show", "the pointer moves"), event(2, "show", "a click"),
              event(4, "away", "the menu closes"), say(4, ""), event(4, "show", "a fade"),
              say(6, "The globe.", 2), event(6, "show", "the pointer moves")]
    assert tour_frames.out_of_sync(events, FPS) == []


def test_the_pointer_may_not_go_on_while_the_caption_before_is_spoken():
    """What the tour does before a say() belongs to the caption before it: say() waits, and so must the pointer."""
    events = [say(0, "The suite's name.", 6), event(1, "show", "the pointer moves")]
    assert tour_frames.out_of_sync(events, FPS) == []
    events = [say(0, "The suite's name.", 6), say(6, "", 0), say(6, "The play symbol.", 4)]
    events.insert(2, event(4, "show", "the pointer moves"))        # issued after say(""), while the voice still speaks
    assert tour_frames.out_of_sync(events, FPS) == [
        "4.0 s: the pointer moves while the caption before '' is still spoken"]


def test_a_caption_is_not_cut_short():
    events = [say(0, "The suite's name.", 6), say(4, "The play symbol.", 4)]
    assert tour_frames.out_of_sync(events, FPS) == ["4.0 s: \"The suite's name.\" is cut short by 'The play symbol.'"]


def test_what_shows_a_caption_comes_while_it_is_spoken():
    events = [say(0, "Its menu installs it.", 5), event(7, "show", "a menu opens")]
    assert tour_frames.out_of_sync(events, FPS) == [
        "7.0 s: a menu opens comes 2.0 s after 'Its menu installs it.' is spoken"]


def test_a_tip_stays_until_its_caption_is_spoken():
    events = [say(0, "A tip pops up.", 6), event(0, "show", "a tip opens"), event(4.5, "away", "the tip closes")]
    assert tour_frames.out_of_sync(events, FPS) == ["4.5 s: the tip closes goes 1.5 s before 'A tip pops up.' is spoken"]


def test_a_part_without_a_caption_takes_its_time():
    events = [say(0, "", 0), event(0, "show", "a fade"), event(3, "show", "the pointer moves"),
              event(9, "away", "the menu closes")]
    assert tour_frames.out_of_sync(events, FPS) == []


def test_the_pace_takes_its_time_by_the_word():
    assert tour_frames.Pace(0.5).speak("The orange clock shows the changelog.") == (None, 3.0)


@pytest.mark.parametrize("pace", ["0.3", "0.55"])
def test_the_portal_tour_is_in_sync_at_a_fast_and_a_slow_voice(pace):
    """The real tour, run without recording. The speech engine's voice takes 0.3 to 0.55 seconds a word."""
    pytest.importorskip("PyQt6.QtWidgets", reason="the portal's PyQt6 is not installed here")
    result = subprocess.run([sys.executable, str(TOOLS / "portal_tour.py"), "--timeline", "--pace", pace],
                            capture_output=True, text=True, timeout=300)
    faults = [line for line in result.stderr.splitlines() if line.startswith("Out of sync")]
    assert result.returncode == 0 and not faults, "\n".join(faults) or result.stderr
    captions = [line for line in result.stdout.splitlines() if "  say   " in line and not line.endswith("''")]
    assert len(captions) > 30 and any("orange dot" in line for line in captions)


def test_the_portal_tours_header_shows_the_sample_values(tmp_path):
    """The recording computer's load, time and batteries are not in the video, also after a second, when the portal
    would read them again."""
    pytest.importorskip("PyQt6.QtWidgets", reason="the portal's PyQt6 is not installed here")
    code = (
        "import os, sys, time; from pathlib import Path; sys.path.insert(0, sys.argv[1]); import portal_tour as p\n"
        "home = Path(sys.argv[2]); p.prepare_home(home)\n"
        "sys.path.insert(0, str(p.SUITE / 'portal'))\n"
        "from ps5_portal import batteries\n"
        "batteries.read = lambda: [batteries.Device('Mouse', 'Own', 7, False)]\n"
        "tour = p.Tour(None, 10, home); big = tour.window.big; end = time.monotonic() + 1.5\n"
        "while time.monotonic() < end: tour.pump()\n"
        "tour.window.show_status(); tour.window.show_batteries()\n"
        "marks = [m.device for m in big.findChildren(type(big.batteries[0]))]\n"
        "ok = big.status.parts == (p.LOADS, p.CLOCK) and marks == [batteries.Device(*p.BATTERY)]\n"
        "print(big.status.parts, marks); sys.stdout.flush(); os._exit(0 if ok else 1)\n")
    result = subprocess.run([sys.executable, "-c", code, str(TOOLS), str(tmp_path)], capture_output=True, text=True,
                            timeout=120)
    assert result.returncode == 0, result.stdout + result.stderr
