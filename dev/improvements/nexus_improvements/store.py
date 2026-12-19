# SPDX-License-Identifier: GPL-3.0-or-later
"""The issues of every app, in issues.json beside the package. The file is in git, so each computer with the checkout
has the same issues. A change reads the file again, changes one issue and writes the file, so a change made elsewhere
in the meantime stays.

An issue is open, done or to copy. One to copy is what another suite still needs from this one. *done* is the date it
was done, as DD-MM-YYYY. An issue keeps its number, and a number is not used again."""

from __future__ import annotations

import datetime
import json
import os
from dataclasses import dataclass, field
from pathlib import Path

OPEN, DONE, COPY = "open", "done", "copy"


@dataclass
class Issue:
    """*text* and *note* are Markdown. *tag* is a word at the right of the issue, such as the suite it is for. The open
    issues of an app stand in the order of their priority, the first the highest."""

    id: int
    text: str
    copy: bool = False
    done: str = ""
    tag: str = ""
    note: str = ""

    @property
    def state(self) -> str:
        return DONE if self.done else COPY if self.copy else OPEN


@dataclass
class App:
    number: int
    name: str
    description: str
    issues: list[Issue] = field(default_factory=list)

    def of(self, state: str) -> list[Issue]:
        return [issue for issue in self.issues if issue.state == state]


class Gone(Exception):
    """The app or the issue is not in the file anymore."""


class Store:
    def __init__(self, path: Path):
        self.path = path
        self.next = 1
        self.apps: list[App] = []

    def read(self) -> None:
        """Reads the file. Raises OSError without one, and ValueError when it does not hold issues."""
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
            apps = [App(app["number"], app["name"], app["description"], [Issue(**issue) for issue in app["issues"]])
                    for app in data["apps"]]
            following = int(data["next"])
        except (KeyError, TypeError) as exc:
            raise ValueError(f"not the issues: {exc!r}") from exc
        self.apps, self.next = apps, following

    def write(self) -> None:
        """Writes the file in one go: a write that stops halfway leaves the old file as it was."""
        data = {"next": self.next, "apps": [
            {"number": app.number, "name": app.name, "description": app.description,
             "issues": [_filled(issue) for issue in app.issues]} for app in self.apps]}
        new = self.path.with_name(self.path.name + ".new")
        new.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        os.replace(new, self.path)

    def count(self, state: str) -> int:
        return sum(len(app.of(state)) for app in self.apps)

    def app(self, name: str) -> App:
        for app in self.apps:
            if app.name == name:
                return app
        raise Gone(name)

    def find(self, number: int) -> tuple[App, Issue]:
        for app in self.apps:
            for issue in app.issues:
                if issue.id == number:
                    return app, issue
        raise Gone(number)

    # --- changes: each one reads the file first and writes it at once ----------------------------------------------
    def add(self, name: str, text: str, note: str = "") -> Issue:
        self.read()
        issue = Issue(self.next, text, note=note)
        self.app(name).issues.append(issue)
        self.next += 1
        self.write()
        return issue

    def change(self, number: int, **values: str) -> Issue:
        """Sets an issue's text or note."""
        self.read()
        _app, issue = self.find(number)
        for key, value in values.items():
            setattr(issue, key, value)
        self.write()
        return issue

    def move(self, number: int, place: int) -> Issue:
        """Puts an issue at *place*, 0 the first, among its app's issues in the same list. Only these change places."""
        self.read()
        app, issue = self.find(number)
        issues = app.of(issue.state)
        issues.remove(issue)
        issues.insert(place, issue)
        app.issues = [issues.pop(0) if other.state == issue.state else other for other in app.issues]
        self.write()
        return issue

    def set_done(self, number: int, done: bool) -> Issue:
        return self.change(number, done=datetime.date.today().strftime("%d-%m-%Y") if done else "")

    def delete(self, number: int) -> None:
        self.read()
        app, issue = self.find(number)
        app.issues.remove(issue)
        self.write()


def _filled(issue: Issue) -> dict:
    """The issue's values, without the empty ones."""
    return {key: value for key, value in vars(issue).items() if value}


__all__ = ["App", "COPY", "DONE", "Gone", "Issue", "OPEN", "Store"]
