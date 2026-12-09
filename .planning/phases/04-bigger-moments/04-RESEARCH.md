# Phase 4: Bigger moments - Research

**Researched:** 2026-12-09
**Domain:** server-timed presence sequences (FastAPI engine, fake clock), canvas and Web Animations overlay on Chromium 103, Pydantic validation of user keyframes
**Confidence:** HIGH for code facts and browser error behavior (read or probed this session), MEDIUM for Chromium 103 specifics (compat data, not run in 103), LOW for anything about OBS itself (not driven)

<user_constraints>
## User Constraints (from CONTEXT.md)

Copied from `04-CONTEXT.md`. Section headings follow the project rule (the template's discretion heading is written as "Implementer's discretion").

### Locked Decisions

#### Big events: what counts and how the server marks them
- The server decides. The overlay never picks the big entrance on its own, because presence timing is server state and outputs would fire before viewers see the ball. Source: docs/decisions.md 5, CLAUDE.md invariant 3, ARCHITECTURE.md section 4
- Size is the unit's `count` (the subs in one gift batch, 1 for a single sub), compared at or above the threshold. Source: ROADMAP phase 4 criterion 1 ("at or above"), ARCHITECTURE.md section 4 step 2
- The mark is made at enqueue, from the unit's count, not from each drop's `count`: when gift batches are split into several balls (`groupGiftBatches` off) each drop only carries a share. Only the first drop of a big unit gets `"big": true`, so one gift bomb opens one moment, not one per ball. The key is optional, and a `queue.json` without it loads as normal drops. Refines ARCHITECTURE.md section 4 step 2, which read `count` on the drop. **Reversibility:** costly: the key is persisted in `queue.json` and replayed after a restart
- Threshold setting, Provisional, owner to confirm: one field `bigEventAt` in `AnimationSettings` (integer, 0 to 1000, default 0), where 0 turns big events off, the same "0 means off" rule `jackpotAt` already uses. Default off so a 0.3 `settings.json` behaves exactly as before, the rule phase 3 followed. **Reversibility:** costly: field name and meaning are persisted in `settings.json` and exports
- Instant results (board off, or rolled past `maxQueuedBalls`) get no big moment: there is no ball to wait for. Source: phase 3 CONTEXT (instant results go straight to landing effects)

#### Big events: sequence, pause and banner
- One resolver: `AnimationSettings.sequence(name)` for `"normal"` and `"big"` returns effect, duration, easing and pause, and `entranceTotalMs(name)` uses it, so the server's wait and the overlay's animation read the same fields and cannot drift. `reduceMotion` shortens both sequences the same way it shortens today's. Source: ARCHITECTURE.md section 4 step 1, docs/decisions.md 5
- New fields beside the entrance fields, Provisional, owner to confirm on defaults: `bigEnterEffect` (default `zoom`), `bigEnterDurationMs` (default 1200), `bigEnterEasing` (default `bounce`) and `bigBeatMs` (the longer pause, default 1500). The exit stays the normal exit: the requirement names entrance, pause and banner only. **Reversibility:** costly: persisted field names
- Selection happens where the transition happens: moving `hidden` or `exiting` to `entering`, the server picks `"big"` when any queued drop is big, stores the choice and uses that sequence's total for `presenceUntil`. An interrupted exit followed by a big event re-enters with the big sequence. Source: ARCHITECTURE.md section 4 step 2
- Wire format: `{"type":"widget","state":"enter","sequence":"big"}`. Older overlays ignore the extra key and play the normal entrance. Source: ARCHITECTURE.md section 4 step 3. **Reversibility:** one-way: `/ws` messages are a public contract forked overlays and bots may read
- Already shown (or `autoHide` off): there is no entrance to vary, so the big drop waits `bigBeatMs` at the head of the queue before it launches, and the queue behind it waits too (order is kept). After a big entrance the pause is already inside `entranceTotalMs("big")`, so it is not added twice. Source: ARCHITECTURE.md section 4 step 5, docs/handoff.md (per-event entrances). The hold lives in memory only: after a restart the drop is announced and held again
- Banner message: `{"type":"moment","kind":"incoming","dropId","user","type","tier","count","durationMs"}`, sent once per big drop when its pause starts, carrying only fields `publicEntry` already allows. Source: ARCHITECTURE.md section 4 step 5, CLAUDE.md invariant 4. **Reversibility:** one-way: public `/ws` contract
- Banner text, Provisional, owner to confirm: new `TextSettings.incomingText`, default `"Incoming: {user} gifted {count}"`, rendered with the same placeholders as the other text fields; an empty text shows no banner. UI copy rules apply (sentence case, no exclamation mark). **Reversibility:** costly: persisted field
- Banner element, Provisional, owner to confirm: its own element with the stable class `.incoming`, separate from the jackpot `.banner`, so a jackpot during a big moment does not overwrite it. The class is added to the stable list at the top of `overlay.css`, so themes can style it. With reduced motion it fades instead of bouncing. **Reversibility:** costly: stable class names are the theming contract

#### Ghost balls (attract mode)
- Server-driven: the server sends `{"type":"attract","path":[...],"slotIndex":n,"slotCount":n,"durationMs":n}` built with `pickSlot` and `buildPath`, so the overlay still never rolls outside `?demo` and invariant 1 keeps its wording. Source: ARCHITECTURE.md section 4 (attract mode), STATE.md (Phase 4 defaults to server-driven ghost balls). Open owner question 1 asks the owner to confirm. **Reversibility:** one-way: public `/ws` message type
- A ghost is sent only when presence is `shown`, the queue and in-flight balls are empty, the board is on, `reduceMotion` is off, and the interval has passed since the last landing, launch or ghost. It never sets `lastActivityMs`, never counts in `wantsVisible`, never writes `results.jsonl`, stats, outputs or OBS. Source: ARCHITECTURE.md section 4, ROADMAP phase 4 criterion 2
- Settings, Provisional, owner to confirm on names and defaults: `ghostBalls` (bool, default off) and `ghostEveryMs` (2000 to 120000, default 8000) in `AnimationSettings`. Dashboard copy calls them ghost balls (REQUIREMENTS wording); the message type is `attract` because `?ghost` already means the faint hidden outline. The description says ghosts show only while the widget stays up with nothing falling, which with auto-hide on is the "stay on screen" window and with auto-hide off is any idle time. **Reversibility:** costly: persisted field names
- Overlay: reuse `spawnBall` with a ghost flag that draws the ball faint and skips the name tag, feed entry, floater, sound, bucket pulse and confetti. A ghost in the air when the widget starts its exit is dropped. A ghost message arriving while the page is hidden is ignored. Animation goes through `keepAnimating` so the redraw stops when the ghost lands. Source: ARCHITECTURE.md section 4, PITFALLS.md pitfall 10

#### Jackpot zoom
- Overlay only, presentational, driven by the server's existing `jackpot` flag and `slotIndex`; no new message. Source: ARCHITECTURE.md section 4 (camera zoom), CLAUDE.md invariant 1
- It runs from `celebrate`, under the same `jackpotGapMs` gate as flash, shake and banner (phase 3), so a flood of jackpots zooms once per gap
- It animates the canvas (or a new inner wrapper), never `boardBlock`, which already carries the presence animation and the jackpot shake; transform origin at the winning slot's x and the bucket row; the zoom stays inside the board's own box and does not cover the feed or banners. Source: ARCHITECTURE.md section 4. If a wrapper element is added, its class joins the stable list in `overlay.css`
- `motionOk()` gates it: with `reduceMotion` on there is no zoom, matching flash, shake and confetti. Source: ROADMAP phase 4 criterion 3, existing `motionOk` in `overlay.js`
- Setting, Provisional, owner to confirm: one toggle `jackpotZoom` (default off) beside `jackpotFlash` and `jackpotShake`; scale (about 1.25) and timing (about 1.2 s in, hold and out) live in `tuning` in `overlay.js`, not in settings. **Reversibility:** costly: persisted field name

#### Custom keyframes: settings and validation
- Add `custom` to `effectNames` and two text fields on `AnimationSettings`, `customEnterKeyframes` and `customExitKeyframes`, rendered by the existing `textarea` widget, so the dashboard gets no new widget. Source: ARCHITECTURE.md section 5, docs/decisions.md 7. **Reversibility:** costly: persisted field names and a new effect value in exports
- Each field is played as written: entrance keyframes go from hidden to shown, exit keyframes from shown to hidden. `bigEnterEffect` set to `custom` uses `customEnterKeyframes` too; there is no third field. Provisional, owner to confirm
- Keyframes carry no timing. Duration, easing, delay and stagger come from the existing settings, so the server's wait is unchanged by any keyframes. Source: ARCHITECTURE.md section 5, CLAUDE.md invariant 3
- A pure validator in a new `plinkathon/keyframes.py`, run inside the Pydantic model on every load path (save, import, startup). Rules: valid JSON, an array of 2 to 12 objects, at most 4 KB; keys only `opacity`, `transform`, `filter`, `clipPath`, `offset`, `easing`; `offset` numeric, 0 to 1, non-decreasing; `opacity` 0 to 1; `transform` and `filter` built only from allowlisted function names with numeric arguments in px, percent, deg, rad or turn, with magnitude caps; `easing` from the existing names or a strict `cubic-bezier(...)` or `steps(...)`; any value containing `url(`, `var(`, `attr(`, `image-set`, `@`, `;`, `{`, `}`, `\` or `/*` is refused; the separate `translate`, `rotate` and `scale` properties are refused with a message pointing at `transform`, because Chromium 103 ignores them silently. Source: ARCHITECTURE.md section 5 validator table, PITFALLS.md pitfall 7, CLAUDE.md invariant 7. Exact caps are implementer's discretion within that table
- The text is validated whenever it is not empty, not only when an effect uses it, so `/ws` never carries unchecked keyframes. A `custom` effect with empty keyframes is refused on save. Provisional, owner to confirm
- Ending visible, Provisional, owner to confirm: the last entrance frame and the first exit frame must not set `opacity` below 1, so a valid entrance cannot end with an invisible board
- Error copy names the field, the frame number and what to change, for example "Entrance keyframes, frame 2: scale is not supported in OBS 30. Put it inside transform, like transform: scale(1.2)." Shown through the existing 422 toast path on save and under the field while typing. Copy wording Provisional, owner to confirm. Source: ROADMAP phase 4 criterion 4, CLAUDE.md UI copy rules
- Hand-edited or imported files: a save or import through the dashboard is refused with the message. A bad value found on disk at startup is cleared with one console line and any effect set to `custom` falls back to `fade`, so the file still loads and the board appears. Same disk-load rule phase 3 uses for bad sound names (`fromDisk` context). Source: ROADMAP phase 4 criterion 4, phase 3 CONTEXT

#### Custom keyframes: overlay guard and preview
- Required overlay guard: `JSON.parse` and `el.animate` sit inside `try`; on any failure the effect falls back to `fade`, and `settle` runs in every case, so the board can never stay `offstage` while the server thinks it is shown. Source: ARCHITECTURE.md section 5 (overlay guard), CLAUDE.md invariant 3
- An interrupted custom entrance restarts from its first authored frame instead of blending from the current state; a visible jump is accepted. `reduceMotion` forces `fade` and ignores custom keyframes, as today. Source: ARCHITECTURE.md section 5
- Preview check, Provisional, owner to confirm: a new `POST /api/keyframes/check` behind `requireAuth` runs the same validator and returns `{ok, message}`. The dashboard calls it (debounced) as the streamer types, shows the message under the field, and sends custom keyframes to the preview only after they pass; until then the preview plays `fade`. This keeps a typed `url(` from ever reaching the preview page and keeps one validator. It is an authenticated write-method route following invariant 5, not a public one. **Reversibility:** costly: a new API route other tools could call
- Preview buttons: the existing "Play entrance" and "Play exit" play custom keyframes; a new "Play big entrance" plays the big sequence with a sample incoming banner. The replay hook also waits `beatMs` before marking the preview shown, fixing the gap ARCHITECTURE.md section 4 step 4 notes. Button copy Provisional, owner to confirm
- The dashboard timeline gets a second row for the big sequence (entrance, longer pause, ball falls) when `bigEventAt` is above 0. Source: docs/handoff.md ("timeline shows both"). Layout Provisional, owner to confirm

#### Verification scope
- Server choices are covered by fake-clock tests: big unit picks big, normal picks normal, `presenceUntil` differs, nothing launches before the longer entrance ends, already-shown big drop holds for `bigBeatMs` and announces once, split batch announces once, interrupted exit re-enters big, reduce motion shortens both, ghosts never move `lastActivityMs` or auto-hide timing and never reach results, stats or outputs. Source: ROADMAP phase 4 criteria 1 and 2, ARCHITECTURE.md section 4 step 6
- Hostile keyframes get their own test file (bad JSON, `url(`, `var(`, separate `scale`, `iterations`-style extra keys, offsets out of order, oversize, an entrance ending at opacity 0, a bad value in a settings file on disk). Source: PITFALLS.md pitfall 7 and its "looks done" checklist
- Browser checks run in headless Chromium through Playwright (`tests/check*.py`): big entrance and banner, ghost ball with no tag or sound, jackpot zoom on and off with reduce motion, a custom entrance, a broken custom entrance that still ends visible
- Idle cost: OBS 33 is on the test PC but autonomous runs do not drive it, and Phase 2 (which owns the OBS method) has not run. So idle cost is measured in headless Chromium with one script that compares ghost balls off and on over the same window, records renderer CPU time, and says it ran in a browser, not OBS. Phase 2 reuses the script in OBS. Source: ROADMAP phase 4 criterion 2, PITFALLS.md pitfall 10

#### Open owner questions (planned around, not decided)
- 1. Invariant 1 wording for ghost balls. Research listed it as an owner call (STATE.md). The plan keeps the invariant as written by making the server send every ghost path. If the owner prefers overlay-rolled ghosts, invariant 1 would change to "no result-bearing randomness in the browser"; the server side is one function in the tick loop to delete and the overlay would roll paths like `?demo` does
- No question this phase touches money, a vendor, a public endpoint, auth or a trust boundary: the two new `/ws` message types carry only fields `publicEntry` already allows, and the one new route (`POST /api/keyframes/check`) sits behind `requireAuth`. If the owner wants no new route at all, the narrower option is to drop it and show keyframe errors only on Save; the preview then plays custom keyframes only after a successful save

#### Decided autonomously
- [Big events] Q: "Where does the in-memory hold live?" Selected: "a dict of announced drop ids with their hold end, kept on the engine and cleared when the drop launches": engine internals, no stored data
- [Big events] Q: "Does peek use the big sequence?" Selected: "no, peek always uses the normal sequence": one branch in `peek`
- [Big events] Q: "How long does the incoming banner stay?" Selected: "at least the pause, with a short minimum in `tuning` so a 0 ms pause still reads": overlay constant
- [Ghost balls] Q: "Which slot does a ghost land in?" Selected: "picked with the slot weights through `pickSlot`, so ghosts look like real drops": one call, no result recorded
- [Ghost balls] Q: "Do ghosts wobble pegs and leave trails?" Selected: "yes, following the same toggles; only the listed effects are skipped": overlay drawing only
- [Ghost balls] Q: "How faint is a ghost?" Selected: "an alpha in `tuning`, about half": overlay constant
- [Jackpot zoom] Q: "Do instant jackpots zoom?" Selected: "yes, through `celebrate` and its gap, like flash and shake": overlay logic only
- [Keyframes] Q: "Where does the validator live?" Selected: "`plinkathon/keyframes.py`, pure functions, called from a `field_validator` in `config.py`": module layout, and `config.py` is already over the 300-line limit
- [Keyframes] Q: "Does the overlay convert camelCase keys?" Selected: "no, Web Animations takes camelCase keys as they are": no conversion code
- [Tests] Q: "Where do new tests go?" Selected: "sequence and ghost logic in `tests/test_core.py` with `FakeClock`, routes and `/ws` messages in `tests/test_api.py`, hostile keyframes in a new `tests/test_keyframes.py`, browser checks in a new `tests/checkMoments.py`": test layout only
- [Docs] Q: "Which docs change?" Selected: "README (user settings), `docs/customizing.md` (keyframes with a worked example and the allowlist), `docs/architecture.md` (sequence resolver, `moment` and `attract` messages), a `docs/decisions.md` entry for server-chosen moments, `docs/handoff.md` status": docs only

### Implementer's discretion
- Exact defaults for the big sequence, zoom scale and timing, ghost alpha and banner minimum, within the intent above
- Validator caps (blur, translate distance, rotation, scale range, payload size) within the ARCHITECTURE.md section 5 table
- Field order in the Animations section, as long as the big fields sit after the normal entrance fields and the ghost and zoom toggles sit with the other board effects
- Internal function names and module split, within the 300-line file and 30-line function limits

### Deferred Ideas (OUT OF SCOPE)
- Honoring the OS reduced-motion setting (`prefers-reduced-motion`) for all motion, once Phase 2 shows whether OBS passes it through
- A `{big}` template variable or a separate output for big events
- A big exit sequence
- Per-slot jackpot banner, flash or zoom
- A separate "Moments" settings section, if the Animations section grows too long to scan
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| MOM-01 | Streamer can set a size threshold above which events use a different entrance, pause and incoming banner | Pattern 1 (sequence resolver), Pattern 2 (mark at enqueue), Pattern 3 (one hold and announce table), finding F1 (the `moment` message cannot carry two `type` keys) |
| MOM-02 | Streamer can turn on ghost balls that roll while the widget is shown and idle, with no effect on results, outputs or hiding | Pattern 4 (ghost emission), Pattern 6 (overlay ghost flag), idle cost measurement method and the measured baseline (finding F2) |
| MOM-03 | Streamer can turn on a short jackpot zoom toward the winning slot that respects reduced motion | Pattern 7 (zoom on a `.boardView` wrapper, gated by `motionOk()` inside `celebrate`) |
| MOM-04 | Streamer can paste custom entrance or exit keyframes, preview them, and gets a clear message when they are invalid | Pattern 5 (validator plus `fromDisk` fallback), Pattern 8 (overlay guard), Pattern 9 (check route and preview), the browser probes of what `el.animate` throws on and what it silently drops |
</phase_requirements>

## Project Constraints (from CLAUDE.md)

- It is a widget, not a timer: no countdown, timer state or timer UI.
- One FastAPI process, no database, no build step, no microservices.
- camelCase everywhere (Python functions, variables, JSON keys, Pydantic fields); classes PascalCase; module file names single lowercase words (so `keyframes.py`, `moments.py`).
- No em dashes and no horizontal rules in code, comments, docs or UI copy.
- UI copy: sentence case, plain verbs, no all-caps, no exclamation marks except the jackpot banner; errors say what happened and what to do.
- Every source file starts with `SPDX-License-Identifier: AGPL-3.0-or-later`.
- Frontend is plain HTML, CSS and JS in `plinkathon/static`, no frameworks, bundler or CDN. `overlay.*` must run in Chromium 103: no `color-mix()`, CSS nesting, `:has()` or other post-103 features.
- Settings are defined once in `plinkathon/config.py`; the dashboard renders the schema. Use widget hints; do not hand-build settings forms.
- `tuning` in `overlay.js` is the single home for animation feel constants.
- Invariants 1 to 7 (server decides every result; roll at queue time and persist; nothing launches until shown, timed by `entranceTotalMs()`; `/ws` public and read only with no secrets; every write endpoint uses `requireAuth`; outputs never raise; fonts and sounds local).
- Add a test with every behavior change. Visual changes: run the app and screenshot `/overlay?bg` and `/dashboard` before calling it done.
- Shell commands go through `rtk`. Windows scripts are PowerShell 5.1 compatible.
- Done means tests pass, no em dashes outside the license and fonts, README and `docs/` updated, `docs/handoff.md` refreshed, anything unverified listed.
- Global rules that bind the plan: functions under 30 lines, files under 300 lines, nesting at most 3; no new abstraction without two real uses; pin versions; no new dependency this phase.

## Summary

Every server-side piece of this phase fits the existing engine without a new state machine. `updatePresence` already owns the `hidden` or `exiting` to `entering` transition and sets `presenceUntil` from `entranceTotalMs()`; `launchReady` already refuses to launch until presence is `shown`. Choosing the big sequence is a one-branch change at that transition, and an optional `name` argument on `entranceTotalMs` keeps every existing caller and test working. The "already shown" pause and the incoming banner are best modelled as one small table of holds keyed by drop id, checked by an `announceMoments` step that runs every tick before `launchReady`, so the big-entrance case and the already-shown case share one code path and both are testable with the existing `FakeClock` plus a captured `broadcast`.

Two locked details need a correction or a guard before they are built. First, the locked `moment` message lists `"type"` twice (the message type and the event type), which JSON cannot hold; the existing `drop` and `landed` messages nest their payload, so the moment should too (`"drop": {...}`). Second, measured in headless Chromium this session, the overlay's idle cost today is not near zero: an idle shown board costs about 36 ms of renderer CPU per second, and an empty always-on `requestAnimationFrame` loop alone costs about 22 ms per second against 0.03 ms for a static page. The render loop "skips drawing" but never stops scheduling frames. Making the loop stop when nothing moves is a small, contained overlay change and is what actually makes criterion 2 ("idle cost stays near zero") true; ghosts then cost only while one is in the air.

The keyframe work is mostly a validator. Probes in Chromium 159 confirmed the split the validator must cover: `el.animate` throws a `TypeError` for out-of-order or out-of-range offsets, invalid easings (including `cubic-bezier` with x outside 0 to 1, `steps(0)` and `steps(1, jump-none)`) and non-object frames, but silently accepts unknown properties (including `backgroundImage: url(...)`), unparsable transform values and the separate `scale` property. MDN compat data puts `scale`, `translate` and `rotate` at Chrome 104, one release past the OBS 30 floor. Python's `json.loads` accepts `NaN` and `Infinity`, which `JSON.parse` in the overlay rejects, so the validator must pass `parse_constant`. Pydantic 2.14.4 supports the `fromDisk` clear-then-fall-back chain (field validator clears, `model_validator(mode="after")` resets a `custom` effect to `fade`), probed this session.

**Primary recommendation:** build in four slices that each end green: (1) `keyframes.py` validator, settings fields and the disk fallback, (2) the sequence resolver, mark at enqueue, holds and `moment` and `widget.sequence` messages with fake-clock tests, (3) ghost emission plus the self-stopping render loop and the idle measurement script, (4) overlay and dashboard (custom keyframes with the guard, big entrance, banner, ghost flag, zoom, check route, timeline row), closed by `tests/checkMoments.py`.

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| Decide "big" for a unit | API / Backend (`engine.enqueueUnit`) | Storage (`queue.json` `big` key) | The unit count is only known at enqueue; persisted so a restart replays the same moment |
| Choose and time the big sequence | API / Backend (`updatePresence`, `AnimationSettings.sequence`) | Browser (plays the named sequence) | Invariant 3 and decision 5: the server's wait must match what viewers see |
| Hold and announce a big drop | API / Backend (holds table, `announceMoments`) | Browser (banner) | Same reason: the pause delays the launch and the outputs |
| Ghost ball path and timing | API / Backend (tick loop) | Browser (draws it) | Invariant 1 wording: no randomness in the browser outside `?demo` |
| Ghost drawing, zoom, banner look | Browser (`overlay.js`, `overlay.css`) | none | Presentational only, no effect on results |
| Keyframe validation | API / Backend (`keyframes.py` via Pydantic) | Browser (try/catch guard) | Server is authoritative on every load path; the guard covers anything that slips through |
| Live keyframe check while typing | API / Backend (`POST /api/keyframes/check`) | Browser (dashboard debounced call) | One validator, no duplicate in JS |
| Settings persistence and upgrade | Storage (`settings.json` through `SettingsStore`) | API (`fromDisk` context) | New fields optional with defaults; bad values cleared on load, refused on save |

## Standard Stack

No new library. Everything is in the current stack, verified this session.

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| Pydantic | 2.14.4 in `.venv` [VERIFIED: `.venv/Scripts/python.exe -c "import pydantic; print(pydantic.VERSION)"`] | Settings model, `field_validator`, `model_validator(mode="after")` with `ValidationInfo.context` | Already the settings layer; the `fromDisk` context pattern is in place |
| FastAPI | 0.165.2 in `.venv` [VERIFIED: same probe] | One new `POST` route | Existing routes and `requireAuth` |
| Python `json` (stdlib) | 3.13.13 | Parse keyframes, with `parse_constant` to refuse `NaN` and `Infinity` | Stdlib does it in one call |
| Web Animations API | Chromium 103 floor | Custom keyframes, zoom | Already used by `playPresence` and the shake |

### Supporting (test only, not a project dependency)
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| pytest | from `pip install -e ".[dev]"` (`pytest>=8` in `pyproject.toml`) | Unit and API tests | Every behavior change |
| Playwright (system Python) | 1.65.3, Chromium 159.0.8154.6 headless [VERIFIED: probe this session] | `tests/checkMoments.py`, `tests/checkIdle.py` | Browser checks and the idle measurement |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| Hand-written allowlist parser for transform and filter | A CSS parser package | A new dependency for 12 function names; the grammar needed is a regex per function. Not worth a Tier 2 dependency |
| Server-sent ghost paths | Overlay-rolled ghosts | Owner question 1; would change invariant 1's wording |

**Installation:** none. No package is added this phase.

## Package Legitimacy Audit

Not applicable: this phase installs no external package. The only third-party code used is already in `.venv` (Pydantic, FastAPI) or is the test-only Playwright on the system Python that the existing `tests/check*.py` scripts already use.

**Packages removed due to [SLOP] verdict:** none
**Packages flagged as suspicious [SUS]:** none

## Architecture Patterns

### System Architecture Diagram

```
 event in (/api/events, /api/hook)
        |
        v
 EventIntake (dedupe, gift grouping window)  --flushDue-->  unit {count, type, ...}
        |
        v
 enqueueUnit: planDrops -> roll each part
        |-- board off or queue full --> resolve(instant) --> land --> outputs, OBS, /ws landed   (never big)
        |
        `-- queued: first queued drop of a unit with type != custom and count >= bigEventAt gets big: true
                      |
                      v  (queue.json persisted)
 tick (every 100 ms) -------------------------------------------------------------------------.
   1. updatePresence: hidden/exiting + wanted?                                                |
        any queued big drop? --yes--> sequence "big", presenceUntil = now + entranceTotalMs("big")
                             --no---> sequence "normal"                                        |
        broadcast widget {state: enter, sequence}                                             |
   2. announceMoments: head big drop has no hold? -> hold = (now, now + bigBeatMs)            |
        (after a big entrance the hold was set at the transition: (presenceUntil - bigBeatMs, presenceUntil))
        now >= announceAt and not announced -> broadcast moment {kind: incoming, drop{...}, durationMs}
   3. launchReady: presence shown? head drop held and now < releaseAt? -> stop                |
        else launch -> broadcast drop -> outputs (fireOn drop)                                 |
   4. maybeGhost: shown, queue and inFlight empty, board on, ghosts on, no reduce motion,     |
        interval passed, lands before the widget wants to hide -> broadcast attract {path,...} |
 <---------------------------------------------------------------------------------------------'
        |
        v
 /ws (public, read only) --> overlay: widget(sequence) -> playPresence(effect of that sequence, guard)
                                      moment -> .incoming banner
                                      attract -> spawnBall(ghost) (no tag, sound, feed, effects)
                                      landed jackpot -> celebrate -> zoom .boardView (motionOk)
                          --> dashboard: ignores attract and moment (unknown types fall through)
```

### Recommended Project Structure
```
plinkathon/
  keyframes.py   # NEW, pure: parse and check keyframe text, return a message or None
  moments.py     # NEW, pure helpers: isBigUnit, firstBigDrop, ghostDue, attractMessage, momentMessage
  config.py      # new fields, sequence(), entranceTotalMs(name), validators wired to keyframes.py
  engine.py      # thin calls: mark at enqueue, sequence at transition, holds, announce, ghost
  app.py         # POST /api/keyframes/check
  static/
    overlay.js   # sequence-aware playPresence with guard, ghost flag, zoom, banner, self-stopping loop
    overlay.html # .boardView wrapper, .incoming element
    overlay.css  # .incoming, .boardView, stable class list
    dashboard.js # check line, preview gating, second timeline row, Play big entrance
tests/
  test_keyframes.py  # NEW hostile inputs and disk fallback
  test_core.py       # sequence, holds, ghosts with FakeClock
  test_api.py        # check route auth and Origin, /ws message shapes
  checkMoments.py    # NEW browser checks
  checkIdle.py       # NEW idle cost measurement, prints that it ran in a browser
```
`engine.py` is 437 lines and `config.py` 518 [VERIFIED: `wc -l` this session], both already over the 300-line rule. Put the pure logic in `moments.py` and `keyframes.py` so the engine grows by calls, not bodies (Tier 2 module split, implementer's discretion per CONTEXT).

### Pattern 1: One sequence resolver with a default name
**What:** `sequence(name)` returns the fields; `entranceTotalMs(name="normal")` reads it. The default keeps `testEntranceGatesTheFirstBall` and every other caller unchanged.
**Source of the current code** [VERIFIED: plinkathon/config.py:344-352]:
```python
    def entranceTotalMs(self) -> int:
        if self.reduceMotion:
            return min(self.enterDurationMs, 300) + self.beatMs
        return self.enterDurationMs + self.staggerMs + self.beatMs
```
**Recommended shape:**
```python
    def sequence(self, name: str = "normal") -> dict:
        if name == "big":
            return {"effect": self.bigEnterEffect, "durationMs": self.bigEnterDurationMs, "easing": self.bigEnterEasing, "beatMs": self.bigBeatMs}
        return {"effect": self.enterEffect, "durationMs": self.enterDurationMs, "easing": self.enterEasing, "beatMs": self.beatMs}

    def entranceTotalMs(self, name: str = "normal") -> int:
        seq = self.sequence(name)
        if self.reduceMotion:
            return min(seq["durationMs"], 300) + seq["beatMs"]
        return seq["durationMs"] + self.staggerMs + seq["beatMs"]
```
The overlay mirrors the same four field names in a small `sequenceOf(a, name)`; with reduce motion it already forces `fade` and caps the duration at 300 ms (`overlay.js:702-704`), which matches.

### Pattern 2: Mark big at enqueue, on the first queued drop
**Current code** [VERIFIED: plinkathon/engine.py:173-184]:
```python
    def enqueueUnit(self, unit: dict) -> None:
        board = self.settings.board
        useBoard, parts = planDrops(unit, self.settings.events, board.enabled)
        for baseMs in parts:
            countShare = unit["count"] if len(parts) == 1 else max(1, round(unit["count"] / len(parts)))
            if not useBoard:
                self.resolve(self.makeDrop(unit, passThrough(baseMs), countShare), instant=True)
            elif len(self.queue) >= board.maxQueuedBalls:
                self.resolve(self.makeDrop(unit, rollDrop(board.slots, baseMs), countShare), instant=True)
            else:
                self.queue.append(self.makeDrop(unit, rollDrop(board.slots, baseMs), countShare))
        self.saveQueue()
```
Add a local `bigPending = isBigUnit(unit, anim.bigEventAt)` before the loop and, in the `else` branch only, set `drop["big"] = True` and clear `bigPending`. Instant branches never mark. Do not add `big` to the `makeEntry` key list (`engine.py:276`), so results, `results.jsonl`, outputs and `/ws` `drop` and `landed` are unchanged (the `{big}` template variable is deferred).

`isBigUnit`: `threshold > 0 and unit["type"] != "custom" and unit["count"] >= threshold`. See finding F4 for why custom events are excluded.

### Pattern 3: One holds table for both big cases
**Current transition and launch gate** [VERIFIED: plinkathon/engine.py:208-231 and 240-256]:
```python
    def setPresence(self, state: str, now: int, lastsMs: int = 0) -> None:
        self.presence = state
        self.presenceUntil = now + lastsMs
        if state in ("entering", "exiting"):
            self.broadcast({"type": "widget", "state": "enter" if state == "entering" else "exit"})
...
        if self.presence in ("hidden", "exiting") and wanted:
            self.setPresence("entering", now, anim.entranceTotalMs())
...
    def launchReady(self) -> None:
        board = self.settings.board
        now = self.clock()
        if self.presence != "shown":
            return  # wait for the entrance to finish
        for drop in self.queue:
            if len(self.inFlight) >= board.maxBallsInFlight or now - self.lastLaunchMs < board.dropSpacingMs:
                break
            if drop["state"] != "queued":
                continue
```
**Recommended:**
- `self.holds: dict[str, dict] = {}` mapping dropId to `{"announceAt", "releaseAt", "announced"}`.
- At the `entering` transition, `name = "big" if firstBigDrop(self.queue) else "normal"`; `setPresence("entering", now, anim.entranceTotalMs(name), sequence=name)` adds `"sequence": name` to the `widget` message. If big, `holds[drop["dropId"]] = {"announceAt": presenceUntil - beat, "releaseAt": presenceUntil, "announced": False}` where `beat` is `bigBeatMs`.
- `announceMoments()` runs every tick after `updatePresence`. When presence is `shown`, the next queued drop (the one `launchReady` would launch next) is big and has no hold, it adds `{"announceAt": now, "releaseAt": now + bigBeatMs}`. Any hold whose `announceAt` has passed and is not announced broadcasts the moment once. It must run while `entering` too, so the big-entrance banner fires on time.
- In `launchReady`, before launching a drop: `hold = self.holds.get(dropId)`; if `hold and now < hold["releaseAt"]`: `break` (the queue behind it waits, order kept). On launch, `self.holds.pop(dropId, None)`.
- `peek` keeps the normal sequence (decided).
- With 100 ms ticks the banner can start up to 100 ms after the pause starts; the release uses the same clock, so the ball never launches before the pause ends.
- Extract the tick body into a sync `tickOnce()` so fake-clock tests can drive the whole order (`updatePresence`, `announceMoments`, `launchReady`, `maybeGhost`) without the 100 ms sleep. Current loop [VERIFIED: plinkathon/engine.py:362-375]: `for unit in self.intake.flushDue(self.clock()): self.enqueueUnit(unit)`, `self.updatePresence()`, `self.launchReady()`, `if tick % 100 == 0: self.broadcastStatus()`, inside `try`/`except Exception`.

### Pattern 4: Ghost emission that cannot touch results
**What:** `maybeGhost()` after `launchReady`. Conditions: `anim.ghostBalls`, not `anim.reduceMotion`, `board.enabled`, `presence == "shown"`, `not self.queue`, `not self.inFlight`, interval passed, and (with `autoHide`) the ghost lands before the widget wants to hide.
**Wanted-visible rule it must not feed** [VERIFIED: plinkathon/engine.py:204-206]:
```python
    def wantsVisible(self, now: int) -> bool:
        hold = self.settings.animation.holdAfterMs
        return bool(self.queue) or bool(self.inFlight) or now < self.lastActivityMs + hold or now < self.peekUntil
```
**Recommended:**
```python
    def maybeGhost(self) -> None:
        now = self.clock()
        if not ghostAllowed(self, now):  # moments.ghostDue(...) with the conditions above
            return
        board = self.settings.board
        self.lastGhostLandsMs = now + board.dropDurationMs
        self.broadcast(attractMessage(board.slots, board.dropDurationMs))
```
- `attractMessage` uses `pickSlot` and `buildPath(len(slots) - 1, index)` [VERIFIED: plinkathon/plinko.py:17-28] and returns `{"type": "attract", "path", "slotIndex", "slotCount", "durationMs"}`.
- Count the interval from the ghost's landing (`lastGhostLandsMs`), not its send, together with `lastActivityMs` and `lastLaunchMs`: `now >= max(lastActivityMs, lastLaunchMs, lastGhostLandsMs) + ghostEveryMs`. Ghosts then never overlap even with a 20 s fall time, and "time between ghost balls" means idle time, matching the copy "Counted from the last landing, launch or ghost ball." (Tier 2, reversible.)
- Lands-before-hide guard (with `autoHide` on): `now + dropDurationMs + 700 <= max(lastActivityMs + holdAfterMs, peekUntil)`. Without it, at the defaults (`holdAfterMs` 3500, `dropDurationMs` 3500, `ghostEveryMs` at least 2000), a ghost would launch at 2 s and be cut mid-air by the exit at 3.5 s. With it, ghosts with auto-hide on appear only when "Stay on screen" is long enough, which the description should say (finding F5).
- Never touch `lastLaunchMs` (it paces `dropSpacingMs`), `lastActivityMs`, `queue`, `recent`, `stats`, `dispatch`, `notifyObs` or `writeLog`.

### Pattern 5: Validator plus the disk fallback chain
**Existing helper** [VERIFIED: plinkathon/config.py:51-59]:
```python
def clearOrRefuse(value: str, info: ValidationInfo, kind: str, message: str) -> str:
    if info.context and info.context.get("fromDisk"):
        print(f"[plinkathon] settings.json: {info.field_name} {value!r} was cleared ({message})")
        return ""
    raise PydanticCustomError(kind, message)
```
**Load path** [VERIFIED: plinkathon/config.py:504-514]: `Settings.model_validate_json(..., context={"fromDisk": True})`; any exception moves the whole file to `settings.broken.json` and starts fresh, which also replaces the API token. So every keyframe problem on disk must be cleared, never raised.
**Recommended chain (probed this session with Pydantic 2.14.4):**
1. `@field_validator("customEnterKeyframes", "customExitKeyframes")` calls `keyframes.problem(text, kind)`. A problem on save raises `PydanticCustomError("keyframes", message)` (loc `animation > customEnterKeyframes`). From disk it clears with a keyframes-specific print that omits the value (the value can be kilobytes): `[plinkathon] settings.json: customEnterKeyframes was cleared ({message}). Custom keyframes effects play a fade.` This keeps the existing prefix and the `settings.json: {field} ` shape the phase 3 test counts (finding F7).
2. `@model_validator(mode="after")` with `info: ValidationInfo`: for each of `enterEffect`, `bigEnterEffect` (both read `customEnterKeyframes`) and `exitEffect` (reads `customExitKeyframes`), when the effect is `custom` and its text is empty: on save raise the empty-and-custom copy; from disk set the effect to `"fade"` and print one line. Use a model validator, not a field validator, because Pydantic does not run field validators on omitted fields with defaults, and a hand-edited file may omit the keyframe key. Probe output: `cleared`, `fell back to fade`, `animation=Anim(enterEffect='fade', customEnterKeyframes='')`; the save path gave loc `['animation', 'customEnterKeyframes']` for the content error and `['animation']` for the empty-and-custom error.
3. The file on disk is not rewritten by a load (`SettingsStore.load` only writes when it starts fresh), so a cleared value is cleared in memory until the next save; the phase 3 test `testSettingsFrom020LoadUnchanged` asserts the bytes stay the same and must keep passing.

**Validator rules beyond CONTEXT (from the probes):**
- `json.loads(text, parse_constant=refuse)`: Python accepts `NaN`, `Infinity` and `-Infinity` by default (probe printed `[{'opacity': nan}, {'opacity': inf}]`); `JSON.parse` in the overlay would throw on them.
- `json.JSONDecodeError` carries `lineno` and `colno` (probe: `decode error 2 2 Expecting ',' delimiter`), which fills the bad-JSON copy.
- Measure 4 KB as `len(text.encode("utf-8")) > 4096`, before parsing.
- `cubic-bezier(x1, y1, x2, y2)`: x1 and x2 in 0 to 1 (y may overshoot; the app's own `bounce` uses 1.56). `steps(n)` or `steps(n, start|end)` with n 1 to 60. Do not accept `jump-none` (needs n at least 2) or `linear(...)` (Chrome 113, past the floor) [ASSUMED for the 113 version].
- Easing names in a frame (`smooth`, `bounce` ...) are app names, not CSS. The overlay must map them through its `easings` table before `animate`, or `el.animate` throws `'wobbly' is not a valid value for easing`-style errors (finding F6).
- Opacity must be a JSON number (the browser would also take `"0.5"`, but the rule is simpler as numbers only).
- Recommended caps (implementer's discretion): translate up to 3000 px (the `slideDistance` cap) or 300 percent; scale 0 to 4; rotate up to 3600 deg (or 10 turn, 62.83 rad); skew up to 80 deg; perspective 100 to 10000 px; blur 0 to 40 px; brightness, contrast, saturate 0 to 4 (or 400 percent); grayscale, invert, sepia, opacity 0 to 1 (or 100 percent); hue-rotate up to 3600 deg; at most 8 functions in one value. `clipPath`: only `inset(...)` with 1 to 4 lengths or percentages, and `circle(r at x y)`. No `drop-shadow` (needs color syntax), no `matrix` (unbounded). Unitless `0` allowed for lengths and angles (the app already writes `translateX(0)`).
- Number token: `^-?(?:\d+(?:\.\d+)?|\.\d+)(?:px|%|deg|rad|turn)?$` (no exponent).

### Pattern 6: Overlay ghost flag
- `handle` gains `attract`: ignore when `document.hidden`, or `state.presence !== "shown"`, or the board block is hidden; otherwise `spawnBall({ ghost: true, path, slotIndex, slotCount, durationMs })`. `spawnBall` already refuses a path whose length does not match the current rows [VERIFIED: overlay.js:280-283, `if (!g || els.boardBlock.hidden || !drop.path || drop.path.length !== g.rows) return false;`].
- In `ballPosition`, skip `sound.tick(a.row)` for ghosts (keep the peg hit so wobble and glow follow their toggles).
- In `landBall`, a ghost sets `landedAt` only: no `buckets.set`, no `landingEffects` (floater, celebrate, confetti, `playLanding`).
- In `drawBoard`, multiply `pos.alpha` by `tuning.ghostAlpha` and skip the name tag branch; `drop.count` is undefined so the batch badge never draws.
- `keepAnimating(durationMs + tuning.settleMs + 100)` for a ghost instead of `+ 2500`, and no `keepAnimating(2600)` on its landing. The 2.5 s tails exist for floaters and confetti that ghosts never make; this cuts redraw time per ghost by about 40 percent at the default fall time.
- On `setPresence("exiting")`, drop ghost balls: `state.balls = state.balls.filter((b) => !b.drop.ghost)`.

### Pattern 7: Jackpot zoom on a wrapper
- `overlay.html`: `<div class="boardView" id="boardView"><canvas id="board" ...></canvas></div>` inside `boardBlock`, then `.incoming`, then `.banner`. The existing rule `.boardBlock canvas { display: block; }` still matches (descendant selector). The bundled themes have no selector that a wrapper breaks; `neon.css:21` has `.board canvas`, which matches nothing today (no element has class `board`), recorded under Deferred.
- In `celebrate`, after the gap check, `if (a.jackpotZoom && motionOk()) zoomTo(drop.slotIndex)`:
```javascript
function zoomTo(slotIndex) {
  const g = state.geometry;
  const big = `scale(${tuning.zoomScale})`;
  els.boardView.style.transformOrigin = `${slotX(g, slotIndex)}px ${g.bucketTop + g.bucketH / 2}px`;
  els.boardView.animate(
    [{ transform: "scale(1)" }, { transform: big, offset: 0.25 }, { transform: big, offset: 0.65 }, { transform: "scale(1)" }],
    { duration: tuning.zoomMs, easing: "ease-in-out" },
  );
}
```
  Geometry is in canvas CSS pixels (`layoutBoard` sets `style.width` to `boardWidth` and scales the context by `devicePixelRatio`), so `slotX` is the right origin unit.
- Call `keepAnimating(tuning.zoomMs)` is not needed for the zoom itself (Web Animations runs on the compositor), but `celebrate` already calls `keepAnimating(2600)`.

### Pattern 8: Overlay guard for custom keyframes
**Current code** [VERIFIED: plinkathon/static/overlay.js:700-719]:
```javascript
function playPresence(entering) {
  const a = anim();
  const reduce = !motionOk();
  const effect = reduce ? "fade" : entering ? a.enterEffect : a.exitEffect;
  const duration = Math.min(entering ? a.enterDurationMs : a.exitDurationMs, reduce ? 300 : 99999);
  const easing = easings[entering ? a.enterEasing : a.exitEasing] || easings.smooth;
  parts().forEach((el, index) => {
    ...
    const [hidden, shown] = frames(effect, el);
    const delay = reduce ? 0 : index * a.staggerMs;
    const keyframes = entering ? [midway ? current : hidden, shown] : [current, hidden];
    if (duration === 0 || effect === "none") return settle(el, entering);
    const run = el.animate(keyframes, { duration, delay, easing, fill: "both" });
    run.onfinish = () => settle(el, entering);
  });
}
```
**Recommended:** take a `name` argument and read `sequenceOf(a, name)` for entrances. For `custom`, build the keyframes from the parsed text (entrance or exit field), mapping per-frame easing names through `easings`, and play them as written (no `midway` blend). Wrap the build and `el.animate` in one `try`; in `catch`, `console.warn("plinkathon: custom keyframes could not play (" + reason + "), playing a fade")` and retry with the `fade` pair; if that also throws, `settle(el, entering)` at once. An empty or unparsable custom text goes straight to `fade`. The older overlay's `frames()` default branch returns `[{ opacity: 1 }, { opacity: 1 }]`, so an old cached overlay that receives `custom` shows the board instantly and stays visible (good forward behavior).

### Pattern 9: Check route and preview gating
- Route: `class KeyframeCheck(BaseModel): kind: Literal["enter", "exit"]; text: str = Field("", max_length=65536)`; `@app.post("/api/keyframes/check", dependencies=[Depends(requireAuth)], tags=["settings"])` returns `{"ok": message is None, "message": message or ""}` with status 200 (a refusal is a normal answer, not a 422). `requireAuth` already runs `checkOrigin` first [VERIFIED: plinkathon/security.py:77-78, `async def requireAuth(request: Request) -> None:` then `checkOrigin(request)`].
- Dashboard: `apiFetch` opens the token dialog on 401 and retries [VERIFIED: plinkathon/static/dashboard.js:140-143, `if (resp.status === 401) { await askForToken(); return apiFetch(path, options); }`], which is the behavior UI-SPEC wants. Seed the "passed" texts from the saved settings on load (the server already validated them), so the preview plays saved custom keyframes without a request.
- `previewView` (dashboard.js:314-319) replaces a keyframe text with `""` unless it equals the last passed text for that field.
- The textarea renderer has no placeholder or check support today [VERIFIED: plinkathon/static/dashboard.js:497-502]: add `placeholder` and `check` schema hints through `widget("textarea", rows=6, check="keyframes", placeholder=...)` and read `prop.placeholder` and `prop.check` there.
- Replay hook today waits `enterDurationMs + staggerMs` [VERIFIED: overlay.js:766-770]; the new hook takes `sequence` and waits `entranceTotalMs`-equivalent (`durationMs + staggerMs + beatMs` of that sequence), showing the sample banner for the big one.

### Anti-Patterns to Avoid
- **Two `type` keys in the `moment` message:** see finding F1. Nest the drop fields.
- **HTML-escaping then `textContent`:** the banner text must be filled by plain string replacement and set with `textContent`. Reusing `describe()`'s `escapeHtml` and then `textContent` shows `a&amp;b` for a user named `a&b`.
- **Counting ghosts in `wantsVisible` or touching `lastLaunchMs`:** breaks auto-hide or delays real balls by `dropSpacingMs`.
- **Animating `boardBlock` for the zoom:** it carries the presence animation and the shake; concurrent transform animations on one element override each other.
- **Relying on the browser to reject bad keyframes:** unknown properties and bad values are silently dropped (probed), so a bad entrance plays as nothing, with no error to catch.
- **Raising from a validator on the disk path:** moves the whole `settings.json` aside and resets the API token.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Settings upgrade with new fields | A migration step or version field | Optional fields with defaults (existing pattern) | Old files already load unchanged this way; the 0.2.0 fixture test proves it |
| Clear-on-load for bad values | A separate sanitizer pass | `fromDisk` validation context plus `model_validator(mode="after")` | One model, every load path, probed working |
| Debounce | A new timer helper | `debounce` in `dashboard.js:52` | Already there |
| Random slot for ghosts | Overlay randomness | `pickSlot` and `buildPath` in `plinko.py` | Keeps invariant 1 and the slot weights |
| Banner restart | A new animation system | The jackpot banner's remove, reflow, add pattern (`overlay.js:406-409`) | Same behavior, same Chromium 103 safety |
| Token prompt for the check route | A new auth flow | `apiFetch` 401 handling | Existing UX |

**Key insight:** every hard part of this phase (timing, persistence, validation, auth) already has a pattern in the code. The phase is mostly wiring new fields through those patterns plus one validator.

## Persisted State Considerations

Not a rename phase, but two stored formats change, so they are listed explicitly.

| Category | Items Found | Action Required |
|----------|-------------|-----------------|
| Stored data | `queue.json` gains an optional `big` key on drops; `settings.json` gains `bigEventAt`, `bigEnterEffect`, `bigEnterDurationMs`, `bigEnterEasing`, `bigBeatMs`, `ghostBalls`, `ghostEveryMs`, `jackpotZoom`, `customEnterKeyframes`, `customExitKeyframes`, `incomingText`, and the `custom` effect value | Code only: read with `drop.get("big")`; defaults keep old files unchanged. Test old `queue.json` and old `settings.json` load |
| Live service config | None: no external service stores these names (verified by reading `engine.py` and `obs.py`, which send only results) | None |
| OS-registered state | None | None |
| Secrets and env vars | None: no new secret, no `secret` widget hint, `redact.py` unchanged | None |
| Build artifacts | `packaging` serves `static/*` by glob in `pyproject.toml` (`plinkathon = ["static/*", ...]`); new modules are in `plinkathon/` | None. Downgrade risk only: a file saved with `custom` and loaded by an older build fails the `Literal` and is moved to `settings.broken.json` (record in the handoff, no action) |

## Common Pitfalls

### Pitfall 1: The always-on render loop is the idle cost
**What goes wrong:** the overlay looks idle but keeps scheduling `requestAnimationFrame` 47 to 60 times a second.
**Why it happens** [VERIFIED: plinkathon/static/overlay.js:806-812]:
```javascript
function frame(now) {
  if (state.config && state.geometry && !els.boardBlock.hidden && (state.dirty || now < state.animateUntil)) {
    drawBoard(now);
    state.dirty = false;
  }
  requestAnimationFrame(frame);
}
```
**Evidence** (headless Chromium 159.0.8154.6, 20 s windows, this session, not OBS): static page with no rAF 0.03 ms renderer CPU per second; empty rAF loop 21.77 ms/s; current overlay idle and shown 36.37 ms/s renderer plus 9.48 ms/s GPU process; `?demo` (a ball every 1.9 s) 203.11 ms/s renderer.
**How to avoid:** make the loop self-stopping: a `requestDraw()` that schedules one frame only if none is pending; `frame` reschedules only while `state.dirty || now < state.animateUntil`. Every place that sets `state.dirty = true` or calls `keepAnimating` calls `requestDraw()` (today: `applyConfig` through `layoutBoard`, font load, resize, `keepAnimating`). Tier 2 (internal, reversible by restoring the unconditional call).
**Warning signs:** `checkIdle.py` reports more than a few ms/s with ghosts off.

### Pitfall 2: Ghosts that never appear, or get cut mid-air
**What goes wrong:** with auto-hide on and defaults, there is no window for a ghost: `holdAfterMs` 3500 is shorter than the minimum gap of 2000 plus a 3500 ms fall.
**How to avoid:** the lands-before-hide guard in Pattern 4, plus a description line (finding F5). The overlay still drops a ghost in the air when the exit starts, as a backstop.

### Pitfall 3: `NaN` passes the server and breaks the overlay
**What goes wrong:** `json.loads` accepts `NaN` and `Infinity`; `JSON.parse` throws on them.
**How to avoid:** `parse_constant` that raises. Test it in `test_keyframes.py`.

### Pitfall 4: Valid per the server, `TypeError` in the browser
**What goes wrong:** `el.animate` throws for app easing names in frames, `cubic-bezier` x outside 0 to 1, `steps(0)`, `steps(1, jump-none)`, non-monotonic or out-of-range offsets, non-object frames and a bad `composite` value (all probed).
**How to avoid:** the validator rules in Pattern 5, the easing-name mapping in the overlay, and the guard as the backstop.

### Pitfall 5: Silent no-op properties
**What goes wrong:** `scale`, `translate`, `rotate` (Chrome 104 per MDN compat data), unknown keys and unparsable values are accepted by `el.animate` and do nothing, or in the case of `backgroundImage: url(...)` would load a third-party resource.
**How to avoid:** allowlist keys and value grammar on the server; never pass through a key the validator did not name.

### Pitfall 6: Banner and moment timing at 100 ms ticks
**What goes wrong:** a test that advances the fake clock by exactly `bigBeatMs` and expects the banner and the launch in the same tick can be off by one ordering step.
**How to avoid:** `tickOnce()` runs `announceMoments` before `launchReady`; tests assert on `presenceUntil` and hold boundaries with `- 1` and `+ 0` steps, as `testExitAfterHold` does.

### Pitfall 7: Launching needs a running loop in tests
**What goes wrong:** `launchReady` calls `asyncio.create_task(self.fly(...))`, which raises without a running event loop; the existing presence tests avoid it by only asserting before launch.
**How to avoid:** tests that need a launch run inside `asyncio.run(...)` (the `test_obs.py` pattern) and cancel `engine.inFlight` tasks at the end, or replace `engine.fly` with a no-op coroutine on the instance. Capture messages with `engine.broadcast = sent.append` on the instance.

### Pitfall 8: Windows venv launcher in check scripts
**What goes wrong:** `.venv\Scripts\python.exe` is a launcher with a child process; after `terminate()` the child can hold the log file for a moment, so deleting the scratch folder right away fails with WinError 32 (seen this session; no process was left behind).
**How to avoid:** close the log file, then retry the folder removal briefly or leave the scratch folder for the OS; never kill by name.

## Code Examples

### `moment` message, nested like `drop` and `landed`
```python
# moments.py
def momentMessage(drop: dict, durationMs: int) -> dict:
    keys = ("dropId", "user", "type", "tier", "count")
    return {"type": "moment", "kind": "incoming", "durationMs": durationMs, "drop": {k: drop.get(k) for k in keys}}
```
Every nested key is already public in the `drop` message (`publicEntry` strips only `deliveries` [VERIFIED: plinkathon/engine.py:147-150, `return {k: v for k, v in entry.items() if k != "deliveries"}`]).

### Fake-clock test shape
```python
def testBigUnitUsesTheLongerEntrance(tmp_path):
    clock = FakeClock()
    engine = Engine(tmp_path, clock=clock)
    engine.settings.animation.bigEventAt = 10
    sent = []
    engine.broadcast = sent.append
    engine.handleEvent(InboundEvent(type="gift", user="a", count=10))
    engine.updatePresence()
    assert sent[-1] == {"type": "widget", "state": "enter", "sequence": "big"}
    assert engine.presenceUntil == clock.now + engine.settings.animation.entranceTotalMs("big")
    clock.now = engine.presenceUntil - 1
    engine.updatePresence()
    engine.launchReady()
    assert engine.queue[0]["state"] == "queued"
```
A gift with `count` above 1 is a bomb and becomes a unit at once (`events.py:136-142`, `return "accepted", [unit]`); only single gifts wait in the grouping window, so a test that builds a big unit from single gifts must call `engine.intake.flushDue(clock.now, force=True)` and enqueue the units, as `tickOnce()` does.

### Idle measurement (method proven this session)
```python
# checkIdle.py core: renderer CPU from the browser-level CDP session, task time from the page session
browserCdp = browser.new_browser_cdp_session()
info = browserCdp.send("SystemInfo.getProcessInfo")["processInfo"]
rendererCpu = sum(p["cpuTime"] for p in info if p["type"] == "renderer")
cdp = page.context.new_cdp_session(page)
cdp.send("Performance.enable")
taskSeconds = {m["name"]: m["value"] for m in cdp.send("Performance.getMetrics")["metrics"]}["TaskDuration"]
```
Run the same window (at least 60 s, 20 s was enough to separate the cases above) with ghosts off and on, `autoHide` off, sound off, against a scratch server on a free port. Print `measured in headless Chromium <version>, not OBS` as the first line. Phase 2 can point the same functions at a CEF debug port with `connect_over_cdp` [ASSUMED: that OBS exposes one, see Open Questions].

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Partial keyframes threw in Chromium | Implicit to and from keyframes | Chrome 84 (MDN BCD `api.Element.animate.implicit_tofrom`) | A frame may omit a property; 103 is past this, so the "leave out opacity" copy is safe |
| Transforms only through `transform` | Separate `translate`, `rotate`, `scale` | Chrome 104 (MDN BCD) | Not usable on the OBS 30 floor; refuse them |
| `cubic-bezier` and `steps` only | `linear(...)` easing | Chrome 113 [ASSUMED] | Not usable on the floor; refuse it |

**Deprecated/outdated:** the handoff line "the render loop skips idle frames" (docs/handoff.md, "Not verified yet" item 1) describes skipping the draw, not the frame; the measurement above shows the difference. Update the handoff wording when the loop changes.

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | `el.animate` in Chromium 103 throws the same `TypeError`s seen in Chromium 159 (offsets, easing, non-object frames) | Pattern 8, Pitfall 4 | Low: the guard catches throws either way; only the fallback path would change |
| A2 | `linear()` easing arrived in Chrome 113 | Pattern 5 | None in practice: it is refused regardless |
| A3 | An always-on rAF loop costs CPU in OBS's CEF the way it does in headless Chromium | Pitfall 1 | Medium: if OBS throttles it, the loop change saves less, but it never costs more |
| A4 | OBS can expose a CEF debug port for `connect_over_cdp` reuse in Phase 2 | Code Examples | Low for this phase: Phase 2 owns OBS measurement |
| A5 | Ghost redraw cost while ghosts are on averages roughly a third of the `?demo` figure at defaults (one 3.5 s fall per about 11.5 s) | Pitfall 1 | Low: `checkIdle.py` measures the real number |

## Open Questions

Every question is resolved here or named as an owner question.

1. **Invariant 1 wording for ghost balls.** Owner question (from CONTEXT, carried). Plan builds server-driven ghosts; no UI difference either way.
2. **The check route.** Owner question (from CONTEXT, carried). Plan builds `POST /api/keyframes/check` behind `requireAuth`; the narrower fallback is one removed debounced call.
3. **F1: the `moment` message lists `type` twice.** Resolved: nest the drop fields under `"drop"` like the `drop` and `landed` messages (Tier 1 source: existing code pattern). The locked field list is kept; only the nesting is new. Because `/ws` is a public contract, the owner sees it in the summary; it does not block.
4. **F4: do custom events count as big?** Resolved, Tier 2: no. `count` takes the `amount` alias for custom events (bits or tips), so a 500-bit cheer would read "gifted 500". Stats already exclude custom events from subs (`engine.py:422-423`) and the setting copy says "subs". Reversal: drop the `type != "custom"` condition in `isBigUnit`.
5. **F5: ghosts with auto-hide on.** Resolved technically by the lands-before-hide guard. Copy suggestion for the provisional `ghostBalls` description, owner to confirm with the rest of the UI-SPEC copy: add "With auto-hide on, they need Stay on screen to be longer than one fall."
6. **F2: idle cost baseline.** Resolved, Tier 2: include the self-stopping render loop in this phase, so "near zero" is true with ghosts off; `checkIdle.py` records both cases. If the planner leaves it out, the record must state the baseline cost instead of calling it near zero.
7. **F6: easing names in frames.** Resolved: the overlay maps names through `easings`.
8. **F7: disk console wording.** Resolved: the existing `[plinkathon] settings.json: {field} ...` prefix (existing pattern beats the UI-SPEC's `plinkathon:` draft; the developer-only line is not UI copy), without the value.
9. **Banner text escaping.** Resolved: plain replace plus `textContent`, `{user}` falls back to "someone".
10. **Ghost interval reference point.** Resolved, Tier 2: counted from the ghost's landing time.
11. **Old settings test.** Resolved, Tier 2: keep `testSettingsFrom020LoadUnchanged` and extend its assertions to the new defaults; add a second fixture made from the pre-phase-4 model (commit `5defcdc`, the same `git archive` method `tests/fixtures/README.md` describes) so the phase 3 fields are covered too, and document it in that README.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| Project `.venv` Python | pytest, server for check scripts | yes | 3.13.13 | none needed |
| Pydantic, FastAPI in `.venv` | validators, route | yes | 2.14.4, 0.165.2 | none needed |
| System Python with Playwright | `tests/check*.py`, `checkIdle.py` | yes | Python 3.13.13, Playwright 1.65.3, Chromium 159.0.8154.6 | none needed |
| OBS | real idle cost and Chromium 103 behavior | installed on the test PC, not driven by autonomous runs | 33 (per CONTEXT) | headless Chromium, recorded as such; OBS checks go to the end-of-phase human list and Phase 2 |
| Chromium 103 specifically | the compatibility floor | no | none | MDN compat data plus the rule list in CLAUDE.md; real 103 check stays with Phase 2 |

**Missing dependencies with no fallback:** none.
**Missing dependencies with fallback:** OBS and Chromium 103 (headless Chromium 159 plus compat data).

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest (`pytest>=8`), FastAPI `TestClient`, `httpx.MockTransport`; Playwright scripts outside pytest |
| Config file | `pyproject.toml` `[tool.pytest.ini_options] testpaths = ["tests"]` |
| Quick run command | `.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider tests/test_keyframes.py tests/test_core.py` |
| Full suite command | `.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider` (baseline this session: 199 passed, 2 skipped in 15 s) |
| Browser checks | `python tests/checkMoments.py` and `python tests/checkIdle.py` (system Python with Playwright) |

### Phase Requirements to Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| MOM-01 | Big unit picks big, normal picks normal, `presenceUntil` differs, `widget.sequence` sent | unit (fake clock) | `pytest tests/test_core.py -k "big or sequence" -q` | test_core.py exists, tests new |
| MOM-01 | No launch before the big entrance ends; already-shown hold for `bigBeatMs`; one moment per big unit, split batch announces once; interrupted exit re-enters big; reduce motion shortens both; instant and custom units never big; old `queue.json` loads | unit (fake clock) | `pytest tests/test_core.py -k "big or hold or moment" -q` | new |
| MOM-01 | `moment` message shape on `/ws` carries only public fields | API | `pytest tests/test_api.py -k moment -q` | new |
| MOM-02 | Ghost only when shown and idle; never moves `lastActivityMs`, `lastLaunchMs`, stats, `results.jsonl`, outputs; none with reduce motion, board off or ghosts off; interval from ghost landing; lands-before-hide guard | unit (fake clock) | `pytest tests/test_core.py -k ghost -q` | new |
| MOM-02 | Ghost drawn with no name tag, no sound (audit script synth and files stay 0), no feed entry; dropped on exit | browser | `python tests/checkMoments.py` | new |
| MOM-02 | Idle cost with ghosts off and on, labelled as browser | browser measurement | `python tests/checkIdle.py` | new |
| MOM-03 | Zoom runs on `.boardView` on a jackpot, not with reduce motion, once per gap | browser | `python tests/checkMoments.py` | new |
| MOM-04 | Hostile keyframes refused with the right copy (bad JSON with line and column, `NaN`, `url(`, `var(`, separate `scale`, `iterations`, unknown key, offsets out of order, oversize, entrance ending at opacity 0, bad easing, `cubic-bezier` x out of range, empty plus custom) | unit | `pytest tests/test_keyframes.py -q` | new |
| MOM-04 | Bad keyframes in `settings.json` on disk are cleared, `custom` effects fall back to `fade`, the token survives, no `.broken.json` | unit | `pytest tests/test_keyframes.py -k disk -q` | new |
| MOM-04 | `POST /api/keyframes/check`: ok and refused answers, 401 from another machine without a token, 403 cross-site Origin | API | `pytest tests/test_api.py -k keyframes -q` | new |
| MOM-04 | Custom entrance plays; broken custom entrance (forced through `?preview` postMessage) still ends visible | browser | `python tests/checkMoments.py` | new |
| All | Old settings files load unchanged with the new defaults | unit | `pytest tests/test_sounds.py -k Settings -q` plus the new fixture test | partly exists |

### Sampling Rate
- **Per task commit:** the quick run command for the touched area.
- **Per wave merge:** the full suite command.
- **Phase gate:** full suite green, `checkMoments.py` and `checkIdle.py` pass, screenshots of `/overlay?bg` and `/dashboard` taken, before `/gsd-verify-work`.

### Wave 0 Gaps
- [ ] `tests/test_keyframes.py`: covers MOM-04 validator and disk fallback
- [ ] `tests/checkMoments.py`: browser checks for MOM-01 to MOM-04, built on `tests/checkHarness.py` (`auditScript` already counts oscillators and file buffers for the no-sound check)
- [ ] `tests/checkIdle.py`: idle measurement
- [ ] A small test helper in `test_core.py` that runs a callable inside `asyncio.run` and cancels `engine.inFlight`
- [ ] Pre-phase-4 settings fixture in `tests/fixtures/` with its README entry

## Security Domain

`security_enforcement` is on, ASVS level 1.

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | no new mechanism | existing token and local trust |
| V3 Session Management | no | no sessions |
| V4 Access Control | yes | `requireAuth` on `POST /api/keyframes/check` (invariant 5), which checks Origin first |
| V5 Input Validation | yes | Pydantic models; `keyframes.py` allowlist validator on every load path; `max_length` on the check body |
| V6 Cryptography | no | none |
| V12 Files and Resources | yes | keyframes cannot reference resources (`url(`, `image-set` refused), keeping invariant 7 |
| V14 Configuration | yes | settings upgrade keeps defaults; disk values cleared, never trusted |

### Known Threat Patterns for this stack

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| Keyframe value loads a third-party resource (IP leak) | Information disclosure | Key and value allowlist, blocked tokens, no `url(`; browser probe showed `backgroundImage: url(...)` is otherwise accepted |
| Huge blur, scale or frame count burns the stream PC | Denial of service | Caps, 12 frames, 4 KB, no timing keys (`iterations` refused) |
| Entrance ends invisible while outputs fire | Tampering (invariant 3) | Last-frame opacity rule, `settle` always cancels animations, guard falls back to `fade` |
| Hostile imported `settings.json` | Tampering | Import goes through `PUT /api/settings` and is refused; disk load clears |
| Cross-site page probes the check route | Spoofing | `checkOrigin` inside `requireAuth` |
| New `/ws` messages leak data | Information disclosure | `moment` and `attract` carry only fields the `drop` message already carries; no URLs, errors or secrets |

Honest scope note (from ARCHITECTURE.md section 5): `customCss` already lets a streamer inject any CSS, so the validator's value is clear errors, protection from a hostile file and keeping the overlay alive, not a hard sandbox.

## Deferred (found during research)

- `plinkathon/themes/neon.css:21`: `.board canvas { filter: drop-shadow(...) }` matches nothing (no element has class `board`; the canvas has id `board`). Pre-existing, out of scope.
- `docs/handoff.md` "Not verified yet" item 1 says the render loop skips idle frames; it skips drawing only. Fix the wording with the loop change, or as a docs fix if the loop change is left out.

## Sources

### Primary (HIGH confidence)
- Code read this session: `plinkathon/engine.py`, `config.py`, `app.py`, `plinko.py`, `security.py` (grep plus lines 77-89), `static/overlay.js` (lines 1-70, 130-190, 270-420, 505-580, 620-826), `static/overlay.html`, `static/overlay.css` (1-60), `static/dashboard.js` (130-185, 300-330, 490-510, 715-870), `tests/test_core.py` (170-250), `tests/conftest.py`, `tests/checkHarness.py`, `tests/test_sounds.py` (360-430), `tests/fixtures/README.md`
- Probes run this session: Pydantic 2.14.4 `fromDisk` clear and `model_validator(mode="after")` fallback; Python `json` NaN and decode error positions; Chromium 159 `el.animate` throw and silent-drop behavior (13 cases); CDP `SystemInfo.getProcessInfo` and `Performance.getMetrics`; idle cost of the current overlay, `?demo`, an empty rAF loop and a static page
- MDN browser-compat-data (GitHub raw JSON): `css.properties.scale`, `translate`, `rotate` (Chrome 104); `api.Element.animate.implicit_tofrom` (Chrome 84)

### Secondary (MEDIUM confidence)
- `.planning/research/ARCHITECTURE.md` sections 4 and 5, `.planning/research/PITFALLS.md` pitfalls 6, 7 and 10 (project research, partly from memory there)

### Tertiary (LOW confidence)
- Behavior of OBS's CEF for rAF throttling and debug ports (not checked)

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH, nothing new, versions probed
- Architecture: HIGH, every integration point read in code; the hold table is a design, tested only by reasoning until built
- Pitfalls: HIGH for the probed browser and Python behaviors, MEDIUM for Chromium 103 parity, LOW for OBS

**Research date:** 2026-12-09
**Valid until:** 2027-01-08 (stable stack; the OBS items stay open until Phase 2)

_Researcher: gsd-phase-researcher_
