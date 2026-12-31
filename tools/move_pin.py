#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Move pin: put an emulator manager's pin on its upstream's newest build, in one command.

    python3 tools/move_pin.py kytyps5 [rpcs3] [vita3k] [xenia] [pcsx2] [ppsspp] [shadps4] [ffmpeg]
    python3 tools/move_pin.py --dry-run xenia      # say what would change, write nothing

For each app named it asks GitHub for the newest build, as Nexus Dependencies' card does, and writes what GitHub
publishes for it into the app's emulator.py: the version, the SHA-256, the size and the day. A build GitHub
publishes without a SHA-256 is refused. Then it adds the app's CHANGELOG entry (Added, "Not tried on a board yet.")
and brings Nexus Dependencies' upstreams.json in line (dev/deps/run.sh --sync-upstreams). It ends with the lines
that still name the old build (comments, tests, the wiki), to look at by hand.

What "newest" is, per app:
 * kytyps5: KytyPS5-Native's latest release (VERSION, SHA256, SIZE_MB, PUBLISHED);
 * ppsspp: PPSSPP's latest release (VERSION, SHA256, SIZE and the day in tested());
 * pcsx2: the highest version among PCSX2's newest 30 releases, nightlies included (the same constants);
 * rpcs3: the latest build of RPCS3/rpcs3-binaries-linux (LANDMARK, BUILD, COMMIT, SHA256, SIZE and the day);
 * vita3k: the latest build of Vita3K/Vita3K-builds (BUILD, COMMIT, SHA256, SIZE and the day). SEMVER stays: only
   Vita3K --version gives it;
 * xenia: Xenia Canary's latest release (BUILD, COMMIT, PUBLISHED, SHA256, SIZE);
 * shadps4: the newest nightly, the one that version of the app is made with (VERSION, TAG, ASSET, SHA256, SIZE_MB,
   NAME, PUBLISHED). Install takes the newest nightly whatever these say.

ffmpeg moves PS Remote Play's FFmpeg to the newest release on its pinned branch (7.1.x), never to a newer branch.
ffmpeg.org publishes no SHA-256, so the tool downloads the release's tarball and its signature. It checks the
signature against FFmpeg's release key with gpg, in a keyring of its own, then takes the tarball's SHA-256. It writes
FFMPEG_VERSION and FFMPEG_SHA256 into native/ffmpeg/build.sh, with the day of the check, and the version into
native/build.rs. Then it adds the app's CHANGELOG entry (Fixed, "Not tried on a board yet.").

