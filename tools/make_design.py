#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Write DESIGN.md: every color of the suite, where it is defined and what it is for:

    python3 tools/make_design.py            # write DESIGN.md and its samples in design/colors/
    python3 tools/make_design.py --check    # only list what is out of date; exit 1 when anything is

A text color shows a sample sentence, any other color a block, each an SVG in design/colors/; a sample no
color uses any more is removed. The listing is the data below: change it here and run the script, not DESIGN.md
itself. The wiki's stylesheet is compared with its listing (STYLESHEETS): a color in the stylesheet that the
listing lacks, or a listed color the stylesheet no longer has, is reported by --check and by tools/tests."""

from __future__ import annotations

import argparse
import re
import sys
import textwrap
from pathlib import Path

import design_icons                    # DESIGN.md's Icons, read from the repository

S = ("The PS5 Bazzite Suite: tools for the PlayStation 5 running Bazzite, each one a tile in the portal, built "
     "the same way, in the same colors, and released together.")
ROOT = Path(__file__).resolve().parent.parent
SPDX = "<!-- SPDX-License-Identifier: GPL-3.0-or-later -->\n"   # every file opens with it (tools/tests/test_spdx.py)
COLORS = "design/colors"                # beside DESIGN.md (owner, 28-10-2026)
DARK, LIGHT = "#22262a", "#eceef0"      # the backdrops: Gunmetal's and Silver's fields
FILES: dict[str, str] = {}              # what build() writes: path in the checkout -> text


def luminance(hex_):
    def channel(c):
        c = int(c, 16) / 255
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (channel(hex_[i:i + 2]) for i in (1, 3, 5))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    la, lb = sorted((luminance(a), luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def write(name, svg):
    FILES[f"{COLORS}/{name}"] = svg
    return f"{COLORS}/{name}"


def text_svg(hex_):
    backdrop = DARK if contrast(hex_, DARK) >= contrast(hex_, LIGHT) else LIGHT
    lines = textwrap.wrap(S, 74)
    width, height = 600, 16 + 20 * len(lines)
    spans = "".join(f'<tspan x="12" dy="{20 if i else 0}">{line}</tspan>' for i, line in enumerate(lines))
    return write(f"text-{hex_[1:]}.svg",
                 SPDX + f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
                 f'viewBox="0 0 {width} {height}">\n'
                 f'  <rect width="{width}" height="{height}" rx="6" fill="{backdrop}"/>\n'
                 f'  <text x="12" y="25" fill="{hex_}" font-family="Inter, Segoe UI, Helvetica, Arial, sans-serif" '
                 f'font-size="14">{spans}</text>\n'
                 f'</svg>\n')


def block_svg(hex_):
    colour, alpha = hex_[:7], int(hex_[7:9], 16) / 255 if len(hex_) == 9 else None
    fill = f'<rect width="64" height="24" fill="{colour}"/>'
    checker = ""
    if alpha is not None:       # a translucent color over a checkerboard, so its opacity shows
        checker = ('  <defs><pattern id="c" width="8" height="8" patternUnits="userSpaceOnUse">'
                   '<rect width="8" height="8" fill="#ffffff"/><rect width="4" height="4" fill="#c4c8cd"/>'
                   '<rect x="4" y="4" width="4" height="4" fill="#c4c8cd"/></pattern></defs>\n'
                   '  <rect width="64" height="24" fill="url(#c)"/>\n')
        fill = f'<rect width="64" height="24" fill="{colour}" fill-opacity="{alpha:.3f}"/>'
    return write(f"block-{hex_[1:]}.svg",
                 SPDX + '<svg xmlns="http://www.w3.org/2000/svg" width="64" height="24" viewBox="0 0 64 24">\n'
                 f'{checker}  {fill}\n'
                 '  <rect x="0.5" y="0.5" width="63" height="23" fill="none" stroke="#808080" stroke-opacity="0.5"/>\n'
                 '</svg>\n')


def text(rows):
    out = []
    for hex_, use in rows:
        out.append(f"- `{hex_}` {use}\n\n  ![Sample text in {hex_}]({text_svg(hex_)})\n")
    return "\n".join(out)


def blocks(rows):
    out = ["| Color | Hex | Used for |", "| --- | --- | --- |"]
    for hex_, use in rows:
        out.append(f"| ![{hex_}]({block_svg(hex_)}) | `{hex_}` | {use} |")
    return "\n".join(out) + "\n"


THEMES = [
    ("Gunmetal (dark, the default)",
     [("#c0c0c0", "Text on every surface, silver as in Compute Units, in the apps and the portal."),
      ("#606060", "Muted text: hints, placeholders and disabled buttons. It mixes the text and window colors."),
      ("#ffffff", "Text on the accent (selected rows and items)."),
      ("#7e97ad", "Links.")],
     [("#000000", "Window and dialog background, and the selected tab. It is black, as in Compute Units."),
      ("#22262a", "Text fields, lists, tables, tooltips, progress bars and scroll bars."),
      ("#292d32", "Every other row of a list or table."),
      ("#1a1a1a", "The apps' pills and buttons, top of their sheen, as in Compute Units. Scroll bar handles use it too."),
      ("#0a0a0a", "The apps' pills and buttons, bottom of their sheen."),
      ("#4a5058", "The portal's pills and buttons, top of their sheen."),
      ("#3b4048", "The portal's pills and buttons, bottom of their sheen."),
      ("#222222", "Palette light, the apps' button face 30 % lighter."),
      ("#000000", "The apps' menus, a right-click menu too."),
      ("#333333", "A menu's edge and a round symbol's ring."),
      ("#14171a", "Borders and shadows."),
      ("#7e97ad", "Accent: selection, progress."),
      ("#c0c4c9", "Silver outline: the border under the mouse, with the focus and of the chosen tab or item "
                  "(owner, 05-11-2026).")]),
    ("Gunmetal Waves (dark)", [],
     [("#6a1b9a", "Three of the six wave lines and their glow, the logo's purple, drawn 90 % transparent."),
      ("#aa2bf6", "The bright line in the middle of a purple wave line, the purple 60 % lighter."),
      ("#ef6c00", "The other three wave lines and their glow, the suite's orange, drawn 90 % transparent."),
      ("#ffb97f", "The bright line in the middle of an orange wave line, the orange 60 % lighter.")],
     "Gunmetal's colors, with six slow wave lines behind the portal's main view (owner, 14-12-2026). The portal "
     "shows them only without a wallpaper. The apps look as in Gunmetal. The lines and their glow are `WAVES` in "
     "`core/ps5_core/theme.py`."),
    ("Gunmetal's particles", [],
     [("#ffd9b0", "The hot center of a falling particle's head."),
      ("#ffb97f", "The head's glow around that center."),
      ("#ef6c00", "The head's outer glow and the start of its tail, the suite's orange."),
      ("#5a3a2a", "The end of the tail, where the smoke turns gray-brown and fades.")],
     "The small orange particles that fall behind the portal's main view, with a tail of smoke (owner, "
     "14-12-2026). The **Particles** pill turns them on, in Gunmetal alone and only without a wallpaper. They are "
     "`PARTICLES` in `core/ps5_core/theme.py`."),
    ("Gunmetal's drifting particles", [],
     [("#ffd9b0", "The hot center of a small particle."),
      ("#ffb97f", "The glow around that center, and the middle of a big particle."),
      ("#ef6c00", "The outer glow of every particle, the suite's orange.")],
     "The orange particles in eight sizes that drift behind the portal's main view and follow the controller's "
     "motion (owner, 16-12-2026). Their radius goes from 1.6 to 30 px. The **Particles II** pill turns them on, in "
     "Gunmetal alone and only without a wallpaper. They are `DRIFT` in `core/ps5_core/theme.py`."),
    ("Silver (light)",
     [("#1e2226", "Text on every surface."),
      ("#7a7d81", "Muted text: versions, hints, placeholders, disabled buttons."),
      ("#ffffff", "Text on the accent."),
      ("#5f7f9c", "Links.")],
     [("#d5d8dc", "Window and dialog background; the selected tab."),
      ("#eceef0", "Text fields, lists, tables, tooltips, progress bars and scroll bars."),
      ("#e2e5e8", "Every other row of a list or table."),
      ("#eef0f2", "Button face, top of its sheen; scroll bar handles."),
      ("#c4c8cd", "Button face, bottom of its sheen."),
      ("#ffffff", "Palette light (the button face 30 % lighter)."),
      ("#8d9298", "Borders and shadows."),
      ("#5f7f9c", "Accent: selection, progress."),
      ("#7d8389", "Silver outline, darker on the light theme: the border under the mouse, with the focus and of "
                  "the chosen tab or item.")]),
    ("Warm (dark)",
     [("#c0c0c0", "Text on every surface, silver as in Compute Units, in the apps and the portal."),
      ("#606060", "Muted text: hints, placeholders and disabled buttons."),
      ("#1b1a18", "Text on the accent."),
      ("#b59a6e", "Links.")],
     [("#000000", "Window and dialog background, and the selected tab. It is black, as in Compute Units."),
      ("#292826", "Text fields, lists, tables, tooltips, progress bars and scroll bars."),
      ("#302e2b", "Every other row of a list or table."),
      ("#1a1a1a", "The apps' pills and buttons, top of their sheen, as in Compute Units. Scroll bar handles use it too."),
      ("#0a0a0a", "The apps' pills and buttons, bottom of their sheen."),
      ("#57534d", "The portal's pills and buttons, top of their sheen."),
      ("#45423d", "The portal's pills and buttons, bottom of their sheen."),
      ("#222222", "Palette light, the apps' button face 30 % lighter."),
      ("#000000", "The apps' menus, a right-click menu too."),
      ("#333333", "A menu's edge and a round symbol's ring."),
      ("#181716", "Borders and shadows."),
      ("#b59a6e", "Accent: selection, progress."),
      ("#c0c4c9", "Silver outline: the border under the mouse, with the focus and of the chosen tab or item "
                  "(owner, 05-11-2026).")]),
    ("Black (dark)",
     [("#c0c0c0", "Text on every surface."),
      ("#606060", "Muted text: hints, placeholders and disabled buttons."),
      ("#000000", "Text on the accent.")],
     [("#000000", "Window, dialog and menu background."),
      ("#050505", "Text fields, lists and tables."),
      ("#0c0c0c", "Every other row of a list or table."),
      ("#1a1a1a", "Pills and buttons, top of their sheen."),
      ("#0a0a0a", "Pills and buttons, bottom of their sheen."),
      ("#333333", "Borders, a menu's edge and a round symbol's ring."),
      ("#a8a9ad", "Accent: the chosen row."),
      ("#a0a0a0", "The frame of a check box. Qt draws it a bit darker than this."),
      ("#c0c0c0", "Silver outline: the border under the mouse, with the focus and of the open page's pill.")],
     "The black design of BC-250 CU Unlock for an app that stays black whatever theme is chosen (owner, 16-12-2026). It is "
     "no choice of the user's. PS5 Game Loader, PS5 Flight Recorder and PS5 Garbage Remover have it, with orange for the focus. It is `BLACK` in `core/ps5_core/theme.py`."),
]

STATE_TEXT = [
    ("#2e7d32", "Green: Passed, a valid entry."),
    ("#ef6c00", "Orange: Failed, errors and problems in every app and the portal. There is no red (owner, "
                "05-12-2026). Examples are the upscaler's problems and a folder that is missing."),
    ("#ffffff", "Bright text, the palette's BrightText. It is the text on the state colors."),
]
STATE_BLOCKS = [
    ("#2e7d32", "Green, ok: a state's edge or dot; an unlocked CU; a pressed controller button."),
    ("#ef6c00", "Orange, warn."),
    ("#ef6c00", "Orange, bad too: `RED` in `theme.py` is this orange. It also colors the bisect apps' Start over and "
                "**Clean up logs**."),
    ("#f57c00", "Those buttons under the pointer or pressed."),
    ("#1565c0", "Blue, info."),
    ("#3a3f4b", "Gray, neutral."),
    ("#6a1b9a", "Purple, the logo's purple."),
    ("#fdd835", "Yellow, running: never confused with a failed (orange) state."),
    ("#ef6c00", "Active: a toggle button while its state is on (core's `set_button_active`)."),
    ("#f57c00", "Active on hover."),
    ("#424242", "Off: a locked CU, a core without a state."),
    ("#1d4f91", "Steam artwork: the accent when an icon gives no bright color."),
]

WIKI_TEXT = [
    ("#ffffff", "Header, hero, cards and footer text; table headings; the stage pill; buttons on the dark and accent "
                "sections."),
    ("#ffffffb3", "Dimmed text on the main and the hover color: the search field's hint."),
    ("#a98bff", "Suite soft: links in the dark scheme; hover on the dark section; footer column headings."),
    ("#c9bfee", "Suite mist: card text and footer links."),
    ("#1e1340", "Suite deep: a button's text on hover in the dark and accent sections."),
]
WIKI_BLOCKS = [
    ("#5835ce", "Suite primary: Material's primary color, table headings, page icons, the hero and Get started "
                "gradients."),
    ("#7a5ce0", "Primary, light."),
    ("#4426a8", "Primary, dark."),
    ("#8a2be2", "Suite secondary: the accent (hover rings on linked images), the end of the gradients."),
    ("#8a2be21a", "The accent at 10 %."),
    ("#1e1340", "Suite deep: header and tabs, the hero's top, the Download button."),
    ("#120c22", "Suite ink: the dark section and the home page's footer."),
    ("#120c2273", "The shadow under the board and the controller at the top of the home page (45 %)."),
    ("#17141f", "Page background (the dark scheme)."),
    ("#8b4fd8", "The stage pill under the claim."),
    ("#ffffff", "Button background on hover in the dark and accent sections."),
    ("#ffffff1f", "Behind a link in the header under the pointer (12 %)."),
    ("#00000040", "The shadow under a button under the pointer (25 %)."),
    ("#00000059", "The strip with the notice at the bottom of the home page's footer (35 %)."),
]

NEXUS_APP_TEXT = [
    ("#c0c0c0", "Silver: the text, the title, the boxes' values and captions, the buttons, the tabs and the fields."),
    ("#010101", "Ink: text on the teal accent (a selected row)."),
]
NEXUS_APP_BLOCKS = [
    ("#010101", "Ink: the window, the header and the dialogs; the bottom of a button's or a box's sheen; every other "
                "row of a table."),
    ("#0f0f0f", "Main color: the fields, lists and tables; the top of a button's or a box's sheen."),
    ("#17b6a7", "Teal: the accent: the selection, the outline of a selected cell or a focused field, a button or "
                "pill under the pointer, the main action (Commit, Start new release, Retract), the progress bar."),
    ("#80808066", "Dimmed silver (40 %): the borders of the fields, boxes, tabs and buttons, and a box's neutral "
                  "edge."),
]
RULES = """## The rules

