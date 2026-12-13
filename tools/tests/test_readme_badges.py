# SPDX-License-Identifier: GPL-3.0-or-later
"""Every README's badges (owner, 28-10-2026: every README gets a beta, a workflow status and a license badge at the
top): above its title, the Beta badge in its system's color (a design per system: the suite's purple, the
development apps' Nexus teal), the CI workflow, and its license as its SPDX line and its LICENSE say. Last, the
platform: the device and the system, in the suite's color (owner, 29-11-2026). The development apps are Nexus's and
have no platform badge."""

from __future__ import annotations

import os
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SUITE = "8b4fd8"                # the Bazzite design's purple
NEXUS = "17b6a7"                # the development apps (dev/) take Nexus's design
PLATFORM = "![Platform: PS5 · Bazzite](https://img.shields.io/badge/platform-PS5%20%C2%B7%20Bazzite-8b4fd8)"
# The first line of a LICENSE file, and the SPDX identifiers it may stand for
FAMILIES = {"GNU GENERAL PUBLIC LICENSE Version 3": ("GPL-3.0-only", "GPL-3.0-or-later"),
            "GNU AFFERO GENERAL PUBLIC LICENSE Version 3": ("AGPL-3.0-only", "AGPL-3.0-or-later"),
            "GNU GENERAL PUBLIC LICENSE Version 2": ("GPL-2.0-only", "GPL-2.0-or-later"),
            "MIT License": ("MIT",)}
LICENSE_BADGE = re.compile(r"^\[!\[License: (\S+)\]\(https://img\.shields\.io/badge/license-(\S+)-blue\)\]\((\S+)\)$")
CI_BADGE = re.compile(r"^\[!\[[^\]]+\]\(https://github\.com/RobertoTorino/ps5-bazzite/actions/workflows/([\w.-]+)/badge\.svg\)\]"
                      r"\(https://github\.com/RobertoTorino/ps5-bazzite/actions/workflows/([\w.-]+)\)$")


THIRD_PARTY = ("tools/text_check/styles/",)       # the text tool's pinned Vale styles: their makers' own files


def readmes() -> list[str]:
    """The suite's own READMEs: the tracked ones and the new ones git does not ignore (owner, 13-12-2026), without
    the files of others kept as they came."""
    names = subprocess.run(["git", "ls-files", "--cached", "--others", "--exclude-standard", "--", "*README.md"],
                           cwd=ROOT, capture_output=True, text=True).stdout.split()
    return [name for name in names if not name.startswith(THIRD_PARTY)]


def family(license_file: Path) -> tuple[str, ...]:
    words = " ".join(license_file.read_text(encoding="utf-8").split()[:8])
    return next(ids for start, ids in FAMILIES.items() if words.startswith(start))


def license_of(folder: Path) -> Path:
    while not (folder / "LICENSE").is_file():
        folder = folder.parent
    return folder / "LICENSE"


def test_every_readme_has_its_badges():
    names = readmes()
    assert "README.md" in names and {f"apps/{p.name}/README.md" for p in (ROOT / "apps").iterdir()} <= set(names)
    for name in names:
        path = ROOT / name
        lines = path.read_text(encoding="utf-8").split("\n")
        spdx = re.match(r"^<!-- SPDX-License-Identifier: (\S+) -->$", lines[0])
        assert spdx, f"{name}: no SPDX line first"
        top = lines[1:next(i for i, line in enumerate(lines) if line.startswith("# "))]
        badges = [line for line in top if line.strip()]
        color = NEXUS if name.startswith("dev/") else SUITE
        assert badges[0] == f"![Status: Beta](https://img.shields.io/badge/status-Beta-{color})", name
        if not name.startswith("dev/"):
            assert badges[-1] == PLATFORM, f"{name}: the platform badge last"
            badges = badges[:-1]
        workflows = [CI_BADGE.match(line) for line in badges[1:-1]]
        assert workflows and all(workflows), f"{name}: a CI badge"
        for found in workflows:
            assert found[1] == found[2] and (ROOT / ".github" / "workflows" / found[1]).is_file(), name
        assert {found[1] for found in workflows} == {"ci.yml"}, name
        badge = LICENSE_BADGE.match(badges[-1])
        assert badge, f"{name}: the license badge last"
        identifier, shield, link = badge.groups()
        license_file = license_of(path.parent)
        assert identifier == spdx[1] and identifier in family(license_file), name
        assert shield == identifier.replace("-", "--").replace("_", "__"), name
        assert link == os.path.relpath(license_file, path.parent).replace(os.sep, "/"), name