It changes the working tree only. The build still has to be tried on a board, and the release is the owner's.
Exits with 0 when every app named is on its newest build, 2 when one could not be moved."""

from __future__ import annotations

import ast
import datetime
import json
import os
import hashlib
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
import zoneinfo
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

SUITE = Path(__file__).resolve().parent.parent
EMULATOR = SUITE / "apps" / "shadps4" / "shadps4_manager" / "emulator.py"
PPSSPP = SUITE / "apps" / "ppsspp" / "ppsspp_manager" / "emulator.py"
PCSX2 = SUITE / "apps" / "pcsx2" / "pcsx2_manager" / "emulator.py"
RPCS3 = SUITE / "apps" / "rpcs3" / "rpcs3_manager" / "emulator.py"
VITA3K = SUITE / "apps" / "vita3k" / "vita3k_manager" / "emulator.py"
XENIA = SUITE / "apps" / "xenia" / "xenia_manager" / "emulator.py"
KYTY_EMULATOR = SUITE / "apps" / "kytyps5" / "kytyps5_manager" / "emulator.py"
KYTY_TAG = "KytyPS5-Native-{version}"                       # as emulator.py's TAG and ASSET, which follow VERSION
KYTY_ASSET = "KytyPS5-Native-{version}-Linux-x86_64.tar.gz"
SHAD_ASSET = re.compile(r"shadps4-linux-sdl-(.+)\.zip")
API = "https://api.github.com/repos/{repo}"
TIMEOUT = 30
GPG_TIMEOUT = 60

SHA = "sha256:"
COMMIT = re.compile(r"[0-9a-f]{40}")
DAY = re.compile(r'"\d{4}-\d\d-\d\d"')
RPCS3_NAME = re.compile(r"(\d+(?:\.\d+)+)-(\d+)")                   # a build's release name: "0.0.44-20684"
RPCS3_TAG = re.compile(r"build-([0-9a-f]{40})")
VITA3K_COMMIT = re.compile(r"github\.com/Vita3K/Vita3K/commit/([0-9a-f]{40})")
PCSX2_ASSET = "pcsx2-{tag}-linux-appimage-x64-Qt.AppImage"          # as emulator.py's ASSET, which follows VERSION
PPSSPP_ASSET = "PPSSPP-{tag}-anylinux-x86_64.AppImage"
SYNC = SUITE / "dev" / "deps" / "run.sh"
LOOK_IN = ("apps", "docs", "tools/installer-tests")                # where a line may still name the old build


Fetch = Callable[[str], bytes]


class CheckError(Exception):
    pass


def fetch(url: str) -> bytes:
    headers = {"User-Agent": "ps5-move-pin"}
    github = "github" in url.split("/")[2]      # GitHub's API and raw files; Mesa's GitLab and FFmpeg's site as they are
    if github:
        headers["Accept"] = "application/vnd.github+json"
    token = os.environ.get("GITHUB_TOKEN")
    if token and url.startswith("https://api.github.com/"):
        headers["Authorization"] = f"Bearer {token}"
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=TIMEOUT) as response:
            return response.read()
    except urllib.error.HTTPError as error:
        raise CheckError(f"{url}: {'GitHub' if github else 'the server'} answered {error.code}") from error
    except (urllib.error.URLError, OSError) as error:
        raise CheckError(f"{url}: {getattr(error, 'reason', error)}") from error


def _string_constants(path: Path, kinds: type | tuple[type, ...] = str) -> dict[str, str]:
    """A module's top-level string constants (or of *kinds*), without importing it (the apps import PyQt6 and core)."""
    values = {}
    for node in ast.parse(path.read_text(encoding="utf-8")).body:
        if (isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name)
                and isinstance(node.value, ast.Constant) and isinstance(node.value.value, kinds)):
            values[node.targets[0].id] = node.value.value
    return values


def _version(tag: str) -> tuple[int, ...]:
    parts = tag.lstrip("v.").split("-")[0].split(".")
    return tuple(int(p) for p in parts if p.isdigit())


@dataclass
class Newest:
    """An upstream's newest build: the constants of emulator.py it gives, by name, and the day it was published."""
    label: str                                  # how the CHANGELOG names it: "2026-12-02-9782895", "build 4509"
    values: dict[str, str | int]
    day: str = ""                               # for the day written in tested(), where emulator.py has one there
    notes: list[str] = field(default_factory=list)


def _file(release: dict, name: str) -> tuple[str, int]:
    """The SHA-256 and the size GitHub publishes for *release*'s file *name*."""
    found = {a.get("name"): a for a in release.get("assets", [])}.get(name)
    tag = release.get("tag_name", "the release")
    if found is None:
        raise CheckError(f"{tag} has no {name}")
    digest = str(found.get("digest") or "")
    if not digest.startswith(SHA):
        raise CheckError(f"{tag}'s {name} is published without a SHA-256")
    return digest[len(SHA):], int(found["size"])


def _megabytes(size: int) -> int:
    return round(size / (1 << 20))


