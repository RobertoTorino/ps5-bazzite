# SPDX-License-Identifier: GPL-3.0-or-later

from __future__ import annotations

import io
import json
import re
import shlex
import tomllib
from pathlib import Path

import pytest

from nexus_deps import CATALOG, LOGO_PATH
from nexus_deps.dependencies import (
    App, Dependency, DependencyCatalogError, DependencyCheckError, DependencySource, DependencyStatus,
    EnvironmentVersion, ExternalTool, ToolSource, ToolStatus, Vulnerability, above_cap, check_dependencies,
    check_tools, environment_versions, find_executable, installed_environments, installed_owners,
    known_vulnerabilities, latest_pypi_version, launcher_python, load_apps, load_catalog, load_tools, satisfies,
    too_old, tool_need,
)

SUITE = Path(__file__).resolve().parents[3]
PREFIX = "nexus_deps.dependencies"
TOOLS = {"pkexec", "udevadm", "systemctl", "firewall-cmd", "notify-send", "paplay", "cec-ctl", "FFmpeg",
         "bluetoothctl", "dbus-python", "PyGObject", "kwriteconfig6",
         # CU Unlock and Cores and Threads, as they came from the twin (owner, 20-11-2026)
         "umr", "memtest_vulkan", "stress-ng", "vkpeak", "vkmark", "glmark2", "lspci", "taskset", "mprime",
         "ras-mc-ctl", "sudo", "journalctl",
         # GPU Manager, as it came from the twin (owner, 24-11-2026), without the BC-250 governor (owner, 14-12-2026:
         # it cannot be installed on the PS5, whose amdgpu has no SMU), and without radeontop, which only its backend runs
         "busctl",
         # The programs the apps, core and the portal run, from their code (owner, 28-11-2026: add them)
         "restorecon", "rpm", "rpm-ostree", "lscpu", "findmnt", "free", "systemd-inhibit", "runuser", "kreadconfig6",
         "sysctl", "systemd-tmpfiles", "nmcli", "tuned-adm", "usermod", "xdg-open", "xdg-email", "xdg-settings",
         "kdeconnect-cli", "flatpak", "pactl", "gdbus", "Terminal", "System Settings", "Screenshot tool", "dig",
         "coredumpctl", "getenforce", "zramctl", "wpctl", "kde-inhibit", "lsblk",
         # Memory Manager's swap layout, as the twin lists them (owner, 12-12-2026)
         "btrfs", "fallocate", "mkswap", "selinuxenabled", "semanage", "chcon",
         # Board Test, the GPU Manager's loads, Remote Play and the emulator managers, as the twin lists them
         "glmark2-wayland", "vkcube", "glxgears", "sensors", "vulkaninfo", "glxinfo", "vainfo", "mangohud",
         "nvme", "smartctl", "fio", "speedtest", "podman", "SDL3", "libva", "Steam", "FUSE 2", "fusermount",
         # Nexus Release Tool records the Portal Tour with it (owner, 13-12-2026: in the catalog, so NRT never fails on it)
         "Nexus TTS's speech engine", "FFmpeg (system)", "GitHub CLI", "git", "uv",
         # Cross-checked with the twin's catalog and the code (owner, 13-12-2026: add what we forgot)
         "cecd", "ujust", "umu-run", "curl", "ps5_control", "xwininfo", "xrandr", "systemd-run", "xdg-user-dir"}
# A tool of the kind this suite's catalog has none of, for the check every catalog may ask for: a flashrom that must
# have the internal programmer.
FLASHROM = ExternalTool("flashrom", ("flashrom",), (ToolSource("board", "Reads the firmware."),),
                        ("~/flashrom/usr/bin/flashrom",), "flashrom-internal")


def NO_CVES(_name, _version, _agent):
    return ()


