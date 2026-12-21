---
phase: 07-kick-through-streamer-bot
verified: 2026-12-20T00:00:00Z
status: human_needed
score: 3/4 must-haves verified
covered_files:
  - ".planning/phases/07-kick-through-streamer-bot/07-01-PLAN.md"
  - ".planning/phases/07-kick-through-streamer-bot/07-01-SUMMARY.md"
  - ".planning/phases/07-kick-through-streamer-bot/07-02-PLAN.md"
  - ".planning/phases/07-kick-through-streamer-bot/07-02-SUMMARY.md"
  - "README.md"
  - "docs/decisions.md"
  - "docs/handoff.md"
  - "examples/streamerbotKick.cs"
  - "plinkathon/config.py"
  - "plinkathon/events.py"
  - "tests/test_kick.py"
covered_digest: "v4:sha256:a2d835d6a2184a3fd39c81c40f094d2298c69108da3aba54b8c77ff636c95b03"
behavior_unverified: 0
overrides_applied: 0
human_verification:
  - test: "Build the action from the README section 'Kick, through Streamer.bot' in Streamer.bot 1.0.5 or later, then use each of the four Kick triggers' test option once (queue item '7: Build and test the Kick action in Streamer.bot')"
    expected: "Save and Compile shows no error; one Plinkathon line with 200 per trigger in the Streamer.bot log; Recent results shows a base of 1:30 per sub with Base time per Kick sub set to 90 seconds. Any menu label or variable name that differs from the page is recorded"
    why_human: "Only the owner's desktop Streamer.bot can run the action. The variable names (user, count, isAnonymous, recipient.N.userName) and menu labels come from documentation read on 2026-12-20 and were never run"
  - test: "Export the working action to the clipboard with the token line empty and a generic author, and send the string back (same queue item)"
    expected: "A string a later run can decode (base64, four bytes SBAE, gzip JSON), test and commit as docs/streamerbot/plinkathon-kick.sb"
    why_human: "Roadmap criterion 1 asks for an importable action. Streamer.bot documents no integer type for the four Kick triggers, so only a real export can supply them. A guessed number could land on the wrong trigger and never fire with no error"
  - test: "Watch one real Kick gift of 3 and one gift of 1, and read Streamer.bot's action history (queue item '7: Watch one real Kick gift')"
    expected: "One batch worth 3 for the mass gift, one sub for the gift of 1. If a recipient also fires Subscription, or both gift triggers fire for a gift of one, those count extra and the recipient-memory backlog item in docs/handoff.md becomes work"
    why_human: "Streamer.bot's documentation does not say which Kick triggers fire together, and no live Kick event was run"
  - test: "Confirm or change the four Kick choices taken without the owner (queue item '7: Kick event questions'): source word, own base time, happy hour applies, resubs follow the existing switch"
    expected: "All recommended, or an answer for each"
    why_human: "Owner decisions; the first two are costly to reverse once streamers import actions and old settings files carry the field name"
---

# Phase 7: Kick through Streamer.bot Verification Report

**Phase Goal:** A Kick streamer can follow a README recipe so Kick subs, resubs and gifts reach the board through Streamer.bot, with a base time they control and mass gifts counted once
**Verified:** 2026-12-20
**Status:** human_needed
**Re-verification:** No, initial verification

Criteria 2, 3 and 4 hold in code and tests. Criterion 1 holds in code and README in every part except two that no code change can close: an importable Streamer.bot action (no import string) and a check of the variable names against a test trigger in a real Streamer.bot. Both need the owner's desktop app, so the status is human_needed and not gaps_found. The README, the handoff, decision 24 and the queue all say so plainly, and none claims a run that did not happen. Since the last source commit 207b56f only planning docs and `docs/handoff.md` changed (`git diff --name-only 207b56f HEAD` lists five documentation files), so the recorded frozen exe smoke (62 ok in PowerShell 5.1 and 7) still applies and was not rerun.

## Goal Achievement

