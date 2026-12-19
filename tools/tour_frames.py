# SPDX-License-Identifier: GPL-3.0-or-later
"""What the video tours share (tools/portal_tour.py, tools/app_tour.py): a temporary home for an offscreen Qt, and
Recorder, which renders a window frame by frame into an MP4 (H.264, 1920 x 1080 by default, no sound) with a pointer,
clicks, captions and title cards drawn in, and add_music(), which lays a track under a finished video. Speaker and
mix() are the Portal Tour's sound: a spoken caption from Nexus TTS's engine, and the sounds, the voice and the music
laid under the video, each at its time.

The tours lay everything out in 1920 x 1080 (WIDTH, HEIGHT: the window is 1600 x 900 at 120 %). set_size() picks
the size of the video itself: 1080p, or 1440p or 2160p for YouTube, which shows a 4K upload far sharper than a
1080p one. A bigger video is the same picture rendered at a higher scale (Qt draws the window at 240 % for 2160p),
not an enlarged one, so the text stays crisp; it takes about four times as long."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SUITE = ROOT                                        # the repository, which is the suite


def set_scale(scale: float) -> None:
    """How large the window is drawn in the layout: 1.2 (1600 x 900 logical, the portal's) or 1.5 (1280 x
    720, a handheld's). Before prepare_home(); read it as tour_frames.SCALE afterwards."""
    global SCALE
    SCALE = scale


WIDTH, HEIGHT = 1920, 1080                          # the layout: every position in the tours is in these pixels
SCALE = 1.2                                         # the window is 1600 x 900 at 120 %: readable on a phone too
MUSIC_DIR = ROOT / "tools" / "sounds"               # the tours' music, every suite's (owner, 02-11-2026)
SIZES = {"1080p": 1.0, "1440p": 4 / 3, "2160p": 2.0}  # the video's size, as a multiple of the layout
ZOOM = 1.0                                          # the chosen multiple (set_size, before the window is made)


def set_size(name: str) -> None:
    """The video's size by name (SIZES); before prepare_home(), which sizes the screen and the window by it."""
    global ZOOM
    ZOOM = SIZES[name]


def size() -> tuple[int, int]:
    """The video's width and height in pixels."""
    return round(WIDTH * ZOOM), round(HEIGHT * ZOOM)


def prepare_home(home: Path) -> None:
    for var, sub in (("HOME", ""), ("XDG_DATA_HOME", ".local/share"), ("XDG_CONFIG_HOME", ".config"),
                     ("XDG_STATE_HOME", ".local/state"), ("XDG_CACHE_HOME", ".cache")):
        (home / sub).mkdir(parents=True, exist_ok=True)
        os.environ[var] = str(home / sub)
    # One screen of the video's size, so the portal's fullscreen view is the window's 1600 x 900 (at 120 % for
    # 1080p, 240 % for 2160p).
    width, height = size()
    screen = {"screens": [{"name": "tour", "x": 0, "y": 0, "width": width, "height": height,
                           "logicalDpi": 96, "logicalBaseDpi": 96, "dpr": 1}]}
    (home / "screen.json").write_text(json.dumps(screen), encoding="utf-8")
    os.environ["QT_QPA_PLATFORM"] = f"offscreen:configfile={home / 'screen.json'}"
    os.environ["QT_SCALE_FACTOR"] = str(SCALE * ZOOM)
    os.environ.pop("QT_SCREEN_SCALE_FACTORS", None)
    sys.path[:0] = [str(ROOT / "core")]


def add_music(video: Path, music: Path, out: Path, seconds: float, fade: float = 2.0) -> int:
    """*video* (*seconds* long) with *music* under it, looped when shorter and faded out over the last *fade*
    seconds, into *out* (AAC); the picture is copied as it is. ffmpeg's exit code."""
    return subprocess.run(
        ["ffmpeg", "-loglevel", "error", "-y", "-i", str(video), "-stream_loop", "-1", "-i", str(music),
         "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-af", f"afade=t=out:st={max(0.0, seconds - fade):.3f}:d={fade}",
         "-c:a", "aac", "-b:a", "192k", "-t", f"{seconds:.3f}", "-movflags", "+faststart", str(out)]).returncode


# What the voice says in place of a word it says wrong (owner, 24-11-2026: tried in Nexus TTS). The caption keeps the
# word as it is written. The A button is named with what follows it, so the article "A" stays as it is: alone, the
# voice says the button as the article. ☰ it does not say at all, and CEC it says as one word, "sek" (owner,
# 06-12-2026). The II of Particles II it reads as "Roman two" (owner, 16-12-2026).
SPOKEN = {"async": "A-sync", "BC-250": "BC twofifty", "BC250": "BC twofifty", "A or Enter": "Eh or Enter",
          "☰": "Settings", "CEC": "C E C", "Particles II": "Particles two"}
VOICE = "af_heart"                                  # Nexus TTS's default voice and speed
SPEED = 0.85



def duration(path: Path) -> float:
    """A sound file's length in seconds, as ffprobe reads it; 0.0 when it cannot."""
    result = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                             str(path)], capture_output=True, text=True)
    try:
        return float(result.stdout)
    except ValueError:
        return 0.0


