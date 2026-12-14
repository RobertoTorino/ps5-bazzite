# SPDX-License-Identifier: GPL-3.0-or-later
"""The other releases the suite's apps pin, and whether their upstream moved (owner, 06-12-2026: "move the missing
upstreams into Nexus Dependencies first, then drop the tool"). The emulators' builds and Sony's firmware are upstreams.py's, the Python
packages dependencies.py's.

Each pin is read from the app's own file in the checkout, without importing the app, and asked at its upstream:

* HelixSR, for the Upscaler (KNOWN_VERSION, FALLBACK_VERSION, SUPPORTED_MAJOR in apps/upscaler/upscaler/acquire.py):
  a stable release newer than the known one, a later major than the app offers, and the fallback its developer names
  in the latest release's notes ("If 1.9.0 does not work for you, use HelixSR 1.8.1"), which must still have its zip;
* FFmpeg and libva, for PS Remote Play (FFMPEG_VERSION, LIBVA_VERSION in apps/remoteplay/native/ffmpeg/build.sh): a
  newer FFmpeg on the pinned branch (its fixes), a newer branch (a bigger move), a newer libva;
* the webcam's firmware (PINNED in apps/webcam/webcam/firmware.py): each file must still be the pinned one at its
  commit (SHA-256), and the same on the repository's default branch;
* Ookla's speedtest CLI, for Board Test's development tool (SPEEDTEST_VERSION in
  apps/board/development/tools/install-requirements.sh): Ookla's Homebrew formula names the current one;
* the files three emulator managers download (TAG or the build, ASSET and SHA256 in the emulator.py of KytyPS5,
  Vita3K and Xenia): the pinned release must still have the file, published with the pinned SHA-256 (or without one,
  which older uploads lack: the app checks the download itself). And shadPS4's newest nightly, which its Install
  takes: it must have the Linux SDL zip with a SHA-256, or Install fails.

A card each, under Pinned releases (the webcam's firmware under Firmware, the emulators' files under Emulators).
Every card is "by hand": a new pin comes with a release of the app, after a try on a board, and nothing is installed
or changed from here. The card's row says what moved, its "i" what to do and where the pin is written. An app that
is not in the checkout has no card."""

from __future__ import annotations

import ast
import hashlib
import re
import urllib.error
import urllib.request
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from html import escape
from pathlib import Path

from . import CHECKOUT
from . import upstreams
from .fixes import Step
from .system import Source, Update

API = "https://api.github.com/repos/{repo}"
HELIXSR_REPO = "lonewolf0622/HelixSR"
# How the release notes name the fallback: "use [HelixSR 1.8.1](...)", earlier "use HelixSR 1.4.3".
FALLBACK_RE = re.compile(r"use \[?HelixSR v?(\d+\.\d+\.\d+)")
FFMPEG_REPO = "FFmpeg/FFmpeg"                 # its GitHub mirror: a release is tagged n<version> there too
FFMPEG_TAG = re.compile(r"refs/tags/n(\d+(?:\.\d+)+)")
LIBVA_REPO = "intel/libva"
FIRMWARE_RAW = re.compile(r"https://raw\.githubusercontent\.com/([^/]+/[^/]+)/([0-9a-f]{40})/(.+)")
SHAD_ASSET = re.compile(r"shadps4-linux-sdl-(.+)\.zip")
# The managers whose pinned file is asked: the constants of emulator.py that name the repository and the release's tag.
FILES = {"kytyps5": ("REPO", "TAG"), "vita3k": ("BUILDS", "VERSION"), "xenia": ("REPO", "BUILD")}
SPEEDTEST_FORMULA = "https://raw.githubusercontent.com/teamookla/homebrew-speedtest/master/speedtest.rb"
TIMEOUT = 30
MOVED = "{name} moved. The i beside the name says what to do."

Fetch = upstreams.Fetch                  # a GitHub API URL -> its decoded JSON
Get = upstreams.Get                      # any other URL -> its body


def _get(url: str) -> bytes:
    """A file as it is: a firmware file is compared by its SHA-256, so it is read whole."""
    request = urllib.request.Request(url, headers={"User-Agent": upstreams.USER_AGENT})
    with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
        return response.read()


