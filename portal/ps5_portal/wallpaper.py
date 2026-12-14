# SPDX-License-Identifier: GPL-3.0-or-later
"""The portal's wallpaper: a picture of the user's own behind the header, the tabs and the tiles (owner,
20-10-2026). It must be at least MIN_WIDTH x MIN_HEIGHT and 16:9 (within RATIO_TOLERANCE), as PNG, JPEG or WebP, so
it fills the window without blurring or stretching. The portal keeps a copy in its state folder (the original may be
moved or deleted later), which the portal's --purge removes. The copy is WebP at WEBP_QUALITY (owner,
14-12-2026), else a copy of the file as it is; SOURCE records where it came from.

The wallpapers to choose from are the pictures in the Wallpapers folder (FOLDER, owner, 14-12-2026), which the
portal makes at start with the pictures it ships in it (SHIPPED: the example and the owner's own photo of Brăila at
Christmas, owner, 14-12-2026). It never deletes or changes anything in that folder. From 20-10-2026
to 14-12-2026 the portal listed the last 10 wallpapers chosen instead (wallpapers.json in the state folder).

The portal ships an example wallpaper (EXAMPLE, owner, 20-10-2026). It starts without a wallpaper, on the theme's
window color (owner, 04-12-2026; from 15-11-2026 it started with the example). USE_EXAMPLE in the state folder
records the choice of the example, NONE the choice of no wallpaper."""

from __future__ import annotations

import shutil
from pathlib import Path

from PyQt6.QtGui import QImage, QImageReader, QImageWriter

from . import ROOT, state_dir

MIN_WIDTH, MIN_HEIGHT = 1920, 1080
RATIO = 16 / 9
RATIO_TOLERANCE = 0.02                  # 1920 x 1080, 2560 x 1440, 3840 x 2160, and pictures a few pixels off
SUFFIXES = (".png", ".jpg", ".jpeg", ".webp")
NAME = "wallpaper"                      # wallpaper.<suffix> in the portal's state folder
SOURCE = "wallpaper-source"             # in the portal's state folder: the path the copy was made from
FOLDER = Path("Pictures") / "Wallpapers"    # in the home folder: the pictures to choose from
WEBP_QUALITY = 85
EXAMPLE = ROOT / "images" / "wallpaper-example.webp"
SHIPPED = (EXAMPLE, ROOT / "images" / "wallpaper-braila-christmas.webp")    # copied into a new Wallpapers folder
USE_EXAMPLE = "wallpaper-example"       # in the portal's state folder: the example was chosen
NONE = "wallpaper-none"                 # in the portal's state folder: no wallpaper was chosen
RULES = (f"A wallpaper must be a PNG, JPEG or WebP picture of at least {MIN_WIDTH} x {MIN_HEIGHT} pixels, "
         "in 16:9 (as 1920 x 1080, 2560 x 1440 or 3840 x 2160).")


def problem(path: Path) -> str:
    """Why *path* cannot be the wallpaper, or "" when it can. Reads only the picture's header."""
    if path.suffix.lower() not in SUFFIXES:
        return f"{path.name} is not a PNG, JPEG or WebP picture."
    reader = QImageReader(str(path))
    size = reader.size()
    if not reader.canRead() or not size.isValid():
        return f"{path.name} could not be read as a picture."
    width, height = size.width(), size.height()
    if width < MIN_WIDTH or height < MIN_HEIGHT:
        return f"{path.name} is {width} x {height} pixels: smaller than {MIN_WIDTH} x {MIN_HEIGHT}."
    if abs(width / height - RATIO) > RATIO * RATIO_TOLERANCE:
        return f"{path.name} is {width} x {height} pixels: not 16:9."
    return ""


def current(folder: Path | None = None) -> Path | None:
    """The wallpaper chosen (the copy of the user's picture), or None."""
    folder = folder or state_dir()
    return next((p for p in sorted(folder.glob(f"{NAME}.*")) if p.suffix.lower() in SUFFIXES), None)


