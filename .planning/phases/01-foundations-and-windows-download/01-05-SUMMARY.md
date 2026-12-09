---
phase: 01-foundations-and-windows-download
plan: 05
subsystem: infra
tags: [powershell, run-scripts, fresh-clone, docs, handoff, local-trust, data-folder, pyinstaller]

requires:
  - phase: 01-foundations-and-windows-download
    provides: "01-01 strict local trust, 01-02 schema-derived secrets and server-side export, 01-03 data folder rule and startup checks, 01-04 Windows zip and smoke test"
provides:
  - "packaging/checkRunScripts.ps1: one command proves run.ps1 and run.bat from a fresh clone in the shell that runs it, one result line per shell"
  - "README, SECURITY.md, architecture, customizing and decisions 13 to 16 describe the finished phase"
  - "docs/handoff.md separates what ran on this PC (with versions and commit) from what did not"
affects: [Phase 2 to 7 (each ends with the smoke test and this check), Phase 8 release workflow, README for REL-05]

actuals:
  tokens: 6570
  tasks: 3
  commits: 5

tech-stack:
  added: []
  patterns:
    - "A check script makes its own clone and scratch folders, stops only the process id it started (taskkill /T), and removes only folders it made under TEMP"

key-files:
  created:
    - packaging/checkRunScripts.ps1
  modified:
    - README.md
    - SECURITY.md
    - docs/architecture.md
    - docs/customizing.md
    - docs/decisions.md
    - docs/handoff.md
    - packaging/startHere.txt
    - .planning/phases/01-foundations-and-windows-download/01-04-SUMMARY.md

key-decisions:
  - "Docs describe the local trust rule by what it allows and asks for, and name the tunnel case it cannot see (threat T-01-04) instead of promising that a tunnel always needs the token"
  - "The second-copy check is documented as one port only; two copies on different ports sharing a data folder are called out as unprotected"

requirements-completed: [VER-05, FND-02, REL-04]

coverage:
  - id: D1
    description: "run.ps1 and run.bat start the app from a fresh clone with no .venv, started from another folder, in Windows PowerShell 5.1 and PowerShell 7; settings land in the clone's data folder and the start folder stays empty"
    requirement: VER-05
    verification:
      - kind: integration
        ref: "packaging/checkRunScripts.ps1 in powershell and pwsh at b8d68c9 (result lines below)"
        status: pass
    human_judgment: false
  - id: D2
    description: "The README, SECURITY.md, architecture and decisions describe the start ways, the data folder per way of starting, the strict trust rule with the tunnel gap, secrets by schema hint and PyInstaller as a build-time tool"
    requirement: FND-01
    verification:
      - kind: other
        ref: "plan task 2 grep command printed 'docs ok'; em dash, horizontal rule and release link searches clean"
        status: pass
    human_judgment: false
  - id: D3
    description: "The handoff holds only results seen in this phase, per shell with versions, and lists what was not checked"
    verification: []
    human_judgment: true
    rationale: "Whether the wording of the docs reads clearly to a streamer is the owner's call; the facts in them were checked against the code"
  - id: D4
    description: "Tests, dashboard export check, zip smoke test (both shells), Docker check and secret scan pass on the finished phase"
    verification:
      - kind: integration
        ref: "pytest 93 passed; tests/checkExport.py all ok; smokeTest.ps1 -Build 35 ok (5.1) and 35 ok (7) at eb92091; docker ok; gitleaks no leaks found"
        status: pass
    human_judgment: false

duration: 80min
completed: 2026-12-08
status: complete
plan_head_before: 1367dc7bd79e8f87d482adefae92b3e02e093d0c
plan_head_after: eb920919b804b8843a95367706d83a96a5190b6a
commits: 5
---

# Phase 1 Plan 05: Run scripts per shell, docs and the full phase check Summary

**A repeatable fresh clone check shows run.ps1 and run.bat start the app in Windows PowerShell 5.1 and PowerShell 7 with data in the clone, the docs now say how to start, where data lives and what "Trust this PC" does not cover, and every phase check passes on the same code.**

## Performance

- **Duration:** about 80 min (start time was not recorded; estimated from the end of plan 01-04 at 03:41Z)
- **Completed:** 2026-12-09T04:10Z (2026-12-08 23:10 US Eastern)
- **Tasks:** 3
- **Files modified:** 8 in the plan's list plus `packaging/startHere.txt` and one line in `01-04-SUMMARY.md` (see Deviations)

## Run script results

Each line is the last line of `packaging/checkRunScripts.ps1`, run at commit `b8d68c9`, from a fresh `git clone` of that commit with no `.venv`, started from a separate empty folder, with a scratch folder name that holds a space. The PC's effective execution policy was RemoteSigned in both shells (CurrentUser scope, plus LocalMachine in PowerShell 7), so the "default policy" here is what this PC has, not necessarily what a clean Windows 11 has.

