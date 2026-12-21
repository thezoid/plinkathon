---
phase: 07-kick-through-streamer-bot
plan: 02
subsystem: event-intake
tags: [kick, streamerbot, recipe, docs, phase-gate]

requires:
  - phase: 07
    provides: kickSecondsPerSub, isKickSource, batchKey, absorbEarlyRecipients, tests/test_kick.py (plan 07-01)
provides:
  - examples/streamerbotKick.cs, the one source of the Streamer.bot action
  - README section "Kick, through Streamer.bot", a source row in the event table, a Kick line under Gift bombs
  - decision 24, the architecture section, the handoff entries and a Verified row
  - COVERAGE.md for the Streamer.bot Kick triggers
  - two owner queue items (build and test the action, watch one real gift)
  - the phase 7 gate at one commit
affects: [07.1]

actuals:
  tokens: 18000
  tasks: 3
  commits: 3

plan_head_before: 0e34d383b33aec2292fddf3b861ec62e44e738db
plan_head_after: 08d3c28965f8ca85e7edbdfe031b7f4313284305

tech-stack:
  added: []
  patterns:
    - "The recipe is one C# file that the README links, so the steps and the code cannot drift apart"
    - "A test reads the C# for the JSON members it sends and the README for the names it uses"

key-files:
  created:
    - examples/streamerbotKick.cs
    - .planning/phases/07-kick-through-streamer-bot/COVERAGE.md
  modified:
    - README.md
    - tests/test_kick.py
    - docs/decisions.md
    - docs/architecture.md
    - docs/handoff.md
    - .planning/HUMAN-QUEUE.md

key-decisions:
  - "No import string: the four Kick trigger type numbers are undocumented, so only a real export can supply them"
  - "No id in the payload: Streamer.bot does not expose Kick's message id, so a duplicate delivery counts twice and the README says so"
  - "The C# stays in one file and the README links it instead of quoting it a second time"

requirements-completed: [KICK-01, KICK-02, KICK-03]

coverage:
  - id: D1
    description: "The action sends exactly type, user, count and source kick, with an empty token, and the board accepts that payload"
    requirement: KICK-01
    verification:
      - kind: unit
        ref: "tests/test_kick.py#testKickActionSendsWhatTheIntakeReads"
        status: pass
      - kind: integration
        ref: "tests/test_kick.py#testRecipeShapedKickEventsDropWithTheKickBase"
        status: pass
    human_judgment: true
    rationale: "The C# compiled against stand-in classes only. Streamer.bot's compiler, variable names and menu labels were not run"
  - id: D2
    description: "The README section links the C# file, names the setting, the four triggers and says the recipe was not run"
    requirement: KICK-01
    verification:
      - kind: unit
        ref: "tests/test_kick.py#testReadmeKickRecipeNamesRealThings"
        status: pass
    human_judgment: true
    rationale: "Whether a streamer can follow the steps on a real Streamer.bot is the owner's check"
  - id: D3
    description: "The phase gate passes at one commit: full pytest, frozen exe smoke in PowerShell 5.1 with a fresh build and in PowerShell 7, and the text checks"
    requirement: KICK-03
    verification:
      - kind: integration
        ref: "packaging/smokeTest.ps1 at 3c44635, 62 ok in both shells"
        status: pass
    human_judgment: false

duration: 40min
completed: 2026-12-20
status: complete
---

# Phase 7 Plan 02: Kick recipe and phase gate Summary

**A Streamer.bot C# action and a README recipe that post Kick subs, resubs and gifts to the board, with every unproven part labelled, and the phase gate green at one commit.**

## Performance

- **Duration:** about 40 min
- **Tasks:** 3 of 3
- **Files:** 8 (2 created, 6 modified), no existing test edited
- **Tests:** 609 passed, 2 skipped (607 and 2 before this plan, 2 new tests)

## Accomplishments

- `examples/streamerbotKick.cs`: `GetEventType` picks sub, resub or gift (any other trigger logs a warning and returns false), a mass gift reads `count` and falls back to counting `recipient.N.userName`, an empty name or `isAnonymous` becomes `anonymous`, and the JSON is built by `JsonConvert.SerializeObject` so a name with quotes or an ampersand cannot break it. The token line is empty.
- README: "Kick, through Streamer.bot" with the why, a status paragraph (documentation read 2026-12-20, not run, no live Kick event), why there is no import string, the minimum version 1.0.5, six steps, a trigger table, the token note and the limits. A `source` row in the event table and a Kick line under Gift bombs.
- Decision 24, the "Kick through Streamer.bot" architecture section and the module row, handoff entries (status line, phase 7 paragraph, "Not verified yet" item 12, "From phase 7", the P1 line now YouTube memberships only), `COVERAGE.md` (17 decision rows), and two queue items.
- The phase gate at `3c44635`, with a Verified row in the handoff.

## Task Commits

| Task | Commit | What |
|------|--------|------|
| 1 | `19582c0` | the C# action, the README section, two tests, COVERAGE.md |
| 2 | `3c44635` | decision 24, architecture, handoff, the two queue items |
| 3 | `08d3c28` | the Verified row for the gate |

