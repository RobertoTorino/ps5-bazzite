# SPDX-License-Identifier: GPL-3.0-or-later
"""tools/move_pin.py on a fake GitHub, no network: what each emulator's newest build gives, a build without a
SHA-256 refused, the constants rewritten with their comments in place, and a move on a copy of an app (emulator.py,
the CHANGELOG entry, the lines that still name the old build, a dry run that writes nothing)."""

from __future__ import annotations

import hashlib
import json
import shutil
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import move_pin  # noqa: E402

SHA = "ab" * 32
COMMIT = "60622f44f12250c49d55bb719a1321cb48d8438e"


def github(answers: dict):
    def get(url: str) -> bytes:
        for end, answer in answers.items():
            if url.endswith(end):
                return json.dumps(answer).encode()
        raise move_pin.CheckError(f"{url}: GitHub answered 404")
    return get


def asset(name: str, size: int = 43005161, digest: str | None = "sha256:" + SHA) -> dict:
    return {"name": name, "size": size, "digest": digest}


def kyty_release(version: str = "2026-12-09-abcdef0", **how) -> dict:
    return {"tag_name": f"KytyPS5-Native-{version}", "published_at": "2026-12-09T11:02:15Z",
            "assets": [asset(f"KytyPS5-Native-{version}-Decky.zip", 45187),
                       asset(f"KytyPS5-Native-{version}-Linux-x86_64.tar.gz", **how)]}


def pin(name: str) -> dict:
    return move_pin.constants(move_pin.PINS[name][1])


def test_kytyps5_takes_the_latest_release_with_what_github_publishes():
    found = move_pin.newest_kytyps5(pin("kytyps5"), github({"/releases/latest": kyty_release()}))
    assert found.label == "2026-12-09-abcdef0"
    assert found.values == {"VERSION": "2026-12-09-abcdef0", "SHA256": SHA, "SIZE_MB": 41, "PUBLISHED": "2026-12-09"}


@pytest.mark.parametrize("release, said", [
    (kyty_release(digest=None), "published without a SHA-256"),
    ({"tag_name": "KytyPS5-Native-2026-12-09-abcdef0", "assets": []}, "has no KytyPS5-Native-2026-12-09-abcdef0-"),
    ({"tag_name": "nightly-2026-12-09-abcdef0", "assets": []}, "not a KytyPS5-Native-<version>")])
def test_a_build_that_cannot_be_checked_is_refused(release, said):
    with pytest.raises(move_pin.CheckError, match=said):
        move_pin.newest_kytyps5(pin("kytyps5"), github({"/releases/latest": release}))


def test_rpcs3_reads_the_build_from_the_latest_binaries_release():
    release = {"tag_name": "build-" + COMMIT, "name": "0.0.44-20684", "published_at": "2026-12-03T14:05:32Z",
               "assets": [asset("rpcs3-v0.0.44-20684-60622f44_linux64.AppImage", 83008882)]}
    found = move_pin.newest_rpcs3(pin("rpcs3"), github({"rpcs3-binaries-linux/releases/latest": release}))
    assert found.values == {"LANDMARK": "0.0.44", "BUILD": 20684, "COMMIT": COMMIT, "SHA256": SHA, "SIZE": 83008882}
    assert (found.label, found.day) == ("0.0.44-20684", "2026-12-03")


def test_vita3k_reads_the_commit_from_the_notes_and_leaves_semver():
    release = {"tag_name": "4509", "published_at": "2026-12-03T15:09:42Z",
               "body": f"Corresponding commit: [x](https://github.com/Vita3K/Vita3K/commit/{COMMIT}) (someone)",
               "assets": [asset("Vita3K-x86_64.AppImage", 90909336), asset("Vita3K-aarch64.AppImage")]}
    found = move_pin.newest_vita3k(pin("vita3k"), github({"/releases/latest": release}))
    assert found.values == {"BUILD": 4509, "COMMIT": COMMIT, "SHA256": SHA, "SIZE": 90909336}
    assert found.label == "build 4509" and "SEMVER stays" in found.notes[0]
    release["body"] = "no commit"
    with pytest.raises(move_pin.CheckError, match="no commit in its notes"):
        move_pin.newest_vita3k(pin("vita3k"), github({"/releases/latest": release}))


