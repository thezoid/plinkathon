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

`launchReady()` does nothing unless presence is `shown`. With `autoHide` off, presence starts as `shown` and never exits, and turning it off while the widget is hidden plays the entrance first, so a waiting ball still waits for it. The overlay receives `widget` messages (`enter`, `exit`) and plays the configured effect with the Web Animations API, continuing from mid-animation if interrupted.

A big ball that reaches the head of the queue while the widget is already on screen gets a hold of `bigBeatMs` first, kept in `engine.holds` (memory only, rebuilt after a restart), and the balls behind it wait too. After a big entrance the pause is inside `entranceTotalMs("big")`, so it is not added twice. Ghost balls (below) never feed `wantsVisible`: they set no activity time and never keep the widget up.

## Big moments and ghost balls

The server decides every part. A unit (one event, or one gift batch) is marked big once, at enqueue, on its first queued ball (`big` and `unitCount` in `queue.json`), when it has at least `bigEventAt` subs. Custom events never count (`isBigUnit` in `moments.py`). The mark is kept out of `makeEntry`, so results, outputs and the `drop` and `landed` messages are unchanged, and a restart replays the same big moment. A `moment` message (`kind` `incoming`) is sent once per big drop, with the public fields nested under `drop`.

Ghost balls are an `attract` message: `maybeGhost` runs last in each tick, and when `ghostDue` says so it broadcasts a path picked with the slot weights and sets one timestamp (`lastGhostLandsMs`). It touches no queue, result, output, OBS state, activity or presence, so invariant 1 (the server decides every result) keeps its wording: the overlay still only animates what the server tells it. With auto-hide on, a ghost is sent only if it lands before the widget wants to hide (`ghostFitsBeforeHide`).

The overlay's render loop runs on demand: `redraw()` for a one-off change, `keepAnimating()` for lasting motion, both through `requestDraw()`, and `frame` reschedules itself only while something moves. Idle with ghost balls off costs no frames. The measured figures are in `docs/handoff.md`, from OBS 30.2.3 and 33.0.3 (`tests/checkObs.py`) and from headless Chromium (`tests/checkIdle.py`).

## Timer presets and resend safety

Presets are data. A timer preset is an entry in `presets.py` with a recorded request in `tests/fixtures/presets/` and a contract test, and nothing else in the code knows a vendor's name, so decision 6 holds. The Add output list, the preset note and the toast all read the schema, so the server is the only place a preset lives.

Two generic switches on an output make the presets safe. `skipZero` and `resendSafe` both default off, so older settings files load unchanged. `deliver` is the one place for the rules because every path ends there: an early send, a landing, a resend and Send test. A skipped record is `ok` true with `skipped` true and zero attempts, so nothing that looks for failures (Resend failed, the failing outputs in `status`, the retry loop) treats it as one. It also leaves the output's health alone, because nothing was sent: an output that was failing stays in the failing list until a real delivery succeeds. `loadLog` keeps `skipped` after a restart. After a read or write timeout, a reset or a dropped connection the request may already have been applied, so an output that is not `resendSafe` is not retried. A redirect is never followed, and `isMoved` decides when it is a failure (decision 30).

A stop at any moment leaves a ball in one of two places. `land` writes the `landed` line, with the names of the outputs that get the result, before `queue.json` is saved without the ball. `sendTo` writes a `sending` line before it calls `deliver`. A name with no `delivery` line after it is a send that a stop cut off, and `loadLog` turns it into a failed record with `mayHaveApplied` on (`cutOffRecord`). `sendWhen` holds how each output was set when the ball started, so changing **Send when** during a fall still sends the time once. While `results.jsonl` is in use, its lines wait in `unwritten`, in order, and `catchUpFiles` writes them once a second. An early output whose `sending` line can't be written waits for the landing, because a ball that falls again after a restart would send it twice.

The resend warning is the dashboard's job. `resendTargets` in `resend.js` mirrors `Engine.resend` over the saved settings and the failed deliveries of a result, and the confirm dialog names every output that is not Safe to resend and has a failed record, whatever the reason it failed (a refused connection, a 4xx, a timeout or a 5xx), because a warning that a saved record could switch off is not worth the one confirmation it saves. A delivery record still carries `mayHaveApplied` (true after a timeout waiting for an answer, a reset or dropped connection or a 5xx; a failed resend keeps it true when the record it replaces had it), but the dashboard does not read it. The server route does not ask, so a script that calls `POST /api/results/{dropId}/resend` resends at once (decision 20).