A design is recognizable by a few colors used the same way everywhere. A palette that holds every color does not
make it recognizable. The suite and the development apps each have their own design. Neither is carried over to the
other.

### PS5 Bazzite Suite

- **The identity** is the purple of the board icon and the wiki, `#5835ce` with `#8a2be2`. The logo's purple is
  `#6a1b9a`. The apps' Gunmetal theme is part of it too, steel gray with the steel-blue accent `#7e97ad`. The font
  is Inter, with heavy titles. Every app has the icon of its category.
- **One theme for every app** comes from `core/ps5_core/theme.py`. The user chooses Gunmetal, Gunmetal Waves,
  Silver or Warm. The theme gives the surfaces, text and accent below. A border that shows under the mouse, with
  the focus or on what is chosen is silver, never the accent (owner, 05-11-2026). The thin border of every tooltip is silver too (owner,
  07-11-2026). An app adds no surface or text color of its own.
- **One state family** is the same in every theme. A state is an edge or a dot on the theme's surface. The family
  has these colors:
  - green `#2e7d32` for ok
  - orange `#ef6c00` for warn
  - orange `#ef6c00` for bad too, since there is no red (owner, 05-12-2026)
  - red `#c62828`, `ALARM_RED` in `theme.py`, as the one exception (owner, 06-12-2026): the second step of a state
    that has two. These are a temperature from 90 °C in System Overlay and a battery at 10 % or less in PS5
    Controller Manager.
  - blue `#1565c0` for info
  - yellow `#fdd835` for running
  - gray `#3a3f4b` for neutral

  A header box or pill in the neutral state shows the blue as its edge (owner, 26-10-2026). It never shows the
  theme's dark edge color. The portal's pills are the exception (owner, 01-11-2026). They are rounded rectangles in a
  row. They take the theme's window color at 59 %, so the wallpaper shows through. An active pill is solid and framed
  in the silver outline. A button that deletes is the orange, and `#f57c00` when pressed. A toggled-on state is the
  orange too, `#f57c00` under the pointer.