def newest_kytyps5(pin: dict, get: Fetch = fetch) -> Newest:
    latest = json.loads(get(f"{API.format(repo=pin['REPO'])}/releases/latest"))
    tag, prefix = str(latest.get("tag_name", "")), KYTY_TAG.format(version="")
    if not tag.startswith(prefix):
        raise CheckError(f"the latest release is {tag or 'unnamed'}, not a {prefix}<version>")
    version = tag[len(prefix):]
    sha256, size = _file(latest, KYTY_ASSET.format(version=version))
    return Newest(version, {"VERSION": version, "SHA256": sha256, "SIZE_MB": _megabytes(size),
                            "PUBLISHED": str(latest.get("published_at", ""))[:10]})


def newest_ppsspp(pin: dict, get: Fetch = fetch) -> Newest:
    latest = json.loads(get(f"{API.format(repo=pin['REPO'])}/releases/latest"))
    tag = str(latest.get("tag_name", ""))
    sha256, size = _file(latest, PPSSPP_ASSET.format(tag=tag))
    version = tag.removeprefix("v")
    return Newest(version, {"VERSION": version, "SHA256": sha256, "SIZE": size},
                  str(latest.get("published_at", ""))[:10])


def newest_pcsx2(pin: dict, get: Fetch = fetch) -> Newest:
    releases = json.loads(get(f"{API.format(repo=pin['REPO'])}/releases?per_page=30"))
    built = [r for r in releases if isinstance(r, dict) and not r.get("draft")
             and any(a.get("name") == PCSX2_ASSET.format(tag=r.get("tag_name")) for a in r.get("assets", []))]
    if not built:
        raise CheckError("none of the newest 30 releases has the Linux AppImage")
    latest = max(built, key=lambda r: _version(str(r["tag_name"])))
    tag = str(latest["tag_name"])
    sha256, size = _file(latest, PCSX2_ASSET.format(tag=tag))
    version = tag.removeprefix("v")
    return Newest(version, {"VERSION": version, "SHA256": sha256, "SIZE": size},
                  str(latest.get("published_at", ""))[:10])


def newest_rpcs3(pin: dict, get: Fetch = fetch) -> Newest:
    latest = json.loads(get(f"{API.format(repo=pin['BUILDS'])}/releases/latest"))
    name = RPCS3_NAME.fullmatch(str(latest.get("name", "")))
    tag = RPCS3_TAG.fullmatch(str(latest.get("tag_name", "")))
    if not name or not tag:
        raise CheckError(f"the latest build is {latest.get('tag_name')} ({latest.get('name')}), not build-<commit> "
                         "named <version>-<build>")
    commit = tag[1]
    sha256, size = _file(latest, f"rpcs3-v{name[0]}-{commit[:8]}_linux64.AppImage")
    return Newest(name[0], {"LANDMARK": name[1], "BUILD": int(name[2]), "COMMIT": commit, "SHA256": sha256,
                            "SIZE": size}, str(latest.get("published_at", ""))[:10])


def newest_vita3k(pin: dict, get: Fetch = fetch) -> Newest:
    latest = json.loads(get(f"{API.format(repo=pin['BUILDS'])}/releases/latest"))
    tag = str(latest.get("tag_name", ""))
    commit = VITA3K_COMMIT.search(str(latest.get("body") or ""))
    if not tag.isdigit() or not commit:
        raise CheckError(f"the latest build is {tag or 'unnamed'}: no build number, or no commit in its notes")
    sha256, size = _file(latest, str(pin["ASSET"]))
    return Newest(f"build {tag}", {"BUILD": int(tag), "COMMIT": commit[1], "SHA256": sha256, "SIZE": size},
                  str(latest.get("published_at", ""))[:10],
                  [f"SEMVER stays {pin['SEMVER']}: read it from Vita3K --version on a board."])


