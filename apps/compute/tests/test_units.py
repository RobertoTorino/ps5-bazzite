# SPDX-License-Identifier: GPL-3.0-or-later
"""units.py reads the GPU's compute units from the driver's lines in the kernel log, without a password. The lines
are the ones the driver printed on our PS5 on 13-12-2026."""

from __future__ import annotations

from compute_units import units

LAYOUT_36 = "amdgpu 0000:20:00.0: SE 2, SH per SE 2, CU per SH 10, active_cu_number 36\n"
LAYOUT_40 = "amdgpu 0000:20:00.0: SE 2, SH per SE 2, CU per SH 10, active_cu_number 40\n"
UNLOCK_3 = (
    "amdgpu 0000:20:00.0: ps5-40cu-enable: mode=3 se=0 sh=0 CC=0xffe00000->0xffe00000 SPI=0x0000ffff->0x0000001f\n"
    "amdgpu 0000:20:00.0: ps5-40cu-enable: mode=3 se=0 sh=1 CC=0xfff00000->0xffe00000 SPI=0x0000ffff->0x0000001f\n"
    "amdgpu 0000:20:00.0: ps5-40cu-enable: mode=3 se=1 sh=0 CC=0xffe00000->0xffe00000 SPI=0x0000ffff->0x0000001f\n"
    "amdgpu 0000:20:00.0: ps5-40cu-enable: mode=3 se=1 sh=1 CC=0xfff00000->0xffe00000 SPI=0x0000ffff->0x0000001f\n")


def test_stock_the_count_without_the_map():
    u = units.parse(LAYOUT_36, "0")
    assert u.layout == units.Layout(2, 2, 5)
    assert u.layout.rows == ["SE0.SH0", "SE0.SH1", "SE1.SH0", "SE1.SH1"] and u.layout.total == 40
    assert (u.active, u.locked, u.masks, u.switch) == (36, 4, None, False)


def test_the_switch_on_gives_the_map():
    u = units.parse(UNLOCK_3 + LAYOUT_40, "3")
    assert (u.active, u.locked, u.switch, u.source) == (40, 0, True, "log")
    assert u.masks == [0x1f] * 4


def test_the_probe_mode_puts_the_masks_back_so_its_lines_say_nothing():
    """Mode 1 (= 4) writes and restores CC and SPI: the values after the arrow are not what runs."""
    probe = UNLOCK_3.replace("mode=3", "mode=1")
    u = units.parse(probe + LAYOUT_36, "1")
    assert u.active == 36 and u.masks is None and u.switch is False


def test_lines_that_dont_add_up_to_the_count_are_not_shown():
    u = units.parse(UNLOCK_3 + LAYOUT_36, "3")
    assert u.active == 36 and u.masks is None


def test_the_last_layout_line_counts():
    u = units.parse(LAYOUT_36 + UNLOCK_3 + LAYOUT_40, "3")
    assert u.active == 40 and u.masks == [0x1f] * 4


def test_nothing_in_the_log():
    u = units.parse("", None)
    assert not u.layout.known and u.active is None and u.locked is None and u.switch is None


def test_another_layout():
    u = units.parse("SE 1, SH per SE 2, CU per SH 8, active_cu_number 14\n", None)
    assert u.layout.rows == ["SE0.SH0", "SE0.SH1"] and u.layout.wgps == 4 and u.layout.total == 16
    assert u.locked == 2


def test_a_row_runs_the_spi_bits_cc_does_not_mark_inactive():
    layout = units.Layout(2, 2, 5)
    assert units.live_mask(0xffff, 0xffe00000, layout) == 0x1f
    assert units.live_mask(0xffff, 0xfff00000, layout) == 0x0f
    assert units.live_mask(0x07, 0, layout) == 0x07


def test_masks_fit():
    u = units.parse(LAYOUT_36, "0")
    assert units.masks_fit([0x1f, 0x0f, 0x1f, 0x0f], u)
    assert not units.masks_fit([0x1f, 0x1f, 0x1f, 0x1f], u)
    assert not units.masks_fit([0x1f, 0x0f], u)
    assert units.scan_masks("0x1f,0x0f,0x1f,0x0f") == [0x1f, 0x0f, 0x1f, 0x0f]


def test_the_switch_from_sysfs(tmp_path):
    path = tmp_path / "ps5_cu_unlock"
    path.write_text("3\n")
    assert units.switch_mode(path) == "3"
    assert units.switch_mode(tmp_path / "none") is None
