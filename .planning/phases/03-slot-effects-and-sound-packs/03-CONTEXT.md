# Phase 3: Slot effects and sound packs - Context

**Gathered:** 2026-12-09
**Status:** Ready for planning (provisional items and open owner questions listed below; none blocks planning)

<domain>
## Phase Boundary

A streamer can make the board sound and look their own without code. Audio files dropped into `data/sounds` replace the synthesized tick, land and jackpot sounds, each with its own volume, and anything wrong with a file falls back to the synthesized sound with no error on stream. Each slot can carry its own landing sound, a confetti choice (auto, on, off) and a floating number color, edited in an expandable row of the slot table. Results, rolling, `queue.json` and outputs do not change: every new effect is an overlay-side lookup at landing time. Sound upload from the dashboard (SND-04), mp3 support, jackpot zoom and other bigger moments are out of this phase.

This discussion ran with the owner asleep. Every answer comes from a cited source or is marked "Provisional, owner to confirm". Open owner questions are listed at the end of the decisions block; the plan proceeds on the stated assumption and the change each would need is named.

</domain>

<decisions>
## Implementation Decisions

### Sound files: formats, folder, serving
- Accepted formats are WAV and Ogg only (`.wav`, `.ogg`, extension matched case-insensitively). mp3 stays out until it is played in real OBS 30 and current OBS. Source: ROADMAP phase 3 success criterion 1, PITFALLS.md pitfall 7 (CEF codec support unverified). **Reversibility:** costly: README and dashboard copy name the formats, and adding mp3 later is cheap but removing a format streamers already use is not
- `data/sounds` is created empty when the app starts, next to `data/themes`, in whatever data folder `paths.py` resolved (so the exe uses `%LOCALAPPDATA%\Plinkathon\sounds` or the `data` folder next to it). No audio ships with the app. Source: docs/decisions.md 13, REQUIREMENTS out of scope (bundled copyrighted audio), ARCHITECTURE.md section 3. **Reversibility:** costly: streamers' files live there
- The overlay fetches `GET /sounds/{name}`, a read-only route with no token, built like `GET /themes/{name}`: a plain file name checked by an allowlist regex, then matched against an `iterdir()` listing of the folder (never a client string joined to a path), explicit `Content-Type` (`audio/wav`, `audio/ogg`), `X-Content-Type-Options: nosniff`, 404 for anything else. Source: ARCHITECTURE.md section 3, PITFALLS.md pitfall 7, existing `/themes` route in `plinkathon/app.py`. Open owner question 1 covers the fact that this is a new unauthenticated route. **Reversibility:** one-way: the URL shape is a public contract the overlay and any forked overlay depend on
- The file name rule rejects: path separators, a leading dot, a colon, trailing dots or spaces, control characters, Windows reserved device names (`CON`, `PRN`, `AUX`, `NUL`, `COM1` to `COM9`, `LPT1` to `LPT9`) with or without an extension, and names longer than 64 characters. One shared helper serves themes and sounds instead of a second copy of `plainFileName`. Source: PITFALLS.md pitfall 7, ROADMAP success criterion 3 (`NUL.wav`), ARCHITECTURE.md section 3. **Reversibility:** costly: tightening later would make saved settings fail to load
- Size limit, Provisional, owner to confirm: 2 MB per file, 60 files listed at most, decoded clips longer than 15 seconds are ignored and fall back. Server refuses to serve or list a file over the size cap; the overlay checks duration after decode. Source for 2 MB: ARCHITECTURE.md section 3; 60 files and 15 seconds are picked to keep decoded memory under roughly 160 MB in the worst case

### Sound settings in the dashboard
- Six new fields in `LookSettings`, beside `soundEnabled` and `soundVolume`: `tickSound`, `landSound`, `jackpotSound` (file name or empty) and `tickVolume`, `landVolume`, `jackpotVolume` (0 to 100). Empty means the synthesized sound. Defaults are empty and 100, so a 0.2.0 `settings.json` loads unchanged and sounds the same. Source: ARCHITECTURE.md section 3, ROADMAP success criterion 3, decision 7 (schema-driven settings). **Reversibility:** costly: field names are persisted in `settings.json` and in shared exports
- The sound fields use a new `soundFile` widget hint that reuses the `themeFile` text input plus datalist, fed by a `GET /api/sounds` listing behind `requireAuth` that returns names, sizes and a status per file and no absolute path. Source: ARCHITECTURE.md section 3 and 4 (`getThemes` path leak), CLAUDE.md invariant 5, decision 7. **Reversibility:** costly: the listing is an API other tools could read
- Per-sound volume multiplies the master volume (`soundVolume`), and it also scales the synthesized sound when no file is chosen, so each slider always does something. Provisional, owner to confirm
- A name that is not in `data/sounds` when saved is accepted (the file may be copied in later), and the dashboard field says "Not found in data/sounds, the built-in sound plays". A name that breaks the file name rule is refused on save with a message that says what to change. Source: ROADMAP success criterion 3, CLAUDE.md UI copy rules
- Each sound field gets a small "Play" button that plays the file in the dashboard tab at the chosen volume, so a streamer can audition without a test event. Provisional, owner to confirm