def _gone(error: OSError) -> bool:
    return isinstance(error, urllib.error.HTTPError) and error.code == 404


def _version(tag: str) -> tuple[int, ...]:
    parts = tag.lstrip("v.").split("-")[0].split(".")
    return tuple(int(p) for p in parts if p.isdigit())


@dataclass
class Report:
    """What one check found: the rows that moved (the card), what to do for each (the card's "i") and what is fine."""
    pinned: str
    held: str = "Pinned"                        # HelixSR: "Known", the newest release the app was checked against
    newest: str = "Latest stable"               # what *latest* is: "Newest release", "Default branch"
    latest: str = ""
    rows: list[Update] = field(default_factory=list)
    drift: list[str] = field(default_factory=list)
    fine: list[str] = field(default_factory=list)
    links: list[tuple[str, str]] = field(default_factory=list)
    move: str = ""                              # what Move pin would write, "FFmpeg 7.1.6"; "" without one

    def moved(self, name: str, was: str, now: str, line: str, link: tuple[str, str] | None = None) -> None:
        self.rows.append(Update(name, was, now))
        self.drift.append(line)
        if link and link[1]:
            self.links.append(link)


# --- Reading the pins from the apps' files ------------------------------------------------------------------------

def _string_constants(path: Path, kinds: type | tuple[type, ...] = str) -> dict:
    """A module's top-level string constants (or of *kinds*), without importing it (the apps import PyQt6 and core)."""
    values = {}
    for node in ast.parse(path.read_text(encoding="utf-8")).body:
        if (isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name)
                and isinstance(node.value, ast.Constant) and isinstance(node.value.value, kinds)):
            values[node.targets[0].id] = node.value.value
    return values


def shell_value(path: Path, name: str) -> str:
    """A shell script's NAME=value, or the default of NAME="${NAME:-value}"."""
    text = path.read_text(encoding="utf-8")
    found = re.search(rf'^{name}="?(?:\$\{{{name}:-)?([^"\s}}]+)', text, re.MULTILINE)
    if not found:
        raise ValueError(f"{path.name} sets no {name}")
    return found.group(1)


@dataclass
class HelixPin:
    """What the Upscaler knows of HelixSR: the constants of acquire.py."""
    KNOWN_VERSION: str
    FALLBACK_VERSION: str
    SUPPORTED_MAJOR: int


def load_helixsr_pin(path: Path) -> HelixPin:
    values = _string_constants(path, (str, int))
    return HelixPin(values["KNOWN_VERSION"], values["FALLBACK_VERSION"], values["SUPPORTED_MAJOR"])


@dataclass
class Firmware:
    """One firmware file the webcam app downloads, pinned at a commit of a GitHub repository (firmware.PINNED)."""
    model: str
    repo: str
    commit: str
    path: str
    sha256: str


def load_firmware(path: Path) -> list[Firmware]:
    """firmware.py's PINNED, read without importing the app: each Pinned(url=..., sha256=...)."""
    found = []
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if not (isinstance(node, ast.Dict) and all(isinstance(v, ast.Call) for v in node.values)):
            continue
        for key, call in zip(node.keys, node.values):
            values = {k.arg: k.value.value for k in call.keywords if isinstance(k.value, ast.Constant)}
            where = FIRMWARE_RAW.fullmatch(str(values.get("url", "")))
            if isinstance(key, ast.Constant) and where and "sha256" in values:
                found.append(Firmware(str(key.value), where.group(1), where.group(2), where.group(3),
                                      str(values["sha256"])))
    if not found:
        raise ValueError(f"{path.name} pins no firmware")
    return found


# --- The checks ---------------------------------------------------------------------------------------------------

