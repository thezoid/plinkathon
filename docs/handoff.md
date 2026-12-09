# Handoff

Status as of 2026-12-09, version 0.2.0 (phase 3 and phase 4 changes are the v0.3 work and the version number has not been bumped). Phase 1 of the roadmap in `.planning/` (foundations and the Windows download) is done and checked on the test PC. Phases 3 (slot effects and sound packs) and 4 (bigger moments) are done in code and checked in headless Chromium and the frozen exe, not in real OBS. Everything else is as "Not verified yet" lists. Built in a Claude chat session, staged into a local folder for Claude Code to take over, then extended phase by phase.

## What exists

A working plinko widget: event intake with gift grouping, server-rolled results, crash-safe queue, high-fidelity canvas overlay with configurable entrance and exit animations, synthesized sound, jackpot effects, templated HTTP outputs with retries, signing, delivery tracking and resend, obs-websocket v5 integration, a schema-driven dashboard with live preview of unsaved settings, themes, import and export, AGPL licensing and public-repo files.

Phase 3 added sound files and per-slot effects. The streamer's own WAV and Ogg files in `data/sounds` replace the synthesized tick, landing and jackpot sounds, each with its own volume, picked on the Look tab with a Play sound button (`plinkathon/sounds.py`, `filenames.py`, `static/sound.js`, `static/soundfield.js`). Each slot can have its own landing sound, a confetti choice (Auto, Always, Never) and a number color, set in the slot table's Show effects row and looked up when the ball lands (`static/landing.js`, `static/slotdetail.js`). The scripted browser checks are `tests/checkSounds.py`, `checkSlotEffects.py`, `checkSoundsDashboard.py` and `checkSlotTable.py`, built on `tests/checkHarness.py`. Decision 17 in `docs/decisions.md` records the `/sounds/{name}` route and its provisional public access.

Phase 4 added bigger moments. An event with at least `bigEventAt` subs (a gift batch counts every sub, custom events never count) gets a big entrance, a longer pause and an incoming banner, chosen by the server through one resolver (`AnimationSettings.sequence`, `plinkathon/moments.py`, `static/moments.js`). Ghost balls are server-sent faint balls while the widget is up and idle (`attract` message). A jackpot can zoom toward its slot inside a clipping `.boardView`. Streamers can paste custom entrance and exit keyframes, validated by `plinkathon/keyframes.py` on every path, with a check line in the dashboard (`static/keyframefield.js`, `POST /api/keyframes/check`) and a second timeline row and Play big entrance (`static/timeline.js`). The overlay's render loop now stops when nothing moves. The scripted browser checks are `tests/checkMoments.py`, `checkGhosts.py`, `checkMomentsDashboard.py` (with `checkMomentsKeyframes.py`), `checkZoom.py` and `checkIdle.py`. Decisions 18 and 19 in `docs/decisions.md` record the server-chosen ghost paths and the keyframe check route, both provisional.

## Verified

Results that name a commit were run on the test PC at that commit. After `b8d68c9`, phase 1 changed code only for the review fixes (the port is held from the start-up check into uvicorn, a bad `PLINKATHON_PORT` message, the import of a bad outputs list, Ctrl+C and failed-start exit codes, `::` matching the OS default, build and test checks). The rows that name `5a6b2db` were run again after the last of those fixes.

