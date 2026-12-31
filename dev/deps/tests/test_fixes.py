# SPDX-License-Identifier: GPL-3.0-or-later
"""Fix's plan (pip into the app's venv, Homebrew, rpm-ostree, else the manual) and the weekly notification."""

from __future__ import annotations

import datetime
import subprocess

from nexus_deps import CATALOG
from nexus_deps.bazzite import BazziteState, Deployment
from nexus_deps.dependencies import (
    CheckResult, Dependency, DependencySource, DependencyStatus, EnvironmentVersion, ExternalTool, ToolSource,
    ToolStatus, Vulnerability, load_apps, refused_fix,
    load_catalog, load_tools,
)
from nexus_deps.fixes import Plan, Step, cap_step, dnf_step, notify, plan, problems, reminder_text, requirement
from nexus_deps.main_window import package_advice
from nexus_deps.system import Source, Update

VENV = "/home/u/.local/share/ps5-bazzite-suite/venv"
OWN = "/home/u/.local/share/ps5-sftp-tools/venv"
# A tool Homebrew has: this suite's catalog names none (cec-ctl comes with Fedora's v4l-utils alone).
BREWED = ExternalTool("stress-ng", ("stress-ng",), (ToolSource("cec", "A load test.", need="required"),),
                      brew="stress-ng", rpm="stress-ng")


def dependencies():
    return {d.name: d for d in load_catalog(CATALOG)}


def tools():
    return {t.name: t for t in load_tools(CATALOG)}


def which_all(name):
    return f"/usr/bin/{name}" if name in ("brew", "rpm-ostree", "notify-send") else None


def no_brew(name):
    return None if name == "brew" else which_all(name)


def only_dnf(name):
    return "/usr/bin/dnf" if name == "dnf" else None


def result(packages=(), tool_results=(), installed=("board", "cec", "sftp", "portal")):
    return CheckResult(list(packages), list(tool_results), frozenset(installed))


def test_nothing_broken_needs_no_fix():
    pyqt = dependencies()["PyQt6"]
    fine = DependencyStatus(pyqt, (EnvironmentVersion(VENV, ("portal", "board"), "6.11.0"),))
    found = ToolStatus(tools()["cec-ctl"], "/usr/bin/cec-ctl")
    assert not plan(result([fine], [found]), which_all)
    assert problems(result([fine], [found])) == []


def test_missing_and_outdated_packages_go_into_their_own_venv():
    deps = dependencies()
    paramiko = deps["paramiko"]
    pyqt = deps["PyQt6"]
    vuln = Vulnerability("CVE-1", fixed="5.0.1")
    statuses = [
        DependencyStatus(pyqt, (EnvironmentVersion(VENV, ("portal", "board"), ""),)),         # missing
        DependencyStatus(paramiko, (EnvironmentVersion(OWN, ("sftp",), "5.0.0", vulnerabilities=(vuln,)),)),
    ]
    steps = plan(result(statuses), which_all).steps
    assert [step.kind for step in steps] == ["pip", "pip"]
    assert steps[0].command[:6] == (f"{VENV}/bin/python", "-m", "pip", "install", "--disable-pip-version-check",
                                    "--upgrade")
    wanted = {s.specifier for s in pyqt.sources if s.owner in ("portal", "board")}       # the catalog's, not a copy
    assert len(wanted) == 1 and steps[0].command[6:] == ("PyQt6" + wanted.pop(),)   # the apps' one specifier, once
    assert steps[1].command[6:] == (requirement(statuses[1], statuses[1].environments[0]),)
    assert steps[1].command[6].startswith("paramiko") and steps[1].command[6].endswith(",>=5.0.1")
    assert not any(step.restart for step in steps)


