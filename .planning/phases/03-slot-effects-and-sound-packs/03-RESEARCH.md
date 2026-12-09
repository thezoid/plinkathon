# Phase 3: Slot effects and sound packs - Research

**Researched:** 2026-12-09
**Domain:** Serving user audio files from a local data folder (FastAPI/Starlette on Windows), Web Audio decoding and playback in an OBS browser source, schema-driven dashboard widgets
**Confidence:** HIGH for server rules, file hazards and Web Audio behaviour in current Chromium (all probed this session); MEDIUM for Chromium 103 specifics (cited, not run)

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

Copied from `03-CONTEXT.md` `## Implementation Decisions`.

#### Sound files: formats, folder, serving
- Accepted formats are WAV and Ogg only (`.wav`, `.ogg`, extension matched case-insensitively). mp3 stays out until it is played in real OBS 30 and current OBS. Source: ROADMAP phase 3 success criterion 1, PITFALLS.md pitfall 7 (CEF codec support unverified). **Reversibility:** costly: README and dashboard copy name the formats, and adding mp3 later is cheap but removing a format streamers already use is not
- `data/sounds` is created empty when the app starts, next to `data/themes`, in whatever data folder `paths.py` resolved (so the exe uses `%LOCALAPPDATA%\Plinkathon\sounds` or the `data` folder next to it). No audio ships with the app. Source: docs/decisions.md 13, REQUIREMENTS out of scope (bundled copyrighted audio), ARCHITECTURE.md section 3. **Reversibility:** costly: streamers' files live there
- The overlay fetches `GET /sounds/{name}`, a read-only route with no token, built like `GET /themes/{name}`: a plain file name checked by an allowlist regex, then matched against an `iterdir()` listing of the folder (never a client string joined to a path), explicit `Content-Type` (`audio/wav`, `audio/ogg`), `X-Content-Type-Options: nosniff`, 404 for anything else. Source: ARCHITECTURE.md section 3, PITFALLS.md pitfall 7, existing `/themes` route in `plinkathon/app.py`. Open owner question 1 covers the fact that this is a new unauthenticated route. **Reversibility:** one-way: the URL shape is a public contract the overlay and any forked overlay depend on
- The file name rule rejects: path separators, a leading dot, a colon, trailing dots or spaces, control characters, Windows reserved device names (`CON`, `PRN`, `AUX`, `NUL`, `COM1` to `COM9`, `LPT1` to `LPT9`) with or without an extension, and names longer than 64 characters. One shared helper serves themes and sounds instead of a second copy of `plainFileName`. Source: PITFALLS.md pitfall 7, ROADMAP success criterion 3 (`NUL.wav`), ARCHITECTURE.md section 3. **Reversibility:** costly: tightening later would make saved settings fail to load
- Size limit, Provisional, owner to confirm: 2 MB per file, 60 files listed at most, decoded clips longer than 15 seconds are ignored and fall back. Server refuses to serve or list a file over the size cap; the overlay checks duration after decode. Source for 2 MB: ARCHITECTURE.md section 3; 60 files and 15 seconds are picked to keep decoded memory under roughly 160 MB in the worst case

#### Sound settings in the dashboard
- Six new fields in `LookSettings`, beside `soundEnabled` and `soundVolume`: `tickSound`, `landSound`, `jackpotSound` (file name or empty) and `tickVolume`, `landVolume`, `jackpotVolume` (0 to 100). Empty means the synthesized sound. Defaults are empty and 100, so a 0.2.0 `settings.json` loads unchanged and sounds the same. Source: ARCHITECTURE.md section 3, ROADMAP success criterion 3, decision 7 (schema-driven settings). **Reversibility:** costly: field names are persisted in `settings.json` and in shared exports
- The sound fields use a new `soundFile` widget hint that reuses the `themeFile` text input plus datalist, fed by a `GET /api/sounds` listing behind `requireAuth` that returns names, sizes and a status per file and no absolute path. Source: ARCHITECTURE.md section 3 and 4 (`getThemes` path leak), CLAUDE.md invariant 5, decision 7. **Reversibility:** costly: the listing is an API other tools could read
- Per-sound volume multiplies the master volume (`soundVolume`), and it also scales the synthesized sound when no file is chosen, so each slider always does something. Provisional, owner to confirm
- A name that is not in `data/sounds` when saved is accepted (the file may be copied in later), and the dashboard field says "Not found in data/sounds, the built-in sound plays". A name that breaks the file name rule is refused on save with a message that says what to change. Source: ROADMAP success criterion 3, CLAUDE.md UI copy rules
- Each sound field gets a small "Play" button that plays the file in the dashboard tab at the chosen volume, so a streamer can audition without a test event. Provisional, owner to confirm