- **Text in a state color sits on a dark surface** in the next lighter tint of the same hue. These are Material's 300
  tints:
  - orange `#ffb74d`, for errors too
  - green `#81c784`
  - blue `#64b5f6`
  - purple `#ce93d8`

  They are there because the state fills read poorly as text on the dark views. The log in the check app uses them.
  A second tint of a hue is a deviation.
- **Brand and hardware colors stay what they are.** These are:
  - PlayStation blue and the face-button colors in the PlayStation apps
  - the pure colors of the light bar and the color wheel in PS5 Controller Manager
  - a game's own artwork
  - the gaming blue `#0a55b0` of the gaming apps, in the emulator managers

  The gaming apps' icon has been a blue controller with circuits since 30-12-2026.
- **Anything else is a deviation.** Color families below lists each one with the app it is in. A new color goes
  into the family it belongs to, or it needs a reason here.

### The development apps

- **Nexus's design** is near-black ink `#010101`, silver text `#c0c0c0` and one teal `#17b6a7`. The teal is the
  icon's, and it colors every link, title and icon. Nothing else is used. A Nexus app takes Nexus's design (owner,
  26-10-2026). The font is Inter, with heavy titles.
- **The apps in `dev/`** have this design in their windows, and the Nexus icon. Nexus Release Tool is one of them.
  Their design comes from core's `nexus.py`, a theme for core's widgets. An app sets it with
  `create_app(theme=NEXUS)`. The theme has ink surfaces, silver text and the teal accent.