```
Windows PowerShell 5.1.26100.9818: run.ps1 ok in 22 s, run.bat ok in 22 s, data in the clone, commit b8d68c9
PowerShell 7.6.10: run.ps1 ok in 21 s, run.bat ok in 21 s, data in the clone, commit b8d68c9
```

The first run of the script (commit `1367dc7`, before the script was committed) gave the same shape: 5.1 22 s and 20 s, 7 22 s and 23 s. After each run no `plinkathon-runcheck` folder was left in `TEMP`, no process from a clone was left, the repo has no `data` folder, and `%LOCALAPPDATA%\Plinkathon` does not exist.

## Full phase check

Run in this order on the committed tree. Commit `b8d68c9` for the first group, `eb92091` (the last code-or-docs commit before this file) for the zip smoke test.

| Check | Result |
| :-- | :-- |
| `.venv/Scripts/python.exe -m pytest -q` | 93 passed, 1 warning (`StarletteDeprecationWarning` about httpx, carried over) |
| `python tests/checkExport.py` | all lines `ok`, last two `ok   no page errors` and `ok   server stopped` |
| `powershell -NoProfile -File packaging/smokeTest.ps1 -Build` at `eb92091` | exit 0, 35 `ok`, `smoke ok: plinkathon-v0.2.0-windows.zip, commit eb92091` (also 35 `ok` at `b8d68c9`) |
| `pwsh -NoProfile -File packaging/smokeTest.ps1` at `eb92091` (zip from the 5.1 build) | exit 0, the same 35 `ok` lines, same `smoke ok` line (also at `b8d68c9`) |
| Docker check (WSL, port 18777) | `{"ok":true,"version":"0.2.0",...}`, `events without token: 401`, `docker ok`. Two early curl attempts got "connection reset" while the container started; the retry loop is part of the command. Image and container were removed (checked) |
| `gitleaks git --no-banner --redact .` | 39 commits scanned, `no leaks found` |
| Em dash search over tracked files outside LICENSE and fonts | one file: `.planning/STATE.md` (3 lines, written by the GSD tool). See Deviations |
| Search for user profile paths | first run matched one line in `01-04-SUMMARY.md` (a CI runner path from an upstream wheel); reworded; second run prints nothing |
| `run.sh`, `Dockerfile`, `docker-compose.yml` since the first code commit of the phase (`a07f043^`) | no diff. `run.bat`, `run.ps1`, `pyproject.toml`, `requirements.txt` also have no diff since `70cdadb` |

Smoke output at `eb92091` in Windows PowerShell 5.1 (the build log above the first `ok` only names the repo and tool versions; PowerShell 7 printed the same lines). The lines that mention `LOCALAPPDATA` are the variable name, not a path from this PC:

```
ok zip has one top folder
ok no backslash in zip entry names
ok no data, settings, .env, .venv or .git in the zip
ok LICENSE is in the top folder
ok SOURCE.txt is in the top folder
ok THIRD_PARTY_NOTICES.txt is in the top folder
ok START-HERE.txt is in the top folder
ok LICENSE equals the repo file
ok SOURCE.txt holds the tag URL
ok SOURCE.txt holds the commit
ok SOURCE.txt says modified exactly when the tree is
ok notices name all 22 packages of the lock file
ok notices name the runtime, native libraries and fonts
ok every dll in _internal is a library the notices name
ok exe starts and answers /api/health without Python on PATH
ok health says ok and version 0.2.0
ok /overlay holds the board
ok /static/overlay.js holds the tuning constants
ok /themes/neon.css is served
ok settings.json is in the scratch data folder
ok start folder empty and no data folder next to the exe
ok token asked behind a proxy header (200 plain, 401 with X-Forwarded-For)
ok second copy exits with code 1 within 20 seconds
ok second copy output names the port
ok second copy leaves the data folder as it was
ok second copy leaves the first copy running
ok LOCALAPPDATA default: settings.json is in Plinkathon under it
ok LOCALAPPDATA default: no data folder next to the exe or in the start folder
ok data next to the exe: settings.json is in that folder
ok data next to the exe: the LOCALAPPDATA file was not touched
ok PLINKATHON_DATA override: settings.json is in the named folder
ok PLINKATHON_DATA override: the data folder next to the exe was not touched
ok no plinkathon process started by this test is still running
ok scratch folders are removed
ok the real Plinkathon folder under LOCALAPPDATA is unchanged (absent before and after)
smoke ok: plinkathon-v0.2.0-windows.zip, commit eb92091
```

## Task Commits

