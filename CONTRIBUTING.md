# Contributing

Thanks for helping. Plinkathon is small on purpose, so a short read of [docs/architecture.md](docs/architecture.md) and [docs/decisions.md](docs/decisions.md) goes a long way.

## Setup

```bash
pip install -e ".[dev]"
python -m pytest -q
python -m plinkathon
```

## Ground rules

* It's a widget, not a timer. Features reach timers through outputs.
* camelCase for functions, variables, JSON keys and settings fields. Classes are PascalCase.
* Settings go in `plinkathon/config.py` only; the dashboard builds itself from them.
* Plain HTML, CSS and JS. No frameworks or build step. The overlay must work in OBS 30's browser (Chromium 103).
* No third-party requests from the overlay. Fonts and sounds stay local.
* Every source file starts with an `SPDX-License-Identifier: AGPL-3.0-or-later` line.
* Add or update tests with every behaviour change. For visual changes, include a screenshot or short clip in the PR.

## Licensing

By contributing you agree your work is licensed under the GNU AGPL v3.0 or later, the same as the project.