TDD evidence: `testKickActionSendsWhatTheIntakeReads` failed first with FileNotFoundError (no C# file) and `testReadmeKickRecipeNamesRealThings` with ValueError (no README section), then both passed.

## Gate results

All at commit `3c44635` (the only later commit changes one row of `docs/handoff.md`), from a clean tree.

| Check | Result |
|-------|--------|
| `pytest -q -p no:cacheprovider` | 609 passed, 2 skipped, 1 warning (httpx/starlette deprecation, pre-existing) |
| Compile check (Roslyn csc, `-langversion:7.3 -warnaserror`, .NET Framework 4 references, stand-in `CPH`, `EventType`, `JsonConvert`) | clean, exit 0, no CS output. Proves syntax and the HttpClient calls only |
| `smokeTest.ps1 -Build`, Windows PowerShell 5.1.26100.9818 | 62 ok, 0 FAIL, last line `smoke ok: plinkathon-v0.2.0-windows.zip, commit 3c44635` |
| `smokeTest.ps1`, PowerShell 7.6.10, same zip | 62 ok, 0 FAIL, last line `smoke ok: plinkathon-v0.2.0-windows.zip, commit 3c44635` |
| em dash check, horizontal rule check, home path check | all empty |
| `git status --short` after the last gate command | empty |

Dashboard look (headless Chromium, scratch data folder, free port, process tree stopped by id): at 1280 px wide, **Base time per Kick sub** sits in the third column after Prime multiplier, with the value 60, the duration line "1 min" and the description, nothing clipped. At 560 px it is one column in the same place, nothing clipped, no horizontal scroll, no page errors. A Kick sub posted with no tier came back with `baseMs` 60000, `tier` "1", `source` "kick". Screenshots (gitignored, looked at by the agent): `build/look/events-1280.png` and `build/look/events-560.png`.

## Known partial

Roadmap criterion 1 asks for an importable Streamer.bot action, with its variable names checked against a test trigger in a real Streamer.bot. It is partial in two ways, and the roadmap wording is unchanged:

1. **No import string.** An import string holds an integer type for each trigger. Streamer.bot documents no numbers for the four Kick triggers, and a guessed number could import onto the wrong trigger and never fire, with no error. Only an export from a working action proves the numbers. The deliverable is the C# file and exact steps.
2. **Names checked against documentation only.** Every variable name, menu label and trigger comes from documentation read on 2026-12-20. Streamer.bot 1.0.7 is on the test PC but was not run, and no Streamer.bot test trigger and no live Kick event was run.

Both are in `docs/handoff.md` (phase 7 paragraph, "Not verified yet" item 12, "From phase 7") and closed by the queue item "7: Build and test the Kick action in Streamer.bot".

## For UAT

Two items in `.planning/HUMAN-QUEUE.md`, each step runnable as written:

- "7: Build and test the Kick action in Streamer.bot" (build from the README, test each trigger, export the action).
- "7: Watch one real Kick gift" (which triggers fire together for a gift of 3 and a gift of 1).

## Deviations from Plan

None. The plan was executed as written.

## Assumptions

| Decision | Why | How to reverse |
|----------|-----|----------------|
| The README links the C# file instead of quoting it | One copy cannot drift from the other (plan, settled) | Paste the code into the README and add a test that the two are equal |
| README section ends at the next heading, and the section test cuts it with a regex for headings of level 1 to 3 | Simplest cut that keeps level 4 headings inside the section | Change the regex in `testReadmeKickRecipeNamesRealThings` |
| Scratch files (the stubs, screenshots, the look script, smoke output) sit under `build/`, which is gitignored | Plan run rules | Delete `build/kickCheck` and `build/look` |
| A mass gift count of 1 or less in the C# falls back to counting recipients, at least 1 | Research design (older Streamer.bot builds send no count) | Drop `CountRecipients` and send 1 |
| Lane and absorb rules from 07-01 stay as shipped | The plan did not reopen them | Return `unit["tier"]` in `batchKey`, drop the gate in `absorbEarlyRecipients` (07-01 summary) |

## Known Stubs

None.

## Threat Flags

None. No route, wire field or key in `queue.json` was added. T-07-06 to T-07-09 are mitigated as planned: the token constant is empty (tested), the body is built by `JsonConvert.SerializeObject`, the docs state what was not run, and any other trigger logs a warning and sends nothing.

## Deferred

- `plinkathon/events.py` is 323 lines, over the 300 line guideline (noted in 07-01, in the handoff backlog).
- `ruff` and `semgrep` are not installed, so no lint or SAST ran on the Python test change. The file has no tabs, CRs or em dashes.

## Not verified

- The action was never run in Streamer.bot: Find Refs, Save and Compile, the variable names, menu labels, `user` being the gifter, `isAnonymous` being an argument, and which triggers fire together.
- No live Kick event was run and no import string exists.
- The compile check used stand-in classes, so it proves syntax and the HttpClient calls only.
- The dashboard screenshots were judged by eye, not by a script.

## Self-Check: PASSED

- `examples/streamerbotKick.cs` and `COVERAGE.md` exist. Commits `19582c0`, `3c44635`, `08d3c28` are on the branch (3 commits from the recorded base `0e34d38`).
- `/usr/bin/grep -c "^### Kick, through Streamer.bot" README.md` prints 1, COVERAGE.md has 17 decision rows, `**24.` is in decisions.md once, `### From phase 7` once, the `## Kick through Streamer.bot` heading once, three `### 7: ` queue items, and `| Phase 7 Kick recipe` once.
- `git diff --name-only 0e34d38 -- tests` lists only `tests/test_kick.py`, and the ROADMAP phase 7 success criteria are unchanged.
