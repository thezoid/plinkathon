# Phase 4: Bigger moments - Context

**Gathered:** 2026-12-09
**Status:** Ready for planning (provisional items and open owner questions listed below; none blocks planning)

<domain>
## Phase Boundary

Large events feel bigger and the board stays alive while idle, with the server still deciding every result and every wait. An event at or above a size threshold gets its own entrance, a longer pause before its ball and an incoming banner. Ghost balls roll now and then while the widget is shown and idle, and never touch results, outputs, stats or auto-hide. A jackpot can zoom briefly toward the winning slot, never with reduced motion on. A streamer can paste custom entrance or exit keyframes, preview them, and gets a plain message when they are invalid; a broken settings file falls back to a built-in effect and the board still appears.

Out of this phase: a countdown or any timer state (decision 1), per-slot jackpot banners, a "big" variable in output templates, honoring the OS reduced-motion setting, and real OBS measurement (Phase 2; OBS is not driven by autonomous runs).

This discussion ran with the owner asleep. Every answer comes from a cited source or is marked "Provisional, owner to confirm" with the alternatives in 04-DISCUSSION-LOG.md. Phase 3 is built but its provisional decisions are unconfirmed; this phase builds on its landing, confetti and celebrate code as it stands.

</domain>

<decisions>
## Implementation Decisions

### Big events: what counts and how the server marks them
- The server decides. The overlay never picks the big entrance on its own, because presence timing is server state and outputs would fire before viewers see the ball. Source: docs/decisions.md 5, CLAUDE.md invariant 3, ARCHITECTURE.md section 4
- Size is the unit's `count` (the subs in one gift batch, 1 for a single sub), compared at or above the threshold. Source: ROADMAP phase 4 criterion 1 ("at or above"), ARCHITECTURE.md section 4 step 2
- The mark is made at enqueue, from the unit's count, not from each drop's `count`: when gift batches are split into several balls (`groupGiftBatches` off) each drop only carries a share. Only the first drop of a big unit gets `"big": true`, so one gift bomb opens one moment, not one per ball. The key is optional, and a `queue.json` without it loads as normal drops. Refines ARCHITECTURE.md section 4 step 2, which read `count` on the drop. **Reversibility:** costly: the key is persisted in `queue.json` and replayed after a restart
- Threshold setting, Provisional, owner to confirm: one field `bigEventAt` in `AnimationSettings` (integer, 0 to 1000, default 0), where 0 turns big events off, the same "0 means off" rule `jackpotAt` already uses. Default off so a 0.3 `settings.json` behaves exactly as before, the rule phase 3 followed. **Reversibility:** costly: field name and meaning are persisted in `settings.json` and exports
- Instant results (board off, or rolled past `maxQueuedBalls`) get no big moment: there is no ball to wait for. Source: phase 3 CONTEXT (instant results go straight to landing effects)

### Big events: sequence, pause and banner
- One resolver: `AnimationSettings.sequence(name)` for `"normal"` and `"big"` returns effect, duration, easing and pause, and `entranceTotalMs(name)` uses it, so the server's wait and the overlay's animation read the same fields and cannot drift. `reduceMotion` shortens both sequences the same way it shortens today's. Source: ARCHITECTURE.md section 4 step 1, docs/decisions.md 5
- New fields beside the entrance fields, Provisional, owner to confirm on defaults: `bigEnterEffect` (default `zoom`), `bigEnterDurationMs` (default 1200), `bigEnterEasing` (default `bounce`) and `bigBeatMs` (the longer pause, default 1500). The exit stays the normal exit: the requirement names entrance, pause and banner only. **Reversibility:** costly: persisted field names
- Selection happens where the transition happens: moving `hidden` or `exiting` to `entering`, the server picks `"big"` when any queued drop is big, stores the choice and uses that sequence's total for `presenceUntil`. An interrupted exit followed by a big event re-enters with the big sequence. Source: ARCHITECTURE.md section 4 step 2
- Wire format: `{"type":"widget","state":"enter","sequence":"big"}`. Older overlays ignore the extra key and play the normal entrance. Source: ARCHITECTURE.md section 4 step 3. **Reversibility:** one-way: `/ws` messages are a public contract forked overlays and bots may read
- Already shown (or `autoHide` off): there is no entrance to vary, so the big drop waits `bigBeatMs` at the head of the queue before it launches, and the queue behind it waits too (order is kept). After a big entrance the pause is already inside `entranceTotalMs("big")`, so it is not added twice. Source: ARCHITECTURE.md section 4 step 5, docs/handoff.md (per-event entrances). The hold lives in memory only: after a restart the drop is announced and held again
- Banner message: `{"type":"moment","kind":"incoming","dropId","user","type","tier","count","durationMs"}`, sent once per big drop when its pause starts, carrying only fields `publicEntry` already allows. Source: ARCHITECTURE.md section 4 step 5, CLAUDE.md invariant 4. **Reversibility:** one-way: public `/ws` contract
- Banner text, Provisional, owner to confirm: new `TextSettings.incomingText`, default `"Incoming: {user} gifted {count}"`, rendered with the same placeholders as the other text fields; an empty text shows no banner. UI copy rules apply (sentence case, no exclamation mark). **Reversibility:** costly: persisted field
- Banner element, Provisional, owner to confirm: its own element with the stable class `.incoming`, separate from the jackpot `.banner`, so a jackpot during a big moment does not overwrite it. The class is added to the stable list at the top of `overlay.css`, so themes can style it. With reduced motion it fades instead of bouncing. **Reversibility:** costly: stable class names are the theming contract