### Observable Truths

| # | Truth (ROADMAP success criterion) | Status | Evidence |
|---|-----------------------------------|--------|----------|
| 1 | README Kick recipe with an importable Streamer.bot action that sends Kick sub, resub, gift and mass gift triggers to `/api/events`; variable names checked against Streamer.bot documentation, and against a test trigger in a real Streamer.bot if Phase 2 installed it, and the recipe says which | ? UNCERTAIN, human_needed (partial in two named ways) | Met: README section "Kick, through Streamer.bot" (lines 80 to 120) with five steps and a table of trigger, type sent and variables read; `examples/streamerbotKick.cs` handles `KickSubscription`, `KickResubscription`, `KickGiftSubscription`, `KickMassGiftSubscription`, refuses any other trigger, posts `type`, `user`, `count`, `source = "kick"` built by `JsonConvert.SerializeObject`; the README says the names come from documentation read on 2026-12-20 and "were not run". `testKickActionSendsWhatTheIntakeReads` and `testReadmeKickRecipeNamesRealThings` pin the file and the section. The conditional clause (real Streamer.bot test trigger "if Phase 2 has installed it") does not bind: Phase 2 has not run. Not met: no import string, so the action is not importable. Not closable by code: the integer type of each Kick trigger is documented nowhere (07-RESEARCH.md Q3, whole docs repo searched), a guess could land on the wrong trigger with no error, and only an export from the owner's app supplies the numbers. Classification: human_needed |
| 2 | Kick events carry no tier, so the dashboard has a base time for Kick events, and an event from Kick with no tier drops with exactly that time (test) | VERIFIED | `config.py:199` `kickSecondsPerSub` (default 60, title "Base time per Kick sub", `widget("duration")`, so the dashboard renders it with no hand-built form). `events.py` `isTierless` (Kick source and no tier sent), `dropBlankTier` (null, empty or spaces count as not sent), `baseMsFor` uses `kickSecondsPerSub * count * globalMultiplier`. `testRecipeShapedKickEventsDropWithTheKickBase` posts the four recipe shapes through `/api/events` with `secondsPerSub` 45 and tier 1 multiplier 3 as decoys and reads baseMs 90000 for the singles and 450000 for the gift of 5 from `/ws`; `testKickBaseTimesCountAndHappyHour`, `testBlankTierCountsAsNotSent`, `testOtherSourcesWithoutATierStayTierOne`, `testKickWithATierUsesTierRules`, `testRestartKeepsTheKickBaseDecidedAtQueueTime` (queue replay keeps the queued base), `testOldSettingsAndTheSchemaOfferTheKickBase` (old `settings.json` loads with 60, schema carries title and widget) |
| 3 | A Kick mass gift of N counts once, as one batch worth N and not 2N when per-recipient triggers also fire (test with a mass gift plus recipient events); a live Kick gift is not claimed unless run | VERIFIED (intake level; trigger order unverified and stated so) | `events.py` `absorbEarlyRecipients` takes early recipients out of the open batch, `recordBombBudget` and `eatenByBomb` eat later ones, `batchKey` gives Kick its own lane, `CrossSourceLedger.keyFor` returns None for Kick. `testMassGiftWithRecipientsInAnyOrderCountsOnce` runs (0 before, 5 after), (3, 2) and (5, 0) and each ends as one unit of count 5. Also `testTwoMassGiftsInARowKeepBothBudgets` (total 5), `testSinglesBeyondTheMassGiftStillCount` (7 singles plus a mass of 5 is 7, not 12), `testKickNeverMatchesNativeTwitch`, `testKickKeepsItsOwnBudgetsAndBatches`, `testAnonymousKickGiftsShareOneLane`. No live Kick gift is claimed anywhere: README, handoff item 12 and decision 24 say none was run, and the README warns that a recipient also firing Subscription, or both gift triggers firing for a gift of one, would count extra |
| 4 | README states the known Kick limits plainly: no native receiver in v1, and a gift whose card payment failed may still add balls and time, so the streamer can correct the timer by hand | VERIFIED | README lines 120 ("Plinkathon has no Kick receiver of its own. Streamer.bot must stay online and signed in, and nothing arrives while it is closed") and 119 ("A gift whose card payment failed may still add balls and time. Correct your timer by hand"). Also stated: no import string and why, duplicates count twice, anonymous gifters share a lane, Kick never merges with Twitch, late recipients double count past the follow-up window |