class Response(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()


def _requirements(path: Path, owner: str) -> set[tuple[str, str, str]]:
    requirements = set()
    for line in path.read_text(encoding="utf-8").splitlines():
        text = line.strip()
        if not text or text.startswith("#"):
            continue
        match = re.fullmatch(r"([A-Za-z0-9_.-]+)(.*)", text)
        assert match, f"unrecognized requirement in {path}: {text}"
        requirements.add((match.group(1), owner, match.group(2)))
    return requirements


def _venv(root: Path, packages: dict[str, str]) -> Path:
    site = root / "lib" / "python3.13" / "site-packages"
    for name, version in packages.items():
        info = site / f"{name.replace('-', '_')}-{version}.dist-info"
        info.mkdir(parents=True)
        (info / "METADATA").write_text(f"Metadata-Version: 2.1\nName: {name}\nVersion: {version}\n",
                                       encoding="utf-8")
    (root / "bin").mkdir(parents=True, exist_ok=True)
    return root


def _launcher(path: Path, venv: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f'#!/usr/bin/env bash\ncd "/app" || exit 1\nexec "{venv}/bin/python" -m app "$@"\n',
                    encoding="utf-8")
    return path


def test_catalog_lists_python_and_external_dependencies():
    dependencies = load_catalog(CATALOG)
    tools = load_tools(CATALOG)

    assert {dependency.name for dependency in dependencies} == {
        "PyQt6", "PyQt6-Charts", "pygame-ce", "aiortc", "cryptography", "paramiko",
    }
    pyqt = next(dependency for dependency in dependencies if dependency.name == "PyQt6")
    assert {source.owner for source in pyqt.sources} >= {"portal", "board"}
    assert "package" not in {source.owner for source in pyqt.sources}   # Nexus Dependencies runs in the checkout's venv
    assert {tool.name for tool in tools} == TOOLS
    assert next(tool for tool in tools if tool.name == "pkexec").executables == ("pkexec",)
    assert all(item.description for item in [*dependencies, *tools])
    assert LOGO_PATH.name == "nexus-deps.webp"
    assert LOGO_PATH.is_file()


def test_app_has_the_standard_layout():
    """A Nexus app in dev/deps, its catalog per suite (owner, 07-11-2026: the suite's Dependency Checker moved here)."""
    app = SUITE / "dev" / "deps"
    assert (app / "nexus_deps" / "__main__.py").is_file() and (app / ".checkout-only").is_file()
    assert CATALOG == app / "nexus_deps" / "catalogs" / "ps5-bazzite.toml"
    assert not (SUITE / "apps" / "package").exists()


def test_catalog_matches_all_runtime_requirement_manifests():
    catalog = load_catalog(CATALOG)
    declared = {
        (dependency.name, source.owner, source.specifier)
        for dependency in catalog
        for source in dependency.sources
    }
    actual = _requirements(SUITE / "portal" / "requirements.txt", "portal")
    core_manifest = SUITE / "core" / "pyproject.toml"
    if core_manifest.is_file():
        core = tomllib.loads(core_manifest.read_text(encoding="utf-8"))
        for requirement in core["project"]["dependencies"]:
            match = re.fullmatch(r"([A-Za-z0-9_.-]+)(.*)", requirement)
            assert match
            actual.add((match.group(1), "core", match.group(2)))
    for app in sorted((SUITE / "apps").iterdir()):
        requirement_file = app / "requirements.txt"
        if requirement_file.is_file():
            actual.update(_requirements(requirement_file, app.name))
    assert declared == actual


def test_catalog_apps_match_the_portal_manifest():
    """Names and launchers come from portal/apps.toml (name, detect), so an installed app is found."""
    manifest = tomllib.loads((SUITE / "portal" / "apps.toml").read_text(encoding="utf-8"))["apps"]
    apps = load_apps(CATALOG)
    for key, entry in manifest.items():
        assert apps[key].name == entry["name"], key
        assert apps[key].launchers == tuple(entry["detect"]), key
    development = {key for key, app in apps.items() if app.checkout}
    assert set(apps) == set(manifest) | {"portal", "core"} | development
    assert "ps5-bazzite-suite" in apps["portal"].launchers[0]


def test_development_apps_are_checkout_folders():
    """A development app in the catalog runs from the checkout: its folder there is a dev app, it has no launcher,
    and its manual page is in the wiki."""
    for key, app in load_apps(CATALOG).items():
        if app.checkout:
            assert (SUITE / app.checkout / ".checkout-only").is_file(), key
            assert not app.launchers, key
            assert (SUITE / "docs" / (app.manual.rstrip("/") + ".md")).is_file(), key


def test_speech_engine_is_where_nexus_tts_sets_it_up():
    """The catalog looks for the engine's Python and the model files where Nexus TTS puts them."""
    engine = (SUITE / "dev" / "text" / "textspeech" / "engine.py").read_text(encoding="utf-8")
    tool = next(tool for tool in load_tools(CATALOG) if tool.name == "Nexus TTS's speech engine")
    root = "~/.local/share/nexus-text-to-speech/"
    assert tool.probe == "all-paths" and tool.locations[0] == root + "venv/bin/python"
    for name in re.findall(r'^(?:MODEL|VOICES) = "([^"]+)"', engine, re.M):
        assert root + "models/" + name in tool.locations
    assert len(tool.locations) == 3


def test_every_tool_names_its_need_and_root():
    tools = {tool.name: tool for tool in load_tools(CATALOG)}
    # SFTP Manager offers the local SSH server only where systemctl and pkexec are there.
    assert tool_need(tools["pkexec"], {"sftp"}) == "optional"
    assert tool_need(tools["systemctl"], {"sftp"}) == "optional"
    assert tool_need(tools["pkexec"], {"webcam"}) == "required"
    assert tool_need(tools["notify-send"], {"controller"}) == "optional"
    assert tool_need(tools["cec-ctl"], {"cec"}) == "required" and tool_need(tools["cec-ctl"], {"fan"}) == ""
    assert tool_need(tools["pkexec"], {"fan"}) == "required"


def test_external_tool_catalog_covers_app_specific_tools():
    tools = {tool.name: tool for tool in load_tools(CATALOG)}
    assert tools["pkexec"].sources[0].owner == "sftp"
    assert "webcam" in {source.owner for source in tools["udevadm"].sources}
    assert "sftp" in {source.owner for source in tools["systemctl"].sources}
    assert {source.owner for source in tools["cec-ctl"].sources} == {"cec", "board"}
    assert tools["cec-ctl"].rpm == "v4l-utils"
    assert TOOLS == set(tools)


def test_catalog_tools_are_used_by_the_apps_that_list_them():
    """Each tool is named in the code of each owner: an app's folder, or core's or the portal's at the root, or a
    development app's in dev/ with the scripts in tools/ it runs."""
    apps = load_apps(CATALOG)
    for tool in load_tools(CATALOG):
        for source in tool.sources:
            words = tool.executables or (tool.name,)
            checkout = apps[source.owner].checkout
            folder = (SUITE / checkout if checkout else SUITE / source.owner if source.owner in ("core", "portal")
                      else SUITE / "apps" / source.owner)
            assert folder.is_dir(), f"{tool.name} names {source.owner}, which has no folder"
            files = [p for p in folder.rglob("*")
                     if p.is_file() and p.suffix in ("", ".py", ".sh") and "tests" not in p.parts]
            if checkout:                                    # and the scripts in tools/ that a development app runs
                named = {name for p in files for name in re.findall(r"tools/[\w.-]+\.(?:sh|py)\b", p.read_text(
                    encoding="utf-8", errors="replace"))}
                files += [SUITE / name for name in sorted(named) if (SUITE / name).is_file()]
            texts = [p.read_text(encoding="utf-8", errors="replace") for p in files]
            assert any(re.search(rf"\b{re.escape(word)}\b", text) for text in texts for word in words), \
                f"{tool.name} is not used by {source.owner}"


def test_unknown_owner_and_need_are_catalog_errors(tmp_path):
    catalog = tmp_path / "dependencies.toml"
    catalog.write_text('[app.a]\nname = "A"\n\n[[tool]]\nname = "t"\ndescription = "d"\nexecutables = ["t"]\n\n'
                       '[[tool.source]]\nowner = "b"\nusage = "u"\n', encoding="utf-8")
    with pytest.raises(DependencyCatalogError, match="no \\[app.b\\]"):
        load_tools(catalog)
    catalog.write_text(catalog.read_text().replace('owner = "b"', 'owner = "a"\nneed = "maybe"'))
    with pytest.raises(DependencyCatalogError, match="need must be"):
        load_tools(catalog)


def test_launcher_python_reads_the_exec_line(tmp_path):
    venv = tmp_path / "venv"
    assert launcher_python(_launcher(tmp_path / "bin" / "app", venv)) == venv / "bin" / "python"
    helixsr = tmp_path / "helixsr"
    helixsr.write_text('cd "/x" && exec "/home/u/.local/share/h/venv/bin/python" -m h "$@"\n')
    assert launcher_python(helixsr) == Path("/home/u/.local/share/h/venv/bin/python")
    caller_folder = tmp_path / "shadps4"                      # runs in the caller's folder (the PS5 shadPS4 Manager)
    caller_folder.write_text("exec \"/home/u/.local/share/p/venv/bin/python\" -c 'import runpy, sys; "
                             "sys.path[0] = sys.argv.pop(1); runpy.run_module(sys.argv.pop(1), run_name=\"__main__\", "
                             "alter_sys=True)' \"/home/u/.local/share/p/app\" p \"$@\"\n")
    assert launcher_python(caller_folder) == Path("/home/u/.local/share/p/venv/bin/python")
    script = tmp_path / "script"
    script.write_text('exec "/checkout/dev/nrt/run.sh" "$@"\n')
    assert launcher_python(script) is None
    assert launcher_python(tmp_path / "missing") is None


def test_installed_environments_follow_each_launcher(tmp_path):
    shared = tmp_path / "suite" / "venv"
    own = tmp_path / "demo" / "venv"
    _launcher(tmp_path / "bin" / "test", shared)
    _launcher(tmp_path / "bin" / "demo", own)
    _launcher(tmp_path / "bin" / "bisect", tmp_path / "bisect" / "venv")
    _launcher(tmp_path / "bin" / "unlock", tmp_path / "unlock" / "venv")
    apps = {
        "check": App("check", "Test", (str(tmp_path / "bin" / "test"),)),
        "sftp": App("sftp", "Demo", (str(tmp_path / "bin" / "demo"),)),
        "compute": App("compute", "CU", (str(tmp_path / "bin" / "bisect"), str(tmp_path / "bin" / "unlock"))),
        "gpu": App("gpu", "Governor", (str(tmp_path / "bin" / "gpu"),)),
        "core": App("core", "Shared core"),
    }
    environments = installed_environments(apps)
    assert environments == {
        "check": (shared,),
        "sftp": (own,),
        "compute": (tmp_path / "bisect" / "venv", tmp_path / "unlock" / "venv"),
    }


def test_core_is_installed_with_any_app():
    """core has no launcher: the tools it runs are needed while any app is installed, and not without one."""
    apps = {"core": App("core", "Shared core"), "fan": App("fan", "Fan", ("~/.local/bin/fan",))}
    assert installed_owners(apps, {}) == frozenset()
    assert installed_owners(apps, {"fan": ()}) == {"fan", "core"}
    assert installed_owners({"fan": apps["fan"]}, {"fan": ()}) == {"fan"}


def test_development_app_is_installed_while_its_folder_is_in_the_checkout(tmp_path):
    apps = {"nrt": App("nrt", "Nexus Release Tool", checkout="dev/nrt")}
    assert installed_owners(apps, {}, tmp_path) == frozenset()
    (tmp_path / "dev" / "nrt").mkdir(parents=True)
    assert installed_owners(apps, {}, tmp_path) == {"nrt"}
    assert installed_owners(apps, {}) == frozenset()                     # no checkout given


def test_all_paths_probe_finds_a_tool_only_when_every_location_is_there(tmp_path):
    files = [tmp_path / "venv" / "python", tmp_path / "models" / "model.onnx"]
    tool = ExternalTool("engine", (), (ToolSource("nrt", "Speaks."),), tuple(map(str, files)), "all-paths")
    files[0].parent.mkdir()
    files[0].write_text("")
    assert check_tools([tool]) == [ToolStatus(tool)]
    files[1].parent.mkdir()
    files[1].write_text("")
    assert check_tools([tool]) == [ToolStatus(tool, str(files[0]))]

def test_environment_versions_read_site_packages(tmp_path):
    venv = _venv(tmp_path / "venv", {"PyQt6": "6.11.0", "paramiko": "5.1.0"})
    assert environment_versions(venv) == {"pyqt6": "6.11.0", "paramiko": "5.1.0"}
    assert environment_versions(tmp_path / "nothing") == {}


def test_environment_versions_read_lib64_too(tmp_path):
    """Fedora's Python 3.15 keeps lib64/ apart from lib/: a compiled package (PyQt6) is in lib64/, pip in lib/."""
    venv = _venv(tmp_path / "venv", {"pip": "26.3"})
    dist = venv / "lib64" / "python3.15" / "site-packages" / "pyqt6-6.11.0.dist-info"
    dist.mkdir(parents=True)
    (dist / "METADATA").write_text("Metadata-Version: 2.1\nName: PyQt6\nVersion: 6.11.0\n", encoding="utf-8")
    assert environment_versions(venv) == {"pip": "26.3", "pyqt6": "6.11.0"}


def test_packages_are_checked_in_each_app_environment(tmp_path):
    """A package of an app with its own venv is found there, not reported missing from the shared one."""
    dependencies = {dependency.name: dependency for dependency in load_catalog(CATALOG)}
    shared = _venv(tmp_path / "shared", {"PyQt6": "6.11.0", "PyQt6-Charts": "6.11.0"})
    demo = _venv(tmp_path / "demo", {"PyQt6": "6.11.0", "paramiko": "5.1.0"})
    environments = {"portal": (shared,), "board": (shared,), "sftp": (demo,)}

    results = {result.dependency.name: result for result in check_dependencies(
        list(dependencies.values()), "test-agent", environments, get_latest=lambda name, _agent: {
            "PyQt6": "6.12.0", "PyQt6-Charts": "6.11.0", "pygame-ce": "2.5.8", "paramiko": "5.1.0",
            "cryptography": "46.0.0", "aiortc": "1.15.0"}[name],
        get_vulnerabilities=NO_CVES)}

    pyqt = results["PyQt6"]
    assert [(Path(env.environment), env.owners, env.version) for env in pyqt.environments] == [
        (shared, ("portal", "board"), "6.11.0"), (demo, ("sftp",), "6.11.0")]
    assert pyqt.update_available and not pyqt.missing
    assert results["PyQt6-Charts"].needed and not results["PyQt6-Charts"].update_available
    assert results["paramiko"].environments[0].version == "5.1.0" and not results["paramiko"].missing
    assert [env.owners for env in results["pygame-ce"].missing] == [("portal",)]


def test_packages_of_apps_that_are_not_installed_are_not_needed():
    dependency = next(dependency for dependency in load_catalog(CATALOG) if dependency.name == "paramiko")
    result = check_dependencies([dependency], "agent", {"board": (Path("/x"),)},
                                get_versions=lambda _venv: {}, get_latest=lambda *_args: "5.1.0",
                                get_vulnerabilities=NO_CVES)[0]
    assert not result.needed and not result.missing and not result.update_available


def test_package_version_that_misses_the_requirement_is_reported(tmp_path):
    """Two apps in one venv that ask differently (this suite's apps all ask the same of a package)."""
    dependency = Dependency("PyQt6", (DependencySource("fan", ">=6.11,<7"), DependencySource("cec", ">=6.5,<7")))
    old = _venv(tmp_path / "old", {"PyQt6": "6.9.1"})
    result = check_dependencies([dependency], "agent", {"cec": (old,), "fan": (old,)},
                                get_latest=lambda *_args: "6.11.0", get_vulnerabilities=NO_CVES)[0]
    assert result.unmet == (EnvironmentVersion(str(old), ("fan", "cec"), "6.9.1", ("fan",), (),
                                               ("fan",)),)                    # older than wanted: outdated
    assert result.needs_update == result.unmet


def test_package_checks_preserve_independent_results(tmp_path):
    dependencies = load_catalog(CATALOG)
    venv = _venv(tmp_path / "venv", {"PyQt6": "1.0.0"})

    def latest(name, _user_agent):
        if name == "PyQt6":
            return "9.9.9"
        raise DependencyCheckError("offline")

    results = check_dependencies(dependencies, "test-agent", {"portal": (venv,)}, get_latest=latest,
                                 get_vulnerabilities=NO_CVES)

    assert len(results) == len(dependencies)
    assert results[0].update_available
    assert isinstance(results[0], DependencyStatus)
    assert all(result.error == "offline" for result in results[1:])


@pytest.mark.parametrize(("version", "specifier", "expected"), [
    ("6.11.0", ">=6.11,<7", True), ("6.10.2", ">=6.11,<7", False), ("7.0", ">=6.11,<7", False),
    ("6.5", ">=6.5,<7", True), ("1.8.0", "~=1.8", True), ("2.0", "~=1.8", False), ("0.2.3", "==0.2.3", True),
    ("0.2.4", "!=0.2.4", False), ("6.11.0", ">=6.*", True), ("", ">=1", True),
])
def test_satisfies(version, specifier, expected):
    assert satisfies(version, specifier) is expected


def test_tool_check_reports_path(monkeypatch):
    tool = next(tool for tool in load_tools(CATALOG) if tool.name == "pkexec")
    monkeypatch.setattr(f"{PREFIX}.shutil.which", lambda _name, path=None: "/usr/bin/pkexec")

    results = check_tools([tool])

    assert results == [ToolStatus(tool, "/usr/bin/pkexec")]


def test_tools_are_found_in_the_apps_extra_folders(tmp_path, monkeypatch):
    """A launch from the menu may lack ~/.local/bin on PATH; the apps look there anyway."""
    home = tmp_path / "home"
    speedtest = home / ".local" / "bin" / "speedtest"
    speedtest.parent.mkdir(parents=True)
    speedtest.write_text("#!/bin/sh\n", encoding="utf-8")
    speedtest.chmod(0o755)
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("PATH", str(tmp_path / "empty"))
    assert find_executable("speedtest") == str(speedtest)
    tool = next(tool for tool in load_tools(CATALOG) if tool.name == "speedtest")
    assert check_tools([tool])[0].path == str(speedtest)


def test_mprime_is_found_where_its_download_is_unpacked(tmp_path, monkeypatch):
    """mprime is a tarball from mersenne.org, unpacked into ~/mprime and on no PATH: found where the core test's script looks."""
    mprime = next(tool for tool in load_tools(CATALOG) if tool.name == "mprime")
    script = (SUITE / "apps" / "cores" / "ps5-cores.sh").read_text(encoding="utf-8")
    looked = re.search(r"for p in (.+?); do\n\s+\[\[ -x \$p \]\] && { MPRIME_BIN=\$p", script).group(1)
    assert mprime.locations == tuple(shlex.split(looked.replace("$HOME", "~")))
    home = tmp_path / "home"
    binary = home / "mprime" / "mprime"
    binary.parent.mkdir(parents=True)
    binary.write_text("#!/bin/sh\n", encoding="utf-8")
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("PATH", str(tmp_path / "empty"))
    assert check_tools([mprime])[0].path == ""           # the unpacked file is not executable: not found
    binary.chmod(0o755)
    assert check_tools([mprime])[0].path == str(binary)


def test_either_speed_test_will_do(tmp_path, monkeypatch):
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    (bin_dir / "speedtest-cli").write_text("#!/bin/sh\n", encoding="utf-8")
    (bin_dir / "speedtest-cli").chmod(0o755)
    monkeypatch.setenv("PATH", str(bin_dir))
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    tool = next(tool for tool in load_tools(CATALOG) if tool.name == "speedtest")
    assert check_tools([tool])[0].path == str(bin_dir / "speedtest-cli")


@pytest.mark.parametrize(
    ("programmer", "expected_note"),
    [("internal", ""), ("linux_spi", "No internal programmer found.")],
)
def test_flashrom_check_requires_internal_programmer(tmp_path, monkeypatch, programmer, expected_note):
    flashrom = tmp_path / "home" / "flashrom" / "usr" / "bin" / "flashrom"
    flashrom.parent.mkdir(parents=True)
    flashrom.write_text("#!/bin/sh\n", encoding="utf-8")
    flashrom.chmod(0o755)
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    monkeypatch.setattr(f"{PREFIX}.shutil.which", lambda _name, path=None: None)

    class Result:
        stdout = f"Programmers available: {programmer}"
        stderr = ""

    monkeypatch.setattr(f"{PREFIX}.subprocess.run", lambda *args, **kwargs: Result())
    status = check_tools([FLASHROM])[0]

    assert status.path == str(flashrom)
    assert status.note == expected_note


def test_latest_pypi_version_uses_project_json(monkeypatch):
    requests = []

    def open_url(request, timeout):
        requests.append((request, timeout))
        return Response(json.dumps({"info": {"version": "6.12.0"}}).encode())

    monkeypatch.setattr(f"{PREFIX}.urllib.request.urlopen", open_url)
    assert latest_pypi_version("PyQt6-Charts", "nexus-test") == "6.12.0"
    request, timeout = requests[0]
    assert request.full_url == "https://pypi.org/pypi/PyQt6-Charts/json"
    assert request.get_header("User-agent") == "nexus-test"
    assert timeout == 15


def test_bad_pypi_response_is_an_explicit_check_error(monkeypatch):
    monkeypatch.setattr(
        f"{PREFIX}.urllib.request.urlopen",
        lambda *_args, **_kwargs: Response(b'{"info": {}}'),
    )
    with pytest.raises(DependencyCheckError, match="latest version"):
        latest_pypi_version("PyQt6", "test-agent")


def _osv(vulns, token=""):
    data = {"vulns": vulns}
    if token:
        data["next_page_token"] = token
    return Response(json.dumps(data).encode())


def test_known_vulnerabilities_merge_aliases_and_link_the_cve(monkeypatch):
    """OSV.dev has a GHSA and a PYSEC entry for one CVE: shown once, under the CVE ID, linked to Snyk."""
    pages = [
        _osv([{"id": "GHSA-j8r2-6x86-q33q", "aliases": ["CVE-2023-32681", "PYSEC-2023-74"],
               "summary": "Unintended leak of Proxy-Authorization header",
               "affected": [{"ranges": [{"type": "ECOSYSTEM", "events": [{"introduced": "2.3.0"},
                                                                          {"fixed": "2.31.0"}]}]}]}], token="next"),
        _osv([{"id": "PYSEC-2023-74", "aliases": ["CVE-2023-32681", "GHSA-j8r2-6x86-q33q"],
               "affected": [{"ranges": [{"type": "GIT", "events": [{"fixed": "74ea7cf"}]}]}]},
              {"id": "GHSA-aaaa-bbbb-cccc", "aliases": ["PYSEC-2024-1"], "summary": "No CVE yet"}]),
    ]
    bodies = []

    def open_url(request, timeout):
        bodies.append(json.loads(request.data))
        assert request.full_url == "https://api.osv.dev/v1/query" and timeout == 15
        return pages.pop(0)

    monkeypatch.setattr(f"{PREFIX}.urllib.request.urlopen", open_url)
    found = known_vulnerabilities("requests", "2.25.0", "agent")
    assert found == (
        Vulnerability("CVE-2023-32681", "Unintended leak of Proxy-Authorization header", "2.31.0",
                      "https://security.snyk.io/vuln/?search=CVE-2023-32681"),
        Vulnerability("GHSA-aaaa-bbbb-cccc", "No CVE yet", "", "https://osv.dev/vulnerability/GHSA-aaaa-bbbb-cccc"),
    )
    assert bodies[0] == {"package": {"name": "requests", "ecosystem": "PyPI"}, "version": "2.25.0"}
    assert bodies[1]["page_token"] == "next"


def test_no_known_vulnerabilities(monkeypatch):
    monkeypatch.setattr(f"{PREFIX}.urllib.request.urlopen", lambda *_args, **_kwargs: Response(b"{}"))
    assert known_vulnerabilities("PyQt6", "6.11.0", "agent") == ()


def test_vulnerabilities_are_checked_once_per_installed_version(tmp_path):
    dependency = next(dependency for dependency in load_catalog(CATALOG) if dependency.name == "PyQt6")
    shared = _venv(tmp_path / "shared", {"PyQt6": "6.10.0"})
    own = _venv(tmp_path / "own", {"PyQt6": "6.10.0"})
    asked = []
    cve = Vulnerability("CVE-2099-1", "x", "6.11.0", "u")

    def vulns(name, version, _agent):
        asked.append((name, version))
        return (cve,)

    result = check_dependencies([dependency], "agent", {"portal": (shared,), "sftp": (own,)},
                                get_latest=lambda *_args: "6.11.0", get_vulnerabilities=vulns)[0]
    assert result.vulnerabilities == (("6.10.0", cve),)
    assert result.cve_checked
    assert asked == [("PyQt6", "6.10.0")]


def test_a_failed_vulnerability_check_is_not_reported_as_clean(tmp_path):
    dependency = next(dependency for dependency in load_catalog(CATALOG) if dependency.name == "PyQt6")
    venv = _venv(tmp_path / "venv", {"PyQt6": "6.11.0"})

    def offline(*_args):
        raise DependencyCheckError("offline")

    result = check_dependencies([dependency], "agent", {"portal": (venv,)}, get_latest=lambda *_args: "6.11.0",
                                get_vulnerabilities=offline)[0]
    assert result.cve_error == "offline" and not result.cve_checked and not result.vulnerabilities


@pytest.mark.parametrize(("stdout", "returncode", "stderr", "version", "note"), [
    ("/venv/core.so\n7.1.2\n", 0, "", "7.1.2", ""),
    ("/venv/core.so\n\n", 0, "", "", "The native core was built without the video decoder."),
    ("", 1, "ImportError: libva.so.2: cannot open shared object file", "",
     "The native core does not load: ImportError: libva.so.2: cannot open shared object file"),
])
def test_ffmpeg_is_asked_of_remote_plays_native_core(tmp_path, monkeypatch, stdout, returncode, stderr, version,
                                                     note):
    python = tmp_path / "home" / ".local" / "share" / "ps5-remoteplay" / "venv" / "bin" / "python"
    python.parent.mkdir(parents=True)
    python.write_text("#!/bin/sh\n", encoding="utf-8")
    python.chmod(0o755)
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    calls = []

    class Result:
        pass

    def run(command, **kwargs):
        calls.append(command)
        result = Result()
        result.stdout, result.returncode, result.stderr = stdout, returncode, stderr
        return result

    monkeypatch.setattr(f"{PREFIX}.subprocess.run", run)
    tool = next(tool for tool in load_tools(CATALOG) if tool.name == "FFmpeg")
    status = check_tools([tool])[0]
    assert calls[0][:3] == [str(python), "-I", "-c"] and "ps5_remoteplay_core" in calls[0][3]
    assert (status.version, status.note) == (version, note)
    assert status.path == ("/venv/core.so" if stdout else str(python))


def test_ffmpeg_not_found_without_the_app_or_its_core(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    tool = next(tool for tool in load_tools(CATALOG) if tool.name == "FFmpeg")
    assert check_tools([tool])[0] == ToolStatus(tool)                       # the app is not installed
    python = tmp_path / "home" / ".local" / "share" / "ps5-remoteplay" / "venv" / "bin" / "python"
    python.parent.mkdir(parents=True)
    python.write_text("#!/bin/sh\n", encoding="utf-8")
    python.chmod(0o755)

    class Result:
        stdout, returncode, stderr = "", 1, "ModuleNotFoundError: No module named 'nexus_core'"

    monkeypatch.setattr(f"{PREFIX}.subprocess.run", lambda *args, **kwargs: Result())
    assert check_tools([tool])[0] == ToolStatus(tool)                       # installed without its native core


def test_remote_play_lists_the_ffmpeg_in_its_native_core():
    """Its python is where the installer puts the app's venv, and the probe asks the core the app imports."""
    ffmpeg = next(tool for tool in load_tools(CATALOG) if tool.name == "FFmpeg")
    assert tool_need(ffmpeg, {"remoteplay"}) == "required" and tool_need(ffmpeg, {"clb"}) == ""
    assert ffmpeg.probe == "console-link-ffmpeg" and not ffmpeg.executables
    installer = (SUITE / "apps" / "remoteplay" / "install.sh").read_text(encoding="utf-8")
    assert 'APP_ID="ps5-remoteplay"' in installer and 'VENV="$DATA_DIR/$APP_ID/venv"' in installer
    assert ffmpeg.locations == ("~/.local/share/ps5-remoteplay/venv/bin/python",)
    assert 'name = "ps5_remoteplay_core"' in (SUITE / "apps/remoteplay/native/Cargo.toml").read_text(encoding="utf-8")


@pytest.mark.parametrize(("version", "specifier", "expected"), [
    ("41.0.0", ">=42,<51", True), ("51.0.0", ">=42,<51", False), ("46.0.0", ">=42,<51", False),
    ("1.2", "~=1.3", True), ("1.3", ">1.3", True), ("1.4", "==1.5", True), ("1.6", "==1.5", False),
    ("", ">=1", False),
])
def test_too_old_only_when_a_newer_version_would_do(version, specifier, expected):
    assert too_old(version, specifier) is expected


def test_environment_needs_update():
    fixed = Vulnerability("CVE-1", fixed="3.4.1")
    assert EnvironmentVersion("v", ("a",), "3.4.0", (), (fixed,)).needs_update
    assert not EnvironmentVersion("v", ("a",), "3.4.1", (), (fixed,)).needs_update    # the fix is installed
    assert not EnvironmentVersion("v", ("a",), "3.4.0", (), (Vulnerability("CVE-2"),)).needs_update
    assert EnvironmentVersion("v", ("a",), "1.0", ("a",), (), ("a",)).needs_update
    assert not EnvironmentVersion("v", ("a",), "", ("a",), (), ("a",)).needs_update   # missing, not outdated


@pytest.mark.parametrize(("version", "specifier", "expected"), [
    ("51.0.1", ">=42,<51", True), ("51", ">=42,<51", True), ("50.0.2", ">=42,<51", False),
    ("41.0.0", ">=42,<51", False), ("6.12.0", "<=6.12", False), ("6.12.1", "<=6.12", True), ("99", ">=1", False),
    ("", "<51", False),
])
def test_above_cap_only_when_the_upper_bound_leaves_it_out(version, specifier, expected):
    assert above_cap(version, specifier) is expected


def test_capped_names_the_apps_whose_cap_leaves_the_latest_out():
    crypto = Dependency("cryptography", (DependencySource("clb", ">=44,<51"), DependencySource("remoteplay", ">=42,<52"),
                                         DependencySource("shadps4", ">=42")))
    assert DependencyStatus(crypto, (), "51.0.1").capped == ("clb",)
    assert DependencyStatus(crypto, (), "52.0").capped == ("clb", "remoteplay")
    assert DependencyStatus(crypto, (), "50.0.2").capped == DependencyStatus(crypto, (), "").capped == ()