### Ghost balls (attract mode)
- Server-driven: the server sends `{"type":"attract","path":[...],"slotIndex":n,"slotCount":n,"durationMs":n}` built with `pickSlot` and `buildPath`, so the overlay still never rolls outside `?demo` and invariant 1 keeps its wording. Source: ARCHITECTURE.md section 4 (attract mode), STATE.md (Phase 4 defaults to server-driven ghost balls). Open owner question 1 asks the owner to confirm. **Reversibility:** one-way: public `/ws` message type
- A ghost is sent only when presence is `shown`, the queue and in-flight balls are empty, the board is on, `reduceMotion` is off, and the interval has passed since the last landing, launch or ghost. It never sets `lastActivityMs`, never counts in `wantsVisible`, never writes `results.jsonl`, stats, outputs or OBS. Source: ARCHITECTURE.md section 4, ROADMAP phase 4 criterion 2
- Settings, Provisional, owner to confirm on names and defaults: `ghostBalls` (bool, default off) and `ghostEveryMs` (2000 to 120000, default 8000) in `AnimationSettings`. Dashboard copy calls them ghost balls (REQUIREMENTS wording); the message type is `attract` because `?ghost` already means the faint hidden outline. The description says ghosts show only while the widget stays up with nothing falling, which with auto-hide on is the "stay on screen" window and with auto-hide off is any idle time. **Reversibility:** costly: persisted field names
- Overlay: reuse `spawnBall` with a ghost flag that draws the ball faint and skips the name tag, feed entry, floater, sound, bucket pulse and confetti. A ghost in the air when the widget starts its exit is dropped. A ghost message arriving while the page is hidden is ignored. Animation goes through `keepAnimating` so the redraw stops when the ghost lands. Source: ARCHITECTURE.md section 4, PITFALLS.md pitfall 10

### Jackpot zoom
- Overlay only, presentational, driven by the server's existing `jackpot` flag and `slotIndex`; no new message. Source: ARCHITECTURE.md section 4 (camera zoom), CLAUDE.md invariant 1
- It runs from `celebrate`, under the same `jackpotGapMs` gate as flash, shake and banner (phase 3), so a flood of jackpots zooms once per gap
- It animates the canvas (or a new inner wrapper), never `boardBlock`, which already carries the presence animation and the jackpot shake; transform origin at the winning slot's x and the bucket row; the zoom stays inside the board's own box and does not cover the feed or banners. Source: ARCHITECTURE.md section 4. If a wrapper element is added, its class joins the stable list in `overlay.css`
- `motionOk()` gates it: with `reduceMotion` on there is no zoom, matching flash, shake and confetti. Source: ROADMAP phase 4 criterion 3, existing `motionOk` in `overlay.js`
- Setting, Provisional, owner to confirm: one toggle `jackpotZoom` (default off) beside `jackpotFlash` and `jackpotShake`; scale (about 1.25) and timing (about 1.2 s in, hold and out) live in `tuning` in `overlay.js`, not in settings. **Reversibility:** costly: persisted field name

