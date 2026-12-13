# SPDX-License-Identifier: GPL-3.0-or-later

from __future__ import annotations

from PyQt6.QtCore import QEventLoop, Qt, QTimer
from PyQt6.QtWidgets import QDialogButtonBox, QLabel

from nexus_deps import CATALOG
from nexus_deps.bazzite import BazziteState, Deployment
from nexus_deps.dependencies import (
    CheckResult, DependencyStatus, EnvironmentVersion, ExternalTool, ToolSource, ToolStatus, Vulnerability, load_apps,
    load_catalog, load_tools,
)
from nexus_deps.fixes import Plan, Step
from nexus_deps.main_window import ConfirmDialog, DependencyWindow, FixDialog, about_text, confirm_text, tool_advice

SHARED = "/home/test/.local/share/ps5-bazzite-suite/venv"
SFTP = "/home/test/.local/share/ps5-sftp-tools/venv"               # an app with a venv of its own
# Tools made for these checks, apart from the catalog: one that works only as root, one of two commands, and a
# flashrom that must have the internal programmer.
ROOTED = ExternalTool("umr", ("umr",), (ToolSource("board", "Reads the GPU's registers."),),
                      description="AMD's register debugger.", root=True)
SPEEDTEST = ExternalTool("speedtest", ("speedtest", "speedtest-cli"), (ToolSource("board", "Internet speed test."),))
FLASHROM = ExternalTool("flashrom", ("flashrom",), (ToolSource("board", "Reads the firmware."),),
                        probe="flashrom-internal")


def _wait_for(predicate, ms=3000):
    loop = QEventLoop()
    timer = QTimer()
    timer.timeout.connect(lambda: predicate() and loop.quit())
    timer.start(10)
    QTimer.singleShot(ms, loop.quit)
    loop.exec()
    timer.stop()
    return predicate()


def _window(result: CheckResult, bazzite=None, system=(), extra_tools=(), **kwargs) -> DependencyWindow:
    """The window on *result*; Bazzite's state from *bazzite*, else none, and the machine's updates from *system* (the
    board's own are never read here). Fix's question is answered No unless a test passes its own *ask*.
    *extra_tools* get a card after the catalog's."""
    kwargs.setdefault("ask", lambda plan: None)
    kwargs.setdefault("check", lambda: result)
    window = DependencyWindow(load_catalog(CATALOG), [*load_tools(CATALOG), *extra_tools], load_apps(CATALOG),
                              bazzite=bazzite or (lambda: BazziteState(error="Not read in a test.")),
                              system=lambda: tuple(system), **kwargs)
    assert _wait_for(lambda: window.check_button.isEnabled())
    return window


def _catalog():
    return ({d.name: d for d in load_catalog(CATALOG)}, {t.name: t for t in load_tools(CATALOG)})


def test_window_displays_package_and_tool_results(qapp):
    dependencies, tools = _catalog()
    result = CheckResult(
        [DependencyStatus(dependencies["PyQt6"], (EnvironmentVersion(SHARED, ("portal", "board"), "6.11.0"),
                                                  EnvironmentVersion(SFTP, ("sftp",), "6.11.0")), "6.12.0"),
         DependencyStatus(dependencies["paramiko"], (EnvironmentVersion(SFTP, ("sftp",), "5.1.0"),),
                          "5.1.0"),
         DependencyStatus(dependencies["pygame-ce"], (), "2.5.8")],
        [ToolStatus(tools["pkexec"], "/usr/bin/pkexec"),
         ToolStatus(tools["notify-send"], "/home/test/.local/bin/notify-send"),
         ToolStatus(tools["paplay"]),
         ToolStatus(tools["cec-ctl"])],
        frozenset({"portal", "board", "sftp", "cec"}),
    )
    window = _window(result)
    try:
        pyqt = window.cards["PyQt6"]
        assert pyqt.status.text() == "Update available"
        assert pyqt.latest.text() == "Latest on PyPI: 6.12.0"
        assert "Board Test" in pyqt.installed.text() and "SFTP Manager" in pyqt.installed.text()
        assert window.cards["paramiko"].status.text() == "Up to date"
        assert window.cards["pygame-ce"].status.text() == "Not needed"
        assert window.tool_cards["pkexec"].status.text() == "Available"
        assert window.tool_cards["pkexec"].location.text().endswith("/pkexec")
        assert window.tool_cards["notify-send"].status.text() == "Available"
        assert window.tool_cards["paplay"].status.text() == "Not installed"
        assert window.tool_cards["cec-ctl"].status.text() == "Missing"
        text = window.result_label.text()
        assert "Missing, needed by an installed app:</b> cec-ctl" in text
        assert "Optional, not installed: paplay" in text
        assert window.box_missing.value.text() == "1"
        assert window.box_updates.value.text() == "1"
    finally:
        window.close()


