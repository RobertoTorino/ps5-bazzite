# SPDX-License-Identifier: GPL-3.0-or-later
"""CU Unlock's trial design (owner, 02-12-2026 and 03-12-2026): black with silver text and #333333 lines in the
window and in the share window, and the round symbols in the same colors."""

from __future__ import annotations

from PyQt6.QtGui import QPalette

from cu_bisect import design, share, widgets


def test_black_and_silver(qapp):
    assert (design.BLACK.window, design.BLACK.text, design.BLACK.edge) == ("#000000", "#c0c0c0", "#333333")
    assert design.OUTLINE == share.TEXT
    before = qapp.palette(), qapp.styleSheet()
    design.apply_theme(qapp, design.HOVER_STYLESHEET)
    palette = qapp.palette()
    qapp.setPalette(before[0])
    qapp.setStyleSheet(before[1])
    assert palette.color(QPalette.ColorRole.Window).name() == "#000000"
    assert palette.color(QPalette.ColorRole.WindowText).name() == "#c0c0c0"
    assert "#1a1a1a" in design.surface_style()


def test_share_window_takes_the_colors(tmp_path):
    share.write_widget(tmp_path / "ps5-cu-unlock-results-ps5-1.json", tmp_path)
    qml = (tmp_path / "plasma" / "plasmoids" / share.WIDGET_ID / "contents" / "ui" / "main.qml").read_text()
    assert f'color: "{share.WINDOW}"' in qml
    assert f'color: "{share.TEXT}"' in qml
    assert "PlasmaComponents.Button" not in qml


def _sign_box(button) -> tuple[int, int, int, int]:
    """Where the sign is lit inside the ring: left, top, right, bottom."""
    image = button.grab().toImage()
    middle = (button.SIZE - 1) / 2
    lit = [(x, y) for x in range(button.SIZE) for y in range(button.SIZE)
           if (x - middle) ** 2 + (y - middle) ** 2 < (middle - 3) ** 2 and image.pixelColor(x, y).lightness() > 90]
    xs, ys = [x for x, _ in lit], [y for _, y in lit]
    return min(xs), min(ys), max(xs), max(ys)


def test_the_symbols_take_the_background_silver_and_a_thin_line(qapp):
    symbols = [widgets.InfoButton("text"), widgets.RefreshButton(), widgets.ShareButton()]
    assert [s.width() for s in symbols] == [28] * 3                                      # a quarter over core's 22
    assert (design.SYMBOL, design.SYMBOL_TEXT, design.SYMBOL_EDGE) == ("#000000", "#c0c0c0", "#333333")
    for symbol in symbols:
        image = symbol.grab().toImage()
        assert image.pixelColor(14, 0).name() != design.SYMBOL                           # the ring
        assert image.pixelColor(4, 14).name() == design.SYMBOL                           # inside it
        left, top, right, bottom = _sign_box(symbol)
        assert abs((left + right) - 27) <= 2 and abs((top + bottom) - 27) <= 2         # the sign is centered
        assert 10 <= bottom - top <= 15                                                  # and one size
