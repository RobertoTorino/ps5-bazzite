<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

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

## The rules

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

## Color families

Every tint of each hue in the PS5 Bazzite Suite, and why it is there. *The family* is the suite's state color, *text tint* its lighter tint for text on a dark surface, *line tint* its lighter tint for the bright middle of a glowing line or particle, *brand or icon* a color that belongs to something else (PlayStation, a tool ported, an icon), *hardware* a color the device shows, and *deviation* a second color for a job the family already has one for: there is none (the last were unified 26-10-2026).

### Red

| Color | Hex | Kind | Where and why |
| --- | --- | --- | --- |
| ![#c62828](design/colors/block-c62828.svg) | `#c62828` | hardware | Nexus's failure color and a line of Board Test's graphs. The apps and the portal have no red, but for `ALARM_RED`: a temperature from 90 °C in System Overlay and a battery at 10 % or less in PS5 Controller Manager. |
| ![#e8505b](design/colors/block-e8505b.svg) | `#e8505b` | brand or icon | PlayStation's circle, for PS5 Controller Manager's circle button and DatStation's circle symbol. |
| ![#ff2020](design/colors/block-ff2020.svg) | `#ff2020` | hardware | The light bar's red. The color wheel's red is `#ff0000`. |

### Orange and yellow

| Color | Hex | Kind | Where and why |
| --- | --- | --- | --- |
| ![#ef6c00](design/colors/block-ef6c00.svg) | `#ef6c00` | the family | Warn and bad: failed, an error or a problem. The buttons that delete use it too, and a toggle button while its state is on. |
| ![#f57c00](design/colors/block-f57c00.svg) | `#f57c00` | the family | Those buttons pressed or under the pointer. |
| ![#fdd835](design/colors/block-fdd835.svg) | `#fdd835` | the family | Running. |
| ![#ffb74d](design/colors/block-ffb74d.svg) | `#ffb74d` | text tint | Orange text on a dark surface. The check app uses it for warnings and errors, the log, in-game checks, history and scores. Compute Units and Cores and Threads use it for error labels. SFTP Tools uses it for password advice not followed. |
| ![#ffb97f](design/colors/block-ffb97f.svg) | `#ffb97f` | line tint | The bright line in the middle of Gunmetal Waves' orange lines, the orange 60 % lighter. |
| ![#ffd9b0](design/colors/block-ffd9b0.svg) | `#ffd9b0` | line tint | The hot center of the particles in Gunmetal. |
| ![#ffd166](design/colors/block-ffd166.svg) | `#ffd166` | brand or icon | DatStation's PS News symbol. |
| ![#ffd700](design/colors/block-ffd700.svg) | `#ffd700` | brand or icon | PS5 PlayStation Quiz's gold: trophies and stars; `#c0c0c0` silver, `#cd7f32` bronze. |
| ![#ffff00](design/colors/block-ffff00.svg) | `#ffff00` | hardware | The color wheel's yellow. |

### Green

| Color | Hex | Kind | Where and why |
| --- | --- | --- | --- |
| ![#2e7d32](design/colors/block-2e7d32.svg) | `#2e7d32` | the family | Ok: passed, valid, unlocked, a pressed controller button; a right answer. |
| ![#81c784](design/colors/block-81c784.svg) | `#81c784` | text tint | Green text on a dark surface: PS5 Board Test's log success, in-game ok and a better result in its history; SFTP Manager's password advice followed. |
| ![#3dbf9c](design/colors/block-3dbf9c.svg) | `#3dbf9c` | brand or icon | PlayStation's triangle: PS5 Controller Manager's triangle button. |
| ![#10d040](design/colors/block-10d040.svg) | `#10d040` | hardware | The light bar's green; `#00ff00` the color wheel's. |

### Blue

| Color | Hex | Kind | Where and why |
| --- | --- | --- | --- |
| ![#1565c0](design/colors/block-1565c0.svg) | `#1565c0` | the family | Info; PS5 Board Test's GPU score box; CEC Manager's adapter and display boxes. |
| ![#64b5f6](design/colors/block-64b5f6.svg) | `#64b5f6` | text tint | Blue text on a dark surface: PS5 Board Test's info and hint findings. |
| ![#0a55b0](design/colors/block-0a55b0.svg) | `#0a55b0` | brand or icon | Gaming blue, the gaming apps': the emulator managers' primary button and PS5 PlayStation Quiz's blue, with `#2a6cc4` under the pointer and `#08448d` pressed; `#5b93da` their links. |
| ![#003791](design/colors/block-003791.svg) | `#003791` | brand or icon | PlayStation blue (DatStation), `#0072ce` light, `#1a85e0` under the pointer, `#00589f` pressed; `#4da3ef` its links. |
| ![#6f9fe8](design/colors/block-6f9fe8.svg) | `#6f9fe8` | brand or icon | PlayStation's cross: PS5 Controller Manager's cross button, DatStation's cross symbol (the square is `#e48fc0` in both). |
| ![#0050ff](design/colors/block-0050ff.svg) | `#0050ff` | hardware | The light bar's blue (the default); `#0000ff` the color wheel's. |

### Purple

| Color | Hex | Kind | Where and why |
| --- | --- | --- | --- |
| ![#6a1b9a](design/colors/block-6a1b9a.svg) | `#6a1b9a` | the family | The logo's purple, the suite's own state color. |
| ![#5835ce](design/colors/block-5835ce.svg) | `#5835ce` | the family | The wiki's purple, with `#8a2be2`: the suite's identity on the web. |
| ![#ce93d8](design/colors/block-ce93d8.svg) | `#ce93d8` | text tint | Purple text on a dark surface: PS5 Board Test's log hints, Show in log link, in-game accent and the overlay's frame rate and border. |
| ![#8b4fd8](design/colors/block-8b4fd8.svg) | `#8b4fd8` | the family | The stage pill under the claim on the wiki's home page. |
| ![#aa2bf6](design/colors/block-aa2bf6.svg) | `#aa2bf6` | line tint | The bright line in the middle of Gunmetal Waves' purple lines, the purple 60 % lighter. |
| ![#a020f0](design/colors/block-a020f0.svg) | `#a020f0` | hardware | The light bar's purple; `#ff00ff` the color wheel's magenta. |

### Palettes of their own

| Color | Hex | Kind | Where and why |
| --- | --- | --- | --- |
| ![#8a5a2e](design/colors/block-8a5a2e.svg) | `#8a5a2e` | brand or icon | Upscaler's copper and teal `#0e6f75` boxes, cyan `#26a9b0` outlines: the icon's colors. |
| ![#ad1457](design/colors/block-ad1457.svg) | `#ad1457` | brand or icon | PS5 Board Test's System overview: cores, threads `#00796b`, upload `#3949ab`, NVMe `#6d4c41`, packages `#5e35b1`, BIOS `#00838f`, a seventh series `#5d4037`: a chart's series, each told apart from the others. |

## The apps

The theme, the state colors and the style sheets are in `core/ps5_core/theme.py`. Core is bundled per app, and
every app takes them from there. The user picks one theme, and it holds for every app. The themes are
Gunmetal, Gunmetal Waves, Silver and Warm.

### Gunmetal (dark, the default)

Text colors:

- `#c0c0c0` Text on every surface, silver as in Compute Units, in the apps and the portal.

  ![Sample text in #c0c0c0](design/colors/text-c0c0c0.svg)

- `#606060` Muted text: hints, placeholders and disabled buttons. It mixes the text and window colors.

  ![Sample text in #606060](design/colors/text-606060.svg)

- `#ffffff` Text on the accent (selected rows and items).

  ![Sample text in #ffffff](design/colors/text-ffffff.svg)

- `#7e97ad` Links.

  ![Sample text in #7e97ad](design/colors/text-7e97ad.svg)

Background colors:

| Color | Hex | Used for |
| --- | --- | --- |
| ![#000000](design/colors/block-000000.svg) | `#000000` | Window and dialog background, and the selected tab. It is black, as in Compute Units. |
| ![#22262a](design/colors/block-22262a.svg) | `#22262a` | Text fields, lists, tables, tooltips, progress bars and scroll bars. |
| ![#292d32](design/colors/block-292d32.svg) | `#292d32` | Every other row of a list or table. |
| ![#1a1a1a](design/colors/block-1a1a1a.svg) | `#1a1a1a` | The apps' pills and buttons, top of their sheen, as in Compute Units. Scroll bar handles use it too. |
| ![#0a0a0a](design/colors/block-0a0a0a.svg) | `#0a0a0a` | The apps' pills and buttons, bottom of their sheen. |
| ![#4a5058](design/colors/block-4a5058.svg) | `#4a5058` | The portal's pills and buttons, top of their sheen. |
| ![#3b4048](design/colors/block-3b4048.svg) | `#3b4048` | The portal's pills and buttons, bottom of their sheen. |
| ![#222222](design/colors/block-222222.svg) | `#222222` | Palette light, the apps' button face 30 % lighter. |
| ![#000000](design/colors/block-000000.svg) | `#000000` | The apps' menus, a right-click menu too. |
| ![#333333](design/colors/block-333333.svg) | `#333333` | A menu's edge and a round symbol's ring. |
| ![#14171a](design/colors/block-14171a.svg) | `#14171a` | Borders and shadows. |
| ![#7e97ad](design/colors/block-7e97ad.svg) | `#7e97ad` | Accent: selection, progress. |
| ![#c0c4c9](design/colors/block-c0c4c9.svg) | `#c0c4c9` | Silver outline: the border under the mouse, with the focus and of the chosen tab or item (owner, 05-11-2026). |

### Gunmetal Waves (dark)

Gunmetal's colors, with six slow wave lines behind the portal's main view (owner, 14-12-2026). The portal shows them only without a wallpaper. The apps look as in Gunmetal. The lines and their glow are `WAVES` in `core/ps5_core/theme.py`.

Background colors:

| Color | Hex | Used for |
| --- | --- | --- |
| ![#6a1b9a](design/colors/block-6a1b9a.svg) | `#6a1b9a` | Three of the six wave lines and their glow, the logo's purple, drawn 90 % transparent. |
| ![#aa2bf6](design/colors/block-aa2bf6.svg) | `#aa2bf6` | The bright line in the middle of a purple wave line, the purple 60 % lighter. |
| ![#ef6c00](design/colors/block-ef6c00.svg) | `#ef6c00` | The other three wave lines and their glow, the suite's orange, drawn 90 % transparent. |
| ![#ffb97f](design/colors/block-ffb97f.svg) | `#ffb97f` | The bright line in the middle of an orange wave line, the orange 60 % lighter. |

### Gunmetal's particles

The small orange particles that fall behind the portal's main view, with a tail of smoke (owner, 14-12-2026). The **Particles** pill turns them on, in Gunmetal alone and only without a wallpaper. They are `PARTICLES` in `core/ps5_core/theme.py`.

Background colors:

| Color | Hex | Used for |
| --- | --- | --- |
| ![#ffd9b0](design/colors/block-ffd9b0.svg) | `#ffd9b0` | The hot center of a falling particle's head. |
| ![#ffb97f](design/colors/block-ffb97f.svg) | `#ffb97f` | The head's glow around that center. |
| ![#ef6c00](design/colors/block-ef6c00.svg) | `#ef6c00` | The head's outer glow and the start of its tail, the suite's orange. |
| ![#5a3a2a](design/colors/block-5a3a2a.svg) | `#5a3a2a` | The end of the tail, where the smoke turns gray-brown and fades. |

### Gunmetal's drifting particles

The orange particles in eight sizes that drift behind the portal's main view and follow the controller's motion (owner, 16-12-2026). Their radius goes from 1.6 to 30 px. The **Particles II** pill turns them on, in Gunmetal alone and only without a wallpaper. They are `DRIFT` in `core/ps5_core/theme.py`.

Background colors:

| Color | Hex | Used for |
| --- | --- | --- |
| ![#ffd9b0](design/colors/block-ffd9b0.svg) | `#ffd9b0` | The hot center of a small particle. |
| ![#ffb97f](design/colors/block-ffb97f.svg) | `#ffb97f` | The glow around that center, and the middle of a big particle. |
| ![#ef6c00](design/colors/block-ef6c00.svg) | `#ef6c00` | The outer glow of every particle, the suite's orange. |

### Silver (light)

Text colors:

- `#1e2226` Text on every surface.

  ![Sample text in #1e2226](design/colors/text-1e2226.svg)

- `#7a7d81` Muted text: versions, hints, placeholders, disabled buttons.

  ![Sample text in #7a7d81](design/colors/text-7a7d81.svg)

- `#ffffff` Text on the accent.

  ![Sample text in #ffffff](design/colors/text-ffffff.svg)

- `#5f7f9c` Links.

  ![Sample text in #5f7f9c](design/colors/text-5f7f9c.svg)

Background colors:

| Color | Hex | Used for |
| --- | --- | --- |
| ![#d5d8dc](design/colors/block-d5d8dc.svg) | `#d5d8dc` | Window and dialog background; the selected tab. |
| ![#eceef0](design/colors/block-eceef0.svg) | `#eceef0` | Text fields, lists, tables, tooltips, progress bars and scroll bars. |
| ![#e2e5e8](design/colors/block-e2e5e8.svg) | `#e2e5e8` | Every other row of a list or table. |
| ![#eef0f2](design/colors/block-eef0f2.svg) | `#eef0f2` | Button face, top of its sheen; scroll bar handles. |
| ![#c4c8cd](design/colors/block-c4c8cd.svg) | `#c4c8cd` | Button face, bottom of its sheen. |
| ![#ffffff](design/colors/block-ffffff.svg) | `#ffffff` | Palette light (the button face 30 % lighter). |
| ![#8d9298](design/colors/block-8d9298.svg) | `#8d9298` | Borders and shadows. |
| ![#5f7f9c](design/colors/block-5f7f9c.svg) | `#5f7f9c` | Accent: selection, progress. |
| ![#7d8389](design/colors/block-7d8389.svg) | `#7d8389` | Silver outline, darker on the light theme: the border under the mouse, with the focus and of the chosen tab or item. |

### Warm (dark)

Text colors:

- `#c0c0c0` Text on every surface, silver as in Compute Units, in the apps and the portal.

  ![Sample text in #c0c0c0](design/colors/text-c0c0c0.svg)

- `#606060` Muted text: hints, placeholders and disabled buttons.

  ![Sample text in #606060](design/colors/text-606060.svg)

- `#1b1a18` Text on the accent.

  ![Sample text in #1b1a18](design/colors/text-1b1a18.svg)

- `#b59a6e` Links.

  ![Sample text in #b59a6e](design/colors/text-b59a6e.svg)

Background colors:

| Color | Hex | Used for |
| --- | --- | --- |
| ![#000000](design/colors/block-000000.svg) | `#000000` | Window and dialog background, and the selected tab. It is black, as in Compute Units. |
| ![#292826](design/colors/block-292826.svg) | `#292826` | Text fields, lists, tables, tooltips, progress bars and scroll bars. |
| ![#302e2b](design/colors/block-302e2b.svg) | `#302e2b` | Every other row of a list or table. |
| ![#1a1a1a](design/colors/block-1a1a1a.svg) | `#1a1a1a` | The apps' pills and buttons, top of their sheen, as in Compute Units. Scroll bar handles use it too. |
| ![#0a0a0a](design/colors/block-0a0a0a.svg) | `#0a0a0a` | The apps' pills and buttons, bottom of their sheen. |
| ![#57534d](design/colors/block-57534d.svg) | `#57534d` | The portal's pills and buttons, top of their sheen. |
| ![#45423d](design/colors/block-45423d.svg) | `#45423d` | The portal's pills and buttons, bottom of their sheen. |
| ![#222222](design/colors/block-222222.svg) | `#222222` | Palette light, the apps' button face 30 % lighter. |
| ![#000000](design/colors/block-000000.svg) | `#000000` | The apps' menus, a right-click menu too. |
| ![#333333](design/colors/block-333333.svg) | `#333333` | A menu's edge and a round symbol's ring. |
| ![#181716](design/colors/block-181716.svg) | `#181716` | Borders and shadows. |
| ![#b59a6e](design/colors/block-b59a6e.svg) | `#b59a6e` | Accent: selection, progress. |
| ![#c0c4c9](design/colors/block-c0c4c9.svg) | `#c0c4c9` | Silver outline: the border under the mouse, with the focus and of the chosen tab or item (owner, 05-11-2026). |

### Black (dark)

The black design of BC-250 CU Unlock for an app that stays black whatever theme is chosen (owner, 16-12-2026). It is no choice of the user's. PS5 Game Loader, PS5 Flight Recorder and PS5 Garbage Remover have it, with orange for the focus. It is `BLACK` in `core/ps5_core/theme.py`.

Text colors:

- `#c0c0c0` Text on every surface.

  ![Sample text in #c0c0c0](design/colors/text-c0c0c0.svg)

- `#606060` Muted text: hints, placeholders and disabled buttons.

  ![Sample text in #606060](design/colors/text-606060.svg)

- `#000000` Text on the accent.

  ![Sample text in #000000](design/colors/text-000000.svg)

Background colors:

| Color | Hex | Used for |
| --- | --- | --- |
| ![#000000](design/colors/block-000000.svg) | `#000000` | Window, dialog and menu background. |
| ![#050505](design/colors/block-050505.svg) | `#050505` | Text fields, lists and tables. |
| ![#0c0c0c](design/colors/block-0c0c0c.svg) | `#0c0c0c` | Every other row of a list or table. |
| ![#1a1a1a](design/colors/block-1a1a1a.svg) | `#1a1a1a` | Pills and buttons, top of their sheen. |
| ![#0a0a0a](design/colors/block-0a0a0a.svg) | `#0a0a0a` | Pills and buttons, bottom of their sheen. |
| ![#333333](design/colors/block-333333.svg) | `#333333` | Borders, a menu's edge and a round symbol's ring. |
| ![#a8a9ad](design/colors/block-a8a9ad.svg) | `#a8a9ad` | Accent: the chosen row. |
| ![#a0a0a0](design/colors/block-a0a0a0.svg) | `#a0a0a0` | The frame of a check box. Qt draws it a bit darker than this. |
| ![#c0c0c0](design/colors/block-c0c0c0.svg) | `#c0c0c0` | Silver outline: the border under the mouse, with the focus and of the open page's pill. |

### State colors

The same in every theme: a state shows as a colored edge or dot on the theme's surfaces.

Text colors:

- `#2e7d32` Green: Passed, a valid entry.

  ![Sample text in #2e7d32](design/colors/text-2e7d32.svg)

- `#ef6c00` Orange: Failed, errors and problems in every app and the portal. There is no red (owner, 05-12-2026). Examples are the upscaler's problems and a folder that is missing.

  ![Sample text in #ef6c00](design/colors/text-ef6c00.svg)

- `#ffffff` Bright text, the palette's BrightText. It is the text on the state colors.

  ![Sample text in #ffffff](design/colors/text-ffffff.svg)

Background colors:

| Color | Hex | Used for |
| --- | --- | --- |
| ![#2e7d32](design/colors/block-2e7d32.svg) | `#2e7d32` | Green, ok: a state's edge or dot; an unlocked CU; a pressed controller button. |
| ![#ef6c00](design/colors/block-ef6c00.svg) | `#ef6c00` | Orange, warn. |
| ![#ef6c00](design/colors/block-ef6c00.svg) | `#ef6c00` | Orange, bad too: `RED` in `theme.py` is this orange. It also colors the bisect apps' Start over and **Clean up logs**. |
| ![#f57c00](design/colors/block-f57c00.svg) | `#f57c00` | Those buttons under the pointer or pressed. |
| ![#1565c0](design/colors/block-1565c0.svg) | `#1565c0` | Blue, info. |
| ![#3a3f4b](design/colors/block-3a3f4b.svg) | `#3a3f4b` | Gray, neutral. |
| ![#6a1b9a](design/colors/block-6a1b9a.svg) | `#6a1b9a` | Purple, the logo's purple. |
| ![#fdd835](design/colors/block-fdd835.svg) | `#fdd835` | Yellow, running: never confused with a failed (orange) state. |
| ![#ef6c00](design/colors/block-ef6c00.svg) | `#ef6c00` | Active: a toggle button while its state is on (core's `set_button_active`). |
| ![#f57c00](design/colors/block-f57c00.svg) | `#f57c00` | Active on hover. |
| ![#424242](design/colors/block-424242.svg) | `#424242` | Off: a locked CU, a core without a state. |
| ![#1d4f91](design/colors/block-1d4f91.svg) | `#1d4f91` | Steam artwork: the accent when an icon gives no bright color. |

## The wiki

`docs/stylesheets/suite.css`, Material's slate scheme with the suite's purple.

### Wiki

Text colors:

- `#ffffff` Header, hero, cards and footer text; table headings; the stage pill; buttons on the dark and accent sections.

  ![Sample text in #ffffff](design/colors/text-ffffff.svg)

- `#ffffffb3` Dimmed text on the main and the hover color: the search field's hint.

  ![Sample text in #ffffffb3](design/colors/text-ffffffb3.svg)

- `#a98bff` Suite soft: links in the dark scheme; hover on the dark section; footer column headings.

  ![Sample text in #a98bff](design/colors/text-a98bff.svg)

- `#c9bfee` Suite mist: card text and footer links.

  ![Sample text in #c9bfee](design/colors/text-c9bfee.svg)

- `#1e1340` Suite deep: a button's text on hover in the dark and accent sections.

  ![Sample text in #1e1340](design/colors/text-1e1340.svg)

Background colors:

| Color | Hex | Used for |
| --- | --- | --- |
| ![#5835ce](design/colors/block-5835ce.svg) | `#5835ce` | Suite primary: Material's primary color, table headings, page icons, the hero and Get started gradients. |
| ![#7a5ce0](design/colors/block-7a5ce0.svg) | `#7a5ce0` | Primary, light. |
| ![#4426a8](design/colors/block-4426a8.svg) | `#4426a8` | Primary, dark. |
| ![#8a2be2](design/colors/block-8a2be2.svg) | `#8a2be2` | Suite secondary: the accent (hover rings on linked images), the end of the gradients. |
| ![#8a2be21a](design/colors/block-8a2be21a.svg) | `#8a2be21a` | The accent at 10 %. |
| ![#1e1340](design/colors/block-1e1340.svg) | `#1e1340` | Suite deep: header and tabs, the hero's top, the Download button. |
| ![#120c22](design/colors/block-120c22.svg) | `#120c22` | Suite ink: the dark section and the home page's footer. |
| ![#120c2273](design/colors/block-120c2273.svg) | `#120c2273` | The shadow under the board and the controller at the top of the home page (45 %). |
| ![#17141f](design/colors/block-17141f.svg) | `#17141f` | Page background (the dark scheme). |
| ![#8b4fd8](design/colors/block-8b4fd8.svg) | `#8b4fd8` | The stage pill under the claim. |
| ![#ffffff](design/colors/block-ffffff.svg) | `#ffffff` | Button background on hover in the dark and accent sections. |
| ![#ffffff1f](design/colors/block-ffffff1f.svg) | `#ffffff1f` | Behind a link in the header under the pointer (12 %). |
| ![#00000040](design/colors/block-00000040.svg) | `#00000040` | The shadow under a button under the pointer (25 %). |
| ![#00000059](design/colors/block-00000059.svg) | `#00000059` | The strip with the notice at the bottom of the home page's footer (35 %). |

## The development apps

Nexus's design, in the windows of the apps in `dev/`.

### Nexus Release Tool

The release tool's window takes Nexus's colors as a theme for core's widgets. It sets them with `create_app(theme=NEXUS)`. Its style is in `dev/nrt/nexus_release_tool/style.py`. Its states are the apps' state family. The pill of the step that runs now is dark blue `#2f5d7c` all over, with white text.

Text colors:

- `#c0c0c0` Silver: the text, the title, the boxes' values and captions, the buttons, the tabs and the fields.

  ![Sample text in #c0c0c0](design/colors/text-c0c0c0.svg)

- `#010101` Ink: text on the teal accent (a selected row).

  ![Sample text in #010101](design/colors/text-010101.svg)

Background colors:

| Color | Hex | Used for |
| --- | --- | --- |
| ![#010101](design/colors/block-010101.svg) | `#010101` | Ink: the window, the header and the dialogs; the bottom of a button's or a box's sheen; every other row of a table. |
| ![#0f0f0f](design/colors/block-0f0f0f.svg) | `#0f0f0f` | Main color: the fields, lists and tables; the top of a button's or a box's sheen. |
| ![#17b6a7](design/colors/block-17b6a7.svg) | `#17b6a7` | Teal: the accent: the selection, the outline of a selected cell or a focused field, a button or pill under the pointer, the main action (Commit, Start new release, Retract), the progress bar. |
| ![#80808066](design/colors/block-80808066.svg) | `#80808066` | Dimmed silver (40 %): the borders of the fields, boxes, tabs and buttons, and a box's neutral edge. |

### Nexus Dashboard for PS5

The dashboard has the portal's Big Picture layout in Nexus's colors. It opens fullscreen. Its sizes are the portal's
`design.py`, copied in `dev/dash/nexus_dashboard/bigview.py`. `dev/dash/tests/test_bigview.py` fails when the two
differ. Its tiles are 244 px wide, and as high as what the tiles of the tab show. The icon is 184 px. The title
is 44 px. Minimize and close are the portal's 78 px symbols.

- `#c0c0c0` Silver: the open tab's frame and the line under the header, where the portal has white.
- `#17b6a7` Teal: a tile's or a symbol's frame with the focus, and its fill under the mouse.
- The output box under the tabs is 170 px high, the dashboard's own size.

## The apps' own colors

These colors come on top of the theme. They are in each app's `style.py` or in the code that uses them.

### Gaming apps

PS Remote Play, XB Remote Play, PS5 Controller Manager, PCSX2, PPSSPP, RPCS3, shadPS4, Vita3K and Xenia. The emulator managers take their look from `core/ps5_core/gaming.py`. It is a black design of their own, whatever the theme, in five colors: black, the blue, green, orange and silver.

Text colors:

- `#5b93da` Links on a dark window in PS Remote Play, XB Remote Play, PCSX2, PPSSPP, RPCS3, shadPS4, Vita3K and Xenia. PS5 Controller Manager uses it for its lit parts.

  ![Sample text in #5b93da](design/colors/text-5b93da.svg)

- `#ffffff` Text on the blue primary button in PS Remote Play and XB Remote Play, and on the shortcut artwork.

  ![Sample text in #ffffff](design/colors/text-ffffff.svg)

- `#c0c0c0` Silver, every text in the emulator managers. It is also on the blue primary button, the table header and the chosen tab, and the info symbol's sign and text.

  ![Sample text in #c0c0c0](design/colors/text-c0c0c0.svg)

Background colors:

| Color | Hex | Used for |
| --- | --- | --- |
| ![#0a55b0](design/colors/block-0a55b0.svg) | `#0a55b0` | Gaming blue: the primary button and hover borders. It is the gaming apps' color. Their icon has been a blue controller with circuits since 30-12-2026. In the emulator managers it is a state symbol's sign while all is well. |
| ![#ef6c00](design/colors/block-ef6c00.svg) | `#ef6c00` | Orange in the emulator managers: a state symbol's sign when not all is well, and error text. It takes the place of red. |
| ![#000000](design/colors/block-000000.svg) | `#000000` | The emulator managers' window, whatever the theme, and the round symbols' circle. |
| ![#050505](design/colors/block-050505.svg) | `#050505` | The emulator managers' fields and tables. |
| ![#0c0c0c](design/colors/block-0c0c0c.svg) | `#0c0c0c` | The emulator managers' every other table row. |
| ![#1a1a1a](design/colors/block-1a1a1a.svg) | `#1a1a1a` | The top of a pill's sheen in the emulator managers. |
| ![#0a0a0a](design/colors/block-0a0a0a.svg) | `#0a0a0a` | The bottom of a pill's sheen in the emulator managers. |
| ![#333333](design/colors/block-333333.svg) | `#333333` | The emulator managers' lines and the round symbols' ring. |
| ![#2a6cc4](design/colors/block-2a6cc4.svg) | `#2a6cc4` | Gaming blue on hover. |
| ![#08448d](design/colors/block-08448d.svg) | `#08448d` | Gaming blue while pressed. |
| ![#0a55b01a](design/colors/block-0a55b01a.svg) | `#0a55b01a` | Blue tint (10 %): hover, every other table row. |
| ![#0a55b059](design/colors/block-0a55b059.svg) | `#0a55b059` | Blue line (35 %): outlines, a pressed button. |
| ![#80808080](design/colors/block-80808080.svg) | `#80808080` | Disabled (50 % gray). |
| ![#5b93da](design/colors/block-5b93da.svg) | `#5b93da` | PS5 Controller Manager: lit parts of the controller, the chosen card. |
| ![#0b1d3a](design/colors/block-0b1d3a.svg) | `#0b1d3a` | shadPS4 shortcut artwork, top of the gradient. |
| ![#030810](design/colors/block-030810.svg) | `#030810` | shadPS4 shortcut artwork, bottom. |
| ![#16123a](design/colors/block-16123a.svg) | `#16123a` | RPCS3 shortcut artwork, top. |
| ![#05040f](design/colors/block-05040f.svg) | `#05040f` | RPCS3 shortcut artwork, bottom. |
| ![#0d2a4a](design/colors/block-0d2a4a.svg) | `#0d2a4a` | PPSSPP shortcut artwork, top. |
| ![#04080f](design/colors/block-04080f.svg) | `#04080f` | PPSSPP shortcut artwork, bottom. |
| ![#3a2c0d](design/colors/block-3a2c0d.svg) | `#3a2c0d` | Vita3K shortcut artwork, top. |
| ![#0f0b03](design/colors/block-0f0b03.svg) | `#0f0b03` | Vita3K shortcut artwork, bottom. |
| ![#000000](design/colors/block-000000.svg) | `#000000` | Remote Play's stream view. |

### DatStation

Text colors:

- `#4da3ef` Links on a dark window.

  ![Sample text in #4da3ef](design/colors/text-4da3ef.svg)

- `#0072ce` Links on a light window.

  ![Sample text in #0072ce](design/colors/text-0072ce.svg)

- `#e8505b` Circle: the History symbol (the face-button colors, as PS5 Controller Manager draws them).

  ![Sample text in #e8505b](design/colors/text-e8505b.svg)

- `#6f9fe8` Cross: the System Version History symbol.

  ![Sample text in #6f9fe8](design/colors/text-6f9fe8.svg)

- `#e48fc0` Square: the Region Codes symbol.

  ![Sample text in #e48fc0](design/colors/text-e48fc0.svg)

- `#ffd166` The PS News symbol.

  ![Sample text in #ffd166](design/colors/text-ffd166.svg)

Background colors:

| Color | Hex | Used for |
| --- | --- | --- |
| ![#003791](design/colors/block-003791.svg) | `#003791` | PlayStation blue. |
| ![#0072ce](design/colors/block-0072ce.svg) | `#0072ce` | PlayStation light blue: hover borders. |
| ![#1a85e0](design/colors/block-1a85e0.svg) | `#1a85e0` | Blue on hover. |
| ![#00589f](design/colors/block-00589f.svg) | `#00589f` | Blue while pressed. |

### PS5 PlayStation Quiz

A black window with the gaming blue of the emulator managers.

Text colors:

- `#5b93da` Links on the black window.

  ![Sample text in #5b93da](design/colors/text-5b93da.svg)

- `#3dbf9c` Triangle: the Quick Quiz symbol, in the face-button colors PS5 Controller Manager draws.

  ![Sample text in #3dbf9c](design/colors/text-3dbf9c.svg)

- `#e8505b` Circle: the Scores & Trophies symbol.

  ![Sample text in #e8505b](design/colors/text-e8505b.svg)

- `#6f9fe8` Cross: the Music symbol.

  ![Sample text in #6f9fe8](design/colors/text-6f9fe8.svg)

- `#e48fc0` Square: the Menu symbol.

  ![Sample text in #e48fc0](design/colors/text-e48fc0.svg)

- `#ffd700` Gold: a perfect round, gold stars.

  ![Sample text in #ffd700](design/colors/text-ffd700.svg)

- `#c0c0c0` Silver stars.

  ![Sample text in #c0c0c0](design/colors/text-c0c0c0.svg)

- `#cd7f32` Bronze stars.

  ![Sample text in #cd7f32](design/colors/text-cd7f32.svg)

- `#2e7d32` Right answers: the count and the feedback.

  ![Sample text in #2e7d32](design/colors/text-2e7d32.svg)

- `#ef6c00` Wrong answers: the count. It also shows that little time is left.

  ![Sample text in #ef6c00](design/colors/text-ef6c00.svg)

Background colors:

| Color | Hex | Used for |
| --- | --- | --- |
| ![#000000](design/colors/block-000000.svg) | `#000000` | The window's background and the menu. |
| ![#111418](design/colors/block-111418.svg) | `#111418` | Tiles and cards. |
| ![#1a1a1a](design/colors/block-1a1a1a.svg) | `#1a1a1a` | The top of a button's gradient, as Compute Units' pills. |
| ![#0a0a0a](design/colors/block-0a0a0a.svg) | `#0a0a0a` | The bottom of a button's gradient. |
| ![#262b33](design/colors/block-262b33.svg) | `#262b33` | The edge of tiles and cards. |
| ![#0b0d10](design/colors/block-0b0d10.svg) | `#0b0d10` | Lists, tables and a pressed button. |
| ![#0a55b0](design/colors/block-0a55b0.svg) | `#0a55b0` | Gaming blue: a tile's left edge, the primary button, the time bar and the selection. |
| ![#2a6cc4](design/colors/block-2a6cc4.svg) | `#2a6cc4` | Blue on hover. |
| ![#08448d](design/colors/block-08448d.svg) | `#08448d` | Blue while pressed. |
| ![#0a55b01a](design/colors/block-0a55b01a.svg) | `#0a55b01a` | Blue tint at 10 %, under the pointer. |
| ![#0a55b059](design/colors/block-0a55b059.svg) | `#0a55b059` | Blue line at 35 %, the outline of a button. |
| ![#2e7d32](design/colors/block-2e7d32.svg) | `#2e7d32` | A right answer's button. |
| ![#c62828](design/colors/block-c62828.svg) | `#c62828` | A wrong answer's button. |

### Upscaler

Text colors:

- `#3fc8cf` Links on a dark window.

  ![Sample text in #3fc8cf](design/colors/text-3fc8cf.svg)

- `#0e6f75` Links on a light window.

  ![Sample text in #0e6f75](design/colors/text-0e6f75.svg)

Background colors:

| Color | Hex | Used for |
| --- | --- | --- |
| ![#8a5a2e](design/colors/block-8a5a2e.svg) | `#8a5a2e` | Copper: boxes, white text on them. |
| ![#0e6f75](design/colors/block-0e6f75.svg) | `#0e6f75` | Teal: boxes, white text on them. |
| ![#26a9b0](design/colors/block-26a9b0.svg) | `#26a9b0` | Cyan, the icon's: button outlines. |

### PS5 Board Test (board)

Text colors:

- `#9aa0a6` Muted: versions, hints, notes, baselines, the in-game and overlay labels.

  ![Sample text in #9aa0a6](design/colors/text-9aa0a6.svg)

- `#e6e6e6` Text in the results and history views, on idle buttons, the overlay's values.

  ![Sample text in #e6e6e6](design/colors/text-e6e6e6.svg)

- `#e8e8e8` Code blocks in the README view.

  ![Sample text in #e8e8e8](design/colors/text-e8e8e8.svg)

- `#d0d0d0` The log; a disabled Clean up logs button.

  ![Sample text in #d0d0d0](design/colors/text-d0d0d0.svg)

- `#1a1a1a` Text on the yellow running button.

  ![Sample text in #1a1a1a](design/colors/text-1a1a1a.svg)

- `#333333` Labels on the graph's bars.

  ![Sample text in #333333](design/colors/text-333333.svg)

- `#e57373` Error findings; a worse result in the history; the log's errors; error labels; the in-game error.

  ![Sample text in #e57373](design/colors/text-e57373.svg)

- `#ffb74d` Warning findings; the log's warnings; the in-game warning.

  ![Sample text in #ffb74d](design/colors/text-ffb74d.svg)

- `#64b5f6` Info and hint findings.

  ![Sample text in #64b5f6](design/colors/text-64b5f6.svg)

- `#81c784` A better result in the history; the log's success; the in-game ok.

  ![Sample text in #81c784](design/colors/text-81c784.svg)

- `#ce93d8` Log: hint; the Show in log link; the in-game accent; the overlay's frame rate and thin border.

  ![Sample text in #ce93d8](design/colors/text-ce93d8.svg)

- `#90a4ae` Log: note.

  ![Sample text in #90a4ae](design/colors/text-90a4ae.svg)

- `#ffffff` README table headings.

  ![Sample text in #ffffff](design/colors/text-ffffff.svg)

Background colors:

| Color | Hex | Used for |
| --- | --- | --- |
| ![#111418](design/colors/block-111418.svg) | `#111418` | The log; the overlay's background (82 %). |
| ![#1e1f24](design/colors/block-1e1f24.svg) | `#1e1f24` | The results and history views; code blocks in the README view. |
| ![#14161c](design/colors/block-14161c.svg) | `#14161c` | The results card. |
| ![#2a2f37](design/colors/block-2a2f37.svg) | `#2a2f37` | The log's border. |
| ![#3a3f4a](design/colors/block-3a3f4a.svg) | `#3a3f4a` | The borders of the preview, setup, checks and stat cards. |
| ![#555555](design/colors/block-555555.svg) | `#555555` | The screenshot's border. |
| ![#888888](design/colors/block-888888.svg) | `#888888` | README table borders. |
| ![#3a3f4b](design/colors/block-3a3f4b.svg) | `#3a3f4b` | Idle buttons; README table headings; Clean up logs, disabled. |
| ![#b71c1c](design/colors/block-b71c1c.svg) | `#b71c1c` | Clean up logs under the pointer and pressed. |
| ![#1565c0](design/colors/block-1565c0.svg) | `#1565c0` | The GPU score box: the info blue. |
| ![#ad1457](design/colors/block-ad1457.svg) | `#ad1457` | System overview: cores. |
| ![#00796b](design/colors/block-00796b.svg) | `#00796b` | System overview: threads. |
| ![#3949ab](design/colors/block-3949ab.svg) | `#3949ab` | System overview: upload speed. |
| ![#6d4c41](design/colors/block-6d4c41.svg) | `#6d4c41` | System overview: NVMe. |
| ![#5e35b1](design/colors/block-5e35b1.svg) | `#5e35b1` | System overview: packages. |
| ![#00838f](design/colors/block-00838f.svg) | `#00838f` | System overview: BIOS; the graph's sixth series. |
| ![#5d4037](design/colors/block-5d4037.svg) | `#5d4037` | The graph's seventh series. |

### Other apps

Text colors:

- `#b8b8c8` System Overlay: the names of the values.

  ![Sample text in #b8b8c8](design/colors/text-b8b8c8.svg)

- `#dddddd` Remote Play's stream view.

  ![Sample text in #dddddd](design/colors/text-dddddd.svg)

- `#ffb74d` SFTP: the password warning.

  ![Sample text in #ffb74d](design/colors/text-ffb74d.svg)

- `#e57373` SFTP: password advice not followed.

  ![Sample text in #e57373](design/colors/text-e57373.svg)

- `#81c784` SFTP: password advice followed.

  ![Sample text in #81c784](design/colors/text-81c784.svg)

- `#2e7d32` Installer Tests: passed.

  ![Sample text in #2e7d32](design/colors/text-2e7d32.svg)

Background colors:

| Color | Hex | Used for |
| --- | --- | --- |
| ![#1565c0](design/colors/block-1565c0.svg) | `#1565c0` | CEC Manager: the adapter and display boxes. |
| ![#000000](design/colors/block-000000.svg) | `#000000` | PS5 Controller Manager: the light bar off. |
| ![#c62828](design/colors/block-c62828.svg) | `#c62828` | SFTP: the errors button. |
| ![#3dbf9c](design/colors/block-3dbf9c.svg) | `#3dbf9c` | PS5 Controller Manager: the triangle button. |
| ![#e8505b](design/colors/block-e8505b.svg) | `#e8505b` | PS5 Controller Manager: the circle button. |
| ![#6f9fe8](design/colors/block-6f9fe8.svg) | `#6f9fe8` | PS5 Controller Manager: the cross button. |
| ![#e48fc0](design/colors/block-e48fc0.svg) | `#e48fc0` | PS5 Controller Manager: the square button. |
| ![#0050ff](design/colors/block-0050ff.svg) | `#0050ff` | PS5 Controller Manager light bar: blue (the default). |
| ![#ff2020](design/colors/block-ff2020.svg) | `#ff2020` | Light bar: red. |
| ![#10d040](design/colors/block-10d040.svg) | `#10d040` | Light bar: green. |
| ![#a020f0](design/colors/block-a020f0.svg) | `#a020f0` | Light bar: purple. |
| ![#ffffff](design/colors/block-ffffff.svg) | `#ffffff` | Light bar: white. |
| ![#ff0000](design/colors/block-ff0000.svg) | `#ff0000` | The light bar's color wheel: red. |
| ![#ffff00](design/colors/block-ffff00.svg) | `#ffff00` | Color wheel: yellow. |
| ![#00ff00](design/colors/block-00ff00.svg) | `#00ff00` | Color wheel: green. |
| ![#00ffff](design/colors/block-00ffff.svg) | `#00ffff` | Color wheel: cyan. |
| ![#0000ff](design/colors/block-0000ff.svg) | `#0000ff` | Color wheel: blue. |
| ![#ff00ff](design/colors/block-ff00ff.svg) | `#ff00ff` | Color wheel: magenta. |
| ![#04060c](design/colors/block-04060c.svg) | `#04060c` | Portal: the intro's backdrop, `PORTAL_COLORS.intro_backdrop`. |
| ![#1b1b1b](design/colors/block-1b1b1b.svg) | `#1b1b1b` | Portal: the outline of the update badge on a tile, `PORTAL_COLORS.mark_edge`. |
| ![#808080](design/colors/block-808080.svg) | `#808080` | Portal: a category tab on hover (16 %), `PORTAL_COLORS.tab_hover`. |

## The portal's colors, sizes and fonts

The portal's default design is `portal/ps5_portal/design.py`, beside its colors in `PORTAL_THEMES`. A size is in pixels on a window 1000 pixels high or higher. A lower window draws the view smaller. `Size(full, least)` is a size at full scale and the least it shrinks to. A share is a part of the screen.

### The portal's own colors

Every color of the portal is in `PORTAL_THEMES`. Its own colors are `PORTAL_COLORS`, a `PortalColors` in `core/ps5_core/theme.py`, the same in each of its themes. The rest come from the theme.

| Name | Color | What it is |
|---|---|---|
| `box` | `white` | the box of the "i" and of the installed count beside the title |
| `box_text` | `#1b1b1b` | the letter and the figure in such a box |
| `line` | `white` | the line between the row of symbols and the category strip |
| `on_orange` | `white` | text on the suite's orange: the stage, the banners, the intro's banner |
| `tab_text` | `white` | the open category's name |
| `tab_frame` | `white` | the open category's frame |
| `tab_hover` | `rgba(128,128,128,40)` | a category's name under the mouse |
| `tab_hover_frame` | `#a0a0a0` | the open category's frame and name under the mouse |
| `mark_edge` | `#1b1b1b` | the outline of the dot and the circle on a tile, and of a symbol's badge |
| `mark_text` | `white` | the sign in a tile's circle and the figure on a symbol's badge |
| `bolt_edge` | `black` | the outline of a charging battery's bolt |
| `intro_backdrop` | `#04060c` | behind the intro |
| `intro_text` | `#ffffff` | the suite's name on the intro, and the light of its glow |
| `tour_backdrop` | `black` | around the Portal Tour's video and under its keys' line |
| `tour_text` | `#c0c0c0` | the Portal Tour's keys' line |

### The scale

| Name | Value | What it is |
|---|---|---|
| `FULL_HEIGHT` | `1000` | a window this high or higher is drawn at full size, a lower one smaller |
| `SMALLEST` | `0.68` | 1280 x 720, the screen of a handheld, is about this |
| `SYMBOL_SMALLEST` | `0.5` | the row's symbols on a narrow screen: never smaller than this part of their size |

### The window

| Name | Value | What it is |
|---|---|---|
| `MARGIN` | `48` | left and right |
| `MARGIN_TOP, MARGIN_BOTTOM` | `28, 20` | over the header and under the keys' line |
| `ROW_GAP` | `16` | between the header, the status, the symbols, the strip, the tiles and the keys' line |
| `HEADER_GAP` | `12` | between the title and ☰, and between the parts of the title row |

### The header: the title, the line under it and the boxes beside it

| Name | Value | What it is |
|---|---|---|
| `TITLE_FONT` | `Size(44)` | the suite's name |
| `HINT_FONT` | `Size(18, 13)` | the line under the title: what the open category is for |
| `BOX_FONT` | `Size(14, 11)` | the orange stage box and the white installed box beside the title |
| `BOX_RADIUS` | `6` | the boxes' corners |
| `BOX_PAD` | `(2, 8)` | top and bottom, left and right |
| `INFO_SIZE, INFO_SIDE` | `22, 24` | the "i" beside the title before its first set_side; then as high as the stage's box |
| `INFO_RADIUS` | `0.26` | of the "i"'s side: its corners |
| `INFO_FONT` | `0.72` | of the "i"'s side: its letter |
| `BANNER_FONT` | `Size(16, 12)` | the orange line of a portal from a checkout, over the header |
| `BANNER_PAD` | `(6, 10)` | not scaled |
| `RESTART_FONT` | `16` | the title row's restart button, not scaled |

### The status over the symbols

| Name | Value | What it is |
|---|---|---|
| `STATUS_FONT` | `Size(22, 14)` | the weather, the loads and the clock |
| `STATUS_GAP` | `8` | between the weather's symbol, its text and the rest of the line |
| `PLACE_W` | `220` | the weather's place name in the status: at most this wide, else it ends in … |

### The row of symbols

| Name | Value | What it is |
|---|---|---|
| `SYMBOL_PX` | `78` | a header symbol (owner, 05-11-2026): a square this large, its glyph GLYPH_PX |
| `SYMBOL_GAP` | `6` | between the row's symbols (owner, 25-11-2026: a compacter row, for Discord) |
| `GLYPH_PX` | `56` | the glyph inside a symbol |
| `SYMBOL_RADIUS` | `16` | the frame with the focus or under the mouse |
| `BADGE_FONT` | `Size(15, 11)` | the figure on a symbol's corner |
| `BADGE_PAD` | `(2, 10)` | around the figure: in height and in width |

### A device's battery in the header (owner, 22-11-2026): upright, its level under it

| Name | Value | What it is |
|---|---|---|
| `BATTERY_W, BATTERY_H` | `58, 84` | the battery with its level under it |
| `BATTERY_FONT` | `Size(17, 10)` | the level, as 82% |

### The updates' notice beside the installed count, and the orange banner beside the category strip

| Name | Value | What it is |
|---|---|---|
| `NOTICE_FONT` | `Size(18, 13)` | the notice of updates, as 1 update |
| `NOTICE_RADIUS` | `8` | the notice's and the banner's frame |
| `NOTICE_PAD` | `(4, 10)` | around the notice: top and bottom, left and right |
| `UPDATE_FONT` | `Size(18, 13)` | the banner of a newer portal |
| `UPDATE_PAD` | `(4, 14)` | around the banner: top and bottom, left and right |

### The category strip

| Name | Value | What it is |
|---|---|---|
| `TAB_FONT` | `Size(24, 15)` | a category's name |
| `TAB_PAD` | `(10, 26)` | around a category's name: top and bottom, left and right |
| `TAB_RADIUS` | `10` | the corners of the open category's frame |
| `TAB_EDGE` | `Size(2, 1)` | the white frame of the open category |
| `TAB_GAP` | `6` | between the tabs, not scaled |

### The tiles

| Name | Value | What it is |
|---|---|---|
| `TILE_W, TILE_H` | `244, 270` | no text under the name: marks on the icon say its state (owner, 16-12-2026) |
| `ICON_PX` | `184` | the icon on a tile |
| `GAP` | `20` | between the tiles |
| `TILE_RADIUS` | `22` | the frame with the focus or under the mouse |
| `ICON_TOP` | `18` | the icon's distance from the tile's top |
| `MARK_PX` | `28` | a mark in the icon's lower corners: the triangle with a ! of an app that changes the board at the left, and the dot of an update or the symbol of what runs at the right |
| `REINSTALL_BADGE` | `36` | the circle of a reinstall on the icon |
| `NAME_FONT` | `Size(22, 15)` | the app's name on its tile |
| `NAME_GAP, NAME_H` | `12, 56` | the name under the icon: its distance from it and its room (two lines) |

### The Settings page

| Name | Value | What it is |
|---|---|---|
| `PILL_W` | `300` | a pill on the Settings page: a rounded rectangle (owner, 01-11-2026) as wide as an emulator manager's pill (owner, 04-12-2026) |
| `PILL_MIN_H` | `64` | the least height of a pill |
| `PILL_RADIUS` | `16` | a pill's corners |
| `PILL_ALPHA` | `150` | a pill that is not active (no focus, no mouse) shows the wallpaper through it |
| `PILL_PAD` | `6` | around a pill's value and caption |
| `PILL_VALUE_FONT` | `Size(22, 14)` | a pill's value |
| `PILL_CAPTION_FONT` | `Size(13, 11)` | a pill's caption under its value |
| `SETTING_H` | `84` | a pill on the Settings page: its value and its caption, this high (owner, 04-12-2026) |
| `SETTING_COLUMNS` | `5` | the Settings page's pills in rows of this many (owner, 04-12-2026) |
| `SETTING_GAPS` | `(24, 14)` | between the pills: across and down |
| `SETTINGS_GAP` | `16` | between the Settings heading and the pills |

### The line at the bottom that says what the keys do

| Name | Value | What it is |
|---|---|---|
| `KEYS_FONT` | `Size(24, 16)` | what the keys and the buttons do |

### The intro: its parts as a share of the screen

| Name | Value | What it is |
|---|---|---|
| `LOGO_SHARE` | `0.26` | the intro's icon: this part of the screen's shorter side |
| `INTRO_NAME` | `(0.055, 18)` | the suite's name: this part of the screen's height, at least this many px |
| `INTRO_BANNER_FONT` | `(0.03, 14)` | the update banner on the intro |

### The Sys info window and the Portal Tour

| Name | Value | What it is |
|---|---|---|
| `VALUE_PX` | `300` | a value in the Sys info window wraps beyond this width |
| `SECTION_GAP` | `8` | over a Sys info section's heading, but the first |
| `TOUR_HINT_FONT, TOUR_HINT_PAD` | `16, 8` | the keys' line under the Portal Tour |

### The Wallpaper picker

| Name | Value | What it is |
|---|---|---|
| `PREVIEW_SIZE` | `(640, 360)` | the preview of a picture: 16:9 |
| `STEP_BUTTON` | `56` | the width of ◀ and ▶ |

## Icons

Every icon of the suite and where it is used. `tools/design_icons.py` reads most of this from the repository, so it stays current.

### The suite's icon

| Icon | File | Used for |
| --- | --- | --- |
| <img src="portal/images/ps5-bazzite-suite.webp" width="48" alt=""> | `portal/images/ps5-bazzite-suite.webp` | The portal's window icon and its tray icon. |
| <img src="portal/images/ps5-bazzite-suite-1024.webp" width="48" alt=""> | `portal/images/ps5-bazzite-suite-1024.webp` | The portal's intro. |
| <img src="portal/images/ps5-bazzite-suite-128.png" width="48" alt=""> | `portal/images/ps5-bazzite-suite-128.png` | The portal's menu entry and Desktop icon. |
| <img src="portal/images/apps/portal.webp" width="48" alt=""> | `portal/images/apps/portal.webp` | The portal's own tile. |
| <img src="docs/images/wiki-icon.webp" width="48" alt=""> | `docs/images/wiki-icon.webp` | The wiki's header logo, its home page's footer and its favicon (with the .png). |
| <img src="dev/nrt/images/nexus-release-tool.webp" width="48" alt=""> | `dev/nrt/images/nexus-release-tool.webp` | Every development app's icon in dev/<name>/images/: the Nexus drawing, as Nexus's apps have it. |

### The category icons

Every app has the icon of its category. `icons/categories.toml` assigns them, and `tools/sync_icons.py` copies each category's icon from `icons/<category>/` to the app's `images/`, the portal's `images/apps/` and `images/categories/`, and the wiki. The wiki's App categories page shows each app with its icon.

| Icon | Category | Apps |
| --- | --- | --- |
| <img src="icons/gaming/gaming-128.png" width="64" alt=""> | Gaming | PS5 DatStation (`datstation`)<br>PS5 Game Loader (`loader`)<br>PS5 KytyPS5 Manager (`kytyps5`)<br>PS5 PCSX2 Manager (`pcsx2`)<br>PS5 PPSSPP Manager (`ppsspp`)<br>PS5 PlayStation Quiz (`quiz`)<br>PS5 RPCS3 Manager (`rpcs3`)<br>PS5 Vita3K Manager (`vita3k`)<br>PS5 Xenia Manager (`xenia`)<br>PS5 shadPS4 Manager (`shadps4`)<br>Remote Play (`remoteplay`)<br>XBOX Remote Play (`clb`) |
| <img src="icons/graphics/graphics-128.png" width="64" alt=""> | Graphics | PS5 Upscaler Manager (`upscaler`) |
| <img src="icons/management/management-128.png" width="64" alt=""> | Management | PS5 Bluetooth Manager (`bluetooth`)<br>PS5 CEC Manager (`cec`)<br>PS5 Controller Manager (`controller`)<br>PS5 Password Manager (`password`)<br>PS5 SFTP Manager (`sftp`)<br>PS5 Screen Manager (`turing`)<br>PS5 Webcam Manager (`webcam`) |
| <img src="icons/sustainable/sustainable-128.png" width="64" alt=""> | Sustainable | PS5 Board Test (`board`)<br>PS5 Compute Units (`compute`)<br>PS5 Cores and Threads (`cores`)<br>PS5 Fan Controller (`fan`)<br>PS5 Flight Recorder (`flight`)<br>PS5 GPU Manager (`gpu`)<br>PS5 Memory Manager (`vram`)<br>PS5 SSD Check (`ssd`)<br>PS5 System Overlay (`overlay`) |
| <img src="icons/system/system-128.png" width="64" alt=""> | System | PS5 Garbage Remover (`garbage`)<br>PS5 Quickfix (`quickfix`) |

### The portal's symbols

Drawn with QPainter in the portal's `glyphs.py`, in the theme's text color. Each function draws one.

| Name | What it shows |
| --- | --- |
| `install` | An arrow down into a tray. |
| `reinstall` | A circular arrow. |
| `uninstall` | A waste bin. |
| `refresh` | Two arrows that chase each other around a circle. |
| `chip` | A processor: a square with pins on every side. |
| `install_apps` | Three apps of a grid of four, an arrow down in the place of the fourth. |
| `install_updates` | A circular arrow around an arrow down. |
| `menu` | ☰: three bars. |
| `minimize` | A bar: the portal hides in the system tray. As bold as the close symbol beside it. |
| `close` | A cross: the portal's exit. |
| `book` | An open book: the wiki. |
| `play` | A play triangle in a circle: the Portal Tour. |
| `globe` | A globe: the website. |
| `changelog` | A clock: the changelog. |
| `steam` | Steam: a disc with a piston's rod cut out of it, a large ring at its head and a small one at its foot. |
| `discord` | Discord: a round, wide face on two short legs, its two eyes cut out of it. |
| `folder` | A folder: the file manager. |
| `youtube` | A screen with a play triangle. |
| `twitch` | Twitch: a speech bubble with its lower right corner cut off, a tail at the bottom left and two eyes inside. |
| `github` | GitHub: a disc with a cat cut out of it, its head with two ears, its body and its tail. |
| `bluetooth` | The Bluetooth rune. |
| `network` | Three arcs over a dot: the network. |
| `volume` | A loudspeaker with two waves of sound: the volume. |
| `screen` | A screen on its foot: the display. |
| `camera` | A camera: the screenshot app. |

### The desktop style's icons

Icons the apps take from the desktop's style or icon theme, so they look different on every desktop. The name is Qt's standard pixmap or the icon theme's name.

| Name | Used by |
| --- | --- |
| `SP_BrowserReload` | Nexus Dependencies for PS5 |
| `SP_MessageBoxInformation` | PS5 Board Test, Nexus Dependencies for PS5 |
| `SP_MessageBoxWarning` | PS5 Board Test |
| `view-refresh` | Nexus Dependencies for PS5 |

### Material Design icons in the wiki

Drawn by MkDocs Material in the wiki's colors.

| Icon | Name | Pages |
| --- | --- | --- |
| <img src="https://cdn.jsdelivr.net/npm/@mdi/svg@7.4.47/svg/chip.svg" width="24" alt=""> | `material-chip` | What is the PlayStation 5? |
| <img src="https://cdn.jsdelivr.net/npm/@mdi/svg@7.4.47/svg/code-braces.svg" width="24" alt=""> | `material-code-braces` | Development |
| <img src="https://cdn.jsdelivr.net/npm/@mdi/svg@7.4.47/svg/download.svg" width="24" alt=""> | `material-download` | PS5 Bazzite Suite { .home-hero__lead } |
| <img src="https://cdn.jsdelivr.net/npm/@mdi/svg@7.4.47/svg/expansion-card.svg" width="24" alt=""> | `material-expansion-card` | PS5 Bazzite Suite { .home-hero__lead } |
| <img src="https://cdn.jsdelivr.net/npm/@mdi/svg@7.4.47/svg/eye-off-outline.svg" width="24" alt=""> | `material-eye-off-outline` | Privacy |
| <img src="https://cdn.jsdelivr.net/npm/@mdi/svg@7.4.47/svg/fan.svg" width="24" alt=""> | `material-fan` | PS5 Bazzite Suite { .home-hero__lead } |
| <img src="https://cdn.jsdelivr.net/npm/@mdi/svg@7.4.47/svg/gamepad-variant.svg" width="24" alt=""> | `material-gamepad-variant` | PS5 Bazzite Suite { .home-hero__lead } |
| <img src="https://cdn.jsdelivr.net/npm/@mdi/svg@7.4.47/svg/github.svg" width="24" alt=""> | `material-github` | GitHub settings |
| <img src="https://cdn.jsdelivr.net/npm/@mdi/svg@7.4.47/svg/harddisk.svg" width="24" alt=""> | `material-harddisk` | PS5 Linux boot partition |
| <img src="https://cdn.jsdelivr.net/npm/@mdi/svg@7.4.47/svg/image-multiple-outline.svg" width="24" alt=""> | `material-image-multiple-outline` | Covers from SteamGridDB |
| <img src="https://cdn.jsdelivr.net/npm/@mdi/svg@7.4.47/svg/linux.svg" width="24" alt=""> | `material-linux` | What is Bazzite? |
| <img src="https://cdn.jsdelivr.net/npm/@mdi/svg@7.4.47/svg/lock-open-variant.svg" width="24" alt=""> | `material-lock-open-variant` | PS5 Bazzite Suite { .home-hero__lead } |
| <img src="https://cdn.jsdelivr.net/npm/@mdi/svg@7.4.47/svg/play-circle-outline.svg" width="24" alt=""> | `material-play-circle-outline` | Portal Tour |
| <img src="https://cdn.jsdelivr.net/npm/@mdi/svg@7.4.47/svg/record-rec.svg" width="24" alt=""> | `material-record-rec` | Recording and screenshots |
| <img src="https://cdn.jsdelivr.net/npm/@mdi/svg@7.4.47/svg/shape-outline.svg" width="24" alt=""> | `material-shape-outline` | App categories |
| <img src="https://cdn.jsdelivr.net/npm/@mdi/svg@7.4.47/svg/shield-lock-outline.svg" width="24" alt=""> | `material-shield-lock-outline` | Security |
| <img src="https://cdn.jsdelivr.net/npm/@mdi/svg@7.4.47/svg/sitemap-outline.svg" width="24" alt=""> | `material-sitemap-outline` | Architecture and consistency |
| <img src="https://cdn.jsdelivr.net/npm/@mdi/svg@7.4.47/svg/speedometer.svg" width="24" alt=""> | `material-speedometer` | PS5 Bazzite Suite { .home-hero__lead } |
| <img src="https://cdn.jsdelivr.net/npm/@mdi/svg@7.4.47/svg/stethoscope.svg" width="24" alt=""> | `material-stethoscope` | PS5 Bazzite Suite { .home-hero__lead } |
| <img src="https://cdn.jsdelivr.net/npm/@mdi/svg@7.4.47/svg/tag-outline.svg" width="24" alt=""> | `material-tag-outline` | Releases |
| <img src="https://cdn.jsdelivr.net/npm/@mdi/svg@7.4.47/svg/television.svg" width="24" alt=""> | `material-television` | PS5 Bazzite Suite { .home-hero__lead } |
| <img src="https://cdn.jsdelivr.net/npm/@mdi/svg@7.4.47/svg/television-play.svg" width="24" alt=""> | `material-television-play` | PS5 Bazzite Suite { .home-hero__lead } |
| <img src="https://cdn.jsdelivr.net/npm/@mdi/svg@7.4.47/svg/tray-arrow-down.svg" width="24" alt=""> | `material-tray-arrow-down` | Install |
| <img src="https://cdn.jsdelivr.net/npm/@mdi/svg@7.4.47/svg/video-wireless-outline.svg" width="24" alt=""> | `material-video-wireless-outline` | Remote Play: the stream's threads |
| <img src="https://cdn.jsdelivr.net/npm/@mdi/svg@7.4.47/svg/view-dashboard-outline.svg" width="24" alt=""> | `material-view-dashboard-outline` | Dashboard |
| <img src="https://cdn.jsdelivr.net/npm/@mdi/svg@7.4.47/svg/view-grid-outline.svg" width="24" alt=""> | `material-view-grid-outline` | Apps |

### Characters as icons

Characters of the font that the apps use as icons in labels and buttons.

| App | Characters |
| --- | --- |
| Portal | ▶ ◀ ● ☰ |
| Every app on core | ✓ ● ↻ |
| Nexus Dependencies for PS5 | ✓ ✗ |
| Nexus Installer Tests | ✓ ✗ |
| Nexus Release Tool | ● ↓ ↑ |
| PS5 Board Test | ✔ ✖ ✕ ⚠ ▶ ■ ↓ ↑ › 💡 🎮 |
| PS5 Compute Units | ■ ● |
| PS5 Controller Manager | ✓ ✕ › △ ○ □ |
| PS5 Cores and Threads | ■ |
| PS5 DatStation | ← ○ □ ◇ ◆ |
| PS5 GPU Manager | ✔ ✖ ⚠ ▶ ● |
| PS5 Game Loader | ☰ |
| PS5 Memory Manager | ✔ ✖ ▶ ■ ● |
| PS5 PlayStation Quiz | ← △ ○ □ ★ |
| PS5 Quickfix | ● ○ |
| PS5 SFTP Manager | ✓ ✗ ⚠ ↓ ↑ ← |
| PS5 Screen Manager | ↓ ↑ |
| PS5 System Overlay | ↓ ↑ |
| PS5 Webcam Manager | ✓ ● |
| Remote Play | ✓ ✗ |
