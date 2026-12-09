---
phase: 01-foundations-and-windows-download
plan: 03
subsystem: infra
tags: [data-folder, startup-checks, port-check, frozen-exe, paths, pytest]

requires:
  - phase: 01-foundations-and-windows-download
    provides: "plan 01-01: startServer fixture and the app-object start in main()"
provides:
  - "paths.py: isFrozen, resolveDataDir, dataDir, dataDirWithReason, folderProblem; the only module that reads sys.frozen"
  - "The data folder is decided when used, not at import; config.dataDir is gone"
  - "serve() prints the data folder and why, then checks folder and port before the app is imported or an Engine exists"
  - "main() in the exe: traceback, wait for Enter (terminal only), exit 1"
  - "tests/test_paths.py: 19 tests incl. two real-process tests"
affects: [01-04, 01-05, docs/handoff.md]

actuals:
  tokens: 2700
  tasks: 2
  commits: 2

tech-stack:
  added: []
  patterns:
    - "One pure rule (resolveDataDir) fed by a thin dataDir(); tests pass plain dicts and tmp folders"
    - "A start that can't work prints one [plinkathon] message with a next step and exits 1; it never picks another folder"

key-files:
  created:
    - plinkathon/paths.py
    - tests/test_paths.py
  modified:
    - plinkathon/config.py
    - plinkathon/engine.py
    - plinkathon/__main__.py

key-decisions:
  - "Port is probed before the app is imported, so a second copy never creates an Engine"
  - "A relative PLINKATHON_DATA is joined to the working directory passed to the rule (pure, testable), not to the process cwd read inside it"

patterns-established:
  - "Tests that call main() with a faked isFrozen must set PLINKATHON_DATA to a tmp folder, or the frozen branch would reach the real LOCALAPPDATA"

requirements-completed: [FND-01, REL-02]

coverage:
  - id: D1
    description: "Resolution order: PLINKATHON_DATA (also when frozen with data beside the exe, empty counts as unset, relative becomes absolute), data beside the exe, LOCALAPPDATA, beside the exe when LOCALAPPDATA is missing, working directory for the Python install"
    requirement: FND-01
    verification:
      - kind: unit
        ref: "tests/test_paths.py#testEnvironmentValueWinsEvenWhenFrozenWithDataBesideTheExe, testEmptyEnvironmentValueCountsAsUnset, testRelativeEnvironmentValueBecomesAbsolute, testFrozen*, testPythonInstallUsesTheWorkingDirectoryWhateverLocalAppDataSays"
        status: pass
    human_judgment: false
  - id: D2
    description: "Engine().root and SettingsStore().path follow PLINKATHON_DATA set after import"
    requirement: FND-01
    verification:
      - kind: unit
        ref: "tests/test_paths.py#testDefaultFolderFollowsTheEnvironmentAfterImport"
        status: pass
    human_judgment: false
  - id: D3
    description: "A real process started in an empty folder with no PLINKATHON_DATA writes settings.json, queue.json and results.jsonl under data there and creates nothing else in that folder"
    requirement: FND-01
    verification:
      - kind: integration
        ref: "tests/test_paths.py#testRealProcessKeepsEveryFileInOneDataFolder"
        status: pass
    human_judgment: false
  - id: D4
    description: "Unwritable folder and busy port give a message with the folder or port and the setting to change, and no fallback folder"
    requirement: REL-02
    verification:
      - kind: unit
        ref: "tests/test_paths.py#testFolderProblem*, testPortProblem*"
        status: pass
    human_judgment: false
  - id: D5
    description: "A second copy on the same port and data folder exits 1 naming the port, leaves settings.json and a hand-written queue.json byte for byte, and the first copy still answers /api/health"
    requirement: REL-02
    verification:
      - kind: integration
        ref: "tests/test_paths.py#testSecondCopyStopsBeforeTouchingTheFirstCopysFiles"
        status: pass
    human_judgment: false
  - id: D6
    description: "Frozen failure waits for Enter once on a terminal, never when not frozen or stdin is not a terminal; a crash prints its traceback first"
    requirement: REL-02
    verification:
      - kind: unit
        ref: "tests/test_paths.py#testFrozenStartWaitsForEnterOnceAfterAFailure, testOtherStartsExitWithoutWaiting, testFrozenCrashPrintsTheTracebackThenWaits"
        status: pass
    human_judgment: false
  - id: D7
    description: "A killed copy started again reads the same data folder"
    requirement: REL-02
    verification: []
    human_judgment: false
    rationale: "Not given a test of its own: it follows from D1 and D3 (the folder is a pure function of the environment) and from atomic writes in 0.2.0. Plan 01-04 repeats the interruption check on the exe."

