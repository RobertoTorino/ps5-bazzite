# SPDX-License-Identifier: GPL-3.0-or-later
"""An issue's text with bold, italic and strikethrough, as Markdown writes them: **bold**, *italic* and ~~strike~~.
Nothing else in the text is read as Markdown. A sign that is only a sign has a backslash before it."""

from __future__ import annotations

import re
from dataclasses import dataclass

_TOKENS = re.compile(r"\\([\\*~])|(\*\*)|(\*)|(~~)")
_SIGNS = re.compile(r"\\(?=[\\*~]|\Z)|\*|~(?=~|\Z)|(?:(?<=~)|^)~")


@dataclass(frozen=True)
class Run:
    """A piece of text in one format."""

    text: str
    bold: bool = False
    italic: bool = False
    strike: bool = False


def parse(text: str) -> list[Run]:
    """The text's pieces. A sign without its second one counts to the end of the text."""
    runs: list[Run] = []
    piece, bold, italic, strike, at = "", False, False, False, 0

    def close() -> None:
        nonlocal piece
        if piece:
            runs.append(Run(piece, bold, italic, strike))
            piece = ""

    for found in _TOKENS.finditer(text):
        piece += text[at:found.start()]
        at = found.end()
        if found[1]:
            piece += found[1]
            continue
        close()
        if found[2]:
            bold = not bold
        elif found[3]:
            italic = not italic
        else:
            strike = not strike
    piece += text[at:]
    close()
    return runs


def dump(runs: list[Run]) -> str:
    """The pieces as Markdown. A space at the edge of a piece stays outside its signs, or Markdown would not read
    them."""
    out = ""
    for run in _joined(runs):
        signs = ("~~" if run.strike else "") + ("**" if run.bold else "") + ("*" if run.italic else "")
        bare = run.text.strip()
        if not signs or not bare:
            out += _SIGNS.sub(lambda found: "\\" + found[0], run.text)
            continue
        start = run.text.index(bare)
        out += (run.text[:start] + signs + _SIGNS.sub(lambda found: "\\" + found[0], bare) + signs[::-1]
                + run.text[start + len(bare):])
    return out


def _joined(runs: list[Run]) -> list[Run]:
    """Neighbors in the same format as one piece."""
    joined: list[Run] = []
    for run in runs:
        last = joined[-1] if joined else None
        if last and (last.bold, last.italic, last.strike) == (run.bold, run.italic, run.strike):
            joined[-1] = Run(last.text + run.text, run.bold, run.italic, run.strike)
        else:
            joined.append(run)
    return joined


def plain(text: str) -> str:
    """The text without its format."""
    return "".join(run.text for run in parse(text))


__all__ = ["Run", "dump", "parse", "plain"]