1. **Task 1: check both run scripts from a fresh clone per shell** - `d8a0e67` (test)
2. **Task 2: docs** - `713469a` (docs: README, SECURITY.md, architecture, customizing, decisions 13 to 16) and `b8d68c9` (docs: `START-HERE.txt` names `PLINKATHON_DATA`)
3. **Task 3: full check and handoff** - `3a9b3c9` (docs: keep a CI runner path out of `01-04-SUMMARY.md`) and `eb92091` (docs: handoff)

**Plan metadata:** committed after this file (docs: complete plan).

## Files Created/Modified

- `packaging/checkRunScripts.ps1` - 219 lines; functions `startScript`, `waitForHealth`, `stopTree`, `checkScript` and helpers; no parameters; PowerShell 5.1 safe
- `README.md` - quick start row for the exe, source ZIP note, token wording, data folder table, strict trust rule and tunnel advice, export and theme endpoints, develop commands
- `SECURITY.md` - what counts as this PC, and the tunnel gap
- `docs/architecture.md` - modules `__main__.py`, `paths.py`, `redact.py`, `packaging/`; data folder order; "Local trust" section
- `docs/customizing.md` - header values wording, `secret` hint in the "A new setting" row
- `docs/decisions.md` - entries 13 to 16 added after 12; 1 to 12 unchanged (no removed lines in the diff)
- `docs/handoff.md` - status, verified rows, not verified yet, known limitations, release backlog
- `packaging/startHere.txt` - one sentence naming `PLINKATHON_DATA`

## Decisions Made

None beyond the plan; choices are in Assumptions.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] The plan's wording for the trust rule would have been wrong**
- **Found during:** Task 2, from the instruction correction and `plinkathon/security.py`
- **Issue:** The plan says a request through a tunnel or proxy always sends the token. The code skips the token for a tunnel that sends `localhost` as the host and adds no header (T-01-04, open by design).
- **Fix:** README, SECURITY.md, architecture and decision 14 say what the rule allows and asks for, name the gap, and advise turning off "Trust this PC" before using a tunnel or proxy. The wording matches the setting text in `config.py` (commit `4b831cc`). The README's "through a tunnel or proxy, send the token" is followed by "see Security for the one case a tunnel can hide".
- **Files modified:** README.md, SECURITY.md, docs/architecture.md, docs/decisions.md
- **Verification:** the plan's task 2 grep line prints `docs ok` (it checks for the word "tunnel", not the old claim)
- **Committed in:** `713469a`

**2. [Rule 2 - Missing] `START-HERE.txt` did not name `PLINKATHON_DATA`**
- **Found during:** Task 2 acceptance criterion ("the folder order is the same in ... `packaging/startHere.txt`")
- **Issue:** It named two of the three places, so the order was not stated.
- **Fix:** one sentence: "To use any other folder, set PLINKATHON_DATA to its path before you start. It wins over both." The file is outside the plan's `files_modified`. It ships in the zip, so the zip was rebuilt (`-Build`) afterwards.
- **Files modified:** packaging/startHere.txt
- **Committed in:** `b8d68c9`

**3. [Rule 1 - Bug] A phase check matched a line in `01-04-SUMMARY.md`**
- **Found during:** Task 3, the user profile path search (must print nothing)
- **Issue:** It matched `C:\Users\runneradmin...`, a path from an upstream wheel's CI runner, quoted in plan 01-04's summary. Not from this PC, but the check is a literal search.
- **Fix:** the sentence now says "cargo build paths of the upstream authors' CI runners". Meaning unchanged.
- **Files modified:** .planning/phases/01-foundations-and-windows-download/01-04-SUMMARY.md
- **Committed in:** `3a9b3c9`

**4. [Not fixed] The em dash search finds `.planning/STATE.md`**
- The three lines (the "Current focus", "Phase:" and "Last activity" lines, each with an em dash as separator) are written by the GSD state tool and rewritten on every update, so an edit by hand would not stay. It is a planning file, not product source or docs. Left as is and reported. No em dash exists in any other tracked file, including everything this plan wrote.

**Total deviations:** 3 auto-fixed, 1 reported
**Impact on plan:** none on scope.

## Assumptions (Tier 2)

- **Fresh clone means a local `git clone` of HEAD.** The script clones the repo it sits in with `--no-checkout`, then checks out the commit of `git rev-parse HEAD`. A change that is not committed is not tested; the printed commit says what was tested. To reverse: clone a remote URL instead.
- **Result line shows the shell by edition.** "Windows PowerShell" for Desktop, "PowerShell" for Core, then `$PSVersionTable.PSVersion`.
- **run.bat is started through `cmd.exe /c` with doubled quotes** around its path so a folder name with a space works. The scratch folder always has a space (`plinkathon runcheck xxxxxxxx\...\plinkathon clone`), which also proves the scripts quote their own paths.
- **Leftover check uses `Win32_Process.ExecutablePath`** below the clone folder, plus "the server no longer answers" for the base Python that the venv launcher starts. Anything found is killed by id and reported as a failure.
- **The failure path of the script was not run** (no run script failed). The code paths for a failed start, a missing `settings.json`, a non-empty start folder and a leftover process were read but not triggered.
- **README says `powershell -File packaging\build.ps1` makes the first zip "until then"** and names Python 3.13 and git, copied from the header of `build.ps1`.
- **Handoff test count** is 93, the number printed by the run in task 3.
- **The handoff does not mention the open import question** from the instruction (a hand-made file replacing token, signing secret, OBS host and password, "Trust this PC"). The public docs claim only what exports leave out. To reverse: add a line under Known limitations once the owner decides.