| What | How |
| :-- | :-- |
| Core logic | 116 pytest tests (41 at the start of phase 1): odds, peg paths, intake, gift grouping, bomb suppression, templates and escaping, signing, presence state machine with a fake clock, queue persistence, local trust, schema-derived secrets, data folder choice, port and folder checks, two copies started at the same moment run start-up once, Ctrl+C after start exits 0 with no traceback (a real process), and a start that never finished exits 3 |
| API end to end | TestClient with `httpx.MockTransport` as the downstream timer: delivery, failure, resend, pass-through, queue overflow, auth, cross-site refusal, theme path safety |
| obs-websocket v5 auth and requests | against a fake obs-websocket server (`tests/test_obs.py`) |
| Real HTTP delivery and HMAC | live run with `examples/webhookReceiver.py` verifying signatures and totalling seconds |
| Overlay and dashboard rendering | Playwright in headless Chrome: entrance, balls with name tags and batch badges, jackpot (banner, flash, confetti), exit, every settings tab, live preview of an unsaved theme, Send test on a failing output. No console errors |
| Docker | Built and run under WSL on 2026-12-08 with `docker run` flags matching the compose file: healthy in 5 seconds, uid 10001, read-only root, `/data` writable, unauthenticated `POST /api/events` gets 401. Run again at the end of phase 1 on commit `b8d68c9` (build, health, 401 without a token, image and container removed). `docker compose up` itself was not run |
| Windows test run | Of 116 tests, 115 pass on Windows with Python 3.13.13 and 1 skips: the real dual-stack socket check only runs off Windows (2026-12-09, last run at commit `69274f0`) |
| Local trust | In process (`tests/test_trust.py`: each way to fail the four conditions, and that a token still works) and through a real uvicorn process (`testRealServerJudgesEachRequest`, with `FORWARDED_ALLOW_IPS=*`, which checks that each request on a kept-open connection is judged on its own; `testMainHandsUvicornTheAppWithProxyHeadersOff` is what guards `proxy_headers=False`). The zip's exe answers 200 for a plain request and 401 with `X-Forwarded-For` (smoke test) |
| Data folder | `tests/test_paths.py` for the order and for a real process that keeps every file in one folder. The exe, from another folder with Python off `PATH`: `PLINKATHON_DATA`, a `data` folder next to it, and `%LOCALAPPDATA%\Plinkathon` each land where `docs/decisions.md` entry 13 says, and the real `%LOCALAPPDATA%\Plinkathon` stayed absent (smoke test) |
| Settings export and import | `python tests/checkExport.py` in headless Chromium: export keeps header names and the URL, leaves out secrets and header values, warns about keys; import works without header values; an outputs list that is not a list, or has no objects in it, is refused and the current outputs stay; no page errors |
| Windows zip | `packaging\smokeTest.ps1 -Build` on this PC at commit `69274f0`, from a clean tree: zip built with PyInstaller 6.22.3 on Python 3.13.13, 35 checks pass in Windows PowerShell 5.1.26100.9818 and in PowerShell 7.6.10. The exe starts with Python removed from `PATH` and serves `/api/health`, `/overlay`, `/static/overlay.js` and `/themes/neon.css`. A second copy on the same port exits 1. The zip holds the license, `SOURCE.txt`, `THIRD_PARTY_NOTICES.txt` and `START-HERE.txt` |
| Run scripts | `packaging\checkRunScripts.ps1`, one fresh clone per script, no `.venv`, started from another folder, at commit `5a6b2db`. Windows PowerShell 5.1.26100.9818: run.ps1 ok in 34 s, run.bat ok in 25 s, data in the clone. PowerShell 7.6.10: run.ps1 ok in 25 s, run.bat ok in 22 s, data in the clone. The effective execution policy on this PC was RemoteSigned in both shells |
| Docker and Linux | At commit `20e2b81` (before the last Windows-only `::` change and the move of the Ctrl+C catch into `main()`), in WSL Ubuntu 24.04. Docker Engine 29.7.2 with the compose flags: `/api/health` 200, `POST /api/events` without a token 401, `docker stop` clean with exit 0. Plain Python 3.12 install: `PLINKATHON_HOST=::` answers on 127.0.0.1 and `[::1]`, SIGINT exits 0 with no traceback, a second copy exits 1 with the port message, `PLINKATHON_PORT=70000` exits 1 with the range message |
| Phase 3 tests | At commit `67a60b0` on this PC: `python -m pytest -q` gives 181 passed and 2 skipped (one skip from before phase 3, one that only runs on a case-sensitive folder). Sound file names and limits (`tests/test_sounds.py`, hostile names, device names, symlinks, wrong headers, clip length), the new settings fields, the 0.2.0 settings file loading unchanged, and clearing bad names on load. Review fixes after `67a60b0` (the WAV chunk walk, the 60 file listing cut-off, scandir and stat failures, names that are not valid text) and the dashboard fixes after them (slot detail row at 560 px, disabled button contrast, not-audio copy) were checked with `python -m pytest -q` at `01481d3`: 199 passed and 2 skipped |
| Phase 3 in a browser | At commit `67a60b0`, headless Chromium with a fake audio device against a real server: `tests/checkSounds.py` (22 lines: file playback for tick, landing and jackpot, volumes, quiet fallbacks, a flood of 200 instant results, every request on the overlay's own origin), `checkSlotEffects.py` (22: slot sounds, confetti, number colors, a color saved while a ball falls, a flood of 100 jackpots), `checkSoundsDashboard.py` (15: the Look tab, Play sound, statuses) and `checkSlotTable.py` (11: the Show effects row). No page errors. These watch which audio buffers start and at what gain, not what is heard. After the review fixes, `checkSounds.py`, `checkSlotTable.py` and `checkSoundsDashboard.py` and `checkSlotTable.py` and `checkSoundsDashboard.py` were run again at `01481d3`, with screenshots at 1280 and 560 px checked by eye for the slot detail row (`checkSlotEffects.py` was not, since no fix touched slot effects) |
| Phase 3 frozen exe | `packaging\smokeTest.ps1 -Build` at commit `67a60b0`, from a clean tree: 43 checks pass in Windows PowerShell 5.1.26100.9818, and 43 in PowerShell 7.6.10 on the same zip. The exe, with Python off `PATH`, creates `sounds` in a scratch data folder, serves a WAV dropped into it as `audio/wav`, answers 404 for a name that is not there, lists the file as usable and serves `sound.js`, `landing.js`, `soundfield.js` and `slotdetail.js`. The real `%LOCALAPPDATA%\Plinkathon` folder was unchanged. Run again at commit `01481d3` (after the review and dashboard fixes), from a clean tree, in Windows PowerShell 5.1: 43 ok, no FAIL, ending `smoke ok: plinkathon-v0.2.0-windows.zip, commit 01481d3`. The same zip passed 43 checks in PowerShell 7.6.10 too |
| Phase 4 tests | At commit `3a223ee` on this PC: `python -m pytest -q` gives 338 passed and 2 skipped. Fake-clock tests for which sequence the server picks and when a ball launches (`tests/test_moments.py`: threshold, gift batches, custom events never big, holds, restarts, Reduce motion), ghost balls never touching results, outputs, OBS or when the widget hides, the keyframe validator and every load path (`tests/test_keyframes.py`), and the check route's token and Origin rules. Review fixes after `3a223ee` (a big ball behind another ball is held, the big entrance only for the ball that falls next, ASCII-only numbers and spaces in the keyframe validator, the overlay trimming an easing name, Play exit cancelling the sample banner) were checked at `ab467eb`: 351 passed and 2 skipped, and `checkMoments.py` (34 lines), `checkMomentsDashboard.py`, `checkZoom.py`, `checkGhosts.py` and `checkIdle.py` all passed in headless Chromium. Iteration 2 fixes (no vertical tab as whitespace in any keyframe pattern, a jackpot inside a running zoom leaves it alone) were checked at `c7f0b92`: 356 passed and 2 skipped, and the same five scripts passed again. Iteration 3 fixes (blank keyframe text is empty in the dashboard as on the server, Discard reseeds the keyframe preview gate) are covered by two new lines in `checkMomentsDashboard.py`, checked at `2182aa3`: 356 passed and 2 skipped, `checkMomentsDashboard.py` (23 ok) and `checkMoments.py` (34 ok) passed in headless Chromium. UI review fixes (the ghost balls description back to the approved copy, timeline labels hidden in segments too short for them, fields kept clear of the fixed save bar) were checked at `8b246e1`: 356 passed and 2 skipped, `checkMomentsDashboard.py` 27 ok (four new lines: no clipped timeline label and clearance above the save bar, each at 1280 and 560 px), `checkMoments.py` 34 ok and `checkSoundsDashboard.py` passed |
| Phase 4 in a browser | At commit `3a223ee`, headless Chromium 159 against a real server: `tests/checkMoments.py` (32 ok: big entrance, banner, custom keyframes, the fade guard), `checkGhosts.py` (16), `checkMomentsDashboard.py` (21: check line, preview gate, timeline rows, Play big entrance), `checkZoom.py` (35), and the earlier phase 3 scripts rerun on the new render loop (`checkSounds.py` 22, `checkSlotEffects.py` 22, `checkSoundsDashboard.py` 15, `checkSlotTable.py` 11, `checkExport.py` 15). No page errors. Idle cost over 60 s, measured in headless Chromium, not OBS (`python tests/checkIdle.py --seconds 60`): ghost balls off, renderer 0.51 ms/s and 0 frames; ghost balls on, one every 2 s of waiting, renderer 141.18 ms/s and 2779 frames. Screenshots were saved and are for the owner's look, not judged by a script. The UI review screenshots after the fixes at `8b246e1` (timeline at 560 and 1280 px, a keyframe field above the save bar at 560 px, the incoming banner with a 25 character name and a 4 digit count on a 560 px and a 360 px board) were looked at by the implementer: nothing clipped, and the banner stays inside the board, but at 360 px the long unbroken name fills both lines and the ellipsis cuts the end ("gifted 1000" is not shown), which is the spec's two line backstop and not a bug |
| Phase 4 frozen exe | `packaging\smokeTest.ps1 -Build` at commit `3a223ee`, from a clean tree: 49 checks pass in Windows PowerShell 5.1.26100.9818, and 49 in PowerShell 7.6.10 on the same zip. The exe, with Python off `PATH`, serves `moments.js`, `keyframefield.js` and `timeline.js`, refuses `[{"opacity": 0, "scale": 0.6}, ...]` at `/api/keyframes/check` with "Entrance keyframes, frame 1: scale is not supported in OBS 30." and accepts the example entrance. The real `%LOCALAPPDATA%\Plinkathon` folder was unchanged. Run again after the UI review fixes at commit `8b246e1`, from a clean tree: `packaging\smokeTest.ps1 -Build` in Windows PowerShell 5.1.26100.9818 gave 49 ok, no FAIL, ending `smoke ok: plinkathon-v0.2.0-windows.zip, commit 8b246e1`, and `packaging\smokeTest.ps1` in PowerShell 7.6.10 on the same zip gave 49 ok, no FAIL, ending the same way. The real `%LOCALAPPDATA%\Plinkathon` folder was still unchanged |
| Packaging | `pip wheel .` includes static files, fonts, themes and `License-Expression: AGPL-3.0-or-later` |

## Not verified yet

These need a real Windows streaming PC. Do them first.

1. **OBS itself.** Browser source in OBS 30 and 31: Web Animations, canvas, Web Audio autoplay with "Control audio via OBS", transparent background. Check the overlay's idle cost: the render loop now stops when nothing moves, and with ghost balls off it measured 0.09 ms/s of renderer CPU and 0 frames in 20 s in headless Chromium 159 at `b55e1cb` (`python tests/checkIdle.py`, reusable against OBS with `measureWindow`). That is Chromium, not OBS: OBS 30's browser source is Chromium 103 and its own compositor was not measured. With ghost balls on the same run cost 136.83 ms/s, so check that on the stream PC too.
2. **obs-websocket against real OBS:** password auth, `SetInputSettings` on GDI+ and FreeType text, `TriggerMediaInputAction`, `BroadcastCustomEvent`.
3. **Streamer.bot.** Inbound: confirm the trigger variable names in the README (`%user%`, `%tier%`, `%gifts%`, `%fromGiftBomb%`). Outbound: confirm the HTTP server's DoAction endpoint, port and body shape used by the Streamer.bot preset (`POST http://127.0.0.1:7474/DoAction`, `{"action":{"name":...},"args":{...}}`).
4. **A clean Windows 11 PC** with Smart App Control or Defender on (both are off on the test PC): what the exe and the zip do when Windows checks them.
5. **Opening the browser from the exe.** The smoke test turns it off (`PLINKATHON_OPEN_BROWSER=0`), and a double-click in Explorer was not tried.
6. **A PC with the `py` launcher but no Python.** It could not be set up here, so `run.bat` and `run.ps1` were not tried in that case.
7. **Sound files in OBS.** File playback, per-sound volume and per-slot landing sounds in an OBS 30 browser source with "Control audio via OBS", and a raid of instant jackpots on the stream PC (confetti cap, sound gaps). Phase 2 has not run, so phase 3 claims headless Chromium (a fake audio device, so what was checked is which audio buffers start and at what gain, not what is heard) and the frozen exe only.
8. **Bigger moments in OBS.** The big entrance, the incoming banner, ghost balls, the jackpot zoom and custom keyframes in an OBS 30 browser source (Chromium 103, so the keyframe allowlist is the thing to try), and the idle cost with ghost balls off and on in OBS, which phase 2 owns. Phase 4 claims headless Chromium and the frozen exe only. The owner also has a UAT list of looks and feel (banner, ghost faintness, zoom, copy) in the phase 4 summary.
9. **A PC whose execution policy blocks scripts** (for example Restricted). The test PC allows local scripts (RemoteSigned), so `run.ps1` was not tried under a stricter policy. `run.bat` does not depend on it.

## First steps for Claude Code

0. **Check that `.github/` exists.** It holds CI (`workflows/tests.yml`: tests on Windows and Ubuntu, plus em dash and SPDX checks), issue forms, the PR template and Dependabot. Remote tools can't write into `.github`, so Zoid adds it by unzipping `plinkathon-github-files.zip` into the repo root. If it's missing, ask him for it rather than recreating it from memory.
1. The public repo is at `thezoid/plinkathon` since 2026-12-08. Changes to `main` go through pull requests. Add the CI checks to the `protect main` ruleset once `.github/` is in.
2. Work through "Not verified yet", fix what breaks, record results here.

## Backlog

Ordered. Each item lists what done looks like.

### P0, before announcing

* **Real-world verification** (the list above). Done: every item checked on Windows with OBS 31 and current Streamer.bot, findings fixed, README examples corrected.
* **Screenshots and a short clip for the README.** Done: `docs/media/` has an overlay GIF (entrance, drops, jackpot, exit) and a dashboard screenshot, linked from the README.
* **Release workflow.** Done: tagging `v*` builds the wheel and the Windows zip in CI, checks that the built exe starts, and attaches both to a GitHub release with notes and checksums. Reuse `packaging\build.ps1` and `packaging\smokeTest.ps1`, refuse a modified tree for a release (`SOURCE.txt` already says "modified"), and read `THIRD_PARTY_NOTICES.txt` and `packaging/nativeNotices.txt` once before the first release. Optional: an exe icon and a version resource.

### P1, integrations

* **Output presets for popular timers** that have a local or web API. Research which do, add presets with verified request shapes. Done: each preset tested against the real product or its documented API.
* **Native Twitch EventSub intake** (optional) so a bot isn't required for subs. Keep it a plain input source: it creates `InboundEvent`s and nothing else. Done: OAuth device flow, token stored in settings as a secret, reconnects, tests with recorded payloads.
* **YouTube memberships and Kick subs** through the same input-source shape.

### From phase 4

Things the phase left. None changes results.

* **Ghost balls cost more than idle.** With ghost balls on the overlay drew about 45 frames per second and used 136.83 ms/s of renderer CPU in headless Chromium (research expected about a third of `?demo`). Options: cap the ghost frame rate, shorten the settle tail, or raise the default interval.
* **A first ghost can roll as soon as it is due after start.** `lastActivityMs` starts at 0, so with auto-hide off the first ghost can come within a tick of the widget being shown. Seeding `lastActivityMs` at start would change that, and is a result-adjacent edit, so it was left.
* **The banner for a big ball behind a normal ball.** When a normal and a big event are queued together while the widget is hidden, the normal ball keeps the normal entrance and the big ball is held, and its banner shows, once the normal ball has launched and the big ball is next. The normal ball is then still falling, so the banner shows a moment before the big ball launches.
* **The `{big}` template variable** was not added. Outputs cannot tell a big moment from a normal drop.
* **A long name can drop the count from the incoming banner** at 360 px (two line clamp). Shortening `{user}` in the banner, like `nameTagMaxChars` does, is the option.
* **The clip is a rectangle.** Mid-zoom the board's rounded corners read slightly squarer. Rounding `.boardView` is a one-line option.
* **The timeline ignores Reduce motion** for both rows.
* **`plinkathon/themes/neon.css` has a `.board canvas` selector that matches nothing.** The canvas has the id `board` and sits in `.boardView`.
* **Test files over 300 lines.** `tests/test_moments.py` is about 490 lines (split the ghost cases into `tests/test_ghosts.py` and the helpers into `conftest.py`), and `overlay.js`, `config.py`, `engine.py` and `dashboard.js` were already past it.
* **An overlay page opened before the upgrade** ignores `sequence`, `moment` and `attract` like any unknown message and plays the normal entrance, and a custom effect falls to its default frames. Not browser-tested, since it needs the old file. Reloading the browser source fixes it.
* **No Python linter.** `ruff` is still not in the dev extras, so no lint step ran in phase 4 either. Adding it is a new dependency, so the owner decides.

### From phase 3

Small things the phase left. None changes behavior.

* **Prune `soundFiles.entries`** (`plinkathon/static/sound.js`, `preload` and `load`). Every file name ever referenced in a long OBS or dashboard session keeps its decoded buffer, up to about 5.8 MB each at the 15 second limit.
* **`getThemes` returns a folder path** (`plinkathon/app.py`). The sounds listing returns none. A small information-disclosure cleanup, behind the token.
* **`overlay.js` is past 800 lines**, against the 300 line guideline. Splitting the sound object, the effects and the drawing into modules is its own refactor.
* **Strict load of old fields.** A hand-edited bad value in a field from 0.2.0, or a `confetti` value outside auto, on and off, still resets `settings.json` (`SettingsStore.load`). The new sound names and colors are cleared instead.
* **Move the helper copies into `tests/checkHarness.py`.** `checkExport.py` carries its own server helpers, and `checkSlotEffects.py` imports `waitFor`, `audit` and a few more from `checkSounds.py`.
* **No linter in the dev extras.** `ruff` is not installed in `.venv`, so no lint step ran in phase 3. Adding it is a new dependency, so the owner decides.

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
* A tunnel that sends `localhost` as the host and adds no forwarded or proxy header looks the same as this PC, so the token is skipped. Turn **Trust this PC** off before using one (README, `SECURITY.md`, decision 14).
* `run.ps1` does not check that making `.venv` worked. If `venv` fails, the next line fails with its own message.
* A source ZIP downloaded in a browser needs `run.bat`: Windows marks its files and refuses `run.ps1` under the default policy unless `Unblock-File` is run first.
* The second-copy check covers one port. Two copies on different ports that share a data folder are not protected and overwrite each other's files.
* The dashboard asks for the token in a browser on another machine (and in Docker, where requests don't come from 127.0.0.1). That's by design.
