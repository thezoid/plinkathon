---
phase: 05-timer-presets
plan: 05
subsystem: docs-and-gate
tags: [smoke-test, readme, decisions, handoff, phase-gate, uat]

requires:
  - phase: 05-timer-presets
    provides: presets, delivery rules, dashboard note and resend warning (plans 05-01 to 05-04)
provides:
  - packaging/smokeTest.ps1 checkPresetFiles, proving the frozen exe hands out the timer presets and serves presets.js and resend.js
  - README Timer presets section with one recipe and check line per preset, the resend paragraph, dropGuid and the qualified third-party claims
  - docs/architecture.md, docs/customizing.md, decision 20 and docs/handoff.md for phase 5
  - the phase gate (all fifteen steps) at one commit, and the owner's UAT list with five one-word questions
affects: [phase-6]

actuals:
  tokens: 6900
  tasks: 3
  commits: 4
plan_head_before: faec480b54801f53255778e641d71422e8bc4353
plan_head_after: ece058ab0cea423bd79e16e5370b76310f7afa37
commits: 4

tech-stack:
  added: []
  patterns:
    - "A smoke check reads the exe's own schema to prove a data-driven feature shipped"
    - "README check lines are copied from the preset's check record, and a script proves each version and date is present"

key-files:
  created: []
  modified:
    - packaging/smokeTest.ps1
    - README.md
    - docs/architecture.md
    - docs/customizing.md
    - docs/decisions.md
    - docs/handoff.md
    - .planning/STATE.md

key-decisions:
  - "Decision 20 (provisional) records presets as schema data, the two safety switches, the timeout rule and the dashboard-only resend warning, with the five owner questions and their narrower options"

patterns-established:
  - "The phase gate is run at one named commit; a docs-only commit after it only records the results"

requirements-completed: [TMR-01, TMR-02, TMR-03, TMR-04]

coverage:
  - id: D1
    description: "The frozen exe serves presets.js and resend.js and hands out the three timer presets with the Subathon Manager dropGuid body and check record in /api/settings/schema"
    requirement: TMR-01
    verification:
      - kind: smoke
        ref: "packaging/smokeTest.ps1#checkPresetFiles"
        status: pass
    human_judgment: false
  - id: D2
    description: "The README has a recipe and a check line (product, version, date, documentation only wording) for each of the three presets, and no check line claims a replay"
    requirement: TMR-02
    verification:
      - kind: integration
        ref: "README check-line script from the plan's verify step, plus the Replayed against guard grep"
        status: pass
    human_judgment: false
  - id: D3
    description: "The README says the dashboard asks before resending to an output that is not Safe to resend, the resend API does not, what Skip results of 0 seconds does, and that Stagetimer sends results to a cloud service"
    requirement: TMR-04
    verification:
      - kind: integration
        ref: "plan 05-05 task 2 acceptance greps"
        status: pass
    human_judgment: true
  - id: D4
    description: "Every check of the phase ran green at commit 50d27b8"
    requirement: TMR-03
    verification:
      - kind: integration
        ref: "gate steps 1 to 15 below"
        status: pass
    human_judgment: false

duration: 55min
completed: 2026-12-09
status: complete
---

# Phase 5 Plan 05: Docs, smoke test and phase gate Summary

**The frozen exe is proven to hand out the three timer presets, the README and maintainer docs describe them with honest "checked against documentation" lines, decision 20 records the rules and five open owner questions, and every check of the phase passed at one commit (`50d27b8`).**

## Performance

- **Duration:** about 55 min (most of it two runs of the gate)
- **Completed:** 2026-12-09
- **Tasks:** 3 of 3
- **Files modified:** 7 (none created; this SUMMARY aside)
- **Tests:** 395 passed, 2 skipped (356 and 2 at the start of the phase)

## Accomplishments

