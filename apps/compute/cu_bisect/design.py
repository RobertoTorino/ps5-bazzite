# SPDX-License-Identifier: GPL-3.0-or-later
"""CU Unlock's own trial design (owner, 02-12-2026): a black background and silver text, in this app only. It builds
on core's theme.py. This module takes its look and puts the black theme in place of the chosen one.
The state colors, the font and the logo stay the suite's. The share window takes the same colors (share.py).
Owner, 03-12-2026: the lines #333333, and the round symbols in the background's color with silver text and a thin
line."""

from __future__ import annotations

from PyQt6.QtWidgets import QApplication

from ps5_core import theme
from ps5_core.theme import (  # noqa: F401 (the state colors and the font, as theme.py has them)
    BLUE, GREEN, GREY, ORANGE, PURPLE, RED, YELLOW, Theme, header_font,
)

from . import share

BLACK = Theme("Black", True, window=share.WINDOW, base="#050505", alt="#0c0c0c", text=share.TEXT,
              button="#1a1a1a", button_low="#0a0a0a", edge=share.EDGE, accent="#a8a9ad", accent_text="#000000",
              outline=share.TEXT, menu=share.WINDOW)        # a black menu, a right-click one too

ACCENT = BLACK.accent
SYMBOL, SYMBOL_TEXT, SYMBOL_EDGE = share.WINDOW, share.TEXT, share.EDGE    # the round symbols (InfoButton and others)
OUTLINE = theme.outline(BLACK)
HOVER_STYLESHEET = (
    "QPushButton:hover, QCheckBox:hover, QComboBox:hover, QSpinBox:hover, QLineEdit:hover {"
    f"  border: 1px solid {OUTLINE};"
    "   border-radius: 6px;"
    "}"
)


def muted(design: Theme = BLACK) -> str:
    return theme.muted(design)


def surface_style(colour: str | None = None, selector: str = "QFrame", radius: int = 8,
                  design: Theme = BLACK) -> str:
    return theme.surface_style(colour, selector, radius, design)


def apply_theme(app: QApplication, extra: str = "", design: Theme = BLACK) -> None:
    theme.apply_theme(app, extra, design)
