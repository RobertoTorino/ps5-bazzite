# SPDX-License-Identifier: GPL-3.0-or-later
"""Small glowing particles that fall behind the portal's view, each with a smoky tail (theme.ParticleLook; owner,
14-12-2026: the Particles pill, in Gunmetal alone, without a wallpaper).

Each particle is a picture drawn once: its glowing head at the bottom and a tail of soft puffs above it, wider, fainter
and grayer going up, swaying a little. look.variants tails in two sizes, a far one and a near one. Each frame only
moves the particles and draws their pictures, so a frame costs about as much as the view's own painting.

ParticleSurface(widget) draws them on that one widget, under its own painting. Frames come look.fps a second, only
while its window has the focus. A game, another window or a minimize takes the focus and stops them, and the widget
keeps its last frame as a still picture, as the waves do (waves.py)."""

from __future__ import annotations

import math
import random
import time
from dataclasses import dataclass

from PyQt6.QtCore import QEvent, QObject, QPointF, Qt, QTimer
from PyQt6.QtGui import QColor, QImage, QPainter, QPixmap, QRadialGradient
from PyQt6.QtWidgets import QApplication, QWidget

from .theme import ParticleLook
from .widgets import current_theme

SPACING = 1.2           # px between the tail's puffs: closer than a puff is wide, so the tail shows no beads
STEP = 0.25             # s: the most a frame moves the particles on, after a pause


@dataclass
class Particle:
    x: float
    y: float
    picture: int        # which of the pictures: a variant in its size
    speed: float        # px a second
    alpha: float
    drift: float        # px sideways, at most
    phase: float
    rate: float         # how fast it drifts from side to side


def picture(look: ParticleLook, seed: int, scale: float) -> tuple[QPixmap, float]:
    """A particle's picture: its glowing head at the bottom, its smoky tail going up. Returns the picture and the
    head's height in it."""
    rnd = random.Random(seed)
    length = rnd.uniform(*look.tail) * scale
    glow = look.glow * scale
    width = int(2 * (glow + 6 * scale)) + 8
    height = int(length + 2 * glow) + 8
    image = QImage(width, height, QImage.Format.Format_ARGB32_Premultiplied)
    image.fill(Qt.GlobalColor.transparent)
    painter = QPainter(image)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setPen(Qt.PenStyle.NoPen)
    middle, head = width / 2, height - glow - 4
    phase, waves, sway = rnd.uniform(0, 2 * math.pi), rnd.uniform(1.0, 2.2), rnd.uniform(*look.sway) * scale
    near, far = QColor(look.head), QColor(look.smoke)
    steps = int(length / SPACING)
    for step in range(steps, 0, -1):                    # the tail, from its far end down to the head
        f = step / steps
        center = QPointF(middle + sway * f * math.sin(phase + waves * 2 * math.pi * f), head - f * length)
        radius = (look.puff[0] + look.puff[1] * f) * scale
        colour = QColor.fromRgbF(*(a * (1 - f) + b * f for a, b in zip(near.getRgbF()[:3], far.getRgbF()[:3])))
        gradient = QRadialGradient(center, radius)
        colour.setAlphaF(look.tail_alpha * (1 - f) ** 1.2)
        gradient.setColorAt(0, colour)
        colour.setAlphaF(0)
        gradient.setColorAt(1, colour)
        painter.setBrush(gradient)
        painter.drawEllipse(center, radius, radius)
    gradient = QRadialGradient(QPointF(middle, head), glow)     # the head: a hot core in an orange glow
    for stop, name, alpha in ((0, look.core, 1.0), (0.25, look.middle, 0.95), (0.5, look.head, 0.45),
                              (1, look.head, 0.0)):
        colour = QColor(name)
        colour.setAlphaF(alpha)
        gradient.setColorAt(stop, colour)
    painter.setBrush(gradient)
    painter.drawEllipse(QPointF(middle, head), glow, glow)
    painter.end()
    return QPixmap.fromImage(image), head