def test_a_fix_the_app_does_not_accept_is_not_for_fix():
    """A vulnerability fixed only in a release above the app's specifier: pip cannot meet both (owner, 20-11-2026:
    "paramiko>=3.4,<5,>=5.0.0", no version found), so Fix leaves it and the card says the app comes first."""
    capped = Dependency("paramiko", (DependencySource("sftp", ">=3.4,<5"),))
    vuln = Vulnerability("CVE-1", fixed="5.0.0")
    env = EnvironmentVersion(OWN, ("sftp",), "4.0.0", vulnerabilities=(vuln,))
    status = DependencyStatus(capped, (env,))
    assert refused_fix(capped, env) == ("5.0.0", ("sftp",))
    assert requirement(status, env) == "paramiko>=3.4,<5"
    assert not plan(result([status]), which_all)
    advice = package_advice(status, load_apps(CATALOG))
    assert "5.0.0 fixes the known vulnerabilities of paramiko 4.0.0, but PS5 SFTP Manager accepts only &gt;=3.4,&lt;5." in advice
    assert "Fix cannot install it" in advice and "Update paramiko" not in advice
    older = EnvironmentVersion(OWN, ("sftp",), "3.3.0", ("sftp",), (vuln,), ("sftp",))       # too old as well
    assert plan(result([DependencyStatus(capped, (older,))]), which_all).steps[0].command[6:] == ("paramiko>=3.4,<5",)
    inside = EnvironmentVersion(OWN, ("sftp",), "4.0.0", vulnerabilities=(Vulnerability("CVE-2", fixed="4.0.1"),))
    assert refused_fix(capped, inside) == ("4.0.1", ())
    assert requirement(DependencyStatus(capped, (inside,)), inside) == "paramiko>=3.4,<5,>=4.0.1"


def test_a_missing_required_tool_comes_from_homebrew_first_then_rpm_ostree():
    missing = [ToolStatus(BREWED), ToolStatus(tools()["cec-ctl"])]              # both required by PS5 CEC Manager
    steps = plan(result(tool_results=missing), which_all).steps
    assert [(s.kind, s.command) for s in steps] == [
        ("brew", ("/usr/bin/brew", "install", "stress-ng")),
        ("rpm-ostree", ("rpm-ostree", "install", "--idempotent", "--allow-inactive", "v4l-utils"))]
    assert steps[1].restart and not steps[0].restart
    without_brew = plan(result(tool_results=missing), no_brew)
    assert [s.command[-2:] for s in without_brew.steps] == [("stress-ng", "v4l-utils")] and without_brew.restart


def test_optional_and_unfixable_tools_stay_out():
    t = tools()
    optional = ToolStatus(t["notify-send"])                                     # optional for Controller
    assert not plan(result(tool_results=[optional], installed=("controller",)), which_all)
    assert not plan(result(tool_results=[ToolStatus(t["cec-ctl"])], installed=("sftp",)), which_all)   # no CEC app
    pkexec = ToolStatus(t["pkexec"])                                 # required by Webcam; no brew, no rpm
    fixed = plan(result(tool_results=[pkexec], installed=("webcam",)), which_all)
    assert fixed.manual == ("pkexec",) and not fixed


def test_every_tool_names_at_most_one_formula_and_package():
    for tool in load_tools(CATALOG):
        assert " " not in tool.brew and " " not in tool.rpm, tool.name
    named = {name for name, tool in tools().items() if tool.rpm}
    # FFmpeg comes inside Remote Play; the others are part of Bazzite. CU Unlock, Cores and Threads and GPU Manager name
    # their packages as in the twin (owner, 20-11-2026 and 24-11-2026), and so do the tools that came from the twin's
    # catalog for Board Test, the GPU Manager's loads, Remote Play and the emulator managers (28-11-2026).
    assert named == {"busctl", "cec-ctl", "glmark2", "journalctl", "lspci", "ras-mc-ctl",
                     "stress-ng", "sudo", "taskset", "umr", "vkmark",
                     "glmark2-wayland", "vkcube", "glxgears", "sensors", "vulkaninfo", "glxinfo", "vainfo",
                     "mangohud", "nvme", "smartctl", "fio", "speedtest", "podman", "SDL3", "libva", "FUSE 2",
                     "fusermount",
                     # Memory Manager's swap layout, with the packages the twin names (owner, 12-12-2026)
                     "btrfs", "fallocate", "mkswap", "selinuxenabled", "semanage", "chcon",
                     # PS5 Game Loader starts its games with it
                     "umu-run"}


