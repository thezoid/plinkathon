---
phase: 06-native-twitch-intake
plan: 07
subsystem: twitch-docs-and-gate
tags: [twitch, docs, guide, decisions, handoff, phase-gate, uat]

requires:
  - phase: 06-01
    provides: tokens.json, TwitchSettings, the status vocabulary
  - phase: 06-02
    provides: SubMemory, CrossSourceLedger, the two window constants
  - phase: 06-03
    provides: the three routes and the device login
  - phase: 06-04
    provides: refresh, validate, the gap
  - phase: 06-05
    provides: the Twitch card, the guide link in twitchcard.js
  - phase: 06-06
    provides: the secret sweep and the exe token file check
provides:
  - docs/guide/twitch.md, the page the dashboard's not-set-up state links to
  - README section "Twitch, without a bot" and the tokens.json line under Your data
  - decisions 21, 22 and 23 in docs/decisions.md
  - docs/architecture.md rows, the twitch status word, the tokens.json data file and a Twitch intake section
  - docs/handoff.md phase 6 status, a Verified row, Not verified item 11 and the From phase 6 backlog
  - the phase gate at one commit (4fdc82a) and the owner's UAT list
affects: [phase 07.1 guide index, phase 8 public repo and release]

actuals:
  tokens: 6700
  tasks: 3
  commits: 3

plan_head_before: 3bd5cef782f229e29296488341f9ff1fc49985f6
plan_head_after: 7dd6111262551c7ef6948b571ccbb6f56d204944

tech-stack:
  added: []
  patterns:
    - "A doc never claims a live check: every live item is under Not verified yet and on the UAT list"
    - "The gate runs once at one clean commit, and docs-only commits after it are named as such"

key-files:
  created:
    - docs/guide/twitch.md
  modified:
    - README.md
    - docs/decisions.md
    - docs/architecture.md
    - docs/handoff.md

key-decisions:
  - "Decisions 21 and 22 (owner decided 2026-12-09) and decision 23 (provisional) are recorded in docs/decisions.md"
  - "The guide says it was written from Twitch's documentation and has not been checked against the live console"
  - "The handoff Verified row names commit 4fdc82a, the commit the gate ran on; the one commit after it only adds that row"

requirements-completed: [TWI-01, TWI-02, TWI-03, TWI-04, TWI-05, TWI-06]

coverage:
  - id: D1
    description: "A streamer can follow docs/guide/twitch.md from no Twitch app to a connected card, and the dashboard's guide link names a file that exists"
    requirement: TWI-01
    verification:
      - kind: other
        ref: "test -f docs/guide/twitch.md and grep -c docs/guide/twitch.md plinkathon/static/twitchcard.js README.md (1 and 1)"
        status: pass
    human_judgment: true
    rationale: "Whether the steps match the live Twitch console is not checked: the labels come from Twitch's documentation (research A1). Owner UAT item 1"
  - id: D2
    description: "README, decisions and architecture state the counting rules, the token file decision and the bring your own app decision with their known limits"
    requirement: TWI-03
    verification:
      - kind: other
        ref: "grep acceptance checks for tasks 1 and 2 (all pass)"
        status: pass
    human_judgment: false
  - id: D3
    description: "The phase gate passes at one commit: full pytest, every standalone browser check script, the frozen exe smoke test in PowerShell 5.1 and 7, and the em dash, horizontal rule and home path greps"
    requirement: TWI-06
    verification:
      - kind: other
        ref: "pytest 574 passed 2 skipped; 13 browser scripts, 0 failures; smokeTest.ps1 62 ok in 5.1 and in 7; three greps empty"
        status: pass
    human_judgment: false
  - id: D4
    description: "Live Twitch behavior (login, 4 hour refresh, real gift payload, wss in the exe, console labels) is listed as not verified and handed to the owner"
    requirement: TWI-05
    verification:
      - kind: human
        ref: "For UAT, items 1 to 7 below"
        status: pending
    human_judgment: true
    rationale: "Needs the owner's own Twitch app and channel; nothing in this phase may contact real Twitch"

duration: 85min
completed: 2026-12-20
status: complete
---

# Phase 6 Plan 07: Twitch guide, decisions and the phase gate Summary

**A streamer now has a step by step page from "register your own Public Twitch app" to a Connected card, the README, decisions 21 to 23, the architecture and the handoff say what phase 6 built and what is still unproven, and pytest, 13 browser scripts and the frozen exe smoke test in PowerShell 5.1 and 7 all pass at commit `4fdc82a`, every one of them against fakes and stubs.**