def test_missing_package_in_an_app_environment_is_reported(qapp):
    dependencies, _tools = _catalog()
    result = CheckResult(
        [DependencyStatus(dependencies["pygame-ce"], (EnvironmentVersion(SFTP, ("sftp",), ""),), "2.5.8")],
        [], frozenset({"sftp"}))
    window = _window(result)
    try:
        assert window.cards["pygame-ce"].status.text() == "Missing"
        assert "missing" in window.cards["pygame-ce"].installed.text()
        assert "Packages missing or at a wrong version:</b> pygame-ce" in window.result_label.text()
    finally:
        window.close()


def test_tools_that_need_root_say_so(qapp):
    window = _window(CheckResult([], [], frozenset()), extra_tools=[ROOTED])
    try:
        def says_root(name):
            return any("Needs root." in label.text() for label in window.tool_cards[name].findChildren(QLabel))
        assert says_root("umr")
        assert not says_root("pkexec") and not says_root("cec-ctl")
        assert window.tool_cards["umr"].status.text() == "Not checked"
    finally:
        window.close()


def test_about_popup_describes_the_purpose(qapp):
    _dependencies, tools = _catalog()
    apps = load_apps(CATALOG)
    text = about_text(tools["cec-ctl"], apps)
    assert "HDMI-CEC" in text and "PS5 CEC Manager" in text and "(required)" in text
    assert "Needs root." in about_text(ROOTED, apps) and "Needs root." not in text
    window = _window(CheckResult([], [], frozenset()))
    try:
        card = window.cards["paramiko"]
        card.about_button.click()
        assert card.about_box is not None and card.about_box.isVisible()
        assert "SSH" in card.about_box.text() and "<b>PS5 SFTP Manager</b>" in card.about_box.text()
        card.about_box.close()
    finally:
        window.close()


def test_cve_marks(qapp):
    dependencies, _tools = _catalog()
    cve = Vulnerability("CVE-2099-1234", "Leaks a header", "6.12.1",
                        "https://security.snyk.io/vuln/?search=CVE-2099-1234")
    result = CheckResult(
        [DependencyStatus(dependencies["PyQt6"], (EnvironmentVersion(SHARED, ("portal",), "6.11.0", (), (cve,)),),
                          "6.12.1"),
         DependencyStatus(dependencies["paramiko"], (EnvironmentVersion(SFTP, ("sftp",), "5.1.0"),), "5.1.0"),
         DependencyStatus(dependencies["pygame-ce"], (EnvironmentVersion(SFTP, ("sftp",), "2.5.8"),), "2.5.8",
                          cve_error="offline")],
        [], frozenset({"portal", "sftp"}))
    window = _window(result)
    try:
        pyqt = window.cards["PyQt6"]
        assert "✗ CVE" in pyqt.cve.text() and pyqt.status.text() == "Needs update"     # a release fixes it
        assert "href='https://security.snyk.io/vuln/?search=CVE-2099-1234'>CVE-2099-1234</a> in 6.11.0" in \
            pyqt.vulnerabilities.text()
        assert "fixed in 6.12.1" in pyqt.vulnerabilities.text()
        assert "Update PyQt6 6.11.0 to 6.12.1 or newer for PS5 Bazzite Suite" in pyqt.advice.text()
        assert "✓ CVE" in window.cards["paramiko"].cve.text()
        assert window.cards["paramiko"].advice.isHidden()
        assert "CVE ?" in window.cards["pygame-ce"].cve.text()
        assert window.box_cves.value.text() == "1"
        assert "Known vulnerabilities:</b> PyQt6 6.11.0 (CVE-2099-1234)" in window.result_label.text()
        assert "Vulnerability check failed: pygame-ce" in window.result_label.text()
    finally:
        window.close()


