# SPDX-License-Identifier: GPL-3.0-or-later
"""The log of the portal's sounds at each start (owner, 16-12-2026: a start without sound comes at random): what it
keeps, what it reads, and that it never gets in the way of a sound."""

from __future__ import annotations

import json
from pathlib import Path

from ps5_portal import audio, sound_log
from ps5_portal.sound_log import KEPT, START, SoundLog

SINKS = [{"name": "hdmi", "state": "RUNNING", "mute": False, "volume": {"front-left": {"value_percent": "100%"}}},
         {"name": "usb", "state": "SUSPENDED", "mute": True, "volume": {"front-left": {"value_percent": "40%"}}}]
CLIENTS = [{"index": 62, "properties": {"application.process.id": "42"}},
           {"index": 64, "properties": {"application.process.id": "43"}}]
STREAMS = [{"index": 7, "client": "62", "sink": 51, "corked": False, "mute": False, "volume": {"mono": {"value_percent": "70%"}},
            "sample_specification": "s16le 2ch 44100Hz", "properties": {}},
           {"index": 8, "client": "64", "sink": 51, "corked": False, "volume": {}, "properties": {}}]


def pactl(*args: str) -> str:
    if "get-default-sink" in args:
        return "hdmi\n"
    return json.dumps({"sinks": SINKS, "clients": CLIENTS, "sink-inputs": STREAMS}[args[-1]])


def test_it_keeps_the_last_starts(tmp_path):
    """KEPT starts in the file, each with its own lines; the oldest go."""
    log = SoundLog(tmp_path / "state" / "sound.log")
    for number in range(KEPT + 5):
        log.begin(f"start {number}")
        log.note(f"line of {number}")
    text = log.path.read_text(encoding="utf-8")
    assert text.count(START) == KEPT and "start 4\n" not in text and "line of 4\n" not in text
    assert "start 5\n" in text and text.rstrip().endswith(f"line of {KEPT + 4}")


def test_a_line_has_its_seconds_and_no_user_name(tmp_path):
    now = [10.0]
    log = SoundLog(tmp_path / "sound.log", clock=lambda: now[0])
    log.begin("portal")
    now[0] = 11.25
    log.note(f"read {Path.home()}/sounds")
    last = log.path.read_text(encoding="utf-8").splitlines()[-1]
    assert last.split() == ["1.250", "read", "~/sounds"]


def test_pipewires_outputs_and_the_portals_own_streams():
    """The default output marked, a muted one named, and no other program's stream."""
    assert sound_log.pipewire_lines(pactl, pid=42) == [
        "output hdmi (default): RUNNING, volume 100%", "output usb: SUSPENDED, muted volume 40%",
        "stream 7 on output 51: running, volume 70%, s16le 2ch 44100Hz"]
    assert sound_log.pipewire_lines(lambda *_: "", pid=42) == ["PipeWire names no output"]


def test_the_kernels_devices_the_tv_and_the_screen(tmp_path):
    """An open device whose position stands still, the TV's name and the connected screen."""
    sub, drm = tmp_path / "card0/pcm3p/sub0", tmp_path / "drm/card0-DP-1"
    sub.mkdir(parents=True)
    drm.mkdir(parents=True)
    (tmp_path / "card0/eld#0.0").write_text("monitor_present\t\t1\neld_valid\t\t0\nmonitor_name\t\tMi TV\n")
    for name, value in (("status", "connected"), ("enabled", "enabled"), ("dpms", "On")):
        (drm / name).write_text(value + "\n")
    status = sub / "status"
    status.write_text("closed\n")
    assert sound_log.kernel_lines(tmp_path, tmp_path / "drm") == [
        "device: none of the 1 is open", "TV at card0/eld#0.0: Mi TV, sound information NOT valid",
        "screen card0-DP-1: enabled, power On"]
    status.write_text("state: RUNNING\nhw_ptr      : 100\n")
    assert "device card0/pcm3p/sub0: RUNNING, stands still" in sound_log.kernel_lines(
        tmp_path, tmp_path / "drm", pause=lambda _s: None)
    assert "device card0/pcm3p/sub0: RUNNING, moves" in sound_log.kernel_lines(
        tmp_path, tmp_path / "drm", pause=lambda _s: status.write_text("state: RUNNING\nhw_ptr      : 900\n"))


def test_the_journal_lines_of_the_sound_and_the_screen():
    def journal(*args: str) -> str:
        assert "--since=@100" in args
        return "spa.alsa: hdmi: broken pipe\n" if "--user" in args else "snd_hda: no ELD\nusb 1-1: new device\n"
    assert sound_log.service_lines(100.9, journal) == ["journal: spa.alsa: hdmi: broken pipe",
                                                       "journal: snd_hda: no ELD"]


def test_a_look_says_what_it_could_not_read(tmp_path, monkeypatch):
    def missing():
        raise FileNotFoundError("pactl")
    monkeypatch.setattr(sound_log, "pipewire_lines", missing)
    monkeypatch.setattr(sound_log, "kernel_lines", lambda: ["TV: no sound card sees one"])
    log = SoundLog(tmp_path / "sound.log")
    log.begin("portal")
    log.look("now").join(5)
    text = log.path.read_text(encoding="utf-8")
    assert "[now] not read: FileNotFoundError: pactl" in text and "[now] TV: no sound card sees one" in text


def test_a_sound_that_qt_destroyed_raises_nothing(qapp, tmp_path):
    """Qt says "ended" while it destroys a playing sound as the portal closes; an error there hung the portal."""
    class Signal:
        def connect(self, slot):
            self.slot = slot

    class Gone:
        def __init__(self):
            self.statusChanged, self.playingChanged = Signal(), Signal()

        def isPlaying(self):  # noqa: N802 (Qt's name)
            raise RuntimeError("wrapped C/C++ object of type QSoundEffect has been deleted")
    sounds, effect = audio.Sounds(log=SoundLog(tmp_path / "sound.log")), Gone()
    sounds._follow(audio.INTRO, effect)
    playing = effect.playingChanged
    playing.slot()
    del effect
    playing.slot()


def test_a_file_that_cannot_be_written_stops_nothing(tmp_path):
    (tmp_path / "file").write_text("")
    log = SoundLog(tmp_path / "file" / "sound.log")
    log.begin("portal")
    log.note("line")


def test_the_sounds_write_down_what_was_asked(qapp, tmp_path, monkeypatch):
    """A sound that was not played says why; an action's sound is not followed, and without a log nothing is."""
    log = SoundLog(tmp_path / "sound.log")
    log.begin("portal")
    monkeypatch.setattr(log, "look", lambda *_args: None)
    sounds = audio.Sounds(log=log)
    monkeypatch.setattr(sounds, "available", lambda: False)
    monkeypatch.setattr(sounds, "_outputs", lambda: "Qt names 0 outputs, default none")
    assert sounds.wake() == 0 and not sounds.play(audio.INTRO) and not sounds.play(audio.ACTION)
    text = log.path.read_text(encoding="utf-8")
    assert "silence: not started, Qt names 0 outputs, default none" in text
    assert "bigpicture: asked to play, NOT played (Sound on, Qt names 0 outputs, default none)" in text
    assert audio.ACTION not in text
    plain = audio.Sounds()
    monkeypatch.setattr(plain, "available", lambda: False)
    assert plain.log is None and not plain.play(audio.INTRO)