def test_xenia_takes_the_tag_its_commit_and_the_time():
    release = {"tag_name": "60622f4", "target_commitish": COMMIT, "published_at": "2026-12-02T19:28:35Z",
               "assets": [asset("xenia_canary_linux.AppImage", 17086968)]}
    found = move_pin.newest_xenia(pin("xenia"), github({"/releases/latest": release}))
    assert found.values == {"BUILD": "60622f4", "COMMIT": COMMIT, "PUBLISHED": "2026-12-02T19:28:35Z",
                            "SHA256": SHA, "SIZE": 17086968}
    release["target_commitish"] = "master"
    with pytest.raises(move_pin.CheckError, match="not a build tagged"):
        move_pin.newest_xenia(pin("xenia"), github({"/releases/latest": release}))


def test_pcsx2_takes_the_highest_version_nightlies_included():
    def release(tag: str, prerelease: bool) -> dict:
        return {"tag_name": tag, "prerelease": prerelease, "published_at": "2026-12-02T22:40:19Z",
                "assets": [asset(f"pcsx2-{tag}-linux-appimage-x64-Qt.AppImage", 60590584)]}
    releases = [release("v2.9.207", True), release("v2.9.208", True), release("v2.8.2", False),
                {"tag_name": "v2.9.209", "prerelease": True, "assets": []}]      # still building: no AppImage yet
    found = move_pin.newest_pcsx2(pin("pcsx2"), github({"/releases?per_page=30": releases}))
    assert found.values == {"VERSION": "2.9.208", "SHA256": SHA, "SIZE": 60590584}


def test_ppsspp_and_shadps4():
    ppsspp = {"tag_name": "v1.21", "published_at": "2027-01-02T00:00:00Z",
              "assets": [asset("PPSSPP-v1.21-anylinux-x86_64.AppImage", 50000000)]}
    assert move_pin.newest_ppsspp(pin("ppsspp"), github({"/releases/latest": ppsspp})).values["VERSION"] == "1.21"
    nightly = {"tag_name": "Pre-release-shadPS4-2026-12-02-e771049" + "0" * 33, "prerelease": True,
               "name": "Pre-release-shadPS4-2026-12-02-e771049", "published_at": "2026-12-02T15:00:00Z",
               "assets": [asset("shadps4-win64-sdl-2026-12-02-e771049.zip"),
                          asset("shadps4-linux-sdl-2026-12-02-e771049.zip", 35 << 20)]}
    stable = {"tag_name": "v.0.21.0", "prerelease": False, "assets": []}
    found = move_pin.newest_shadps4(pin("shadps4"), github({"/releases?per_page=30": [nightly, stable]}))
    assert found.values == {"VERSION": "2026-12-02-e771049", "TAG": nightly["tag_name"],
                            "ASSET": "shadps4-linux-sdl-2026-12-02-e771049.zip", "SHA256": SHA, "SIZE_MB": 35,
                            "NAME": nightly["name"], "PUBLISHED": "2026-12-02"}


def test_rewrite_keeps_the_comments_in_their_column_and_sets_the_day():
    text = ('BUILD = 4464                            # counted\n'
            'VERSION = str(BUILD)                    # follows\n'
            'SHA256 = "aa"\n\n'
            'def other():\n    return "2026-01-01"\n\n'
            'def tested():\n    return Build(VERSION, "2026-11-28", SHA256)\n\n'
            'def later():\n    return "2026-02-02"\n')
    new = move_pin.rewrite(text, {"BUILD": 4509, "SHA256": "bb"}, "2026-12-03")
    assert new == text.replace("4464", "4509").replace('"aa"', '"bb"').replace("2026-11-28", "2026-12-03")
    wide = move_pin.rewrite('NAME = "a"  # why\n', {"NAME": "a longer one"})
    assert wide == 'NAME = "a longer one"  # why\n'
    with pytest.raises(move_pin.CheckError, match="VERSION is written 0 times"):
        move_pin.rewrite(text, {"VERSION": "1"})


@pytest.mark.parametrize("name", list(move_pin.PINS))
def test_every_apps_constants_can_be_rewritten(name):
    """Each emulator.py still has the constants its newest build sets, as plain values, and rewriting them with the
    values they have changes nothing."""
    path = move_pin.PINS[name][1]
    values = move_pin.constants(path)
    names = {"kytyps5": ("VERSION", "SHA256", "SIZE_MB", "PUBLISHED"), "ppsspp": ("VERSION", "SHA256", "SIZE"),
             "pcsx2": ("VERSION", "SHA256", "SIZE"), "rpcs3": ("LANDMARK", "BUILD", "COMMIT", "SHA256", "SIZE"),
             "vita3k": ("BUILD", "COMMIT", "SHA256", "SIZE"),
             "xenia": ("BUILD", "COMMIT", "PUBLISHED", "SHA256", "SIZE"),
             "shadps4": ("VERSION", "TAG", "ASSET", "SHA256", "SIZE_MB", "NAME", "PUBLISHED")}[name]
    text = path.read_text(encoding="utf-8")
    assert move_pin.rewrite(text, {n: values[n] for n in names}) == text
    assert move_pin.PINS[name][2] in values


