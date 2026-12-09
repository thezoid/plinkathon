# Architecture

One Python process. FastAPI serves the overlay, the dashboard, the HTTP API and a read-only WebSocket, and holds a long-running `Engine` that owns all state.

## Flow of one sub

```mermaid
flowchart LR
  bot[Streamer.bot, SAMMI, script] -->|POST /api/events or GET /api/hook| intake[EventIntake: dedupe, gift grouping]
  intake --> plan[planDrops: base time, split or group]
  plan -->|rollDrop: result decided now| queue[(queue.json)]
  queue -->|presence shown| launch[launchReady]
  launch -->|drop msg| ws[/ws overlays/]
  launch -->|fireOn drop| outputs
  launch -->|after fall time| land[land]
  land -->|landed msg| ws
  land -->|fireOn land| outputs[OutputDispatcher: templated HTTP, retries, HMAC]
  land --> obs[OBS: text, media, CustomEvent]
  land --> log[(results.jsonl)]
  outputs --> timer[The streamer's timer or bot]
```

When the board is off, or the queue is past `maxQueuedBalls`, `resolve()` settles the result instantly (no animation) and it goes out the same way, marked `instant`.

Per-slot effects (landing sound, confetti, number color) are looked up by `slotIndex` in the overlay when the ball lands. They never enter the roll or `queue.json` (see Slot effects below).

## Widget presence

The server owns whether the widget is on screen, so every overlay agrees and outputs never fire before viewers can see the ball.

```mermaid
stateDiagram-v2
  [*] --> hidden
  hidden --> entering: balls queued, a landing, or peek
  exiting --> entering: new activity mid-exit
  entering --> shown: entranceTotalMs elapsed
  shown --> exiting: idle for holdAfterMs
  exiting --> hidden: exitTotalMs elapsed
```

The entering transition picks the sequence once, `normal` or `big`, with one resolver, `AnimationSettings.sequence(name)`. It is `big` when the first queued drop is marked big (see Big moments below). `widget enter` carries the choice and the overlay plays the matching effect, so the server's wait and the overlay's animation read the same numbers. An exit interrupted by a big event re-enters as `big`.

`launchReady()` does nothing unless presence is `shown`. With `autoHide` off, presence is always `shown`. The overlay receives `widget` messages (`enter`, `exit`, `shown`) and plays the configured effect with the Web Animations API, continuing from mid-animation if interrupted.

A big ball that reaches the head of the queue while the widget is already on screen gets a hold of `bigBeatMs` first, kept in `engine.holds` (memory only, rebuilt after a restart), and the balls behind it wait too. After a big entrance the pause is inside `entranceTotalMs("big")`, so it is not added twice. Ghost balls (below) never feed `wantsVisible`: they set no activity time and never keep the widget up.

## Big moments and ghost balls

The server decides every part. A unit (one event, or one gift batch) is marked big once, at enqueue, on its first queued ball (`big` and `unitCount` in `queue.json`), when it has at least `bigEventAt` subs. Custom events never count (`isBigUnit` in `moments.py`). The mark is kept out of `makeEntry`, so results, outputs and the `drop` and `landed` messages are unchanged, and a restart replays the same big moment. A `moment` message (`kind` `incoming`) is sent once per big drop, with the public fields nested under `drop`.

Ghost balls are an `attract` message: `maybeGhost` runs last in each tick, and when `ghostDue` says so it broadcasts a path picked with the slot weights and sets one timestamp (`lastGhostLandsMs`). It touches no queue, result, output, OBS state, activity or presence, so invariant 1 (the server decides every result) keeps its wording: the overlay still only animates what the server tells it. With auto-hide on, a ghost is sent only if it lands before the widget wants to hide (`ghostFitsBeforeHide`).

The overlay's render loop runs on demand: `redraw()` for a one-off change, `keepAnimating()` for lasting motion, both through `requestDraw()`, and `frame` reschedules itself only while something moves. Idle with ghost balls off costs no frames. The measured figures are in `docs/handoff.md` and are from headless Chromium, not OBS.

## Timer presets and resend safety