## Custom keyframes

`plinkathon/keyframes.py` is the one validator (`problem(text, kind)`, pure). `config.py` runs it on save, import and start-up, so every path agrees: a refusal on save or import, a cleared field and a fade fallback on start-up. The overlay re-checks the keys and wraps `animate` in a guard as a backstop, and the dashboard asks the authenticated `POST /api/keyframes/check` as you type and only sends the preview text a check passed. See decision 19.

## Twitch intake

A streamer's own Public Twitch app, the device code flow and EventSub over one WebSocket feed the same intake as a bot does (decisions 21 to 23). `TwitchSource` only builds `InboundEvent`s and calls `Engine.handleEvent` with `source="twitch"`. It adds no timer state.

```mermaid
flowchart LR
  card["Dashboard card"] -->|POST connect| login["Device login: code and link out"]
  login -->|user approves on twitch.tv| validate["Validate: Client ID, user id, scope"]
  validate --> save[("tokens.json")]
  save --> sock["EventSubSession: one socket"]
  sock -->|welcome| subs["Three subscriptions: subscribe, subscription.gift, subscription.message"]
  sock -->|notification| map["TwitchMapper: mapNotification and SubMemory"]
  map --> intake["EventIntake: message id dedupe and CrossSourceLedger"]
  intake --> engine["Engine.handleEvent"]
```

Staying connected. The access token is validated before every connect and every hour while connected. A refresh runs behind one lock, shielded from cancellation, and the new pair is on disk before the new access token is used, because the refresh token is single use. A refresh that Twitch refuses (a 400 or 401) is a dead login: tokens are deleted and the status is `needsLogin`. A refresh that fails on the network keeps the tokens and retries. A silent socket is found by a watchdog (the keepalive plus a grace), a planned `session_reconnect` hands off to a new socket without a gap, and any other loss reconnects to the base URL with a backoff of 1 to 60 seconds with jitter. A session that ends after being live is a drop and starts the gap: the status route then carries `gap` with an ISO 8601 `start` and `end`, in memory only, because Twitch does not resend what was missed. A revocation, a refused subscribe or a second 401 after a good refresh goes to `endLogin`, the one place that deletes the tokens and waits for a new login.

The routes. `POST /api/sources/twitch/connect` returns only `userCode`, `verificationUri` and `expiresIn`, and a background task polls one request at a time. `POST /api/sources/twitch/disconnect` stops a waiting login (it is also what Cancel login calls) or signs out, and is safe to call twice. `GET /api/sources/twitch/status` returns the status word, whether a Client ID is saved and the gap. All three sit behind `requireAuth`.

What never crosses to the page. The device code, both tokens, the user code outside the connect answer, the login name and Twitch's own error text never reach `/ws`, the status route, settings, exports, the log or an API answer. The `/ws` status carries one of five words and nothing else. The sweep in `tests/test_secrets.py` checks this against the exact values the fake Twitch issued.

Counting once. The mapper namespaces Twitch's message id as `twitch:<id>` and the intake drops repeats. `SubMemory` in the mapper keeps what each viewer did in the last `sameUserWindowSeconds`. `CrossSourceLedger` in `EventIntake` lets a bot's report and Twitch's report of the same sub, resub or gift count once inside `crossSourceWindowSeconds`. Both are bounded by age and by 5000 entries. The rules and their known limits are in decision 23.

## Kick through Streamer.bot

Kick has no receiver here. A Streamer.bot action (`examples/streamerbotKick.cs`) listens for the four Kick subscription triggers and posts each one to the same `/api/events` path as any other source, with `source` set to `kick` and no tier (decision 24). Nothing about the route, the auth rules or `queue.json` changes.

Inside the intake, `isKickSource` and `InboundEvent.isTierless` mark the unit, and `baseMsFor` prices a tierless Kick unit at `kickSecondsPerSub` times its count times the happy hour multiplier. The stored tier stays `1`. `batchKey` adds a lane to the gift batch and bomb budget keys, so Kick gifts never join or eat another source's. `absorbEarlyRecipients` folds recipient gifts that arrived before their mass gift out of the open batch. `CrossSourceLedger.keyFor` returns nothing for Kick, so Kick never matches native Twitch.