def test_missing_tools_advise_what_they_are_needed_for(qapp):
    dependencies, tools = _catalog()
    installed = frozenset({"fan", "board", "webcam"})
    advice = tool_advice(tools["pkexec"], installed, load_apps(CATALOG))       # two of its three apps are installed
    assert advice.startswith("<b>Advice:</b> Install pkexec to be able to use:") and "SFTP Manager" not in advice
    assert "Webcam Manager</a>: Install or remove the camera udev rule. <b>(required)</b></li>" in advice
    assert "Fan Controller</a>: Turn the thermal guard on and off, and change it. <b>(required)</b></li>" in advice
    assert "Install speedtest or speedtest-cli" in tool_advice(SPEEDTEST, installed, load_apps(CATALOG))
    assert "Install a flashrom that has it" in tool_advice(FLASHROM, installed, load_apps(CATALOG),
                                                           "No internal programmer found.")
    # Neither PS5 CEC Manager nor Board Test is installed.
    assert tool_advice(tools["cec-ctl"], installed - {"board"}, load_apps(CATALOG)) == ""
    # A development app links to its page in the wiki.
    engine = tool_advice(tools["Nexus TTS's speech engine"], frozenset({"nrt"}), load_apps(CATALOG))
    assert "development/releases/'>Nexus Release Tool</a>: Record new video now" in engine
    window = _window(CheckResult(
        [DependencyStatus(dependencies["pygame-ce"], (EnvironmentVersion(SFTP, ("sftp",), ""),), "2.5.8")],
        [ToolStatus(tools["paplay"]), ToolStatus(tools["pkexec"], "/usr/bin/pkexec")], installed | {"sftp"}))
    try:
        assert "Install paplay to be able to use <a href=" in window.tool_cards["paplay"].advice.text()
        assert "Play connection and transfer sounds." in window.tool_cards["paplay"].advice.text()
        assert window.tool_cards["pkexec"].advice.isHidden()
        assert f"Fix installs pygame-ce in {SFTP}, which PS5 SFTP Manager needs" in \
            window.cards["pygame-ce"].advice.text()
    finally:
        window.close()


def test_needs_update_when_an_app_wants_newer_or_a_release_fixes_a_vulnerability(qapp):
    dependencies, _tools = _catalog()
    link = "/home/test/.local/share/ps5-remoteplay/venv"
    CLB = "/home/test/.local/share/ps5-xbox-remoteplay/venv"
    fixed = Vulnerability("CVE-2026-1", "a hole", "3.4.1")
    unfixed = Vulnerability("CVE-2026-2", "another hole")
    result = CheckResult(
        [DependencyStatus(dependencies["cryptography"],
                          (EnvironmentVersion(link, ("remoteplay",), "41.0.0", ("remoteplay",), (),
                                              ("remoteplay",)),), "46.0.0"),
         DependencyStatus(dependencies["paramiko"], (EnvironmentVersion(SFTP, ("sftp",), "3.4.0", (),
                                                                        (fixed,)),), "3.5.0"),
         DependencyStatus(dependencies["aiortc"], (EnvironmentVersion(CLB, ("clb",), "1.14.0", (),
                                                                       (unfixed,)),), "1.14.0"),
         DependencyStatus(dependencies["PyQt6"], (EnvironmentVersion(SFTP, ("sftp",), "7.0.0",
                                                                     ("sftp",)),), "7.0.0")],
        [], frozenset({"remoteplay", "sftp", "clb"}))
    window = _window(result)
    try:
        crypto, paramiko = window.cards["cryptography"], window.cards["paramiko"]
        assert crypto.status.text() == "Needs update"
        # The catalog's specifier, not a copy of it: Move cap moves the cap.
        wanted = next(s.specifier for s in dependencies["cryptography"].sources if s.owner == "remoteplay")
        assert f"Remote Play needs {wanted}, installed is 41.0.0." in crypto.status.toolTip()
        assert paramiko.status.text() == "Needs update"
        assert "3.4.1 fixes known vulnerabilities in 3.4.0." in paramiko.status.toolTip()
        assert window.cards["aiortc"].status.text() == "Vulnerable"       # no release fixes it yet
        assert window.cards["PyQt6"].status.text() == "Wrong version"          # too new: no update helps
        assert window.box_needs_update.value.text() == "2"
        text = window.result_label.text()
        assert "Needs update:</b> cryptography, paramiko" in text
        assert "wrong version:</b> PyQt6." in text                              # cryptography is under Needs update
    finally:
        window.close()