- **Their states**, such as the working tree and a build, use the apps' state family, since a build passes or fails
  there too. A failure stays red, `#c62828`, Nexus's own `RED` in `nexus.py`. Their info and refresh symbols stay
  filled in the teal.
"""

# The hues of the PS5 Bazzite Suite: every tint in use, what it is and why. kind: family, tint, brand, hardware,
# deviation. A deviation is a second color for a job the family already has a color for.
FAMILIES = [
    ("Red", [
        ("#c62828", "hardware", "Nexus's failure color and a line of Board Test's graphs. The apps and the portal "
                                "have no red, but for "
                                "`ALARM_RED`: a temperature from 90 °C in System Overlay and a battery at 10 % or "
                                "less in PS5 Controller Manager."),
        ("#e8505b", "brand", "PlayStation's circle, for PS5 Controller Manager's circle button and DatStation's circle "
                             "symbol."),
        ("#ff2020", "hardware", "The light bar's red. The color wheel's red is `#ff0000`."),
    ]),
    ("Orange and yellow", [
        ("#ef6c00", "family", "Warn and bad: failed, an error or a problem. The buttons that delete use it too, and a "
                              "toggle button while its state is on."),
        ("#f57c00", "family", "Those buttons pressed or under the pointer."),
        ("#fdd835", "family", "Running."),
        ("#ffb74d", "tint", "Orange text on a dark surface. The check app uses it for warnings and errors, the log, "
                            "in-game checks, history and scores. Compute Units and Cores and Threads use it for error "
                            "labels. SFTP Tools uses it for password advice not followed."),
        ("#ffb97f", "line", "The bright line in the middle of Gunmetal Waves' orange lines, the orange 60 % lighter."),
        ("#ffd9b0", "line", "The hot center of the particles in Gunmetal."),
        ("#ffd166", "brand", "DatStation's PS News symbol."),
        ("#ffd700", "brand", "PS5 PlayStation Quiz's gold: trophies and stars; `#c0c0c0` silver, `#cd7f32` bronze."),
        ("#ffff00", "hardware", "The color wheel's yellow."),
    ]),
    ("Green", [
        ("#2e7d32", "family", "Ok: passed, valid, unlocked, a pressed controller button; a right answer."),
        ("#81c784", "tint", "Green text on a dark surface: PS5 Board Test's log success, in-game ok and a better "
                            "result in its history; SFTP Manager's password advice followed."),
        ("#3dbf9c", "brand", "PlayStation's triangle: PS5 Controller Manager's triangle button."),
        ("#10d040", "hardware", "The light bar's green; `#00ff00` the color wheel's."),
    ]),
    ("Blue", [
        ("#1565c0", "family", "Info; PS5 Board Test's GPU score box; CEC Manager's adapter and display boxes."),
        ("#64b5f6", "tint", "Blue text on a dark surface: PS5 Board Test's info and hint findings."),
        ("#0a55b0", "brand", "Gaming blue, the gaming apps': the emulator managers' primary button and PS5 PlayStation "
                             "Quiz's blue, with `#2a6cc4` "
                             "under the pointer and `#08448d` pressed; `#5b93da` their links."),
        ("#003791", "brand", "PlayStation blue (DatStation), `#0072ce` light, `#1a85e0` under the pointer, "
                             "`#00589f` pressed; `#4da3ef` its links."),
        ("#6f9fe8", "brand", "PlayStation's cross: PS5 Controller Manager's cross button, DatStation's cross symbol (the "
                             "square is `#e48fc0` in both)."),
        ("#0050ff", "hardware", "The light bar's blue (the default); `#0000ff` the color wheel's."),
    ]),
    ("Purple", [
        ("#6a1b9a", "family", "The logo's purple, the suite's own state color."),
        ("#5835ce", "family", "The wiki's purple, with `#8a2be2`: the suite's identity on the web."),
        ("#ce93d8", "tint", "Purple text on a dark surface: PS5 Board Test's log hints, Show in log link, in-game "
                            "accent and the overlay's frame rate and border."),
        ("#8b4fd8", "family", "The stage pill under the claim on the wiki's home page."),
        ("#aa2bf6", "line", "The bright line in the middle of Gunmetal Waves' purple lines, the purple 60 % lighter."),
        ("#a020f0", "hardware", "The light bar's purple; `#ff00ff` the color wheel's magenta."),
    ]),
    ("Palettes of their own", [
        ("#8a5a2e", "brand", "Upscaler's copper and teal `#0e6f75` boxes, cyan `#26a9b0` outlines: the icon's colors."),
        ("#ad1457", "brand", "PS5 Board Test's System overview: cores, threads `#00796b`, upload `#3949ab`, NVMe "
                             "`#6d4c41`, packages `#5e35b1`, BIOS `#00838f`, a seventh series `#5d4037`: a chart's "
                             "series, each told apart from the others."),
    ]),
]
KINDS = {"family": "the family", "tint": "text tint", "line": "line tint", "brand": "brand or icon",
         "hardware": "hardware", "deviation": "deviation"}


def families() -> str:
    out = ["## Color families", "",
           "Every tint of each hue in the PS5 Bazzite Suite, and why it is there. *The family* is the suite's "
           "state color, *text tint* its lighter tint for text on a dark surface, *line tint* its lighter tint for the "
           "bright middle of a glowing line or particle, *brand or icon* a color that "
           "belongs to something else (PlayStation, a tool ported, an icon), *hardware* a color the device shows, "
           "and *deviation* a second color for a job the family already has one for: there is none (the last were "
           "unified 26-10-2026).", ""]
    for hue, rows in FAMILIES:
        out += [f"### {hue}", "", "| Color | Hex | Kind | Where and why |", "| --- | --- | --- | --- |"]
        for hex_, kind, use in rows:
            out.append(f"| ![{hex_}]({block_svg(hex_)}) | `{hex_}` | {KINDS[kind]} | {use} |")
        out.append("")
    return "\n".join(out)


# The wiki's stylesheet and the listing of its colors: the two must name the same colors.
STYLESHEETS = {
    "docs/stylesheets/suite.css": (WIKI_TEXT, WIKI_BLOCKS),
}

GAMING_TEXT = [
    ("#5b93da", "Links on a dark window in PS Remote Play, XB Remote Play, PCSX2, PPSSPP, RPCS3, shadPS4, Vita3K "
                "and Xenia. PS5 Controller Manager uses it for its lit parts."),
    ("#ffffff", "Text on the blue primary button in PS Remote Play and XB Remote Play, and on the shortcut artwork."),
    ("#c0c0c0", "Silver, every text in the emulator managers. It is also on the blue primary button, the table header "
                "and the chosen tab, and the info symbol's sign and text."),
]
GAMING_BLOCKS = [
    ("#0a55b0", "Gaming blue: the primary button and hover borders. It is the gaming apps' color. Their icon has "
                "been a blue controller with circuits since 30-12-2026. In the emulator managers it is a state symbol's "
                "sign while all is well."),
    ("#ef6c00", "Orange in the emulator managers: a state symbol's sign when not all is well, and error text. It "
                "takes the place of red."),
    ("#000000", "The emulator managers' window, whatever the theme, and the round symbols' circle."),
    ("#050505", "The emulator managers' fields and tables."),
    ("#0c0c0c", "The emulator managers' every other table row."),
    ("#1a1a1a", "The top of a pill's sheen in the emulator managers."),
    ("#0a0a0a", "The bottom of a pill's sheen in the emulator managers."),
    ("#333333", "The emulator managers' lines and the round symbols' ring."),
    ("#2a6cc4", "Gaming blue on hover."),
    ("#08448d", "Gaming blue while pressed."),
    ("#0a55b01a", "Blue tint (10 %): hover, every other table row."),
    ("#0a55b059", "Blue line (35 %): outlines, a pressed button."),
    ("#80808080", "Disabled (50 % gray)."),
    ("#5b93da", "PS5 Controller Manager: lit parts of the controller, the chosen card."),
    ("#0b1d3a", "shadPS4 shortcut artwork, top of the gradient."),
    ("#030810", "shadPS4 shortcut artwork, bottom."),
    ("#16123a", "RPCS3 shortcut artwork, top."),
    ("#05040f", "RPCS3 shortcut artwork, bottom."),
    ("#0d2a4a", "PPSSPP shortcut artwork, top."),
    ("#04080f", "PPSSPP shortcut artwork, bottom."),
    ("#3a2c0d", "Vita3K shortcut artwork, top."),
    ("#0f0b03", "Vita3K shortcut artwork, bottom."),
    ("#000000", "Remote Play's stream view."),
]

DAT_TEXT = [
    ("#4da3ef", "Links on a dark window."),
    ("#0072ce", "Links on a light window."),
    ("#e8505b", "Circle: the History symbol (the face-button colors, as PS5 Controller Manager draws them)."),
    ("#6f9fe8", "Cross: the System Version History symbol."),
    ("#e48fc0", "Square: the Region Codes symbol."),
    ("#ffd166", "The PS News symbol."),
]
DAT_BLOCKS = [
    ("#003791", "PlayStation blue."),
    ("#0072ce", "PlayStation light blue: hover borders."),
    ("#1a85e0", "Blue on hover."),
    ("#00589f", "Blue while pressed."),
]

QUIZ_TEXT = [
    ("#5b93da", "Links on the black window."),
    ("#3dbf9c", "Triangle: the Quick Quiz symbol, in the face-button colors PS5 Controller Manager draws."),
    ("#e8505b", "Circle: the Scores & Trophies symbol."),
    ("#6f9fe8", "Cross: the Music symbol."),
    ("#e48fc0", "Square: the Menu symbol."),
    ("#ffd700", "Gold: a perfect round, gold stars."),
    ("#c0c0c0", "Silver stars."),
    ("#cd7f32", "Bronze stars."),
    ("#2e7d32", "Right answers: the count and the feedback."),
    ("#ef6c00", "Wrong answers: the count. It also shows that little time is left."),
]
QUIZ_BLOCKS = [
    ("#000000", "The window's background and the menu."),
    ("#111418", "Tiles and cards."),
    ("#1a1a1a", "The top of a button's gradient, as Compute Units' pills."),
    ("#0a0a0a", "The bottom of a button's gradient."),
    ("#262b33", "The edge of tiles and cards."),
    ("#0b0d10", "Lists, tables and a pressed button."),
    ("#0a55b0", "Gaming blue: a tile's left edge, the primary button, the time bar and the selection."),
    ("#2a6cc4", "Blue on hover."),
    ("#08448d", "Blue while pressed."),
    ("#0a55b01a", "Blue tint at 10 %, under the pointer."),
    ("#0a55b059", "Blue line at 35 %, the outline of a button."),
    ("#2e7d32", "A right answer's button."),
    ("#c62828", "A wrong answer's button."),
]

UPSCALER_TEXT = [
    ("#3fc8cf", "Links on a dark window."),
    ("#0e6f75", "Links on a light window."),
]
UPSCALER_BLOCKS = [
    ("#8a5a2e", "Copper: boxes, white text on them."),
    ("#0e6f75", "Teal: boxes, white text on them."),
    ("#26a9b0", "Cyan, the icon's: button outlines."),
]

CHECK_TEXT = [
    ("#9aa0a6", "Muted: versions, hints, notes, baselines, the in-game and overlay labels."),
    ("#e6e6e6", "Text in the results and history views, on idle buttons, the overlay's values."),
    ("#e8e8e8", "Code blocks in the README view."),
    ("#d0d0d0", "The log; a disabled Clean up logs button."),
    ("#1a1a1a", "Text on the yellow running button."),
    ("#333333", "Labels on the graph's bars."),
    ("#e57373", "Error findings; a worse result in the history; the log's errors; error labels; the in-game error."),
    ("#ffb74d", "Warning findings; the log's warnings; the in-game warning."),
    ("#64b5f6", "Info and hint findings."),
    ("#81c784", "A better result in the history; the log's success; the in-game ok."),
    ("#ce93d8", "Log: hint; the Show in log link; the in-game accent; the overlay's frame rate and thin border."),
    ("#90a4ae", "Log: note."),
    ("#ffffff", "README table headings."),
]
CHECK_BLOCKS = [
    ("#111418", "The log; the overlay's background (82 %)."),
    ("#1e1f24", "The results and history views; code blocks in the README view."),
    ("#14161c", "The results card."),
    ("#2a2f37", "The log's border."),
    ("#3a3f4a", "The borders of the preview, setup, checks and stat cards."),
    ("#555555", "The screenshot's border."),
    ("#888888", "README table borders."),
    ("#3a3f4b", "Idle buttons; README table headings; Clean up logs, disabled."),
    ("#b71c1c", "Clean up logs under the pointer and pressed."),
    ("#1565c0", "The GPU score box: the info blue."),
    ("#ad1457", "System overview: cores."),
    ("#00796b", "System overview: threads."),
    ("#3949ab", "System overview: upload speed."),
    ("#6d4c41", "System overview: NVMe."),
    ("#5e35b1", "System overview: packages."),
    ("#00838f", "System overview: BIOS; the graph's sixth series."),
    ("#5d4037", "The graph's seventh series."),
]

OTHER_TEXT = [
    ("#b8b8c8", "System Overlay: the names of the values."),
    ("#dddddd", "Remote Play's stream view."),
    ("#ffb74d", "SFTP: the password warning."),
    ("#e57373", "SFTP: password advice not followed."),
    ("#81c784", "SFTP: password advice followed."),
    ("#2e7d32", "Installer Tests: passed."),
]
OTHER_BLOCKS = [
    ("#1565c0", "CEC Manager: the adapter and display boxes."),
    ("#000000", "PS5 Controller Manager: the light bar off."),
    ("#c62828", "SFTP: the errors button."),
    ("#3dbf9c", "PS5 Controller Manager: the triangle button."),
    ("#e8505b", "PS5 Controller Manager: the circle button."),
    ("#6f9fe8", "PS5 Controller Manager: the cross button."),
    ("#e48fc0", "PS5 Controller Manager: the square button."),
    ("#0050ff", "PS5 Controller Manager light bar: blue (the default)."),
    ("#ff2020", "Light bar: red."),
    ("#10d040", "Light bar: green."),
    ("#a020f0", "Light bar: purple."),
    ("#ffffff", "Light bar: white."),
    ("#ff0000", "The light bar's color wheel: red."),
    ("#ffff00", "Color wheel: yellow."),
    ("#00ff00", "Color wheel: green."),
    ("#00ffff", "Color wheel: cyan."),
    ("#0000ff", "Color wheel: blue."),
    ("#ff00ff", "Color wheel: magenta."),
    ("#04060c", "Portal: the intro's backdrop, `PORTAL_COLORS.intro_backdrop`."),
    ("#1b1b1b", "Portal: the outline of the update badge on a tile, `PORTAL_COLORS.mark_edge`."),
    ("#808080", "Portal: a category tab on hover (16 %), `PORTAL_COLORS.tab_hover`."),
]

def section(title, intro, text_rows, block_rows):
    parts = [f"### {title}\n", intro + "\n" if intro else ""]
    if text_rows:
        parts += ["Text colors:\n", text(text_rows)]
    if block_rows:
        parts += ["Background colors:\n", blocks(block_rows)]
    return "\n".join(p for p in parts if p)


PORTAL_DESIGN = "portal/ps5_portal/design.py"     # the portal's sizes and fonts (owner, 05-12-2026)
# Nexus Dashboard: the portal's Big Picture layout in Nexus's colors (owner, 11-12-2026)
DASHBOARD = """The dashboard has the portal's Big Picture layout in Nexus's colors. It opens fullscreen. Its sizes are the portal's
`design.py`, copied in `dev/dash/nexus_dashboard/bigview.py`. `dev/dash/tests/test_bigview.py` fails when the two
differ. Its tiles are 244 px wide, and as high as what the tiles of the tab show. The icon is 184 px. The title
is 44 px. Minimize and close are the portal's 78 px symbols.