def newest_xenia(pin: dict, get: Fetch = fetch) -> Newest:
    latest = json.loads(get(f"{API.format(repo=pin['REPO'])}/releases/latest"))
    tag, commit = str(latest.get("tag_name", "")), str(latest.get("target_commitish", ""))
    if not tag or not COMMIT.fullmatch(commit) or not commit.startswith(tag):
        raise CheckError(f"the latest release is {tag or 'unnamed'} of {commit or 'no commit'}: not a build tagged "
                         "with the commit it was built from")
    sha256, size = _file(latest, str(pin["ASSET"]))
    return Newest(f"build {tag}", {"BUILD": tag, "COMMIT": commit, "PUBLISHED": str(latest.get("published_at", "")),
                                   "SHA256": sha256, "SIZE": size})


def newest_shadps4(pin: dict, get: Fetch = fetch) -> Newest:
    releases = json.loads(get(f"{API.format(repo=pin['REPO'])}/releases?per_page=30"))
    nightly = next((r for r in releases if isinstance(r, dict) and r.get("prerelease")), None)
    if nightly is None:
        raise CheckError("GitHub has no shadPS4 nightly")
    names = [str(a.get("name", "")) for a in nightly.get("assets", [])]
    asset = next((n for n in names if SHAD_ASSET.fullmatch(n)), None)
    if asset is None:
        raise CheckError(f"{nightly.get('tag_name')} has no Linux SDL zip")
    sha256, size = _file(nightly, asset)
    version = SHAD_ASSET.fullmatch(asset)[1]
    return Newest(version, {"VERSION": version, "TAG": str(nightly.get("tag_name", "")), "ASSET": asset,
                            "SHA256": sha256, "SIZE_MB": _megabytes(size), "NAME": str(nightly.get("name", "")),
                            "PUBLISHED": str(nightly.get("published_at", ""))[:10]})


# The apps: the emulator's name, its emulator.py, the constant that names the build in use, and how to ask.
PINS: dict[str, tuple[str, Path, str, Callable[..., Newest]]] = {
    "kytyps5": ("KytyPS5-Native", KYTY_EMULATOR, "VERSION", newest_kytyps5),
    "rpcs3": ("RPCS3", RPCS3, "VERSION", newest_rpcs3),
    "vita3k": ("Vita3K", VITA3K, "BUILD", newest_vita3k),
    "xenia": ("Xenia Canary", XENIA, "BUILD", newest_xenia),
    "pcsx2": ("PCSX2", PCSX2, "VERSION", newest_pcsx2),
    "ppsspp": ("PPSSPP", PPSSPP, "VERSION", newest_ppsspp),
    "shadps4": ("shadPS4", EMULATOR, "VERSION", newest_shadps4),
}


def constants(path: Path) -> dict:
    """emulator.py's plain constants. RPCS3's VERSION is put together from two of them, so it is added here."""
    values = _string_constants(path, (str, int))
    if "VERSION" not in values and "LANDMARK" in values:
        values["VERSION"] = f"{values['LANDMARK']}-{values['BUILD']}"
    return values


def rewrite(text: str, values: dict[str, str | int], day: str = "") -> str:
    """*text* (an emulator.py) with each constant of *values* set, its comment kept in its column, and the day in
    tested() set where it is written there. A constant that is not there exactly once as a plain value is an error."""
    for name, value in values.items():
        line = re.compile(rf'^({name} = )("[^"\n]*"|\d+)([ \t]*)(#.*)?$', re.MULTILINE)
        found = line.findall(text)
        if len(found) != 1:
            raise CheckError(f"{name} is written {len(found)} times as a plain value, not once")

        def put(match: re.Match, value: str | int = value) -> str:
            start = match[1] + (json.dumps(value) if isinstance(value, str) else str(value))
            if not match[4]:
                return start
            column = len(match[1] + match[2] + match[3])
            return start.ljust(max(column, len(start) + 2)) + match[4]

        text = line.sub(put, text)
    if day:
        tested = re.search(r"^def tested\(.*?(?=^def |\Z)", text, re.MULTILINE | re.DOTALL)
        if tested and DAY.search(tested[0]):
            text = text[:tested.start()] + DAY.sub(json.dumps(day), tested[0], count=1) + text[tested.end():]
    return text


