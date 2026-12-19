# SPDX-License-Identifier: GPL-3.0-or-later
"""Bold, italic and strikethrough as Markdown, and back."""

from __future__ import annotations

import pytest

from nexus_improvements.formatting import Run, dump, parse, plain


@pytest.mark.parametrize("runs, text", [
    ([Run("plain")], "plain"),
    ([Run("a "), Run("b", bold=True), Run(" c")], "a **b** c"),
    ([Run("a", italic=True)], "*a*"),
    ([Run("a", strike=True)], "~~a~~"),
    ([Run("a", True, True, True)], "~~***a***~~"),
    ([Run("a", bold=True), Run("b", italic=True)], "**a***b*"),
])
def test_a_format_is_markdown_both_ways(runs, text):
    assert dump(runs) == text
    assert parse(text) == runs


@pytest.mark.parametrize("text", [
    "tests/*.py", "2 * 3 ** 4", "~/Videos", "a ~~ b", "~", "~~~", "C:\\*", "ends with \\", "\\~", "a\nb", "<b> & |"])
def test_a_sign_that_is_only_a_sign_stays(text):
    for look in ({}, {"bold": True}, {"italic": True}, {"strike": True}):
        assert plain(dump([Run(text, **look)])) == text
        assert parse(dump([Run(text, **look)])) == [Run(text, **look)]


def test_a_space_at_the_edge_stays_outside_the_signs():
    assert dump([Run("a"), Run(" b ", bold=True), Run("c")]) == "a **b** c"
