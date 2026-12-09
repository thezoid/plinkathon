---
phase: 01-foundations-and-windows-download
reviewed: 2026-12-08T00:00:00Z
depth: standard
files_reviewed: 29
files_reviewed_list:
  - README.md
  - SECURITY.md
  - docs/architecture.md
  - docs/customizing.md
  - docs/decisions.md
  - docs/handoff.md
  - packaging/build.ps1
  - packaging/checkRunScripts.ps1
  - packaging/entry.py
  - packaging/nativeNotices.txt
  - packaging/plinkathon.spec
  - packaging/requirements.lock
  - packaging/smokeTest.ps1
  - packaging/startHere.txt
  - plinkathon/__main__.py
  - plinkathon/app.py
  - plinkathon/config.py
  - plinkathon/engine.py
  - plinkathon/paths.py
  - plinkathon/redact.py
  - plinkathon/security.py
  - plinkathon/static/dashboard.html
  - plinkathon/static/dashboard.js
  - tests/checkExport.py
  - tests/conftest.py
  - tests/test_api.py
  - tests/test_paths.py
  - tests/test_secrets.py
  - tests/test_trust.py
findings:
  critical: 0
  warning: 1
  info: 7
  total: 8
status: issues_found
---

# Phase 1: Code Review Report

**Reviewed:** 2026-12-08
**Depth:** standard
**Files Reviewed:** 29
**Status:** issues_found

## Summary

This report merges the three reviewer passes and three skeptic passes over the diff `5702e43..HEAD` (planning files excluded). Duplicates are merged. I checked each kept finding against the current source once, as noted per item. I agree with every kept verdict and severity. No finding was downgraded or upgraded, and I found nothing that rises to Critical.

There is one Warning (a start-up race between two copies) and seven Info items. Most of the Info items are tests or docs that claim more than they check, plus two small input-handling gaps.

Coverage notes:

* Angles with no result: none. All angles returned results.
* Refuted findings: none were passed in, so none are listed.
* Unverified findings: none were passed in. Within the kept set, one sub-claim is marked plausible below (WR-01, token mismatch).
* Necessity assessment was not performed for this report, so there is no `necessity:` count and no necessity findings.
* Performance was out of scope.

## Warnings

### WR-01: Two copies started at the same moment both pass the port check and run app startup

**File:** `plinkathon/__main__.py:24-28` (probe), `plinkathon/__main__.py:44` (call site)
**Status:** confirmed (race itself); plausible, not reproduced (settings overwrite)
**Issue:** `portProblem` binds a probe socket and closes it straight away, so nothing holds the port between the check and `uvicorn.run`. Two copies launched together (for example a double double-click) can both pass the check. The loser then imports the app and runs `lifespan` (`engine.start`, then `engine.stop`) before its bind fails. That makes the docstring claim ("a second copy never loads or rewrites the first copy's queue") false for a simultaneous start. I read the code path and it agrees with the reviewer's trace, and the skeptic re-ran the race on a fresh folder: 3 of 3 trials had one copy get past the port check, run startup and shutdown, and exit with a bind failure.

The worse consequence is plausible but not reproduced. When `settings.json` does not exist, `SettingsStore.load` writes a fresh `Settings()` with a new random `apiToken`. If both processes see no file and the loser's atomic write lands last, the running copy would hold a token that no longer matches disk. One reviewer saw this once; the skeptic's 3 trials did not. It needs a fresh data folder and tight timing.
**Fix:** Hold the port from the check until serving. Bind once in `serve()` with `socket.create_server`, then run `uvicorn.Server(uvicorn.Config(app, ...)).run(sockets=[sock])` instead of closing the probe, so the loser exits before the app is imported. A lock file in the data folder is the alternative. Add one test that starts two processes at once and asserts that exactly one ran startup, or that the live token equals the one on disk.

## Info

### IN-01: Out-of-range `PLINKATHON_PORT` ends in a traceback instead of the friendly message

**File:** `plinkathon/__main__.py:28` (and the `int(...)` parse at line 39)
**Status:** confirmed
**Issue:** `portProblem` catches only `OSError`. A port such as 70000 or -1 makes `socket.create_server` raise `OverflowError`, which escapes, so `main()` prints a traceback. A non-numeric value fails earlier in `int()`, and that part predates this phase (the same `int(os.environ.get(...))` call is present at `5702e43`). The exit code is 1 either way, and it needs a hand-set environment variable.
**Fix:** In `serve()`, parse the port in `try/except ValueError` and require `1 <= port <= 65535`. On failure print `[plinkathon] PLINKATHON_PORT must be a number from 1 to 65535` and `raise SystemExit(1)`. Widening `portProblem` to catch `OverflowError` alone would fix only the range case and would show "already in use", which is the wrong wording there.