def check_helixsr(pin: HelixPin, fetch: Fetch = upstreams._fetch) -> Report:
    report = Report(f"v{pin.KNOWN_VERSION}", held="Known")
    api = API.format(repo=HELIXSR_REPO)

    latest = fetch(f"{api}/releases/latest")
    report.latest = str(latest.get("tag_name", ""))
    version, day = report.latest.lstrip("v"), str(latest.get("published_at", ""))[:10]
    page = ("The latest release", str(latest.get("html_url") or ""))
    if _version(report.latest)[:1] > (pin.SUPPORTED_MAJOR,):
        report.moved("HelixSR", report.pinned, report.latest,
                     f"{report.latest} is out ({day}), a new major version: the app stays on {pin.SUPPORTED_MAJOR}.x "
                     f"(SUPPORTED_MAJOR) and does not offer it. Look at what changed (setup options, the files in "
                     f"the zip, helixsr.ini), move the app to it and try it on the board.", page)
    elif _version(report.latest) > _version(pin.KNOWN_VERSION):
        zips = [str(a.get("name")) for a in latest.get("assets", []) if str(a.get("name", "")).endswith(".zip")]
        zip_line = (f"its HelixSR-{version}.zip is there" if f"HelixSR-{version}.zip" in zips
                    else f"it has no HelixSR-{version}.zip (zips: {', '.join(zips) or 'none'}): the app needs one")
        report.moved("HelixSR", report.pinned, report.latest,
                     f"{report.latest} is out ({day}): the app already offers it; {zip_line}. Look at what changed "
                     f"(setup options, the files in the zip, helixsr.ini), try it on the board, then set "
                     f"KNOWN_VERSION to {version}.", page)
    else:
        report.fine.append(f"no stable release newer than {pin.KNOWN_VERSION}")

    named = FALLBACK_RE.search(str(latest.get("body") or ""))
    if named is None:
        report.fine.append(f"{report.latest}'s notes name no fallback")
    elif named.group(1) != pin.FALLBACK_VERSION:
        report.moved("The fallback the notes name", pin.FALLBACK_VERSION, named.group(1),
                     f"{report.latest}'s notes name HelixSR {named.group(1)} as the fallback, the app offers "
                     f"{pin.FALLBACK_VERSION} (FALLBACK_VERSION).")
    else:
        report.fine.append(f"{report.latest}'s notes name the app's fallback, {pin.FALLBACK_VERSION}")

    try:
        fallback = fetch(f"{api}/releases/tags/v{pin.FALLBACK_VERSION}")
    except OSError as error:
        if not _gone(error):
            raise
        report.moved(f"The fallback v{pin.FALLBACK_VERSION}", "on GitHub", "gone",
                     f"the fallback v{pin.FALLBACK_VERSION} is gone from GitHub.")
    else:
        if not any(str(a.get("name", "")).endswith(".zip") for a in fallback.get("assets", [])):
            report.moved(f"The fallback v{pin.FALLBACK_VERSION}", "with its zip", "no zip",
                         f"the fallback v{pin.FALLBACK_VERSION} has no zip anymore.")
        else:
            report.fine.append(f"the fallback v{pin.FALLBACK_VERSION} still has its zip")
    return report