- `packaging/smokeTest.ps1`: `checkPresetFiles` fetches `presets.js` and `resend.js`, reads the `presets` list from the exe's `/api/settings/schema`, checks the three timer keys, that the Subathon Manager body holds `{dropGuid}` and that its check record says `v2.0.5` and "documentation and source". Called from `checkFirstStart` after `checkMomentFiles`. 5.1 compatible, line endings unchanged (`i/lf`, `attr/text eol=crlf`). The script went from 49 to 54 checks.
- `README.md`: features line and Security line qualified for the Stagetimer preset; a "Timer presets" section with one recipe and one check line per preset, "Other timers" (no documented API found), "Resends and retries"; `{dropGuid}` in the variable table; the resend API row says the dashboard asks first and the API does not.
- `docs/architecture.md` (modules, `/ws` `delivery.skipped`, a "Timer presets and resend safety" section), `docs/customizing.md` (preset row now points at `presets.py`, plus the skip and timeout rule row and the resend warning row), `docs/decisions.md` (decision 20), `docs/handoff.md` (status, phase 5 paragraph, three Verified rows, the "Timer presets against the real products" item, a "From phase 5" backlog heading).
- The gate: all fifteen steps at `50d27b8`, below.

## Task Commits

1. **Task 1: The frozen exe hands out the timer presets** - `aeed0e2` (test)
2. **Task 2: README and maintainer docs** - `36ce775` (docs)
3. **Task 3: Phase gate** - `50d27b8` (docs: an em dash fix the gate found), `ece058a` (docs: the Verified rows with the gate commit)

## Gate results

Run at commit `50d27b8` (the clean tree after the fix described under Deviations). The first full run, at `36ce775`, passed steps 1 to 13 and failed step 14, so the whole list was run again at `50d27b8`. `TEMP` and `TMP` pointed at a folder under the session scratchpad; screenshots went to a folder there too.

| Step | Command | Result |
| :-- | :-- | :-- |
| 1 | `.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider` | exit 0, `395 passed, 2 skipped, 1 warning in 18.74s` |
| 2 | `python tests/checkSounds.py` | exit 0, 22 ok, `all checks passed` |
| 3 | `python tests/checkSlotEffects.py --shots <folder>` | exit 0, 22 ok, `all checks passed` |
| 4 | `python tests/checkSoundsDashboard.py --shots <folder>` | exit 0, 15 ok, `all checks passed` |
| 5 | `python tests/checkSlotTable.py --shots <folder>` | exit 0, 11 ok, `all checks passed` |
| 6 | `python tests/checkExport.py` | exit 0, 15 ok, no FAIL, ends `ok   server stopped` |
| 7 | `python tests/checkMoments.py --shots <folder>` | exit 0, 34 ok, `all checks passed` |
| 8 | `python tests/checkGhosts.py --shots <folder>` | exit 0, 16 ok, `all checks passed` |
| 9 | `python tests/checkMomentsDashboard.py --shots <folder>` | exit 0, 27 ok, `all checks passed` |
| 10 | `python tests/checkZoom.py --shots <folder>` | exit 0, 38 ok, `all checks passed` |
| 11 | `python tests/checkPresets.py --shots <folder>` | exit 0, 25 ok, `all checks passed` |
| 12 | `python tests/checkResend.py --shots <folder>` | exit 0, 22 ok, `all checks passed` |
| 13a | `powershell -NoProfile -File packaging/smokeTest.ps1 -Build` (Windows PowerShell 5.1.26100.9818) | exit 0, 54 ok, no FAIL, `smoke ok: plinkathon-v0.2.0-windows.zip, commit 50d27b8` |
| 13b | `pwsh -NoProfile -File packaging/smokeTest.ps1` (PowerShell 7.6.10, same zip) | exit 0, 54 ok, no FAIL, same `smoke ok` line |
| 14 | `git grep -n $'\xe2\x80\x94' -- ':!LICENSE'` | no output |
| 15 | `git status --short` | empty |

The Verified rows in `docs/handoff.md` were then filled with `50d27b8` and committed as `ece058a`. `git diff HEAD~1 --stat` showed only `docs/handoff.md` changed (3 insertions), so the gate was not rerun: a docs-only commit does not need it.

Two earlier task-level runs also passed: after task 1, the smoke test built a zip and passed 54 checks in Windows PowerShell 5.1 and in PowerShell 7.6.10 (at `faec480` plus the uncommitted script).

## Assumptions