def now() -> str:
    """The CHANGELOG's time: Amsterdam's."""
    return datetime.datetime.now(zoneinfo.ZoneInfo("Europe/Amsterdam")).strftime("%d-%m-%Y %H:%M:%S")


def add_entry(changelog: Path, sentence: str, stamp: str) -> None:
    """A new entry on top of *changelog*, before its newest one."""
    text = changelog.read_text(encoding="utf-8")
    at = text.find("Changelog: ")
    at = len(text) if at < 0 else at
    entry = f"Changelog: {stamp}\n\n{sentence}\n\n"
    changelog.write_text(text[:at] + entry + text[at:], encoding="utf-8", newline="\n")


def leftovers(suite: Path, old: str, skip: Path) -> list[str]:
    """The lines under the apps, the wiki and the installer tests that still name *old*, as "file:line: text". The
    CHANGELOGs are history and keep it."""
    lines = []
    for folder in LOOK_IN:
        for path in sorted((suite / folder).rglob("*")):
            if path.suffix not in (".py", ".sh", ".md", ".toml", ".json") or path.name == "CHANGELOG" or path == skip:
                continue
            try:
                text = path.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError):
                continue
            lines += [f"{path.relative_to(suite)}:{number}: {line.strip()[:110]}"
                      for number, line in enumerate(text.splitlines(), 1) if old in line]
    return lines


def move(name: str, get: Fetch = fetch, dry_run: bool = False, path: Path | None = None,
         stamp: str | None = None) -> bool:
    """Moves *name*'s pin and says what it did. True when emulator.py changed (or would, with *dry_run*)."""
    title, default, key, ask = PINS[name]
    path = path or default
    pin = constants(path)
    found = ask(pin, get)
    old_text = path.read_text(encoding="utf-8")
    new_text = rewrite(old_text, found.values, found.day)
    old = str(pin["VERSION"] if key == "VERSION" else pin[key])
    if new_text == old_text:
        print(f"{title}: {found.label} is the newest build, and the pin is on it.")
        return False
    changed = [f"{constant} {pin.get(constant)} -> {value}" for constant, value in found.values.items()
               if pin.get(constant) != value]
    print(f"{title}: {'would move' if dry_run else 'moved'} to {found.label}.")
    for line in changed + found.notes:
        print(f"  {line}")
    if dry_run:
        return True
    path.write_text(new_text, encoding="utf-8", newline="\n")
    before = old if old[:1].isalpha() or found.label.split()[0] != "build" else f"build {old}"
    add_entry(path.parent.parent / "CHANGELOG",
              f"Added. Install puts in {title} {found.label}, where it put in {before}. Not tried on a board yet.",
              stamp or now())
    suite = path.parents[3]
    still = leftovers(suite, old, path) if len(old) >= 4 else []
    if still:
        print(f"  Still naming {old}, to look at by hand:")
        for line in still:
            print(f"    {line}")
    return True


# --- PS Remote Play's FFmpeg -----------------------------------------------------------------------------------------

FFMPEG_BUILD = SUITE / "apps" / "remoteplay" / "native" / "ffmpeg" / "build.sh"
FFMPEG_RS = SUITE / "apps" / "remoteplay" / "native" / "build.rs"            # names the same version
FFMPEG_TAGS = API.format(repo="FFmpeg/FFmpeg") + "/git/matching-refs/tags/n"   # as Nexus Dependencies' card asks
FFMPEG_TAG = re.compile(r"refs/tags/n(\d+(?:\.\d+)+)")
FFMPEG_TARBALL = "https://ffmpeg.org/releases/ffmpeg-{version}.tar.xz"     # build.sh downloads the same
FFMPEG_KEY = "https://ffmpeg.org/ffmpeg-devel.asc"
FFMPEG_FINGERPRINT = "FCF986EA15E6E293A5644F10B4322F04D67658D8"   # FFmpeg release signing key: it signed 7.1.5 and 7.1.6


