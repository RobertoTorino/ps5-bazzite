# SPDX-License-Identifier: GPL-3.0-or-later
"""The issues in issues.json: reading, one change at a time, and the suite's own file."""

from __future__ import annotations

import datetime
import json

import pytest

from nexus_improvements import ISSUES
from nexus_improvements.store import COPY, DONE, OPEN, Gone, Store

DATA = {"next": 5, "apps": [
    {"number": 1, "name": "PS5 Board Test", "description": "Tests the board.", "issues": []},
    {"number": 2, "name": "PS5 Fan Control", "description": "Controls the fan.", "issues": [
        {"id": 1, "text": "Quieter at night."},
        {"id": 2, "text": "Show **RPM**.", "note": "In the header."},
        {"id": 3, "text": "A curve.", "done": "01-12-2026"},
        {"id": 4, "text": "A new tab.", "copy": True, "tag": "bc250-windows"}]}]}


@pytest.fixture
def store(tmp_path):
    path = tmp_path / "issues.json"
    path.write_text(json.dumps(DATA), encoding="utf-8")
    found = Store(path)
    found.read()
    return found


def again(store):
    other = Store(store.path)
    other.read()
    return other


def test_each_issue_is_in_one_list(store):
    assert [store.count(state) for state in (OPEN, DONE, COPY)] == [2, 1, 1]
    assert [issue.id for issue in store.app("PS5 Fan Control").of(OPEN)] == [1, 2]


def test_writing_leaves_the_empty_values_out_and_no_other_file(store):
    store.write()
    assert json.loads(store.path.read_text(encoding="utf-8")) == DATA
    assert [path.name for path in store.path.parent.glob("issues*")] == ["issues.json"]


def test_a_new_issue_takes_the_next_number_and_no_number_comes_back(store):
    assert store.add("PS5 Board Test", "Black.").id == 5
    store.delete(5)
    assert store.add("PS5 Board Test", "Black.").id == 6
    assert again(store).app("PS5 Board Test").of(OPEN)[0].text == "Black."


def test_done_keeps_the_date_and_an_issue_to_copy_opens_as_one_to_copy(store):
    today = datetime.date.today().strftime("%d-%m-%Y")
    assert store.set_done(4, True).done == today
    assert again(store).count(DONE) == 2
    assert store.set_done(4, False).state == COPY


def test_moving_an_issue_leaves_the_other_lists_in_their_places(store):
    before = store.app("PS5 Fan Control").issues
    third = store.add("PS5 Fan Control", "Third.").id
    store.move(third, 0)
    found = again(store).app("PS5 Fan Control")
    assert [issue.id for issue in found.of(OPEN)] == [third, 1, 2]
    for state in (DONE, COPY):
        assert [issue for issue in found.issues if issue.state == state] == [
            issue for issue in before if issue.state == state]
    store.move(third, 2)
    assert [issue.id for issue in again(store).app("PS5 Fan Control").of(OPEN)] == [1, 2, third]


def test_a_change_made_elsewhere_stays(store):
    again(store).add("PS5 Board Test", "From elsewhere.")
    store.change(1, text="Silent at night.")
    found = again(store)
    assert found.find(1)[1].text == "Silent at night."
    assert found.app("PS5 Board Test").issues[0].text == "From elsewhere."


def test_an_issue_deleted_elsewhere_is_gone(store):
    again(store).delete(1)
    with pytest.raises(Gone):
        store.change(1, text="Too late.")
    with pytest.raises(Gone):
        store.add("No such app", "x")


@pytest.mark.parametrize("text", ["", "[]", "{}", '{"next": 1, "apps": [{"name": "x"}]}'])
def test_a_file_that_holds_no_issues_is_a_value_error(tmp_path, text):
    path = tmp_path / "issues.json"
    path.write_text(text, encoding="utf-8")
    with pytest.raises(ValueError):
        Store(path).read()


def test_the_suites_own_issues():
    """Each number once and below the next one, each app once, and a text in every issue."""
    store = Store(ISSUES)
    store.read()
    names = [app.name for app in store.apps]
    numbers = [issue.id for app in store.apps for issue in app.issues]
    assert len(set(names)) == len(names)
    assert len(set(numbers)) == len(numbers)
    assert max(numbers) < store.next
    assert all(issue.text.strip() for app in store.apps for issue in app.issues)