duration: 11min
completed: 2026-12-08
status: complete
plan_head_before: 4b831cccb98721687fcb9005458a9091377cefe3
plan_head_after: 911bf26345edbd8c866f89cdf49731324b987050
commits: 2
---

# Phase 1 Plan 03: One data folder and honest startup checks Summary

**The data folder is chosen at start by one tested rule in `paths.py` (PLINKATHON_DATA, then next to the exe, then LOCALAPPDATA, else `./data`), and a taken port or unwritable folder now stops the start with a message before any Engine exists, so a second copy can no longer rewrite the first copy's `queue.json`.**

## Performance

- **Duration:** 11 min
- **Started:** 2026-12-09T02:58Z (2026-12-08 21:58 US Eastern)
- **Completed:** 2026-12-09T03:09Z (2026-12-08 22:09 US Eastern)
- **Tasks:** 2 (task 1 is the tracer)
- **Files modified:** 5 (plus two new)

## Accomplishments

- `config.dataDir` (import time) is gone. `SettingsStore` and `Engine` ask `paths.dataDir()` when they need it, so the environment can change after import.
- Startup prints `data folder: X (from <reason>)` right after the dashboard line.
- `serve()` checks `folderProblem` then `portProblem` before importing the app. Message names the folder or port and the setting to change. Exit code 1.
- In the exe, `main()` prints the traceback for a crash, waits for Enter once (only when stdin is a terminal), then exits 1. Ctrl+C is untouched (`KeyboardInterrupt` is not caught).

## Task Commits

1. **Task 1 (tracer): one data folder rule** - `ecc4404` (feat)
2. **Task 2: folder and port checks, pause on failure** - `911bf26` (feat)

**Plan metadata:** committed after this file (docs: complete plan).

## Proof the tests fail on the old behaviour