def test_the_bazzite_card_on_top(qapp):
    """An update waiting for a reboot: the card says so first, in the system section above the packages."""
    running = Deployment("44.20261012.1", 1791962757, booted=True, staged=False)
    waiting = Deployment("44.20261019.0", 1792567557, booted=False, staged=True)
    window = _window(CheckResult(packages=[], tools=[], installed=frozenset()),
                     bazzite=lambda: BazziteState(running, waiting, "ghcr.io/ublue-os/bazzite:stable"))
    assert _wait_for(lambda: "waits for a reboot" in window.bazzite_card.text.text())
    assert window.bazzite_card.status.text() == "Reboot to update"
    assert "Bazzite 44.20261019.0" in window.bazzite_card.text.text()
    window.close()


def test_the_bazzite_card_without_bazzite(qapp):
    window = _window(CheckResult(packages=[], tools=[], installed=frozenset()))
    assert _wait_for(lambda: window.bazzite_card.status.text() == "Not known")
    assert window.bazzite_card.text.text() == "Not read in a test."
    window.close()


def _broken() -> CheckResult:
    dependencies, tools = _catalog()
    return CheckResult(
        [DependencyStatus(dependencies["pygame-ce"], (EnvironmentVersion(SFTP, ("sftp",), ""),))],
        [ToolStatus(tools["cec-ctl"])], frozenset({"sftp", "cec"}))


def test_fix_is_off_until_there_is_something_to_fix(qapp):
    dependencies, _tools = _catalog()
    fine = CheckResult([DependencyStatus(dependencies["PyQt6"], (EnvironmentVersion(SHARED, ("portal",), "6.11.0"),),
                                         latest="6.11.0")], [], frozenset({"portal"}))
    window = _window(fine)
    try:
        assert not window.fix_button.isEnabled() and window.fix_button.toolTip() == "Nothing to fix."
    finally:
        window.close()
    window = _window(_broken())
    try:
        assert window.fix_button.isEnabled() and "pygame-ce into" in window.fix_button.toolTip()
        assert window.plan.steps[0].command[0] == f"{SFTP}/bin/python"
    finally:
        window.close()


def test_fix_asks_with_every_command_and_no_changes_nothing(qapp):
    asked: list[str] = []
    window = _window(_broken(), ask=lambda plan: asked.append(confirm_text(plan)))
    try:
        window.fix()
        assert len(asked) == 1 and "pip install" in asked[0] and "Run them now?" in asked[0]
        assert window.fix_dialog is None and window.fix_button.isEnabled()
    finally:
        window.close()


def test_fix_offered_at_once_with_fix(qapp):
    """--fix: the notification's Fix… button asks as soon as the check is done, once."""
    asked: list[str] = []
    window = _window(_broken(), ask=lambda plan: asked.append(confirm_text(plan)), offer_fix=True)
    try:
        assert len(asked) == 1 and not window.offer_fix
        window.check_updates()
        assert _wait_for(lambda: window.check_button.isEnabled()) and len(asked) == 1
    finally:
        window.close()


def test_the_question_names_a_restart_and_what_fix_leaves(qapp):
    steps = (Step("pip", "a into v", ("v/bin/python", "-m", "pip", "install", "a")),
             Step("rpm-ostree", "setpci into the Bazzite image", ("rpm-ostree", "install", "pciutils"), restart=True))
    text = confirm_text(Plan(steps, ("Steam",)))
    assert "rpm-ostree install pciutils" in text and "systemctl reboot" in text and "never does by itself" in text
    assert "Not by Fix: Steam" in text
    assert "restart" not in confirm_text(Plan(steps[:1])).lower()


def test_the_fix_dialog_runs_the_steps_and_stops_at_a_failure(qapp):
    ok = Step("pip", "first", ("sh", "-c", "echo one"))
    bad = Step("brew", "second", ("sh", "-c", "echo two; exit 3"))
    never = Step("brew", "third", ("sh", "-c", "echo three"))
    dialog = FixDialog(Plan((ok, bad, never)))
    dialog.start()
    assert _wait_for(lambda: dialog.buttons.isEnabled())
    assert dialog.done == [ok] and dialog.failed == bad
    assert "one" in dialog.output and "two" in dialog.output and "three" not in dialog.output
    assert "second failed" in dialog.status.text()
    dialog.close()
    layered = Step("rpm-ostree", "layered", ("sh", "-c", "true"), restart=True)
    dialog = FixDialog(Plan((layered,)))
    dialog.start()
    assert _wait_for(lambda: dialog.buttons.isEnabled())
    assert "Done." in dialog.status.text() and "systemctl reboot" in dialog.status.text()
    dialog.close()


