# SPDX-License-Identifier: GPL-3.0-or-later
"""The dashboard: the development apps of the checkout as tiles, the suite's tools after them, and what a click
does."""

from __future__ import annotations

from PyQt6.QtCore import QEvent, Qt
from PyQt6.QtGui import QImage, QKeyEvent

from nexus_dashboard import APP_NAME, CHECKOUT, LOGO_PATH, checkout, main_window
from nexus_dashboard.main_window import MainWindow


def test_the_icons_are_nexus_at_512_and_128_px():
    assert LOGO_PATH.name == "nexus-dashboard.webp"
    assert QImage(str(LOGO_PATH)).size().width() == 512
    assert QImage(str(LOGO_PATH.with_name("nexus-dashboard-128.png"))).size().width() == 128


def test_the_checkout_is_the_suite_with_its_development_apps():
    assert checkout.suite_name(CHECKOUT) == "PS5 Bazzite Suite"
    apps = checkout.dev_apps(CHECKOUT)
    assert [app.key for app in apps] == ["nrt", "deps", "flight", "garbage", "improvements", "itests", "studio",
                                          "sounds", "text", "textcheck", "website"]   # the release tool, then by name
    assert [app.name for app in apps] == ["Nexus Release Tool", "Nexus Dependencies for PS5",
                                          "Nexus Flight Recorder", "Nexus Garbage Remover",
                                          "Nexus Improvements for PS5", "Nexus Installer Tests",
                                          "Nexus Remix Studio", "Nexus Sound Lab", "Nexus TTS",
                                          "Nexus Text Check for PS5", "Nexus Website for PS5"]
    assert all(app.icon is not None and app.icon.is_file() for app in apps)
    assert all(app.script.is_file() for app in apps)
    assert apps[1].log.name == "deps.log"


def test_the_window_lists_the_apps_then_the_suites_tools(qapp):
    window = MainWindow()

    assert window.windowTitle() == APP_NAME
    names = [tile.text() for tile in window.tiles]       # without Nexus and for PS5: the icon says Nexus
    assert names == ["Release Tool", "Dependencies", "Flight Recorder", "Garbage Remover", "Improvements",
                     "Installer Tests", "Remix Studio", "Sound Lab", "TTS", "Text Check", "Website",
                     "Portal video tour", "Apps video tour", "Convert icons"]
    assert window.tiles[1].data.name == "Nexus Dependencies for PS5"         # the messages keep the full name
    assert [tile.isEnabled() for tile in window.tiles] == [True] * 14
    window.close()


def test_a_click_on_an_app_starts_it_and_says_so(qapp, tmp_path):
    started = []
    window = MainWindow(starter=lambda app: started.append(app.key))
    tiles = {tile.data.name: tile for tile in window.tiles}

    tiles["Nexus Release Tool"].click()
    tiles["Nexus Installer Tests"].click()
    tiles["Nexus Dependencies for PS5"].click()

    assert started == ["nrt", "itests", "deps"]
    assert "Nexus Release Tool" in window.output.toPlainText() and "started from" in window.output.toPlainText()

    def refuse(app):
        raise OSError("no bash")
    window.starter = refuse
    tiles["Nexus Release Tool"].click()
    assert "could not start (no bash)" in window.output.toPlainText()
    window.close()


def test_a_click_on_a_tool_opens_its_dialog_on_the_suite(qapp, monkeypatch):
    opened = []
    for name in ("PortalTourDialog", "AppsTourDialog", "IconsDialog"):
        monkeypatch.setattr(main_window, name, lambda *args, _name=name: type(
            "Fake", (), {"exec": lambda self: opened.append((_name, args[:-1]))})())
    window = MainWindow()
    tiles = {tile.text(): tile for tile in window.tiles}
    for name in ("Portal video tour", "Apps video tour", "Convert icons"):
        tile = tiles[name].data
        tile.off = ""                                    # whatever the system: the dialogs are what is tested
        window.click(tile)

    suite = CHECKOUT
    assert opened == [("PortalTourDialog", (suite, window.open_file)), ("AppsTourDialog", (suite, window.open_file)),
                      ("IconsDialog", (CHECKOUT,))]
    window.close()


def test_a_checkout_without_tools_or_apps(qapp, tmp_path):
    (tmp_path / "tools").mkdir()
    (tmp_path / "dev").mkdir()
    window = MainWindow(tmp_path)
    assert window.apps == []
    assert [tile.text() for tile in window.tiles] == ["Portal video tour", "Apps video tour", "Convert icons"]
    assert not any(tile.isEnabled() for tile in window.tiles)             # gray, with why in the tooltip
    assert window.tiles[0].toolTip().startswith("This checkout has no ")
    assert window.local_apps == []
    window.close()


