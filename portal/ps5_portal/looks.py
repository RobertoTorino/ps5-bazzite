# SPDX-License-Identifier: GPL-3.0-or-later
"""How the portal draws its pictures: the wallpaper behind the view, an app's icon grayed (not installed), and the
portal's own colors of the theme it shows. Without a wallpaper, a theme with waves draws its lines behind the view
(core's waves.py; owner, 14-12-2026: only with no wallpaper, and only here, not in the apps)."""

from __future__ import annotations

from pathlib import Path

from PyQt6.QtCore import QRect, Qt
from PyQt6.QtGui import QColor, QImage, QPainter, QPalette, QPixmap
from PyQt6.QtWidgets import QWidget

from ps5_core.drift import DriftSurface
from ps5_core.particles import ParticleSurface
from ps5_core.waves import WaveSurface
from ps5_core.theme import PORTAL_COLORS, PortalColors
from ps5_core.widgets import current_theme

VEIL = 60                       # % of the theme's window color over the wallpaper, so the text on it stays readable


def colors() -> PortalColors:
    """The portal's own colors (core's PORTAL_THEMES) in the theme it shows now."""
    return current_theme().portal or PORTAL_COLORS


def greyed(pixmap: QPixmap) -> QPixmap:
    """The icon of an app that is not installed: gray and faded, with its own transparency kept."""
    image = pixmap.toImage().convertToFormat(QImage.Format.Format_ARGB32)
    grey = image.convertToFormat(QImage.Format.Format_Grayscale8).convertToFormat(QImage.Format.Format_ARGB32)
    grey.setAlphaChannel(image.convertToFormat(QImage.Format.Format_Alpha8))
    out = QPixmap(pixmap.size())
    out.fill(Qt.GlobalColor.transparent)
    painter = QPainter(out)
    painter.setOpacity(0.45)
    painter.drawImage(0, 0, grey)
    painter.end()
    return out


class Backdrop(QWidget):
    """The window's background: the wallpaper, scaled to fill and cropped in the middle, under a veil of the theme's
    window color (*veil*, 0 to 100 %); without one, the window color, with the theme's waves on it when it has them
    and its falling or drifting particles when the Particles or the Particles II pill is on."""

    def __init__(self):
        super().__init__()
        self.picture = QPixmap()
        self.veil = VEIL
        self.waves = WaveSurface(self)                  # the theme's waves, if it has them
        self.particles = ParticleSurface(self)          # the theme's particles, if it has them and the pill is on
        self.particles_on = False
        self.drift = DriftSurface(self)                 # its particles that follow the controller (Particles II)
        self.drift_on = False

    def set_picture(self, path: Path | None) -> None:
        self.picture = QPixmap(str(path)) if path else QPixmap()
        self.waves.set_shown(self.picture.isNull())     # the waves only without a wallpaper
        self.particles.set_shown(self.particles_on and self.picture.isNull())     # the particles too
        self.drift.set_shown(self.drift_on and self.picture.isNull())
        self.update()

    def set_particles(self, on: bool) -> None:
        """The Particles pill's choice: the particles fall without a wallpaper, in a theme that has them."""
        self.particles_on = on
        self.particles.set_shown(on and self.picture.isNull())

    def set_drift(self, on: bool) -> None:
        """The Particles II pill's choice, as set_particles."""
        self.drift_on = on
        self.drift.set_shown(on and self.picture.isNull())

    def set_veil(self, percent: int) -> None:
        self.veil = percent
        self.update()

    def paintEvent(self, event) -> None:  # noqa: N802 (Qt override)
        if self.picture.isNull():
            return super().paintEvent(event)
        painter = QPainter(self)
        scaled = self.picture.scaled(self.size(), Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                                     Qt.TransformationMode.SmoothTransformation)
        x, y = (scaled.width() - self.width()) // 2, (scaled.height() - self.height()) // 2
        painter.drawPixmap(0, 0, scaled, x, y, self.width(), self.height())
        veil = QColor(self.palette().color(QPalette.ColorRole.Window))
        veil.setAlphaF(self.veil / 100)
        painter.fillRect(QRect(0, 0, self.width(), self.height()), veil)
        painter.end()
