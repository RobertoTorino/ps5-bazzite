# SPDX-License-Identifier: GPL-3.0-or-later
"""ps5_core from the checkout, as run.sh puts it on the path, and the app's package."""

from __future__ import annotations

import importlib
import os
import sys
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
# The PyQt6 modules the app and its tests import later, imported before a widget exists: Python crashed when
# the garbage collector destroyed a leftover widget inside such an import (tools/tests/test_qt_imports.py).
for module in ("QtNetwork", "QtTest"):
    try:
        importlib.import_module(f"PyQt6.{module}")
    except ImportError:                 # not in this environment: the code that imports it says so
        pass
APP = Path(__file__).resolve().parents[1]
CORE = APP.parents[1] / "core"
for path in (CORE, APP):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))


@pytest.fixture(scope="session", autouse=True)
def qapp():
    """The application with Nexus's theme, as create_app() sets it for this app."""
    from ps5_core import widgets
    from ps5_core.nexus import NEXUS
    from PyQt6.QtWidgets import QApplication
    widgets.set_theme(NEXUS)
    return QApplication.instance() or QApplication([])


@pytest.fixture(autouse=True)
def settings_in_a_temp_folder(tmp_path):
    """The .ini settings in a temp folder: no test reads the user's own."""
    from PyQt6.QtCore import QSettings
    QSettings.setPath(QSettings.Format.IniFormat, QSettings.Scope.UserScope, str(tmp_path / "config"))


@pytest.fixture(autouse=True)
def no_tooltip_left():
    """The rounded tooltip lets go of the app after each test (create_app() is not called here)."""
    yield
    from ps5_core.widgets import RoundedToolTip
    RoundedToolTip.uninstall()
