# Handoff

Status as of 2026-12-08, version 0.2.0. Built in a Claude chat session, staged into a local folder for Claude Code to take over.

## What exists

A working plinko widget: event intake with gift grouping, server-rolled results, crash-safe queue, high-fidelity canvas overlay with configurable entrance and exit animations, synthesized sound, jackpot effects, templated HTTP outputs with retries, signing, delivery tracking and resend, obs-websocket v5 integration, a schema-driven dashboard with live preview of unsaved settings, themes, import and export, AGPL licensing and public-repo files.

## Verified

| What | How |
| :-- | :-- |
| Core logic | 41 pytest tests: odds, paths, intake, gift grouping, bomb suppression, templates and escaping, signing, presence state machine with a fake clock, queue persistence |
| API end to end | TestClient with `httpx.MockTransport` as the downstream timer: delivery, failure, resend, pass-through, queue overflow, auth, cross-site refusal, theme path safety |
| obs-websocket v5 auth and requests | against a fake obs-websocket server (`tests/test_obs.py`) |
| Real HTTP delivery and HMAC | live run with `examples/webhookReceiver.py` verifying signatures and totalling seconds |
| Overlay and dashboard rendering | Playwright in headless Chrome: entrance, balls with name tags and batch badges, jackpot (banner, flash, confetti), exit, every settings tab, live preview of an unsaved theme, Send test on a failing output. No console errors |
| Docker | Built and run under WSL on 2026-12-08 with `docker run` flags matching the compose file: healthy in 5 seconds, uid 10001, read-only root, `/data` writable, unauthenticated `POST /api/events` gets 401. `docker compose up` itself was not run |
| Windows test run | All 41 tests pass on Windows with Python 3.13 (2026-12-08) |
| Packaging | `pip wheel .` includes static files, fonts, themes and `License-Expression: AGPL-3.0-or-later` |

## Not verified yet

These need a real Windows streaming PC. Do them first.

1. **OBS itself.** Browser source in OBS 30 and 31: Web Animations, canvas, Web Audio autoplay with "Control audio via OBS", transparent background. Check the overlay costs near zero CPU when idle (the render loop skips idle frames).
2. **obs-websocket against real OBS:** password auth, `SetInputSettings` on GDI+ and FreeType text, `TriggerMediaInputAction`, `BroadcastCustomEvent`.
3. **Streamer.bot.** Inbound: confirm the trigger variable names in the README (`%user%`, `%tier%`, `%gifts%`, `%fromGiftBomb%`). Outbound: confirm the HTTP server's DoAction endpoint, port and body shape used by the Streamer.bot preset (`POST http://127.0.0.1:7474/DoAction`, `{"action":{"name":...},"args":{...}}`).
4. **Windows scripts:** `run.bat` and `run.ps1` on Windows PowerShell 5.1 and PowerShell 7, from a fresh clone with no `.venv`.

## First steps for Claude Code

0. **Check that `.github/` exists.** It holds CI (`workflows/tests.yml`: tests on Windows and Ubuntu, plus em dash and SPDX checks), issue forms, the PR template and Dependabot. Remote tools can't write into `.github`, so Zoid adds it by unzipping `plinkathon-github-files.zip` into the repo root. If it's missing, ask him for it rather than recreating it from memory.
1. The public repo is at `thezoid/plinkathon` since 2026-12-08. Changes to `main` go through pull requests. Add the CI checks to the `protect main` ruleset once `.github/` is in.
2. Work through "Not verified yet", fix what breaks, record results here.

## Backlog

Ordered. Each item lists what done looks like.

### P0, before announcing

* **Real-world verification** (the list above). Done: every item checked on Windows with OBS 31 and current Streamer.bot, findings fixed, README examples corrected.
* **Screenshots and a short clip for the README.** Done: `docs/media/` has an overlay GIF (entrance, drops, jackpot, exit) and a dashboard screenshot, linked from the README.
* **Release workflow.** Done: tagging `v*` builds the wheel in CI and attaches it to a GitHub release with notes.

### P1, animation depth

Zoid asked for high-fidelity, fully configurable animations. The entrance and exit system, board effects and timeline are in. Next:

* **Per-event entrances.** Bigger events get bigger moments: e.g. gift bombs over N use a different entrance, a longer pause and a "incoming" banner. Done: settings for an alternate sequence with a threshold, tests for which sequence the server picks, timeline shows both.
* **Attract mode.** While shown but idle (during the hold), an occasional ghost ball rolls so the widget never looks frozen. Done: toggle plus interval, no effect on results or outputs.
* **Per-slot effects.** Each slot can pick its own landing sound, confetti and floater color. Done: new optional fields on `PlinkoSlot`, slot table shows them in an expandable row.
* **Sound packs.** Optional audio files in `data/sounds` that replace the synthesized tick, land and jackpot sounds, with per-sound volume. Done: dashboard lists found files, falls back to synth when missing.
* **Custom keyframes.** Advanced users paste Web Animations keyframes (JSON) as a custom entrance or exit. Done: validated server side, preview replays it, invalid JSON is refused with a clear message.
* **Camera moments.** On a jackpot, a short zoom toward the winning slot. Done: toggle, respects reduced motion.

### P1, integrations

* **Output presets for popular timers** that have a local or web API. Research which do, add presets with verified request shapes. Done: each preset tested against the real product or its documented API.
* **Native Twitch EventSub intake** (optional) so a bot isn't required for subs. Keep it a plain input source: it creates `InboundEvent`s and nothing else. Done: OAuth device flow, token stored in settings as a secret, reconnects, tests with recorded payloads.
* **YouTube memberships and Kick subs** through the same input-source shape.

### P2

* Multiple boards (profiles) chosen per event type or by a field on the event.
* Dashboard accessibility pass with a screen reader, plus keyboard-only run-through.
* Translations for dashboard copy (overlay text is already configurable).
* Optional rate limit on `/api/events` and `/api/hook` for setups exposed beyond localhost.
* Prune or rotate `results.jsonl` (it grows forever; at ~300 bytes a result that is fine for years, but offer a "clear history" with a backup).

## Staging notes

* `plinkathon/static/favicon.svg` picked up an embedded content-credentials (C2PA) metadata block when it was written to this PC. It renders the same. Leave it, or replace it with the plain 571-byte version if size matters.

## Known limitations

* An overlay that connects while a ball is mid-air won't animate that ball (it still gets the result in the list).
* Changing the slot count while balls are queued: queued balls keep their rolled result, and overlays skip animating any whose path no longer fits the board.
* `results.jsonl` is replayed fully on start. Fine for a long time, see P2.
* The dashboard asks for the token in a browser on another machine (and in Docker, where requests don't come from 127.0.0.1). That's by design.