## Issues Encountered

- A `plinkathon.exe` at `E:\temp\plinkathon\plinkathon.exe` (started 23:03 Eastern, not by this plan) was running when I checked processes at the end. It is not from any scratch folder of mine, so I left it alone.
- `rtk`'s hook rewrites `grep`, so the plan's `grep -q "/api/settings/export"` line first printed nothing; with the real `/usr/bin/grep` it printed `docs ok`. Path conversion of the leading slash by `rtk proxy` caused a false negative in one test of mine. No change to the docs came from it.
- The PyInstaller log printed `WARNING: Hidden import "tzdata" not found!`. Nothing in the app imports `zoneinfo` or `tzdata` (searched), and the zip passes 35 checks. Not acted on.

## Known Stubs

None.

## Requirements

- **VER-05, marked complete.** `run.bat` and `run.ps1` start the app from a fresh clone in Windows PowerShell 5.1.26100.9818 and PowerShell 7.6.10, with the result lines above. Limit: this PC's execution policy is RemoteSigned. A stricter policy (Restricted) was not tried and is listed under "Not verified yet" in the handoff.
- **FND-02, marked complete.** `secretPaths` has no remaining reference outside `.planning`; `redact.py` reads the schema hints; `tests/test_secrets.py` (7 tests, including a secret field added by a probe model and the real settings) and `tests/checkExport.py` show exports and defaults without secrets. Met by plan 01-02; marked here because this plan also declared it.
- **REL-04, marked complete.** The zip carries `LICENSE` (equal to the repo file), `SOURCE.txt` with a tag URL, the full commit and a commit page, and `THIRD_PARTY_NOTICES.txt` naming all 22 packages, the runtime and its native libraries (smoke checks 4 to 14). Two limits: the commit link only resolves once the commit is pushed, and the owner has not yet read the notices (flagged in 01-04 for Phase 8).
- **FND-01 and FND-03 were already marked complete** by plans 01-01 and 01-03, and nothing in this plan contradicts them.
- **REL-02, not marked.** The text says a streamer can *download* a zip. Unzip and start without Python is checked here (smoke test), but no release exists, so there is nothing to download. It needs Phase 8, or the owner's word that the local zip is enough.

## Not verified

- A clean Windows 11 PC with Smart App Control or Defender on, a double-click in Explorer, opening the browser from the exe, a PC with the `py` launcher but no Python, and a PC whose execution policy blocks scripts. The handoff lists all of them.
- The failure paths of `checkRunScripts.ps1` (see Assumptions).
- `docker compose up` itself (only the equivalent `docker run`).
- `semgrep`, `bandit`, `trivy`: not installed in this project.
- Visual or tone judgment of the README text.

## Deferred

- `packaging/smokeTest.ps1` is 470 lines and `README.md` grew; the 300-line file guideline in the global rules is exceeded by the script (carried from 01-04). Splitting is not in this plan.
- `StarletteDeprecationWarning` about `httpx` from a dependency (carried).
- `run.ps1` does not check that making `.venv` worked (named in the handoff as a known limitation).
- The hidden import warning for `tzdata` in the PyInstaller log (see Issues).
- `.planning/STATE.md` carries em dashes from the GSD tool.
- Hard gate: the branch is 5 commits ahead of its remote branch and 29 ahead of `origin/main`. Nothing was pushed.

## Threat Flags

None new. T-01-21 mitigated (results hold versions, times and commits; gitleaks clean; profile path search clean). T-01-22 mitigated (the handoff's "Verified" holds only results seen in this phase, the README names the tunnel case). T-01-23 mitigated (`taskkill` on its own process id and tree, own scratch folders, own clone per script; no process or folder of another origin was touched). T-01-SC: no package was added; the run scripts install the existing `requirements.txt`.

## Self-Check: PASSED

- FOUND: packaging/checkRunScripts.ps1, README.md, SECURITY.md, docs/architecture.md, docs/customizing.md, docs/decisions.md, docs/handoff.md, packaging/startHere.txt
- FOUND commits: d8a0e67, 713469a, b8d68c9, 3a9b3c9, eb92091 (ancestors of HEAD)

*Phase: 01-foundations-and-windows-download*
*Completed: 2026-12-08*