def _sources():
    from nexus_deps.system import Source, Update
    brew = Source("brew", "Homebrew", tuple(Update(f"formula{n}", "1.0", "1.1") for n in range(14)),
                  step=Step("brew", "14 Homebrew update(s)", ("sh", "-c", "true")))
    venv = Source("venv", "Python venv (.venv-linux)", (Update("paramiko", "", "5.1.0"),),
                  (Update("mkdocs", "1.6.1", "2.0.1"),), step=Step("pip", "1 package(s)", ("sh", "-c", "true")),
                  note="The venv was made with Python 3.14 and runs Python 3.15 now.")
    return (Source("flatpak", "Flatpak"), brew, Source("rust", "Rust", error="offline"), venv)


def test_the_machines_updates_have_a_card_each(qapp):
    """Every update system wide is shown (09-11-2026: the hourly notice named updates the window did not)."""
    window = _window(CheckResult([], [], frozenset()), system=_sources())
    try:
        cards = window.system_cards
        assert list(cards) == ["flatpak", "brew", "rust", "venv"] and not window.system_waiting.isVisible()
        assert cards["flatpak"].status.text() == "Up to date" and cards["flatpak"].update_button.isHidden()
        brew = cards["brew"]
        assert brew.status.text() == "14 updates" and not brew.update_button.isHidden()
        assert "formula0 1.0 → 1.1" in brew.text.text() and "And 2 more: formula12, formula13." in brew.text.text()
        assert cards["rust"].status.text() == "Check failed" and cards["rust"].update_button.isHidden()
        venv = cards["venv"]
        assert "paramiko 5.1.0 (missing)" in venv.text.text()
        assert venv.held.text() == "Held back by requirements-dev.txt: mkdocs 1.6.1 → 2.0.1 (major)."
        assert "Python 3.15" in venv.note.text()
        assert window.box_system.value.text() == "15" and "Homebrew (14)" in window.box_system.toolTip()
        # Fix takes the machine's updates too; it is on with nothing else to fix
        assert window.fix_button.isEnabled() and [step.kind for step in window.plan.steps] == ["brew", "pip"]
    finally:
        window.close()


def test_each_card_shows_as_soon_as_its_own_job_is_done(qapp, monkeypatch):
    """A slow source (a cold brew update) holds back only its own card; the cards keep the jobs' order."""
    import threading
    from nexus_deps import main_window
    from nexus_deps.system import Source, Update
    gate = threading.Event()
    brew = Source("brew", "Homebrew", (Update("node", "1", "2"),), step=Step("brew", "1 update", ("sh", "-c", "true")))
    monkeypatch.setattr(main_window, "system_jobs", lambda: [lambda: (gate.wait(5), brew)[1:],
                                                             lambda: (Source("flatpak", "Flatpak"),)])
    window = DependencyWindow(load_catalog(CATALOG), load_tools(CATALOG), load_apps(CATALOG),
                              check=lambda: CheckResult([], [], frozenset()),
                              bazzite=lambda: BazziteState(error="Not read in a test."), ask=lambda plan: None)
    try:
        assert _wait_for(lambda: "flatpak" in window.system_cards)
        assert list(window.system_cards) == ["flatpak"] and not window.system_waiting.isHidden()
        assert window.box_system.value.text() == "…" and not window.check_button.isEnabled()
        gate.set()
        assert _wait_for(lambda: window.check_button.isEnabled())
        assert list(window.system_cards) == ["brew", "flatpak"] and window.system_waiting.isHidden()
        assert window.box_system.value.text() == "1" and [step.kind for step in window.plan.steps] == ["brew"]
    finally:
        gate.set()
        window.close()


