# SPDX-License-Identifier: GPL-3.0-or-later
"""The window: the pills Play, Stop, Save as, Reset, Open project and Save project in the header, then the three
parts of a remix from top to bottom. Voice takes
a sound file or a text spoken by Nexus TTS's engine; Remove silence cuts the silence at its start and its end,
and Save a copy writes the voice alone, as it is then. Background is a preset, a chord and three sliders, with Try
background to hear it alone. Mix sets the volumes, the lead-in, the tail and the fade, and draws the result. The mix
is made in a thread, so the window never waits on it; a mix that was just played is saved as it was heard. The
voice file, the background, the mix and the save folder are remembered in the settings. A project (project.py)
keeps a remix to open and change again: Save project asks a name the first time, Open project lists them all, and a
voice from a text opens From a text… again on its text, voice and speed."""

from __future__ import annotations

import json
import os
from dataclasses import asdict
from pathlib import Path

import numpy as np
from PyQt6.QtCore import QSettings, QStandardPaths, Qt, QThread, pyqtSignal
from PyQt6.QtGui import QCloseEvent, QColor, QKeySequence, QPainter, QPen, QShortcut
from PyQt6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QSizePolicy,
    QSlider,
    QVBoxLayout,
    QWidget,
)

from ps5_core import SUITE_MANUAL_URL
from ps5_core.nexus import EDGE, MAIN, TEAL, header as nexus_header
from ps5_core.widgets import ActionPill, InfoButton, StatusText, hint_label, same_width

from . import APP_ID, APP_NAME, CHECKOUT, audio, mix as mixer, pad as synth, project as projects
from .audio import FORMATS, OPEN_FILTER, AudioError
from .mix import Mix, Result
from .pad import RATE, Pad
from .player import Player
from .project import Project, Voice
from .speak_dialog import SPEED_KEY as SPEAK_SPEED_KEY, TEXT_KEY as SPEAK_TEXT_KEY, VOICE_KEY as SPEAK_VOICE_KEY
from .speak_dialog import SpeakDialog

PAD_GROUP = "pad"                       # the settings: the background's and the mix's fields under their group
MIX_GROUP = "mix"
VOICE_KEY = "voice_file"
OPEN_DIR_KEY = "open_dir"
SAVE_DIR_KEY = "save_dir"
FORMAT_KEY = "format"
SILENCE_KEY = "silence_level"
SOURCE_KEY = "voice_source"             # where the voice came from (project.Voice, as JSON)
PROJECT_KEY = "project"                 # the name of the project open
NEW_PROJECT = "A new project"           # the Save project pill's caption before the first save
DEFAULT_FORMAT = ".ogg"
FILTERS = {".ogg": "Ogg Vorbis (*.ogg)", ".mp3": "MP3 (*.mp3)", ".flac": "FLAC (*.flac)", ".wav": "WAV (*.wav)"}
CUSTOM = "Custom"                       # the preset box once a control left the preset
TRY_SECONDS = 12
# Where a spoken text is kept as the voice
SPOKEN = Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache") / APP_ID / "voice-from-text.wav"
NO_VOICE = "No voice yet. The mix is the background alone."
NO_OUTPUT = "No audio output was found, so the mix is not heard. Save as still writes it."
WIKI = f"{SUITE_MANUAL_URL}development/dashboard/#remix-studio"
ABOUT = ("A remix has two tracks, a voice and a background.<br><br><b>Voice</b> is a sound file, or a text that "
         "Nexus TTS speaks for you. <b>Remove silence</b> cuts the silence at the start and the end of the "
         "voice. <b>Save a copy…</b> writes the voice alone. <b>Background</b> is a sustained sound made here. "
         "Choose a preset, a key "
         "and a chord, and shape it with the sliders. <b>Try background</b> plays it alone.<br><br><b>Mix</b> sets "
         "how loud each track is. The background starts before the voice by the lead-in and goes on after it by the "
         "tail. It fades in and out. <b>Length</b> is how long the mix lasts. With a voice, moving it changes the "
         "tail.<br><br><b>Play</b> (Ctrl+Enter) makes the mix and plays it, and <b>Stop</b> "
         "(Esc) ends it. <b>Save as</b> writes it as an Ogg Vorbis, MP3, FLAC or WAV file. <b>Reset</b> puts the "
         "background and the mix back on their default values.<br><br><b>Save project</b> keeps the voice, the "
         "background and the mix under a name, and <b>Open project</b> brings one back to change it again. A voice "
         "from a text opens <b>From a text…</b> on its text, voice and speed.<br><br>"
         f"More in <a href='{WIKI}'>the wiki</a>.")