def shell_constants(text: str) -> dict[str, str]:
    """A shell script's NAME=value lines."""
    return dict(re.findall(r"^([A-Z0-9_]+)=(\S+)", text, re.MULTILINE))


def newest_ffmpeg(pinned: str, get: Fetch = fetch) -> str:
    """The newest FFmpeg release on *pinned*'s branch: 7.1.6 for 7.1.5, never 8.0."""
    refs = json.loads(get(FFMPEG_TAGS))
    branch = pinned.split(".")[:2]
    versions = [m[1] for m in (FFMPEG_TAG.fullmatch(str(r.get("ref", ""))) for r in refs if isinstance(r, dict)) if m]
    on_branch = [v for v in versions if v.split(".")[:2] == branch]
    if not on_branch:
        raise CheckError(f"FFmpeg has no release tag on the {'.'.join(branch)} branch")
    return max(on_branch, key=_version)


def signed_by(status: str) -> set[str]:
    """The fingerprints of the good signatures in gpg's --status-fd output: the key that signed and its primary."""
    found = set()
    for line in status.splitlines():
        parts = line.split()
        if parts[:2] == ["[GNUPG:]", "VALIDSIG"] and len(parts) > 2:
            found.update((parts[2], parts[-1]))
    return found


def verify_signature(data: bytes, signature: bytes, key: bytes) -> None:
    """*signature* is a good signature of *data* by FFmpeg's release key (FFMPEG_FINGERPRINT). gpg checks it in a
    keyring of its own that holds *key* alone, so the user's keyring stays as it is. A public key
    needs no gpg-agent, and gpg can wait forever for the one it starts."""
    gpg = shutil.which("gpg")
    if not gpg:
        raise CheckError("gpg is needed to check FFmpeg's signature")
    with tempfile.TemporaryDirectory() as folder:
        files = Path(folder)
        home = files / "gnupg"
        home.mkdir(mode=0o700)
        for name, content in (("key.asc", key), ("ffmpeg.tar.xz", data), ("ffmpeg.tar.xz.asc", signature)):
            (files / name).write_bytes(content)
        base = [gpg, "--batch", "--no-tty", "--no-autostart", "--homedir", str(home)]
        try:
            for step in (["--import", str(files / "key.asc")],
                         ["--status-fd", "1", "--verify", str(files / "ffmpeg.tar.xz.asc"), str(files / "ffmpeg.tar.xz")]):
                status = subprocess.run([*base, *step], stdin=subprocess.DEVNULL, capture_output=True, text=True,
                                        check=False, timeout=GPG_TIMEOUT).stdout
        except subprocess.TimeoutExpired as error:
            raise CheckError(f"gpg gave no answer in {GPG_TIMEOUT} seconds") from error
    if FFMPEG_FINGERPRINT not in signed_by(status):
        raise CheckError("the tarball has no good signature by FFmpeg's release key")


def ffmpeg_sha256(version: str, get: Fetch = fetch,
                  verify: Callable[[bytes, bytes, bytes], None] = verify_signature) -> str:
    """The SHA-256 of FFmpeg *version*'s tarball, once its signature checks out."""
    url = FFMPEG_TARBALL.format(version=version)
    data = get(url)
    verify(data, get(url + ".asc"), get(FFMPEG_KEY))
    return hashlib.sha256(data).hexdigest()


