# SPDX-License-Identifier: GPL-3.0-or-later
"""Installing the pinned Vita3K build (emulator.py) from a file made here instead of the download: checked against
its SHA-256 first, "current" switched, other builds kept beside it, and nothing changed when a step fails; the newest
build on GitHub read from its tag, a number; the builds the version manager offers (core's builds)."""

from __future__ import annotations

import hashlib
import re
import urllib.error
from pathlib import Path

import pytest

from vita3k_manager import emulator

APPIMAGE = b"#!/bin/sh\necho Vita3K\n"


def _fetch(payload: bytes, calls: list | None = None):
    def fetch(url: str, dest: Path, progress=None) -> None:
        if calls is not None:
            calls.append(url)
        dest.write_bytes(payload)
    return fetch


@pytest.fixture
def pinned(monkeypatch):
    """The file the tests use, pinned as the build."""
    monkeypatch.setattr(emulator, "SHA256", hashlib.sha256(APPIMAGE).hexdigest())
    monkeypatch.setattr(emulator, "SIZE", len(APPIMAGE))
    return APPIMAGE


def test_the_pin_points_at_the_build():
    """The addresses follow the pinned build, whichever it is: moving the pin changes no test."""
    build = emulator.VERSION
    assert emulator.URL == f"https://github.com/Vita3K/Vita3K-builds/releases/download/{build}/Vita3K-x86_64.AppImage"
    assert build == str(emulator.BUILD) and len(emulator.SHA256) == 64 and re.fullmatch(r"[0-9a-f]{40}", emulator.COMMIT)
    assert emulator.RELEASE_PAGE == f"https://github.com/Vita3K/Vita3K-builds/releases/tag/{build}"
    assert emulator.SIZE_MB == round(emulator.SIZE / (1 << 20))


def test_install_and_remove(tmp_path, pinned):
    home = tmp_path / "emulator"
    assert emulator.installed_version(home) == ""
    calls = []
    assert emulator.install(home, _fetch(pinned, calls)) == f"Vita3K build {emulator.VERSION} is installed."
    assert calls == [emulator.URL]
    image = emulator.appimage(home)
    assert image.read_bytes() == APPIMAGE and image.stat().st_mode & 0o777 == 0o755
    assert image.name == "vita3k.AppImage"                                       # the same name for every build
    assert (home / "current").is_symlink() and emulator.installed_version(home) == emulator.VERSION
    assert sorted(p.name for p in home.iterdir()) == sorted([emulator.VERSION, "current"])   # no download left behind
    emulator.remove(home)
    assert not home.exists() and emulator.installed_version(home) == ""


def test_an_older_build_stays_beside_it(tmp_path, pinned):
    """Install puts the pinned build in use; another build stays, one click away in the version manager."""
    home = tmp_path / "emulator"
    (home / "4100").mkdir(parents=True)
    (home / "4100" / emulator.MEMBER).write_text("old")
    (home / "current").symlink_to("4100")
    assert emulator.installed_version(home) == "4100"
    emulator.install(home, _fetch(pinned))
    assert emulator.installed_version(home) == emulator.VERSION
    assert (home / "4100" / emulator.MEMBER).read_text() == "old"


def test_the_pinned_build_back_in_use_without_a_download(tmp_path, pinned):
    home = tmp_path / "emulator"
    emulator.install(home, _fetch(pinned))
    (home / "4500").mkdir()
    (home / "4500" / emulator.MEMBER).write_text("newer")
    (home / "current").unlink()
    (home / "current").symlink_to("4500")
    calls = []
    assert emulator.install(home, _fetch(pinned, calls)) == f"Vita3K build {emulator.VERSION} is in use."
    assert calls == [] and emulator.installed_version(home) == emulator.VERSION


def _release(tag: str, digest: str = "sha256:" + "ab" * 32, name: str = "Vita3K-x86_64.AppImage") -> dict:
    return {"tag_name": tag, "name": f"Build: {tag}", "published_at": "2026-11-17T23:11:22Z", "prerelease": False,
            "html_url": f"https://github.com/Vita3K/Vita3K-builds/releases/tag/{tag}",
            "assets": [{"name": "Vita3K-aarch64.AppImage", "digest": "sha256:" + "cd" * 32, "size": 1},
                       {"name": name, "digest": digest, "size": 89794395,
                        "browser_download_url": f"https://github.com/Vita3K/Vita3K-builds/releases/download/{tag}/"
                                                f"{name}"}]}