def test_start_runs_the_apps_script_in_its_folder_with_a_log(tmp_path, monkeypatch):
    app = checkout.DevApp(tmp_path / "x", "nexus-x", "X", None)
    (tmp_path / "x").mkdir()
    (tmp_path / "x" / "run.sh").write_text("echo hello $1\n", encoding="utf-8")
    monkeypatch.setattr(checkout, "LOG_DIR", tmp_path / "logs")

    process = checkout.start(app, ("--fix",))
    process.wait(10)

    assert process.returncode == 0
    assert (tmp_path / "logs" / "x.log").read_text(encoding="utf-8") == "hello --fix\n"



def test_a_second_launch_opens_no_window(qapp, monkeypatch):
    """A double-click on the Desktop icon starts the app twice: the second launch hands over to the first."""
    import nexus_dashboard.__main__ as entry
    asked = []
    monkeypatch.setattr(entry, "create_app", lambda *a, **k: qapp)
    monkeypatch.setattr(entry.instance, "already_running", lambda app_id: asked.append(app_id) or True)
    monkeypatch.setattr("sys.argv", ["nexus_dashboard"])
    assert entry.main() == 0 and asked == [entry.APP_ID]


def test_the_view_is_the_portals_big_picture(qapp):
    window = MainWindow()
    window.resize(1920, 1080)
    window.show()
    qapp.processEvents()
    assert window.scale == 1.0 and window.tiles[0].width() == 244             # the portal's tile, at full size
    assert [window.tabs.tabText(i) for i in range(window.tabs.count())] == ["Development", "Test local apps"]
    assert window.hint.text() == main_window.TAB_HINTS[0]
    assert window.tabs.cornerWidget().isHidden()                              # Wiki on the network: its own tab
    assert window.tiles[0].hasFocus()                                         # the first tile, as the portal's
    window.tabs.setCurrentIndex(main_window.LOCAL_TAB)
    assert window.hint.text() == main_window.TAB_HINTS[1] and not window.tabs.cornerWidget().isHidden()
    assert window.local_apps[0].hasFocus()
    window.resize(1280, 720)                                                  # a handheld's screen: smaller
    qapp.processEvents()
    assert window.scale < 1.0 and window.local_apps[0].width() == round(244 * window.scale)
    window.close()


def test_the_keys_move_the_focus_and_change_the_tab(qapp):
    started = []
    window = MainWindow(starter=lambda app: started.append(app.key))
    window.resize(1920, 1080)
    window.show()
    qapp.processEvents()

    def press(key) -> None:
        widget = qapp.focusWidget()
        for kind in (QEvent.Type.KeyPress, QEvent.Type.KeyRelease):
            qapp.sendEvent(widget, QKeyEvent(kind, key, Qt.KeyboardModifier.NoModifier))

    press(Qt.Key.Key_Right)
    assert window.tiles[1].hasFocus()
    press(Qt.Key.Key_Return)
    assert started == ["deps"]
    press(Qt.Key.Key_E)                                                       # as RB
    assert window.tabs.currentIndex() == main_window.LOCAL_TAB
    press(Qt.Key.Key_PageUp)
    assert window.tabs.currentIndex() == 0
    window.tiles[5].setFocus()
    press(Qt.Key.Key_Up)                                                      # up to the header's symbols
    assert qapp.focusWidget() in (window.minimize_button, window.close_button, window.info)
    window.close()


def test_minimize_and_close_are_the_portals_symbols(qapp):
    window = MainWindow()
    window.resize(1920, 1080)                                                 # full size
    window.show()
    qapp.processEvents()
    assert window.minimize_button.width() == window.close_button.width() == 78
    window.close_button.click()
    assert not window.isVisible()


def test_a_short_name_drops_what_the_icon_says():
    assert main_window.short_name("Nexus Website for PS5") == "Website"
    assert main_window.short_name("Nexus TTS") == "TTS"
    assert main_window.short_name("Portal video tour") == "Portal video tour"


def test_a_tile_is_as_high_as_what_its_tab_shows(qapp):
    window = MainWindow()
    window.show()
    for size in ((1920, 1080), (1536, 864), (1280, 720)):
        window.resize(*size)
        heights = []
        for tab, tiles in ((0, window.tiles), (main_window.LOCAL_TAB, window.local_apps)):
            window.tabs.setCurrentIndex(tab)
            qapp.processEvents()
            assert {tile.height() for tile in tiles} == {max(tile.needed_height() for tile in tiles)}
            heights.append(tiles[0].height())
        assert heights[0] < heights[1]          # one line under the icon; the other tab has two and a version
        window.tabs.setCurrentIndex(0)
        qapp.processEvents()
        assert len({tile.name_height() for tile in window.tiles}) == 1          # every development app on one line
    window.close()
