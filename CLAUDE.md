# CLAUDE.md

Plinkathon is a public AGPL-3.0-or-later project: a plinko board widget for subathons. Sub events come in, a ball drops on an OBS overlay, and the modified time goes **out** to whatever timer or bot the streamer already uses. Owner: Zoid.

Start with `docs/handoff.md` for status and the backlog, `docs/architecture.md` for how it fits together, and `docs/decisions.md` before changing anything structural. Cross-project standards and Zoid's standing decisions live in `E:\repos\claude-wiki`; check there before asking him something he may have answered before.

## Scope

* It is a widget, not a subathon timer. Don't add a countdown, timer state or timer UI. Timers are reached through outputs.
* One FastAPI process (a monolith) serves the overlay, dashboard, API and OBS bridge. No microservices, no database, no build step.

## Commands

Route shell commands through `rtk` (Zoid's convention): `rtk pytest -q`, `rtk git status`, `rtk ls`.

| Task | Command |
| :-- | :-- |
| Install for dev | `pip install -e ".[dev]"` |
| Tests | `rtk pytest -q` |
| Run | `python -m plinkathon` (or `.\run.ps1 -NoBrowser`) |
| Run on a scratch data dir | `$env:PLINKATHON_DATA="$env:TEMP\pk"; python -m plinkathon` |
| Look at the overlay without events | open `/overlay?demo&bg` |

The daily driver is Windows. Ship scripts as PowerShell (5.1 compatible: no `??`, no `?:`), keep `run.sh` working too.

## Conventions

* **camelCase everywhere**, including Python functions, variables, JSON keys and Pydantic fields. Classes are PascalCase. Module file names stay single lowercase words.
* **No em dashes and no horizontal rules** in code, comments, docs or UI copy. Use commas, colons or parentheses.
* UI copy is sentence case, plain verbs, no all-caps labels, no exclamation marks except the jackpot banner. Errors say what happened and what to do.
* Every source file starts with `SPDX-License-Identifier: AGPL-3.0-or-later` in its comment syntax.
* Frontend is plain HTML, CSS and JS in `plinkathon/static`. No frameworks, no bundler, no CDN. The overlay must run in OBS 30's browser (Chromium 103): avoid `color-mix()`, CSS nesting, `:has()` and other post-103 features in `overlay.*`. The dashboard runs in a normal browser and can be more modern.
* Settings are defined once, in `plinkathon/config.py`. The dashboard renders the schema, so a new `Field(title=..., description=...)` gets a form input for free. Use widget hints (`duration`, `color`, `secret`, `template`, `objectList`, ...) and `labels(...)` for friendly dropdown names. Don't hand-build settings forms.
* Keep `tuning` in `overlay.js` as the single home for animation feel constants.

## Invariants (tests cover most of these, keep it that way)

1. **The server decides every result.** Overlays only animate what `/ws` tells them. Never roll randomness in the browser except in `?demo`.
2. **A result is rolled when the ball is queued** and persisted in `queue.json`. Restarts replay the same result.
3. **Nothing launches until the widget is shown.** `Engine.updatePresence` gates `launchReady`; entrance time comes from `AnimationSettings.entranceTotalMs()`.
4. **`/ws` is public and read only.** It carries no secrets, URLs or delivery error text (`Engine.publicEntry`). Delivery details need the token via `/api/results`.
5. **Every write endpoint uses `requireAuth`**, GET hooks use `requireToken`, and cross-site Origins are refused. New endpoints follow the same pattern.
6. **Outputs never raise.** `OutputDispatcher.deliver` always returns a record. Template values are escaped for where they land (`json`, `url`, `none`).
7. **Fonts and sounds are local.** The overlay makes no third-party requests.

## Testing

* `tests/test_core.py`: pure logic (odds, intake, templates, presence with a `FakeClock`).
* `tests/test_api.py`: through FastAPI with `httpx.MockTransport` standing in for downstream systems (`Receiver` in `conftest.py`).
* `tests/test_obs.py`: a fake obs-websocket v5 server.
* Add a test with every behaviour change. Visual changes: run the app and screenshot `/overlay?bg` and `/dashboard` (Playwright works) before calling it done.

## Done means

Tests pass, no em dashes (`rtk grep -rnP "\x{2014}" .` finds nothing outside the license and fonts), docs updated (`README.md` for users, `docs/` for maintainers), `docs/handoff.md` status refreshed, and anything not verified is listed as such.