### IN-02: Importing a non-array `outputs.targets` silently empties every output in the draft

**File:** `plinkathon/static/dashboard.js:834-836`
**Status:** confirmed (small regression against `5702e43`)
**Issue:** When `targets` is a key of `data.outputs` (including when its value is `null`), a non-array value becomes `[]`, `completeTargets([])` returns `[]`, and `ui.draft.outputs.targets` is replaced with an empty list. The toast says "Imported N section(s). Check them, then save." An empty list passes server validation, so a Save then deletes every configured output. In the old code the bad value was merged as-is, which broke rendering or failed validation on save, so it was never a silent empty list. It needs a hand-edited or corrupt file, and nothing changes until the user saves.
**Fix:** If `"targets" in data.outputs` and it is not an array, show an error toast ("That file's outputs list isn't valid, so outputs were not imported") and either drop the outputs section or `delete data.outputs.targets` so the draft keeps its current targets. Run `completeTargets` for real arrays only.

### IN-03: The "second copy output names the port" check always passes

**File:** `packaging/smokeTest.ps1:342`, `tests/test_paths.py:145`
**Status:** confirmed
**Issue:** `serve()` prints the dashboard banner containing the port (`__main__.py:41`) before `folderProblem` or `portProblem` run. So `readLogs("second").Contains("$port")` and `assert str(port) in second.stdout` pass whatever the reason for exit 1.
**Fix:** Assert on the message itself: `"Port {port} is already in use" in second.stdout` in the test, and `.Contains("Port $port is already in use")` in the smoke script.

### IN-04: `checkExport.py` leaves the server running when it does not answer in 20 seconds

**File:** `tests/checkExport.py:72`
**Status:** confirmed
**Issue:** `startServer` raises `SystemExit` on timeout without terminating the child process. `main()` only reaches `stopServer` after `startServer` returns. The orphan keeps the port, and on Windows its working directory inside the temporary folder makes cleanup raise `PermissionError`, hiding the real message. Manual check script, slow first start only.
**Fix:** Call `stopServer(process)` before `raise SystemExit(...)` on the timeout path.

### IN-05: `testRealServerJudgesEachRequest` cannot detect proxy headers being turned on, though its comment and handoff say it does

**File:** `tests/test_trust.py:27`, `docs/handoff.md:22`
**Status:** confirmed
**Issue:** `security.isLocal` returns False whenever any `x-forwarded-*` header is present, and uvicorn's proxy middleware rewrites `request.client` but leaves the header. The forwarded-for probe therefore gives 401 with `proxy_headers` on or off. Over loopback there is no practical probe that depends on `request.client` alone. Only `testMainHandsUvicornTheAppWithProxyHeadersOff` guards the setting. This is an overstated claim, not a functional bug.
**Fix:** Reword the test comment and `docs/handoff.md` line 22: the real-process test checks that each request on a kept-open connection is judged on its own, and the other test guards `proxy_headers=False`. Do not add a new probe.

### IN-06: The build accepts any Python 3.13 patch, but the notices state exact native versions checked nowhere

**File:** `packaging/build.ps1:47-55`, `packaging/nativeNotices.txt:4,10,14`
**Status:** confirmed
**Issue:** `build.ps1` runs `py -3.13 -m venv` and the stamp hashes only `requirements.lock`. The notices hard-code "Python 3.13.13" and "OpenSSL 3.0.19". A patch update would ship notices with stale versions and nothing would fail. The build machine matches today, so the current zip is correct.
**Fix:** After the venv is ready, compare `platform.python_version()` and `ssl.OPENSSL_VERSION` from the venv Python with the versions written in `nativeNotices.txt`, and stop on a mismatch.

### IN-07: README says the build needs "Python 3.13 and git" but it needs the `py` launcher

**File:** `README.md:31`
**Status:** confirmed
**Issue:** `build.ps1` calls `py -3.13` with no fallback. A Python from the Microsoft Store or from uv has no `py.exe`, so the build stops at "py is not recognized".
**Fix:** Change the sentence to "it needs Python 3.13 with the py launcher (the python.org installer) and git".

_Reviewed: 2026-12-08_
_Depth: standard_
