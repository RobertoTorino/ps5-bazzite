# SPDX-License-Identifier: GPL-3.0-or-later
"""results.py writes the test's results into one JSON file to share: the boot's files and the logs stay out."""

from __future__ import annotations

import json

from cores_threads import progress, results, share


def make_results(folder):
    (folder / "logs").mkdir(parents=True)
    (folder / "config").write_text("CORES=0 1 2 3 4 5 6 7\nROUNDS=3\nTIME=600\n")
    (folder / "runs.tsv").write_text("2026-11-24 04:35:08\tabcd1234\t1\tcontrol\t0-15\tPASS\n")
    (folder / "tools-wizard").write_text("step=4\n")
    (folder / "logs" / "r1-control.log").write_text("passed\n")
    for name in results.BOOT_FILES:
        (folder / name).write_text("boot\n")
    (folder / "mprime").mkdir()
    (folder / "mprime" / "results.txt").write_bytes(b"x")
    return folder


def test_the_file(tmp_path, monkeypatch):
    monkeypatch.setattr(results, "board_name", lambda: "ps5-1")
    folder = make_results(tmp_path / "a")
    (folder / "odd").write_bytes(b"\xff\xfe not utf-8\n")
    path = results.pack(folder, tmp_path / "out")
    assert path.name == "ps5-cores-results-ps5-1.json"
    body = json.loads(path.read_text())
    assert body["board"] == "ps5-1"
    assert sorted(body["files"]) == ["config", "odd", "runs.tsv", "tools-wizard"]
    assert body["files"]["config"].startswith("CORES=0 1 2 3 4 5 6 7\n")
    assert body["files"]["odd"].encode("utf-8", errors="surrogateescape") == b"\xff\xfe not utf-8\n"
    assert body["sha256"] == results._sha256("ps5-1", body["files"])
    assert progress.load(folder).cores == list(range(8))


def test_boot_files_and_folders_stay_out(tmp_path):
    names = [name for name, _ in results.shared_files(make_results(tmp_path / "a"))]
    assert not set(names) & results.BOOT_FILES
    assert not [name for name in names if name.startswith("logs")]           # only the results (owner, 02-12-2026)
    assert "mprime/results.txt" not in names
    assert not results.has_results(tmp_path / "empty")


def test_share_widget(tmp_path):
    file = tmp_path / "ps5-cores-results-ps5-1.json"
    argv, env = share.command(file, tmp_path / "list", {"XDG_DATA_DIRS": "/usr/share"})
    assert argv == ["plasmawindowed", share.WIDGET_ID]
    assert env["XDG_DATA_DIRS"] == f"{tmp_path / 'list'}:/usr/share"
    package = tmp_path / "list" / "plasma" / "plasmoids" / share.WIDGET_ID
    qml = (package / "contents" / "ui" / "main.qml").read_text()
    assert qml.startswith("// SPDX-License-Identifier: GPL-3.0-or-later")
    assert f'"urls": ["{file.as_uri()}"]' in qml
    assert '"mimeType": "application/json"' in qml
    # Google Drive opens in the browser, without KDE's own upload (owner, 02-12-2026).
    assert f'Qt.openUrlExternally("{share.DRIVE_URL}")' in qml
    # The window says what was done and closes a few seconds later: by then the browser has Google Drive's address
    # (owner, 02-12-2026: nothing opened, and a window that just vanished left you guessing).
    assert f"page.finish({json.dumps(share.DRIVE_DONE)})" in qml and f"page.finish({json.dumps(share.COPIED)})" in qml
    assert "interval: 5000" in qml
    assert 'if (error === 0 && page.chosen === "bluetoothplugin")' in qml      # Bluetooth's own window says it
    assert f'disabledPlugins: ["saveasplugin", "{share.DRIVE_PLUGIN}"]' in qml
    # Only Copy to clipboard and Bluetooth of KDE's list, and the app's icon in the title bar (owner, 02-12-2026).
    assert 'shown: ["clipboardplugin", "bluetoothplugin"].includes(pluginId)' in qml
    meta = json.loads((package / "metadata.json").read_text())
    assert meta["KPlugin"]["Id"] == share.WIDGET_ID
    assert meta["KPlugin"]["Icon"] == str(share.ICON_PATH) and share.ICON_PATH.is_file()
