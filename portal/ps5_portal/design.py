# SPDX-License-Identifier: GPL-3.0-or-later
"""The portal's default design: every size and font of its view in one place (owner, 05-12-2026: one default design
for the apps and one for the portal, so a new portal is quick to start and its design is changed and tested in one
place). Its colors are core's PORTAL_THEMES (ps5_core.theme); the apps' design is core's THEMES.

A size is in px on a window FULL_HEIGHT high or higher. A lower window draws the view at its scale, down to SMALLEST.
A font or a line that must stay readable on a handheld's screen has a least size too (Size.least). The shapes drawn
inside the batteries and the glyphs stay with their drawings (BatteryMark.paintEvent, glyphs.py)."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Size:
    """A size in px at full size, never below *least* at a smaller scale."""

    full: int
    least: int = 0

    def at(self, scale: float) -> int:
        return max(self.least, round(self.full * scale))


# The scale
FULL_HEIGHT = 1000              # a window this high or higher is drawn at full size, a lower one smaller
SMALLEST = 0.68                 # 1280 x 720, the screen of a handheld, is about this
SYMBOL_SMALLEST = 0.5           # the row's symbols on a narrow screen: never smaller than this part of their size

# The window
MARGIN = 48                     # left and right
MARGIN_TOP, MARGIN_BOTTOM = 28, 20  # over the header and under the keys' line
ROW_GAP = 16                    # between the header, the status, the symbols, the strip, the tiles and the keys' line
HEADER_GAP = 12                 # between the title and ☰, and between the parts of the title row

# The header: the title, the line under it and the boxes beside it
TITLE_FONT = Size(44)           # the suite's name
HINT_FONT = Size(18, 13)        # the line under the title: what the open category is for
BOX_FONT = Size(14, 11)         # the orange stage box and the white installed box beside the title
BOX_RADIUS = 6                  # the boxes' corners
BOX_PAD = (2, 8)                # top and bottom, left and right
INFO_SIZE, INFO_SIDE = 22, 24   # the "i" beside the title before its first set_side; then as high as the stage's box
INFO_RADIUS = 0.26              # of the "i"'s side: its corners
INFO_FONT = 0.72                # of the "i"'s side: its letter
BANNER_FONT = Size(16, 12)      # the orange line of a portal from a checkout, over the header
BANNER_PAD = (6, 10)            # not scaled
RESTART_FONT = 16               # the title row's restart button, not scaled

# The status over the symbols
STATUS_FONT = Size(22, 14)      # the weather, the loads and the clock
STATUS_GAP = 8                  # between the weather's symbol, its text and the rest of the line
PLACE_W = 220                   # the weather's place name in the status: at most this wide, else it ends in …

# The row of symbols
SYMBOL_PX = 78                  # a header symbol (owner, 05-11-2026): a square this large, its glyph GLYPH_PX
SYMBOL_GAP = 6                  # between the row's symbols (owner, 25-11-2026: a compacter row, for Discord)
GLYPH_PX = 56                   # the glyph inside a symbol
SYMBOL_RADIUS = 16              # the frame with the focus or under the mouse
BADGE_FONT = Size(15, 11)       # the figure on a symbol's corner
BADGE_PAD = (2, 10)             # around the figure: in height and in width

# A device's battery in the header (owner, 22-11-2026): upright, its level under it
BATTERY_W, BATTERY_H = 58, 84   # the battery with its level under it
BATTERY_FONT = Size(17, 10)     # the level, as 82%

# The updates' notice beside the installed count, and the orange banner beside the category strip
NOTICE_FONT = Size(18, 13)      # the notice of updates, as 1 update
NOTICE_RADIUS = 8               # the notice's and the banner's frame
NOTICE_PAD = (4, 10)            # around the notice: top and bottom, left and right
UPDATE_FONT = Size(18, 13)      # the banner of a newer portal
UPDATE_PAD = (4, 14)            # around the banner: top and bottom, left and right

# The category strip
TAB_FONT = Size(24, 15)         # a category's name
TAB_PAD = (10, 26)              # around a category's name: top and bottom, left and right
TAB_RADIUS = 10                 # the corners of the open category's frame
TAB_EDGE = Size(2, 1)           # the white frame of the open category
TAB_GAP = 6                     # between the tabs, not scaled

# The tiles
TILE_W, TILE_H = 244, 294       # the state under the name about half as far from it as before (owner, 02-12-2026)
ICON_PX = 184                   # the icon on a tile
GAP = 20                        # between the tiles
TILE_RADIUS = 22                # the frame with the focus or under the mouse
ICON_TOP = 18                   # the icon's distance from the tile's top
UPDATE_DOT = 28                 # the orange dot of an update on the icon
REINSTALL_BADGE = 36            # the circle of a reinstall on the icon
NAME_FONT = Size(22, 15)        # the app's name on its tile
NAME_GAP, NAME_H = 12, 56       # the name under the icon: its distance from it and its room (two lines)
STATE_FONT = Size(15, 12)       # the state under the name, as Update
STATE_BOTTOM, STATE_H = 38, 24  # the state's line: its distance from the tile's bottom and its height

# The Settings page
PILL_W = 300                    # a pill on the Settings page: a rounded rectangle (owner, 01-11-2026) as wide as an
                                # emulator manager's pill (owner, 04-12-2026)
PILL_MIN_H = 64                 # the least height of a pill
PILL_RADIUS = 16                # a pill's corners
PILL_ALPHA = 150                # a pill that is not active (no focus, no mouse) shows the wallpaper through it
PILL_PAD = 6                    # around a pill's value and caption
PILL_VALUE_FONT = Size(22, 14)  # a pill's value
PILL_CAPTION_FONT = Size(13, 11)  # a pill's caption under its value
SETTING_H = 84                  # a pill on the Settings page: its value and its caption, this high (owner, 04-12-2026)
SETTING_COLUMNS = 5             # the Settings page's pills in rows of this many (owner, 04-12-2026)
SETTING_GAPS = (24, 14)         # between the pills: across and down
SETTINGS_GAP = 16               # between the Settings heading and the pills

# The line at the bottom that says what the keys do
KEYS_FONT = Size(24, 16)        # what the keys and the buttons do

# The intro: its parts as a share of the screen
LOGO_SHARE = 0.26               # the intro's icon: this part of the screen's shorter side
INTRO_NAME = (0.055, 18)        # the suite's name: this part of the screen's height, at least this many px
INTRO_BANNER_FONT = (0.03, 14)  # the update banner on the intro

# The Sys info window and the Portal Tour
VALUE_PX = 300                  # a value in the Sys info window wraps beyond this width
SECTION_GAP = 8                 # over a Sys info section's heading, but the first
TOUR_HINT_FONT, TOUR_HINT_PAD = 16, 8     # the keys' line under the Portal Tour

# The Wallpaper picker
PREVIEW_SIZE = (640, 360)       # the preview of a picture: 16:9
STEP_BUTTON = 56                # the width of ◀ and ▶