def check_ffmpeg(ffmpeg: str, libva: str, fetch: Fetch = upstreams._fetch) -> Report:
    """PS Remote Play builds FFmpeg from one release (FFMPEG_VERSION, its tarball's SHA-256 and signature checked)
    and takes libva's headers from one release where the system has none (LIBVA_VERSION). A newer FFmpeg on the
    pinned branch (7.1.x) is its fixes, a newer branch a bigger move; a newer libva only its headers."""
    report = Report(f"FFmpeg {ffmpeg}, libva {libva}", held="Builds", newest="Newest")
    refs = fetch(f"{API.format(repo=FFMPEG_REPO)}/git/matching-refs/tags/n")
    versions = {m.group(1) for m in (FFMPEG_TAG.fullmatch(str(r.get("ref", ""))) for r in refs) if m}
    if not versions:
        raise ValueError(f"{FFMPEG_REPO} has no release tag")
    branch = ffmpeg.split(".")[:2]
    newest = max(versions, key=_version)
    on_branch = max((v for v in versions if v.split(".")[:2] == branch), key=_version, default=ffmpeg)
    latest_libva = str(fetch(f"{API.format(repo=LIBVA_REPO)}/releases/latest").get("tag_name", ""))
    report.latest = f"FFmpeg {newest} ({'.'.join(branch)}.x: {on_branch}), libva {latest_libva or 'unknown'}"
    where = "apps/remoteplay/native/ffmpeg/build.sh"
    if _version(on_branch) > _version(ffmpeg):
        report.move = f"FFmpeg {on_branch}"
        report.moved("FFmpeg", ffmpeg, on_branch,
                     f"FFmpeg {on_branch} is out, on the pinned {'.'.join(branch)} branch: a new version of the app "
                     f"could build it (FFMPEG_VERSION, FFMPEG_SHA256 in {where}), after the stream is tried on the "
                     f"board.", ("FFmpeg's downloads", "https://ffmpeg.org/download.html"))
    if _version(newest)[:2] > _version(ffmpeg)[:2]:
        # the "i" alone, no row (owner, 14-12-2026): the card is orange only where Move pin has a move to make
        report.drift.append(f"FFmpeg {newest} is a newer branch than {'.'.join(branch)}: moving the app to it needs "
                            f"a look at the decoder calls its native core makes, and a try on the board.")
    if not report.drift:
        report.fine.append(f"no FFmpeg release newer than {ffmpeg}")
    if latest_libva and _version(latest_libva) > _version(libva):
        report.moved("libva", libva, latest_libva,
                     f"libva {latest_libva} is out: the app takes its headers from libva's sources where the system "
                     f"has none (LIBVA_VERSION, LIBVA_SHA256 in {where}); the libraries stay the system's.",
                     (f"libva {latest_libva}", f"https://github.com/{LIBVA_REPO}/releases/tag/{latest_libva}"))
    else:
        report.fine.append(f"no libva release newer than {libva}")
    return report


def check_webcam(pins: list[Firmware], get: Get = _get) -> Report:
    """Each pinned firmware file: still there at the pinned commit with its SHA-256, and the same on the repository's
    default branch (a changed or removed file there means a new version of the app could follow it)."""
    report = Report(", ".join(f"{p.model} {p.commit[:7]}" for p in pins), newest="Default branch")
    moved = []
    for pin in pins:
        raw = f"https://raw.githubusercontent.com/{pin.repo}/{{ref}}/{pin.path}"
        try:
            pinned = hashlib.sha256(get(raw.format(ref=pin.commit))).hexdigest()
        except OSError as error:
            if not _gone(error):
                raise
            report.moved(f"{pin.model} at {pin.commit[:7]}", "there", "gone",
                         f"{pin.model}'s {pin.path} is gone from {pin.repo} at {pin.commit[:7]}: the app cannot "
                         f"download it anymore.")
            continue
        if pinned != pin.sha256:
            report.moved(f"{pin.model} at {pin.commit[:7]}", "the pinned file", "another file",
                         f"{pin.model}'s {pin.path} at {pin.commit[:7]} is not the pinned file (SHA-256 "
                         f"{pinned[:12]}…): every download of it fails the check.")
        else:
            report.fine.append(f"{pin.model}'s file at {pin.commit[:7]} is the pinned one")
        try:
            head = hashlib.sha256(get(raw.format(ref="HEAD"))).hexdigest()
        except OSError as error:
            if not _gone(error):
                raise
            moved.append(pin.model)
            report.moved(f"{pin.model} on the default branch", "there", "gone",
                         f"{pin.model}'s {pin.path} is gone from {pin.repo}'s default branch (the app still "
                         f"downloads it at {pin.commit[:7]}): see what replaced it.",
                         (f"{pin.repo} on GitHub", f"https://github.com/{pin.repo}"))
            continue
        if head != pin.sha256:
            moved.append(pin.model)
            report.moved(f"{pin.model} on the default branch", "the pinned file", "changed",
                         f"{pin.model}'s {pin.path} changed on {pin.repo}'s default branch: a new version of the app "
                         f"could pin it (PINNED in apps/webcam/webcam/firmware.py), after it is tried with the "
                         f"camera.",
                         (f"{pin.model}'s changes", f"https://github.com/{pin.repo}/commits/HEAD/{pin.path}"))
        else:
            report.fine.append(f"{pin.model}'s file is the same on the default branch")
    report.latest = f"changed for {', '.join(moved)}" if moved else "the same files"
    return report


