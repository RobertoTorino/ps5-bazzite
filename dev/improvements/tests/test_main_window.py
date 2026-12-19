# SPDX-License-Identifier: GPL-3.0-or-later
"""The window on issues in a temp folder: the three lists, an issue done and open again, its format, edit and note."""

from __future__ import annotations

import pytest
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QTextCursor
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QMessageBox

from nexus_improvements import APP_NAME, ISSUES, ROOT
from nexus_improvements.main_window import MainWindow
from nexus_improvements.rows import BOLD, STRIKE
from nexus_improvements.store import COPY, DONE, OPEN
from test_store import again, store  # noqa: F401 (the fixture)


@pytest.fixture
def window(qapp, store, monkeypatch):  # noqa: F811
    monkeypatch.setattr(QMessageBox, "question", lambda *_args: QMessageBox.StandardButton.Yes)
    found = MainWindow(store.path)
    found.show()
    found.apps.setCurrentRow(1)         # PS5 Fan Control
    yield found
    found.close()


def names(window):
    return [window.apps.item(index).text() for index in range(window.apps.count())]


def texts(window):
    return [row.text.toPlainText() for row in window.rows]


def saved(window, number):
    return again(window.store).find(number)[1]


def test_the_app_reads_its_own_issues():
    assert ISSUES == ROOT / "issues.json"


def test_the_pills_count_and_the_window_opens_on_the_open_issues(window):
    assert window.windowTitle() == APP_NAME
    assert {state: pill.value.text() for state, pill in window.pills.items()} == {OPEN: "2", DONE: "1", COPY: "1"}
    assert names(window) == ["PS5 Board Test", "PS5 Fan Control   2"]
    assert texts(window) == ["Quieter at night.", "Show RPM."]
    assert window.state.text() == "2 apps"
    assert window.add_pill.caption.text() == "PS5 Fan Control"


def test_the_other_lists_have_only_the_apps_with_something_in_them(window):
    window.pills[DONE].click()
    assert names(window) == ["PS5 Fan Control   1"]
    assert texts(window) == ["A curve."]
    assert window.rows[0].box.isChecked()
    window.pills[COPY].click()
    assert texts(window) == ["A new tab."]
    assert window.rows[0].tag.text() == "bc250-windows"


@pytest.mark.parametrize("button", [QMessageBox.StandardButton.No, QMessageBox.StandardButton.Cancel])
def test_closing_an_issue_asks_first(window, monkeypatch, button):
    asked = []
    monkeypatch.setattr(QMessageBox, "question", lambda *args: asked.append(args) or button)
    window.rows[0].box.click()
    window.rows[0].text.done.emit()             # the menu's Mark as done
    assert [args[2].startswith("Close this issue?\n\nQuieter at night.") for args in asked] == [True, True]
    assert not window.rows[0].box.isChecked()
    assert again(window.store).count(OPEN) == 2


def test_opening_an_issue_again_does_not_ask(window, monkeypatch):
    monkeypatch.setattr(QMessageBox, "question", lambda *_args: pytest.fail("asked"))
    window.pills[DONE].click()
    window.rows[0].box.click()
    assert again(window.store).count(DONE) == 0


def test_checking_an_issue_moves_it_to_done_and_unchecking_brings_it_back(window):
    window.rows[0].box.click()
    assert texts(window) == ["Show RPM."]
    assert window.pills[DONE].value.text() == "2"
    assert saved(window, 1).done
    window.pills[DONE].click()
    window.rows[0].box.click()
    assert not saved(window, 1).done
    assert window.pills[OPEN].value.text() == "2"


def test_an_empty_list_says_so(window):
    window.pills[COPY].click()
    window.rows[0].box.click()
    assert names(window) == [] and window.rows == []
    assert window.title.text() == ""


def test_add_issue_opens_a_window_for_the_chosen_app(window):
    window.add_pill.click()
    new = window.new
    assert new.app.currentText() == "PS5 Fan Control"
    assert not new.save_pill.isEnabled()
    QTest.keyClick(new.text, Qt.Key.Key_Return)         # an empty issue is not added
    assert window.store.count(OPEN) == 2
    new.text.setPlainText("  Reads tests/*.py ")
    new.note.setPlainText("Only **these**.")
    new.save_pill.click()
    assert not new.isVisible()
    assert texts(window)[-1] == "Reads tests/*.py"
    assert saved(window, window.rows[-1].issue.id).note == "Only **these**."