class Job(QThread):
    """One piece of work off the window's thread; ended tells what it returned, or what went wrong."""

    ended = pyqtSignal(object, object)

    def __init__(self, work, parent=None):
        super().__init__(parent)
        self.work = work

    def run(self) -> None:
        try:
            self.ended.emit(self.work(), None)
        except Exception as error:  # noqa: BLE001  (whatever it is goes to the status line)
            self.ended.emit(None, error)


class WaveView(QWidget):
    """A track drawn: its loudest and softest sample per pixel, in the accent on the field color."""

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.sound: np.ndarray | None = None
        self.setMinimumHeight(64)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

    def set_sound(self, sound: np.ndarray | None) -> None:
        self.sound = sound
        self.update()

    def paintEvent(self, _event) -> None:  # noqa: N802 (Qt override)
        painter = QPainter(self)
        painter.setPen(QPen(QColor(EDGE), 1))
        painter.setBrush(QColor(MAIN))
        painter.drawRoundedRect(self.rect().adjusted(0, 0, -1, -1), 6, 6)
        width, height = self.width() - 2, self.height() - 2
        middle = height / 2 + 1
        painter.drawLine(1, int(middle), width, int(middle))
        if self.sound is None or width < 2:
            return
        painter.setPen(QPen(QColor(TEAL), 1))
        for x, (low, high) in enumerate(audio.peaks(self.sound, width)):
            painter.drawLine(x + 1, int(middle - high * (height / 2 - 2)), x + 1,
                             int(middle - low * (height / 2 - 2)) + 1)


class ProjectDialog(QDialog):
    """Open project: the projects in *folder*, the last saved first, each with when it was saved; Open (or a
    double-click) takes the one chosen."""

    def __init__(self, folder: Path, parent: QWidget | None = None):
        super().__init__(parent)
        self.setWindowTitle("Open a project")
        self.resize(520, 320)
        self.chosen = ""
        layout = QVBoxLayout(self)
        self.list = QListWidget()
        for name, saved in projects.names(folder):
            item = QListWidgetItem(f"{name}    saved {saved}" if saved else name)
            item.setData(Qt.ItemDataRole.UserRole, name)
            self.list.addItem(item)
        self.list.itemDoubleClicked.connect(lambda _item: self.open())
        layout.addWidget(self.list, 1)
        layout.addWidget(hint_label("The voice, the background and the mix come back as they were saved." if
                                    self.list.count() else "No projects yet. Save project keeps one."))
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Cancel)
        self.open_button = buttons.addButton("Open", QDialogButtonBox.ButtonRole.AcceptRole)
        self.open_button.setEnabled(self.list.count() > 0)
        buttons.accepted.connect(self.open)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        if self.list.count():
            self.list.setCurrentRow(0)

    def open(self) -> None:
        item = self.list.currentItem()
        if item is not None:
            self.chosen = str(item.data(Qt.ItemDataRole.UserRole))
            self.accept()