def test_fix_checks_again_as_soon_as_its_steps_are_over(qapp):
    """The cards show what an Update did while its dialog is still open; Fix is back once it closes."""
    from nexus_deps.system import Source, Update
    checks: list[int] = []
    brew = Source("brew", "Homebrew", (Update("node", "1", "2"),), step=Step("brew", "1 update", ("sh", "-c", "true")))
    window = _window(CheckResult([], [], frozenset()), system=(brew,), ask=lambda plan: plan,
                     check=lambda: checks.append(1) or CheckResult([], [], frozenset()))
    try:
        assert len(checks) == 1
        window.fix()
        dialog = window.fix_dialog
        assert _wait_for(lambda: len(checks) == 2 and window.check_button.isEnabled(), 5000)
        assert dialog.isVisible() and not window.fix_button.isEnabled()
        dialog.reject()
        assert window.fix_button.isEnabled() and len(checks) == 2
    finally:
        window.close()


def test_a_cards_update_asks_for_its_own_step_alone(qapp):
    asked: list[str] = []
    window = _window(CheckResult([], [], frozenset()), system=_sources(),
                     ask=lambda plan: asked.append(confirm_text(plan)))
    try:
        window.system_cards["brew"].update_button.click()
        assert len(asked) == 1 and "14 Homebrew update(s)" in asked[0] and "1 package(s)" not in asked[0]
        assert window.fix_dialog is None
    finally:
        window.close()


def test_an_emulator_cards_move_pin_asks_for_its_own_step_alone(qapp):
    from nexus_deps.fixes import Step
    from nexus_deps.system import Source, Update
    move = Step("pin", "PS5 Xenia Manager's pin to the newest Xenia build", ("python3", "tools/move_pin.py", "xenia"))
    newer = Source("upstream-xenia", "Xenia", (Update("Xenia on GitHub", "078898c", "60622f4"),), group="emulators",
                   move=move)
    same = Source("upstream-vita3k", "Vita3K", group="emulators")
    asked: list[str] = []
    window = _window(CheckResult([], [], frozenset()), system=(newer, same),
                     ask=lambda plan: asked.append(confirm_text(plan)))
    try:
        card = window.system_cards["upstream-xenia"]
        assert card.status.text() == "By hand" and card.update_button.isHidden() and not card.move_button.isHidden()
        assert card.move_button.toolTip() == "Runs, after asking: python3 tools/move_pin.py xenia"
        assert window.system_cards["upstream-vita3k"].move_button.isHidden()
        assert not window.fix_button.isEnabled()                    # Fix never moves a pin
        card.move_button.click()
        assert len(asked) == 1 and "tools/move_pin.py xenia" in asked[0]
    finally:
        window.close()


def test_fix_offered_for_the_machines_updates_alone(qapp):
    """--fix from a notification about Homebrew alone: the question comes once both checks are done."""
    asked: list[str] = []
    window = _window(CheckResult([], [], frozenset()), system=_sources(), offer_fix=True,
                     ask=lambda plan: asked.append(confirm_text(plan)))
    try:
        assert len(asked) == 1 and "14 Homebrew update(s)" in asked[0]
    finally:
        window.close()


def test_an_image_of_a_new_fedora_release_is_by_hand(qapp):
    """A system-wide change has no Update: the card says why, and its i gives the steps."""
    from nexus_deps.system import Source, Update
    image = Source("image", "Bazzite image", (Update("Bazzite", "44.20261012.1", "45.20261105.0"),),
                   note="Bazzite 45.20261105.0 moves from Fedora 44 to Fedora 45.", about="<ol><li>ujust update</li></ol>")
    window = _window(CheckResult([], [], frozenset()), system=(image,))
    try:
        card = window.system_cards["image"]
        assert card.status.text() == "By hand" and card.update_button.isHidden()
        assert "(major)" in card.text.text() and "Fedora 44 to Fedora 45" in card.note.text()
        assert not card.info.isHidden() and "ujust update" in card.info.text_
        assert not window.fix_button.isEnabled()                    # nothing Fix may run
    finally:
        window.close()