**Score:** 3/4 truths verified (0 present but behavior-unverified). Truth 1 is carried as UNCERTAIN for the owner.

### Required Artifacts

| Artifact | Expected | Status | Details |
|----------|----------|--------|---------|
| `examples/streamerbotKick.cs` | the one source of the action | VERIFIED | 75 lines, SPDX header, token line empty (tested), refused events logged as errors with the status and no viewer name, count capped at 10000, `using` blocks, 10 second timeout; no `console.log` style stubs, no debt markers. Never run in Streamer.bot |
| `plinkathon/events.py` | Kick lane, tierless pricing, early absorb | VERIFIED | 323 lines, over the 300 line rule, already recorded in the handoff backlog |
| `plinkathon/config.py` | `kickSecondsPerSub` | VERIFIED | schema-first field, one definition |
| `tests/test_kick.py` | behaviour tests | VERIFIED | pure, API and recipe-file tests, all green in the full suite |
| README section, decision 24, handoff, queue items | documentation | VERIFIED | claims match the code; "Not verified yet" item 12 lists what was not run |
| `docs/streamerbot/plinkathon-kick.sb` | import string | MISSING, accepted | Deliberately not shipped (decision 24, README). Closing it needs the owner's export |

### Key Link Verification

| From | To | Status | Details |
|------|----|--------|---------|
| C# action body | `InboundEvent` fields | WIRED | `type`, `user`, `count`, `source` are the model's own fields; `testKickActionSendsWhatTheIntakeReads` pins the member list |
| `source: kick` | `isTierless`, `baseMsFor`, `batchKey`, ledger skip | WIRED | `receive` stores the canonical `kick` and sets `tierless` on the unit |
| `kickSecondsPerSub` | `baseMsFor` | WIRED | read from `EventSettings` at queue time and stored as `baseMs`, so a restart replays the same time |
| README section | C# file and settings title | WIRED | `testReadmeKickRecipeNamesRealThings` |

### Data-Flow Trace (Level 4)