def test_the_reminder_says_what_needs_the_user():
    t = tools()
    waiting = BazziteState(Deployment("44.1", 1, True, False), Deployment("44.2", 2, False, True), "",
                           datetime.datetime.now().astimezone())
    quiet = BazziteState(waiting.running, None, "", waiting.updater_last)
    assert reminder_text(quiet, result()).text == ""
    note = reminder_text(quiet, result(tool_results=[ToolStatus(t["cec-ctl"])]), which_all)
    assert note.text == "Tools an installed app needs: cec-ctl." and list(note.actions) == ["fix", "open"]
    note = reminder_text(waiting, None)                                          # the check failed: Bazzite alone
    assert note.text.startswith("Bazzite 44.2 waits for a reboot") and list(note.actions) == ["open"]


class Run:
    def __init__(self, stdout="", code=0):
        self.calls, self.stdout, self.code = [], stdout, code

    def __call__(self, argv, **kwargs):
        self.calls.append(argv)
        return subprocess.CompletedProcess(argv, self.code, self.stdout, "")


def test_the_notification_waits_for_a_button():
    run = Run("fix\n")
    assert notify("Nexus Dependencies", "text", "/icon.webp", {"fix": "Fix…", "open": "Open"}, run, which_all) == "fix"
    assert run.calls == [["/usr/bin/notify-send", "--app-name", "Nexus Dependencies", "--icon", "/icon.webp", "--wait",
                          "--action=fix=Fix…", "--action=open=Open", "Nexus Dependencies", "text"]]
    assert notify("Nexus Dependencies", "text", "/i", {"open": "Open"}, Run(""), which_all) == ""        # closed
    old = Run(code=1)                                     # a notify-send without --action: the text alone
    assert notify("Nexus Dependencies", "text", "/i", {"open": "Open"}, old, which_all) == ""
    assert old.calls[1] == ["/usr/bin/notify-send", "--app-name", "Nexus Dependencies", "--icon", "/i", "Nexus Dependencies", "text"]
    assert notify("Nexus Dependencies", "", "/i", None, Run(), which_all) is None                       # nothing to say
    assert notify("Nexus Dependencies", "text", "/i", None, Run(), lambda name: None) is None           # no notify-send


def test_remind_opens_the_app_on_a_click(monkeypatch):
    import nexus_deps.__main__ as entry
    started = []
    waiting = BazziteState(Deployment("44.1", 1, True, False), Deployment("44.2", 2, False, True), "",
                           datetime.datetime.now().astimezone())
    monkeypatch.setattr(entry, "check_all", lambda *args: result())
    monkeypatch.setattr(entry, "read_state", lambda: waiting)
    monkeypatch.setattr(entry, "read_sources", lambda: ())
    monkeypatch.setattr(entry, "read_upstreams", lambda section: ())         # Sony is not asked from a test
    monkeypatch.setattr(entry, "read_pins", lambda section: ())              # nor GitHub
    monkeypatch.setattr(entry, "notify", lambda title, text, icon, actions: "open")
    monkeypatch.setattr(entry, "checkout_stamp", lambda checkout: "")  # git is not started
    monkeypatch.setattr(entry.subprocess, "Popen", lambda argv, **kw: started.append(argv))
    monkeypatch.setattr("sys.argv", ["nexus_deps", "--remind"])
    assert entry.main() == 0
    assert len(started) == 1 and started[0][0].endswith("dev/deps/run.sh")
    assert started[0][1:] == []
    monkeypatch.setattr(entry, "notify", lambda *args: "fix")
    started.clear()
    assert entry.main() == 0 and started[0][-1] == "--fix"


