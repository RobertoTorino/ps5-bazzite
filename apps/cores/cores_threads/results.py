# SPDX-License-Identifier: GPL-3.0-or-later

"""The test's results as one file, to share (owner, 27-11-2026 and 29-11-2026). The file is one plain JSON text file
with the board's name, every result file's text under its name, and the sha256 of all that. Its name carries the
board's computer name, as ps5-cores-results-ps5-1.json. The files tied to one boot and the logs stay out
(BOOT_FILES, owner, 02-12-2026). No Qt here."""

from __future__ import annotations

import hashlib
import json
import os
import socket
from pathlib import Path

from . import progress

FILE_PREFIX = "ps5-cores-results"
SUFFIX = ".json"
MIME = "application/json"
BOOT_FILES = {"pending", "lastboot"}       # an attempt, a boot: meaningless after a restart


def board_name() -> str:
    """The computer name, which tells the boards apart (owner, 29-11-2026)."""
    return socket.gethostname() or "board"


def file_name() -> str:
    return f"{FILE_PREFIX}-{board_name()}{SUFFIX}"


def shared_files(folder: Path | None = None) -> list[tuple[str, Path]]:
    """(name in the file, path) of every result: the folder's own files. The logs, other folders and the boot's
    files stay out (owner, 02-12-2026: only the results)."""
    folder = folder or progress.state_dir()
    try:
        entries = sorted(folder.iterdir())
    except OSError:
        return []
    return [(path.name, path) for path in entries
            if path.is_file() and not path.is_symlink() and path.name not in BOOT_FILES]


def has_results(folder: Path | None = None) -> bool:
    return bool(shared_files(folder))


def share_dir() -> Path:
    """Where the file to share is made. It stays there until the next share, so a slow upload can still read it."""
    return Path(os.environ.get("XDG_CACHE_HOME") or (Path.home() / ".cache")) / "ps5-cores" / "share"


def _text(body: bytes) -> str:
    """A result file as JSON text. A byte that is not UTF-8 survives the trip as an escaped surrogate."""
    return body.decode("utf-8", errors="surrogateescape")


def _sha256(board: str, files: dict[str, str]) -> str:
    """The sha256 of the board's name and every file, in one fixed form."""
    plain = json.dumps({"board": board, "files": files}, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(plain.encode()).hexdigest()


def pack(folder: Path | None = None, out_dir: Path | None = None) -> Path:
    """Writes the results file and returns its path."""
    out_dir = out_dir or share_dir()
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / file_name()
    board = board_name()
    files = {name: _text(src.read_bytes()) for name, src in shared_files(folder)}
    body = {"board": board, "files": files, "sha256": _sha256(board, files)}
    path.write_text(json.dumps(body, indent=2) + "\n")
    return path
