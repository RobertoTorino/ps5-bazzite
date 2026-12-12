# SPDX-License-Identifier: GPL-3.0-or-later
"""The Overview tab in words (owner, 12-12-2026: the window did not say which profile is active, or what the best
setting is): what the board runs now, and what the records point to, each as one card with one button at most.

running() names the profile this boot runs: the first of profiles.PROFILES that would write nothing over this
boot's split, GTT limit, GPU driver options and, for the Smooth profile, the swap layout and the guard. "" when none
fits: the board runs settings of the owner's own.

cards() gives the cards in order: the profile, the change the learning steps have ready, recording when it is off,
what the memory review found (review.py), what was no lack of memory, and the swap. A card's target names the place
its button opens: the Learning tab, a setting's card on its tab, or the Programs window. Nothing is written from a
card: a change goes through the learning steps or its own box, which ask first.

No Qt here: the window draws the cards (steps.Card), and the tests read them as text."""

from __future__ import annotations

import time
from dataclasses import dataclass

from . import guard, kargs, learn, profiles, review, swap, system

GOOD, ADVICE, NOTE = "good", "advice", "note"
LEARNING, LIMIT, SPLIT, SWAP, RECORD, PROGRAMS = "learning", "limit", "split", "swap", "record", "programs"
BUTTONS = {                             # a card's button: its word and the line under it
    LEARNING: ("Show", "The change"),
    LIMIT: ("Show", "The GTT limit"),
    SPLIT: ("Show", "The VRAM split"),
    SWAP: ("Show", "The swap layout"),
    RECORD: ("Show", "Recording"),
    PROGRAMS: ("Programs", "Memory over time"),
}
HALF = 0.5                              # the swap "has room" under this share at its peak


@dataclass(frozen=True)
class Card:
    kind: str                           # GOOD, ADVICE or NOTE: the card's edge
    title: str
    line: str
    detail: str = ""
    target: str = ""                    # one of BUTTONS, or none


def running(memory: system.Memory, cmdline: str, swap_setup: swap.Setup, guard_key: str,
            compressors: list[str]) -> str:
    """The key of the profile this boot runs, "" for none."""
    now = profiles.Board(memory, memory.vram_mib, kargs.NextBoot(memory.ttm_cmdline_pages, kargs.driver_in(cmdline)),
                         swap_setup, guard_key, compressors=compressors)
    if not memory.vram_mib:
        return ""
    return next((key for key in profiles.PROFILES if not profiles.lacks(key, now)), "")


def swap_words(memory: system.Memory, usage: system.Usage) -> str:
    parts = []
    zram = sum(z.size_mib for z in usage.zram)
    if zram:
        parts.append(f"{system.mib_text(zram)} of swap in RAM")
    if usage.disk_swap_size_mib:
        parts.append(f"{system.mib_text(usage.disk_swap_size_mib)} of swap on disk")
    return " and ".join(parts) or "no swap"


def profile_card(memory: system.Memory, usage: system.Usage, key: str, guard_key: str, waits: str,
                 recording: bool) -> Card:
    name = profiles.PROFILES[key][0] if key else ""
    line = "  ·  ".join([
        f"{system.mib_text(memory.vram_mib)} of VRAM",
        f"the GPU may borrow up to {system.mib_text(memory.gtt_mib)}",
        swap_words(memory, usage),
        "the suite's memory guard" if guard_key == guard.SUITE else "Bazzite's memory guard"])
    detail = (f"A restart waits. {waits}" if waits else "Nothing waits for a restart.") + (
        " Recording is on." if recording else " Recording is off.")
    return Card(GOOD if key else NOTE, f"This board runs the {name}" if key else "This board runs your own settings",
                line, detail)


def _times(count: int) -> str:
    return f"{count} time{'s' if count != 1 else ''}"


def _day(t: float) -> str:
    return time.strftime("%d-%m-%Y", time.localtime(t))