def is_example(folder: Path | None = None) -> bool:
    """Whether the example is the wallpaper when the user has no picture of their own: only when it was chosen."""
    folder = folder or state_dir()
    return (folder / USE_EXAMPLE).is_file() and not (folder / NONE).is_file()


def shown(folder: Path | None = None, example: Path = EXAMPLE) -> Path | None:
    """The picture behind the portal: the user's own, else *example*; None when no wallpaper was chosen."""
    folder = folder or state_dir()
    if (chosen := current(folder)) is not None:
        return chosen
    return example if is_example(folder) and example.is_file() else None


def _clear(folder: Path) -> None:
    for old in folder.glob(f"{NAME}.*"):
        old.unlink(missing_ok=True)
    for mark in (USE_EXAMPLE, NONE, SOURCE):
        (folder / mark).unlink(missing_ok=True)


def remove(folder: Path | None = None) -> None:
    """No wallpaper any more: neither the user's own nor the example."""
    folder = folder or state_dir()
    _clear(folder)
    folder.mkdir(parents=True, exist_ok=True)
    (folder / NONE).touch()


def use_example(folder: Path | None = None) -> None:
    """The example wallpaper, in place of the user's own."""
    folder = folder or state_dir()
    _clear(folder)
    folder.mkdir(parents=True, exist_ok=True)
    (folder / USE_EXAMPLE).touch()


def to_webp(path: Path, target: Path) -> bool:
    """*path* saved as WebP at WEBP_QUALITY in *target*; False when it could not be read or written."""
    image = QImage(str(path))
    if image.isNull():
        return False
    writer = QImageWriter(str(target), b"webp")
    writer.setQuality(WEBP_QUALITY)
    if writer.write(image):
        return True
    target.unlink(missing_ok=True)
    return False


def choose(path: Path, folder: Path | None = None) -> Path:
    """Make *path* the wallpaper: a copy in the state folder, in place of the one before. The copy is WebP, else
    the file as it is (a WebP picture is copied as it is). Raises ValueError with the reason when the picture does
    not meet the rules (OSError when it cannot be copied)."""
    reason = problem(path)
    if reason:
        raise ValueError(f"{reason}\n\n{RULES}")
    folder = folder or state_dir()
    folder.mkdir(parents=True, exist_ok=True)
    suffix = path.suffix.lower()
    staged = folder / f".{NAME}-new.webp"
    if suffix == ".webp" or not to_webp(path, staged):
        staged = folder / f".{NAME}-new{suffix}"
        shutil.copyfile(path, staged)
    _clear(folder)
    target = folder / f"{NAME}{staged.suffix}"
    staged.replace(target)
    (folder / SOURCE).write_text(f"{path.absolute()}\n", encoding="utf-8")
    return target


def pictures_folder(home: Path | None = None) -> Path:
    """The Wallpapers folder: ~/Pictures/Wallpapers."""
    return (home or Path.home()) / FOLDER


def prepare(home: Path | None = None, shipped: tuple[Path, ...] = SHIPPED) -> Path:
    """The Wallpapers folder, made with a copy of each of *shipped* in it when it is not there yet. Returns the
    folder."""
    place = pictures_folder(home)
    if not place.is_dir():
        place.mkdir(parents=True, exist_ok=True)
        for picture in shipped:
            if picture.is_file():
                shutil.copyfile(picture, place / picture.name)
    return place


def pictures(place: Path) -> list[Path]:
    """The pictures in *place* the portal can read by their name (PNG, JPEG, WebP), sorted by name; [] without
    the folder. Whether each meets the rules is problem()'s to say."""
    try:
        found = [p for p in place.iterdir() if p.is_file() and p.suffix.lower() in SUFFIXES]
    except OSError:
        return []
    return sorted(found, key=lambda p: (p.name.lower(), p.name))


def source(folder: Path | None = None) -> Path | None:
    """Where the wallpaper chosen was copied from, or None (the example, none, or not recorded)."""
    folder = folder or state_dir()
    if current(folder) is None:
        return None
    try:
        text = (folder / SOURCE).read_text(encoding="utf-8").strip()
    except OSError:
        return None
    return Path(text) if text else None