Tier 2 decisions made while writing the docs, each with how to reverse it.

* **The Subathon Manager repository link** is `https://github.com/WolfwithSword/SubathonManager`, taken from 05-RESEARCH (the license finding cites it). Change: the one link in the README's Subathon Manager section.
* **README intro sentence "If something doesn't match your copy of the product, tell us in an issue"** invites reports. Remove it if the owner would rather not.
* **The Stagetimer rate advice** ("keep **One ball per gift batch** on") uses the existing setting by its dashboard title, instead of a new "group gift batches" phrase.
* **Mix It Up recipe step 3** ("a cooldown or a cost can stop it") is a consequence of `IgnoreRequirements` being false (plan 05-01), not a documented message. Change with owner question 5.
* **The README names no preset as "working" anywhere.** Every check line is the 05-RESEARCH wording with the product, version and date from the preset's `check` record, and a script proves each is in the README.
* **Decision 20 is numbered 20 and dated 2026-12-09, provisional**, in one paragraph like decisions 17 to 19, with the five owner questions inside it.
* **`docs/architecture.md` and `docs/customizing.md` have CRLF line endings in the working tree** (the index is LF, `.gitattributes` normalizes); the edits kept each file's working-tree endings, so git shows only the intended lines.
* **The smoke test header comment was not changed**: it names no individual checks, so there was nothing to update.
* **The removed P1 item is "Output presets for popular timers" in `docs/handoff.md`.** This phase built it. The rest of that section (EventSub, YouTube and Kick) is untouched.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] The gate's em dash check failed on a status line from phase 1**
- **Found during:** Task 3, step 14, at `36ce775`
- **Issue:** `.planning/STATE.md` line 32 read "Phase complete, ..." with an em dash (it has been there since a phase 1 state update, and the GSD state tools write that string). The plan's check covers the whole tree outside `LICENSE`, and the project rule is no em dash anywhere.
- **Fix:** replaced it with a comma. Then reran the whole gate, as the plan requires.
- **Files modified:** `.planning/STATE.md`
- **Commit:** `50d27b8`
- **Note:** the state tools can write the same string again when they mark a phase complete; the final docs commit of this plan checks for that and fixes it before committing (see the closing note under Verification).

### Not deviations

The plan's start-of-phase count (356 passed) is now 395 because plans 05-01 and 05-02 added tests; the gate records the real figure.

## Issues Encountered

None beyond the em dash above. `ruff` is still not installed, so no lint ran in this plan (same as plans 05-01 to 05-04).

## Known Stubs

None. `PASTE_COMMAND_ID`, `PASTE_ROOM_ID` and `PASTE_API_KEY` are the intended visible placeholders.

## Deferred

* The phase 5 items a maintainer must know moved into `docs/handoff.md` under "From phase 5": dropped connections after sending still retry, a viewer named SYSTEM in Subathon Manager, the Mix It Up REST reference answering 404, the "sending" badge for an output added late, the Mix It Up toast checked by text only, and the check record being the thing to edit after a replay.
* No Python linter (`ruff`), as in phases 3 and 4: adding one is a new dependency, so the owner decides.
* `docs/handoff.md` was not restructured beyond phase 5; its older Verified rows still describe earlier commits.

## Threat Flags