def check_speedtest(version: str, get: Get = _get) -> Report:
    """Board Test's development tool installs one release of Ookla's speedtest CLI (SPEEDTEST_VERSION); the test
    itself runs whichever is installed. Ookla publishes no API: its Homebrew formula names the current one."""
    report = Report(version, held="Installs", newest="Current")
    formula = get(SPEEDTEST_FORMULA).decode("utf-8", "replace")
    found = re.search(r'^\s*version "([^"]+)"', formula, re.MULTILINE)
    if not found:
        raise ValueError("Ookla's formula names no version")
    report.latest = found.group(1)
    if _version(report.latest) > _version(version):
        report.moved("speedtest", version, report.latest,
                     f"speedtest {report.latest} is out: the development tool could install it (SPEEDTEST_VERSION in "
                     f"apps/board/development/tools/install-requirements.sh), after test 44 is run with it on the "
                     f"board.", ("Ookla's speedtest CLI", "https://www.speedtest.net/apps/cli"))
    else:
        report.fine.append(f"no release newer than {version}")
    return report


def emulator_module(checkout: Path, app: str) -> Path | None:
    return next(iter(sorted((checkout / "apps" / app).glob("*/emulator.py"))), None)


def check_files(checkout: Path = CHECKOUT, fetch: Fetch = upstreams._fetch) -> Report:
    """The file each of FILES' managers downloads: still in its pinned release, with the pinned SHA-256. And the
    newest shadPS4 nightly: what that manager's Install takes."""
    report = Report("", newest="On GitHub")
    asked, changed = [], []
    for app, (repo_name, tag_name) in FILES.items():
        module = emulator_module(checkout, app)
        if module is None:
            continue
        values = upstreams.constants(module)
        repo, tag, asset, sha256 = (str(values[name]) for name in (repo_name, tag_name, "ASSET", "SHA256"))
        asked.append(f"{app} {tag}")
        try:
            pinned = fetch(f"{API.format(repo=repo)}/releases/tags/{tag}")
        except OSError as error:
            if not _gone(error):
                raise
            changed.append(app)
            report.moved(f"{app}'s release {tag}", "on GitHub", "gone",
                         f"{tag} is gone from {repo}: the app cannot download it anymore.")
            continue
        assets = {a.get("name"): a for a in pinned.get("assets", [])}
        digest = str(assets.get(asset, {}).get("digest") or "")
        if asset not in assets:
            changed.append(app)
            report.moved(f"{app}'s {asset}", "in the release", "gone",
                         f"{tag} has no {asset} anymore: the app cannot download it.")
        elif not digest:
            report.fine.append(f"{tag}'s {asset} is there, published without a SHA-256 (the app checks its own)")
        elif digest != f"sha256:{sha256}":
            changed.append(app)
            report.moved(f"{app}'s {asset}", "the pinned file", "replaced",
                         f"{tag}'s {asset} is published with {digest}, not the pinned sha256:{sha256}: the asset "
                         f"was replaced.")
        else:
            report.fine.append(f"{tag}'s {asset} is still the pinned file")
    module = emulator_module(checkout, "shadps4")
    if module is not None:
        repo = str(upstreams.constants(module)["REPO"])
        asked.append("shadps4's newest nightly")
        releases = fetch(f"{API.format(repo=repo)}/releases?per_page=30")
        nightly = next((r for r in releases if isinstance(r, dict) and r.get("prerelease")), None)
        found = next((a for a in (nightly or {}).get("assets", [])
                      if SHAD_ASSET.fullmatch(str(a.get("name", "")))), None)
        tag = str((nightly or {}).get("tag_name", ""))
        if nightly is None:
            changed.append("shadps4")
            report.moved("shadps4's nightly", "on GitHub", "none", "GitHub has no shadPS4 nightly: Install in the "
                         "app fails.")
        elif found is None:
            changed.append("shadps4")
            report.moved("shadps4's Linux SDL zip", "in the nightly", "missing",
                         f"{tag} has no Linux SDL zip: Install in the app fails.")
        elif not str(found.get("digest") or "").startswith("sha256:"):
            changed.append("shadps4")
            report.moved("shadps4's Linux SDL zip", "with a SHA-256", "without one",
                         f"{tag}'s {found.get('name')} is published without a SHA-256: Install in the app refuses "
                         f"it.")
        else:
            report.fine.append(f"{found.get('name')}, {found.get('digest')}: what Install takes")
    report.pinned = ", ".join(asked)
    report.latest = f"changed for {', '.join(changed)}" if changed else "the same files"
    return report