- **Second copy.** With `or portProblem(host, port)` removed from `serve()` (the old startup order: uvicorn starts the app first), `testSecondCopyStopsBeforeTouchingTheFirstCopysFiles` failed: `queue.json` went from `b'[ ]'` to `b'[]'` (the second copy's shutdown rewrote it) and, before the assertions were reordered, the exit code was 3 instead of 1. The line was restored (`grep -c "or portProblem" plinkathon/__main__.py` is 1). The assertions on the files and `/api/health` run before the exit code ones so a failure shows the data damage first.
- **Task 1 tests.** The test file was written first; it failed at collection (`plinkathon.paths` did not exist) before `paths.py` was added. The real-process test is a characterization of behaviour that already held for `./data` in 0.2.0; it guards the move, it did not fail on the old code.
- Tracer gate: auto mode is off and `<verify>` is automated only, so `tests/test_paths.py` was re-run after the change (full suite 84 passed) before task 2 started.

## Files Created/Modified

- `plinkathon/paths.py` - new: the folder rule, `folderProblem`, and the only `sys.frozen` read
- `plinkathon/__main__.py` - `portProblem`, `serve`, `pauseBeforeClosing`, wrapped `main`; docstring describes the order
- `plinkathon/config.py` - module `dataDir` removed; `SettingsStore` calls `paths.dataDir()`
- `plinkathon/engine.py` - same for `Engine`
- `tests/test_paths.py` - new, 19 test cases

## Decisions Made

None beyond the plan; choices are logged as assumptions.

## Deviations from Plan

None - plan executed exactly as written.

Small notes that are not deviations: the real-process test asserts the three files are present in `data` and that the working directory holds only `data`, not that `data` holds only three files, because the engine already creates a `themes` folder there (pre-existing). The plan's `git grep` for `sys.frozen` does not see untracked files, so the check was run with `grep -rln` after the first commit: only `plinkathon/paths.py`.

## Assumptions (Tier 2)

- **Port check before startup.** `portProblem` binds and closes a socket on the configured host before the app is imported. To reverse: delete the `or portProblem(host, port)` call in `serve()`. Known limit: a port freed between the check and uvicorn's bind is not caught (old behaviour then applies). An unresolvable `PLINKATHON_HOST` is reported as a port problem; uvicorn would have said something similar.
- **Pause in the exe.** `pauseBeforeClosing` uses `input()` only when `sys.stdin.isatty()`, only when `paths.isFrozen()` and only after a failure. To reverse: delete the `pauseBeforeClosing()` call in `main()`. A plain `SystemExit(3)` from uvicorn in the exe now becomes exit code 1.
- **LOCALAPPDATA missing.** A frozen exe with no LOCALAPPDATA uses `data` next to the exe (reason says so), as in the research sketch. To reverse: change the last line of `resolveDataDir` to raise or return a problem message.
- **Relative PLINKATHON_DATA** resolves against the working directory given to the rule, `~` is expanded. To reverse: drop `.expanduser()` or join with `Path.cwd()`.
- **App imported after the checks.** `from .app import app` moved below the folder and port checks so a failed start does not pay for the import and cannot trigger any import-time work. To reverse: move the line back to the top of `serve()`.
- **Test import.** `tests/test_paths.py` uses `from conftest import freePort, repoRoot`, the same way `tests/test_trust.py` does.

## Issues Encountered

- A hand-run check of the failure messages was badly sequenced: it started two scratch servers on the default port 8777 with a scratch data folder before I stopped them. Both used a data folder under the scratchpad, nothing real was touched, and no plinkathon process remains (checked with a process listing). The failing-folder and busy-port messages were then checked once more by hand and by tests.

## Known Stubs

None.

## Threat Flags

None new. T-01-12 mitigated (second copy test with two real processes) and T-01-13 mitigated (`folderProblem` never falls back; test with a path below a file). T-01-14 and T-01-15 accepted as planned. T-01-SC: no package added.

## Deferred

- `docs/handoff.md` status and README wording on the data folder are not refreshed here (plan 01-05 owns the README; handoff at the end of the phase).
- Windows check that the exe with a data folder next to it, and with LOCALAPPDATA pointed at a scratch folder, takes the right branch is for plan 01-04 (there is no exe yet).
- Carried over: `StarletteDeprecationWarning` about `httpx` from a dependency.

## Verification run

- `.venv/Scripts/python.exe -m pytest -q`: 93 passed in about 10 s (baseline 74, plus 19 new)
- `grep -rln "sys.frozen" plinkathon`: only `plinkathon/paths.py`
- `from plinkathon.config import dataDir`: ImportError
- `tests/test_trust.py` main() test passes unchanged
- No em dash in `plinkathon` or `tests`; `run.ps1`, `run.bat`, `run.sh`, `Dockerfile`, `docker-compose.yml` unchanged; no `data` folder in the repo
- By hand: unwritable folder prints the message and exits 1
- Not run: the frozen exe itself (plan 01-04), a second copy on the exe, `semgrep`, `bandit`, `ruff` (not installed in the project venv), the pause on a real console window (tested with a fake terminal only)

## Next Phase Readiness

- Plan 01-04 can rely on `paths.isFrozen()` and the folder order; its spec only has to ship `static` and `themes`.
- Plan 01-05 checks the run scripts from another folder against the working-directory rule.

## Self-Check: PASSED

- FOUND: plinkathon/paths.py, tests/test_paths.py, plinkathon/__main__.py, plinkathon/config.py, plinkathon/engine.py
- FOUND commits: ecc4404, 911bf26 (ancestors of HEAD)

*Phase: 01-foundations-and-windows-download*
*Completed: 2026-12-08*