def spoken(text: str) -> str:
    for word, said in SPOKEN.items():
        text = text.replace(word, said)
    return text


class Speaker:
    """Nexus TTS's speech engine (dev/text), one sound file per caption. *command* starts the engine's serve, as
    textspeech.engine_setup.serve_command() gives it."""

    def __init__(self, command: list[str], folder: Path):
        self.folder, self.count = folder, 0
        self.process = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                        stderr=subprocess.DEVNULL, text=True)
        self.wait("ready")

    def wait(self, kind: str) -> dict:
        assert self.process.stdout is not None
        while True:
            line = self.process.stdout.readline()
            if not line:
                raise RuntimeError("The speech engine stopped.")
            event = json.loads(line)
            if event.get("event") == "error":
                raise RuntimeError(event.get("message", "The speech engine failed."))
            if event.get("event") == kind:
                return event

    def send(self, **command) -> None:
        assert self.process.stdin is not None
        self.process.stdin.write(json.dumps(command) + "\n")
        self.process.stdin.flush()

    def speak(self, text: str) -> tuple[Path, float]:
        """*text* spoken into a WAV file of its own: the file and its length in seconds."""
        self.count += 1
        path = self.folder / f"caption-{self.count:02d}.wav"
        self.send(cmd="speak", id=self.count, text=spoken(text), voice=VOICE, speed=SPEED)
        seconds = float(self.wait("done")["seconds"])
        self.send(cmd="save", id=self.count, path=str(path))
        self.wait("saved")
        return path, seconds

    def close(self) -> None:
        try:
            self.send(cmd="quit")
            self.process.wait(timeout=10)
        except (OSError, subprocess.TimeoutExpired):
            self.process.kill()


class Pace:
    """A voice that only takes its time, *seconds* a word, and makes no sound: for a tour's timeline."""

    def __init__(self, seconds: float):
        self.seconds = seconds

    def speak(self, text: str) -> tuple[None, float]:
        return None, len(text.split()) * self.seconds

    def close(self) -> None:
        pass


def mix(video: Path, out: Path, seconds: float, cues: list[tuple[float, Path, float]], music: Path | None = None,
        music_at: float = 0.0, music_volume: float = 1.0, fade: float = 2.0) -> int:
    """*video* (*seconds* long) with sound into *out* (AAC): each cue (its second, a sound file, its volume) at its
    time, and *music* from *music_at* on, looped and faded out over the last *fade* seconds. A limiter keeps the sum
    clean. Without cues and music the video is only copied. ffmpeg's exit code."""
    if not cues and music is None:
        shutil.copyfile(video, out)
        return 0
    inputs, chains, labels = ["-i", str(video)], [], []
    if music is not None:
        inputs += ["-stream_loop", "-1", "-i", str(music)]
        length = max(0.0, seconds - music_at)
        chains.append(f"[1:a]aresample=48000,aformat=channel_layouts=stereo,atrim=0:{length:.3f},"
                      f"volume={music_volume},afade=t=out:st={max(0.0, length - fade):.3f}:d={fade},"
                      f"adelay={round(music_at * 1000)}:all=1[m]")
        labels.append("[m]")
    first = 2 if music is not None else 1
    for n, (at, sound, volume) in enumerate(cues, start=first):
        inputs += ["-i", str(sound)]
        chains.append(f"[{n}:a]aresample=48000,aformat=channel_layouts=stereo,volume={volume},"
                      f"adelay={round(at * 1000)}:all=1[c{n}]")
        labels.append(f"[c{n}]")
    chains.append(f"{''.join(labels)}amix=inputs={len(labels)}:normalize=0:duration=longest,alimiter=limit=0.95[a]")
    return subprocess.run(
        ["ffmpeg", "-loglevel", "error", "-y", *inputs, "-filter_complex", ";".join(chains), "-map", "0:v",
         "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-t", f"{seconds:.3f}",
         "-movflags", "+faststart", str(out)]).returncode