def kyty_copy(tmp_path: Path) -> Path:
    """A suite with only the KytyPS5 app's emulator.py, CHANGELOG and one test in it."""
    source = move_pin.PINS["kytyps5"][1]
    package = tmp_path / "apps" / "kytyps5" / "kytyps5_manager"
    package.mkdir(parents=True)
    shutil.copy(source, package / "emulator.py")
    old = move_pin.constants(source)["VERSION"]
    (package.parent / "CHANGELOG").write_text("Changelog: 01-12-2026 10:00:00\n\nRelease 0.1.0.\n", encoding="utf-8")
    (package.parent / "tests").mkdir()
    (package.parent / "tests" / "test_x.py").write_text(f'FOLDER = "{old}"\n', encoding="utf-8")
    return package / "emulator.py"


def test_move_writes_the_pin_and_the_changelog_and_names_what_is_left(tmp_path, capsys):
    path = kyty_copy(tmp_path)
    old = move_pin.constants(path)["VERSION"]
    get = github({"/releases/latest": kyty_release()})
    assert move_pin.move("kytyps5", get, dry_run=True, path=path) is True
    assert move_pin.constants(path)["VERSION"] == old                           # a dry run writes nothing
    assert "would move to 2026-12-09-abcdef0" in capsys.readouterr().out

    assert move_pin.move("kytyps5", get, path=path, stamp="09-12-2026 12:00:00") is True
    values = move_pin.constants(path)
    assert (values["VERSION"], values["SHA256"], values["PUBLISHED"]) == ("2026-12-09-abcdef0", SHA, "2026-12-09")
    assert (path.parent.parent / "CHANGELOG").read_text(encoding="utf-8") == (
        "Changelog: 09-12-2026 12:00:00\n\n"
        f"Added. Install puts in KytyPS5-Native 2026-12-09-abcdef0, where it put in {old}. Not tried on a board yet."
        "\n\nChangelog: 01-12-2026 10:00:00\n\nRelease 0.1.0.\n")
    out = capsys.readouterr().out
    assert f"Still naming {old}" in out and "apps/kytyps5/tests/test_x.py:1:" in out

    assert move_pin.move("kytyps5", get, path=path) is False                    # on it now: nothing to do
    assert "the pin is on it" in capsys.readouterr().out


def test_main_needs_known_names(capsys):
    assert move_pin.main([]) == 2 and move_pin.main(["nintendo"]) == 2
    assert "Unknown: nintendo." in capsys.readouterr().err


# --- PS Remote Play's FFmpeg ----------------------------------------------------------------------------------------

FFMPEG_TAGS = [{"ref": f"refs/tags/n{v}"} for v in ("7.1.5", "7.1.6", "7.1.10", "9.1", "8.0.1")] + [
    {"ref": "refs/tags/n7.2-dev"}]
TARBALL = b"ffmpeg 7.1.10 sources"


def ffmpeg_get(url: str) -> bytes:
    if url == move_pin.FFMPEG_TAGS:
        return json.dumps(FFMPEG_TAGS).encode()
    return {move_pin.FFMPEG_TARBALL.format(version="7.1.10"): TARBALL, move_pin.FFMPEG_KEY: b"key",
            move_pin.FFMPEG_TARBALL.format(version="7.1.10") + ".asc": b"signature"}[url]


def ffmpeg_copy(tmp_path: Path) -> tuple[Path, Path]:
    """PS Remote Play's build.sh and build.rs, copied into a suite of their own, with its CHANGELOG."""
    native = tmp_path / "apps" / "remoteplay" / "native"
    (native / "ffmpeg").mkdir(parents=True)
    shutil.copy(move_pin.FFMPEG_BUILD, native / "ffmpeg" / "build.sh")
    shutil.copy(move_pin.FFMPEG_RS, native / "build.rs")
    (native.parent / "CHANGELOG").write_text("Changelog: 01-12-2026 10:00:00\n\nRelease 0.1.0.\n", encoding="utf-8")
    return native / "ffmpeg" / "build.sh", native / "build.rs"


def test_ffmpeg_stays_on_its_branch():
    get = lambda url: json.dumps(FFMPEG_TAGS).encode()                          # noqa: E731
    assert move_pin.newest_ffmpeg("7.1.5", get) == "7.1.10"                     # by number, not as text
    assert move_pin.newest_ffmpeg("8.0", get) == "8.0.1"
    with pytest.raises(move_pin.CheckError, match="no release tag on the 6.1 branch"):
        move_pin.newest_ffmpeg("6.1.2", get)