def test_an_empty_plan_is_false():
    assert not Plan() and not Plan(manual=("Steam",))


def test_the_machines_updates_alone_make_a_notification_with_fix():
    """The hourly timer's sources are Nexus Dependencies' since 09-11-2026: Homebrew's updates alone are worth a word."""
    quiet = BazziteState(Deployment("44.1", 1, True, False), None, "", datetime.datetime.now().astimezone())
    brew = Source("brew", "Homebrew", (Update("node", "26.13.0_1", "26.13.0_2"), Update("lz4", "1.10.0", "1.11.0")),
                  step=Step("brew", "2 Homebrew update(s)", ("brew", "upgrade")))
    current = Source("flatpak", "Flatpak")
    note = reminder_text(quiet, result(), which_all, (brew, current))
    assert note.text == "Updates: Homebrew (2)." and list(note.actions) == ["fix", "open"]
    failed = Source("rust", "Rust", error="offline")
    assert reminder_text(quiet, result(), which_all, (current, failed)).text == ""
    venv = Source("venv", "Python venv (.venv-linux)", note="The venv was made with Python 3.14 and runs 3.15 now.")
    assert reminder_text(quiet, result(), which_all, (venv,)).text == venv.note


def test_a_flattened_image_installs_with_dnf_and_a_checkbox_per_package(atomic):
    """No ostree (a PS5 image): the Fedora package with dnf through pkexec, there at once, no rpm-ostree."""
    atomic.unlink()
    missing = [ToolStatus(BREWED)]
    steps = plan(result(tool_results=missing, installed=("cec",)), only_dnf).steps
    assert [(step.kind, step.command, step.restart, step.packages) for step in steps] == [
        ("dnf", ("pkexec", "dnf", "install", "-y", "stress-ng"), False, ("stress-ng",))]


def test_chosen_keeps_the_checked_packages_and_a_kernel_restarts():
    step = dnf_step("3 system package(s) with dnf", "upgrade", ("fio", "linux-ps5", "kernel-tools"))
    assert step.restart
    fio = step.choose(("fio",))
    assert fio.command == ("pkexec", "dnf", "upgrade", "-y", "fio") and not fio.restart
    assert step.choose(("linux-ps5", "fio")).packages == ("fio", "linux-ps5")       # in the step's order
    assert step.choose(()) is None and step.choose(step.packages) is step
    pip = Step("pip", "a", ("python", "-m", "pip", "install", "a"))
    whole = Plan((pip, step))
    assert whole.chosen({1: ("fio",)}).steps == (pip, step.choose(("fio",)))
    assert whole.chosen({}).steps == (pip,)                          # none checked: the dnf step goes


def test_move_cap_runs_the_checkouts_tool_for_a_package_above_a_cap(tmp_path):
    """Move cap (owner, 04-12-2026): the checkout's tools/move_requirement.py, when a cap leaves the release out."""
    crypto = Dependency("cryptography", (DependencySource("clb", ">=44,<51"), DependencySource("remoteplay", ">=42,<52")))
    tool = tmp_path / "tools" / "move_requirement.py"
    above = DependencyStatus(crypto, (), "51.0.1")
    assert cap_step(above, checkout=tmp_path) is None                         # a checkout without the tool
    tool.parent.mkdir()
    tool.write_text("", encoding="utf-8")
    step = cap_step(above, {"clb": "PS5 XB Remote Play"}.get, checkout=tmp_path)
    assert step == Step("cap", "The cap of PS5 XB Remote Play on cryptography, to take 51.0.1, in this checkout",
                        ("python3", str(tool), "cryptography"))
    assert cap_step(DependencyStatus(crypto, (), "50.0.2"), checkout=tmp_path) is None