### Custom keyframes: settings and validation
- Add `custom` to `effectNames` and two text fields on `AnimationSettings`, `customEnterKeyframes` and `customExitKeyframes`, rendered by the existing `textarea` widget, so the dashboard gets no new widget. Source: ARCHITECTURE.md section 5, docs/decisions.md 7. **Reversibility:** costly: persisted field names and a new effect value in exports
- Each field is played as written: entrance keyframes go from hidden to shown, exit keyframes from shown to hidden. `bigEnterEffect` set to `custom` uses `customEnterKeyframes` too; there is no third field. Provisional, owner to confirm
- Keyframes carry no timing. Duration, easing, delay and stagger come from the existing settings, so the server's wait is unchanged by any keyframes. Source: ARCHITECTURE.md section 5, CLAUDE.md invariant 3
- A pure validator in a new `plinkathon/keyframes.py`, run inside the Pydantic model on every load path (save, import, startup). Rules: valid JSON, an array of 2 to 12 objects, at most 4 KB; keys only `opacity`, `transform`, `filter`, `clipPath`, `offset`, `easing`; `offset` numeric, 0 to 1, non-decreasing; `opacity` 0 to 1; `transform` and `filter` built only from allowlisted function names with numeric arguments in px, percent, deg, rad or turn, with magnitude caps; `easing` from the existing names or a strict `cubic-bezier(...)` or `steps(...)`; any value containing `url(`, `var(`, `attr(`, `image-set`, `@`, `;`, `{`, `}`, `\` or `/*` is refused; the separate `translate`, `rotate` and `scale` properties are refused with a message pointing at `transform`, because Chromium 103 ignores them silently. Source: ARCHITECTURE.md section 5 validator table, PITFALLS.md pitfall 7, CLAUDE.md invariant 7. Exact caps are implementer's discretion within that table
- The text is validated whenever it is not empty, not only when an effect uses it, so `/ws` never carries unchecked keyframes. A `custom` effect with empty keyframes is refused on save. Provisional, owner to confirm
- Ending visible, Provisional, owner to confirm: the last entrance frame and the first exit frame must not set `opacity` below 1, so a valid entrance cannot end with an invisible board
- Error copy names the field, the frame number and what to change, for example "Entrance keyframes, frame 2: scale is not supported in OBS 30. Put it inside transform, like transform: scale(1.2)." Shown through the existing 422 toast path on save and under the field while typing. Copy wording Provisional, owner to confirm. Source: ROADMAP phase 4 criterion 4, CLAUDE.md UI copy rules
- Hand-edited or imported files: a save or import through the dashboard is refused with the message. A bad value found on disk at startup is cleared with one console line and any effect set to `custom` falls back to `fade`, so the file still loads and the board appears. Same disk-load rule phase 3 uses for bad sound names (`fromDisk` context). Source: ROADMAP phase 4 criterion 4, phase 3 CONTEXT

### Custom keyframes: overlay guard and preview
- Required overlay guard: `JSON.parse` and `el.animate` sit inside `try`; on any failure the effect falls back to `fade`, and `settle` runs in every case, so the board can never stay `offstage` while the server thinks it is shown. Source: ARCHITECTURE.md section 5 (overlay guard), CLAUDE.md invariant 3
- An interrupted custom entrance restarts from its first authored frame instead of blending from the current state; a visible jump is accepted. `reduceMotion` forces `fade` and ignores custom keyframes, as today. Source: ARCHITECTURE.md section 5
- Preview check, Provisional, owner to confirm: a new `POST /api/keyframes/check` behind `requireAuth` runs the same validator and returns `{ok, message}`. The dashboard calls it (debounced) as the streamer types, shows the message under the field, and sends custom keyframes to the preview only after they pass; until then the preview plays `fade`. This keeps a typed `url(` from ever reaching the preview page and keeps one validator. It is an authenticated write-method route following invariant 5, not a public one. **Reversibility:** costly: a new API route other tools could call
- Preview buttons: the existing "Play entrance" and "Play exit" play custom keyframes; a new "Play big entrance" plays the big sequence with a sample incoming banner. The replay hook also waits `beatMs` before marking the preview shown, fixing the gap ARCHITECTURE.md section 4 step 4 notes. Button copy Provisional, owner to confirm
- The dashboard timeline gets a second row for the big sequence (entrance, longer pause, ball falls) when `bigEventAt` is above 0. Source: docs/handoff.md ("timeline shows both"). Layout Provisional, owner to confirm

### Verification scope
- Server choices are covered by fake-clock tests: big unit picks big, normal picks normal, `presenceUntil` differs, nothing launches before the longer entrance ends, already-shown big drop holds for `bigBeatMs` and announces once, split batch announces once, interrupted exit re-enters big, reduce motion shortens both, ghosts never move `lastActivityMs` or auto-hide timing and never reach results, stats or outputs. Source: ROADMAP phase 4 criteria 1 and 2, ARCHITECTURE.md section 4 step 6
- Hostile keyframes get their own test file (bad JSON, `url(`, `var(`, separate `scale`, `iterations`-style extra keys, offsets out of order, oversize, an entrance ending at opacity 0, a bad value in a settings file on disk). Source: PITFALLS.md pitfall 7 and its "looks done" checklist
- Browser checks run in headless Chromium through Playwright (`tests/check*.py`): big entrance and banner, ghost ball with no tag or sound, jackpot zoom on and off with reduce motion, a custom entrance, a broken custom entrance that still ends visible
- Idle cost: OBS 33 is on the test PC but autonomous runs do not drive it, and Phase 2 (which owns the OBS method) has not run. So idle cost is measured in headless Chromium with one script that compares ghost balls off and on over the same window, records renderer CPU time, and says it ran in a browser, not OBS. Phase 2 reuses the script in OBS. Source: ROADMAP phase 4 criterion 2, PITFALLS.md pitfall 10

### Open owner questions (planned around, not decided)
- 1. Invariant 1 wording for ghost balls. Research listed it as an owner call (STATE.md). The plan keeps the invariant as written by making the server send every ghost path. If the owner prefers overlay-rolled ghosts, invariant 1 would change to "no result-bearing randomness in the browser"; the server side is one function in the tick loop to delete and the overlay would roll paths like `?demo` does
- No question this phase touches money, a vendor, a public endpoint, auth or a trust boundary: the two new `/ws` message types carry only fields `publicEntry` already allows, and the one new route (`POST /api/keyframes/check`) sits behind `requireAuth`. If the owner wants no new route at all, the narrower option is to drop it and show keyframe errors only on Save; the preview then plays custom keyframes only after a successful save

### Decided autonomously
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

</decisions>

<code_context>
## Existing Code Insights

### Reusable Assets
- `AnimationSettings.entranceTotalMs` and `exitTotalMs` in `plinkathon/config.py`: become the sequence resolver
- `Engine.updatePresence`, `setPresence`, `launchReady`, `wantsVisible` and `tickLoop` in `plinkathon/engine.py`: selection, hold, ghost timing
- `Engine.enqueueUnit` and `makeDrop`: where the unit's count is known and the `big` mark goes
- `pickSlot` and `buildPath` in `plinkathon/plinko.py`: ghost paths
- `frames`, `playPresence`, `settle` and `setPresence` in `plinkathon/static/overlay.js`: custom keyframes and the guard
- `spawnBall`, `landBall`, `landingEffects`, `celebrate` and `motionOk` in `overlay.js`: ghost flag and zoom
- `tuning` in `overlay.js`: home for zoom, ghost and banner constants
- `textarea` widget in `plinkathon/static/dashboard.js`, `updateTimeline`, and the replay hooks (`plinkathon:replayEntrance`): keyframe input, second timeline row, big preview
- `FakeClock` and the presence tests in `tests/test_core.py`; `Receiver` and `httpx.MockTransport` in `tests/conftest.py`
- `fromDisk` validation context in `config.py`: clear-on-load for bad values

### Established Patterns
- `publicView` already ships the whole `animation` and `text` sections, so the new fields reach overlays with no change to it
- "0 means off" for numeric feature switches (`jackpotAt`)
- Old settings files load unchanged: every new field is optional with a default that keeps today's behavior
- The `.banner` element sits inside `boardBlock`, above the canvas; confetti is drawn on the canvas, so zooming the canvas zooms confetti with it and leaves banners still
- The render loop redraws only while `animateUntil` is ahead, which is what keeps idle cost near zero

### Integration Points
- `tickLoop`: ghost emission after `launchReady`
- `/ws` gains `widget.sequence`, `moment` and `attract`
- `app.py`: one new `requireAuth` route for keyframe checks
- `overlay.html` and `overlay.css`: the `.incoming` banner element and stable class list
- `packaging` smoke script needs no change (no new files served)

</code_context>

<specifics>
## Specific Ideas

- Named invalid inputs from the roadmap: bad JSON, `url(`, an unsupported property
- "Cannot leave the board invisible" is a success criterion: the overlay guard and the disk fallback are both required, not either one
- The idle cost record must say whether it was measured in OBS or a browser

</specifics>

<deferred>
## Deferred Ideas

- Honoring the OS reduced-motion setting (`prefers-reduced-motion`) for all motion, once Phase 2 shows whether OBS passes it through
- A `{big}` template variable or a separate output for big events
- A big exit sequence
- Per-slot jackpot banner, flash or zoom
- A separate "Moments" settings section, if the Animations section grows too long to scan

</deferred>
