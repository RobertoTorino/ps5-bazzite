<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

![Status: Beta](https://img.shields.io/badge/status-Beta-17b6a7)
[![CI](https://github.com/RobertoTorino/ps5-bazzite/actions/workflows/ci.yml/badge.svg)](https://github.com/RobertoTorino/ps5-bazzite/actions/workflows/ci.yml)
[![License: GPL-3.0-or-later](https://img.shields.io/badge/license-GPL--3.0--or--later-blue)](LICENSE)

# Nexus Improvements for PS5

Nexus Improvements for PS5 keeps the issues of every app of the suite. It shows which are open, which are done and
which another suite still needs. They are in `issues.json` in this folder. Nexus Improvements is a development app.
It runs from the checkout it lives in and has no releases of its own. Start it from [Nexus Dashboard for
PS5](../dash), or with these commands:

| | Linux |
|---|---|
| Open it | `dev/improvements/run.sh` |
| Menu entry and Desktop icon | `dev/improvements/install.sh` (`--no-desktop-shortcut`, `--uninstall`, `--uninstall --purge`) |

The installer copies nothing. The entry starts the app of the checkout you installed it from.

How to use it: [Improvements in the wiki](https://robertotorino.github.io/ps5-bazzite/development/dashboard/#improvements).

## License

GPL-3.0-or-later. See [LICENSE](LICENSE).