## Performance

- **Duration:** about 85 min (most of it the build, the browser scripts and the two smoke runs)
- **Tasks:** 3 (one tracer, two auto)
- **Files:** 5 changed (1 new), 146 insertions and 3 deletions in 3 commits
- **Suite:** 574 passed, 2 skipped (unchanged: no source file changed)

## Accomplishments

- `docs/guide/twitch.md` (new): what you need (channel owner account, two-factor authentication, about five minutes), registering the app (redirect `http://localhost:3000`, client type Public, copy the Client ID), connecting from the Twitch tab, the "only approve a code Plinkathon showed you" warning, what the one scope `channel:read:subscriptions` can see and where `tokens.json` lives, a table of the card states with what to do, and a last section with the date and a request to report a label that differs.
- README: a `### Twitch, without a bot` section after Streamer.bot (Prime arrives as tier 1, no event for a silent renewal, a returning subscriber counts once, a bot and Twitch count once inside a minute with the two exceptions, the two switches act inside 10 minutes only, the login stays on this PC) and `tokens.json` in Your data.
- Decisions: 21 (tokens in `tokens.json`, why the old backlog line was not followed, how to reverse), 22 (each streamer brings their own Twitch app), 23 (three counting layers, the two window constants, the known limits).
- Architecture: nine module rows (the plan listed nine, plus `twitchtokens.py` which exists), the `twitch` word in the `/ws` status row, a `tokens.json` data file row and a Twitch intake section with a flow, the refresh and gap rules, the routes and what never crosses to the page.
- Handoff: status line, a phase 6 paragraph, a Verified row, Not verified item 11 (seven live checks), the old P1 Twitch bullet removed and a "From phase 6" backlog list.

## Task Commits

1. Task 1 (tracer): `04889a0` docs: Twitch setup guide and README section
2. Task 2: `4fdc82a` docs: decisions 21 to 23, Twitch architecture and handoff
3. Task 3: `7dd6111` docs: record the phase 6 gate in the handoff (adds the Verified row only)

Tracer feedback gate: the tracer's `<verify>` (the guide exists, the link count in `twitchcard.js` and README, no em dash) re-ran and passed before Task 2, so expansion proceeded.

## Gate results (at commit 4fdc82a, clean tree, docs only after it)

| Check | Result |
| :-- | :-- |
| `.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider` | 574 passed, 2 skipped, 1 warning (the Starlette `httpx` deprecation notice), 67 s |
| `checkTwitchCard.py --shots` (also runs the four helper modules) | 74 ok, 0 FAIL, "all checks passed" |
| Other browser scripts, each with `--shots` where it takes one | checkExport 15, checkGhosts 16, checkIdle 5, checkMoments 34, checkMomentsDashboard 27, checkPresets 30, checkResend 25, checkSlotEffects 22, checkSlotTable 11, checkSounds 22, checkSoundsDashboard 15, checkZoom 38; no `CHECK FAILED` line, no FAIL line |
| `packaging\smokeTest.ps1 -Build`, Windows PowerShell 5.1.26100.9818 (PyInstaller 6.22.3) | 62 ok, 0 FAIL, `smoke ok: plinkathon-v0.2.0-windows.zip, commit 4fdc82a` |
| `pwsh -NoProfile -File packaging\smokeTest.ps1`, PowerShell 7.6.10, same zip | 62 ok, 0 FAIL, the same last line |
| Em dash grep over the whole repo except `LICENSE` and `plinkathon/static/fonts` | no output |
| Horizontal rule grep over README and docs | no output |
| Home path grep over README, docs, plinkathon, tests and packaging | no output |
| `git status --short` after the last commit | empty |

All of it ran against the fake Twitch token endpoint and fake EventSub server, stubbed browser routes and a frozen exe that never contacted Twitch. The real `%LOCALAPPDATA%\Plinkathon` folder stayed absent before and after, and the owner's copy in `E:\temp\plinkathon` and its port 8777 were not touched (the smoke test and the browser scripts use scratch folders and free ports).

## Deviations from Plan

**1. [Rule 3 - Blocking] A fresh worktree has no `.venv`, and the browser scripts need one at the repo root**
- **Found during:** Task 3, first run of the browser loop (all 13 scripts exited at once with "No .venv found")
- **Issue:** `tests/checkHarness.py` starts the server with `<repo>/.venv/Scripts/python.exe`. This session runs in a Claude Code worktree, which gets no gitignored `.venv` (there is no `.worktreeinclude`).
- **Fix:** a directory junction `.venv` pointing at the shared virtual environment of the main checkout, created for the gate and removed with `rmdir` afterwards (the venv itself was not touched). The harness sets `PYTHONPATH` to the worktree, so the scripts ran this branch's code, not the main checkout's editable install. pytest ran with the same interpreter from the worktree root and also resolved `plinkathon` inside the worktree. No package was installed or changed. The first loop output was discarded and the whole loop rerun from the top.
- **Files modified:** none committed
- **Commit:** none

