---
phase: 04-bigger-moments
plan: 07
subsystem: phase-gate-docs
tags: [smoke-test, frozen-exe, docs, handoff, gate, uat]

requires:
  - phase: 04-bigger-moments
    provides: every phase 4 module, script and check (plans 04-01 to 04-06)
provides:
  - packaging/smokeTest.ps1 postJson and checkMomentFiles, called from checkFirstStart
  - README, customizing, architecture, decisions 18 and 19 and handoff for phase 4
  - the gate results of every phase 4 check at one commit, and the owner's UAT list
affects: []

actuals:
  tokens: 11700
  tasks: 3
  commits: 3
plan_head_before: 49ecf659845326359c2abbc4b6a1f9a6a5a75689
plan_head_after: 4f3007319ef314586fb4d77bb8a77fb47fcb5dfd
commits: 3

tech-stack:
  added: []
  patterns:
    - "The smoke test posts to the frozen exe and compares a message with the source tree's, so a zip missing a module fails by name"
    - "One gate commit: every check runs at one clean commit and the docs-only commit after it records that commit"

key-files:
  created: []
  modified:
    - packaging/smokeTest.ps1
    - README.md
    - docs/architecture.md
    - docs/customizing.md
    - docs/decisions.md
    - docs/handoff.md

key-decisions:
  - "The frozen exe is proven by the same keyframe message as the source, not by a file listing"
  - "Decisions 18 and 19 are provisional and name the narrower option for each"

patterns-established:
  - "A second check on the message text (names the frame and the key) beside the ok flag, so a validator that refuses for the wrong reason fails"

requirements-completed: [MOM-01, MOM-02, MOM-03, MOM-04]

coverage:
  - id: D1
    description: "The frozen exe serves moments.js, keyframefield.js and timeline.js and answers the keyframe check with the same message as the source tree"
    requirement: MOM-04
    verification:
      - kind: smoke
        ref: "packaging/smokeTest.ps1#checkMomentFiles"
        status: pass
    human_judgment: false
  - id: D2
    description: "A streamer can set up big moments, ghost balls, the zoom and custom keyframes from the README and docs/customizing.md, which copies the keyframe tables from keyframes.py"
    requirement: MOM-04
    verification:
      - kind: other
        ref: "git grep checks on README.md and docs (em dash, rules, home paths) and both worked keyframe examples run through keyframes.problem with None"
        status: pass
    human_judgment: true
  - id: D3
    description: "Every check of the phase ran green at one named commit, with the browser and frozen exe results labelled as headless Chromium and the exe"
    requirement: MOM-01
    verification:
      - kind: other
        ref: "Gate table below, commit 3a223ee"
        status: pass
    human_judgment: false
  - id: D4
    description: "How it all looks and feels on a real stream in OBS, and the owner's answers to five questions"
    requirement: MOM-01
    verification: []
    human_judgment: true

duration: 45min
completed: 2026-12-09
status: complete
---

# Phase 4 Plan 07: Close the phase Summary

**The frozen exe is shown to carry the new scripts and the keyframe validator, the README and maintainer docs describe all four features, every check of the phase passed at commit `3a223ee`, and the owner has one UAT list and five one-word questions.**

## Performance

- **Duration:** about 45 min
- **Completed:** 2026-12-09
- **Tasks:** 3 of 3
- **Files modified:** 6 (none created)
- **Tests:** pytest 338 passed, 2 skipped (unchanged: no Python source changed in this plan)

## Accomplishments

- `smokeTest.ps1`: `postJson` returns a status and a parsed body and never throws in 5.1 or 7. `checkMomentFiles` fetches the three new scripts (200 each), posts a frame with a separate `scale` key and requires `ok` false and a message that starts with "Entrance keyframes, frame 1: scale is not supported in OBS 30.", then posts the example entrance and requires `ok` true. The script is still LF in the index with `eol=crlf` set, and 49 checks pass in both shells.
- README: features line, a Big moments, Ghost balls, Jackpot zoom and Custom keyframes section under Animations, the check route in the API table, and the smoke test description.
- `docs/customizing.md`: the new settings in the tab list, `.incoming` and `.boardView` in the stable class names, a Custom keyframes section with a worked entrance and exit (both run through `keyframes.problem` and return `None`), the allowed keys and the function table copied from `keyframes.py`, the blocked text, the visible end rule, why separate `scale`, `translate` and `rotate` keys are refused, the console line, and seven Code table rows.
- `docs/architecture.md`: `sequence` on `widget enter`, the `moment` and `attract` rows, the sequence resolver and the hold in Widget presence, a Big moments and ghost balls section, a Custom keyframes section, five Modules rows and the timing rules.
- Decisions 18 and 19 (provisional) with the narrower option for each; the handoff has the phase 4 paragraph, a "From phase 4" backlog, the Verified rows and the "Bigger moments in OBS" item.