| Artifact | Data | Source | Real data | Status |
|----------|------|--------|-----------|--------|
| Kick drop base time | `unit["tierless"]` to `baseMs` | `POST /api/events` through `receive` to `planDrops` to `/ws` landed entry | Yes (API test reads 90000 and 450000 from the websocket) | FLOWING |
| Mass gift count | `unit["count"]` after absorb | `EventIntake.openBatches` and `bombBudget` | Yes (`Tally` drains real intake state) | FLOWING |

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
|----------|---------|--------|--------|
| Whole suite | `E:/repos/plinkathon/.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider` | 611 passed, 2 skipped in 67 s (run once in this verification) | PASS |
| Only docs changed since the smoke build | `git diff --name-only 207b56f HEAD` | 07-SECURITY.md, 07-VALIDATION.md, two 07.1 planning files, docs/handoff.md | PASS |
| No em dash in tracked text files | `git ls-files` piped to grep for U+2014, minus license, fonts and binaries | no matches | PASS |
| No debt markers in phase code | grep TBD, FIXME, XXX in the C#, events, config and tests | no matches | PASS |
| No home path in phase 7 docs, README, docs, examples | grep for user profile path | only a grep pattern inside 07-02-PLAN.md line 245 (the gate's own search string, not a path). Older phase files carry paths and belong to the phase 8 scrub | PASS |

Recorded, not rerun here: `packaging/smokeTest.ps1 -Build` 62 ok in Windows PowerShell 5.1 (fresh build) and in PowerShell 7 at 207b56f, headless Chromium check of the Base time per Kick sub field at 1280 and 560 px, and the Roslyn compile of the C# against stand-in classes (proves syntax and HttpClient calls only).

### Probe Execution

No probe scripts declared. Step 7c skipped.

### Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
|-------------|-------------|-------------|--------|----------|
| KICK-01 | 07-02 (and 07-01 for the intake) | Follow a README recipe that sends Kick subs, resubs and gifts from Streamer.bot to the board | SATISFIED as written, unproven at runtime | The recipe, the action file and the tested intake exist. Marking it Complete is honest for the requirement text, which does not say importable. It is not run in Streamer.bot, and the README says so. Roadmap criterion 1's import-string and real-trigger clauses stay with the owner |
| KICK-02 | 07-01 | Kick events with no tier get a base time the streamer can set | SATISFIED | Truth 2 |
| KICK-03 | 07-01 | A Kick mass gift counts once | SATISFIED at intake | Truth 3. Which real triggers fire together is unverified and stated |

All three IDs appear in plan frontmatter and in REQUIREMENTS.md (marked Complete). No orphaned requirement maps to Phase 7. KICK-04 (native intake) is v2 and correctly open.

### Review Findings

07-REVIEW.md: no critical, two warnings, seven info. WR-01 and WR-02 and IN-01 to IN-05 are fixed (I read the current C# and `events.py`: refused events log at error level without the name, the port comment is present, the source is stored as `kick`, `keyFor` reads source with a default, the count is capped). IN-06 stays open (any non-blank tier text counts as sent and uses tier rules; the shipped action sends none) and IN-07 is partly covered (expiry of the budget and the unbounded websocket wait loop in `testRecipeShapedKickEventsDropWithTheKickBase` are not pinned or bounded). None contradicts a success criterion.

### Anti-Patterns Found

| File | Pattern | Severity | Impact |
|------|---------|----------|--------|
| `plinkathon/events.py` | 323 lines, over the 300 line rule | Info | In the handoff backlog |
| `tests/test_kick.py` | `while len(landed) < 4` has no bound | Info | A lost drop would hang the run, not fail it (IN-07) |
| `examples/streamerbotKick.cs` | one `HttpClient` per compile | Info | Accepted in the review disposition |
| debt markers (TBD, FIXME, XXX) | none | none | |

### Human Verification Required

1. **Build and test the action in Streamer.bot.** Close any copy of Plinkathon, start a scratch one on port 8777 with `PLINKATHON_DATA` on a temp folder, set Base time per Kick sub to 90 seconds, build the action from the README, press Save and Compile, then use each of the four triggers' test option once. Expected: no compile error, one Plinkathon line with 200 per trigger, Recent results shows 1:30 per sub. Note any label or variable name that differs. Why human: only the desktop app runs it.
2. **Export the working action.** With the token line empty and a generic author, export to the clipboard and send the string back. Expected: a string that decodes as base64, then `SBAE`, then gzip JSON, from which the four Kick trigger numbers are read, a test is added and the README sentence about the missing string is changed. Why human: only a real export supplies the trigger numbers. This closes the "importable" half of roadmap criterion 1.
3. **Watch one real Kick gift of 3 and one of 1.** Read Streamer.bot's action history. Expected: one batch worth 3, then one sub. Why human: the order and set of triggers that fire together is undocumented.
4. **Answer the four Kick choices** in the queue (all recommended is the build's behaviour).

### Gaps Summary

No code gaps. Nothing in criteria 2, 3 and 4 is open, and criterion 1 is met in every part code can reach. The two parts it cannot reach, an import string and a check against a real test trigger, are named in the README, decision 24, the handoff and the owner queue, and cannot be produced without the owner's Streamer.bot. If the owner would rather accept the build-it-yourself recipe in place of an import string, an override can be recorded by the owner; none is recorded here.

_Verified: 2026-12-20_
_Verifier: Claude (gsd-verifier)_