**2. [Rule 2 - Honesty] Two guide claims softened before commit**
- **Found during:** Task 1 review against the research
- **Issue:** a draft said Twitch requires a unique app name, that the approval page lists one permission, and that a non-owner login leaves the card on Connected. The research sources do not say these.
- **Fix:** the name step says any name works, the approval step says Twitch shows what Plinkathon asks for, and the wrong account bullet says the card may show Needs login or Connected with no subs, naming the cause as a guess ("you may have approved ... as an account that is not the channel owner").
- **Commit:** `04889a0`

**3. [Plan wording] The commit trailer.** The harness reminder asked for a co-author line, but the plan's run rules and Zoid's global CLAUDE.md say no AI attribution lines. The first commit carried one by mistake; I amended it (the commit was local and unpushed) before anything else was committed. The three commits have none.

**4. [Plan wording] `twitchtokens.py` row added.** The plan names nine module rows; the source also has `plinkathon/twitchtokens.py` (the `TokenUpkeep` mixin from plan 06-04), so it has a row too.

**Total deviations:** 4 (1 blocking environment fix, 1 honesty edit, 2 wording). **Impact:** none on the code or the gate result.

## Assumptions (Tier 2)

| Decision | Why | How to reverse |
| :-- | :-- | :-- |
| The guide's decisions were dated 2026-12-09 for 21 and 22 (the owner's decision date) and 2026-12-10 for 23 (the day it was built) | Decision entries record when the choice was made, not when it was written down | Edit the date in `docs/decisions.md` |
| The handoff Verified row names `4fdc82a`, not the later docs-only commit | The checks ran at `4fdc82a`; the next commit only adds that row, and a commit cannot name itself | Rerun the smoke test at the final commit if a strict reading is wanted |
| The guide gives no named console category | Research A1 does not name one, and the page must not state labels no source supports | Name a category after the owner's UAT item 1 |
| The README says "10 minutes" and "a minute" as numbers | The plan asks for the minutes from `sameUserWindowSeconds`; the README is prose, so it cannot read the constant | Change the two numbers when `sameUserWindowSeconds` or `crossSourceWindowSeconds` changes (the dashboard descriptions follow the constant on their own) |
| The 12 Twitch screenshots were copied to `%TEMP%\plinkathonGate\checkTwitchCard` | A stable place outside the repo for the owner's look, as the plan's gate loop names | Regenerate with the command in UAT item 6 |
| `dist\` and `build\` (the zip and the PyInstaller venv) were left in the worktree | Both are gitignored and the owner may want the zip for UAT item 5 | Delete the two folders |

## For UAT

Every item below is something no script can judge. Run them in this order. Use a scratch data folder and another port so your own copy on 8777 and its `E:\temp\plinkathon` folder stay as they are:
`$env:PLINKATHON_DATA="$env:TEMP\pkTwitch"; $env:PLINKATHON_PORT="8788"; python -m plinkathon` from the repo root (the dashboard is then at `http://127.0.0.1:8788/dashboard`).

