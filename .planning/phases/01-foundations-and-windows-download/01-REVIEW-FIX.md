---
phase: 01-foundations-and-windows-download
fixed_at: 2026-12-08T00:00:00Z
review_path: .planning/phases/01-foundations-and-windows-download/01-REVIEW.md
iteration: 2
findings_in_scope: 3
fixed: 3
skipped: 0
status: all_fixed
---

# Phase 1: Code Review Fix Report

**Fixed at:** 2026-12-08
**Source review:** .planning/phases/01-foundations-and-windows-download/01-REVIEW.md
**Iteration:** 2

**Summary:**
- Findings in scope: 3 (fix_scope all: 2 Warning, 1 Info, no necessity findings)
- Fixed: 3
- Skipped: 0

Iteration 1 fixed 8 findings (1 Warning, 7 Info); the review confirmed all 8 in iteration 2. The two regressions and the residual gap below came from those fixes.

Edits and commits were made in the main checkout on the phase branch, not in a temporary worktree, because the caller said not to create worktrees (and a fresh worktree has no `.venv`).

## Fixed Issues

### WR-01: Ctrl+C ended in a traceback and exit 130, and uvicorn's start-up failure exit was no longer applied

**Files modified:** `plinkathon/__main__.py`, `tests/test_paths.py`, `tests/test_trust.py`
**Commit:** 223e945
**Status:** fixed: requires human verification (exit-code logic)
**Applied fix:** `serve()` now keeps the `uvicorn.Server` object, runs it inside `try/except KeyboardInterrupt: pass` (uvicorn re-raises the Ctrl+C it already shut down for, and `uvicorn.run` swallowed it), and raises `SystemExit(3)` (`STARTUP_FAILURE`, uvicorn's own code) when `server.started` is false afterwards. That makes a failed start non-zero on any uvicorn version allowed by `requirements.txt`, not only the versions that call `sys.exit` inside `Server.startup`. The listener still closes in the `finally`. The frozen pause path is unchanged: it triggers for `SystemExit` with a non-zero code and for exceptions, so a Ctrl+C (which now returns normally) never waits for Enter, while a failed start waits once and then exits 1 (the frozen exit code was already 1 after the pause).
Tests, all in `tests/test_paths.py`:
* `testCtrlCAfterStartReturnsQuietlyWithoutWaiting` (not frozen and frozen): `Server.run` patched to set `started` and raise `KeyboardInterrupt`; `main()` returns, no Enter wait, port free afterwards.
* `testStartThatNeverFinishedExitsWithUvicornsFailureCode`: `started` stays false; exit code 3, no wait, port free.
* `testFrozenStartThatNeverFinishedWaitsForEnterOnce`: frozen, failed start waits once and exits 1.
* `testRealCtrlCAfterStartEndsWithExitZeroAndNoTraceback`: a real process whose wrapper raises SIGINT inside the child once `/api/health` answers (same signal path as Ctrl+C, without a console event that could reach the test runner, so it is reliable on Windows and POSIX). Asserts exit 0, no traceback, and a free port. Run against the old code it let `KeyboardInterrupt` escape (the test run aborted with `KeyboardInterrupt`).
`testMainHandsUvicornTheAppWithProxyHeadersOff` in `tests/test_trust.py` patched `Server.run` with a fake that never set `started`, which now correctly reads as a failed start, so the fake sets `started = True`.

### WR-02: `PLINKATHON_HOST=::` was no longer dual-stack on Linux

**Files modified:** `plinkathon/__main__.py`, `tests/test_paths.py`
**Commit:** 09bead8
**Applied fix:** `claimPort` passes `dualstack_ipv6=(host == "::" and socket.has_dualstack_ipv6())` to `socket.create_server`. Behaviour for `127.0.0.1`, `0.0.0.0` and `::1` is unchanged.
Tests: `testOnlyTheWildcardIPv6HostAsksForDualStack` (the option is requested for `::` only, for all four hosts), `testWildcardIPv6HostStillTakesIPv4Clients` (real socket: `IPV6_V6ONLY` is 0 and an IPv4 connect to the held port succeeds; skipped where there is no dual-stack IPv6), and `::` added to `testClaimPortHoldsAFreePort`. The real-socket test and the option test fail on the old code and pass on the new one (checked on Windows, where the default is V6ONLY 1).

### IN-01: Importing an outputs list with no usable entries still emptied the current outputs

**Files modified:** `plinkathon/static/dashboard.js`, `tests/checkExport.py`
**Commit:** 437890e
**Applied fix:** `importSettings` now takes the keep-current-outputs path (outputs left out of the import, error toast "The outputs list in that file isn't valid, so your current outputs were kept...") when `targets` is not an array, or is a non-empty array whose cleaned result is empty. An empty array still imports as an intentional empty list, so an export from a setup with no outputs round-trips. `tests/checkExport.py` now runs the bad-list check for both `null` and `[1, "x", null]`, each asserting the toast and that the current output is still in the form. The new case fails on the old script (toast never appears, 10 s timeout) and passes now.
Not done: the reviewer's wider suggestion to warn when only some entries of a valid list were dropped. The caller's guidance limited this fix to the no-object case.

## Documentation

`docs/handoff.md` (test count 112, which rows were re-run at `437890e`, new coverage lines) and the `__main__.py` row of `docs/architecture.md` were refreshed in a separate docs commit.

## Verification

All verification ran in the main checkout, so the numbers are reproducible from it. The smoke build wrote only `build/` and `dist/`.

* `pytest` (project `.venv` Python): 112 passed (101 at the start of this run).
* `python tests/checkExport.py` (system Python with Playwright): all ok lines including the 4 bad-list lines, `no page errors`, `server stopped`, no FAIL.
* `packaging\smokeTest.ps1 -Build` in Windows PowerShell 5.1: 35 ok lines, exit 0, last line `smoke ok: plinkathon-v0.2.0-windows.zip, commit 437890e`.
* `packaging\smokeTest.ps1` in PowerShell 7 (`pwsh`): 35 ok lines, exit 0, same last line.
* No em dashes in the changed files.

## Not verified

* The Ctrl+C real-process test raises SIGINT inside the child; a physical Ctrl+C in a console window, and in the packaged exe's console, was not pressed. The exe path runs the same `serve()` code, and the smoke test covers the exe's start and the busy-port exit.
* WR-02 was checked on Windows only. Linux and Docker with `PLINKATHON_HOST=::` were not run; the Linux default (`bindv6only` 0) is why the fix matters there.
* A uvicorn version that does not call `sys.exit` on a lifespan failure was not installed; the `started` check was exercised with a patched `Server.run`.
* `packaging\checkRunScripts.ps1` and the Docker run were not re-run.

_Fixed: 2026-12-08_
_Fixer: gsd-code-fixer_
_Iteration: 2_

## Iteration 3

The iteration 3 review found no Critical or Warning issues and five Info items. The fix loop was at its cap of three, so the orchestrator fixed them directly:

| Finding | Commit | Fix |
|---|---|---|
| IN-01 | 02b45f9 | `STARTUP_FAILURE` renamed `startupFailureCode` |
| IN-02 | 02b45f9 | Dual-stack for `::` only off Windows, matching the OS default uvicorn's own bind kept; the two tests follow the same condition |
| IN-03 | 5a6b2db | Import warns when some outputs were skipped, and array entries are no longer taken as outputs; new browser check |
| IN-04 | 02b45f9 | `KeyboardInterrupt` caught once in `main()`, so Ctrl+C during the app import closes quietly |
| IN-05 | 02b45f9 | The fake Ctrl+C test turns a leak into a normal failure |

Checked at 5a6b2db: 111 pytest tests pass and 1 skips on Windows (the real dual-stack socket test), `tests/checkExport.py` passes every check, `packaging/smokeTest.ps1 -Build` passes 35 checks in Windows PowerShell 5.1 and PowerShell 7, and `packaging/checkRunScripts.ps1` passes in both shells. Docker and Linux were last run at 20e2b81, before these changes.