class MainWindow(QMainWindow):
    def __init__(self, settings: QSettings | None = None, player: Player | None = None, threads: bool = True,
                 projects_folder: Path | None = None):
        """*settings* remembers the remix (None: this session only); *player* is the audio output (the real one by
        default; a test passes its own); with *threads* off the work is done at once, in the caller's thread.
        *projects_folder* holds the projects (~/Music/Nexus Remix Studio by default)."""
        super().__init__()
        self.settings = settings
        self.projects = projects_folder if projects_folder is not None else projects.projects_folder()
        self.project_name = ""                  # the project open: Save project saves to it
        self.player = player if player is not None else Player(parent=self)
        self.threads = threads
        self.setWindowTitle(APP_NAME)
        self.resize(980, 760)
        self.voice: np.ndarray | None = None    # float32 stereo at RATE
        self.voice_path: Path | None = None
        self.voice_name = ""                    # as the window names it: the file's name, or A spoken text
        self.voice_cut = False                  # Remove silence took something off: no longer the file's sound
        self.voice_count = 0                    # goes up with every voice: part of what a mix was made from
        self.voice_source = Voice()             # where the voice came from, as a project keeps it
        self.result: Result | None = None       # the last mix made
        self.result_of: tuple | None = None     # what it was made from
        self.job: Job | None = None
        self.sound_of = Pad().preset            # the preset whose sound the background has
        self._filling = False

        central = QWidget()
        layout = QVBoxLayout(central)
        header = nexus_header(APP_NAME, CHECKOUT)  # the checkout's commit, never a version
        self.state = StatusText()
        header.add_state(self.state)
        header.add_action(InfoButton(ABOUT, "What this app does"))
        self.play_button = ActionPill("Play", "The mix", "Make the mix and play it (Ctrl+Enter)")
        self.play_button.clicked.connect(lambda: self.play())
        self.stop_button = ActionPill("Stop", "Playing", "Stop playing (Esc)")
        self.stop_button.clicked.connect(self.stop)
        self.save_button = ActionPill("Save as", "A sound file", "Write the mix as an Ogg Vorbis, MP3, FLAC or WAV "
                                                                  "file")
        self.save_button.clicked.connect(lambda: self.save())
        self.reset_button = ActionPill("Reset", "Default values", "Put the background and the mix back on the values "
                                                                  "the app starts with. The voice stays")
        self.reset_button.clicked.connect(self.reset)
        self.open_project_button = ActionPill("Open project", "A saved remix", "Open a saved project with its "
                                                                              "voice, background and mix")
        self.open_project_button.clicked.connect(lambda: self.open_project())
        self.save_project_button = ActionPill("Save project", NEW_PROJECT, "Keep the voice, the background and the "
                                                                          "mix as a project, to open again later")
        self.save_project_button.clicked.connect(lambda: self.save_project())
        pills = [self.play_button, self.stop_button, self.save_button, self.reset_button, self.open_project_button,
                 self.save_project_button]
        same_width(pills)
        for button in pills:
            header.add_second(button)
        header.second_row.addStretch(1)
        layout.addLayout(header)

        voice_box = QGroupBox("Voice")
        voice_layout = QVBoxLayout(voice_box)
        voice_row = QHBoxLayout()
        self.open_button = QPushButton("Open a sound file…")
        self.open_button.setToolTip("Use a WAV, Ogg Vorbis, FLAC or MP3 file as the voice")
        self.open_button.clicked.connect(lambda: self.open_voice())
        self.speak_button = QPushButton("From a text…")
        self.speak_button.setToolTip("Have Nexus TTS speak a text, and use that as the voice")
        self.speak_button.clicked.connect(lambda: self.speak_text())
        self.remove_button = QPushButton("Remove")
        self.remove_button.setToolTip("Take the voice out. The mix is then the background alone")
        self.remove_button.clicked.connect(self.remove_voice)
        self.voice_label = hint_label(NO_VOICE)
        for button in (self.open_button, self.speak_button, self.remove_button):
            voice_row.addWidget(button)
        voice_row.addWidget(self.voice_label, 1)
        voice_layout.addLayout(voice_row)
        silence_row = QHBoxLayout()
        self.silence_box = self._combo([f"{level} dB" for level in audio.SILENCE_LEVELS],
                                       "Sound that stays below this level counts as silence. A higher level cuts "
                                       "further into a soft start or end")
        self.silence_box.setCurrentText(f"{audio.SILENCE_LEVEL} dB")
        self.silence_button = QPushButton("Remove silence")
        self.silence_button.setToolTip("Cut the silence at the start and the end of the voice. The file itself is "
                                       "not changed")
        self.silence_button.clicked.connect(lambda: self.remove_silence())
        self.copy_button = QPushButton("Save a copy…")
        self.copy_button.setToolTip("Write the voice alone, as it is now, as an Ogg Vorbis, MP3, FLAC or WAV file")
        self.copy_button.clicked.connect(lambda: self.save_voice())
        silence_row.addWidget(QLabel("Silence below:"))
        for widget in (self.silence_box, self.silence_button, self.copy_button):
            silence_row.addWidget(widget)
        silence_row.addStretch(1)
        voice_layout.addLayout(silence_row)
        self.voice_view = WaveView()
        voice_layout.addWidget(self.voice_view, 1)
        layout.addWidget(voice_box, 2)

        pad_box = QGroupBox("Background")
        pad_layout = QVBoxLayout(pad_box)
        pad_row = QHBoxLayout()
        self.preset_box = self._combo([*synth.PRESETS, CUSTOM], "A sound to start from. The box says Custom once a "
                                                                "control has left it")
        self.preset_box.currentTextChanged.connect(self.choose_preset)
        self.key_box = self._combo(synth.KEYS, "The note the chord is built on")
        self.octave_box = self._combo(synth.OCTAVES, "How low or high the chord sits")
        self.chord_box = self._combo(synth.CHORDS, "The notes that sound together")
        for box in (self.key_box, self.octave_box, self.chord_box):
            box.currentTextChanged.connect(self.pad_changed)
        self.try_button = QPushButton("Try background")
        self.try_button.setToolTip(f"Play {TRY_SECONDS} seconds of the background alone")
        self.try_button.clicked.connect(self.try_background)
        for label, box in (("Preset:", self.preset_box), ("Key:", self.key_box), ("Octave:", self.octave_box),
                           ("Chord:", self.chord_box)):
            pad_row.addWidget(QLabel(label))
            pad_row.addWidget(box)
        pad_row.addStretch(1)
        pad_row.addWidget(self.try_button)
        pad_layout.addLayout(pad_row)
        self.sliders: dict[str, QSlider] = {}
        self.values: dict[str, QLabel] = {}
        pad_grid = QGridLayout()
        pad_grid.setHorizontalSpacing(12)
        for column, (name, (label, tip)) in enumerate(synth.SLIDERS.items()):
            self._slider(pad_grid, 0, column, name, label, tip, 0, 100, "")
            self.sliders[name].valueChanged.connect(self.pad_changed)
        pad_layout.addLayout(pad_grid)
        layout.addWidget(pad_box)

        mix_box = QGroupBox("Mix")
        mix_layout = QVBoxLayout(mix_box)
        mix_grid = QGridLayout()
        mix_grid.setHorizontalSpacing(12)
        for index, (name, (least, most, label, unit, tip)) in enumerate(mixer.RANGES.items()):
            self._slider(mix_grid, index // 2, index % 2, name, label, tip, least, most, unit)
        mix_layout.addLayout(mix_grid)
        self.free_length = Mix().length         # the length set for a mix without a voice
        for name in ("lead", "tail"):
            self.sliders[name].valueChanged.connect(self.show_length)
        self.sliders["length"].valueChanged.connect(self.length_moved)
        self.mix_view = WaveView()
        mix_layout.addWidget(self.mix_view, 1)
        self.mix_label = hint_label("")
        mix_layout.addWidget(self.mix_label)
        layout.addWidget(mix_box, 3)
        self.setCentralWidget(central)

        QShortcut(QKeySequence("Ctrl+Return"), self, activated=self.play)
        QShortcut(QKeySequence("Ctrl+Enter"), self, activated=self.play)
        QShortcut(QKeySequence(Qt.Key.Key_Escape), self, activated=self.stop)
        self.player.finished.connect(self.update_controls)

        self.restore()
        output = self.player.output_name()
        self.statusBar().showMessage(f"Playing on: {output}." if output else NO_OUTPUT)
        self.update_controls()

    # --- building the controls -----------------------------------------------------------------------------------
    @staticmethod
    def _combo(items, tip: str) -> QComboBox:
        box = QComboBox()
        box.addItems(list(items))
        box.setToolTip(tip)
        return box

    def _slider(self, grid: QGridLayout, row: int, column: int, name: str, label: str, tip: str, least: int,
                most: int, unit: str) -> None:
        """A labeled slider with its value in *grid*, three cells wide."""
        slider = QSlider(Qt.Orientation.Horizontal)
        slider.setRange(least, most)
        slider.setToolTip(tip)
        value = QLabel()
        value.setMinimumWidth(52)
        value.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        slider.valueChanged.connect(lambda number: value.setText(f"{number} {unit}".rstrip()))
        grid.addWidget(QLabel(label), row, column * 3)
        grid.addWidget(slider, row, column * 3 + 1)
        grid.addWidget(value, row, column * 3 + 2)
        grid.setColumnStretch(column * 3 + 1, 1)
        value.setText(f"{slider.value()} {unit}".rstrip())
        self.sliders[name], self.values[name] = slider, value

    # --- the settings --------------------------------------------------------------------------------------------
    def _group(self, group: str) -> dict[str, object]:
        if self.settings is None:
            return {}
        self.settings.beginGroup(group)
        values = {key: self.settings.value(key) for key in self.settings.childKeys()}
        self.settings.endGroup()
        return values

    def restore(self) -> None:
        """The last background, mix and voice file from the settings; the Warm pad preset without any."""
        self.show_pad(synth.from_values(self._group(PAD_GROUP)))
        self.show_mix(mixer.from_values(self._group(MIX_GROUP)))
        if self.settings is not None:
            level = str(self.settings.value(SILENCE_KEY, ""))
            if self.silence_box.findText(level) >= 0:
                self.silence_box.setCurrentText(level)
            path = str(self.settings.value(VOICE_KEY, ""))
            if path and Path(path).is_file() and self.open_voice(Path(path)):
                self.restore_source()
            self.set_project_name(str(self.settings.value(PROJECT_KEY, "")))

    def restore_source(self) -> None:
        """Where the voice came from, as remembered; a spoken text gets its text, voice and speed from the speak
        settings when none is remembered. A project's voice keeps its silence removed."""
        try:
            source = Voice(**json.loads(str(self.settings.value(SOURCE_KEY, "")) or "{}"))
        except (ValueError, TypeError):
            source = Voice()
        if source.kind:
            self.voice_source = source
        if self.voice_source.kind == "text" and not self.voice_source.text:
            self.voice_source.text = str(self.settings.value(SPEAK_TEXT_KEY, ""))
            self.voice_source.speaker = str(self.settings.value(SPEAK_VOICE_KEY, ""))
            try:
                self.voice_source.speed = float(self.settings.value(SPEAK_SPEED_KEY, 0.0))
            except (TypeError, ValueError):
                pass
        if self.voice_path is not None and self.voice_path.is_relative_to(self.projects):
            self.voice_cut = self.voice_source.cut
        self.show_voice(self.voice)

    def remember(self) -> None:
        if self.settings is None:
            return
        for group, values in ((PAD_GROUP, synth.to_values(self.read_pad())),
                              (MIX_GROUP, mixer.to_values(self.read_mix()))):
            self.settings.beginGroup(group)
            for key, value in values.items():
                self.settings.setValue(key, value)
            self.settings.endGroup()
        self.settings.setValue(VOICE_KEY, str(self.voice_path) if self.voice_path is not None else "")
        self.settings.setValue(SOURCE_KEY, json.dumps(asdict(self.voice_source)))
        self.settings.setValue(SILENCE_KEY, self.silence_box.currentText())
        self.settings.setValue(PROJECT_KEY, self.project_name)

    # --- the background and the mix ------------------------------------------------------------------------------
    def show_pad(self, pad: Pad) -> None:
        """Put *pad* in the controls; the preset box says its preset while its numbers are that preset's."""
        self._filling = True
        self.key_box.setCurrentText(pad.key)
        self.octave_box.setCurrentText(pad.octave)
        self.chord_box.setCurrentText(pad.chord)
        for name in synth.SLIDERS:
            self.sliders[name].setValue(getattr(pad, name))
        self.sound_of = pad.preset
        self.preset_box.setCurrentText(pad.preset if synth.PRESETS.get(pad.preset) == pad else CUSTOM)
        self._filling = False

    def read_pad(self) -> Pad:
        return Pad(self.sound_of, self.key_box.currentText(), self.octave_box.currentText(),
                   self.chord_box.currentText(), *(self.sliders[name].value() for name in synth.SLIDERS))

    def choose_preset(self, name: str) -> None:
        if not self._filling and name in synth.PRESETS:
            self.show_pad(synth.PRESETS[name])

    def pad_changed(self, *_args) -> None:
        """A control moved: the preset box says Custom unless the numbers are still the preset's."""
        if self._filling:
            return
        self._filling = True
        pad = self.read_pad()
        self.preset_box.setCurrentText(pad.preset if synth.PRESETS.get(pad.preset) == pad else CUSTOM)
        self._filling = False

    def show_mix(self, mix: Mix) -> None:
        self.free_length = mix.length
        for name, value in mixer.to_values(mix).items():
            if name != "length":
                self.sliders[name].setValue(int(value))
        self.show_length()

    def read_mix(self) -> Mix:
        values = {name: self.sliders[name].value() for name in mixer.RANGES}
        return Mix(**{**values, "length": self.free_length})

    def voice_seconds(self) -> int:
        """The voice's length in whole seconds, as the Length slider counts it."""
        return round(len(self.voice) / RATE) if self.voice is not None else 0

    def show_length(self, *_args) -> None:
        """Put the Length slider on the mix's length. Without a voice that is the length set, from 5 s to 600 s.
        With a voice it is the lead-in, the voice and the tail, and the slider reaches as far as the tail can."""
        slider = self.sliders["length"]
        least, most = mixer.RANGES["length"][:2]
        value = self.free_length
        if self.voice is not None:
            least = self.sliders["lead"].value() + self.voice_seconds() + mixer.RANGES["tail"][0]
            most = self.sliders["lead"].value() + self.voice_seconds() + mixer.RANGES["tail"][1]
            value = least + self.sliders["tail"].value()
        self._filling, before = True, self._filling
        slider.setRange(least, most)
        slider.setValue(value)
        self._filling = before
        self.values["length"].setText(f"{slider.value()} s")
        slider.setToolTip(mixer.RANGES["length"][4] if self.voice is None else
                          "How long the mix lasts. That is the lead-in, the voice and the tail. Moving it changes the tail")

    def length_moved(self, value: int) -> None:
        """The Length slider was moved by hand: without a voice it is the length, with one it sets the tail."""
        if self._filling:
            return
        if self.voice is None:
            self.free_length = value
        else:
            self.sliders["tail"].setValue(value - self.sliders["lead"].value() - self.voice_seconds())

    def reset(self) -> None:
        """The background and the mix back on the values the app starts with; the voice stays."""
        self.show_pad(Pad())
        self.show_mix(Mix())
        self.statusBar().showMessage("The background and the mix are back on their default values.")

    # --- the voice -----------------------------------------------------------------------------------------------
    def open_dir(self) -> Path:
        default = Path(QStandardPaths.writableLocation(QStandardPaths.StandardLocation.MusicLocation) or Path.home())
        if self.settings is not None:
            return Path(str(self.settings.value(OPEN_DIR_KEY, str(default))))
        return default

    def open_voice(self, path: Path | None = None) -> bool:
        """Take the sound file *path*, or the one chosen in the dialog, as the voice. False when none was taken."""
        if path is None:
            chosen, _used = QFileDialog.getOpenFileName(self, "Open the voice", str(self.open_dir()), OPEN_FILTER)
            if not chosen:
                return False
            path = Path(chosen)
            if self.settings is not None:
                self.settings.setValue(OPEN_DIR_KEY, str(path.parent))
        try:
            voice = audio.load(path)
        except AudioError as error:
            self.statusBar().showMessage(str(error))
            return False
        self.voice_source = Voice("text") if path == SPOKEN else Voice("file", str(path))
        self.voice_name = self.source_name()
        self.voice_path, self.voice_cut = path, False
        self.show_voice(voice)
        self.statusBar().showMessage(f"The voice is {self.voice_name}.")
        return True

    def source_name(self) -> str:
        """The voice as the window names it: A spoken text, or its file's name."""
        return "A spoken text" if self.voice_source.kind == "text" else Path(self.voice_source.path).name

    def show_voice(self, voice: np.ndarray) -> None:
        """Take *voice* as the voice's sound: its label, its drawing and the mix's length follow."""
        self.voice = voice
        self.voice_count += 1
        cut = ", silence removed" if self.voice_cut else ""
        self.voice_label.setText(f"{self.voice_name}, {len(voice) / RATE:.1f} s{cut}")
        self.voice_view.set_sound(voice)
        self.show_length()
        self.update_controls()

    def remove_silence(self) -> bool:
        """Cut the silence at the start and the end of the voice, below the level chosen. Only the voice in the
        window changes, never its file. False when nothing was cut."""
        if self.busy() or self.voice is None:
            return False
        level = int(self.silence_box.currentText().split()[0])
        try:
            voice, start, end = audio.trim_silence(self.voice, level)
        except AudioError as error:
            self.statusBar().showMessage(str(error))
            return False
        if not start and not end:
            self.statusBar().showMessage(f"The voice has no silence below {level} dB at its start or its end.")
            return False
        self.voice_cut = self.voice_source.cut = True
        self.show_voice(voice)
        self.statusBar().showMessage(f"Removed {start:.2f} s at the start and {end:.2f} s at the end. The file "
                                     "itself is not changed.")
        return True

    def speak_text(self, dialog: SpeakDialog | None = None) -> bool:
        """Have Nexus TTS speak a text (in *dialog*; a test passes its own) and take it as the voice."""
        source = self.voice_source
        start = (source.text, source.speaker, source.speed) if source.kind == "text" and source.text else None
        dialog = dialog if dialog is not None else SpeakDialog(SPOKEN, self.settings, self, start=start)
        if not dialog.exec():
            return False
        if not self.open_voice(dialog.target):
            return False
        spoken = getattr(dialog, "spoken", None)
        if spoken is not None:
            self.voice_source.text, self.voice_source.speaker, self.voice_source.speed = spoken
        return True

    def remove_voice(self) -> None:
        self.voice = self.voice_path = None
        self.voice_name, self.voice_cut = "", False
        self.voice_source = Voice()
        self.voice_count += 1
        self.voice_label.setText(NO_VOICE)
        self.voice_view.set_sound(None)
        self.show_length()
        self.update_controls()

    # --- making, playing and saving ------------------------------------------------------------------------------
    def busy(self) -> bool:
        return self.job is not None

    def update_controls(self) -> None:
        free = not self.busy()
        for widget in (self.play_button, self.save_button, self.reset_button, self.try_button, self.open_button,
                       self.speak_button, self.open_project_button, self.save_project_button):
            widget.setEnabled(free)
        for widget in (self.remove_button, self.silence_button, self.copy_button):
            widget.setEnabled(free and self.voice is not None)
        self.sliders["voice_volume"].setEnabled(self.voice is not None)
        self.sliders["lead"].setEnabled(self.voice is not None)
        self.sliders["tail"].setEnabled(self.voice is not None)
        self.stop_button.setEnabled(self.player.playing())
        if free:
            playing = self.player.playing()
            self.state.set_status("Playing" if playing else "Ready", "info" if playing else "ok")

    def run(self, work, then, status: str) -> None:
        """Do *work* off the window's thread, then call *then* with what it returned. One at a time: the buttons
        that start work are off meanwhile. A failure goes to the status line."""
        def ended(result, error, job=None):
            if job is not None:
                job.wait()
                job.deleteLater()
            self.job = None
            self.update_controls()
            if error is not None:
                self.state.set_status("Failed", "bad", str(error))
                self.statusBar().showMessage(str(error))
            else:
                then(result)
        self.state.set_status(status, "info")
        if not self.threads:
            try:
                result, error = work(), None
            except Exception as failure:  # noqa: BLE001  (as Job does)
                result, error = None, failure
            ended(result, error)
            return
        job = self.job = Job(work, self)
        job.ended.connect(lambda result, error: ended(result, error, job))
        self.update_controls()
        job.start()

    def with_mix(self, then, status: str) -> None:
        """Call *then* with the mix of the window as it is now, made first when it is not the last one made."""
        pad, mix, voice = self.read_pad(), self.read_mix(), self.voice
        made_of = (self.voice_count, pad, mix)
        if self.result is not None and self.result_of == made_of:
            then(self.result)
            return
        def made(result: Result) -> None:
            self.result, self.result_of = result, made_of
            self.mix_view.set_sound(result.sound)
            turned = (f" It was turned down by {result.turned_down:.1f} dB, so nothing clips."
                      if result.turned_down else "")
            self.mix_label.setText(f"{result.seconds:.1f} s.{turned}")
            then(result)
        self.statusBar().showMessage("Making the mix…")
        self.run(lambda: mixer.render(pad, mix, voice), made, status)

    def play(self) -> None:
        if self.busy():
            return
        self.remember()
        self.player.stop()
        def play(result: Result) -> None:
            heard = self.player.play(audio.pcm(result.sound))
            self.statusBar().showMessage(f"Playing {result.seconds:.1f} s." if heard else NO_OUTPUT)
            self.update_controls()
        self.with_mix(play, "Making the mix")

    def try_background(self) -> None:
        """Play a few seconds of the background alone, at full volume."""
        if self.busy():
            return
        self.remember()
        self.player.stop()
        pad = self.read_pad()
        def play(sound: np.ndarray) -> None:
            heard = self.player.play(audio.pcm(sound))
            self.statusBar().showMessage(f"Playing {TRY_SECONDS} s of the background." if heard else NO_OUTPUT)
            self.update_controls()
        self.statusBar().showMessage("Making the background…")
        self.run(lambda: synth.render(pad, TRY_SECONDS) * mixer.fades(TRY_SECONDS * RATE, 1.0)[:, None], play,
                 "Making the background")

    def stop(self) -> None:
        self.player.stop()
        self.update_controls()

    def save_dir(self) -> Path:
        default = Path(QStandardPaths.writableLocation(QStandardPaths.StandardLocation.MusicLocation) or Path.home())
        if self.settings is not None:
            return Path(str(self.settings.value(SAVE_DIR_KEY, str(default))))
        return default

    def save_format(self) -> str:
        chosen = str(self.settings.value(FORMAT_KEY, DEFAULT_FORMAT)) if self.settings is not None else DEFAULT_FORMAT
        return chosen if chosen in FILTERS else DEFAULT_FORMAT

    def save(self, path: Path | None = None) -> Path | None:
        """Write the mix as it is now to *path*, or to the file chosen in the dialog; None when canceled. The file
        is there once the status line says Saved."""
        if self.busy():
            return None
        path = self.save_target(path, "Save the mix", "remix")
        if path is None:
            return None
        self.remember()
        def write(result: Result) -> None:
            self.statusBar().showMessage(f"Saving {path.name}…")
            self.run(lambda: audio.save(path, result.sound), lambda _none: self.statusBar().showMessage(
                f"Saved {path}"), "Saving")
        self.with_mix(write, "Making the mix")
        return path

    def save_target(self, path: Path | None, title: str, stem: str) -> Path | None:
        """The file to write: *path*, or the one chosen in the dialog *title*, which offers *stem* in the last
        format. None when canceled or when the suffix is no format. The folder and the format are remembered."""
        if path is None:
            suffix = self.save_format()
            filters = ";;".join([FILTERS[suffix], *(f for s, f in FILTERS.items() if s != suffix)])
            chosen, used = QFileDialog.getSaveFileName(self, title, str(self.save_dir() / f"{stem}{suffix}"), filters)
            if not chosen:
                return None
            path = Path(chosen)
            if path.suffix.lower() not in FORMATS:  # no suffix typed: the one of the chosen filter
                path = path.with_name(path.name + next((s for s, f in FILTERS.items() if f == used), suffix))
        if path.suffix.lower() not in FORMATS:
            self.statusBar().showMessage(f"Unknown format {path.suffix}. Use {', '.join(FORMATS)}.")
            return None
        if self.settings is not None:
            self.settings.setValue(SAVE_DIR_KEY, str(path.parent))
            self.settings.setValue(FORMAT_KEY, path.suffix.lower())
        return path

    def save_voice(self, path: Path | None = None) -> Path | None:
        """Write the voice alone, as it is now, to *path* or to the file chosen in the dialog; None when canceled.
        Never over the voice's own file: a copy leaves that as it is."""
        if self.busy() or self.voice is None:
            return None
        stem = "voice" if self.voice_path in (None, SPOKEN) else self.voice_path.stem
        path = self.save_target(path, "Save a copy of the voice", f"{stem}-copy")
        if path is None:
            return None
        if self.voice_path is not None and path.resolve() == self.voice_path.resolve():
            self.statusBar().showMessage(f"{path.name} is the voice's own file. Choose another name for the copy.")
            return None
        voice = self.voice
        self.statusBar().showMessage(f"Saving {path.name}…")
        self.run(lambda: audio.save(path, voice), lambda _none: self.statusBar().showMessage(f"Saved {path}"),
                 "Saving")
        return path

    # --- projects -------------------------------------------------------------------------------------------------
    def set_project_name(self, name: str) -> None:
        """*name* as the project open: in the title and under Save project."""
        self.project_name = name
        self.setWindowTitle(f"{APP_NAME}: {name}" if name else APP_NAME)
        caption = self.save_project_button.caption
        caption.setText(caption.fontMetrics().elidedText(name or NEW_PROJECT, Qt.TextElideMode.ElideRight,
                                                         self.save_project_button.minimumWidth() - 24))

    def current_project(self) -> Project:
        return Project(synth.to_values(self.read_pad()), mixer.to_values(self.read_mix()),
                       self.silence_box.currentText(), Voice(**asdict(self.voice_source)))

    def save_project(self, name: str | None = None) -> bool:
        """The remix as the project *name*: the one open, or asked for the first time. A name another project has
        is replaced only after a question. False when nothing was saved."""
        if self.busy():
            return False
        if name is None:
            name = self.project_name
        if not name:
            name, ok = QInputDialog.getText(self, "Save project", "The project's name:")
            if not ok:
                return False
        try:
            name = projects.check_name(name)
        except ValueError as error:
            self.statusBar().showMessage(str(error))
            return False
        if name != self.project_name and (self.projects / name / projects.FILE).is_file():
            answer = QMessageBox.question(self, APP_NAME, f"A project named {name} exists already. Replace it?")
            if answer != QMessageBox.StandardButton.Yes:
                return False
        try:
            projects.save(self.projects, name, self.current_project(), self.voice)
        except (OSError, AudioError) as error:
            self.statusBar().showMessage(f"The project could not be saved: {error}")
            return False
        self.set_project_name(name)
        self.remember()
        self.statusBar().showMessage(f"Saved the project {name}.")
        return True

    def open_project(self, name: str | None = None, dialog: ProjectDialog | None = None) -> bool:
        """The project *name*, or the one chosen in the dialog: its voice, background, mix and silence level.
        False when none was opened."""
        if self.busy():
            return False
        if name is None:
            dialog = dialog if dialog is not None else ProjectDialog(self.projects, self)
            if not dialog.exec() or not dialog.chosen:
                return False
            name = dialog.chosen
        try:
            project, voice = projects.load(self.projects, name)
        except AudioError as error:
            self.statusBar().showMessage(str(error))
            return False
        self.player.stop()
        self.show_pad(synth.from_values(project.pad))
        if self.silence_box.findText(project.silence) >= 0:
            self.silence_box.setCurrentText(project.silence)
        self.voice_source = project.voice
        if voice is None:
            self.remove_voice()
        else:
            self.voice_path = self.projects / name / projects.VOICE
            self.voice_cut = project.voice.cut
            self.voice_name = self.source_name()
            self.show_voice(voice)
        self.show_mix(mixer.from_values(project.mix))
        self.set_project_name(name)
        self.remember()
        self.statusBar().showMessage(f"Opened the project {name}, saved {project.saved}.")
        return True

    def closeEvent(self, event: QCloseEvent) -> None:  # noqa: N802 (Qt override)
        self.remember()
        self.player.close()
        if self.job is not None:
            self.job.wait()
        event.accept()


__all__ = ["ABOUT", "CUSTOM", "DEFAULT_FORMAT", "FILTERS", "FORMAT_KEY", "MIX_GROUP", "NO_OUTPUT", "NO_VOICE",
           "NEW_PROJECT", "OPEN_DIR_KEY", "PAD_GROUP", "PROJECT_KEY", "SAVE_DIR_KEY", "SILENCE_KEY", "SOURCE_KEY",
           "SPOKEN", "TRY_SECONDS", "VOICE_KEY", "Job", "MainWindow", "ProjectDialog", "WaveView"]