None. T-05-18 (no home path or user name in README, docs or this folder: the `git grep` gate prints nothing), T-05-19 (the smoke test reads the exe's presets and fetches both scripts), T-05-20 (check lines copied from the records, script and `Replayed against` guard both clean), T-05-21 (features and Security lines qualified, Stagetimer recipe says what is sent and where, the old features wording count is 0) and T-05-22 (README recipe step about Subathon Manager listening to subs itself) are covered.

## For UAT

Everything an executor could check by a tool passed. What is left is looking, reading and two live replays. Run these from a terminal in the repo folder, in order. None of them touches your own copy on port 8777: the scripts start their own server on a free port and a scratch data folder.

1. Make the screenshots (PowerShell, from the repo folder), and open the folder:
   ```
   mkdir $env:TEMP\p5shots
   python tests/checkPresets.py --shots $env:TEMP\p5shots
   python tests/checkResend.py --shots $env:TEMP\p5shots
   explorer $env:TEMP\p5shots
   ```
2. Look at these files, for layout and spacing only (the scripts already checked that nothing overflows):
   * `mixItUpNote1280.png` and `mixItUpNote560.png`: the Mix It Up note under the Add output list
   * `stagetimerNote1280.png` and `stagetimerNote560.png`: the Stagetimer note
   * `stagetimerToast560.png`: the toast right after adding Stagetimer
   * `resendDialogLong1280.png` and `resendDialogLong560.png`: the warning dialog for two outputs with long names and a long error
   * `recentSkippedAndFailed1280.png`: Recent results with a neutral skipped badge beside a pink failed one
3. Read the copy for tone (sentence case, plain, no shouting): the notes and help lines in `plinkathon/presets.py`, the toast `presetAddedToast` in `plinkathon/static/presets.js`, the dialog text `resendText` and the skipped copy `skippedCopy` in `plinkathon/static/resend.js`, and the empty list line "No outputs yet. Pick your timer or bot below, then press Add output." in `renderObjectList` (`dashboard.js`).
4. Read the README's "Timer presets" section once, as a streamer would: `rtk read README.md` and look for the "Timer presets" heading. Check that no line says a preset was tested.
5. The provisional decisions to confirm or change, each with the one place to change it:

   | Decision | Where to change it |
   | :-- | :-- |
   | Presets live in `presets.py` and reach the dashboard as `presets` on `targets` | the hint in `plinkathon/config.py` |
   | Subathon Manager body sends `"points":{count}` and `"user":"{user}"` | `subathonManagerBody` in `presets.py` and its fixture |
   | `dropGuid` is the uuid5 of the dropId under a fixed namespace | `plinkathon/templates.py`, the body and its fixture (a test fails on purpose if the namespace changes) |
   | Mix It Up sends `Platform` Twitch, seconds then viewer, `IgnoreRequirements` false | `mixItUpBody` in `presets.py` and its fixture |
   | The Stagetimer preset exists | delete its entry, fixture and `timerKeys` entry in the tests, and its README section |
   | The Subathon Manager preset exists (AGPL-3.0-only) | the same three deletions |
   | Help copy for each preset | `help` in `presets.py` |
   | Option labels "Mix It Up command" and "Stagetimer (cloud, paid plan)" | `label` in `presets.py` |
   | `skipZero` name and title "Skip results of 0 seconds", on in the three timer presets | the field in `config.py` and the flags in `presets.py` |
   | `resendSafe` titled "Safe to resend", off in every preset | the field in `config.py` and the flags in `presets.py` |
   | No retry after a read or write timeout for every output that is not Safe to resend | the `httpx.TimeoutException` clause in `OutputDispatcher.attempt` (`outputs.py`) |
   | Only read and write timeouts stop the retry | the `ConnectTimeout` and `PoolTimeout` clause in `attempt` |
   | The skipped record shape | `skippedRecord` in `outputs.py` |
   | The not-retried sentence and the `skipZero`, `resendSafe` and `retries` descriptions | `notRetriedText` in `outputs.py` and `config.py` (a test pins both) |
   | An always-visible note, not a details element | `fillPresetNote` in `presets.js` and the `presetNote` element in `renderObjectList` |
   | The toast, 7000 ms, ending "Send test adds real time to your timer." | `presetAddedToast` in `presets.js`; the duration is the third argument of `toast(...)` in `renderObjectList` |
   | The check sentence formats | `presetCheckSentence` and `presetShortCheck` in `presets.js`, and `checkSentence` and `shortCheck` in `tests/checkPresets.py` |
   | The warning is per output, so a refused connection also asks | the `caution` filter in `resendTargets` (`resend.js`) |
   | The resend API resends without asking | the route in `app.py` (no confirm flag exists) |
   | Buttons "Resend result" and "Don't resend" | the `confirmAction` call in `resend(entry)` (`dashboard.js`) |
   | One "{name}, last try: {error}" line per output, and the dialog text | `resendText` in `resend.js` |
   | The skipped badge "{name} skipped" and the skipped Send test copy | `skippedCopy` in `resend.js` and the badge text in the two loops of `renderResults` |

6. Live replay 1, Subathon Manager (needs the product installed on the stream PC; an executor never ran this):
   * In Plinkathon, **Add output** with the **Subathon Manager** preset and save.
   * In Subathon Manager, set a base time above 0 and note the timer.
   * Press **Send test** on the output. The timer should gain the sample seconds once.
   * Open Recent results, find the test or a real result, and press **Resend** (an output that is not Safe to resend asks first; confirm). Look at whether the time is added a second time.
   * If it is not added again, the preset can turn **Safe to resend** on. In one commit: set `resendSafe` to `True` in the `subathonManager` entry of `plinkathon/presets.py`, change its check record's `how` to `replayed on this PC` with the date, and update the README check line to match (`tests/test_presets.py` pins the record to the fixture).
7. Live replay 2, Mix It Up (needs the product installed): turn on the Developer API, make a command that adds `$arg1text` seconds to a timer, open `http://localhost:8911/api/v2/commands` to find its id, paste it over `PASTE_COMMAND_ID`, then press **Send test** and watch the timer. If it works, change the preset's check record the same way as above.
8. Stagetimer: replay only if you buy a plan. Nothing else to do.
9. After step 6 or 7, add what you found to the "Timer presets against the real products" item in `docs/handoff.md`.

Owner questions, one word each, recommendation first. Reply with the word for each.

* **Owner question 1:** keep the Stagetimer preset, a paid cloud vendor that receives the room id and seconds? Answer: keep or remove. Remove deletes its entry, fixture and README section, and TMR-03 moves to v2. Recommendation: keep (nothing is sent until the streamer pastes their own room and key, and the note says what leaves the PC).
* **Owner question 2:** keep the Subathon Manager preset, given its AGPL-3.0-only license? Answer: keep or remove. Recommendation: keep (Plinkathon only sends it HTTP requests and bundles none of its code).
* **Owner question 3:** no retry after a read or write timeout for every output that is not Safe to resend? Answer: wide or narrow. Narrow means `retries: 0` on the three timer presets only. Recommendation: wide (a webhook that ran twice is the same danger as a timer that added time twice).
* **Owner question 4:** keep Skip results of 0 seconds on for Subathon Manager now that points stop its default time? Answer: on or off (05-RESEARCH Finding 2). Recommendation: on (it also keeps a 0x slot from sending a pointless request).
* **Owner question 5:** Mix It Up `IgnoreRequirements`? Answer: false or true (05-RESEARCH Pitfall 4). Recommendation: false (the documented example; true would skip a streamer's own cooldown and cost rules).

Follow-up that needs the stream PC: "Timer presets against the real products" in `docs/handoff.md` (steps 6 and 7 above).

## Verification

* Task 1 acceptance: `function checkPresetFiles` 1, `settings/schema` and `resend.js` in the script, `git ls-files --eol` still `i/lf` and `attr/text eol=crlf`.
* Task 2 acceptance greps all met (`### Timer presets` 1, `no documented API found` 1, `dropGuid` 2, `Safe to resend` 3, the old features wording 0, `Replayed against` 0, the architecture, customizing, decision and handoff counts), and the plan's script printed `readme check lines ok`. The em dash, horizontal rule and home path gates printed nothing.
* Task 3 acceptance: the fifteen gate steps are in the table above; `Owner question 1:` to `Owner question 5:` are in this file; the em dash and home path gates print nothing for this folder.
* Nothing was sent to a real Subathon Manager, Mix It Up or Stagetimer, nobody installed one, and the owner's copy on port 8777, its folder, the repo's `data` folder, the real `%LOCALAPPDATA%\Plinkathon` and OBS were never touched. Every process the checks started used a scratch data folder and a free port and was stopped by the script that started it.

* Closing note: marking the plan complete made the state tools write the em dash status string into `.planning/STATE.md` again, so it was replaced by a comma again before the final docs commit, and `git grep` for the em dash prints nothing at that commit. Future phases will hit the same string; the cause is the GSD state tool, not this repo.

## Self-Check: PASSED

_Implementer: gsd-executor_