#### Overlay playback and fallback
- `sound.playFile(name, volume)` fetches `/sounds/<name>`, decodes with `decodeAudioData`, caches the `AudioBuffer` by name and plays through the existing `AudioContext`. Every name the config references (the three global sounds and every slot's `landSound`) is preloaded in `applyConfig`. The synthesized sound plays whenever the name is empty, the fetch fails, decoding fails, the clip is too long or the buffer is not ready yet. Failures go to `console.warn` only, never on screen. Source: ARCHITECTURE.md section 3, PITFALLS.md pitfall 7, ROADMAP success criterion 3, decision 9 (local assets only)
- The overlay does not report decode failures back to the server: that would need a write path from a public, token-free page (CLAUDE.md invariants 4 and 5). Instead `GET /api/sounds` marks each file `ok`, `tooBig`, `badName` or `notAudio` (by checking the RIFF/WAVE or OggS header bytes), and the dashboard shows that status. Source: CLAUDE.md invariants 4 and 5
- Slot landing sound against jackpot sound, Provisional, owner to confirm: when a slot has its own `landSound`, it plays on every landing in that slot, jackpots included, and the global jackpot sound plays only for jackpot slots without one. Most specific choice wins
- Floods do not stack sounds: file and synth playback share a gate with a minimum gap per sound (land and jackpot) and a cap on overlapping file voices, the same idea as today's `tickThrottleMs`. Instant results (rolled past `maxQueuedBalls`) go through the same gate. Total confetti pieces on screen get a cap so a jackpot flood does not burn the stream PC. Source: ROADMAP success criterion 4, CLAUDE.md (`tuning` is the single home for feel constants)

#### Per-slot effects
- Three optional fields on `PlinkoSlot`: `landSound` (file name or empty), `confetti` (`auto`, `on` or `off`, default `auto`) and `floaterColor` (color or empty). `auto` keeps today's rule (confetti on jackpots when the global toggle is on), empty `floaterColor` keeps today's slot color. Old `settings.json` files load unchanged. Source: ARCHITECTURE.md section 3, REQUIREMENTS SLOT-01 to SLOT-03, ROADMAP success criterion 4. **Reversibility:** costly: persisted in `settings.json`, exports and slot presets
- Effects are looked up by `drop.slotIndex` in the overlay's current config at landing time, never baked into the roll or `queue.json`, so an edit applies to balls already queued (matching how slot count changes behave today), and the slot table hint says so. Source: ARCHITECTURE.md section 3, CLAUDE.md invariants 1 and 2. **Reversibility:** costly: moving effects into the roll would change `queue.json` and the drop message
- Confetti rules, Provisional, owner to confirm: `on` throws confetti on every landing in that slot even when the global jackpot confetti toggle is off; `off` never throws it, jackpots included; reduce motion always wins and turns all confetti off, as its description already promises. Amount is the global `confettiAmount`
- Slot table UI, Provisional, owner to confirm: each slot row gets a "More" toggle button that opens a detail row under it with "Landing sound" (same `soundFile` input and datalist), "Confetti" as a dropdown labelled "Auto (jackpots only)", "Always" and "Never", and "Number color" with a picker plus a "Use slot color" option that clears it. The main row keeps its current columns so the table stays readable at 17 slots

#### Verification scope
- Phase 2 (real OBS and Streamer.bot) has not run on this PC (STATE.md: phase 2 installs deferred to the owner). This phase is therefore checked in headless Chromium through Playwright and with the frozen exe smoke script fetching a sound from its data folder, and the verification record says OBS playback is not verified. Source: ROADMAP success criterion 5
- Hostile inputs get their own test file (bad names, reserved names, oversized, wrong header, missing file, imported settings naming a missing sound). Source: PITFALLS.md pitfall 7, CLAUDE.md testing rules

#### Open owner questions (planned around, not decided)
- 1. New token-free route `/sounds/{name}`. CLAUDE.md lists a new public endpoint as a human call. The plan assumes yes: it matches `/themes/{name}`, the app binds to 127.0.0.1, it is read only and serves only plain names from `data/sounds`. If the owner says no, the narrower option is to serve only names the current settings reference (a small change inside the same route), so the plan keeps the name check in one function to make that swap one edit
- 2. Bundled default sounds. The plan ships no audio. If the owner wants a starter pack, each clip needs a CC0 or project-made source and a line in the third-party notices, which is a separate task

#### Decided autonomously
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

### Deferred Ideas (OUT OF SCOPE)
- Sound upload from the dashboard (SND-04, v2)
- mp3 and other formats, after Phase 2 plays them in real OBS
- A "click to enable sound" prompt for ordinary browser tabs where the `AudioContext` stays suspended (PITFALLS.md pitfall 8), best done with Phase 2 findings
- Per-slot jackpot flash, shake or banner; jackpot zoom is Phase 4

The UI contract in `03-UI-SPEC.md` (status: approved) is also binding for copy, layout and states; this research does not restate it.
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| SND-01 | Streamer can drop audio files into `data/sounds` and choose them for tick, land and jackpot in the dashboard | Pattern 1 (shared file name rule), Pattern 2 (scandir listing and serving), Pattern 5 (dashboard `soundFile` widget); Pitfalls 1, 2, 5 |
| SND-02 | Streamer can set the volume of each sound | Pattern 3 (gain = master x per-sound, guard for zero); Pitfall 3 (zero volume freezes the board) |
| SND-03 | A missing or unreadable sound file falls back to the synthesized sound | Pattern 3 (fallback chain), Pattern 2 (header and duration status); Pitfalls 4 (decode bomb), 6 (silent decode success), 7 (lenient load) |
| SLOT-01 | Streamer can pick a landing sound for each slot | Pattern 4 (lookup at landing time), Pattern 5 (detail row reuses the sound control) |
| SLOT-02 | Streamer can turn confetti on or off for each slot | Pattern 4 (`wantsConfetti`), confetti cap |
| SLOT-03 | Streamer can pick a floating number color for each slot | Pattern 4 (floater color with an overlay-side validity check); Pitfall 8 (there is no shared server color validator today) |
</phase_requirements>

## Project Constraints (from CLAUDE.md)

Project `CLAUDE.md` (repo root) and the owner's global rules, as they bind this phase:

* Widget, not a timer. One FastAPI process, no database, no build step, no microservices.
* camelCase everywhere (Python functions, variables, JSON keys, Pydantic fields); classes PascalCase; Python module file names are single lowercase words.
* No em dashes and no horizontal rules in code, comments, docs or UI copy. UI copy sentence case, plain verbs, no exclamation marks except the jackpot banner.
* Every source file starts with `SPDX-License-Identifier: AGPL-3.0-or-later` in its comment syntax.
* Frontend plain HTML, CSS, JS in `plinkathon/static`, no framework, no bundler, no CDN. `overlay.*` must run in Chromium 103 (OBS 30).
* Settings defined once in `plinkathon/config.py`; the dashboard renders the schema. Use widget hints, do not hand-build settings forms (the slot table is the existing exception).
* `tuning` in `overlay.js` is the single home for animation feel constants.
* Invariants: server decides every result (no browser randomness outside `?demo`); result rolled at queue time and persisted; nothing launches until the widget is shown; `/ws` public and read only with no secrets, URLs or delivery error text; every write endpoint uses `requireAuth`, GET hooks `requireToken`, cross-site Origins refused; outputs never raise; fonts and sounds local, no third-party requests.
* Tests: pure logic in `tests/test_core.py`, FastAPI routes in `tests/test_api.py`, a test with every behaviour change; visual changes get a Playwright screenshot of `/overlay?bg` and `/dashboard`.
* Done means: tests pass, no em dashes (`rtk grep -rnP "\x{2014}" .` clean outside license and fonts), README and `docs/` updated, `docs/handoff.md` refreshed, unverified items listed.
* Shell commands through `rtk`. PowerShell scripts 5.1 compatible (no `??`, no `?:`), keep `run.sh` working.
* Owner global: functions under 30 lines, files under 300 lines, nesting depth 3, guard clauses; Tier 3 (ask) for a new public endpoint, a new vendor or dependency, copyleft dependency; no new abstractions without two real uses. Note: `overlay.js` (778 lines), `dashboard.js` (933), `config.py` (438) and `engine.py` (435) already exceed 300 lines [VERIFIED: `wc -l` this session], so new code should land in new files rather than grow these.

## Summary

Everything this phase needs is already in the stack: Python's standard library (`os.scandir`, `struct`, `re`), Starlette's `FileResponse`, Pydantic validators, and the browser's Web Audio API. No package is added. The work is mostly about hazards that look small and are not, and this session probed each one on the test PC instead of assuming.

Five findings change the plan. First, on this Windows 11 build a file named `NUL.wav`, `con.ogg`, `COM1.wav`, `nul .wav` or `AUX.tar.wav` is an ordinary file: Python creates it, `iterdir()` lists it and `Path.is_file()` is `True` [VERIFIED: probe this session]. So the reserved-name rule is not something the OS enforces; it must be checked by name, before any `stat` or `open`, because on older Windows the same names open devices (`COM1` is a serial port). Second, Starlette passes a percent-encoded backslash through to the route (`/sounds/..%5Cprobe1.py` arrived as `'..\\probe1.py'`) and a `%00` arrives as a real NUL byte [VERIFIED: probe], so the name rule must run before the name touches a path, exactly as the decision says. Third, the 2 MB size cap does not bound decoded memory: a 988 KB Ogg Opus file of 10 minutes decoded in Chromium to 230 MB of float PCM and took about 1 second [VERIFIED: probe], so a 2 MB low-bitrate file can mean roughly half a gigabyte inside OBS on stream. The duration has to be read from the file headers on the server (a few lines of `struct`, verified exact against Chromium's decoded durations) and over-long files refused before the overlay ever fetches them. Fourth, `exponentialRampToValueAtTime(0)` throws a `RangeError` [VERIFIED: probe], and the synth calls it with `gain * volume`; a per-sound volume of 0 would throw inside the render loop and stop the board animating. Fifth, `SettingsStore.load` moves an invalid `settings.json` aside and starts from factory settings [VERIFIED: config.py:424-434], so a strict file name validator turns one hand-edited `"tickSound": "NUL.wav"` into the loss of every setting, token and output. Disk loads need a lenient validation context.

**Primary recommendation:** add one stdlib module for the file name rule and one for sound listing (name rule first, `os.scandir` with `follow_symlinks=False`, size, header, header-derived duration), serve with `FileResponse` plus three fixed headers, validate names strictly on PUT and leniently on disk load, and put all overlay playback behind one gated `playKind` function whose synth fallback skips a zero gain.

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| File name rule (themes and sounds) | API / Backend (`config.py` validators via a shared module) | Browser (dashboard `aria-invalid` hint only) | The server is the only check that covers import, hand edits and API clients |
| Listing `data/sounds` with per-file status | API / Backend (`GET /api/sounds`, `requireAuth`) | Database / Storage (the data folder) | Status needs file headers and sizes; the overlay cannot report back (invariants 4, 5) |
| Serving a sound file | API / Backend (`GET /sounds/{name}`, public read) | Storage | Same shape as `/themes/{name}`; refusal (404) is how bad files fall back |
| Clip duration cap | API / Backend (header parse, refuse to serve) | Browser (decoded duration backstop) | Must happen before decode to bound memory in OBS |
| Choosing which sound, color and confetti apply | Browser (overlay at landing time) | none | Locked: effects are an overlay lookup, never in the roll or `queue.json` |
| Flood gating (gaps, voice cap, confetti cap) | Browser (overlay `tuning`) | none | Playback happens only in the overlay; server timing is unchanged |
| Audition ("Play sound") | Browser (dashboard tab) | API (`/sounds/{name}`) | Plays the same bytes the overlay will fetch |
| Settings persistence and 0.2.0 compatibility | API / Backend (Pydantic defaults, `SettingsStore`) | Storage (`settings.json`) | Defaults make old files load; lenient context protects disk loads |

## Standard Stack

### Core (all already present; nothing to install)

| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| Python stdlib `os.scandir`, `struct`, `re` | Python 3.13.13 in `.venv` [VERIFIED: `python -c sys.version`] | Listing, header and duration parsing, name rule | `scandir` gives name and stat data without opening files; `struct` reads RIFF and Ogg headers in a few lines |
| Starlette `FileResponse` | Starlette 1.10.0 [VERIFIED: `starlette.__version__`] | Serving the audio file | Already used for `/themes/{name}`; sends `ETag`, `Last-Modified`, `Accept-Ranges` itself [VERIFIED: probe headers] |
| FastAPI | 0.165.2 [VERIFIED] | Routes and `Depends(requireAuth)` | Existing app |
| Pydantic | 2.14.4 [VERIFIED] | New fields, validators, `ValidationInfo.context`, `PydanticCustomError` | `model_validate_json(..., context=...)` exists [VERIFIED: `inspect.signature` and probe] |
| Web Audio API (`AudioContext`, `decodeAudioData` promise form, `AudioBufferSourceNode`, `GainNode`) | Browser built-in; promise form Baseline widely available since April 2021 [CITED: developer.mozilla.org/en-US/docs/Web/API/BaseAudioContext/decodeAudioData] | Decode and play WAV and Ogg | No library needed; already used for the synth |

### Supporting (test and build time only, not dependencies)

| Tool | Version | Purpose | When to Use |
|------|---------|---------|-------------|
| Playwright (system Python, not a project dependency) | 1.65.3, HeadlessChrome 159.0.8154.6 [VERIFIED: import and user agent] | `tests/checkSounds.py` browser check in the `tests/checkExport.py` style | Overlay playback, fallback, flood and no third-party requests |
| ffmpeg on PATH | 8.1 full build with `libvorbis` and `libopus` [VERIFIED: `ffmpeg -encoders`] | Generate tiny project-made Ogg fixtures from a sine source once; commit the output | Fixture creation only; never called by tests or the app |
| stdlib `wave` | stdlib | Write WAV fixtures inside pytest | Every WAV test file |
| PowerShell `System.IO.BinaryWriter` | Windows PowerShell 5.1 | Write a WAV in `packaging/smokeTest.ps1` | Frozen exe check; snippet verified to produce a valid 8 kHz mono 16-bit WAV [VERIFIED: read back with `wave`] |

### Alternatives Considered

| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| Header parse for duration | `mutagen` | GPL-2.0-or-later, a new dependency (Tier 3), for about 30 lines of `struct` [ASSUMED license from memory; not checked this session] |
| Header parse for WAV | stdlib `wave` | `wave` refuses float (format 3) WAVs that Chromium decodes fine [ASSUMED from memory]; a RIFF chunk walk handles every format tag |
| Server never measures duration | overlay checks decoded duration only (CONTEXT text) | Memory and CPU spike happen before the check can run (Pitfall 4) |
| `iterdir()` | `os.scandir()` | Same listing; `DirEntry.is_file(follow_symlinks=False)` and `stat()` come from the directory read on Windows without opening the file [CITED: docs.python.org/3/library/os.html#os.scandir]. The CONTEXT decision says `iterdir()`; `scandir` satisfies its intent (match against a listing, never join a client string) |

**Installation:** none.

## Package Legitimacy Audit

No external package is installed by this phase. Playwright and ffmpeg are already on the test PC and are used outside the project (Playwright from the system Python as in phase 1, ffmpeg once to create committed fixtures).

| Package | Registry | Age | Downloads | Source Repo | Verdict | Disposition |
|---------|----------|-----|-----------|-------------|---------|-------------|
| none | | | | | | |

**Packages removed due to [SLOP] verdict:** none
**Packages flagged as suspicious [SUS]:** none

## Architecture Patterns

### System Architecture Diagram

```
 streamer copies files            dashboard (normal browser tab)
 into <data>/sounds                    |  GET /api/sounds (requireAuth)  -> names, sizes, status, isTruncated
        |                              |  PUT /api/settings  -> strict name rule (422 with UI-SPEC copy)
        v                              |  GET /sounds/{name} -> "Play sound" audition
 +--------------------+                v
 | filenames rule     |<-------- config.py validators (strict on PUT, lenient on disk load)
 | (name only, no fs) |
 +--------------------+
        | ok name
        v
 +--------------------+   scandir match (case-insensitive), regular file only
 | sounds.py          |-> size <= cap? -> header RIFF/WAVE or OggS? -> header duration <= 15 s?
 | status / findSound |        no -> tooBig      no -> notAudio            no -> tooLong
 +--------------------+   all yes -> ok
        | ok
        v
 GET /sounds/{name} --> FileResponse (Content-Type by extension, nosniff, no-cache, CORP same-origin)
        |                         anything else -> 404
        v
 overlay (OBS browser source)
   /ws hello or config -> applyConfig -> preload referenced names (only when sound is on)
        |                    fetch(no-cache) -> same ETag? keep buffer : decodeAudioData
        |                    buffer.length 0 or > 15 s -> mark failed, console.warn
        v
   landing (animated landBall, or /ws landed with instant=true)
        -> slot = config.slots[slotIndex] (or defaults)
        -> gate(kind) by gap and voice cap -> file buffer ready? play file : synth at same gain
        -> floater color = valid(slot.floaterColor) or drop.color
        -> confetti by slot.confetti, reduce motion wins, capped total pieces
```

### Recommended Project Structure

```
plinkathon/
├── filenames.py   # NEW: one plain file name rule for themes and sounds (no filesystem access)
├── sounds.py      # NEW: list, classify (size, header, duration), find a servable sound
├── config.py      # six LookSettings fields, three PlinkoSlot fields, validators call filenames.py
├── engine.py      # soundsDir = root / "sounds", created at start
├── app.py         # GET /sounds/{name}, GET /api/sounds; /themes switches to the shared rule
└── static/
    ├── sound.js     # NEW (optional split): file cache, decode checks, gated playKind; loaded before overlay.js and dashboard.js
    ├── overlay.js   # tuning entries, landing effects lookup, confetti cap
    └── dashboard.js # soundFile widget, status line, Play sound, slot detail row
tests/
├── test_sounds.py   # NEW: hostile names and files, routes, lenient load, 0.2.0 fixture
├── checkSounds.py   # NEW: Playwright script, not collected by pytest
└── fixtures/        # NEW: settings-0.2.0.json, beep.ogg (project-made, generated by ffmpeg)
```

Module names are single lowercase words (CLAUDE.md). The `static/sound.js` split is Tier 2: it keeps new code out of two files already far past 300 lines and lets the dashboard audition share the exact decode checks. If it is chosen, the phase 2 cache-header work must cover it too, and `overlay.html` and `dashboard.html` each gain one `<script src="/static/sound.js">` before their main script.

### Pattern 1: One file name rule, strict on PUT, lenient on disk load

**What:** a pure function returns which rule a name breaks; Pydantic validators turn that into the UI-SPEC message on API writes, and into an empty value plus a console line when the settings come from disk.
**When to use:** `themeFile`, `tickSound`, `landSound`, `jackpotSound`, `PlinkoSlot.landSound`.

The current rule is narrower than the route and lives inside `LookSettings` [VERIFIED: config.py:206-212]:

```python
    @field_validator("themeFile")
    @classmethod
    def plainFileName(cls, value: str) -> str:
        value = value.strip()
        if value and (not value.endswith(".css") or "/" in value or "\\" in value or value.startswith(".")):
            raise ValueError("use a plain file name ending in .css, like neon.css")
        return value
```

and the route regex [VERIFIED: app.py:25]: `themeName = re.compile(r"^[A-Za-z0-9][A-Za-z0-9 _.-]{0,60}\.css$")`. Today a saved `themeFile` can pass the validator and still 404 at the route (for example a name with `!`); one shared rule removes that gap.

Python's own reserved-name check, which the rule mirrors [VERIFIED: C:/Program Files/Python313/Lib/ntpath.py:305-331]:

```python
_reserved_names = frozenset(
    {'CON', 'PRN', 'AUX', 'NUL', 'CONIN$', 'CONOUT$'} |
    {f'COM{c}' for c in '123456789\xb9\xb2\xb3'} |
    {f'LPT{c}' for c in '123456789\xb9\xb2\xb3'}
)
...
    return name.partition('.')[0].rstrip(' ').upper() in _reserved_names
```

`os.path.isreserved` exists only from Python 3.13 and only in `ntpath`, while `pyproject.toml` says `requires-python = ">=3.10"` [VERIFIED: pyproject.toml], so copy the rule rather than call it. An ASCII-only allowlist already excludes `$`, superscript digits, colons, separators and control characters, so the device list only needs `CON`, `PRN`, `AUX`, `NUL`, `COM1` to `COM9`, `LPT1` to `LPT9`, compared on the part before the first dot with trailing spaces stripped.

```python
# Sketch for plinkathon/filenames.py. Names and messages: CONTEXT and UI-SPEC copy table.
import re

plainName = re.compile(r"^[A-Za-z0-9][A-Za-z0-9 _.-]*$")
deviceNames = {"CON", "PRN", "AUX", "NUL", *(f"COM{i}" for i in range(1, 10)), *(f"LPT{i}" for i in range(1, 10))}
maxNameLength = 64


def fileNameProblem(name: str, extensions: tuple[str, ...]) -> str | None:
    """None when the name is usable, else "long", "plain" or "reserved". Never touches the filesystem."""
    if len(name) > maxNameLength:
        return "long"
    if not plainName.match(name) or not name.lower().endswith(extensions):
        return "plain"
    if name.partition(".")[0].rstrip(" ").upper() in deviceNames:
        return "reserved"
    return None
```

Validator, using the verified Pydantic behaviour (a plain `ValueError` becomes `"Value error, use a plain file name"`, a `PydanticCustomError` keeps the message as written, and `model_validate_json(..., context=...)` reaches `info.context`) [VERIFIED: probe this session]:

```python
from pydantic import ValidationInfo
from pydantic_core import PydanticCustomError

soundMessages = {
    "plain": "use a plain file name ending in .wav or .ogg, like tick.wav",
    "reserved": "Windows reserves that name, so rename the file, like tick.wav",
    "long": "keep the file name to 64 characters or fewer",
}


def checkSoundName(value: str, info: ValidationInfo) -> str:
    value = value.strip()
    problem = fileNameProblem(value, (".wav", ".ogg")) if value else None
    if problem is None:
        return value
    if info.context and info.context.get("fromDisk"):
        print(f"[plinkathon] {info.field_name} '{value}' is not a usable file name, so the built-in sound plays")
        return ""
    raise PydanticCustomError("fileName", soundMessages[problem])
```

`SettingsStore.load` then calls `Settings.model_validate_json(text, context={"fromDisk": True})`. PUT keeps calling `Settings.model_validate(...)` with no context, so it stays strict.

Note: switching the theme message to `PydanticCustomError` changes the existing text from `"Value error, use a plain file name ending in .css, like neon.css"` to the plain sentence. That is an improvement, but `formatErrors` output and any test asserting the old text must be checked [VERIFIED: dashboard.js:170-173 joins `d.msg` after the location].

### Pattern 2: List and serve from a scandir match, never a joined path

**What:** `sounds.py` classifies each directory entry by name first, then size, header and header duration; the route serves only an entry whose status is `ok`.
**When to use:** `GET /api/sounds` and `GET /sounds/{name}`.

The existing theme route joins the client string after the regex [VERIFIED: app.py:78-85]:

```python
@app.get("/themes/{name}", include_in_schema=False)
async def themeFile(name: str, engine: Engine = Depends(getEngine)):
    if not themeName.match(name):
        raise HTTPException(404)
    path = engine.themesDir / name
    if not path.is_file():
        raise HTTPException(404)
    return FileResponse(path, media_type="text/css")
```

Duration from headers. Both functions below were run this session against WAV (PCM 8, 16, 24 bit, float32, extensible, mu-law, 20 s) and Ogg (Vorbis, Opus, a 600 s Opus) files, and matched Chromium's decoded `AudioBuffer.duration` (0.30, 0.23, 0.10, 0.10, 0.10, 0.50, 20.00, 3.28, 0.30, 600.0) [VERIFIED: probe]:

```python
import struct


def wavSeconds(head: bytes, fileSize: int) -> float | None:
    if head[:4] != b"RIFF" or head[8:12] != b"WAVE":
        return None
    pos, byteRate = 12, 0
    while pos + 8 <= len(head):
        kind, size = head[pos:pos + 4], struct.unpack("<I", head[pos + 4:pos + 8])[0]
        if kind == b"fmt " and size >= 16:
            byteRate = struct.unpack("<I", head[pos + 16:pos + 20])[0]
        if kind == b"data":
            return min(size, fileSize - pos - 8) / byteRate if byteRate else None
        pos += 8 + size + (size & 1)
    return None


def oggSeconds(head: bytes, tail: bytes) -> float | None:
    if head[:4] != b"OggS":
        return None
    last = tail.rfind(b"OggS")
    if last < 0 or len(tail) < last + 14:
        return None
    granule = struct.unpack("<q", tail[last + 6:last + 14])[0]
    if head[28:35] == b"\x01vorbis":
        return granule / struct.unpack("<I", head[40:44])[0]
    if head[28:36] == b"OpusHead":
        return (granule - struct.unpack("<H", head[38:40])[0]) / 48000
    return None
```

Read `head = first 4096 bytes` and `tail = last 65536 bytes` (an Ogg page is at most about 64 KB, so the last page header is in the tail). `min(size, fileSize - ...)` handles WAVs written by streaming tools with a `0xFFFFFFFF` data size. A `None` result means `notAudio`; a guard for a zero sample rate belongs in the real code. A file whose header parses but whose codec Chromium cannot decode (IMA ADPCM WAV failed to decode in Chromium [VERIFIED: probe]) still reaches the overlay, which falls back after the decode error; the dashboard cannot know this without decoding, which is acceptable.

Status and lookup sketch (limits from CONTEXT; whether "2 MB" means 2,000,000 or 2,097,152 bytes is not stated, see Assumptions):

```python
soundTypes = {".wav": "audio/wav", ".ogg": "audio/ogg"}
maxSoundBytes = 2 * 1024 * 1024
maxListed = 60
maxClipSeconds = 15


def soundStatus(entry: os.DirEntry) -> str:
    if fileNameProblem(entry.name, tuple(soundTypes)):
        return "badName"  # decided by name alone: the file is never opened
    size = entry.stat(follow_symlinks=False).st_size
    if size > maxSoundBytes:
        return "tooBig"
    seconds = clipSeconds(entry.path, size)  # reads head and tail, calls wavSeconds or oggSeconds
    if seconds is None:
        return "notAudio"
    return "tooLong" if seconds > maxClipSeconds else "ok"


def soundEntries(folder: Path) -> list[os.DirEntry]:
    if not folder.is_dir():
        return []
    with os.scandir(folder) as found:
        entries = [e for e in found if e.is_file(follow_symlinks=False) and os.path.splitext(e.name)[1].lower() in soundTypes]
    return sorted(entries, key=lambda e: e.name.lower())


def findSound(folder: Path, name: str) -> Path | None:
    if fileNameProblem(name, tuple(soundTypes)):
        return None
    match = next((e for e in soundEntries(folder) if e.name.lower() == name.lower()), None)
    return Path(match.path) if match and soundStatus(match) == "ok" else None
```

Route, with headers verified on Starlette 1.10 [VERIFIED: probe response carried `cache-control: no-cache`, `x-content-type-options: nosniff`, `cross-origin-resource-policy: same-origin`, `content-type: audio/wav`, `etag`, `last-modified`, `accept-ranges`]:

```python
soundHeaders = {"Cache-Control": "no-cache", "X-Content-Type-Options": "nosniff", "Cross-Origin-Resource-Policy": "same-origin"}


@app.get("/sounds/{name}", include_in_schema=False)
async def soundFile(name: str, engine: Engine = Depends(getEngine)):
    path = findSound(engine.soundsDir, name)
    if path is None:
        raise HTTPException(404)
    return FileResponse(path, media_type=soundTypes[path.suffix.lower()], headers=soundHeaders)


@app.get("/api/sounds", dependencies=[Depends(requireAuth)], tags=["settings"])
async def getSounds(engine: Engine = Depends(getEngine)):
    entries = soundEntries(engine.soundsDir)
    files = [{"name": e.name, "size": e.stat(follow_symlinks=False).st_size, "status": soundStatus(e)} for e in entries[:maxListed]]
    return {"files": files, "isTruncated": len(entries) > maxListed}
```

The listing returns no folder path. The existing themes listing does (`return {"folder": str(engine.themesDir), "files": engine.listThemes()}` [VERIFIED: app.py:124-126]); leave that alone in this phase (scope), but do not copy it. `Cross-Origin-Resource-Policy: same-origin` is an addition to the locked header list: it makes Chromium refuse no-cors cross-origin loads, so a random web page cannot embed `<audio src="http://127.0.0.1:8777/sounds/x.wav">` to probe which files exist [CITED: developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Cross-Origin-Resource-Policy]. The overlay and dashboard are same-origin, so nothing they do changes.

Engine: `self.soundsDir = self.root / "sounds"` beside `self.themesDir = self.root / "themes"` [VERIFIED: engine.py:48], and `self.soundsDir.mkdir(exist_ok=True)` next to `self.ensureThemes()` [VERIFIED: engine.py:67]. The engine is built only after the port is claimed [VERIFIED: __main__.py:63-69 calls `paths.folderProblem` and `claimPort` before `from .app import app`], so a second copy that loses the port creates nothing, and the smoke test's file fingerprint ignores empty folders anyway [VERIFIED: smokeTest.ps1 `fingerprint` lists `-File` only].

### Pattern 3: One gated play function with a synth fallback that never ramps to zero

**What:** every sound goes through `playKind(kind, fileName, volumePercent, synth)`. It checks `on()`, the per-kind gap, computes the gain once, skips a zero gain, tries the decoded buffer under the voice cap, else calls the synth with the same gain.
**When to use:** tick, land, jackpot, slot landing sounds, animated and instant landings alike.

Today's synth reads the master volume inside `note` [VERIFIED: overlay.js:208]:

```js
    amp.gain.exponentialRampToValueAtTime(gain * (state.config.overlay.soundVolume / 100), t + 0.008);
```

and `on()` already refuses a zero master volume [VERIFIED: overlay.js:186-189]:

```js
  on() {
    const o = state.config?.overlay;
    return o && o.soundEnabled && o.soundVolume > 0 && !params.has("mute") && (!isPreview || params.has("sound"));
  },
```

With a per-sound volume of 0 the product is 0, and Chromium throws `RangeError: Failed to execute 'exponentialRampToValueAtTime' on 'AudioParam': The float target value provided (0) should not be in the range (-1.4013e-45, 1.4013e-45).` [VERIFIED: probe]. `tick()` runs inside `ballPosition`, which runs inside `drawBoard`, which runs in `frame` before `requestAnimationFrame(frame)` is called again [VERIFIED: overlay.js:292, 473, 759-765], so the throw ends the render loop. The gate must return before any node is created when the gain is 0, and `note` should take the final multiplier as a parameter instead of reading `soundVolume` itself.

Existing throttle to extend [VERIFIED: overlay.js:41]: `tickThrottleMs: 28, // minimum gap between peg tick sounds`. Suggested new `tuning` entries (numbers are implementer's discretion; these are starting points, not measured) [ASSUMED]:

```js
  landGapMs: 70, // minimum gap between landing sounds, files and synth alike
  jackpotGapMs: 400, // minimum gap between jackpot sounds
  maxFileVoices: 6, // sound files playing at once; past this a landing stays quiet
  maxConfetti: 600, // confetti pieces on screen at once
  maxClipSeconds: 15, // matches maxClipSeconds in sounds.py; longer clips play the built-in sound
```

```js
// Sketch. Gain is the master volume times the per-sound volume (CONTEXT, provisional).
playKind(kind, fileName, volumePercent, synth) {
  if (!this.on()) return;
  const now = performance.now();
  if (now - (this.lastAt[kind] || -Infinity) < this.gapFor(kind)) return;
  this.lastAt[kind] = now;
  const gain = (state.config.overlay.soundVolume / 100) * (volumePercent / 100);
  if (!(gain > 0)) return; // a ramp to 0 throws and would stop the render loop
  if (fileName && soundFiles.play(fileName, gain)) return;
  synth(gain);
},
```

`soundFiles.play` returns `false` when the buffer is missing, still loading, failed, or `voices >= tuning.maxFileVoices`; it increments `voices` on `start()` and decrements in `onended`. Instant results arrive as a burst of `landed` messages in one event loop turn on the server [VERIFIED: engine.py:177-179 resolves each instant drop in the loop, engine.py:289 broadcasts each], so the gap gate turns a 500-result raid into one sound, which is what success criterion 4 asks.

### Pattern 4: Effects looked up at landing time, one function for animated and instant landings

**What:** a single `landingEffects(drop, now, withFloater)` reads `state.config.slots[drop.slotIndex]`, picks the sound, the floater color and confetti, and is called from `landBall` and from the instant branch of `handle`.

Today the two paths diverge [VERIFIED: overlay.js:323-327 and 695-700]:

```js
  if (anim().floaterStyle !== "none") {
    state.floaters.push({ text, color: drop.color, x: slotX(g, drop.slotIndex), y: g.bucketTop - 6, start: now, style: motionOk() ? anim().floaterStyle : "rise" });
  }
  if (drop.jackpot) celebrate(drop, now);
  else sound.land(ratio);
```

```js
    if (entry.instant) {
      if (entry.jackpot) celebrate(entry, performance.now());
      else sound.land(entry.baseMs ? entry.resultMs / entry.baseMs : 1);
    }
```

and confetti is only inside `celebrate`, guarded by the global toggle [VERIFIED: overlay.js:336-340]:

```js
  sound.jackpot();
  if (a.jackpotFlash && motionOk()) state.flashAt = now;
  if (a.confetti && motionOk()) {
    const colors = [drop.color, state.palette.accent, state.palette.peg, state.palette.ball];
```

Split it into `celebrate` (flash, shake, banner for jackpots), `throwConfetti(drop, now)` (stops pushing at `tuning.maxConfetti`) and the sound choice:

```js
function slotFor(drop) {
  return (Number.isInteger(drop.slotIndex) && state.config.slots[drop.slotIndex]) || {};
}

function wantsConfetti(drop, slot) {
  if (!motionOk()) return false; // reduce motion always wins
  if (slot.confetti === "on") return true;
  if (slot.confetti === "off") return false;
  return drop.jackpot && anim().confetti; // auto, and old slots with no field
}
```

`slotIndex` is `None` for pass-through results (board off), and a shrunk board leaves an index past the end; both get `{}` and so today's behaviour. Floater color: `isColor(slot.floaterColor) ? slot.floaterColor : drop.color`, where `isColor` uses the existing scratch canvas trick from `toRgba` [VERIFIED: overlay.js:63-68] (set a sentinel, assign the value, check it changed; test with two sentinels so `#000` itself passes). A canvas ignores an invalid `fillStyle` and keeps the previous one, so without this check a bad value draws the floater in whatever color was drawn last.

Sound choice (UI-SPEC "Overlay: landing"): slot `landSound` at `landVolume`, else jackpot file at `jackpotVolume`, else land file at `landVolume`; the gate kind is `jackpot` for jackpot drops and `land` otherwise, so a stream of small landings cannot swallow a jackpot. Ticks keep the global tick sound (CONTEXT).

### Pattern 5: Dashboard `soundFile` widget and slot detail row share one control builder

The generic text input already wires a datalist by widget name [VERIFIED: dashboard.js:525-526]:

```js
  const list = widget === "themeFile" ? "themeFiles" : extras.list;
  const input = el("input", { id, value: value ?? "", autocomplete: "off", spellcheck: "false", list, oninput: (e) => binding.set(e.target.value) });
```

The `soundFile` widget needs a Play button and a status line, so it gets its own early branch in `renderField` (`if (widget === "soundFile") return renderSoundField(prop, binding, id)`), built from one `soundControl({ value, onChange, inputId, playLabel, volumeKey, isSlot })` that the slot detail row calls too. Volumes reuse the range pattern by adding three keys to `rangeFields` [VERIFIED: dashboard.js:14 `const rangeFields = { "overlay.soundVolume": { min: 0, max: 100, step: 1 }, ...`]. The listing joins the startup `Promise.all` [VERIFIED: dashboard.js:920-923 already loads `/api/themes` there and fills `#themeFiles`] and fills a new `<datalist id="soundFiles">` beside `<datalist id="themeFiles"></datalist>` [VERIFIED: dashboard.html:111].

Slot rows: presets rebuild slots from five positional values [VERIFIED: dashboard.js:596 `ui.draft.board.slots = preset.slots.map(([label, value, weight, color, mode]) => ({ label, value, weight, color, mode: mode || "multiply" }));`], and settings import merges whatever the file holds [VERIFIED: dashboard.js:850 `ui.draft[section] = { ...ui.draft[section], ...data[section] };`], so the draft can hold slots with no `landSound`, `confetti` or `floaterColor` keys until the next save. The detail row and the preview must read them with defaults (`slot.confetti || "auto"`, `slot.landSound || ""`). "Add slot" and "Mirror left half" copy with a spread and keep effects [VERIFIED: dashboard.js:603, 605].

The preview iframe loads `/overlay?preview&ghost` [VERIFIED: dashboard.html:72] and gets a config on every debounced edit [VERIFIED: dashboard.js:325-327, 120 ms]. Its `on()` is false without `?sound`, so gating preload on `sound.on()` keeps it from fetching `t`, `ti`, `tic`, ... while the streamer types.

### Anti-Patterns to Avoid

- **Joining the client name to the folder, even after a regex:** the decision forbids it, and Starlette hands the route a decoded backslash and NUL byte (Pitfall 2).
- **Stat or open before the name check:** on Windows 10 and older a device name opens the device (Pitfall 1).
- **Reporting decode failures from the overlay to the server:** needs a write path from a public page (invariants 4, 5). Status comes from the listing instead.
- **Baking effects into the drop or `queue.json`:** locked out; changes invariant 2 data.
- **Raising on disk load:** turns one bad name into a factory reset (Pitfall 7).
- **Reusing the bytes after decode:** `decodeAudioData` detaches the `ArrayBuffer` (byte length was 0 afterwards [VERIFIED: probe]); refetch, or `slice(0)` first if the dashboard needs to replay.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Audio decoding, resampling, mixing | A JS decoder or an `<audio>` element pool | `AudioContext.decodeAudioData` and `AudioBufferSourceNode` through one `GainNode` per voice | The decoded buffer is resampled to the context rate (48000 Hz here) [VERIFIED: probe; CITED: MDN decodeAudioData] and shares the synth's context |
| HTTP file serving, ETag, Last-Modified, Range | A custom streaming response | Starlette `FileResponse` | Already sends validators and `accept-ranges` [VERIFIED: probe] |
| Validation error formatting | A custom 422 body | `PydanticCustomError` inside validators | Message text arrives as written and the existing `formatErrors` displays it |
| Reserved Windows name list | A guess | Mirror `ntpath._isreservedname` | Python's rule is the maintained reference [VERIFIED: ntpath.py:305-331] |
| Color validity in the overlay | A color regex | The canvas `fillStyle` round trip already in `toRgba` | The canvas is the thing that must accept it |

**Key insight:** the only real custom code is two short header parsers. Everything else is wiring that the codebase already has a pattern for.

## Common Pitfalls

### Pitfall 1: Reserved names are real files on this Windows 11 build
**What goes wrong:** a test that expects `NUL.wav` to "not exist" or a route that relies on `is_file()` being false.
**Why it happens:** Windows 11 (build 26200 on the test PC) let Python create `NUL.wav`, `con.ogg`, `COM1.wav`, `nul .wav` and `AUX.tar.wav` as ordinary files, list them and report `is_file() == True` [VERIFIED: probe; `ver` reported 10.0.26200.9974]. Older Windows treats these names as devices [CITED: learn.microsoft.com/en-us/windows/win32/fileio/naming-a-file].
**How to avoid:** classify by name before any filesystem call; `findSound` and `soundStatus` return early for reserved names. Tests can create `NUL.wav` in `tmp_path` on this PC and assert it is listed as `badName` and served as 404; guard that test with a skip if creating the file raises (older Windows).
**Warning signs:** a test passes on Linux CI and fails on Windows, or the reverse.

### Pitfall 2: Encoded separators and NUL bytes reach the route
**What goes wrong:** `engine.soundsDir / name` with `name == "..\\settings.json"` walks out of the folder on Windows; a NUL byte makes `Path` calls raise.
**Why it happens:** `/sounds/..%5Cprobe1.py` reached the handler as `'..\\probe1.py'` and `/sounds/tick%00.wav` as `'tick\x00.wav'`; `%2F` forms never reached it (404 at routing) [VERIFIED: probe on Starlette 1.10].
**How to avoid:** the name rule first, then match against a listing. Put both `%5C` and `%00` cases in `tests/test_sounds.py`.

### Pitfall 3: Volume 0 throws inside the render loop
**What goes wrong:** setting "Peg tick volume" to 0 freezes every ball mid-air.
**Why it happens:** see Pattern 3; the ramp target cannot be 0 [VERIFIED: probe].
**How to avoid:** `if (!(gain > 0)) return;` before any node; a browser check that sets each volume to 0 and asserts balls still land (the `landed` path still advances, and `pageerror` stays empty).

### Pitfall 4: A small compressed file decodes to hundreds of megabytes
**What goes wrong:** a 2 MB-capped Ogg at low bitrate stalls or crashes the OBS browser source when decoded.
**Why it happens:** a 988 KB, 600 s stereo Opus decoded to 230 MB of float PCM in about 1028 ms in Chromium [VERIFIED: probe]. Decoded size is samples x channels x 4 bytes at the context rate, unrelated to file size.
**How to avoid:** server-side header duration (Pattern 2) with a `tooLong` status and a 404 on serve, plus the overlay's decoded-duration backstop. Bounded worst case after the fix: 15 s x 48000 x 2 channels x 4 bytes is about 5.8 MB per clip, and at most 20 names are referenced (3 global plus up to 17 slots), so about 115 MB, inside CONTEXT's 160 MB intent.
**Warning signs:** OBS memory jumps after a settings save.

### Pitfall 5: Case and duplicate names
**What goes wrong:** a streamer types `Tick.WAV` for `tick.wav`; on Linux (Docker) both can exist.
**Why it happens:** NTFS is case-insensitive; ext4 is not.
**How to avoid:** match case-insensitively against the listing and serve the real entry; when two entries differ only by case, prefer the exact-case match (one extra comparison). The dashboard status match is case-insensitive too (UI-SPEC).

### Pitfall 6: A broken file can decode "successfully"
**What goes wrong:** a truncated WAV decoded to a near-empty buffer (0.00 s shown) and a truncated Ogg to 0.73 s instead of failing [VERIFIED: probe], so the board plays silence or a clipped sound instead of the synth.
**Why it happens:** decoders recover what they can.
**How to avoid:** treat `buffer.length === 0` as a failure; do not add a minimum duration (real tick sounds can be 10 ms). Accept that a partly truncated file plays partly; the dashboard status cannot see this without decoding.

### Pitfall 7: Strict validation on disk load resets all settings
**What goes wrong:** one bad sound name in `settings.json` (hand edit, or a file restored from a newer fork) makes `SettingsStore.load` move the whole file to `settings.broken.json` and write factory settings, including a new API token, so Streamer.bot and outputs stop working mid-stream.
**Why it happens:** [VERIFIED: config.py:424-434]

```python
    def load(self) -> Settings:
        if self.path.exists():
            try:
                return Settings.model_validate_json(self.path.read_text(encoding="utf-8"))
            except Exception as err:  # bad hand edit: keep a copy, start fresh
                backup = self.path.with_suffix(".broken.json")
                os.replace(self.path, backup)
```

Keeping a bad value instead of blanking it is no better: every PUT revalidates the whole merged model (`Settings.model_validate(deepMerge(engine.settings.model_dump(), patch))` [VERIFIED: app.py:212]), so a stored bad name would block saving any tab.
**How to avoid:** the `fromDisk` context in Pattern 1 blanks the bad name with a console line. Test: write a `settings.json` with `"tickSound": "NUL.wav"` and a slot `landSound` of `"../x.wav"`, start an `Engine`, assert the token survived, the names are empty, and no `.broken.json` exists.

### Pitfall 8: There is no shared color validator to reuse
**What goes wrong:** the CONTEXT decision says `floaterColor` uses "same rule as the other color fields", and the UI-SPEC says "Existing color validator message, unchanged"; no color field in `config.py` has a validator today [VERIFIED: config.py read in full, the only `field_validator`s are `plainFileName` and `uniqueNames`; `PlinkoSlot.color` is `color: str = Field("#5BC0EB", title="Color")` at line 61].
**How to avoid:** add a small validator to `floaterColor` only (empty, `#` plus 3, 4, 6 or 8 hex digits, or a plain CSS color word, with a short `max_length`) and the overlay `isColor` check. Do not retrofit it onto existing color fields: that is the tightening the CONTEXT warns about. The planner should note the UI-SPEC row needs real copy, for example "use a color like #FF5D8F or a color name, or leave it empty" [ASSUMED copy, owner tone check at UAT].

### Pitfall 9: Starlette does not answer revalidation with 304
**What goes wrong:** expecting `no-cache` plus `ETag` to make refetches free.
**Why it happens:** a request with a matching `If-None-Match` got a full `200` with the body from Starlette 1.10 [VERIFIED: probe]. The browser revalidates and downloads again.
**How to avoid:** fine for local files of 2 MB at most; keep the overlay's own skip: compare the response `ETag` with the cached one and skip `decodeAudioData` when equal. Do not build 304 handling.

### Pitfall 10: Flood visuals, not just sounds
**What goes wrong:** 200 instant jackpots push 200 x `confettiAmount` (default 110, up to 400) pieces and start 200 shake animations.
**Why it happens:** `celebrate` runs per instant jackpot today (Pattern 4 quote).
**How to avoid:** the confetti cap in `throwConfetti`; consider skipping flash, shake and banner for a jackpot inside `jackpotGapMs` of the last one (cheap, same gate). Idle cost is unchanged because the render loop only draws while something moves.

## Code Examples

Fixture generation, run once and commit the output (project-made sine, no third-party audio) [VERIFIED: these commands produced 4033-byte Vorbis and 2661-byte Opus files of 0.30 s that Chromium decoded]:

```bash
ffmpeg -hide_banner -loglevel error -y -f lavfi -i "sine=frequency=880:duration=0.3" -c:a libvorbis -q:a 2 tests/fixtures/beep.ogg
ffmpeg -hide_banner -loglevel error -y -f lavfi -i "sine=frequency=660:duration=0.3" -c:a libopus -b:a 48k tests/fixtures/beepOpus.ogg
```

A long-clip fixture should be built inside the test instead of committed: a WAV from `wave` at 8000 Hz for 20 s is 320 KB and exercises `tooLong` without ffmpeg. For an Ogg `tooLong` case, a test can patch the granule position of the committed `beep.ogg` last page (bytes 6 to 14 after the final `OggS`) to `48000 * 20` without needing a valid CRC, because the server never checks CRCs.

Smoke test addition for the frozen exe (PowerShell 5.1; writer verified this session to produce a WAV that `wave` reads as 1 channel, 2 bytes, 8000 Hz, 800 frames):

```powershell
function writeTestWav {
  param([string]$path)
  $dataBytes = 1600
  $ascii = [System.Text.Encoding]::ASCII
  $writer = New-Object System.IO.BinaryWriter([System.IO.File]::Create($path))
  try {
    $writer.Write($ascii.GetBytes("RIFF")); $writer.Write([int](36 + $dataBytes))
    $writer.Write($ascii.GetBytes("WAVEfmt ")); $writer.Write([int]16)
    $writer.Write([int16]1); $writer.Write([int16]1); $writer.Write([int]8000); $writer.Write([int]16000)
    $writer.Write([int16]2); $writer.Write([int16]16)
    $writer.Write($ascii.GetBytes("data")); $writer.Write([int]$dataBytes)
    $writer.Write((New-Object byte[] $dataBytes))
  } finally { $writer.Close() }
}
```

In `checkPages`, next to `check "/themes/neon.css is served" ((getStatus "$base/themes/neon.css") -eq 200) "not 200"` [VERIFIED: smokeTest.ps1:319]: write `tick.wav` and `NUL.wav` into `(Join-Path $dataFolder "sounds")`, then check `/sounds/tick.wav` is 200 with `audio/wav` and `/sounds/NUL.wav` is 404. The `sounds` folder existing at all proves the exe created it in its resolved data folder.

Browser check instrumentation for `tests/checkSounds.py` (no change to `overlay.js`; top-level `const` bindings such as `sound` and `state` are also reachable from `page.evaluate` by name in a classic script) [ASSUMED pattern; standard Playwright `add_init_script`]:

```js
// page.add_init_script before goto
window.__audit = { fileStarts: 0, synthStarts: 0, decodes: 0 };
const srcStart = AudioBufferSourceNode.prototype.start;
AudioBufferSourceNode.prototype.start = function (...a) { window.__audit.fileStarts += 1; return srcStart.apply(this, a); };
const oscStart = OscillatorNode.prototype.start;
OscillatorNode.prototype.start = function (...a) { window.__audit.synthStarts += 1; return oscStart.apply(this, a); };
```

Check list for the script: a referenced good WAV and Ogg play as files; a missing name, `NUL.wav`, an oversize file, a `notAudio` file and a `tooLong` file each play the synth with a `console.warn` and no `pageerror`; a flood of 200 instant results (set `board.maxQueuedBalls` to 0, POST events from 127.0.0.1) gives at most a handful of `fileStarts`; every request URL starts with the scratch server's origin; volume 0 on each kind leaves balls landing.

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| `decodeAudioData` with callbacks | Promise form | Baseline widely available April 2021 [CITED: MDN] | Chromium 103 (2022) has it; use `await` |
| OBS browser source on CEF 103 | OBS 31 moved to CEF 127, OBS 33 to CEF 150 | 2024 to 2026 [CITED: PITFALLS.md pitfall 6, OBS release notes] | Test floor stays OBS 30; this phase cannot run it (phase 2 not done) |
| Windows device names reserved even with an extension | Windows 11 lets `NUL.wav` be a normal file on this build | Observed on build 26200 [VERIFIED: probe] | Keep refusing by name for older Windows and for portability of shared settings |

**Deprecated/outdated:** `webkitAudioContext` fallback in `sound.audio()` is harmless and can stay.

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | Ogg Vorbis, Ogg Opus and PCM WAV decode through `decodeAudioData` in Chromium 103 (OBS 30) as they do in Chromium 159 here | Standard Stack, Verification | A format silently falls back in OBS 30; caught by phase 2 or the owner's UAT, the fallback keeps the stream safe |
| A2 | "2 MB" means 2 x 1024 x 1024 bytes | Pattern 2 | Off by about 5 percent at the edge; one constant |
| A3 | Tuning numbers (70 ms, 400 ms, 6 voices, 600 pieces) | Pattern 3 | Feel only; implementer's discretion |
| A4 | Adding `tooLong` as a fifth listing status (CONTEXT names four) with copy adapted from the UI-SPEC "clip too long" toast | Pattern 2, Pitfall 4 | Needs one status line string; owner tone check at UAT |
| A5 | Adding `Cross-Origin-Resource-Policy: same-origin` to the locked header list | Pattern 2 | None for same-origin overlays; it is a stricter header, not a looser one |
| A6 | `floaterColor` copy "use a color like #FF5D8F or a color name, or leave it empty" | Pitfall 8 | Copy tone only |
| A7 | `decodeAudioData` works on a suspended `AudioContext` (ordinary browser tab before a click) | Pattern 3 | Headless Chromium kept the context running even with `--autoplay-policy=user-gesture-required`, so this was not observed; worst case preload waits for the first gesture, and OBS sets no-gesture autoplay anyway (PITFALLS pitfall 8) |
| A8 | `mutagen` is GPL-2.0-or-later; stdlib `wave` rejects float WAVs | Alternatives | Only affects the rejected alternatives |
| A9 | A slot's own landing sound that fails falls back to the global chain (jackpot file, then land file, then synth) rather than straight to the synth | Pattern 4 | UI-SPEC says "falls back to the synthesized note"; either reading is one line, see Open Question 2 |

## Open Questions (RESOLVED)

1. **`tooLong` status and server-side duration refusal**
   - What we know: CONTEXT has the overlay check duration after decode; Pitfall 4 shows that is too late for memory.
   - What's unclear: whether the owner accepts a fifth status and its copy.
   - Recommendation: build it (Tier 2: internal, reversible, keeps the stream safe); reuse the UI-SPEC toast sentence for the status line; list it in SUMMARY assumptions.
   - RESOLVED: as recommended. Plan 03-01 adds the `tooLong` status and the server-side duration check; the status copy goes to the owner as a tone check in the 03-07 UAT list.
2. **Fallback for a failed slot sound on a jackpot**
   - What we know: "most specific choice wins" when the file plays.
   - What's unclear: whether a failed slot file should fall to the global jackpot file or straight to the synth.
   - Recommendation: fall through the global chain (A9); it never makes a jackpot quieter than a slot with no sound set.
   - RESOLVED: as recommended. Plan 03-04 orders the `landingSound` list slot file, global choice, then synth; it is CONTEXT owner question 2 on the 03-07 UAT list, and the other reading is one change to that list.
3. **Unicode file names**
   - What we know: the ASCII allowlist (matching today's theme regex) refuses names such as non-Latin titles; the UI-SPEC `badName` copy explains it.
   - What's unclear: whether streamers in other locales will hit this often.
   - Recommendation: keep ASCII for v1 (normalization and homoglyph issues otherwise); note it in README.
   - RESOLVED: as recommended. Plan 03-01 keeps the ASCII allowlist in `filenames.py`, and plan 03-07 task 2 states the plain file name rule in the README.
4. **Owner question 1 (public `/sounds/{name}`)** stays open as CONTEXT says; Pattern 2 keeps the whole decision inside `findSound`, so "referenced names only" is one extra condition there.
   - RESOLVED: planned around, not decided. The owner's answer is still open (CONTEXT owner question 1). Plan 03-01 serves the route without the token with the check inside `findSound` (threat T-03-09), plan 03-07 records it as provisional decision 17, and plan 03-07 task 3 puts it on the owner's UAT list as a one-word answer.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| Project `.venv` Python | pytest, server | yes | 3.13.13 | none needed |
| pytest | unit and route tests | yes | 9.2.0 | none needed |
| Playwright (system Python) with Chromium | `tests/checkSounds.py`, screenshots | yes | 1.65.3, HeadlessChrome 159 | none needed |
| Playwright Firefox | not required | no (browser build for this version missing) | none | not needed |
| ffmpeg with libvorbis and libopus | one-time Ogg fixtures | yes | 8.1 | commit fixtures made elsewhere |
| PowerShell 5.1 | `packaging/smokeTest.ps1` | yes | 5.1 | none needed |
| OBS 30 (Chromium 103) | real floor check | no | none | headless Chromium, recorded as not verified (CONTEXT, success criterion 5) |
| OBS 33 | optional current-OBS check | installed on the test PC [CITED: STATE.md] | 33.0.3 | not used by this phase's automated checks |

**Missing dependencies with no fallback:** none that block this phase.
**Missing dependencies with fallback:** OBS 30, covered by headless Chromium plus the "not verified in OBS" record.

## Validation Architecture

### Test Framework

| Property | Value |
|----------|-------|
| Framework | pytest 9.2.0 (FastAPI `TestClient`, `httpx.MockTransport`) |
| Config file | `pyproject.toml` `[tool.pytest.ini_options]` `testpaths = ["tests"]` |
| Quick run command | `.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider tests/test_sounds.py` |
| Full suite command | `.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider` (baseline 115 passed, 1 skipped) |
| Browser check | `python tests/checkSounds.py` (system Python with Playwright; scratch data folder, free port, server stopped by the script) |
| Frozen exe check | `powershell -NoProfile -File packaging\smokeTest.ps1 -Build` |

### Phase Requirements to Test Map

| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| SND-01 | Name rule: separators, `%5C`, `%00`, leading dot, colon, reserved stems with and without extension, `nul .wav`, over 64 chars, wrong extension; case-insensitive extension | unit | `pytest tests/test_sounds.py -k name` | no, Wave 0 |
| SND-01 | Listing statuses `ok`, `tooBig`, `badName`, `notAudio`, `tooLong`; 61 files gives 60 and `isTruncated`; no folder path; 401 without auth | route | `pytest tests/test_sounds.py -k listing` | no, Wave 0 |
| SND-01 | `/sounds/{name}` serves `ok` files with the three headers and the right type; 404 for every other status, for missing files, for symlinks | route | `pytest tests/test_sounds.py -k serve` | no, Wave 0 |
| SND-01 | Engine creates `sounds` in the data folder; exe serves a file from its data folder | unit plus smoke | `pytest tests/test_sounds.py -k folder`; `smokeTest.ps1` | no, Wave 0 |
| SND-02 | Six fields with defaults ("", 100), ranges 0 to 100, schema widget `soundFile` | unit | `pytest tests/test_core.py -k schema` | extend existing |
| SND-02 | Volume reaches the gain; volume 0 does not throw | browser | `python tests/checkSounds.py` | no, Wave 0 |
| SND-03 | 0.2.0 `settings.json` fixture loads and dumps unchanged apart from new defaults | unit | `pytest tests/test_sounds.py -k compat` | no, Wave 0 (fixture from commit 70cdadb, secrets replaced) |
| SND-03 | Bad names on disk are blanked, token kept, no `.broken.json`; bad names on PUT give 422 with UI-SPEC text | unit plus route | `pytest tests/test_sounds.py -k lenient` | no, Wave 0 |
| SND-03 | Missing, corrupt, oversize, `NUL.wav`, too long: synth plays, `console.warn` only, no page error | browser | `python tests/checkSounds.py` | no, Wave 0 |
| SLOT-01..03 | `PlinkoSlot` fields default `""`, `"auto"`, `""`; `confetti` enum; `floaterColor` validator | unit | `pytest tests/test_core.py -k slot` | extend existing |
| SLOT-01..03 | Slot sound, confetti on/off/auto, floater color used on next landing, animated and instant; flood of instant results gives bounded file starts and confetti count | browser | `python tests/checkSounds.py` | no, Wave 0 |
| UI | Look tab and detail row at 1280 px and 560 px; `/overlay?bg` with pale and dark `floaterColor` | screenshot, end-of-phase UAT | Playwright screenshots in `checkSounds.py` | no, Wave 0 |

A check that the generated 0.2.0 fixture loads unchanged was already run this session against today's code: every key matched and `model_dump()` equalled the input [VERIFIED: probe that imported `config.py` from commit 70cdadb].

### Sampling Rate
- **Per task commit:** `.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider tests/test_sounds.py tests/test_core.py tests/test_api.py`
- **Per wave merge:** full suite
- **Phase gate:** full suite, `python tests/checkSounds.py`, `python tests/checkExport.py` (the slot and Look changes touch export and import), `smokeTest.ps1 -Build`, em dash grep

### Wave 0 Gaps
- [ ] `tests/test_sounds.py`: hostile names and files, routes, lenient load, compatibility
- [ ] `tests/fixtures/settings-0.2.0.json`: `Settings().model_dump()` from commit 70cdadb with fake secrets
- [ ] `tests/fixtures/beep.ogg` and `beepOpus.ogg`: generated by the ffmpeg commands above; add a `README` line or `.license` note for SPDX since binaries cannot carry the header
- [ ] `tests/checkSounds.py`: Playwright script in the `checkExport.py` style
- [ ] `packaging/smokeTest.ps1`: `writeTestWav` and two checks

## Security Domain

Config: `security_enforcement: true`, ASVS level 1 [VERIFIED: .planning/config.json].

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | no change | existing token and local trust (decision 14) |
| V3 Session Management | no | no sessions |
| V4 Access Control | yes | `GET /api/sounds` behind `requireAuth`; `/sounds/{name}` public read of `ok` files only (owner question 1) |
| V5 Input Validation | yes | Pydantic validators with the shared name rule; strict on PUT, lenient on disk load |
| V6 Cryptography | no | none |
| V12 Files and Resources | yes | name rule before filesystem, scandir match, regular files only (`follow_symlinks=False`), size and duration caps, fixed `Content-Type`, `nosniff` |
| V14 Configuration | yes | `Cache-Control: no-cache`, `Cross-Origin-Resource-Policy: same-origin`; no folder path in responses |

The security model binds the server to 127.0.0.1 and treats `/ws` and `/api/public` as public [VERIFIED: security.py:1-13]; this route follows the same stance as `/themes/{name}`.

### Known Threat Patterns for this stack

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| Path traversal through `%5C` or `..` | Information disclosure | Name rule first, serve only a listed entry (Pitfall 2, verified input reaches route) |
| Windows device names (`COM1.wav` opening a serial port on older Windows) | Denial of service | Refuse by name before `stat` or `open` (Pitfall 1) |
| Alternate data streams (`a:b.wav`) | Information disclosure | Colon never matches the allowlist |
| Symlink or junction in `data/sounds` pointing elsewhere | Information disclosure | `is_file(follow_symlinks=False)` and `stat(follow_symlinks=False)` |
| Decode bomb (small compressed file, huge PCM) | Denial of service | Header duration cap before serving, decoded backstop (Pitfall 4) |
| Sound and confetti flood from a raid | Denial of service | Per-kind gaps, voice cap, confetti cap |
| Cross-site page probing file names via `<audio>` | Information disclosure | `Cross-Origin-Resource-Policy: same-origin` |
| DNS rebinding reading the listing | Information disclosure | Listing needs auth, and rebinding fails the Host check in `isLocal` [VERIFIED: security.py:46-55] |
| Settings import or hand edit with hostile names | Tampering | Strict on PUT; disk load blanks and logs (Pitfall 7) |
| Malformed color reaching the canvas | Tampering (cosmetic) | Server validator for `floaterColor`, overlay `isColor` fallback; the feed chip keeps using the slot color through `escapeHtml` [VERIFIED: overlay.js:595] |

## Sources

### Primary (HIGH confidence)
- Probes run this session on the test PC (scratch folder, nothing in the repo): Windows reserved-name file creation and listing; Pydantic 2.14.4 messages and validation context; Starlette 1.10 `FileResponse` headers, revalidation and encoded path handling; Chromium 159 decode of 12 WAV and Ogg variants, a 600 s Opus decode (memory and time), the zero-ramp `RangeError`, ArrayBuffer detachment; header duration parsers against those files; PowerShell WAV writer; 0.2.0 settings round trip from commit 70cdadb
- Repository files read this session: `plinkathon/app.py`, `config.py`, `engine.py`, `paths.py`, `security.py`, `__main__.py`, `static/overlay.js`, the relevant parts of `static/dashboard.js` and `dashboard.html`, `tests/conftest.py`, `tests/checkExport.py`, `packaging/smokeTest.ps1`, `packaging/plinkathon.spec`, `pyproject.toml`, `.planning/config.json`, Python 3.13 `ntpath.py`
- Planning inputs: `03-CONTEXT.md`, `03-UI-SPEC.md`, `.planning/ROADMAP.md` phase 3, `.planning/REQUIREMENTS.md`, `.planning/research/PITFALLS.md` pitfalls 6 to 8, `.planning/research/ARCHITECTURE.md` section 3, `docs/decisions.md`

### Secondary (MEDIUM confidence)
- developer.mozilla.org: `BaseAudioContext.decodeAudioData` (promise form, resampling); `Cross-Origin-Resource-Policy` (blocks no-cors cross-origin loads)
- docs.python.org `os.scandir` (Windows `DirEntry` stat data without extra system calls); learn.microsoft.com "Naming files, paths, and namespaces" (as cited in PITFALLS.md pitfall 7)

### Tertiary (LOW confidence)
- Chromium 103 codec behaviour inside OBS 30: inferred, not run (A1)

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH, nothing new, versions read from the environment
- Architecture: HIGH, every integration point read in code; lookup-at-landing is locked
- Pitfalls: HIGH for 1 to 4, 6, 7, 9 (each reproduced); MEDIUM for 5 and 10 (reasoned from code)
- Chromium 103 specifics: MEDIUM, cited only

**Research date:** 2026-12-09
**Valid until:** 2027-01-08 (stable stack); recheck A1 when phase 2 runs OBS 30
