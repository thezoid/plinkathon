---
phase: 01-foundations-and-windows-download
reviewed: 2026-12-09T00:00:00Z
depth: standard
iteration: 3
files_reviewed: 7
files_reviewed_list:
  - docs/architecture.md
  - docs/handoff.md
  - plinkathon/__main__.py
  - plinkathon/static/dashboard.js
  - tests/checkExport.py
  - tests/test_paths.py
  - tests/test_trust.py
findings:
  critical: 0
  warning: 0
  info: 5
  total: 5
status: issues_found
---

# Phase 1: Code Review Report (iteration 3, final)

**Reviewed:** 2026-12-09
**Depth:** standard
**Files Reviewed:** 7
**Status:** issues_found (Info only)

## Summary

This pass re-reviews `35a0bb6..20e2b81` (planning files excluded). All three iteration 2 findings are fixed, and I found no Critical or Warning problem in the round 2 changes. Five Info items remain, none of which changes behaviour on the normal paths: a camelCase rule deviation, a Windows side effect of the dual-stack fix, a partial gap in the import fix, a narrow Ctrl+C window before uvicorn starts, and a test that aborts the whole pytest run when it regresses.

History:

* Iteration 1 (diff `7f8b6b1..`): 8 findings (two copies on one port, bad `PLINKATHON_PORT`, non-array `outputs.targets`, weak port assertion, orphan server in `checkExport.py`, overstated proxy test, stale notice versions, README py launcher). All fixed.
* Iteration 2 (diff `7f8b6b1..35a0bb6`): WR-01 Ctrl+C traceback and failed-start exit code, WR-02 `::` not dual-stack, IN-01 import of a targets array with no objects. All three fixed, confirmed below.