def rewrite_ffmpeg(build: str, rs: str, version: str, sha256: str, day: str) -> tuple[str, str]:
    """build.sh with FFMPEG_VERSION, and FFMPEG_SHA256 with the day its signature was checked, its comment kept in
    its column; build.rs with the same version. A line that is not there exactly once is an error."""
    lines = (
        (re.compile(r"^FFMPEG_VERSION=\S+$", re.MULTILINE), lambda m: f"FFMPEG_VERSION={version}"),
        (re.compile(r"^(FFMPEG_SHA256=)[0-9a-f]+([ \t]*)#.*$", re.MULTILINE),
         lambda m: f"{m[1]}{sha256}{m[2]}# signature checked {day}"),
    )
    for line, put in lines:
        if len(line.findall(build)) != 1:
            raise CheckError(f"build.sh has {line.pattern} {len(line.findall(build))} times, not once")
        build = line.sub(put, build)
    const = re.compile(r'(const FFMPEG_VERSION: &str = ")[^"]+(";)')
    if len(const.findall(rs)) != 1:
        raise CheckError("build.rs does not name FFMPEG_VERSION once")
    return build, const.sub(lambda m: f"{m[1]}{version}{m[2]}", rs)


def move_ffmpeg(get: Fetch = fetch, dry_run: bool = False, build: Path = FFMPEG_BUILD, rs: Path = FFMPEG_RS,
                stamp: str | None = None, verify: Callable[[bytes, bytes, bytes], None] = verify_signature) -> bool:
    """Moves PS Remote Play's FFmpeg to the newest release on its branch and says what it did. True when build.sh
    changed (or would, with *dry_run*)."""
    old = shell_constants(build.read_text(encoding="utf-8"))["FFMPEG_VERSION"]
    version = newest_ffmpeg(old, get)
    if _version(version) <= _version(old):
        print(f"FFmpeg: {old} is the newest release on its branch, and the pin is on it.")
        return False
    if dry_run:
        print(f"FFmpeg: would move to {version}, after its signature checks out.")
        return True
    stamp = stamp or now()
    sha256 = ffmpeg_sha256(version, get, verify)
    new_build, new_rs = rewrite_ffmpeg(build.read_text(encoding="utf-8"), rs.read_text(encoding="utf-8"), version,
                                       sha256, stamp[:10])
    build.write_text(new_build, encoding="utf-8", newline="\n")
    rs.write_text(new_rs, encoding="utf-8", newline="\n")
    print(f"FFmpeg: moved to {version}. Its signature checks out.")
    print(f"  FFMPEG_VERSION {old} -> {version}")
    print(f"  FFMPEG_SHA256 -> {sha256}")
    app = build.parents[2]
    add_entry(app / "CHANGELOG", f"Fixed. The video decoder is built from FFmpeg {version}, where it was built from "
              f"{old}. The tarball's signature was checked against FFmpeg's release key. Not tried on a board yet.",
              stamp)
    still = leftovers(app.parents[1], old, build)
    if still:
        print(f"  Still naming {old}, to look at by hand:")
        for line in still:
            print(f"    {line}")
    return True


OTHERS: dict[str, Callable[..., bool]] = {"ffmpeg": move_ffmpeg}      # pins outside an emulator.py


def sync_upstreams() -> None:
    """Nexus Dependencies' upstreams.json in line with the apps again, where the suite has it."""
    if SYNC.is_file():
        subprocess.run([str(SYNC), "--sync-upstreams"], check=False)


def main(argv: list[str] | None = None) -> int:
    argv = list(argv or [])
    dry_run = "--dry-run" in argv
    names = [a for a in argv if a != "--dry-run"]
    unknown = [n for n in names if n not in PINS and n not in OTHERS]
    if not names or unknown:
        print(f"Name the apps to move ({', '.join([*PINS, *OTHERS])}), with --dry-run to only look."
              + (f" Unknown: {', '.join(unknown)}." if unknown else ""), file=sys.stderr)
        return 2
    code, moved = 0, False
    for name in names:
        try:
            if name in OTHERS:
                OTHERS[name](dry_run=dry_run)
            else:
                moved = move(name, dry_run=dry_run) or moved
        except (CheckError, KeyError, ValueError) as error:
            print(f"{PINS[name][0] if name in PINS else 'FFmpeg'} could not be moved: {error}", file=sys.stderr)
            code = 2
    if moved and not dry_run:
        sync_upstreams()
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
