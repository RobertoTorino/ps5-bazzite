# SPDX-License-Identifier: GPL-3.0-or-later
"""The Overview tab's cards as text: the profile the board runs (the fixtures' board with the 6 GB split and the
11.5 GiB limit, the owner's board with the PS5 emulator profile, and a board with settings of its own), what the
written memory review points to, and the swap."""

from dataclasses import replace

from test_review import NOW, Journal, report

from vram_manager import guard, learn, overview, review, swap, system

CMDLINE = "BOOT_IMAGE=x rw ttm.pages_limit=3014656 zswap.enabled=0"
PS5 = "rw ttm.pages_limit=3670016 amdgpu.sched_policy=2 amdgpu.vm_update_mode=0 amdgpu.cwsr_enable=0"


def test_the_profile_the_board_runs(sys_root, proc_root):
    memory = system.read_memory(sys_root, proc_root)
    assert overview.running(memory, CMDLINE, swap.Setup(), guard.BAZZITE, ["zstd"]) == "games"
    ps5 = replace(memory, vram_mib=512, ttm_cmdline_pages=3670016)
    assert overview.running(ps5, PS5, swap.Setup(), guard.SUITE, ["zstd"]) == "ps5"
    assert overview.running(ps5, CMDLINE.replace("3014656", "3670016"), swap.Setup(), guard.SUITE, ["zstd"]) == ""
    assert overview.running(replace(memory, vram_mib=512, ttm_cmdline_pages=None), "rw", swap.Setup(),
                            guard.BAZZITE, ["zstd"]) == "defaults"
    assert overview.running(replace(memory, vram_mib=None), CMDLINE, swap.Setup(), guard.BAZZITE, ["zstd"]) == ""


def test_the_profile_card_names_it_and_what_waits(sys_root, proc_root):
    memory, usage = system.read_memory(sys_root, proc_root), system.read_usage(sys_root, proc_root)
    card = overview.profile_card(memory, usage, "games", guard.SUITE, "", True)
    assert card.title == "This board runs the Games profile" and card.kind == overview.GOOD
    assert card.line.startswith("6.0 GiB of VRAM  ·  the GPU may borrow up to 9.4 GiB  ·  ")
    assert "of swap in RAM" in card.line and card.line.endswith("the suite's memory guard")
    assert card.detail == "Nothing waits for a restart. Recording is on."
    own = overview.profile_card(memory, usage, "", guard.BAZZITE, "4 GB is in CMOS.", False)
    assert own.title == "This board runs your own settings" and own.kind == overview.NOTE
    assert own.detail == "A restart waits. 4 GB is in CMOS. Recording is off."
    assert overview.swap_words(memory, system.Usage()) == "no swap"


def written(journal: Journal) -> dict:
    return review.as_dict(review.read(NOW + 86400, journal=journal))


def test_the_review_as_cards():
    journal = Journal(report(NOW, "code", "app-code@8e90.service", kills=2)
                      + report(NOW + 7200, "shadPS4:Main", "game.scope", anon=(613068, 1193557), swap_free=0)
                      + [{"MESSAGE": "*ERROR* Failed to pin framebuffer: -ENOMEM",
                          "__REALTIME_TIMESTAMP": str(int(NOW * 1e6))}],
                      [{"COREDUMP_COMM": "steamwebhelper", "COREDUMP_SIGNAL_NAME": "SIGSEGV",
                        "__REALTIME_TIMESTAMP": str(int(NOW * 1e6))}] * review.LOOP)
    cards = overview.review_cards(written(journal), 7595)
    assert [(c.title, c.kind, c.target) for c in cards] == [
        ("The GPU's memory left the system no room", overview.ADVICE, overview.LIMIT),
        ("The swap ran full", overview.NOTE, overview.SWAP),                # 4.7 GiB then, 7.4 GiB now
        ("The screen got no VRAM", overview.ADVICE, overview.SPLIT),
        ("Not a lack of memory", overview.NOTE, "")]
    assert "1 time in 30 days the kernel ended programs while 8.6 GiB of the RAM belonged to no program" in cards[0].line
    assert cards[1].detail == "The swap was 4.7 GiB then and is 7.4 GiB now."
    assert overview.review_cards(written(journal), 4823)[1].kind == overview.ADVICE     # the swap did not grow
    assert cards[3].line == "steamwebhelper crashed 20 times on one day."


def test_a_quiet_review_no_review_and_a_journal_without_the_kernel():
    assert [c.title for c in overview.review_cards(written(Journal()), 7595)] == ["Nothing ended for a lack of memory"]
    assert overview.review_cards(None, 7595)[0].title == "No memory review yet"
    assert [c.title for c in overview.review_cards(written(Journal(any_kernel=False)), 7595)] == [
        "The kernel's entries could not be read"]


def test_the_swap_card_and_the_cards_in_order(sys_root, proc_root):
    memory, usage = system.read_memory(sys_root, proc_root), system.read_usage(sys_root, proc_root)
    total = sum(z.size_mib for z in usage.zram)
    roomy = overview.swap_card(memory, usage, 10, swap.Setup(), 500000)
    assert roomy.title == "The swap has room" and "The disk has 488.3 GiB free." in roomy.detail
    full = overview.swap_card(memory, usage, total, swap.Setup(swap.ZSWAP_FILE, compressor="zstd", file_mib=8192), 9)
    assert full.title == "The swap was half full or more" and full.detail == ""
    assert overview.swap_card(memory, system.Usage(), 0, swap.Setup(), None).title == "The board has no swap"
    profile = overview.profile_card(memory, usage, "games", guard.BAZZITE, "", False)
    change = learn.Change(learn.GUARD, guard.SUITE, guard.BAZZITE, "The kernel ended A.", "the suite's memory guard")
    cards = overview.cards(profile, change, False, None, roomy, total)
    assert [c.title for c in cards] == ["This board runs the Games profile", "The app has a change to try",
                                        "Recording is off", "The swap has room"]
    assert cards[1].target == overview.LEARNING and cards[2].target == overview.RECORD
    assert "No memory review yet" in [c.title for c in overview.cards(profile, None, True, None, roomy, total)]