def test_the_firmware_has_a_section_of_its_own(qapp):
    from nexus_deps.system import Source, Update
    ps4 = Source("upstream-ps4", "PS4 system software", (Update("PS4", "14.02", "14.03"),), group="apps",
                 note="New from Sony: PS4 14.03.", about="<p>on the console</p>")
    pads = Source("upstream-dualsense", "DualSense firmware", group="apps", detail="Latest: DualSense Edge 0x0217.",
                  known=(("DualSense Edge (0x0044)", "0x0217"),), about="<p>USB cable</p>")
    portal = Source("upstream-psportal", "PlayStation Portal", group="apps", checked=False, detail="On the device.",
                    about="<p>Settings</p>")
    window = _window(CheckResult([], [], frozenset()), system=(Source("flatpak", "Flatpak"), ps4, pads, portal))
    try:
        assert not window.apps_heading.isHidden()
        assert window.apps_layout.indexOf(window.system_cards["upstream-ps4"]) == 0
        assert window.system_layout.indexOf(window.system_cards["flatpak"]) >= 0
        card = window.system_cards["upstream-ps4"]
        assert card.status.text() == "By hand" and card.update_button.isHidden()
        assert window.system_cards["upstream-dualsense"].status.text() == "Nothing new"
        assert window.system_cards["upstream-psportal"].status.text() == "On the device"
        assert not window.fix_button.isEnabled()                    # nothing here is installed by a click
    finally:
        window.close()


def test_the_emulators_have_a_section_of_their_own(qapp):
    from nexus_deps.system import Source, Update
    xenia = Source("upstream-xenia", "Xenia", (Update("Xenia on GitHub", "54386cb", "b85977e"),), group="emulators",
                   note="A newer build is out.", detail="Tested build: 54386cb.", about="<p>GitHub</p>")
    pcsx2 = Source("upstream-pcsx2", "PCSX2", group="emulators", detail="Latest stable on GitHub: v2.8.2.")
    window = _window(CheckResult([], [], frozenset()), system=(Source("flatpak", "Flatpak"), xenia, pcsx2))
    try:
        assert not window.emulators_heading.isHidden() and window.apps_heading.isHidden()
        assert window.emulators_layout.indexOf(window.system_cards["upstream-xenia"]) == 0
        assert window.system_cards["upstream-xenia"].status.text() == "By hand"
        assert window.system_cards["upstream-pcsx2"].status.text() == "Up to date"
        assert not window.fix_button.isEnabled()                    # nothing here is installed by a click
    finally:
        window.close()


def test_a_cards_links_are_on_the_card_and_open_in_the_browser(qapp):
    """Owner, 28-11-2026: every link clickable, Sony's pages and GitHub on the card itself."""
    from nexus_deps.system import Source
    ps5 = Source("upstream-ps5", "PS5 system software", group="apps", detail="Latest: PS5 26.08.",
                 links=(("Sony's PS5 system software page",
                         "https://www.playstation.com/en-us/support/hardware/ps5/system-software-info/"),))
    plain = Source("upstream-pcsx2", "PCSX2", group="emulators", detail="Latest stable on GitHub: v2.8.2.")
    window = _window(CheckResult([], [], frozenset()), system=(Source("flatpak", "Flatpak"), ps5, plain))
    try:
        card = window.system_cards["upstream-ps5"]
        assert not card.links.isHidden() and card.links.openExternalLinks()
        assert card.links.text() == ("<a href='https://www.playstation.com/en-us/support/hardware/ps5/"
                                     "system-software-info/'>Sony&#x27;s PS5 system software page</a>")
        assert card.links.textInteractionFlags() & Qt.TextInteractionFlag.LinksAccessibleByMouse
        assert card.text.openExternalLinks()
        assert window.system_cards["upstream-pcsx2"].links.isHidden()        # no links, no line
    finally:
        window.close()

def _dnf_plan():
    from nexus_deps.fixes import dnf_step
    return Plan((Step("pip", "a into v", ("v/bin/python", "-m", "pip", "install", "a")),
                 dnf_step("3 system package(s) with dnf", "upgrade", ("mesa-dri-drivers", "linux-ps5", "fio"))))