- `#c0c0c0` Silver: the open tab's frame and the line under the header, where the portal has white.
- `#17b6a7` Teal: a tile's or a symbol's frame with the focus, and its fill under the mouse.
- The output box under the tabs is 170 px high, the dashboard's own size."""
THEME_FILE = "core/ps5_core/theme.py"             # PortalColors: the portal's own colors in PORTAL_THEMES
_COLOR = re.compile(r'^    ([a-z_]+): str = "([^"]+)"\s+# (.*)$')
_VALUE = re.compile(r"^([A-Z][A-Z_0-9]*(?:, [A-Z][A-Z_0-9]*)*) = (.+?)(?:\s+# (.*))?$")


def portal_colors(root: Path = ROOT) -> list[str]:
    """The table of the portal's own colors, read from PortalColors in core's theme.py: a row for each with its
    comment."""
    lines = (root / THEME_FILE).read_text(encoding="utf-8").split("class PortalColors:", 1)[1].split("\n\n\n")[0]
    rows = [m.groups() for m in map(_COLOR.match, lines.splitlines()) if m]
    return ["### The portal's own colors", "",
            "Every color of the portal is in `PORTAL_THEMES`. Its own colors are `PORTAL_COLORS`, a `PortalColors` in "
            f"`{THEME_FILE}`, the same in each of its themes. The rest come from the theme.", "",
            "| Name | Color | What it is |", "|---|---|---|", *(f"| `{n}` | `{v}` | {c} |" for n, v, c in rows), ""]