1. Register a test app by following `docs/guide/twitch.md`, step by step, in the Twitch developer console. Write down every console label or button that does not match the page (the page was written from documentation only, research A1). Report them or edit the guide.
2. In the dashboard, open the Twitch tab, paste the Client ID, press Save, press Connect Twitch, open the approval page from the card, sign in as the channel owner and approve the code the card showed. Look for: the card reading Connected and the top bar pill reading Twitch connected, with no code left on screen.
3. Leave that connection running past 4 hours (research A6, the January 2025 report that a refresh answered 400). Record whether the card is still Connected without a new login. If it went to Needs login at about 4 hours, the refresh bug still exists and plan 06-04's design falls back to a new login every 4 hours.
4. Have a real sub, a resub (shared in chat) and a gift of at least 2 happen on the test channel, with a second account. Compare the balls on the board and the results list with the README rules (Prime counts as tier 1, a returning subscriber counts once, a gift of N is one gift of size N). If a count differs, note the type, tier and total you saw. Raw payload capture is not built into the app, so saving a payload as a fixture needs a tool of your own (replace names and ids before committing); say so if you want a debug capture added.
5. The same with the frozen exe (research A10, that it checks Twitch's certificates): the zip is `dist\plinkathon-v0.2.0-windows.zip` in this worktree. Unzip it into an empty scratch folder, then run `$env:PLINKATHON_DATA="$env:TEMP\pkTwitchExe"; $env:PLINKATHON_PORT="8789"; .\plinkathon.exe` from that folder, and repeat steps 2 and 4. A certificate error shows as Can't reach Twitch on the card.
6. Look at the 12 screenshots in `%TEMP%\plinkathonGate\checkTwitchCard` (`twitchNotSet`, `twitchOff`, `twitchCode`, `twitchConnectedGap`, `twitchNeedsLogin`, `twitchDisconnectDialog`, each at `1280` and `560`). Judge spacing, copy tone and that nothing is clipped. To regenerate: `python tests/checkTwitchCard.py --shots <folder>` (needs the repo's `.venv`).
7. Press Disconnect Twitch (confirm the dialog) and check the file is gone: `Test-Path "$env:PLINKATHON_DATA\tokens.json"` must print `False`. Then check Connections in your Twitch settings no longer lists the app.

## Provisional, owner to confirm

Each line is a choice no source answered. The default taken is the one in the code now, and the last column is the one place to change it.

| # | Choice and default taken | Change it at |
| :-- | :-- | :-- |
| 1 | The same-viewer window is 10 minutes | `sameUserWindowSeconds` in `plinkathon/config.py` (the switch descriptions follow it) |
| 2 | A bot's report of the same sub counts once inside 60 seconds | `crossSourceWindowSeconds` in `plinkathon/config.py` |
| 3 | Two extra ball switches, both off: tier upgrade, and gifted or Prime turning paid (one switch, Twitch cannot tell them apart) | `TwitchSettings` in `plinkathon/config.py` |
| 4 | The Twitch controls are a tab after Subs and gifts | `sectionOrder` in `plinkathon/static/dashboard.js` |
| 5 | A Twitch pill in the top bar, and "Twitch off" when no Client ID is set | `twitchPillTexts` in `plinkathon/static/twitchcopy.js`, the pill span in `dashboard.html` |
| 6 | Cancel login reuses the disconnect route | `plinkathon/twitchapi.py` (add a route that calls `stopLogin()` only) |
| 7 | A page reload during approval does not show the code again (Connecting with Cancel login) | `TwitchSource.statusView` in `plinkathon/twitch.py` |
| 8 | The gap note can be hidden for this page load only | `twitchcard.js` (the hide handler) |
| 9 | The error copy says "keeps trying by itself" | `twitchCopy.body.error` in `twitchcopy.js` |
| 10 | The two notes (Prime as tier 1, no event for a silent renewal) name Streamer.bot | `twitchCopy.notes` in `twitchcopy.js` |
| 11 | Disconnect asks for confirmation only while connected | `twitchcard.js` (the disconnect handler) |
| 12 | Two toasts not in the UI-SPEC: "Couldn't cancel the Twitch login..." and "Couldn't check Twitch..." | `twitchCopy.toast.cancelFailed` and `checkFailed` in `twitchcopy.js` |
| 13 | The guide link is `sourceUrl + /blob/main/docs/guide/twitch.md`, drawn only for an https source | `twitchGuideLink` in `twitchcard.js` |
| 14 | A first Client ID paste with no login gives `off`, not `needsLogin` | `TwitchSource.cycle` and `clientIdChanged` in `plinkathon/twitch.py` |
| 15 | A corrupt or foreign `tokens.json` is deleted, not backed up | `TokenStore.discard` in `plinkathon/tokens.py` |
| 16 | Matching a bot and Twitch is by lowercased display name only | `CrossSourceLedger.sideOf` and `TwitchMapper` (pass the login as an alias) |
| 17 | A resub message never adds a second ball inside the window, and its chat text is dropped when the subscribe half came first | `SubMemory.decide` in `plinkathon/twitchmap.py` |
| 18 | `bombBudget` is for non-Twitch sources only, and native gifts are never suppressed by it | `recordBombBudget` and `eatenByBomb` in `plinkathon/events.py` |
| 19 | A new Connect replaces a waiting login only after the new code was obtained | `TwitchSource.startLogin` in `plinkathon/twitch.py` |
| 20 | Disconnect deletes the file and sets `off` before the best effort revoke | `TwitchSource.disconnect` in `plinkathon/twitch.py` |
| 21 | An unknown poll answer ends the login (only `authorization_pending` and `slow_down` continue) | `pollState` in `plinkathon/twitchauth.py` |
| 22 | Validate being unreachable right after approval rejects the login, so Connect must be pressed again | `keepLogin` in `plinkathon/twitchauth.py` |
| 23 | `version_removed` is an error with the tokens kept, not a dead login | `deadLogin` in `plinkathon/twitch.py` |
| 24 | Every fresh connect after a lost live socket records a gap, with no minimum length | `markConnected` in `plinkathon/twitch.py` |
| 25 | A validate that cannot reach Twitch does not block a connect | `checkedTokens` in `plinkathon/twitchtokens.py` |
| 26 | A second subscribe 401 right after a good refresh ends the login | `endLogin` rules in `plinkathon/twitch.py` |
| 27 | Retry waits 0.5 to 1 s first, then doubles to 60 s, with jitter | `backoffDelay` in `plinkathon/eventsub.py` |
| 28 | A refresh that lands after a Disconnect is dropped, never saved | `TokenUpkeep.rotate` in `plinkathon/twitchtokens.py` |
| 29 | If saving refreshed tokens fails, the new tokens are still used in memory | `TokenUpkeep.rotate` in `plinkathon/twitchtokens.py` |
| 30 | The token file is fsynced, the settings file is not | `TokenStore.save` in `plinkathon/tokens.py` |
| 31 | The README, the guide and the dashboard describe Prime as tier 1 until `channel.chat.notification` is built | `docs/guide/twitch.md`, `twitchCopy.notes` |
| 32 | Fixtures are documentation shapes, not captured payloads | `tests/fixtures/README.md`, replace after UAT item 4 |

Questions answerable in one word (recommendation first):

1. Keep the 10 minute and 60 second windows? **keep** or **change**.
2. Keep both extra ball switches off by default? **keep** or **change**.
3. Keep Twitch as its own tab after Subs and gifts? **keep** or **move**.
4. Keep the Twitch pill in the top bar? **keep** or **drop**.
5. Match a bot and Twitch by display name only for now (add a login alias if a double count shows up)? **name** or **alias**.
6. Are the two extra toast wordings fine? **fine** or **edit**.
7. Should the app get a debug capture of raw Twitch payloads for fixtures? **no** or **yes**.
8. Keep the gap note with no minimum length? **keep** or **minimum**.

## Deferred

- Raw payload capture for fixtures is not built (UAT item 4 needs a tool of the owner's). Backlog candidate, not recorded in the handoff because the owner has not asked for it.
- `semgrep` is not installed on this PC, so no SAST ran on the phase 6 changes (docs only in this plan). gitleaks ran in plan 06-05. This plan changed no dependency, so no audit.
- Carried to the handoff "From phase 6" list: `channel.chat.notification`, display name matching, anonymous gifts with a bot, the `.statusDot` base rule and the overlay box inline style, linking the page from the phase 07.1 guide index, `twitchcard.js` at 294 lines, the files past 300 lines.

## Known Stubs

None. The dashboard link to the guide resolves only after this branch is merged and the repo is public (phase 8): that is stated in the handoff, not a stub.

## Threat Flags

None. Docs only. T-06-23 is mitigated by the guide's "Only approve a code Plinkathon showed you" paragraph and the code match step, T-06-24 by the home path grep (empty), T-06-25 by the honesty rule (the Verified row says "against fakes and stubs", Not verified item 11 and the UAT list hold every live check). No package was added.

## Not verified

- A live login, the 4 hour refresh, subscriptions surviving a token expiry, a real gift payload, `wss://` certificate checks in the frozen exe, and the console labels in the guide. All on the UAT list above.
- The guide link in the dashboard: it needs the branch merged to `main` of the public repo.
- Windows Smart App Control and Defender behavior on the new zip (unchanged from earlier phases; not part of this plan).

## Self-Check: PASSED

- FOUND: `docs/guide/twitch.md`, `README.md`, `docs/decisions.md`, `docs/architecture.md`, `docs/handoff.md`.
- FOUND commits `04889a0`, `4fdc82a`, `7dd6111` on the branch (measured with `git rev-list --count` from the ledger base: 3).
- Plan acceptance greps for tasks 1 to 3 all pass: guide title, `http://localhost:3000`, scope, README section and `tokens.json`, decisions 21 to 23, `twitch` count 20 in the architecture doc, the old handoff phrase gone, `### From phase 6`, `Phase 6` and `checkTwitchCard.py` in the handoff, no em dash, no horizontal rule, no home path, clean tree.
