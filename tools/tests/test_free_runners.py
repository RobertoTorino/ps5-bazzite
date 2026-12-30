# SPDX-License-Identifier: GPL-3.0-or-later
"""Every job runs on a standard runner of GitHub, which is free in a public repository (owner, 27-12-2026: CodeQL has to
be free). A larger runner costs money there too."""

from __future__ import annotations

import re
from pathlib import Path

WORKFLOWS = Path(__file__).resolve().parents[2] / ".github" / "workflows"
FREE = {"ubuntu-latest"}


def test_every_job_runs_on_a_free_runner():
    runners = {(path.name, name.strip()) for path in WORKFLOWS.glob("*.yml")
               for name in re.findall(r"^ +runs-on:([^#\n]*)", path.read_text(encoding="utf-8"), re.MULTILINE)}
    assert ("codeql.yml", "ubuntu-latest") in runners
    assert not {runner for runner in runners if runner[1] not in FREE}


def test_codeql_does_not_run_in_a_private_repository():
    assert "!github.event.repository.private" in (WORKFLOWS / "codeql.yml").read_text(encoding="utf-8")
