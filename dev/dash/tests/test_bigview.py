# SPDX-License-Identifier: GPL-3.0-or-later
"""The dashboard's view keeps the portal's sizes: bigview.py copies them from the portal's default design, as a
development app imports core only. A tile is higher than the portal's: it has a version under the name."""

from __future__ import annotations

import importlib.util
import sys

from nexus_dashboard import CHECKOUT, bigview

SAME = ("FULL_HEIGHT", "SMALLEST", "MARGIN", "MARGIN_TOP", "MARGIN_BOTTOM", "ROW_GAP", "HEADER_GAP", "TITLE_FONT",
        "HINT_FONT", "SYMBOL_PX", "GLYPH_PX", "SYMBOL_RADIUS", "TAB_FONT", "TAB_PAD", "TAB_RADIUS", "TAB_EDGE",
        "TAB_GAP", "TILE_W", "ICON_PX", "GAP", "TILE_RADIUS", "ICON_TOP", "REINSTALL_BADGE", "NAME_FONT",
        "NAME_GAP", "NAME_H", "KEYS_FONT")


def portal_design():
    path = CHECKOUT / "portal" / "ps5_portal" / "design.py"
    spec = importlib.util.spec_from_file_location("portal_design", path)
    module = importlib.util.module_from_spec(spec)
    # In sys.modules while it runs: its dataclass looks its module up there (Python 3.12 fails without it)
    sys.modules[spec.name] = module
    try:
        spec.loader.exec_module(module)
    finally:
        del sys.modules[spec.name]
    return module


def test_the_sizes_are_the_portals():
    design = portal_design()
    for name in SAME:
        mine, theirs = getattr(bigview, name), getattr(design, name)
        if hasattr(theirs, "full"):
            mine, theirs = (mine.full, mine.least), (theirs.full, theirs.least)
        assert mine == theirs, name


def test_the_scale_follows_the_height_as_the_portals():
    assert bigview.scale_for(1080) == 1.0
    assert bigview.scale_for(800) == 0.8
    assert bigview.scale_for(500) == bigview.SMALLEST