def test_the_builds_on_github():
    """The version manager's list: the x86_64 AppImage of each build, with GitHub's SHA-256; a build without one
    is left out."""
    def fetch(url: str):
        assert url == "https://api.github.com/repos/Vita3K/Vita3K-builds/releases?per_page=30"
        return [_release("4500"), _release("4499", digest=""), _release("continuous"), _release("4464")]
    found = emulator.available(fetch)
    assert [b.version for b in found] == ["4500", "4464"]
    assert found[0].sha256 == "ab" * 32 and found[0].url.endswith("/download/4500/Vita3K-x86_64.AppImage")
    assert (found[0].name, found[0].published, found[0].size) == ("Build: 4500", "2026-11-17", 89794395)


def test_another_build_beside_the_pinned_one(tmp_path, pinned):
    """A build from the version manager: checked against GitHub's SHA-256, not in use until Use; replaced() goes
    by its own size once it is in use."""
    from ps5_core import builds
    home = tmp_path / "emulator"
    emulator.install(home, _fetch(pinned))
    newer = b"#!/bin/sh\necho Vita3K 4500, a longer file\n"
    build = emulator.available(lambda url: [_release("4500", "sha256:" + hashlib.sha256(newer).hexdigest())])[0]
    emulator.install_build(home, build, _fetch(newer))
    assert emulator.installed_version(home) == emulator.VERSION
    assert (home / "4500" / emulator.MEMBER).read_bytes() == newer
    builds.use(home, "4500", emulator.MEMBER)
    assert emulator.installed_version(home) == "4500" and not emulator.replaced(home)
    with pytest.raises(builds.BuildError, match="GitHub published"):
        emulator.install_build(home, emulator.available(lambda url: [_release("4401")])[0], _fetch(newer))
    assert not (home / "4401").exists()


def test_the_appimage_updated_itself(tmp_path, pinned):
    """Its self-updater writes another build over the AppImage it runs from, in the same folder."""
    home = tmp_path / "emulator"
    assert not emulator.replaced(home)                                            # nothing installed
    emulator.install(home, _fetch(pinned))
    assert not emulator.replaced(home)
    emulator.appimage(home).write_bytes(APPIMAGE + b"a newer build")
    assert emulator.replaced(home) and emulator.installed_version(home) == emulator.VERSION
    emulator.install(home, _fetch(pinned))
    assert not emulator.replaced(home)


def test_a_different_file_is_refused(tmp_path, pinned):
    home = tmp_path / "emulator"
    with pytest.raises(emulator.EmulatorError, match="SHA-256 differs"):
        emulator.install(home, _fetch(b"something else"))
    assert emulator.installed_version(home) == "" and not list(home.iterdir())


def test_a_failed_install_keeps_the_installed_one(tmp_path, pinned):
    home = tmp_path / "emulator"
    emulator.install(home, _fetch(pinned))
    emulator.appimage(home).write_bytes(b"updated itself")                     # so Install downloads it again
    with pytest.raises(emulator.EmulatorError):
        emulator.install(home, _fetch(b"broken"))
    assert emulator.installed_version(home) == emulator.VERSION
    assert emulator.appimage(home).read_bytes() == b"updated itself"


def test_download_errors_say_what_happened(tmp_path):
    def http(url, dest, progress=None):
        raise urllib.error.HTTPError(url, 404, "Not Found", {}, None)

    def offline(url, dest, progress=None):
        raise urllib.error.URLError("Name or service not known")
    with pytest.raises(emulator.EmulatorError, match="GitHub answered 404"):
        emulator.install(tmp_path, http)
    with pytest.raises(emulator.EmulatorError, match="download failed: Name or service not known"):
        emulator.install(tmp_path, offline)


def _builds(tag: str):
    """GitHub's answer for Vita3K-builds' /releases/latest: its tag is the build's number."""
    def fetch(url: str):
        assert url == "https://api.github.com/repos/Vita3K/Vita3K-builds/releases/latest"
        return {"tag_name": tag, "html_url": f"https://github.com/Vita3K/Vita3K-builds/releases/tag/{tag}",
                "published_at": "2026-11-30T22:00:00Z", "prerelease": False, "assets": []}
    return fetch


def test_a_newer_vita3k_build():
    after = str(emulator.BUILD + 1)
    newer = emulator.newer_release(_builds(after))
    assert (newer.version, newer.published) == (after, "2026-11-30") and newer.url.endswith(f"/tag/{after}")
    assert emulator.newer_release(_builds(emulator.VERSION)) is None               # the one the app brings
    assert emulator.newer_release(_builds(str(emulator.BUILD - 1))) is None
    assert emulator.newer_release(_builds("continuous")) is None                   # not a build number

    def offline(url: str):
        raise urllib.error.URLError("no network")
    assert emulator.newer_release(offline) is None                                 # nothing to say then
    assert emulator.newer_release(lambda url: ["not", "a", "release"]) is None