class ParticleSurface(QObject):
    """The particles of the theme the widgets draw with, on *widget*, under its own painting. They show only after
    set_shown(True), as the portal's Particles pill does without a wallpaper."""

    def __init__(self, widget: QWidget, seed: int = 0):
        super().__init__(widget)
        self.widget = widget
        self.shown = False
        self.random = random.Random(seed)
        self.particles: list[Particle] = []
        self.pictures: dict[ParticleLook, list[tuple[QPixmap, float]]] = {}
        self.clock = 0.0                        # seconds the particles have moved, only while the window was active
        self.last = time.monotonic()
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        widget.installEventFilter(self)
        app = QApplication.instance()
        if app is not None:
            app.focusWindowChanged.connect(self.refresh)

    def look(self) -> ParticleLook | None:
        """The particles to draw: the theme's, while shown."""
        return current_theme().particles if self.shown else None

    def set_shown(self, on: bool) -> None:
        self.shown = on
        self.refresh()
        self.widget.update()

    def pictures_for(self, look: ParticleLook) -> list[tuple[QPixmap, float]]:
        """The look's pictures, each variant far and near, made once."""
        if look not in self.pictures:
            self.pictures[look] = [picture(look, seed, size) for seed in range(look.variants) for size in look.sizes]
        return self.pictures[look]

    def spawn(self, look: ParticleLook, top: bool) -> Particle:
        """A new particle: at the top, or anywhere when the view fills up. A near one is bigger, faster and
        brighter."""
        near = self.random.random()

        def between(pair: tuple[float, float]) -> float:
            return pair[0] + near * (pair[1] - pair[0])

        return Particle(x=self.random.uniform(0, self.widget.width()),
                        y=-look.glow if top else self.random.uniform(0, self.widget.height()),
                        picture=self.random.randrange(look.variants) * 2 + (near > 0.5),
                        speed=between(look.speed), alpha=between(look.opacity),
                        drift=self.random.uniform(*look.drift), phase=self.random.uniform(0, 2 * math.pi),
                        rate=self.random.uniform(0.3, 0.8))

    def move(self, look: ParticleLook, seconds: float) -> None:
        """The particles *seconds* further down; one that has left the bottom starts again at the top. The view
        holds one particle for each look.density px²."""
        pictures = self.pictures_for(look)
        wanted = max(8, self.widget.width() * self.widget.height() // look.density)
        del self.particles[wanted:]
        while len(self.particles) < wanted:
            self.particles.append(self.spawn(look, top=False))
        for index, particle in enumerate(self.particles):
            particle.y += particle.speed * seconds
            if particle.y - pictures[particle.picture][1] > self.widget.height():
                self.particles[index] = self.spawn(look, top=True)

    def eventFilter(self, obj: QObject, event: QEvent) -> bool:  # noqa: N802 (Qt override)
        if event.type() == QEvent.Type.Paint:
            look = self.look()
            if look is not None:
                if not self.timer.isActive():   # from a theme with the same palette no PaletteChange comes
                    self.refresh()
                if not self.particles:
                    self.move(look, 0)
                self.draw(look)
        elif event.type() == QEvent.Type.PaletteChange:     # another theme (switch_theme): frames, or none
            self.refresh()
        return False

    def draw(self, look: ParticleLook) -> None:
        pictures = self.pictures_for(look)
        painter = QPainter(self.widget)
        for particle in self.particles:
            pixmap, head = pictures[particle.picture]
            x = particle.x + particle.drift * math.sin(particle.phase + particle.rate * self.clock)
            painter.setOpacity(particle.alpha)
            painter.drawPixmap(QPointF(x - pixmap.width() / 2, particle.y - head), pixmap)
        painter.end()

    def tick(self) -> None:
        """The next frame; none once the window lost the focus or the particles are gone."""
        now = time.monotonic()
        seconds = min(now - self.last, STEP)
        self.last = now
        look = self.look()
        if look is None or not self.widget.window().isActiveWindow():
            self.timer.stop()
            return
        self.clock += seconds
        self.move(look, seconds)
        self.widget.update()

    def refresh(self, *_) -> None:
        """Frames while the widget's window has the focus and the particles are shown; the still picture
        otherwise."""
        look = self.look()
        if look is None or not self.widget.window().isActiveWindow():
            self.timer.stop()
        elif not self.timer.isActive():
            self.last = time.monotonic()
            self.timer.start(1000 // look.fps)