## Modules

| File | Responsibility |
| :-- | :-- |
| `plinkathon/__main__.py` | `python -m plinkathon` and the exe: prints the data folder, checks the folder, then binds the port and keeps that socket for uvicorn, all before the app is imported, then runs uvicorn with the app object and proxy headers off. Ctrl+C at any point returns normally (exit 0), and a start that never finished exits 3, as `uvicorn.run` does. `PLINKATHON_HOST=::` takes IPv4 clients too off Windows and stays IPv6 only on Windows, the OS defaults uvicorn's own bind kept |
| `plinkathon/paths.py` | Where data lives, decided once at start. The only module that checks whether this is the exe |
| `plinkathon/config.py` | Every setting, as Pydantic models. The dashboard form is generated from this schema |
| `plinkathon/filenames.py` | The one plain file name rule for theme and sound files (`fileNameProblem`), decided from the name alone with no filesystem access, and the plain sentences for each way a name breaks it |
| `plinkathon/redact.py` | Removes what the schema marks secret (the `secret` widget, `secretPart`), for exports and defaults. No hand-kept list |
| `plinkathon/events.py` | `InboundEvent` (forgiving aliases), tier normalization, dedupe, gift batching, bomb suppression, `planDrops`, and the Kick parts: `isKickSource`, tierless pricing in `baseMsFor`, the lane in `batchKey`, `absorbEarlyRecipients`, no ledger |
| `plinkathon/plinko.py` | Weighted slot pick, peg path for a slot, slot math, pass-through |
| `plinkathon/engine.py` | Queue, presence state machine, launch and land, stats, logs, output dispatch, OBS notifications |
| `plinkathon/clock.py` | The two clocks. `steadyMs` for every wait and window, because Windows can set the time of day back or forward at any moment. `nowMs` for the times people see and for Twitch's expiry times |
| `plinkathon/outputs.py` | Builds and sends templated HTTP requests with retries and signatures. `deliver` is the one place for two rules: an output with `skipZero` sends nothing for a result of 0 seconds and returns a skipped record (`skippedRecord`), and after a read or write timeout, a reset or a dropped connection an output that is not `resendSafe` is tried once and not retried. Connect and pool timeouts, refused connections and 5xx still retry (a gateway 5xx says nothing about whether the timer applied the request, so it can add the time twice) |
| `plinkathon/templates.py` | Result payload shape, `{placeholder}` rendering with context-aware escaping. `dropGuid` is the uuid5 of the `dropId` under a fixed namespace, so a resend carries the same id and two results never share one. It is added to the template values only, not to `{json}`, `/ws` or OBS payloads |
| `plinkathon/presets.py` | `outputPresets`, the one list of Add output presets, as plain data: ready-filled `OutputTarget` values, and for the timer presets a `check` record (product, version, how, date, source) and two `help` lines. `config.py` hands it to the dashboard as `presets` on the `targets` schema property. No vendor code anywhere; it must not import `config.py` |
| `plinkathon/sounds.py` | Lists `data/sounds`, gives each file a status (`ok`, `tooBig`, `notAudio`, `tooLong`, `badName`), reads clip length from the WAV and Ogg headers, and `findSound`, the one place that decides what `/sounds/{name}` serves. Holds the limits (2 MB, 15 seconds, 60 files) |
| `plinkathon/obs.py` | Minimal obs-websocket v5 client. One queue and one worker for each connection, so requests reach OBS in the order of the landings, and the queue, the last text and the missing sources start empty after a reconnect. A refused login (close code 4009) stops the retries until any settings are saved or **Fetch OBS sources** is pressed. That button is a POST, because it logs in when there is no connection. A source OBS does not have (status 600) is kept by name in `sourceProblems`. Its error text is written here and never holds the address |
| `plinkathon/tokens.py` | `TokenSet` and `TokenStore`: the Twitch login in `tokens.json`. Atomic write with fsync before the new token is used, loaded only for the Client ID that issued it, a foreign or unreadable file is deleted, and `repr` hides both tokens (decision 21) |
| `plinkathon/twitchauth.py` | The one seam for every Twitch HTTP call (`TwitchEndpoints`, `TwitchTimings`, `makeClient`), and the device login: start, one poll at a time, validate, `refreshTokens`, `revokeToken`. Public client, no secret ever sent, nothing in it logs a code, a token or an answer body |
| `plinkathon/twitchmap.py` | Pure mapping from an EventSub notification to an `InboundEvent` (`mapNotification`), and `TwitchMapper` with `SubMemory`, the same-viewer window that counts a returning subscriber once (decision 23). Returns nothing for anything unknown or malformed |
| `plinkathon/eventsub.py` | `EventSubSession`: one EventSub WebSocket at a time, the watchdog, the `session_reconnect` hand-off, revocation and close codes, `createSubscription`, `backoffDelay`. It never sends a frame, so Twitch's ping rule cannot close it |
| `plinkathon/twitch.py` | `TwitchSource`: the public status word, the login task, the run loop, the in-memory gap, `validateLoop`, `endLogin` and Disconnect. Builds `InboundEvent`s and calls `Engine.handleEvent`, and holds no timer state |
| `plinkathon/twitchtokens.py` | `TokenUpkeep`, the mixin `TwitchSource` inherits: validate before a connect, one refresh behind `refreshLock`, save before use |
| `plinkathon/twitchapi.py` | The three routes under `/api/sources/twitch` (connect, disconnect, status), all behind `requireAuth`. Failures carry a fixed code (409, 400, 502), never Twitch text and never a 401 |
| `plinkathon/security.py` | Origin check, local trust, API token |
| `plinkathon/app.py` | HTTP routes and `/ws` |
| `plinkathon/keyframes.py` | The one pure validator for custom entrance and exit keyframes: allowlist, caps, plain messages. Called by `config.py` on every load path and by `POST /api/keyframes/check` |
| `plinkathon/moments.py` | Pure helpers for big moments and ghost balls: `isBigUnit`, `nextQueued`, `momentMessage`, `attractMessage`, `ghostDue`, `ghostFitsBeforeHide`. Engine state and calls stay in `engine.py` |
| `plinkathon/static/overlay.*` | Canvas board, effects, sound, presence animations, live preview hook |
| `plinkathon/static/dashboard.*` | Schema-driven settings, outputs editor, results with delivery status, preview |
| `plinkathon/static/sound.js` | `soundFiles`: fetch, check, decode, cache and play sound files from `/sounds/{name}`, and the page's one `AudioContext`, opened asleep on load and put back to sleep 20 s after the last sound started (decision 26). Shared by the overlay and the dashboard's Play sound. Applies the 15 second limit again after decoding |
| `plinkathon/static/landing.js` | Pure functions that turn the current config and a landing slot into choices: the slot, the sound choices in fallback order, whether to throw confetti, the number color |
| `plinkathon/static/soundfield.js` | The dashboard's sound file field: file list from `/api/sounds`, status line, Play sound (it reads the volume fields, it does not draw them) |
| `plinkathon/static/moments.js` | Overlay helpers: `sequenceOf`, `entranceMs` (mirrors the server's `entranceTotalMs`), `fillIncoming`, `customKeyframes` (allowlist and easing mapping), `sampleIncomingDrop` |
| `plinkathon/static/keyframefield.js` | The dashboard's keyframe box: the debounced check line, the used-by and empty rules, and `keyframePreviewText`, the one gate to the preview |
| `plinkathon/static/timeline.js` | The Animations timeline (normal and big rows) and Play big entrance |
| `plinkathon/static/presets.js` | The dashboard's preset note under the Add output list (how the preset was checked, its help lines, an https only source link) and the toast after adding a timer preset. Text and attributes only |
| `plinkathon/static/resend.js` | The dashboard's resend rules: `resendTargets` works out from the saved settings which outputs the server would resend to and which of those are not Safe to resend, plus the warning text and the skipped copy |
| `plinkathon/static/slotdetail.js` | The Board tab's Show effects row under each slot: landing sound, confetti, number color |
| `plinkathon/static/twitchcard.js` | The Twitch tab's connection card: a state machine over the status route (checking, not set up, not connected, waiting, connecting, connected, needs login, can't reach, expired, declined), the code box with its countdown, Disconnect with a confirmation, the gap note, and the top bar pill. Nodes are built with `el()`, never `innerHTML` |
| `plinkathon/static/twitchcopy.js` | The one table of Twitch strings the card and pill show. No text from Twitch is ever displayed, so every string is a row here chosen by a status word or a fixed failure code |
| `plinkathon/static/twitchcard.css` | The card's rules, kept out of `dashboard.css` |
| `plinkathon/themes/` | Example theme files, copied to `data/themes` on first run |
| `packaging/` | Windows zip: `build.ps1` (PyInstaller, one folder, console, no UPX), `smokeTest.ps1` (proves the zip), `checkRunScripts.ps1` (proves `run.ps1` and `run.bat` from a fresh clone; `tests/checkRunRepair.py` proves them on a broken `.venv`, on a second start and on what they say when they can't go on), `checkPython.py` (the test those scripts and `run.sh` use to accept a Python or a `.venv`), the lock file, notices. Build tools only, never an app dependency |
| `.github/workflows/release.yml` | Builds and tests the wheel and the zip on GitHub when a release part changes. Publishes only for a pushed tag that equals the version (decision 28) |

## `/ws` messages

All JSON with a `type`. Public: no secrets, no URLs, no delivery error text.

| type | When | Payload |
| :-- | :-- | :-- |
| `hello` | on connect | `version`, `config` (public view), `recent`, `status`, `stats`, `presence`. An overlay that sees a version other than its first one reloads once (decision 25) |
| `config` | settings saved | `config` |
| `widget` | presence changes | `state`: `enter`, `exit`. On `enter`, `sequence`: `normal` or `big` |
| `moment` | a big ball is about to launch | `kind` `incoming`, `durationMs`, `drop`: `dropId`, `user`, `type`, `tier`, `count` (the whole batch) |
| `attract` | a ghost ball is due | `path`, `slotIndex`, `slotCount`, `durationMs`. No name, result or drop id |
| `drop` | a ball launches | `drop`: result fields plus `path`, `slotCount`, `durationMs` |
| `landed` | a result settles | `entry`, `stats` |
| `delivery` | an output answered, or was skipped | `dropId`, `target`, `ok`, `status`, `skipped` (boolean, true when the output skipped a 0 second result) |
| `status` | periodically and on change | OBS state, `obsProblems` (how many source names OBS does not have, a count only: the names are at `GET /api/obs/problems`, which needs the token), `twitch` (one of `off`, `connecting`, `connected`, `needsLogin`, `error`, nothing else), overlay count, queue, failing outputs |

Clients identify with `?role=overlay|preview|dashboard|client`. Only `overlay` counts toward "overlays open".

## Data files

The folder is chosen once by `paths.py` when the app starts, and printed. Order: `PLINKATHON_DATA` if set; for the exe, a `data` folder next to it if one exists, otherwise `%LOCALAPPDATA%\Plinkathon`; for the Python install, `data` in the current folder (the project's folder when started with `run.bat`, `run.ps1` or `run.sh`). Docker sets `PLINKATHON_DATA=/data`.

| File | Written | Notes |
| :-- | :-- | :-- |
| `settings.json` | on save | atomic write. In use at the start, Plinkathon says so and stops, so defaults never replace it. A broken file is moved aside as `settings.broken.json` |
| `queue.json` | on every queue change | atomic write, tried again every second while the file is in use. In use at the start, it is read later and not overwritten before that. A broken file is moved aside as `queue.broken.json`. Balls mid-air at shutdown drop again, except one that `results.jsonl` has as landed. While the file is in use only the retry waits for it, so a raid does not |
| `results.jsonl` | append only | `landed` lines with the names of the outputs, and for each send a `sending` line and then a `delivery` line. Recent history and stats rebuild from it on start. A line that cannot be read is skipped. Half a line at the end, from a power cut, is ended before the next one is written. Lines that can't be written yet follow once the file is free |
| `tokens.json` | on login, on every token refresh | the Twitch login, atomic write. Only while Twitch is connected, deleted by Disconnect, a Client ID change, a revoked login or a file that is corrupt or belongs to another Client ID. Never in settings, exports, `/ws`, the log or the zip (decision 21) |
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
