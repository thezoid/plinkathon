---
phase: 03-slot-effects-and-sound-packs
plan: 05
subsystem: dashboard
tags: [dashboard, datalist, web-audio, playwright, sound-files]
status: complete

requires:
  - phase: 03-slot-effects-and-sound-packs
    provides: "GET /api/sounds with limits (03-01), soundFile widget and volume fields in the schema (03-02), soundFiles in sound.js (03-03)"
provides:
  - "plinkathon/static/soundfield.js: soundList, loadSoundList, soundNameProblem, soundStatusFor, soundControl, playButton, renderSoundField, soundLevelOf, soundVolumeKeys, soundPlayLabels"
  - "Look tab: three sound fields with file list, status line, Play sound and a volume slider each"
  - "tests/checkSoundsDashboard.py, a scripted headless Chromium check"
affects: [03-06 slot detail row (reuses soundControl with isSlot and soundLevelOf), 03-07 smoke test]

estimate:
  tokens: 85000
  raw_tokens: 85000
  tasks: 2
  confidence: low
actuals:
  tokens: 7500
  tasks: 2
  commits: 2
plan_head_before: b21f6e1b0350b2cd2f56c449527eebabb1bbc822
plan_head_after: b22c1c986afd5220da69c6f6a4da82f19da70ed6
commits: 2

tech-stack:
  added: []
  patterns:
    - "A status line is a p.soundStatus with a soundRefresh expando; loadSoundList refreshes every line found in the DOM, so re-rendered forms leak no listeners"
    - "Dashboard copy numbers (MB, files, seconds) come from the listing's limits"

key-files:
  created:
    - plinkathon/static/soundfield.js
    - tests/checkSoundsDashboard.py
  modified:
    - plinkathon/static/dashboard.js
    - plinkathon/static/dashboard.html
    - plinkathon/static/dashboard.css

key-decisions:
  - "soundControl takes { value, onChange, inputId, playLabel, levelOf, isSlot } so the slot row in 03-06 can reuse it unchanged"

requirements-completed: [SND-01, SND-02, SND-03]

coverage:
  - id: D1
    description: "Each of the tick, landing and jackpot fields offers the usable files in data/sounds, with its volume slider (0 to 100) beside it; a file copied in shows up on the next focus with no reload"
    requirement: SND-01
    verification:
      - kind: browser
        ref: "tests/checkSoundsDashboard.py: the Look tab offers exactly the usable files; saving stores the name, and the volume is a 0 to 100 slider; a file copied in while the page is open appears"
        status: pass
  - id: D2
    description: "Play sound plays the typed file at the unsaved master volume times that sound's volume, with sound effects off, restarts on a second click, is disabled when empty, and explains a failure in a toast"
    requirement: SND-02
    verification:
      - kind: browser
        ref: "tests/checkSoundsDashboard.py: Play sound disabled with a hint; plays at 0.2 with effects off and restarts; missing file toast"
        status: pass
  - id: D3
    description: "The status line says built-in, found, not found, too big, not audio, too long, a name the app refuses, or a rule break (invalid border); empty folder, cut-off listing and failed listing have their own copy; a refused save shows the server sentence after Not saved"
    requirement: SND-03
    verification:
      - kind: browser
        ref: "tests/checkSoundsDashboard.py: each problem file and bad name explains itself; empty state; cut-off note; failed listing pauses and recovers; saving a reserved name shows the server's sentence"
        status: pass
---

# Phase 3 Plan 05: Pick and audition sounds on the Look tab Summary

**The three sound fields on the Look tab now come from the schema's `soundFile` widget: a text input fed by `GET /api/sounds`, a Play sound button that auditions the file at the unsaved volumes, and a status line that says in plain words what will play and why.**

## Accomplishments

- `soundfield.js` holds the listing (`soundList`), the status rules, the rule mirror `soundNameProblem` and the control; `dashboard.js` only gains the `soundFile` branch, three `rangeFields` entries and `loadSoundList(true)` in `init`.
- The listing is fetched at startup, again when a sound input gets focus (at most every 2 s), and after a failed audition. A failed request pauses file checks and keeps what was typed; the next focus retries.
- Play sound reuses `soundFiles.load` and `soundFiles.play` from 03-03, so the dashboard applies the same 15 s and decode checks as the overlay, at `soundVolume * thisVolume / 10000` from the unsaved draft.
- The check script was shown able to fail: with the level divisor, the disabled title and the cut-off note each broken, three checks failed.

## Task Commits

1. Task 1 (tracer): `373a2cd` feat(03-05): pick sound files on the Look tab and see if they are found
2. Task 2: `b22c1c9` feat(03-05): sound statuses, Play sound audition and a fresh file list

Tracer gate: `python tests/checkSoundsDashboard.py` passed on the exact tree committed in task 1 (4 ok lines), then work expanded. No `gate="blocking-human"` was set.

## Test results

- Full suite: 181 passed, 2 skipped (unchanged from 03-03 and 03-04: no Python changed in this plan). The two skips are the carried ones.
- `python tests/checkSounds.py` and `python tests/checkExport.py` exit 0.
- `python tests/checkSoundsDashboard.py --shots <folder>` exits 0. Output:

```
ok   the Look tab offers exactly the usable files
ok   a typed name says found, or not found
ok   saving stores the name, and the volume is a 0 to 100 slider
ok   each problem file and bad name explains itself, and a rule break marks the input invalid
ok   Play sound is disabled with a hint while the field is empty
ok   Play sound plays at master times sound volume with sound effects off, and restarts on a second click
ok   Play sound explains a missing file in a toast
ok   saving a reserved name shows the server's sentence after Not saved
ok   a failed listing pauses file checks, keeps the typed name, and recovers on the next focus
ok   an empty data/sounds shows the empty state
ok   more than 60 files shows the cut-off note
ok   a file copied in while the page is open appears when the field is focused again
ok   screenshots of the Look tab at 1280 and 560 px saved for the owner
ok   no page errors
ok   server stopped
all checks passed
```

- `NUL.wav` was created through a `\\?\` path, so the listed device-name status was checked for real (no skip line). The script removes it before the temporary folder is cleaned.
- Em dash scan of the changed files: nothing. Not run: `ruff`, `semgrep`, `gitleaks` (not installed, carried from 03-01). Real OBS and real speakers were not used; the check observes which Web Audio nodes start and at what gain.

## Deviations from Plan

- **Check script has 14 reported lines instead of 12.** Checks 6 and 8 were split into separate lines (empty state and cut-off note; disabled, level and restart, failure toast) so a failure names its cause. Check 4 (no page error) and 12 are the same final line.
- **One CSS rule beyond the plan:** `.soundControl button { flex: none; white-space: nowrap; }`. Without it the Play sound label wrapped to two lines beside a 280px field. It adds no new spacing or color.
- **Restart is observed through a stop counter.** The script wraps `AudioBufferSourceNode.prototype.stop` on the dashboard page (in the script only) and asserts a second buffer started and `stop` was called.

## Assumptions (Tier 2)

- **Status precedence (as the plan states):** empty, then failed listing, then a name in the listing (case-insensitive), then a rule break, then not found. Blank until the first listing returns or fails. The cut-off note follows every status while the listing is cut off, unless the listing failed. A rule-breaking name typed while the listing is failed shows the paused message, not the rule copy. Reverse: move the `soundNameProblem` line above the `hasFailed` line in `soundBaseStatus`.
- **`tooLong` status copy:** "Longer than {seconds} seconds, so the built-in sound plays. Trim it and try again." (the UI-SPEC toast adapted, research A4). The 15 comes from the listing's `limits.maxSeconds`.
- **Rule copy for the two other rule breaks:** a reserved name shows "Windows reserves that name, so rename the file, like tick.wav" and a name over 64 characters shows "Keep the file name to 64 characters or fewer", the server sentences with a capital. UI-SPEC has one status line for rule breaks; the extra two keep the hint equal to what save will say.
- **Empty field with an empty folder** shows "Built-in sound. No files in data/sounds yet. ..." as one line, and the slot variant does the same with its own base text.
- **Module name** `soundfield.js`; **2 s refresh** as `soundListRefreshMs`; **limits in the copy** come from the listing (`limits.maxBytes` shown in MB to one decimal, `maxFiles`, `maxSeconds`); no number is typed into the copy.
- **Listed `badName` files mark the input invalid** (rename the file), as the plan states. A listed file with an unknown status falls back to the not-audio copy.
- **Audition level is computed after the load finishes**, so a volume change during the fetch is honored.
- **Play sound `aria-label`** ("Play tick sound") differs from its visible text, as UI-SPEC specifies; a screen reader user hears the longer name.
- **Check script scratch folders:** like `checkExport.py` it uses the system temp folder; this session set `TEMP` to a scratchpad folder. Screenshots go to `--shots`, default a new temp folder.

## For UAT

Screenshots from the last run (full page, name typed is 64 characters, in the scratchpad, not the repo):

- `C:\Users\brand\AppData\Local\Temp\claude\s\820066815443\scratchpad\s05\shots\lookTab1280.png`
- `C:\Users\brand\AppData\Local\Temp\claude\s\820066815443\scratchpad\s05\shots\lookTab560.png`

To regenerate: `python tests/checkSoundsDashboard.py --shots <folder>`. Things only a person can judge: that Play sound sounds right at the chosen volumes, the dot and text alignment of the status line, and the 560 px layout.

## Deferred

- `soundFiles.entries` is still never pruned (carried from 03-03). The dashboard now also loads files typed into the fields, so a long dashboard session keeps a buffer per tried name. File: `plinkathon/static/sound.js`, `preload` and `load`.
- Slot table landing sound control and the number color and confetti fields are plan 03-06.

## Known Stubs

None.

## Threat Flags

None. File names reach the page only through `el()` attributes and `textContent`; the listing goes through `apiFetch` (token); typed names reach `/sounds/` through `encodeURIComponent` in `soundFiles.load`. No new endpoint.

## Self-Check: PASSED

- Created files exist: `plinkathon/static/soundfield.js`, `tests/checkSoundsDashboard.py`.
- Commits `373a2cd` and `b22c1c9` are ancestors of HEAD.