Presets are data. A timer preset is an entry in `presets.py` with a recorded request in `tests/fixtures/presets/` and a contract test, and nothing else in the code knows a vendor's name, so decision 6 holds. The Add output list, the preset note and the toast all read the schema, so the server is the only place a preset lives.

Two generic switches on an output make the presets safe. `skipZero` and `resendSafe` both default off, so older settings files load unchanged. `deliver` is the one place for the rules because every path ends there: a dispatch, a resend and Send test. A skipped record is `ok` true with `skipped` true and zero attempts, so nothing that looks for failures (Resend failed, the failing outputs in `status`, the retry loop) treats it as one. It also leaves the output's health alone, because nothing was sent: an output that was failing stays in the failing list until a real delivery succeeds. `loadLog` keeps `skipped` after a restart. After a read or write timeout, a reset or a dropped connection the request may already have been applied, so an output that is not `resendSafe` is not retried.

The resend warning is the dashboard's job. `resendTargets` in `resend.js` mirrors `Engine.resend` over the saved settings and the failed deliveries of a result, and the confirm dialog names every output that is not Safe to resend and whose failure may have reached the timer. A delivery record carries `mayHaveApplied` for that: true after a timeout waiting for an answer, a reset or dropped connection or a 5xx, false after a refused connection, a connect or pool timeout, a 4xx, a request that could not be built (a malformed URL, a stray character in a header or a name that cannot be encoded) or one refused on this PC before it went out. A resend that fails keeps the flag true when the record it replaces was a failure that may have applied, so a refused retry cannot clear the warning an earlier try earned. A record saved before the field existed counts as maybe. The server route does not ask, so a script that calls `POST /api/results/{dropId}/resend` resends at once (decision 20).

## Custom keyframes

`plinkathon/keyframes.py` is the one validator (`problem(text, kind)`, pure). `config.py` runs it on save, import and start-up, so every path agrees: a refusal on save or import, a cleared field and a fade fallback on start-up. The overlay re-checks the keys and wraps `animate` in a guard as a backstop, and the dashboard asks the authenticated `POST /api/keyframes/check` as you type and only sends the preview text a check passed. See decision 19.

## Modules