def review_cards(data: dict | None, swap_total_mib: int) -> list[Card]:
    """What the written memory review found, the most pressing first."""
    if data is None:
        return [Card(NOTE, "No memory review yet", "The review reads the board's journal while recording is on.",
                     "The first one is there within a minute after recording starts.")]
    days = round((data.get("until", 0) - data.get("since", 0)) / 86400)
    by_cause: dict[str, list[review.Event]] = {}
    for event in review.written_events(data):
        by_cause.setdefault(event.cause, []).append(event)
    out = []
    if review.OUTSIDE in by_cause:
        found = by_cause[review.OUTSIDE]
        most = max(found, key=lambda e: e.first.outside_kib).first
        out.append(Card(ADVICE, "The GPU's memory left the system no room",
                        f"{_times(len(found))} in {days} days the kernel ended programs while "
                        f"{system.mib_text(most.outside_kib // 1024)} of the RAM belonged to no program.",
                        "Swap was free each time, so more swap does not help. A lower GTT limit leaves the system "
                        "room.", LIMIT))
    if review.SWAP_FULL in by_cause:
        found = by_cause[review.SWAP_FULL]
        last = found[-1].first
        grown = swap_total_mib > last.swap_total_kib // 1024 * 1.1
        out.append(Card(NOTE if grown else ADVICE, "The swap ran full",
                        f"{_times(len(found))} in {days} days the kernel ended programs with the swap full, last on "
                        f"{_day(last.t)}.",
                        f"The swap was {system.mib_text(last.swap_total_kib // 1024)} then and is "
                        f"{system.mib_text(swap_total_mib)} now." if grown else "A larger swap helps here.", SWAP))
    if review.PROGRAMS in by_cause:
        found = by_cause[review.PROGRAMS]
        out.append(Card(ADVICE, "The programs filled the RAM",
                        f"{_times(len(found))} in {days} days the kernel ended programs with swap left, last on "
                        f"{_day(found[-1].first.t)}.",
                        "The Programs window shows what each program takes, and closes programs for games.", PROGRAMS))
    if data.get("pin_failures"):
        out.append(Card(ADVICE, "The screen got no VRAM",
                        f"{_times(data['pin_failures'])} in {days} days, last on {_day(data.get('pin_last', 0))}.",
                        "A larger VRAM split gives the screen room.", SPLIT))
    if not out and data.get("whole_journal", True):
        out.append(Card(GOOD, "Nothing ended for a lack of memory", f"The review covers the last {days} days.",
                        f"The memory guard ended {_times(data.get('guard_kills', 0))}." if data.get("guard_kills")
                        else ""))
    other = [f"{key.split(', ')[0]} crashed {count} times on one day."
             for key, count in sorted(data.get("loops", {}).items(), key=lambda kv: -kv[1])[:2]]
    if data.get("gpu_timeouts"):
        other.append(f"The GPU hung {_times(data['gpu_timeouts'])}, last on {_day(data.get('gpu_last', 0))}.")
    if other:
        out.append(Card(NOTE, "Not a lack of memory", " ".join(other), "No memory setting changes these."))
    if not data.get("whole_journal", True):
        out.append(Card(NOTE, "The kernel's entries could not be read",
                        "Only your own journal entries are in the review.", ""))
    return out


def swap_card(memory: system.Memory, usage: system.Usage, peak_mib: int, swap_setup: swap.Setup,
              free_disk_mib: int | None) -> Card:
    """The swap in one card: its peak in the recorded history, and what a swap file on the disk is for."""
    total = sum(z.size_mib for z in usage.zram) + usage.disk_swap_size_mib
    if not total:
        return Card(ADVICE, "The board has no swap", "Linux ends programs as soon as the RAM is full.",
                    "Bazzite's own layout has swap in RAM.", SWAP)
    roomy = peak_mib < total * HALF
    line = f"In the last 24 hours the swap held {system.mib_text(peak_mib)} of {system.mib_text(total)} at most."
    detail = ""
    if swap_setup.layout != swap.ZSWAP_FILE and free_disk_mib:
        detail = (f"The disk has {system.mib_text(free_disk_mib)} free. A swap file there is the overflow for when "
                  "the swap in RAM runs full.")
    return Card(NOTE, "The swap has room" if roomy else "The swap was half full or more", line, detail, SWAP)


def cards(profile: Card, change: learn.Change | None, recording: bool, data: dict | None, swap: Card,
          swap_total_mib: int) -> list[Card]:
    out = [profile]
    if change is not None:
        out.append(Card(ADVICE, "The app has a change to try", change.reason,
                        f"The change is {change.label}. Step 4 asks once, then writes it.", LEARNING))
    if not recording:
        out.append(Card(ADVICE, "Recording is off", "The app learns and reviews only while it records.",
                        "Recording runs as a service of your own and needs no password.", RECORD))
    return out + (review_cards(data, swap_total_mib) if recording or data is not None else []) + [swap]