## Gate: every check at commit 3a223ee

All fourteen steps ran at commit `3a223ee` with a clean tree (`git status --short` empty before and after). Browser scripts ran with the `python` on PATH and `TEMP` and `TMP` pointed at a folder under the session scratchpad; screenshots went to another folder there. Browser results are headless Chromium 159.0.8154.6, the exe results are the frozen exe, and none of it is OBS.

| Step | Command | Exit | Result |
| :-- | :-- | :-- | :-- |
| 1 | `.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider` | 0 | 338 passed, 2 skipped, 1 warning in 17.81s |
| 2 | `python tests/checkSounds.py` | 0 | 22 ok, 0 FAIL, all checks passed |
| 3 | `python tests/checkSlotEffects.py --shots <folder>` | 0 | 22 ok, 0 FAIL, all checks passed |
| 4 | `python tests/checkSoundsDashboard.py --shots <folder>` | 0 | 15 ok, 0 FAIL, all checks passed |
| 5 | `python tests/checkSlotTable.py --shots <folder>` | 0 | 11 ok, 0 FAIL, all checks passed |
| 6 | `python tests/checkExport.py` | 0 | 15 ok, 0 FAIL (the script prints no closing line) |
| 7 | `python tests/checkMoments.py --shots <folder>` | 0 | 32 ok, 0 FAIL, all checks passed |
| 8 | `python tests/checkGhosts.py --shots <folder>` | 0 | 16 ok, 0 FAIL, all checks passed |
| 9 | `python tests/checkMomentsDashboard.py --shots <folder>` | 0 | 21 ok, 0 FAIL, all checks passed |
| 10 | `python tests/checkZoom.py --shots <folder>` | 0 | 35 ok, 0 FAIL, all checks passed |
| 11 | `python tests/checkIdle.py --seconds 60` | 0 | 5 ok, all checks passed (lines below) |
| 12 | `powershell -NoProfile -File packaging/smokeTest.ps1 -Build`, then `pwsh -NoProfile -File packaging/smokeTest.ps1` | 0 and 0 | 49 ok and 0 FAIL in Windows PowerShell 5.1.26100.9818 and again in PowerShell 7.6.10 on the same zip, each ending `smoke ok: plinkathon-v0.2.0-windows.zip, commit 3a223ee` |
| 13 | `git grep -n $'\xe2\x80\x94' -- ':!LICENSE'` | 1 (no match) | prints nothing |
| 14 | `git status --short` | 0 | empty |

The idle cost record, in full:

```
measured in headless Chromium 159.0.8154.6, not OBS
ghost balls off: renderer 0.51 ms/s, page tasks 0.12 ms/s, gpu 0.00 ms/s, 0 frames in 60 s
ghost balls on, one every 2 s of waiting: renderer 141.18 ms/s, page tasks 122.03 ms/s, gpu 0.00 ms/s, 2779 frames in 60 s
ok   with ghost balls off no frame callback ran
ok   with ghost balls off renderer CPU is under 5 ms/s
ok   with ghost balls on a ghost was drawn
ok   no page errors
ok   server stopped
all checks passed
```

After the gate, `docs/handoff.md` got its Verified rows with `3a223ee` in a docs-only commit (`4f30073`). `git diff HEAD~1 --stat` showed `docs/handoff.md | 3 insertions`, nothing else, so the gate was not rerun (a docs-only commit does not need it). The task 1 change was also run before its commit: 49 ok in 5.1 and 49 ok in 7 on a tree that held the doc edits.

## Task Commits

1. **Task 1: the frozen exe serves the new scripts and refuses a bad keyframe** - `3cb3551` (test)
2. **Task 2: README and maintainer docs for phase 4** - `3a223ee` (docs)
3. **Task 3: gate results in the handoff** - `4f30073` (docs)

## Assumptions