# --- The cards ----------------------------------------------------------------------------------------------------

@dataclass(frozen=True)
class Pin:
    """One card: where its pin is, which apps it is for, and how to read and ask it."""
    id: str
    name: str                               # the card's title
    what: str                               # the first sentence of the card's "i"
    apps: tuple[str, ...]                   # the apps' keys in the portal's apps.toml
    path: Callable[[Path], Path | None]     # the file with the pin, None when the checkout has none
    check: Callable[[Path, Path], Report]   # (that file, the checkout) -> what was found
    project: tuple[str, str]                # the upstream's page
    group: str = "pins"
    where: str = ""                         # where the pin is, when it is in more than one file
    holders: tuple[str, ...] | None = None  # the apps the card's line names, when not all of *apps* hold the pin
    move: str = ""                          # tools/move_pin.py's name for it, for Move pin; "" without one


def _file(*parts: str) -> Callable[[Path], Path | None]:
    return lambda checkout: checkout.joinpath(*parts) if checkout.joinpath(*parts).is_file() else None


def _first_emulator(checkout: Path) -> Path | None:
    return next((module for module in (emulator_module(checkout, app) for app in (*FILES, "shadps4")) if module), None)


PINS = (
    Pin("files", "Emulator downloads", "the files the emulator managers download from GitHub",
        ("kytyps5", "vita3k", "xenia", "shadps4"), _first_emulator,
        lambda _path, checkout: check_files(checkout), ("", ""), group="emulators",
        where="each manager's emulator.py", holders=()),
    Pin("webcam", "Webcam firmware", "the firmware files the app downloads for the PlayStation cameras", ("webcam",),
        _file("apps", "webcam", "webcam", "firmware.py"), lambda path, _checkout: check_webcam(load_firmware(path)),
        ("", ""), group="apps"),
    Pin("helixsr", "HelixSR", "the upscaler the app sets up", ("upscaler",),
        _file("apps", "upscaler", "upscaler", "acquire.py"),
        lambda path, _checkout: check_helixsr(load_helixsr_pin(path)),
        ("HelixSR on GitHub", f"https://github.com/{HELIXSR_REPO}")),
    Pin("ffmpeg", "FFmpeg and libva", "the video libraries the app builds its decoder from", ("remoteplay",),
        _file("apps", "remoteplay", "native", "ffmpeg", "build.sh"),
        lambda path, _checkout: check_ffmpeg(shell_value(path, "FFMPEG_VERSION"), shell_value(path, "LIBVA_VERSION")),
        ("FFmpeg's downloads", "https://ffmpeg.org/download.html"), move="ffmpeg"),
    Pin("speedtest", "speedtest CLI", "Ookla's speedtest, which the app's development tool installs", ("board",),
        _file("apps", "board", "development", "tools", "install-requirements.sh"),
        lambda path, _checkout: check_speedtest(shell_value(path, "SPEEDTEST_VERSION")),
        ("Ookla's speedtest CLI", "https://www.speedtest.net/apps/cli")),
)


def app_names(pin: Pin, checkout: Path = CHECKOUT, apps: tuple[str, ...] | None = None) -> str:
    """The apps the pin is for (or *apps*), as the portal names them."""
    names = []
    for app in pin.apps if apps is None else apps:
        try:
            names.append(str(upstreams._portal_app(checkout, app)["name"]))
        except (upstreams.UpstreamError, OSError, KeyError):
            names.append(app)
    return " and ".join(names)