def test_enter_saves_a_new_issue_and_shift_enter_starts_a_line(window):
    window.add_pill.click()
    QTest.keyClicks(window.new.text, "One")
    QTest.keyClick(window.new.text, Qt.Key.Key_Return, Qt.KeyboardModifier.ShiftModifier)
    QTest.keyClicks(window.new.text, "Two")
    QTest.keyClick(window.new.text, Qt.Key.Key_Return)
    assert window.rows[-1].text.toPlainText() == "One\nTwo"


def test_a_new_issue_for_another_app_is_shown_from_every_list(window):
    window.pills[DONE].click()
    window.add_pill.click()
    window.new.app.setCurrentText("PS5 Board Test")
    window.new.text.setPlainText("A new test.")
    window.new.save_pill.click()
    assert (window.shown, window.current) == (OPEN, "PS5 Board Test")
    assert texts(window) == ["A new test."]


def test_close_adds_nothing(window):
    window.add_pill.click()
    window.new.text.setPlainText("Not this one.")
    window.new.close_pill.click()
    assert again(window.store).count(OPEN) == 2


def test_a_new_issue_that_cannot_be_saved_stays_in_its_window(window, monkeypatch):
    def full():
        raise OSError

    window.add_pill.click()
    window.new.text.setPlainText("A new test.")
    monkeypatch.setattr(window.store, "write", full)
    window.new.save_pill.click()
    assert window.new.isVisible()
    assert window.new.line.text().startswith("The change could not be saved in ")
    window.new.reject()


def test_strikethrough_covers_the_whole_issue_or_the_chosen_words(window):
    text = window.rows[0].text
    text.toggle(STRIKE)
    assert saved(window, 1).text == "~~Quieter at night.~~"
    assert text.has(STRIKE)
    text.toggle(STRIKE)
    assert saved(window, 1).text == "Quieter at night."
    cursor = text.textCursor()
    cursor.setPosition(0)
    cursor.setPosition(7, QTextCursor.MoveMode.KeepAnchor)
    text.setTextCursor(cursor)
    QTest.keyClick(text, Qt.Key.Key_B, Qt.KeyboardModifier.ControlModifier)
    assert saved(window, 1).text == "**Quieter** at night."


def test_the_menu_formats_and_marks_as_done(window):
    menu = window.rows[1].text.menu()
    assert [action.text() for action in menu.actions() if action.text()] == [
        "Bold", "Italic", "Strikethrough", "Edit", "Note…", "Move to top", "Move up", "Move down", "Mark as done", "Delete…"]
    assert not menu.actions()[0].isChecked()            # only RPM is bold
    menu.actions()[2].trigger()
    assert saved(window, 2).text == "~~Show~~ ~~**RPM**~~~~.~~"
    next(action for action in menu.actions() if action.text() == "Mark as done").trigger()
    assert saved(window, 2).done


def drag(window, row, to, drop=True):
    """Drags *row* by its dots to the middle of *to*, a little past it in the direction of the drag."""
    grip, by = window.rows[row].grip, 4 if to > row else -4
    target = window.rows[to]
    QTest.mousePress(grip, Qt.MouseButton.LeftButton, pos=grip.rect().center())
    for way in (12, 0):                 # the first step starts the drag
        at = target.mapToGlobal(target.rect().center())
        at.setX(grip.mapToGlobal(grip.rect().center()).x() + way)
        at.setY(at.y() + by)
        QTest.mouseMove(grip, grip.mapFromGlobal(at))
    if drop:
        QTest.mouseRelease(grip, Qt.MouseButton.LeftButton, pos=grip.mapFromGlobal(at))


def numbers(window):
    return [row.number.text() for row in window.rows if not row.number.isHidden()]


def test_the_open_issues_show_their_priority_and_the_other_lists_do_not(window):
    assert numbers(window) == ["1", "2"]
    window.pills[DONE].click()
    assert numbers(window) == []
    assert window.rows[0].grip.isHidden()
    assert "Move up" not in [action.text() for action in window.rows[0].text.menu().actions()]


def test_dragging_an_issue_by_its_dots_changes_its_priority(window):
    window.store.add(window.current, "Third.")
    window.refresh_button.click()
    QTest.qWait(20)
    drag(window, 2, 0)
    assert texts(window) == ["Third.", "Quieter at night.", "Show RPM."]
    assert numbers(window) == ["1", "2", "3"]
    QTest.qWait(20)
    drag(window, 0, 1)
    assert texts(window) == ["Quieter at night.", "Third.", "Show RPM."]
    assert [issue.id for issue in again(window.store).app(window.current).of(OPEN)] == [1, 5, 2]


def test_esc_stops_a_drag(window):
    QTest.qWait(20)
    drag(window, 1, 0, drop=False)
    issues = window.area.widget()
    assert issues.picture.isVisible() and issues.line.isVisible()
    assert issues.place == 0
    QTest.keyClick(window.rows[1].grip, Qt.Key.Key_Escape)
    assert not issues.picture.isVisible() and not issues.line.isVisible()
    assert texts(window) == ["Quieter at night.", "Show RPM."]


