# SPDX-License-Identifier: GPL-3.0-or-later
"""Glowing particles in different sizes that drift behind the portal's view and follow the controller's motion
(theme.DriftLook; owner, 16-12-2026: the Particles II pill, in Gunmetal alone, without a wallpaper).

Each size is a picture drawn once. A frame moves the particles and draws their pictures. At rest they drift slowly,
each its own way. Turning the controller pushes them all the same way, tilting it up or down too, and rolling it
turns them around the middle. A big particle is near and moves the most, a small one is far. The push fades after
the controller stops. One that leaves the view comes back at the other side.

DriftSurface(widget) is a ParticleSurface (particles.py): its frames come only while its window has the focus, so a
game stops them, and the widget keeps its last frame as a still picture. *motion* says how fast the controller turns;
it is asked once a frame, so nobody reads the sensor while the particles stand still."""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass

from PyQt6.QtCore import QPointF, Qt
from PyQt6.QtGui import QColor, QImage, QPainter, QPixmap, QRadialGradient
from PyQt6.QtWidgets import QWidget

from .particles import ParticleSurface
from .theme import DriftLook
from .widgets import current_theme

STILL = (0.0, 0.0, 0.0)     # a controller at rest, or none with a motion sensor


@dataclass
class Drifter:
    x: float
    y: float
    size: int           # which of the look's sizes
    near: float         # how much it follows the controller: 1 for the biggest
    dx: float           # px a second of its own
    dy: float
    alpha: float
    phase: float        # of its slow twinkle


def picture(look: DriftLook, radius: float) -> QPixmap:
    """A particle of *radius*: a small one has a hot core in a wide glow, a big one is a soft disc."""
    small = radius < look.soft
    glow = radius * (look.glow if small else look.soft_glow)
    side = int(2 * glow) + 4
    image = QImage(side, side, QImage.Format.Format_ARGB32_Premultiplied)
    image.fill(Qt.GlobalColor.transparent)
    painter = QPainter(image)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setPen(Qt.PenStyle.NoPen)
    center = QPointF(side / 2, side / 2)
    gradient = QRadialGradient(center, glow)
    stops = ((0, look.core, 1.0), (0.25, look.middle, 0.95), (0.5, look.head, 0.5), (1, look.head, 0.0)) if small \
        else ((0, look.middle, 0.75), (0.45, look.head, 0.6), (0.8, look.head, 0.3), (1, look.head, 0.0))
    for stop, name, alpha in stops:
        colour = QColor(name)
        colour.setAlphaF(alpha)
        gradient.setColorAt(stop, colour)
    painter.setBrush(gradient)
    painter.drawEllipse(center, glow, glow)
    painter.end()
    return QPixmap.fromImage(image)


class DriftSurface(ParticleSurface):
    """The drifting particles of the theme the widgets draw with, on *widget*, under its own painting. They show only
    after set_shown(True), as the portal's Particles II pill does without a wallpaper. *motion* returns the
    controller's pitch, yaw and roll in radians a second, as SDL gives them: counterclockwise is positive."""

    def __init__(self, widget: QWidget, seed: int = 0, motion: Callable[[], tuple[float, float, float]] | None = None):
        super().__init__(widget, seed)
        self.motion = motion
        self.push = list(STILL)                 # the turn the particles still follow, fading after it

    def look(self) -> DriftLook | None:
        return current_theme().drift if self.shown else None

    def pictures_for(self, look: DriftLook) -> list[QPixmap]:
        if look not in self.pictures:
            self.pictures[look] = [picture(look, radius) for radius, _share in look.sizes]
        return self.pictures[look]

    def spawn(self, look: DriftLook) -> Drifter:
        """A new particle anywhere on the view. A big one is nearer and fainter."""
        last = len(look.sizes) - 1
        size = self.random.choices(range(last + 1), [share for _radius, share in look.sizes])[0]
        way, speed = self.random.uniform(0, 2 * math.pi), self.random.uniform(*look.speed)
        return Drifter(x=self.random.uniform(0, self.widget.width()), y=self.random.uniform(0, self.widget.height()),
                       size=size, near=look.far + (1 - look.far) * size / last,
                       dx=speed * math.cos(way), dy=speed * math.sin(way),
                       alpha=self.random.uniform(*look.opacity) * (1 - look.fade * size / last),
                       phase=self.random.uniform(0, 2 * math.pi))

    def follow(self, look: DriftLook, seconds: float) -> tuple[float, float, float]:
        """The push after *seconds*: a faster turn of the controller takes over at once, a slower one lets the push
        fade."""
        turn = self.motion() if self.motion is not None else STILL
        keep = math.exp(-look.friction * seconds)
        for axis, speed in enumerate(turn):
            faded = self.push[axis] * keep
            self.push[axis] = speed if abs(speed) > max(look.least, abs(faded)) else faded
        return tuple(self.push)

    def move(self, look: DriftLook, seconds: float) -> None:
        """The particles *seconds* further. The view holds one for each look.density px²."""
        width, height = self.widget.width(), self.widget.height()
        wanted = max(20, width * height // look.density)
        del self.particles[wanted:]
        while len(self.particles) < wanted:
            self.particles.append(self.spawn(look))
        pitch, yaw, roll = self.follow(look, seconds)
        room = 2 * look.sizes[-1][0]            # past an edge before one comes back at the other: out of sight
        for p in self.particles:
            x, y = p.x - width / 2, p.y - height / 2
            p.x += (p.dx + p.near * (roll * look.roll * y - yaw * look.gain)) * seconds
            p.y += (p.dy - p.near * (roll * look.roll * x + pitch * look.gain)) * seconds
            p.x = (p.x + room) % (width + 2 * room) - room
            p.y = (p.y + room) % (height + 2 * room) - room

    def draw(self, look: DriftLook) -> None:
        pictures = self.pictures_for(look)
        painter = QPainter(self.widget)
        for p in self.particles:
            pixmap = pictures[p.size]
            painter.setOpacity(p.alpha * (0.8 + 0.2 * math.sin(p.phase + self.clock)))
            painter.drawPixmap(QPointF(p.x - pixmap.width() / 2, p.y - pixmap.height() / 2), pixmap)
        painter.end()