def test_the_question_has_a_checkbox_per_package(qapp):
    """Only what stays checked is updated (owner, 19-11-2026: "no checkmark, no update/install")."""
    dialog = ConfirmDialog(_dnf_plan())
    try:
        assert [box.text() for box in dialog.boxes[1]] == ["mesa-dri-drivers", "linux-ps5", "fio"]
        assert 0 not in dialog.boxes                                  # pip's step has no packages
        assert dialog.chosen() == dialog.plan                         # all checked: the plan as it was
        dialog.boxes[1][1].setChecked(False)                          # the kernel unchecked
        chosen = dialog.chosen()
        assert chosen.steps[1].command == ("pkexec", "dnf", "upgrade", "-y", "mesa-dri-drivers", "fio")
        assert not chosen.restart and dialog.plan.restart             # no kernel: no restart
        assert dialog.all_boxes[1].checkState() == Qt.CheckState.PartiallyChecked
        dialog._set_all(1)                                            # All: every one checked again
        assert dialog.chosen() == dialog.plan
        dialog._set_all(1)                                            # All again: none
        assert [step.kind for step in dialog.chosen().steps] == ["pip"]
        yes = dialog.buttons.button(QDialogButtonBox.StandardButton.Yes)
        assert yes.isEnabled()                                        # pip is still there to run
    finally:
        dialog.close()
    alone = ConfirmDialog(Plan(_dnf_plan().steps[1:]))
    try:
        alone._set_all(1 - 1)
        assert not alone.buttons.button(QDialogButtonBox.StandardButton.Yes).isEnabled()   # nothing left
    finally:
        alone.close()


def test_the_question_for_dnf_names_pkexec_and_the_kernels_restart(qapp):
    text = confirm_text(_dnf_plan())
    assert "pkexec dnf upgrade -y</code> with the packages checked below" in text
    assert "pkexec asks for your password" in text and "A new kernel, when it is checked, is used after a restart" in text
    assert "rpm-ostree" not in text
    assert "A new kernel" not in confirm_text(Plan((_dnf_plan().steps[1].choose(("fio",)),)))


def test_a_dnf_card_updates_the_checked_packages_alone(qapp):
    from nexus_deps.system import Source, Update
    dnf = Source("dnf", "System packages (dnf)", (Update("fio", "3.40-1", "3.41-1"), Update("linux-ps5", "7.3.1-1",
                 "7.3.3-1")), step=Step("dnf", "2 system package(s) with dnf", ("sh", "-c", "true", "fio", "linux-ps5"),
                                        restart=True, packages=("fio", "linux-ps5")),   # never the real dnf here
                 note="A new kernel (linux-ps5) is used after a restart.")
    asked: list[Plan] = []
    window = _window(CheckResult([], [], frozenset()), system=(dnf,),
                     ask=lambda plan: asked.append(plan) or plan.chosen({0: ("fio",)}))
    try:
        card = window.system_cards["dnf"]
        assert card.status.text() == "2 updates" and "linux-ps5 7.3.1-1 → 7.3.3-1" in card.text.text()
        window.fix_dialog = None
        card.update_button.click()
        assert asked[0].steps[0].packages == ("fio", "linux-ps5")
        assert window.fix_dialog is not None and window.fix_dialog.plan.steps[0].command[-1] == "fio"
        assert _wait_for(lambda: not window.fix_dialog.running, 5000)
    finally:
        if window.fix_dialog is not None:
            window.fix_dialog.reject()
        window.close()


def test_a_package_above_a_cap_offers_move_cap_and_fix_never_moves_it(qapp):
    """Move cap (owner, 04-12-2026): as an emulator card's Move pin, on the card of a package whose latest release
    an app's cap leaves out. It asks for its own step alone."""
    dependencies, _tools = _catalog()
    crypto = dependencies["cryptography"]
    owners = tuple(source.owner for source in crypto.sources)
    envs = tuple(EnvironmentVersion(f"/home/test/{owner}/venv", (owner,), "50.0.2") for owner in owners)
    asked: list[str] = []
    window = _window(CheckResult([DependencyStatus(crypto, envs, "999.0")], [], frozenset(owners)),
                     ask=lambda plan: asked.append(confirm_text(plan)))
    try:
        card = window.cards["cryptography"]
        assert card.status.text() == "Update available" and not card.move_button.isHidden()
        assert card.move_button.text() == "Move cap"
        assert card.move_button.toolTip() == "Runs, after asking: python3 tools/move_requirement.py cryptography"
        assert "Move cap raises the apps' cap in this checkout." in card.status.toolTip()
        assert not window.fix_button.isEnabled()                    # Fix never moves a cap
        card.move_button.click()
        assert len(asked) == 1 and "tools/move_requirement.py cryptography" in asked[0]
    finally:
        window.close()
    window = _window(CheckResult([DependencyStatus(crypto, envs, "50.0.2")], [], frozenset(owners)))
    try:
        assert window.cards["cryptography"].move_button.isHidden()
    finally:
        window.close()