def test_a_click_on_the_dots_moves_nothing(window):
    before = window.store.path.read_text(encoding="utf-8")
    QTest.mouseClick(window.rows[1].grip, Qt.MouseButton.LeftButton)
    assert window.store.path.read_text(encoding="utf-8") == before


def test_the_menu_moves_an_issue(window):
    def moves(row):
        return {action.text(): action for action in window.rows[row].text.menu().actions()
                if action.text().startswith("Move")}

    assert [name for name, action in moves(0).items() if action.isEnabled()] == ["Move down"]
    assert [name for name, action in moves(1).items() if action.isEnabled()] == ["Move to top", "Move up"]
    moves(1)["Move to top"].trigger()
    assert texts(window) == ["Show RPM.", "Quieter at night."]
    moves(0)["Move down"].trigger()
    assert texts(window) == ["Quieter at night.", "Show RPM."]


def test_an_issue_is_edited_in_place(window):
    text = window.rows[0].text
    QTest.keyClick(text, Qt.Key.Key_F2)
    QTest.keyClicks(text, " And by day.")
    assert saved(window, 1).text == "Quieter at night."
    QTest.keyClick(text, Qt.Key.Key_Return)
    assert text.isReadOnly()
    assert saved(window, 1).text == "Quieter at night. And by day."
    text.edit()
    QTest.keyClicks(text, "x")
    QTest.keyClick(text, Qt.Key.Key_Escape)
    assert text.toPlainText() == "Quieter at night. And by day."
    text.edit()
    text.clear()
    text.finish()                                       # an empty text is no issue
    assert text.toPlainText() == "Quieter at night. And by day."


def test_an_edit_is_saved_when_the_window_goes_on(window):
    window.rows[0].text.edit()
    QTest.keyClicks(window.rows[0].text, "!")
    window.apps.setCurrentRow(0)
    assert saved(window, 1).text == "Quieter at night.!"
    window.apps.setCurrentRow(1)
    window.rows[0].text.edit()
    QTest.keyClicks(window.rows[0].text, "!")
    window.close()
    assert saved(window, 1).text == "Quieter at night.!!"


def test_a_note_opens_and_is_changed(window):
    assert window.rows[0].note.isHidden()
    window.rows[1].note.click()
    note = window.note
    assert note.view.toPlainText() == "In the header."
    assert not note.save_pill.isEnabled()
    note.edit_pill.click()
    note.source.setPlainText("In the **header**.")
    note.save_pill.click()
    assert saved(window, 2).note == "In the **header**."
    assert note.view.toPlainText() == "In the header."
    note.reject()


def test_an_issue_without_a_note_opens_to_type_one(window):
    window.open_note(window.rows[0].issue)
    window.note.source.setPlainText("Below 900 RPM.")
    window.note.save_pill.click()
    assert saved(window, 1).note == "Below 900 RPM."
    assert not window.rows[0].note.isHidden()
    window.note.reject()


@pytest.mark.parametrize("button, left", [(QMessageBox.StandardButton.No, 2), (QMessageBox.StandardButton.Yes, 1)])
def test_delete_asks_first(window, monkeypatch, button, left):
    monkeypatch.setattr(QMessageBox, "question", lambda *_args: button)
    window.rows[0].text.deleted.emit()
    assert again(window.store).count(OPEN) == left


def test_an_issue_deleted_elsewhere_says_so(window):
    again(window.store).delete(1)
    window.rows[0].text.toggle(BOLD)
    assert window.line.text() == "The issue is not in the file anymore. Nothing was changed."
    assert texts(window) == ["Show RPM."]


def test_a_missing_file_says_so_and_refresh_reads_it_again(window):
    text = window.store.path.read_text(encoding="utf-8")
    window.store.path.unlink()
    window.refresh_button.click()
    assert window.state.text() == "No issues"
    assert not window.line.isHidden()
    assert not window.add_pill.isEnabled()
    window.store.path.write_text(text, encoding="utf-8")
    window.refresh_button.click()
    assert window.line.isHidden()
    assert window.state.text() == "2 apps"


def test_every_row_of_the_suites_own_issues_is_shown(qapp):
    window = MainWindow()
    shown = 0
    for index in range(window.apps.count()):
        window.apps.setCurrentRow(index)
        shown += len(window.rows)
        for row in window.rows:
            assert row.text.markdown() == row.issue.text        # showing an issue does not change it
    assert shown == window.store.count(OPEN)
