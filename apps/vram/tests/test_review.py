# SPDX-License-Identifier: GPL-3.0-or-later
"""The memory review with a fake journal. The kernel's reports are the ones the owner's board logged: 27-11-2026
(6 GB split, the RAM held outside the programs with 2.4 GiB of swap free) and 26-11-2026 (shadPS4, the swap full).
Other setups: a container at its own limit, a board without swap, and a user who may not read the kernel's
entries."""

import json

from vram_manager import review

BOOT = "f0044d27f7624559a1f42a950c1aad36"
CGROUP = "/user.slice/user-1000.slice/user@1000.service/app.slice"


def report(t: float, task: str, unit: str, anon=(20935, 13420), files=(2409, 27775), slab=(30649, 63177),
           shmem: int = 9398, tables: int = 11669, free: int = 48910, swap_free: int = 2567860,
           swap_total: int = 4939772, ram: int = 2549783, reserved: int = 79817, constraint: str = "CONSTRAINT_NONE",
           boot: str = BOOT, kills: int = 1) -> list[dict]:
    lines = ["SystemService_A invoked oom-killer: gfp_mask=0x140cca(GFP_HIGHUSER_MOVABLE|__GFP_COMP), order=0",
             f"active_anon:{anon[0]} inactive_anon:{anon[1]} isolated_anon:0",
             f" active_file:{files[0]} inactive_file:{files[1]} isolated_file:0",
             " unevictable:29 dirty:7 writeback:5",
             f" slab_reclaimable:{slab[0]} slab_unreclaimable:{slab[1]}",
             f" mapped:11198 shmem:{shmem} pagetables:{tables}",
             f" free:{free} free_pcp:0 free_cma:0",
             "Node 0 DMA free:13312kB boost:0kB min:92kB low:112kB high:132kB active_anon:0kB",
             f"Free swap  = {swap_free}kB", f"Total swap = {swap_total}kB", f"{ram} pages RAM",
             f"{reserved} pages reserved"]
    lines += [f"oom-kill:constraint={constraint},nodemask=(null),cpuset=/,mems_allowed=0,global_oom,"
              f"task_memcg={CGROUP}/{unit},task={task},pid=4110,uid=1000"] * kills
    return [{"MESSAGE": line, "_BOOT_ID": boot, "__REALTIME_TIMESTAMP": str(int((t + i * 0.001) * 1e6))}
            for i, line in enumerate(lines)]


def crash(t: float, name: str, sig: str = "SIGSEGV") -> dict:
    return {"COREDUMP_COMM": name, "COREDUMP_SIGNAL_NAME": sig, "__REALTIME_TIMESTAMP": str(int(t * 1e6))}


class Journal:
    def __init__(self, kernel=(), crashes=(), guard=(), any_kernel: bool = True):
        self.kernel, self.crashes, self.guard, self.any_kernel, self.calls = kernel, crashes, guard, any_kernel, []

    def __call__(self, args):
        self.calls.append(args)
        if "_TRANSPORT=kernel" in args:
            found = self.kernel if "-g" in args else ([{"MESSAGE": "Linux version"}] if self.any_kernel else [])
        elif f"MESSAGE_ID={review.COREDUMP}" in args:
            found = self.crashes
        else:
            found = self.guard
        return "".join(json.dumps(e) + "\n" for e in found)


NOW = 1_796_000_000.0


def test_outside_the_programs_with_swap_left():
    kills, pins, hangs = review.read_kernel(report(NOW, "code", "app-code@8e90.service"))
    kill = kills[0]
    assert (kill.task, kill.unit, kill.board) == ("code", "app-code@8e90.service", True)
    assert kill.programs_kib == (20935 + 13420) * 4 and kill.ram_kib == (2549783 - 79817) * 4
    assert kill.outside_kib == kill.ram_kib - (34355 + 30184 + 93826 + 11669 + 48910) * 4   # 8.6 GiB of 9.4 GiB
    assert kill.cause == review.OUTSIDE and not pins and not hangs


def test_swap_full_comes_first():
    """shadPS4 on 26-11-2026: 6.9 GiB in the programs' pages, its shared memory in them, and no swap left."""
    kills, _p, _h = review.read_kernel(report(NOW, "shadPS4:Main", "app-steam-app3880967987-461439.scope",
                                              anon=(613068, 1193557), shmem=1479492, swap_free=0))
    assert kills[0].cause == review.SWAP_FULL


