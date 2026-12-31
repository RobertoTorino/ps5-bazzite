# SPDX-License-Identifier: GPL-3.0-or-later
"""The symbols beside the title (owner, 29-11-2026): the wiki, the website and the changelog, which turns orange
after a portal or app update until it is opened; and the version's release date in
the "i"."""

from __future__ import annotations

from datetime import datetime

import platform
import pytest
from PyQt6.QtWidgets import QApplication

from ps5_core.theme import ORANGE
from ps5_portal import APP_NAME, MANIFEST, ROOT, changelog
from ps5_portal import main_window as mw
from ps5_portal.manifest import load
from ps5_portal.sources import Records, Sources

TEXT = """Changelog: 29-11-2026 18:13:20

Release 2.0.0. Pins x-v1.0.0.

Changelog: 29-11-2026 15:05:49

Fixed. An error no longer leaves the window busy. The window
says it stopped.

The log has the details.

Changelog: 28-11-2026 10:00:00

Release 1.9.0. Pins x-v0.9.0.

Changelog: 27-11-2026 09:00:00

Added. A new symbol.

Changelog: 26-11-2026 08:00:00

Breaking. The old file is gone.
"""


def test_entries_join_wrapped_lines_and_keep_paragraphs():
    found = changelog.entries(TEXT)
    assert [entry.stamp for entry in found] == ["29-11-2026 18:13:20", "29-11-2026 15:05:49", "28-11-2026 10:00:00",
                                                "27-11-2026 09:00:00", "26-11-2026 08:00:00"]
    assert found[1].text == ("Fixed. An error no longer leaves the window busy. The window says it stopped.\n\n"
                             "The log has the details.")
    assert found[1].when == datetime(2026, 11, 29, 15, 5, 49)


def test_only_added_fixed_and_breaking_are_shown():
    """Owner, 29-11-2026: the release lines with the pins stay out."""
    assert [entry.text.split(".")[0] for entry in changelog.changes(TEXT)] == ["Fixed", "Added", "Breaking"]


def test_the_release_stamp_is_the_versions_release_entry():
    assert changelog.release_stamp(TEXT, "2.0.0") == "29-11-2026 18:13:20"
    assert changelog.release_stamp(TEXT, "1.9.0") == "28-11-2026 10:00:00"
    assert changelog.release_stamp(TEXT, "2.0.1") == ""          # a checkout before its release
    assert changelog.release_stamp("", "2.0.0") == ""


def test_an_unreadable_changelog_is_empty(tmp_path):
    assert changelog.read(tmp_path / "CHANGELOG") == ""
    assert changelog.changes("") == []


@pytest.fixture
def window(qapp, home, settings_dir, tmp_path):
    result = mw.MainWindow(load(MANIFEST), Sources(tmp_path / "work"), Records(tmp_path / "installed.json"),
                           installed=tmp_path / "installed-portal")
    yield result
    result.close()


def test_the_title_row_has_the_info_the_installed_count_and_the_notice(window):
    """After the title and the stage (owner, 02-12-2026): the "i", the installed count and the running kernel
    (owner, 31-12-2026), each in a white box as high as the stage's, then the updates' notice. The wiki, the Portal Tour, the website and the changelog are in
    the symbols' row."""
    big = window.big
    window.show()
    QApplication.processEvents()
    row = [big.title_row.itemAt(i).widget() for i in range(big.title_row.count())]
    assert row[:6] == [big.title, big.stage, big.info, big.installed, big.kernel, big.notice]
    assert big.info.height() == big.info.width() == big.stage.height() == big.installed.height()
    assert "background:white" in big.info.styleSheet() and "background:white" in big.installed.styleSheet()
    assert big.installed.width() >= big.installed.fontMetrics().horizontalAdvance(big.installed.text())
    assert big.kernel.text() == f"Kernel {platform.release()}" and platform.version() in big.kernel.toolTip()
    assert big.kernel.height() == big.installed.height() and "background:white" in big.kernel.styleSheet()
    assert big.changelog_button.toolTip() == "Changelog"
    assert all(button in big.controls for button in [*big.links, big.info, big.notice])    # the d-pad reaches them
    assert all(big.symbol_row.indexOf(button) >= 0 for button in big.links)


def test_the_info_names_the_version_and_its_release_date(window):
    released = changelog.release_stamp(changelog.read(ROOT / "CHANGELOG"), mw.__version__)
    assert f"<b>{APP_NAME} {mw.__version__}</b>" + (f" · {released}" if released else "") + " · core" \
        in window.big.info.text_


def test_the_globe_opens_the_website(window, monkeypatch):
    opened = []
    monkeypatch.setattr(mw.QDesktopServices, "openUrl", lambda url: opened.append(url.toString()))
    window.big.website_button.click()
    assert opened == [mw.WEBSITE_URL] and mw.WEBSITE_URL.startswith("https://robertotorino.github.io/")


def install(window, key, tag, text):
    """An app installed by the portal from release *tag*, its kept release folder with *text* as its CHANGELOG."""
    from ps5_core.platform import expand
    entry = window.by_key[key]
    launcher = expand(entry.detect[0])
    launcher.parent.mkdir(parents=True, exist_ok=True)
    launcher.write_text("#!/bin/sh\n", encoding="utf-8")
    folder = window.sources.work / tag
    folder.mkdir(parents=True)
    (folder / "CHANGELOG").write_text(text, encoding="utf-8")
    window.records.set(key, tag)


def test_the_changelog_is_always_orange(window):
    """Orange whether opened or not (owner, 02-12-2026), the wiki and the website in the theme's text."""
    button = window.big.changelog_button
    window.refresh()
    assert button.colour == ORANGE and window.big.wiki_button.colour == window.big.website_button.colour == ""
    window.show_changelog()
    assert button.colour == ORANGE and not window.settings.contains("portal/changelog_seen")
    window.changelog_window.close()


def test_the_changelog_shows_the_portal_then_the_apps_newest_first(window):
    install(window, "fan", "ps5-fan-v9.9.9", "Changelog: 01-12-2026 10:00:00\n\nAdded. A fan curve.\n")
    install(window, "cec", "ps5-cec-v9.9.9", "Changelog: 02-12-2026 10:00:00\n\nFixed. The TV.\n\n"
                                             "Changelog: 01-12-2026 09:00:00\n\nRelease 9.9.9. Pins.\n")
    sections = window.changelog_sections()
    assert [title for title, _ in sections] == [APP_NAME, window.by_key["cec"].name, window.by_key["fan"].name]
    assert all(entry.text.startswith(changelog.KINDS) for _, entries in sections for entry in entries)
    window.show_changelog()
    shown = window.changelog_window.view.toPlainText()
    assert "Added A fan curve." not in shown and "Added. A fan curve." in shown
    assert "Pins." not in shown.split(window.by_key["cec"].name)[1].split(window.by_key["fan"].name)[0]
    window.changelog_window.close()