What I ran (scratch folders under the session scratchpad, free ports, nothing written in the repo, the owner's copy and OBS untouched):

* Full suite with the project `.venv` (uvicorn 0.56.0, FastAPI 0.165.2), run from a scratch working directory: 112 passed, matching `docs/handoff.md`.
* Mutation check on a scratch copy of HEAD, running `test_paths.py` and `test_trust.py`:
  * Old `__main__.py` from `35a0bb6`: the dual-stack tests, the failed-start exit code tests and the real Ctrl+C test all fail.
  * `except KeyboardInterrupt` removed: the fake Ctrl+C test aborts the whole pytest session (see IN-05) and the real Ctrl+C test fails (child exit `0xC000013A`).
  * `dualStack` forced to False: `testOnlyTheWildcardIPv6HostAsksForDualStack[::-True]` and `testWildcardIPv6HostStillTakesIPv4Clients` fail.
  * `if not server.started` disabled: both never-finished-start tests fail.
* `python tests/checkExport.py` (Playwright, scratch data folder, free port, server stopped by the script): all 13 checks ok, including both new bad-outputs cases and `server stopped`.
* Read the installed uvicorn `Server.startup`, `capture_signals` and `uvicorn.run` to check the new code against them.

Coverage notes:

* Out of scope, unchanged: performance. No necessity assessment (no `necessity:` count).
* Not run: the packaged exe, Docker and Linux. The exe was not rebuilt, so the frozen pause is covered only by the monkeypatched `isFrozen` tests, not by a real exe.
* Known limitations in `docs/handoff.md` (for example two copies on different ports sharing one data folder) remain out of scope.
* Outside the diff, noticed only: the repo root has an untracked `venv/` folder that `.gitignore` does not list (it lists `.venv/`). I did not create it. Worth a `git status` look before any `git add .` on this public repo.

## Iteration 2 findings: status

| ID | Status | Evidence |
| :-- | :-- | :-- |
| WR-01 Ctrl+C traceback, failed-start exit code | Fixed | `server.run` is wrapped in `except KeyboardInterrupt`, and `if not server.started` raises `SystemExit(3)`. The new real-process test (SIGINT raised in the child once `/api/health` answers) exits 0 with no traceback and a free port, and fails (exit `0xC000013A`) when the `except` is removed. The two never-finished-start tests (plain exit 3 with no pause, frozen exit 1 with one pause) fail when the check is removed. The comment about `uvicorn.run` matches uvicorn's `main.py`. An early Ctrl+C during uvicorn's own start-up still ends with `started` True, because `startup` is not interrupted by uvicorn's handler, so it does not turn into a false exit 3 |
| WR-02 `::` not dual-stack | Fixed, with a side effect on Windows (IN-02) | `claimPort` passes `dualstack_ipv6=True` only for `::` when `socket.has_dualstack_ipv6()`. `testWildcardIPv6HostStillTakesIPv4Clients` checks `IPV6_V6ONLY == 0` and a real IPv4 connect. It fails when the argument is removed |
| IN-01 import with no objects | Fixed for the all-bad case, partial case left (IN-03) | `[1, "x", null]` now keeps the current outputs and toasts "current outputs were kept". An empty list `[]` still replaces them, which is reasonable. `checkExport.py` now runs both bad cases and passes |

## Info

### IN-01: `STARTUP_FAILURE` breaks the camelCase naming rule

**File:** `plinkathon/__main__.py:22` (used at line 79)
**Issue:** `CLAUDE.md` says names are camelCase everywhere, including Python variables. This is the only UPPER_CASE module constant in `plinkathon/` and `tests/` (checked with a grep), so there is no existing pattern to point to. It also duplicates uvicorn's own constant, which is why it exists: importing `uvicorn.config.STARTUP_FAILURE` would be shorter, but its location is not guaranteed across the `uvicorn>=0.30` range in `requirements.txt`, so keeping a local value is defensible.
**Fix:** Rename to `startupFailureCode` (and the use at line 79). Keep the comment.

### IN-02: the dual-stack fix also changes `PLINKATHON_HOST=::` on Windows, where it was IPv6 only

**File:** `plinkathon/__main__.py:31-32`, `tests/test_paths.py:153`
**Issue:** The iteration 2 note said Windows was unaffected. With this fix it is affected the other way: on this PC a plain `AF_INET6` socket defaults to `IPV6_V6ONLY` 1 (checked), uvicorn's own bind leaves that default, so before phase 1 `::` on Windows accepted IPv6 clients only. `claimPort` now sets it to 0 on every platform that supports it, so `::` on Windows also accepts IPv4 clients, and `testWildcardIPv6HostStillTakesIPv4Clients` asserts that. The comment and the handoff describe the goal as keeping what uvicorn did on Linux, which is not the same thing. The exposure change is small (an explicit `::` setting, the token still gates the API, and `::` is not in the README), so this stays Info, but it is a silent widening of who can connect.
**Fix:** Either accept it and say so in the comment (`:: now takes IPv4 clients on every platform`) and in `docs/handoff.md`, or match the old defaults by asking for dual-stack only off Windows (`dualStack = host == "::" and sys.platform != "win32" and socket.has_dualstack_ipv6()`) and make the two tests follow the same condition.

### IN-03: importing a list with some bad entries still drops them without a warning

**File:** `plinkathon/static/dashboard.js:816-823` (`completeTargets`), `plinkathon/static/dashboard.js:836-840`
**Issue:** The round 2 fix keeps the current outputs only when the file's list has entries and none is usable. A list such as `[{"name": "A", "url": "http://x"}, 5]` still imports one output and drops the `5` with the plain "Check them, then save." toast, which is the second half of iteration 2 IN-01 (the suggested length comparison was not applied). `completeTargets` also accepts an array entry as an object (`typeof [] === "object"`), turning `[[]]` into one all-defaults output. Nothing is saved until the user presses Save, and the server validates, so the risk is low.
**Fix:** After `completeTargets`, when `completed.length !== listed.length`, show the error toast ("Some outputs in that file weren't valid and were skipped") and add `!Array.isArray(t)` to the filter. Add one `checkExport.py` case with a mixed list.

### IN-04: Ctrl+C before uvicorn starts still ends in a traceback

**File:** `plinkathon/__main__.py:66-79`
**Issue:** `KeyboardInterrupt` is caught only around `server.run`. A Ctrl+C during `from .app import app` (the heaviest import, about a second) or before `run` installs its handlers escapes `serve()` and `main()` (which catch only `SystemExit` and `Exception`), prints a traceback and exits 130; the `finally` still closes the port. In the exe the window then closes with the traceback gone. The same happened before round 2, so this is not a regression, but the fix covered only the later window.
**Fix:** Catch it once in `main()` instead of around `server.run`: `except KeyboardInterrupt: return` next to the other handlers. Then the inner `try` can go, and `server.started` is still checked after `run` returns.

### IN-05: a regression in the fake Ctrl+C test aborts the whole pytest session

**File:** `tests/test_paths.py:304-309` (`fakeServerRun`), `tests/test_paths.py:319-325`
**Issue:** With `except KeyboardInterrupt` removed, the fake `run` raises `KeyboardInterrupt` into the test, and pytest treats that as a user interrupt: the session stops with "!!! KeyboardInterrupt !!!", reports 33 passed and no failure for it, and every later test is skipped. The regression is caught (non-zero exit, and the real-process test fails on its own), but the report is misleading and hides the rest of the run.
**Fix:** In `testCtrlCAfterStartReturnsQuietlyWithoutWaiting`, wrap the call so a leak becomes a normal failure:
```python
try:
    main()
except KeyboardInterrupt:
    pytest.fail("Ctrl+C after start must end main() quietly")
```

_Reviewed: 2026-12-09_
_Reviewer: gsd-code-reviewer_
_Depth: standard_