def test_programs_and_a_board_without_swap():
    kills, _p, _h = review.read_kernel(report(NOW, "java", "app-idea.scope", anon=(900000, 1300000),
                                              swap_free=0, swap_total=0))
    assert kills[0].cause == review.PROGRAMS


def test_a_container_at_its_own_limit_is_not_the_board():
    kills, _p, _h = review.read_kernel(report(NOW, "python", "libpod-ebd4.scope", constraint="CONSTRAINT_MEMCG"))
    assert kills[0].cause == review.OWN_LIMIT


def test_kills_close_together_are_one_event_and_a_new_boot_is_another():
    entries = (report(NOW, "code", "a.scope", kills=3) + report(NOW + 60, "plasmashell", "plasma.service")
               + report(NOW + 90, "steam", "b.scope", boot="other") + report(NOW + 900, "code", "a.scope"))
    kills, _p, _h = review.read_kernel(entries)
    found = review.events(kills)
    assert [len(e.kills) for e in found] == [4, 1, 1]
    assert found[0].tasks == ["code", "plasmashell"]


def test_gpu_errors_and_crash_loops():
    kernel = [{"MESSAGE": "[drm:amdgpu_dm_plane_helper_prepare_fb [amdgpu]] *ERROR* Failed to pin framebuffer: -ENOMEM",
               "__REALTIME_TIMESTAMP": str(int(NOW * 1e6))},
              {"MESSAGE": "amdgpu 0000:01:00.0: ring gfx_0.0.0 timeout, signaled seq=1, emitted seq=3",
               "__REALTIME_TIMESTAMP": str(int((NOW + 5) * 1e6))},
              {"MESSAGE": ["bytes", "not", "text"]}]
    crashes = [crash(NOW + i, "steamwebhelper") for i in range(review.LOOP)] + [crash(NOW, "rpcs3", "SIGABRT")]
    got = review.read(NOW + 3600, journal=Journal(kernel, crashes, [{"MESSAGE": "Killed /user.slice/x due to"}]))
    assert (got.pin_failures, got.gpu_timeouts, got.guard_kills) == (1, 1, 1)
    assert got.crashes == {"steamwebhelper, SIGSEGV": review.LOOP, "rpcs3, SIGABRT": 1}
    assert got.loops == {"steamwebhelper, SIGSEGV": review.LOOP}
    said = " ".join(review.findings(got))
    assert "The screen got no VRAM 1 time " in said and "steamwebhelper crashed 20 times on one day" in said
    assert "rpcs3" not in said


def test_findings_in_words_and_the_written_file(tmp_path):
    journal = Journal(report(NOW, "code", "app-code@8e90.service", kills=2)
                      + report(NOW + 7200, "shadPS4:Main", "game.scope", anon=(613068, 1193557), swap_free=0))
    got = review.read(NOW + 86400, days=30, journal=journal)
    said = review.findings(got)
    assert said[0].startswith("The kernel ended programs while the RAM was held outside the programs: 1 time, ")
    assert "At most 8.6 GiB of 9.4 GiB was there, and 2.4 GiB of swap was free." in said[0]
    assert said[1].startswith("The kernel ended programs with the swap full: 1 time, ")
    assert "2 kills (code). The RAM was held outside the programs, with swap left." in review.event_text(got.events[0])
    assert ["--since", f"@{int(NOW + 86400 - 30 * 86400)}"] == journal.calls[0][:2]
    path = tmp_path / "data" / "review.json"
    review.write(got, path)
    data = review.read_written(path)
    assert data["findings"] == said and [e["cause"] for e in data["events"]] == [review.OUTSIDE, review.SWAP_FULL]
    assert review.read_written(tmp_path / "none.json") is None


def test_nothing_happened_and_a_journal_without_the_kernel():
    quiet = review.read(NOW, journal=Journal())
    assert review.findings(quiet) == [] and "Nothing ended for a lack of memory" in review.text(quiet)
    own = review.read(NOW, journal=Journal(any_kernel=False))
    assert not own.whole_journal and "Only your own journal entries" in review.findings(own)[-1]