### Overlay playback and fallback
- `sound.playFile(name, volume)` fetches `/sounds/<name>`, decodes with `decodeAudioData`, caches the `AudioBuffer` by name and plays through the existing `AudioContext`. Every name the config references (the three global sounds and every slot's `landSound`) is preloaded in `applyConfig`. The synthesized sound plays whenever the name is empty, the fetch fails, decoding fails, the clip is too long or the buffer is not ready yet. Failures go to `console.warn` only, never on screen. Source: ARCHITECTURE.md section 3, PITFALLS.md pitfall 7, ROADMAP success criterion 3, decision 9 (local assets only)
- The overlay does not report decode failures back to the server: that would need a write path from a public, token-free page (CLAUDE.md invariants 4 and 5). Instead `GET /api/sounds` marks each file `ok`, `tooBig`, `badName` or `notAudio` (by checking the RIFF/WAVE or OggS header bytes), and the dashboard shows that status. Source: CLAUDE.md invariants 4 and 5
- Slot landing sound against jackpot sound, Provisional, owner to confirm: when a slot has its own `landSound`, it plays on every landing in that slot, jackpots included, and the global jackpot sound plays only for jackpot slots without one. Most specific choice wins
- Floods do not stack sounds: file and synth playback share a gate with a minimum gap per sound (land and jackpot) and a cap on overlapping file voices, the same idea as today's `tickThrottleMs`. Instant results (rolled past `maxQueuedBalls`) go through the same gate. Total confetti pieces on screen get a cap so a jackpot flood does not burn the stream PC. Source: ROADMAP success criterion 4, CLAUDE.md (`tuning` is the single home for feel constants)

### Per-slot effects
- Three optional fields on `PlinkoSlot`: `landSound` (file name or empty), `confetti` (`auto`, `on` or `off`, default `auto`) and `floaterColor` (color or empty). `auto` keeps today's rule (confetti on jackpots when the global toggle is on), empty `floaterColor` keeps today's slot color. Old `settings.json` files load unchanged. Source: ARCHITECTURE.md section 3, REQUIREMENTS SLOT-01 to SLOT-03, ROADMAP success criterion 4. **Reversibility:** costly: persisted in `settings.json`, exports and slot presets
- Effects are looked up by `drop.slotIndex` in the overlay's current config at landing time, never baked into the roll or `queue.json`, so an edit applies to balls already queued (matching how slot count changes behave today), and the slot table hint says so. Source: ARCHITECTURE.md section 3, CLAUDE.md invariants 1 and 2. **Reversibility:** costly: moving effects into the roll would change `queue.json` and the drop message
- Confetti rules, Provisional, owner to confirm: `on` throws confetti on every landing in that slot even when the global jackpot confetti toggle is off; `off` never throws it, jackpots included; reduce motion always wins and turns all confetti off, as its description already promises. Amount is the global `confettiAmount`
- Slot table UI, Provisional, owner to confirm: each slot row gets a "More" toggle button that opens a detail row under it with "Landing sound" (same `soundFile` input and datalist), "Confetti" as a dropdown labelled "Auto (jackpots only)", "Always" and "Never", and "Number color" with a picker plus a "Use slot color" option that clears it. The main row keeps its current columns so the table stays readable at 17 slots

### Verification scope
- Phase 2 (real OBS and Streamer.bot) has not run on this PC (STATE.md: phase 2 installs deferred to the owner). This phase is therefore checked in headless Chromium through Playwright and with the frozen exe smoke script fetching a sound from its data folder, and the verification record says OBS playback is not verified. Source: ROADMAP success criterion 5
- Hostile inputs get their own test file (bad names, reserved names, oversized, wrong header, missing file, imported settings naming a missing sound). Source: PITFALLS.md pitfall 7, CLAUDE.md testing rules

### Open owner questions (planned around, not decided)
- 1. New token-free route `/sounds/{name}`. CLAUDE.md lists a new public endpoint as a human call. The plan assumes yes: it matches `/themes/{name}`, the app binds to 127.0.0.1, it is read only and serves only plain names from `data/sounds`. If the owner says no, the narrower option is to serve only names the current settings reference (a small change inside the same route), so the plan keeps the name check in one function to make that swap one edit
- 2. Bundled default sounds. The plan ships no audio. If the owner wants a starter pack, each clip needs a CC0 or project-made source and a line in the third-party notices, which is a separate task

### Decided autonomously
- [Sound files] Q: "How are replaced files picked up?" Selected: "`Cache-Control: no-cache` with the `ETag` and `Last-Modified` that `FileResponse` already sends, and the overlay refetches a name when a config message arrives": headers and one overlay function, no stored data
- [Sound files] Q: "Where does the sounds folder path live?" Selected: "`engine.soundsDir = root / 'sounds'`, created at start like `themesDir`": internal attribute, easy to move
- [Sound files] Q: "How are imported settings with unknown sound names handled?" Selected: "import keeps the names, runtime falls back to synth, the dashboard marks them not found": no stored shape change
- [Overlay] Q: "Where do gap and voice caps live?" Selected: "new entries in `tuning` in `overlay.js`": constants only
- [Overlay] Q: "Does the tick sound use the slot's sound?" Selected: "no, slots only change the landing sound; ticks use the global tick sound": overlay logic only
- [Slots] Q: "What happens to effects on preset load, Add slot and Mirror?" Selected: "presets give new slots default effects; Add slot and Mirror copy the whole slot including effects, as the spread already does": dashboard JS only
- [Slots] Q: "How is `floaterColor` validated?" Selected: "same rule as the other color fields (hex or a CSS color name, empty allowed)": validator only
- [Tests] Q: "Where do new tests go?" Selected: "pure validation in `tests/test_core.py`, routes in `tests/test_api.py`, hostile file names and files in a new `tests/test_sounds.py`": test layout only

### Implementer's discretion
- Exact tuning numbers (gaps, voice cap, confetti cap) within the intent above
- Internal function names and module split, within the 300-line file and 30-line function limits

</decisions>

<code_context>
## Existing Code Insights

### Reusable Assets
- `/themes/{name}` route and `themeName` regex in `plinkathon/app.py`: the pattern for `/sounds/{name}`
- `engine.themesDir`, `listThemes()` and the copy-on-start of packaged themes in `plinkathon/engine.py`
- `LookSettings.plainFileName` validator in `plinkathon/config.py`: to generalize into one shared file name helper
- `themeFile` widget and its datalist in `plinkathon/static/dashboard.js` (around line 525)
- `sound` object in `plinkathon/static/overlay.js` (around line 183): `audio()`, `note()`, `tick()`, `land()`, `jackpot()`, with the existing `AudioContext`
- `tuning.tickThrottleMs` in `overlay.js`: the model for the land and jackpot gates

### Established Patterns
- `publicView` in `plinkathon/config.py` is an allowlist and already ships every `PlinkoSlot` field and the whole `overlay` section, so new fields reach overlays with no server change
- Schema-driven dashboard: new `Field(title=..., description=...)` gets an input; the slot table is the exception and is hand-built (`renderSlotEditor`)
- `landBall` and `celebrate` in `overlay.js` are where landing sound, floater color and confetti are chosen today; the `landed` handler replays them for instant results

### Integration Points
- `landBall` (floater color from `drop.color`, sound) and `celebrate` (confetti, jackpot sound) take the per-slot lookup
- `applyConfig` preloads the sound buffers
- `renderSlotEditor` gets the detail row; the preset loader rebuilds slots from five positional values
- `packaging` smoke script gains a sound fetch from the exe's data folder

</code_context>

<specifics>
## Specific Ideas

- `NUL.wav` is the named example of a file that must leave the board playing the synthesized sound
- "A flood of instant results does not stack sounds" is a success criterion, not a nice to have

</specifics>

<deferred>
## Deferred Ideas

- Sound upload from the dashboard (SND-04, v2)
- mp3 and other formats, after Phase 2 plays them in real OBS
- A "click to enable sound" prompt for ordinary browser tabs where the `AudioContext` stays suspended (PITFALLS.md pitfall 8), best done with Phase 2 findings
- Per-slot jackpot flash, shake or banner; jackpot zoom is Phase 4

</deferred>