def place(window) -> None:
    """The window at the top left, the size of the video."""
    window.move(0, 0)
    window.resize(round(WIDTH / SCALE), round(HEIGHT / SCALE))


def out_of_sync(events: list[dict], fps: int) -> list[str]:
    """Where the picture, the caption and the voice of a tour part (owner, 06-12-2026), from a Recorder's events; []
    when they keep together. A caption's own picture is what the tour does after say(), so:
    - nothing happens while the caption before it is still spoken, and no caption is cut short
    - what shows a caption ("show") starts while it is spoken, not after it
    - what is put away again ("away": a tip, a menu) stays until its caption is spoken"""
    problems, caption, start, until, before = [], "", 0, 0, 0
    for event in events:
        frame, kind, what = event["frame"], event["kind"], event["what"]
        at = f"{frame / fps:.1f} s"
        if kind == "say":
            if frame < until:
                problems.append(f"{at}: {caption!r} is cut short by {what!r}")
            caption, start, before, until = what, frame, until, event["until"]
        elif frame < before:
            problems.append(f"{at}: {what} while the caption before {caption!r} is still spoken")
        elif caption and kind == "show" and frame > until:
            problems.append(f"{at}: {what} comes {(frame - until) / fps:.1f} s after {caption!r} is spoken")
        elif caption and kind == "away" and frame < until:
            problems.append(f"{at}: {what} goes {(until - frame) / fps:.1f} s before {caption!r} is spoken")
    return problems


