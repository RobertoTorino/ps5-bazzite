# SPDX-License-Identifier: GPL-3.0-or-later
"""Shared fixtures: an offscreen QApplication, settings in a temporary folder and a test AppInfo."""

from __future__ import annotations

import gc
import importlib
import os
import uuid
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
# The PyQt6 modules the code and its tests import later, imported before a widget exists: Python crashed when
# the garbage collector destroyed a leftover widget inside such an import (tools/tests/test_qt_imports.py).
for module in ("QtDBus", "QtNetwork", "QtTest"):
    try:
        importlib.import_module(f"PyQt6.{module}")
    except ImportError:                 # not in this environment: the code that imports it says so
        pass

SUITE = Path(__file__).resolve().parents[2]


@pytest.fixture(scope="session")
def qapp():
    from PyQt6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    yield app
    # create_app() installs the tooltip filter on this app, and no aboutToQuit takes it off without an event loop:
    # left on, it saw the events of the widgets pytest's final garbage collection destroyed, and crashed it now and
    # then (CI, 06-11-2026). Off before that collection, and the leftover widgets collected while the app is whole.
    from ps5_core.widgets import RoundedToolTip, WheelGuard
    RoundedToolTip.uninstall()
    WheelGuard.uninstall()
    gc.collect()


@pytest.fixture
def settings_dir(tmp_path, qapp, monkeypatch):
    """Point QSettings files at tmp_path for the duration of a test."""
    from PyQt6.QtCore import QSettings
    for fmt in (QSettings.Format.NativeFormat, QSettings.Format.IniFormat):
        QSettings.setPath(fmt, QSettings.Scope.UserScope, str(tmp_path))
    yield tmp_path


@pytest.fixture
def info(tmp_path):
    """A test AppInfo with a unique id, so no test sees another's settings."""
    from ps5_core.appinfo import AppInfo
    return AppInfo(app_id=f"ps5-test-app-{uuid.uuid4().hex[:8]}", name="PS5 Test App", version="1.2.3",
                   tag_prefix="test-app-v")
