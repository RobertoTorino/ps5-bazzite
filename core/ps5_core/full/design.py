# SPDX-License-Identifier: GPL-3.0-or-later
"""The view's sizes, the portal's own (its design.py), so the two look alike on a TV. A size is in px on a window
FULL_HEIGHT high or higher; a lower window draws the view smaller, down to SMALLEST. The colors are core's: its BLACK
theme, and its orange for what has the focus or is chosen (owner, 19-12-2026)."""

from typing import NamedTuple

FULL_HEIGHT, SMALLEST = 1000, 0.68

MARGIN, MARGIN_TOP, MARGIN_BOTTOM = 48, 28, 20
ROW_GAP = 16
TITLE_FONT, STATUS_FONT, KEYS_FONT, MESSAGE_FONT = 44, 22, 24, 20

SYMBOL_PX, GLYPH_PX, SYMBOL_GAP, SYMBOL_RADIUS = 78, 56, 6, 16
BATTERY_W, BATTERY_H, BATTERY_FONT = 58, 84, 17

# A game's box: as high as a tile of the portal, as wide as two of them and the gap between them
TILE_W, TILE_H, GAP = 244, 270, 20
BOX_RADIUS = 22


class Box(NamedTuple):
    w: int
    h: int
    icon: int
    left: int                           # of the icon, and the room right of the text
    gap: int                            # between the icon and the text
    name: int                           # the fonts
    source: int
    state: bool = True                  # whether the line with the game's state is in it


BOX = Box(2 * TILE_W + GAP, TILE_H, 184, 28, 24, 26, 20)
BOX_MEDIUM = Box(440, 220, 150, 24, 22, 25, 20)         # over a page that needs the room
BOX_SMALL = Box(430, 92, 64, 16, 16, 21, 17, state=False)

PAGE_W, PAGE_H, PAGE_FONT = 190, 64, 28                 # the button that opens a page

# The cards with values (cards.py), and the row of a list that is checked or not
CARD_GAP = 12
CARD_FONT, CARD_GROUP, CARD_NAME, CARD_VALUE = 25, 26, 20, 30
CHECK_H, CHECK_BOX, CHECK_GAP = 70, 34, 8
CHECK_FONT, CHECK_SMALL = 26, 21

# What opens over the view, to be read from the couch (owner, 19-12-2026)
POPUP_FONT, POPUP_TITLE, POPUP_CAPTION = 30, 42, 22
POPUP_WIDTH = 900                                       # the widest text of an info symbol or a tooltip
POPUP_ROW, POPUP_GLYPH, POPUP_RADIUS, POPUP_ROW_RADIUS = 68, 40, 18, 12
POPUP_BUTTON_W = 220
POPUP_PICTURE = 1400, 640                               # the preview of Print