def portal_sizes(root: Path = ROOT) -> str:
    """DESIGN.md's section on the portal's colors, sizes and fonts: its own colors (portal_colors), then its sizes
    and fonts read from its design.py, a table for each of its groups (a comment line of its own), a row for each value
    with its comment."""
    out = ["## The portal's colors, sizes and fonts", "",
           f"The portal's default design is `{PORTAL_DESIGN}`, beside its colors in `PORTAL_THEMES`. A size is in "
           "pixels on a window 1000 pixels high or higher. A lower window draws the view smaller. `Size(full, least)` "
           "is a size at full scale and the least it shrinks to. A share is a part of the screen.", "",
           *portal_colors(root)]
    rows: list[list[str]] = []
    started = False
    for line in (root / PORTAL_DESIGN).read_text(encoding="utf-8").splitlines():
        if line.startswith("# ") and not line.startswith("# SPDX"):
            started = True
            if rows:
                out += ["| Name | Value | What it is |", "|---|---|---|",
                        *(f"| `{n}` | `{v}` | {c} |" for n, v, c in rows), ""]
                rows = []
            out += [f"### {line[2:]}", ""]
        elif started and (match := _VALUE.match(line)):
            rows.append([match[1], match[2], match[3] or ""])
        elif started and rows and line.strip().startswith("# "):
            rows[-1][2] += " " + line.strip()[2:]
    if rows:
        out += ["| Name | Value | What it is |", "|---|---|---|", *(f"| `{n}` | `{v}` | {c} |" for n, v, c in rows), ""]
    return "\n".join(out)