| File | Responsibility |
| :-- | :-- |
| `plinkathon/__main__.py` | `python -m plinkathon` and the exe: prints the data folder, checks the folder, then binds the port and keeps that socket for uvicorn, all before the app is imported, then runs uvicorn with the app object and proxy headers off. Ctrl+C at any point returns normally (exit 0), and a start that never finished exits 3, as `uvicorn.run` does. `PLINKATHON_HOST=::` takes IPv4 clients too off Windows and stays IPv6 only on Windows, the OS defaults uvicorn's own bind kept |
| `plinkathon/paths.py` | Where data lives, decided once at start. The only module that checks whether this is the exe |
| `plinkathon/config.py` | Every setting, as Pydantic models. The dashboard form is generated from this schema |
| `plinkathon/filenames.py` | The one plain file name rule for theme and sound files (`fileNameProblem`), decided from the name alone with no filesystem access, and the plain sentences for each way a name breaks it |
| `plinkathon/redact.py` | Removes what the schema marks secret (the `secret` widget, `secretPart`), for exports and defaults. No hand-kept list |
| `plinkathon/events.py` | `InboundEvent` (forgiving aliases), tier normalization, dedupe, gift batching, bomb suppression, `planDrops` |
| `plinkathon/plinko.py` | Weighted slot pick, peg path for a slot, slot math, pass-through |
| `plinkathon/engine.py` | Queue, presence state machine, launch and land, stats, logs, output dispatch, OBS notifications |
| `plinkathon/outputs.py` | Builds and sends templated HTTP requests with retries and signatures. `deliver` is the one place for two rules: an output with `skipZero` sends nothing for a result of 0 seconds and returns a skipped record (`skippedRecord`), and after a read or write timeout, a reset or a dropped connection an output that is not `resendSafe` is tried once and not retried. Connect and pool timeouts, refused connections and 5xx still retry (a gateway 5xx says nothing about whether the timer applied the request, so it can add the time twice) |
| `plinkathon/templates.py` | Result payload shape, `{placeholder}` rendering with context-aware escaping. `dropGuid` is the uuid5 of the `dropId` under a fixed namespace, so a resend carries the same id and two results never share one. It is added to the template values only, not to `{json}`, `/ws` or OBS payloads |
| `plinkathon/presets.py` | `outputPresets`, the one list of Add output presets, as plain data: ready-filled `OutputTarget` values, and for the timer presets a `check` record (product, version, how, date, source) and two `help` lines. `config.py` hands it to the dashboard as `presets` on the `targets` schema property. No vendor code anywhere; it must not import `config.py` |
| `plinkathon/sounds.py` | Lists `data/sounds`, gives each file a status (`ok`, `tooBig`, `notAudio`, `tooLong`, `badName`), reads clip length from the WAV and Ogg headers, and `findSound`, the one place that decides what `/sounds/{name}` serves. Holds the limits (2 MB, 15 seconds, 60 files) |
| `plinkathon/obs.py` | Minimal obs-websocket v5 client (auth, requests, reconnect) |
| `plinkathon/security.py` | Origin check, local trust, API token |
| `plinkathon/app.py` | HTTP routes and `/ws` |
| `plinkathon/keyframes.py` | The one pure validator for custom entrance and exit keyframes: allowlist, caps, plain messages. Called by `config.py` on every load path and by `POST /api/keyframes/check` |
| `plinkathon/moments.py` | Pure helpers for big moments and ghost balls: `isBigUnit`, `nextQueued`, `momentMessage`, `attractMessage`, `ghostDue`, `ghostFitsBeforeHide`. Engine state and calls stay in `engine.py` |
| `plinkathon/static/overlay.*` | Canvas board, effects, sound, presence animations, live preview hook |
| `plinkathon/static/dashboard.*` | Schema-driven settings, outputs editor, results with delivery status, preview |
| `plinkathon/static/sound.js` | `soundFiles`: fetch, check, decode, cache and play sound files from `/sounds/{name}`, and the page's one `AudioContext`. Shared by the overlay and the dashboard's Play sound. Applies the 15 second limit again after decoding |
| `plinkathon/static/landing.js` | Pure functions that turn the current config and a landing slot into choices: the slot, the sound choices in fallback order, whether to throw confetti, the number color |
| `plinkathon/static/soundfield.js` | The dashboard's sound file field: file list from `/api/sounds`, status line, Play sound (it reads the volume fields, it does not draw them) |
| `plinkathon/static/moments.js` | Overlay helpers: `sequenceOf`, `entranceMs` (mirrors the server's `entranceTotalMs`), `fillIncoming`, `customKeyframes` (allowlist and easing mapping), `sampleIncomingDrop` |
| `plinkathon/static/keyframefield.js` | The dashboard's keyframe box: the debounced check line, the used-by and empty rules, and `keyframePreviewText`, the one gate to the preview |
| `plinkathon/static/timeline.js` | The Animations timeline (normal and big rows) and Play big entrance |
| `plinkathon/static/presets.js` | The dashboard's preset note under the Add output list (how the preset was checked, its help lines, an https only source link) and the toast after adding a timer preset. Text and attributes only |
| `plinkathon/static/resend.js` | The dashboard's resend rules: `resendTargets` works out from the saved settings which outputs the server would resend to and which of those are not Safe to resend, plus the warning text and the skipped copy |
| `plinkathon/static/slotdetail.js` | The Board tab's Show effects row under each slot: landing sound, confetti, number color |
| `plinkathon/themes/` | Example theme files, copied to `data/themes` on first run |
| `packaging/` | Windows zip: `build.ps1` (PyInstaller, one folder, console, no UPX), `smokeTest.ps1` (proves the zip), `checkRunScripts.ps1` (proves `run.ps1` and `run.bat` from a fresh clone), the lock file, notices. Build tools only, never an app dependency |

## `/ws` messages

All JSON with a `type`. Public: no secrets, no URLs, no delivery error text.

| type | When | Payload |
| :-- | :-- | :-- |
| `hello` | on connect | `config` (public view), `recent`, `status`, `stats`, `presence` |
| `config` | settings saved | `config` |
| `widget` | presence changes | `state`: `enter`, `exit`, `shown`. On `enter`, `sequence`: `normal` or `big` |
| `moment` | a big ball is about to launch | `kind` `incoming`, `durationMs`, `drop`: `dropId`, `user`, `type`, `tier`, `count` (the whole batch) |
| `attract` | a ghost ball is due | `path`, `slotIndex`, `slotCount`, `durationMs`. No name, result or drop id |
| `drop` | a ball launches | `drop`: result fields plus `path`, `slotCount`, `durationMs` |
| `landed` | a result settles | `entry`, `stats` |
| `delivery` | an output answered, or was skipped | `dropId`, `target`, `ok`, `status`, `skipped` (boolean, true when the output skipped a 0 second result) |
| `status` | periodically and on change | OBS state, overlay count, queue, failing outputs |

Clients identify with `?role=overlay|preview|dashboard|client`. Only `overlay` counts toward "overlays open".

## Data files

The folder is chosen once by `paths.py` when the app starts, and printed. Order: `PLINKATHON_DATA` if set; for the exe, a `data` folder next to it if one exists, otherwise `%LOCALAPPDATA%\Plinkathon`; for the Python install, `data` in the current folder (the project's folder when started with `run.bat`, `run.ps1` or `run.sh`). Docker sets `PLINKATHON_DATA=/data`.

| File | Written | Notes |
| :-- | :-- | :-- |
| `settings.json` | on save | atomic write. A broken file is moved aside as `settings.broken.json` |
| `queue.json` | on every queue change | atomic write. Balls mid-air at shutdown drop again |
| `results.jsonl` | append only | `landed` lines and `delivery` lines. Recent history and stats rebuild from it on start |
| `themes/*.css` | by the streamer | served at `/themes/<name>.css`, plain file names only |
| `sounds/*.wav`, `sounds/*.ogg` | by the streamer | created empty at start. Served at `/sounds/<name>` when the name is plain and the file passes the size and length limits, listed by `/api/sounds` |

## Local trust

`isLocal` in `security.py` decides whether a request may skip the token (when `allowLocalWithoutToken` is on). It looks at that one request and remembers nothing. All four must hold:

1. the client address is a loopback address
2. the Host header is exactly `127.0.0.1`, `localhost` or `[::1]`, with an optional port
3. no forwarded or proxy header is present (`Forwarded`, `Via`, `X-Real-IP`, `CF-Connecting-IP`, anything starting with `X-Forwarded-` and the others listed in `forwardedHeaders`)
4. the Origin is not `null`

`__main__.py` starts uvicorn with `proxy_headers=False`, so `request.client` is always the real TCP peer and no `X-Forwarded-For` or `FORWARDED_ALLOW_IPS` setting can rewrite it. A tunnel that sends `localhost` as the host and adds no header passes all four tests. The code cannot see it, which is why the setting text tells people to turn the setting off for tunnels.

## Slot effects

Each slot carries an optional landing sound, confetti choice and number color. The overlay reads them from its current config by `slotIndex` at the moment the ball lands, in `landingEffects` (animated landings and instant results alike). They never enter the roll, the `drop` message or `queue.json`, so a change saved while balls wait applies to those balls, and a result is the same with or without effects. A `slotIndex` that is null or past the end of the board gets an empty slot, so defaults apply.

## Timing model

`entranceTotalMs(name)` is the entrance length for `normal` or `big`, with the pause inside the big one and Reduce motion shortening both the same way. The server waits that long before the first ball, and the overlay's `entranceMs` mirrors it.

Ghost balls count their interval from the latest of the last landing, launch or ghost landing, so ghosts never overlap. With auto-hide on, a ghost needs `now + dropDurationMs + 700 ms` to be no later than the time the widget would hide.

Fall time is fixed per ball (`dropDurationMs`). The overlay animates the path over that time; the server sleeps the same time and then lands it. Overlays that connect mid-fall skip that ball's animation but still get the `landed` message and feed entry.