class Recorder:
    """Renders *window* into *out*. *logo* is the picture on the title cards. Without *out* nothing is rendered: the
    tour only runs, for its events (what happens at which frame)."""

    def __init__(self, out: Path | None, fps: int, window, logo: Path | None = None):
        from PyQt6.QtWidgets import QApplication

        self.fps = fps
        self.app = QApplication.instance()
        self.window = window
        self.logo = logo
        self.pointer = (WIDTH * 0.55, HEIGHT * 0.6)
        self.click_at: tuple[float, float, int] | None = None
        self.caption = ""
        self.popup = None
        self.overlay = None                         # a whole frame drawn instead of the window (title cards)
        self.frames = 0                             # written so far: the video's length is frames / fps
        self.events: list[dict] = []                # what happened at which frame: out_of_sync() reads them
        self.width, self.height = size()            # the video's pixels; the layout below is in WIDTH x HEIGHT
        self.ffmpeg = None if out is None else subprocess.Popen(
            ["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s",
             f"{self.width}x{self.height}",
             "-r", str(fps), "-i", "-", "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-pix_fmt", "yuv420p",
             "-movflags", "+faststart", str(out)], stdin=subprocess.PIPE)

    # --- frames ---------------------------------------------------------------------------------------------
    def pump(self) -> None:
        for _ in range(3):
            self.app.processEvents()

    def note(self, kind: str, what: str, **more) -> None:
        """An event at the frame the video is at: "say" (a caption), "show" (the picture changes) or "away"
        (something shown is put away again)."""
        self.events.append({"frame": self.frames, "kind": kind, "what": what, **more})

    def frame(self):
        from PyQt6.QtCore import QPointF, QRectF, Qt
        from PyQt6.QtGui import QColor, QFont, QImage, QPainter, QPainterPath, QPen

        if self.ffmpeg is None:                     # nothing is rendered: only the click ring ages
            if self.click_at is not None:
                x, y, age = self.click_at
                self.click_at = (x, y, age + 1) if age < 8 else None
            return None
        image = QImage(self.width, self.height, QImage.Format.Format_RGB888)
        painter = QPainter(image)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        if self.overlay is not None:
            painter.drawImage(0, 0, self.overlay)   # a whole frame, the video's size
        painter.scale(ZOOM, ZOOM)                   # from here on in the layout's pixels
        if self.overlay is None:
            shot = self.window.grab()               # the window's pixels: the video's size, crisp at every ZOOM
            painter.drawPixmap(QRectF(0, 0, WIDTH, HEIGHT), shot, QRectF(shot.rect()))
            if self.popup is not None and self.popup.isVisible():
                menu = self.popup.grab()
                top_left = self.popup.pos() - self.window.pos()
                painter.drawPixmap(QRectF(top_left.x() * SCALE, top_left.y() * SCALE,
                                          menu.width() / ZOOM, menu.height() / ZOOM), menu, QRectF(menu.rect()))
            if self.click_at is not None:
                x, y, age = self.click_at
                radius = 12 + age * 3
                painter.setPen(QPen(QColor(255, 255, 255, max(0, 230 - age * 28)), 4))
                painter.setBrush(Qt.BrushStyle.NoBrush)
                painter.drawEllipse(QPointF(x, y), radius, radius)
                self.click_at = (x, y, age + 1) if age < 8 else None
            x, y = self.pointer
            arrow = QPainterPath()
            for i, (dx, dy) in enumerate(((0, 0), (0, 34), (9, 26), (15, 40), (21, 37), (15, 24), (27, 24))):
                (arrow.moveTo if i == 0 else arrow.lineTo)(x + dx, y + dy)
            arrow.closeSubpath()
            painter.setPen(QPen(QColor("black"), 2))
            painter.setBrush(QColor("white"))
            painter.drawPath(arrow)
        if self.caption:
            font = QFont(self.app.font())
            font.setPixelSize(34)
            font.setWeight(QFont.Weight.DemiBold)
            painter.setFont(font)
            box = painter.boundingRect(QRectF(0, 0, WIDTH - 360, 400),
                                       int(Qt.AlignmentFlag.AlignCenter) | int(Qt.TextFlag.TextWordWrap), self.caption)
            box = box.adjusted(-28, -18, 28, 18)
            box.moveCenter(QPointF(WIDTH / 2, HEIGHT - 70 - box.height() / 2))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(10, 14, 22, 215))
            painter.drawRoundedRect(box, 14, 14)
            painter.setPen(QColor("white"))
            painter.drawText(box, int(Qt.AlignmentFlag.AlignCenter) | int(Qt.TextFlag.TextWordWrap), self.caption)
        painter.end()
        return image

    def emit(self, image, count: int = 1) -> None:
        if self.ffmpeg is None:
            self.frames += count
            return
        data = image.constBits().asstring(image.sizeInBytes())
        stride = image.bytesPerLine()
        if stride != self.width * 3:
            data = b"".join(data[row * stride: row * stride + self.width * 3] for row in range(self.height))
        assert self.ffmpeg.stdin is not None
        try:
            for _ in range(count):
                self.ffmpeg.stdin.write(data)
        except BrokenPipeError:                     # ffmpeg is gone: say how, instead of a traceback about a pipe
            code = self.ffmpeg.wait()
            how = f"crashed (signal {-code})" if code < 0 else f"stopped (exit code {code})"
            print(f"ffmpeg {how} after {self.frames / self.fps:.0f} s of video; nothing was recorded. "
                  "Record it again: when it crashes each time, the fault is in ffmpeg (coredumpctl info ffmpeg).",
                  file=sys.stderr)
            raise SystemExit(1) from None
        self.frames += count

    def hold(self, seconds: float) -> None:
        """The same picture for *seconds* (a click ring still fades out first)."""
        frames = round(seconds * self.fps)
        while self.click_at is not None and frames > 0:
            self.pump()
            self.emit(self.frame())
            frames -= 1
        self.pump()
        self.emit(self.frame(), max(frames, 0))

    def move(self, target: tuple[float, float], seconds: float = 0.8) -> None:
        self.note("show", "the pointer moves")
        start, frames = self.pointer, max(1, round(seconds * self.fps))
        for i in range(1, frames + 1):
            t = i / frames
            ease = t * t * (3 - 2 * t)
            self.pointer = (start[0] + (target[0] - start[0]) * ease, start[1] + (target[1] - start[1]) * ease)
            self.pump()
            self.emit(self.frame())

    def at(self, widget, fx: float = 0.5, fy: float = 0.5) -> tuple[float, float]:
        """Where a point of *widget* is in the video (fractions of its width and height)."""
        from PyQt6.QtCore import QPoint
        point = widget.mapTo(self.window, QPoint(round(widget.width() * fx), round(widget.height() * fy)))
        return point.x() * SCALE, point.y() * SCALE

    def tab_at(self, bar, index: int) -> tuple[float, float]:
        """Where tab *index* of the QTabBar *bar* is in the video."""
        from PyQt6.QtCore import QPoint
        point = bar.mapTo(self.window, bar.tabRect(index).center() + QPoint(0, 2))
        return point.x() * SCALE, point.y() * SCALE

    def click(self, action=None) -> None:
        self.note("show", "a click")
        self.click_at = (*self.pointer, 0)
        self.emit(self.frame(), 2)
        if action is not None:
            action()
        self.pump()

    def say(self, text: str) -> None:
        self.caption = text

    def fade(self, first, second, seconds: float = 0.6) -> None:
        from PyQt6.QtGui import QPainter
        self.note("show", "a fade")
        frames = max(1, round(seconds * self.fps))
        if self.ffmpeg is None:
            self.frames += frames
            return
        for i in range(1, frames + 1):
            image = first.copy()
            painter = QPainter(image)
            painter.setOpacity(i / frames)
            painter.drawImage(0, 0, second)
            painter.end()
            self.emit(image)

    def card(self, title: str, lines: list[str]):
        """A title card in the theme's colors, with the logo."""
        from PyQt6.QtCore import QRectF, Qt
        from PyQt6.QtGui import QColor, QFont, QImage, QPainter, QPalette, QPixmap

        if self.ffmpeg is None:
            return None
        image = QImage(self.width, self.height, QImage.Format.Format_RGB888)
        image.fill(self.window.palette().color(QPalette.ColorRole.Window))
        painter = QPainter(image)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        painter.scale(ZOOM, ZOOM)                   # the card is laid out in WIDTH x HEIGHT
        logo = QPixmap(str(self.logo)) if self.logo is not None else QPixmap()
        if not logo.isNull():
            painter.drawPixmap(QRectF(WIDTH / 2 - 128, 190, 256, 256), logo, QRectF(logo.rect()))
        font = QFont(self.app.font())
        font.setPixelSize(76)
        font.setWeight(QFont.Weight.Bold)
        painter.setFont(font)
        text = self.window.palette().color(QPalette.ColorRole.WindowText)
        painter.setPen(text)
        painter.drawText(QRectF(0, 490, WIDTH, 110), int(Qt.AlignmentFlag.AlignCenter), title)
        font.setPixelSize(40)
        font.setWeight(QFont.Weight.Normal)
        painter.setFont(font)
        painter.setPen(QColor(text.red(), text.green(), text.blue(), 200))
        for i, line in enumerate(lines):
            painter.drawText(QRectF(0, 625 + i * 64, WIDTH, 60), int(Qt.AlignmentFlag.AlignCenter), line)
        painter.end()
        return image

    def finish(self) -> int:
        if self.ffmpeg is None:
            return 0
        assert self.ffmpeg.stdin is not None
        try:
            self.ffmpeg.stdin.close()
        except BrokenPipeError:                     # ffmpeg is gone already: emit() said so
            pass
        return self.ffmpeg.wait()