def build() -> dict[str, str]:
    """DESIGN.md and its samples: each path in the checkout with its text."""
    FILES.clear()
    out = [SPDX + """
# Design

The colors of the suite, where they are defined and what they are for. Text colors show a sample sentence in that
color; background colors (surfaces, fills, borders and lines) show a block. The samples are SVG files in
`design/colors/`. A text sample sits on a dark or a light backdrop, whichever its color reads on; a color with
an opacity (written `#rrggbbaa` here, `#aarrggbb` in the Qt code) shows over a checkerboard. Written by
`tools/make_design.py`: change the listing there and run it.

The page has three parts:

- The rules say what makes each design recognizable.
- The color families say why each tint of a hue is there.
- The listings after them say where each color is used.
- The portal's colors, sizes and fonts come last but one, before the icons.
""", RULES, families(), """## The apps

The theme, the state colors and the style sheets are in `core/ps5_core/theme.py`. Core is bundled per app, and
every app takes them from there. The user picks one theme, and it holds for every app. The themes are
Gunmetal, Gunmetal Waves, Silver and Warm.
"""]
    for title, t, b, *intro in THEMES:
        out.append(section(title, intro[0] if intro else "", t, b))
    out.append(section("State colors", "The same in every theme: a state shows as a colored edge or dot on the "
                       "theme's surfaces.", STATE_TEXT, STATE_BLOCKS))
    out.append("## The wiki\n\n`docs/stylesheets/suite.css`, Material's slate scheme with the suite's purple.\n")
    out.append(section("Wiki", "", WIKI_TEXT, WIKI_BLOCKS))
    out.append("## The development apps\n\nNexus's design, in the windows of the apps in `dev/`.\n")
    out.append(section("Nexus Release Tool", "The release tool's window takes Nexus's colors as a theme for core's "
                       "widgets. It sets them with `create_app(theme=NEXUS)`. Its style is in "
                       "`dev/nrt/nexus_release_tool/style.py`. Its states are the apps' state family. The pill of the step "
                       "that runs now is dark blue `#2f5d7c` all over, with white text.",
                       NEXUS_APP_TEXT, NEXUS_APP_BLOCKS))
    out.append(section("Nexus Dashboard for PS5", DASHBOARD, [], []))
    out.append("## The apps' own colors\n\nThese colors come on top of the theme. They are in each app's "
               "`style.py` or in the code that uses them.\n")
    out.append(section("Gaming apps", "PS Remote Play, XB Remote Play, PS5 Controller Manager, "
                       "PCSX2, PPSSPP, RPCS3, shadPS4, Vita3K and Xenia. The emulator managers take their look from "
                       "`core/ps5_core/gaming.py`. It is a black design of their own, whatever the theme, in five "
                       "colors: black, the blue, green, orange and silver.", GAMING_TEXT, GAMING_BLOCKS))
    out.append(section("DatStation", "", DAT_TEXT, DAT_BLOCKS))
    out.append(section("PS5 PlayStation Quiz", "A black window with the gaming blue of the emulator managers.",
                       QUIZ_TEXT, QUIZ_BLOCKS))
    out.append(section("Upscaler", "", UPSCALER_TEXT, UPSCALER_BLOCKS))
    out.append(section("PS5 Board Test (board)", "", CHECK_TEXT, CHECK_BLOCKS))
    out.append(section("Other apps", "", OTHER_TEXT, OTHER_BLOCKS))
    out.append(portal_sizes())
    out.append(design_icons.section(ROOT))
    FILES["DESIGN.md"] = "\n".join(out).rstrip("\n") + "\n"
    return dict(FILES)