def _sentence(line: str) -> str:
    line = line[0].upper() + line[1:]
    return line if line.endswith(".") else line + "."


def move_step(pin: Pin, report: Report, checkout: Path = CHECKOUT) -> Step | None:
    """Move pin for the card (owner, 13-12-2026: for FFmpeg on its branch): the checkout's tools/move_pin.py, which
    writes the new pin into the app's files. None when nothing can move that way, or the checkout has no tool."""
    tool = checkout / upstreams.MOVE_PIN
    if not (pin.move and report.move and tool.is_file()):
        return None
    return Step("pin", f"{app_names(pin, checkout, pin.holders)}'s pin to {report.move}, in this checkout",
                ("python3", str(tool), pin.move))


def about(pin: Pin, path: Path, report: Report | None, checkout: Path = CHECKOUT, move: Step | None = None) -> str:
    """The card's "i": what it is, where its pin is, what moved and what to do, and what was fine."""
    try:
        where = pin.where or path.relative_to(checkout)
    except ValueError:
        where = path
    text = (f"<p>{escape(pin.what[0].upper() + pin.what[1:])}. It is for {escape(app_names(pin, checkout))}.</p>"
            f"<p>The pin is in {escape(str(where))}. A new pin comes with a release of the app, after a try on a "
            f"board. " + ("Nothing is installed from here.</p>" if move else
                          "Nothing is installed or changed from here.</p>"))
    if move and report:
        text += (f"<p><b>Move pin</b> writes {escape(report.move)} into this checkout, after asking. It runs "
                 f"<code>python3 {escape(str(upstreams.MOVE_PIN))} {escape(pin.move)}</code>. The tool "
                 "checks the release's signature first. Then run the app's tests and try it on a board.</p>")
    if report and report.drift:
        text += "<p><b>What moved</b></p><ul>" + "".join(f"<li>{escape(_sentence(line))}</li>"
                                                         for line in report.drift) + "</ul>"
    if report and report.fine:
        text += "<p><b>In step</b></p><ul>" + "".join(f"<li>{escape(_sentence(line))}</li>"
                                                      for line in report.fine) + "</ul>"
    return text


def card(pin: Pin, checkout: Path = CHECKOUT, check: Callable[[Path, Path], Report] | None = None) -> Source | None:
    """The pin's card; None when the checkout has no such app."""
    path = pin.path(checkout)
    if path is None:
        return None
    key = f"pin-{pin.id}"
    project = (pin.project,) if pin.project[1] else ()
    try:
        report = (check or pin.check)(path, checkout)
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
        return Source(key, pin.name, error=f"It could not be asked: {error}", group=pin.group,
                      about=about(pin, path, None, checkout), links=project)
    holders = app_names(pin, checkout, pin.holders)
    detail = (f"{report.held}{' in ' + holders if holders else ''}: {report.pinned}. "
              f"{report.newest}: {report.latest or 'unknown'}.")
    move = move_step(pin, report, checkout)
    return Source(key, pin.name, tuple(report.rows), note=MOVED.format(name=pin.name) if report.rows else "",
                  group=pin.group, detail=detail, about=about(pin, path, report, checkout, move),
                  links=project + tuple(link for link in report.links if link[1] not in {pin.project[1]}), move=move)


def read(section: str = "seen", checkout: Path = CHECKOUT, state: Path | None = None,
         pins: tuple[Pin, ...] = PINS) -> tuple[Source, ...]:
    """Every pin's card. For the reminder (*section* "notified"), a card names what moved once, as an emulator's
    card does (upstreams.py). The pins are asked at the same time."""
    with ThreadPoolExecutor(max_workers=max(1, len(pins))) as pool:
        sources = [source for source in pool.map(lambda pin: card(pin, checkout), pins) if source is not None]
    if section == "notified":
        remembered = upstreams.read_state(state)
        named = remembered.setdefault("named", {})
        sources = [upstreams._named_once(source, named) for source in sources]
        upstreams.write_state(remembered, state)
    return tuple(sources)
