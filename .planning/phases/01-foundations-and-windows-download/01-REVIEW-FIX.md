---
phase: 01-foundations-and-windows-download
fixed_at: 2026-12-08T00:00:00Z
review_path: .planning/phases/01-foundations-and-windows-download/01-REVIEW.md
iteration: 1
findings_in_scope: 8
fixed: 8
skipped: 0
status: all_fixed
---

# Phase 1: Code Review Fix Report

**Fixed at:** 2026-12-08
**Source review:** .planning/phases/01-foundations-and-windows-download/01-REVIEW.md
**Iteration:** 1

**Summary:**
- Findings in scope: 8 (fix_scope all: 1 Warning, 7 Info, no necessity findings)
- Fixed: 8
- Skipped: 0

Edits and commits were made in the main checkout on the phase branch, not in a temporary worktree, because the caller said not to create worktrees (and a fresh worktree has no `.venv`).

## Fixed Issues

### WR-01: Two copies started at the same moment both pass the port check and run app startup

**Files modified:** `plinkathon/__main__.py`, `tests/test_paths.py`, `tests/test_trust.py`
**Commit:** a9b2695
**Status:** fixed: requires human verification (concurrency logic)
**Applied fix:** `portProblem` is replaced by `claimPort(host, port)`, which binds the port and returns `(socket, None)` or `(None, message)`. `serve()` keeps the socket, runs the folder check first, then the port claim, and only then imports the app. It runs `uvicorn.Server(uvicorn.Config(app, host, port, log_level="warning", proxy_headers=False)).run(sockets=[listener])`, and closes the listener in a `finally` so a crashed frozen copy does not hold the port while it waits for Enter. The friendly message is unchanged. On Windows `socket.create_server` sets no `SO_REUSEADDR`, so the held bind is exclusive.
Tests: `testTwoCopiesStartedTogetherRunStartupOnce` starts two processes at once with a wrapper that counts `Engine.start` calls in a marker file, and asserts one process exits 1, one keeps serving, and the marker holds exactly one line. It fails 3 of 3 runs against the old `__main__.py` and passes on the new one. `testMainHandsUvicornTheAppWithProxyHeadersOff` now patches `uvicorn.Server.run` and checks the app object, `proxy_headers is False`, and that the socket handed over holds the configured port. New `testClaimPortHoldsAFreePort` runs for `127.0.0.1`, `0.0.0.0` and `::1`. A real serve with `PLINKATHON_HOST` set to `::1` and to `0.0.0.0` both answered `/api/health` with 200 (checked by hand with a scratch data folder).
The test side of IN-03 (message assertion in `testSecondCopyStopsBeforeTouchingTheFirstCopysFiles`) is in this commit too.

### IN-01: Out-of-range `PLINKATHON_PORT` ends in a traceback instead of the friendly message

**Files modified:** `plinkathon/__main__.py`, `tests/test_paths.py`
**Commit:** a74702a
**Applied fix:** New `portFromEnvironment()` parses the value in `try/except ValueError` and requires 1 to 65535. On failure `serve()` prints `[plinkathon] PLINKATHON_PORT must be a number from 1 to 65535.` and exits 1 before touching the data folder. Test covers `70000`, `0`, `-1`, `abc` and an empty value, and that no data folder is created.

### IN-02: Importing a non-array `outputs.targets` silently empties every output in the draft

**Files modified:** `plinkathon/static/dashboard.js`, `tests/checkExport.py`
**Commit:** 3f366d1
**Applied fix:** `importSettings` now leaves `targets` out of the imported outputs section when it is not an array, so the draft keeps its current outputs, and shows an error toast: "The outputs list in that file isn't valid, so your current outputs were kept. Check the rest, then save." Real arrays go through `completeTargets` as before. `checkExport.py` gained a check that imports `{"outputs": {"targets": null}}` and confirms the toast and that the current output is still in the form.

### IN-03: The "second copy output names the port" check always passes

**Files modified:** `packaging/smokeTest.ps1` (pytest assertion changed in a9b2695)
**Commit:** 08d575c
**Applied fix:** The smoke check is now "second copy output says the port is in use" and looks for `Port $port is already in use`.

### IN-04: `checkExport.py` leaves the server running when it does not answer in 20 seconds

**Files modified:** `tests/checkExport.py`
**Commit:** 986cbf6
**Applied fix:** `startServer` calls `stopServer(process)` before raising on the timeout path.

### IN-05: `testRealServerJudgesEachRequest` cannot detect proxy headers being turned on

**Files modified:** `tests/test_trust.py`, `docs/handoff.md`
**Commit:** 267da44
**Applied fix:** Reworded the test comment and the handoff row. The real-process test checks that each request on a kept-open connection is judged on its own, and `testMainHandsUvicornTheAppWithProxyHeadersOff` is named as the guard for `proxy_headers=False`. No new probe added.

### IN-06: The build accepts any Python 3.13 patch, but the notices state exact native versions checked nowhere

**Files modified:** `packaging/build.ps1`
**Commit:** ab16f8c
**Applied fix:** New `checkNoticeVersions` runs right after the build venv is ready. It reads `platform.python_version()` and the OpenSSL version from the venv Python and stops with a message if `packaging/nativeNotices.txt` does not name `Python <version>` and `OpenSSL <version>` as whole version numbers. Checked in Windows PowerShell 5.1 and PowerShell 7 with the real notices (pass) and with a stale copy (throws the expected message). The full build also passed it.

### IN-07: README says the build needs "Python 3.13 and git" but it needs the `py` launcher

**Files modified:** `README.md`, `packaging/build.ps1` (header comment)
**Commit:** e99ff41
**Applied fix:** README now says it needs Python 3.13 with the py launcher, which the python.org installer adds, and git. The header comment of `build.ps1` says the same.

## Documentation

Commit d8cea1e refreshes `docs/handoff.md` (test count 101, which rows were re-run at `e99ff41` and which were not, export check coverage) and the `__main__.py` row of `docs/architecture.md`. These are not tied to one finding.

## Verification

All verification ran in the main checkout, so the numbers are reproducible from it. The smoke build wrote only `build/` and `dist/`.

* `pytest`: 101 passed (93 at the start of this run). Run with the project `.venv` Python.
* `python tests/checkExport.py` (system Python with Playwright): 11 ok lines, no FAIL, server stopped.
* `packaging\smokeTest.ps1 -Build` in Windows PowerShell 5.1: 35 ok lines, last line `smoke ok: plinkathon-v0.2.0-windows.zip, commit e99ff41`, exit 0.
* `packaging\smokeTest.ps1` in PowerShell 7 (`pwsh`): 35 ok lines, same last line, exit 0.
* No em dashes in changed source, scripts or docs.

## Not verified

* WR-01 concurrency: proven by a process-level test (3 of 3 failures on old code, passes on new), not by a long soak run. The possible settings token overwrite the review called "plausible, not reproduced" was not reproduced either way. The race it depends on no longer exists, since the losing copy never imports the app.
* IPv6 and `0.0.0.0` were checked with the Python install on this PC, not with the packaged exe.
* `packaging\checkRunScripts.ps1` and the Docker run were not re-run. Neither touches the changed code paths beyond `__main__.py`, which the smoke test exercises through the exe.
* The open items listed in the review as out of scope were not touched.

_Fixed: 2026-12-08_
_Fixer: Claude (gsd-code-fixer)_
_Iteration: 1_