Tier 2 decisions, each with the one place to change it.

* **Placeholder used for the accept check:** the check posts `enterKeyframesExample` from `config.py` (the dashboard's entrance placeholder), not retyped text, so it is the same string a streamer sees. Change in `checkMomentFiles`.
* **Two checks for the refusal,** one on `ok` and one on the message prefix, so a validator that refuses for the wrong reason also fails. Merge them in `checkMomentFiles` to reverse.
* **The README sections are `###` headings under Animations,** not paragraphs, so the anchor `#custom-keyframes` in `docs/customizing.md` and the README links work.
* **The customizing worked example** uses `translateY` and `scale` inside `transform`, a `cubic-bezier(...)` easing on one frame and offsets 0.6 and 0.8. A first draft used `ease-out`, which the validator refuses; both examples are now run through `keyframes.problem` and return `None`.
* **The handoff's "Not verified yet" item 1** quotes the 04-04 figures (0.09 ms/s, `b55e1cb`) as the plan says, and the Verified row holds the gate's own 60 s figures at `3a223ee`. The two differ in window length and run (0.09 versus 0.51 ms/s with ghosts off); both are far under the 5 ms/s limit.
* **New "Not verified yet" item 8 is "Bigger moments in OBS"** and the old item 8 became 9. Reverse by moving it to the end.
* **The four "P1, animation depth" items were removed** from the backlog, with the section heading, because this phase built all four: per-event entrances (big moments), attract mode (ghost balls), custom keyframes and camera moments (jackpot zoom). The "From phase 4" section holds what they left.
* **Deferred items moved into "From phase 4":** ghost cost, first ghost timing, normal ball ahead of the first big ball, `{big}` variable, long banner name, square clip corners, timeline and Reduce motion, `neon.css` selector, test file lengths, old overlay pages, no linter. The ones fixed in this plan (class names, keyframe rules in customizing, architecture, decisions) were dropped from the list.
* **Planning ids in public docs:** decision 19 names no threat id, since `T-04-05` means nothing outside `.planning/`.
* **Smoke test scratch:** run with `TEMP` and `TMP` under the session scratchpad so the zip's scratch folders were not in the system temp. `smokeTest.ps1` itself is unchanged in that respect.

## Deviations from Plan

None - plan executed exactly as written. Process notes:

- The task text said 199 tests pass at the start; the checkout had 338 passed, 2 skipped (plan 04-06's count), and has 338 now.
- The gate's step 9 count is 21 ok lines (18 checks, the screenshot line, the page error line and the server stop line), where plan 04-05's summary says 14. All 21 pass with no FAIL line; the summary's lower figure was not traced.
- `checkExport.py` ends without an "all checks passed" line (it never had one); the exit code and 15 ok lines with no FAIL are the evidence.

## Issues Encountered

None open.

## Known Stubs

None. No stub patterns in the files changed.

## Deferred

* The test files and `overlay.js`, `config.py`, `engine.py`, `dashboard.js` over 300 lines, and the other items above, are in the handoff's "From phase 4" list rather than here.
* `ruff` is not installed in `.venv`, so no Python lint ran in this phase (the plan 04-01 note stands). Dependency audit and `gitleaks` or `semgrep` runs were not part of this plan and no dependency changed.

## Threat Flags

None beyond the plan's register. T-04-25: the three `git grep` checks on README, docs and the phase folder print nothing. T-04-26: the exe's own answer to a bad keyframe and the three script fetches are in the smoke test. T-04-27: the README API table marks `/api/keyframes/check` as needing the token, and the customizing table is copied from `keyframes.py`. T-04-SC: no package added; the build used `packaging/requirements.lock`.

## For UAT

Do these from a terminal at the repo root. Everything here is a look, a feel or a copy read that no script can judge. The screenshots from the gate run are in a folder under the session scratchpad with the names below; to make your own, run the command and open the folder it prints.

1. Make a scratch copy and start the app on a free port, away from your own copy:
   ```powershell
   $env:PLINKATHON_DATA="$env:TEMP\pkUat"; $env:PLINKATHON_PORT="8790"; python -m plinkathon
   ```
   Stop it with Ctrl+C in that terminal when you are done. Open <http://127.0.0.1:8790/dashboard> and <http://127.0.0.1:8790/overlay?bg>.
2. Banner screenshots. Run `python tests/checkMoments.py --shots "$env:TEMP\pkShots"` and open `incomingSample.png` (the sample banner at 560 px), `incomingLong560.png` and `incomingLong360.png` (a 25 character name with a count of 1000). Look at: is the pill readable, is it clearly smaller than a jackpot, does the long name at 360 px lose "gifted 1000" in a way you mind.
3. Ghost screenshot. Run `python tests/checkGhosts.py --shots "$env:TEMP\pkShots"` and open `ghostInAir.png`. Look at: is the ghost faint enough, does it still read as a ball.
4. Zoom screenshots. Run `python tests/checkZoom.py --shots "$env:TEMP\pkShots"` and open `zoomMidSlot3.png`, `zoomMidFirstSlot.png` and `zoomMidLastSlot.png`. Look at: the board stays inside its box, the banner is not scaled, the squarer corners mid-zoom.
5. Animations tab screenshots. Run `python tests/checkMomentsDashboard.py --shots "$env:TEMP\pkShots"` and open `timelineTwoRows1280.png`, `timelineTwoRows560.png`, `keyframeMessage1280.png` and `keyframeMessage560.png`. Look at: two timeline rows with their labels, and the longest validator message (function not allowed in transform) wrapping cleanly at both widths.
6. Feel of the big entrance. In the dashboard Animations tab press **Play big entrance** (also in the preview panel), and open `/overlay?bg` to watch a sample. Look at: the zoom entrance at 1200 ms with the bounce, the 1.5 s pause, the banner timing, then the ball. Then set **Subs for a big moment** to 10 and press **Gift bomb** with 10 under Try it.
7. Feel of ghosts. Turn on **Ghost balls**, set **Stay on screen after the last landing** long enough or turn off auto-hide, and watch `/overlay?bg` for a minute. Look at: alive or noisy, and is 8 s the right gap.
8. Feel of the zoom. Turn on **Zoom toward the slot on a jackpot** and trigger jackpots. Look at: 1.25 times in, a short hold, out, over 1.2 s.
9. Keyframes copy and tone. Pick **Custom keyframes** for Entrance, paste the worked example from `docs/customizing.md`, and type a mistake (`"scale": 0.6`). Look at: the "Looks good" line and the refusal read well, the toast wording on Save.
10. Copy to confirm in one pass: the field titles and descriptions for the new settings (04-UI-SPEC), including the Ghost balls sentence about auto-hide and the Reduce motion description.

Provisional owner decisions from plans 04-01 to 04-06, each with the one place to change it:

| Decision | Plan | Where to change it |
| :-- | :-- | :-- |
| Field and effect names `customEnterKeyframes`, `customExitKeyframes`, effect `custom` (persisted, rename before merge) | 04-01 | `config.py`: `effectNames`, `effectLabels`, the two Fields, `customPairs` |
| `custom` is the last entry of `effectNames` | 04-01 | the `Literal` in `config.py` |
| A Custom keyframes effect with empty text is refused on save | 04-01 | delete `customNeedsKeyframes` in `config.py` |
| An entrance must end visible, an exit must start visible | 04-01 | `visibleProblem` in `keyframes.py` |
| Caps and the allowed function lists, 4 KB, 2 to 12 frames, 8 functions | 04-01 | the tables at the top of `keyframes.py` |
| Two messages that had no spec row (too many functions, unparsable value) | 04-01 | `shapeProblem` and `callProblem` in `keyframes.py` |
| The check route exists | 04-01 | owner question 2 below |
| Defaults `bigEventAt` 0 (off), `bigEnterEffect` zoom, 1200 ms, bounce, `bigBeatMs` 1500, `incomingText` "Incoming: {user} gifted {count}" | 04-02 | `AnimationSettings` and `TextSettings` in `config.py` |
| `bigBeatMs` range 0 to 10000 | 04-02 | `le=10000` in `config.py` |
| `moment` nested under `drop` | 04-02 | owner question 3 below |
| Custom events never count as big | 04-02 | owner question 5 below |
| `unitCount` makes the banner show the whole batch | 04-02 | `enqueueUnit` in `engine.py` |
| `sequence` is always sent on `enter`, including `normal` | 04-02 | `setPresence` in `engine.py` |
| The banner is its own `.incoming` element, a pill 16 px from the top, body font 700 at 24 px, lasting at least `incomingMinMs` 1200 | 04-03 | the `.incoming` rule in `overlay.css`, `tuning.incomingMinMs` |
| Banner padding as a transparent border (clean two line clamp) | 04-03 | `.incoming` in `overlay.css` |
| Sample banner `test_viewer`, tier 1, count from the threshold or 10 | 04-03 | `sampleIncomingDrop` in `moments.js` |
| Overlay backstop refuses `url(`, `image-set` and a backslash | 04-03 | `customBlocked` in `moments.js` |
| One entrance keyframes field for Entrance and Big entrance | 04-01, 04-03 | `config.py` and `readCustom` in `overlay.js` |
| Ghost balls off, 8000 ms (2000 to 120000), `ghostAlpha` 0.45, 700 ms margin before hide | 04-04 | `config.py`, `tuning.ghostAlpha`, `ghostLandMarginMs` in `moments.py` |
| Server-sent ghost paths | 04-04 | owner question 1 below |
| The Ghost balls auto-hide sentence | 04-04 | owner question 4 below |
| The self-stopping render loop | 04-04 | restore the unconditional `requestAnimationFrame(frame)` in `overlay.js` |
| A ghost can roll as soon as it is due after start | 04-04 | seed `lastActivityMs` at start in `engine.py` (a result-adjacent change) |
| A 400 ms live check line | 04-05 | delete `scheduleKeyframeCheck` and `runKeyframeCheck` in `keyframefield.js` |
| Play big entrance in the Animations box and the preview, always enabled | 04-05 | the `replayBig` button in `dashboard.html` and `timelineBox` in `timeline.js` |
| Timeline row labels "Normal event" and "Big moment ({n} or more subs)" | 04-05 | `updateTimeline` in `timeline.js` |
| The jackpot zoom: off by default, 1.25 times, 1200 ms, canvas inside a clipping `.boardView`, instant jackpots zoom too | 04-06 | `jackpotZoom` in `config.py`, `tuning.zoomScale` and `zoomMs`, `zoomTo` in `overlay.js` |

Not done and so not on this list: any check in OBS. The "Bigger moments in OBS" item in `docs/handoff.md` is for phase 2.

Owner questions, one word each, recommended option first:

Owner question 1: invariant 1 and server-sent ghost paths (decision 18). Keep the server choosing ghost paths, or let the overlay roll them like `?demo` with invariant 1 reworded? Answer `server` (recommended: results and ghosts then follow one rule, and nothing in the browser rolls) or `overlay`.

Owner question 2: the new authenticated `POST /api/keyframes/check` route (decision 19, threat T-04-05). Keep it, or errors on save only? Answer `keep` (recommended: the check line while typing, and a typed `url(` never reaches the preview) or `save`.

Owner question 3: the `moment` message nested under `drop` (research F1, a public `/ws` contract). Keep the nesting that `drop` and `landed` use, or flatten it? Answer `nested` (recommended, consistent with the other messages) or `flat`.

Owner question 4: the auto-hide sentence in the Ghost balls description (research F5). Keep "With auto-hide on, they need Stay on screen after the last landing to be longer than the time between ghost balls plus one fall", or drop it? Answer `keep` (recommended: with the defaults a streamer would otherwise see no ghosts and not know why) or `drop`.

Owner question 5: custom events never counting as big (research F4). Keep bits and tips from counting as big, or count them? Answer `never` (recommended: a custom event has no sub count, so a threshold in subs means nothing for it) or `count`.

## Verification

* The gate table above, all fourteen steps at commit `3a223ee`.
* Acceptance greps: `function postJson` 1, `keyframes/check` in the smoke test at least 1, `moments.js` at least 1, `git ls-files --eol packaging/smokeTest.ps1` shows `i/lf` and `attr/text eol=crlf`; `Ghost balls` in README 2, `keyframes/check` in README 1, `customEnterKeyframes` in customizing 1, `.incoming` in customizing 1, `attract` in architecture 3, `keyframes.py` in architecture 2, decision 18 and 19 one each, `Bigger moments in OBS` 1, `skips idle frames` 0, `Attract mode` 0 in the handoff.
* No em dash in README, `docs` or anywhere outside the license; no horizontal rule and no home path in README, `docs` or this folder (`git grep` prints nothing).
* Local branch is 141 commits ahead of origin/main (stacked phases); nothing pushed.

## Self-Check: PASSED

_Implementer: gsd-executor_
