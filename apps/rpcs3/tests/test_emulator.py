# SPDX-License-Identifier: GPL-3.0-or-later
"""Installing the pinned RPCS3 build (emulator.py) from a file made here instead of the download: checked against
its SHA-256 first, "current" switched, other versions kept beside it, and nothing changed when a step fails."""

from __future__ import annotations

import hashlib
import re
import urllib.error
from pathlib import Path

import pytest

from rpcs3_manager import emulator

APPIMAGE = b"#!/bin/sh\necho RPCS3\n"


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
    assert emulator.URL == ("https://github.com/RPCS3/rpcs3-binaries-linux/releases/download/"
                            f"build-{emulator.COMMIT}/"
                            f"rpcs3-v{emulator.VERSION}-{emulator.COMMIT[:8]}_linux64.AppImage")
    assert emulator.VERSION == f"{emulator.LANDMARK}-{emulator.BUILD}" and len(emulator.SHA256) == 64
    assert re.fullmatch(r"\d+\.\d+\.\d+-\d+", emulator.VERSION) and re.fullmatch(r"[0-9a-f]{40}", emulator.COMMIT)
    assert emulator.RELEASE_PAGE == f"https://github.com/RPCS3/rpcs3/releases/tag/v{emulator.LANDMARK}"
    assert emulator.SIZE_MB == round(emulator.SIZE / (1 << 20))


def test_install_and_remove(tmp_path, pinned):
    home = tmp_path / "emulator"
    assert emulator.installed_version(home) == ""
    calls = []
    assert emulator.install(home, _fetch(pinned, calls)) == f"RPCS3 {emulator.VERSION} is installed."
    assert calls == [emulator.URL]
    image = emulator.appimage(home)
    assert image.read_bytes() == APPIMAGE and image.stat().st_mode & 0o777 == 0o755
    assert image.name == "rpcs3.AppImage"                                        # the same name for every version
    assert (home / "current").is_symlink() and emulator.installed_version(home) == emulator.VERSION
    assert sorted(p.name for p in home.iterdir()) == sorted([emulator.VERSION, "current"])   # no download left behind
    emulator.remove(home)
    assert not home.exists() and emulator.installed_version(home) == ""


def test_an_older_version_stays_beside_it(tmp_path, pinned):
    home = tmp_path / "emulator"
    (home / "0.0.42-19900").mkdir(parents=True)
    (home / "0.0.42-19900" / emulator.MEMBER).write_text("old")
    (home / "current").symlink_to("0.0.42-19900")
    assert emulator.installed_version(home) == "0.0.42-19900"
    emulator.install(home, _fetch(pinned))
    assert emulator.installed_version(home) == emulator.VERSION
    assert (home / "0.0.42-19900" / emulator.MEMBER).read_text() == "old"           # one click away


def test_rpcs3_updated_itself(tmp_path, pinned):
    """RPCS3's own update writes another build over the AppImage it runs from, in the same folder."""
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
    emulator.appimage(home).write_bytes(b"changed")                             # so Install downloads it again
    with pytest.raises(emulator.EmulatorError):
        emulator.install(home, _fetch(b"broken"))
    assert emulator.installed_version(home) == emulator.VERSION and emulator.appimage(home).read_bytes() == b"changed"


def test_the_pinned_build_back_in_use_without_a_download(tmp_path, pinned):
    home = tmp_path / "emulator"
    emulator.install(home, _fetch(pinned))
    (home / "other").mkdir()
    (home / "other" / emulator.MEMBER).write_text("another build")
    (home / "current").unlink()
    (home / "current").symlink_to("other")
    calls = []
    assert emulator.install(home, _fetch(pinned, calls)).endswith(" is in use.")
    assert calls == [] and emulator.installed_version(home) == emulator.VERSION


def test_download_errors_say_what_happened(tmp_path):
    def http(url, dest, progress=None):
        raise urllib.error.HTTPError(url, 404, "Not Found", {}, None)

    def offline(url, dest, progress=None):
        raise urllib.error.URLError("Name or service not known")
    with pytest.raises(emulator.EmulatorError, match="GitHub answered 404"):
        emulator.install(tmp_path, http)
    with pytest.raises(emulator.EmulatorError, match="download failed: Name or service not known"):
        emulator.install(tmp_path, offline)


def _releases(tag: str):
    """GitHub's answer for RPCS3's /releases/latest (its landmarks)."""
    def fetch(url: str):
        assert url == "https://api.github.com/repos/RPCS3/rpcs3/releases/latest"
        return {"tag_name": tag, "html_url": f"https://github.com/RPCS3/rpcs3/releases/tag/{tag}",
                "published_at": "2026-11-30T22:00:00Z", "assets": []}
    return fetch


def _landmark(steps: int) -> str:
    """The landmark *steps* after the pinned one (before it when negative)."""
    *front, last = emulator.LANDMARK.split(".")
    return ".".join([*front, str(int(last) + steps)])


def test_a_newer_rpcs3_landmark():
    after = _landmark(1)
    newer = emulator.newer_release(_releases(f"v{after}"))
    assert (newer.version, newer.published) == (after, "2026-11-30") and newer.url.endswith(f"/v{after}")
    assert emulator.newer_release(_releases(f"v{emulator.LANDMARK}")) is None      # the one the app brings
    assert emulator.newer_release(_releases(f"v{_landmark(-1)}")) is None

    def offline(url: str):
        raise urllib.error.URLError("no network")
    assert emulator.newer_release(offline) is None                                 # nothing to say then


def test_the_newest_build_on_github():
    """The version manager offers RPCS3's newest build beside the pinned one: GitHub lists the thousands of builds by
    their tag, not by date, so only /releases/latest says which is newest."""
    from ps5_core import builds
    name = "rpcs3-v0.0.43-20640-1808e241_linux64.AppImage"

    def fetch(url: str):
        assert url == "https://api.github.com/repos/RPCS3/rpcs3-binaries-linux/releases/latest"
        return {"tag_name": "build-1808e241d7b1bfb1c521e392b4c51a7d5494e9ca", "name": "0.0.43-20640",
                "published_at": "2026-11-19T11:31:50Z",
                "assets": [{"name": name, "digest": "sha256:" + "ab" * 32, "size": 83306630,
                            "browser_download_url": f"https://github.com/RPCS3/rpcs3-binaries-linux/releases/download/"
                                                    f"build-1808e241d7b1bfb1c521e392b4c51a7d5494e9ca/{name}"}]}
    found = emulator.available(fetch)
    assert [(b.version, b.published, b.size) for b in found] == [("0.0.43-20640", "2026-11-19", 83306630)]
    assert emulator.available(lambda url: {"tag_name": "build-x", "assets": []}) == []

    def offline(url: str):
        raise urllib.error.URLError("no network")
    with pytest.raises(builds.BuildError):
        emulator.available(offline)
    assert emulator._pick({}, {"name": emulator.ASSET}) == emulator.VERSION       # the pin reads the same way
