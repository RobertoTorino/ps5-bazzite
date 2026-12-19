# SPDX-License-Identifier: GPL-3.0-or-later
"""Nexus Improvements for PS5: the issues of every app, open, done and to copy to another suite. They are in
issues.json beside the package, and each suite keeps its own. A Nexus app (dev/), run from the checkout and never
released (owner, 06-12-2026)."""

from pathlib import Path

from ps5_core import AppInfo
from ps5_core.nexus import checkout_commit

APP_NAME = "Nexus Improvements for PS5"
APP_ID = "nexus-improvements"

ROOT = Path(__file__).resolve().parent.parent
CHECKOUT = ROOT.parents[1]                  # the repository, dev/improvements/ in it
LOGO_PATH = ROOT / "images" / f"{APP_ID}.webp"
ISSUES = ROOT / "issues.json"               # the suite's own issues

INFO = AppInfo(app_id=APP_ID, name=APP_NAME, version=checkout_commit(CHECKOUT)[0], logo=LOGO_PATH, settings_ini=True)

__all__ = ["APP_ID", "APP_NAME", "CHECKOUT", "INFO", "ISSUES", "LOGO_PATH", "ROOT"]