def test_signed_by_reads_the_good_signatures_only():
    status = ("[GNUPG:] NEWSIG\n[GNUPG:] GOODSIG B4322F04D67658D8 FFmpeg release signing key\n"
              f"[GNUPG:] VALIDSIG {'A' * 40} 2026-12-01 1796161123 0 4 0 1 10 00 {move_pin.FFMPEG_FINGERPRINT}\n")
    assert move_pin.signed_by(status) == {"A" * 40, move_pin.FFMPEG_FINGERPRINT}
    assert move_pin.signed_by("[GNUPG:] BADSIG B4322F04D67658D8 FFmpeg release signing key\n") == set()


def test_a_tarball_whose_signature_fails_is_not_pinned(tmp_path):
    build, rs = ffmpeg_copy(tmp_path)
    before = build.read_text(encoding="utf-8"), rs.read_text(encoding="utf-8")

    def refuse(data: bytes, signature: bytes, key: bytes) -> None:
        raise move_pin.CheckError("the tarball has no good signature by FFmpeg's release key")
    with pytest.raises(move_pin.CheckError, match="no good signature"):
        move_pin.move_ffmpeg(ffmpeg_get, build=build, rs=rs, verify=refuse)
    assert (build.read_text(encoding="utf-8"), rs.read_text(encoding="utf-8")) == before
    assert "Release 0.1.0." in (build.parents[2] / "CHANGELOG").read_text(encoding="utf-8").split("\n\n")[1]


def test_move_ffmpeg_writes_both_files_and_the_changelog(tmp_path, capsys):
    build, rs = ffmpeg_copy(tmp_path)
    old = move_pin.shell_constants(build.read_text(encoding="utf-8"))["FFMPEG_VERSION"]
    checked: list[tuple[bytes, bytes, bytes]] = []
    verify = lambda *args: checked.append(args)                                 # noqa: E731
    assert move_pin.move_ffmpeg(ffmpeg_get, dry_run=True, build=build, rs=rs, verify=verify) is True
    assert not checked and old in build.read_text(encoding="utf-8")             # a dry run neither downloads nor writes
    assert "would move to 7.1.10" in capsys.readouterr().out

    assert move_pin.move_ffmpeg(ffmpeg_get, build=build, rs=rs, stamp="13-12-2026 12:00:00", verify=verify) is True
    assert checked == [(TARBALL, b"signature", b"key")]
    text = build.read_text(encoding="utf-8")
    sha = hashlib.sha256(TARBALL).hexdigest()
    assert move_pin.shell_constants(text)["FFMPEG_VERSION"] == "7.1.10"
    line = next(line for line in text.splitlines() if line.startswith("FFMPEG_SHA256="))
    original = next(line for line in move_pin.FFMPEG_BUILD.read_text(encoding="utf-8").splitlines()
                    if line.startswith("FFMPEG_SHA256="))
    assert line == f"FFMPEG_SHA256={sha}     # signature checked 13-12-2026" and line.index("#") == original.index("#")
    assert 'const FFMPEG_VERSION: &str = "7.1.10";' in rs.read_text(encoding="utf-8")
    assert (build.parents[2] / "CHANGELOG").read_text(encoding="utf-8").startswith(
        "Changelog: 13-12-2026 12:00:00\n\nFixed. The video decoder is built from FFmpeg 7.1.10, where it was built "
        f"from {old}. The tarball's signature was checked against FFmpeg's release key. Not tried on a board yet.\n\n")

    assert move_pin.move_ffmpeg(ffmpeg_get, build=build, rs=rs, verify=verify) is False   # on it now
    assert "the pin is on it" in capsys.readouterr().out


def test_gpg_starts_no_agent_and_never_waits_forever(monkeypatch):
    """gpg can wait forever for the gpg-agent it starts."""
    asked = []

    def run(command, **how):
        asked.append((command, how["stdin"]))
        if "--verify" in command:
            raise move_pin.subprocess.TimeoutExpired(command, how["timeout"])
        return move_pin.subprocess.CompletedProcess(command, 0, "", "")
    monkeypatch.setattr(move_pin.shutil, "which", lambda name: name)
    monkeypatch.setattr(move_pin.subprocess, "run", run)
    with pytest.raises(move_pin.CheckError, match="no answer in 60 seconds"):
        move_pin.verify_signature(b"tarball", b"signature", b"key")
    assert len(asked) == 2
    assert all("--no-autostart" in command and stdin == move_pin.subprocess.DEVNULL for command, stdin in asked)