def stylesheet_colours(css: str) -> set[str]:
    """The colors written in a stylesheet (its comments left out), as #rrggbb or #rrggbbaa in lower case."""
    code = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    found = set()
    for hex_ in re.findall(r"#[0-9a-fA-F]{3,8}\b", code):
        hex_ = hex_.lower()
        if len(hex_) in (4, 5):                         # #rgb and #rgba, written out
            hex_ = "#" + "".join(c + c for c in hex_[1:])
        found.add(hex_)
    return found


def unlisted(root: Path = ROOT) -> list[str]:
    """What the wiki's stylesheet and its listing disagree on: a color in the one but not in the other."""
    out = []
    for path, (text_rows, block_rows) in STYLESHEETS.items():
        sheet = root / path
        if not sheet.is_file():
            out.append(f"{path} is missing")
            continue
        listed = {hex_.lower() for hex_, _ in text_rows + block_rows}
        found = stylesheet_colours(sheet.read_text(encoding="utf-8"))
        out += [f"{path} has {hex_}, which the listing lacks" for hex_ in sorted(found - listed)]
        out += [f"{path} no longer has {hex_}, which the listing has" for hex_ in sorted(listed - found)]
    return out


def differences(files: dict[str, str], root: Path = ROOT) -> tuple[list[str], list[str]]:
    """The files that are missing or differ from *files*, and the samples in design/colors/ no color uses."""
    changed = [name for name, text in files.items()
               if not (root / name).is_file() or (root / name).read_text(encoding="utf-8") != text]
    folder = root / COLORS
    stale = sorted(f"{COLORS}/{p.name}" for p in folder.glob("*.svg") if f"{COLORS}/{p.name}" not in files) \
        if folder.is_dir() else []
    return changed, stale


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="only list what is out of date")
    args = parser.parse_args(argv)
    files = build()
    changed, stale = differences(files)
    disagree = unlisted() + [f"{name} is missing (the Icons listing names it)" for name in design_icons.missing(ROOT)]
    if args.check:
        for name in changed:
            print(f"out of date: {name}")
        for name in stale:
            print(f"no longer used: {name}")
        for line in disagree:
            print(f"not listed: {line}")
        if disagree:
            print("change the listing in tools/make_design.py and run it")
        if changed or stale:
            print("run python3 tools/make_design.py")
        if changed or stale or disagree:
            return 1
        print("DESIGN.md and its samples are up to date")
        return 0
    for line in disagree:
        print(f"not listed: {line}")
    for name in changed:
        path = ROOT / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(files[name], encoding="utf-8", newline="\n")
    for name in stale:
        (ROOT / name).unlink()
    print(f"wrote {len(changed)} files, removed {len(stale)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
