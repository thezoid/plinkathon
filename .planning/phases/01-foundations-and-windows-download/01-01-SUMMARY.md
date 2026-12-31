---
phase: 01-foundations-and-windows-download
plan: 01
subsystem: api
tags: [fastapi, uvicorn, local-trust, host-header, dns-rebinding, origin-null, pytest]

requires:
  - phase: none
    provides: first plan of the first phase
provides:
  - "Strict isLocal: loopback peer, Host of 127.0.0.1, localhost or [::1], no forwarded or proxy header, no Origin null"
  - "main() passes the app object to uvicorn with proxy header handling off"
  - "tests/conftest.py fixtures localClient and startServer, plus repoRoot and freePort helpers"
  - "tests/test_trust.py regression tests for both directions of the rule, in process and through a real server"
affects: [01-02, 01-03, 01-04, 01-05, README trust wording]

actuals:
  tokens: 3100
  tasks: 2
  commits: 3

tech-stack:
  added: []
  patterns:
    - "Trust is a pure function of one request, with no state shared between requests"
    - "Tests that need a real process use the startServer fixture on a scratch data folder and a free port"

key-files:
  created:
    - tests/test_trust.py
  modified:
    - plinkathon/security.py
    - plinkathon/__main__.py
    - plinkathon/static/dashboard.html
    - tests/conftest.py

key-decisions:
  - "Header list for the proxy rule is a Tier 2 choice; x-forwarded-* is matched by prefix so new variants are covered"
  - "Host is matched whole with a case-insensitive regex and fullmatch, never parsed with urlparse"
  - "Only token-free trust was tightened; a valid token still works from any Host, header or Origin null"

patterns-established:
  - "startServer(dataDir, cwd=None, port=None, **env) returns (process, port) and terminates what it started"
  - "localClient is the in-process stand-in for the streamer's own PC; never request it with client in the same test"

requirements-completed: [FND-03]

coverage:
  - id: D1
    description: "A plain local request (Host 127.0.0.1, localhost or [::1]) still works without a token, including a JSON POST and a same-origin dashboard write"
    requirement: FND-03
    verification:
      - kind: unit
        ref: "tests/test_trust.py#testPlainLocalHostFormsNeedNoToken, testNormalLocalWritesNeedNoToken"
        status: pass
    human_judgment: false
  - id: D2
    description: "Another Host, any forwarded or proxy header, or Origin null needs the token without it and works with it"
    requirement: FND-03
    verification:
      - kind: unit
        ref: "tests/test_trust.py#testOneChangedThingNeedsTheToken (12 cases)"
        status: pass
    human_judgment: false
  - id: D3
    description: "Each request is judged on its own on one kept-open connection to a real server with FORWARDED_ALLOW_IPS=*"
    requirement: FND-03
    verification:
      - kind: integration
        ref: "tests/test_trust.py#testRealServerJudgesEachRequest"
        status: pass
    human_judgment: false
  - id: D4
    description: "main() hands uvicorn the app object with proxy_headers False"
    requirement: FND-03
    verification:
      - kind: unit
        ref: "tests/test_trust.py#testMainHandsUvicornTheAppWithProxyHeadersOff"
        status: pass
    human_judgment: false
  - id: D5
    description: "The token dialog explains when the token is skipped and works for the exe data folder"
    verification: []
    human_judgment: true
    rationale: "Copy wording is judged by taste; the text is exactly the string the plan specified, and a grep confirms it is present"

duration: 7min
completed: 2026-12-08
status: complete
plan_head_before: 5702e434dcccdb8ce64059d10837dbc1bd5195d7
plan_head_after: d2364a85d9bbf9c8d18d1f4a39b367a8cea062cd
commits: 3
---

# Phase 1 Plan 01: Strict local trust Summary

**"Trust this PC" now needs a loopback peer, a Host of 127.0.0.1, localhost or [::1], no proxy headers and no Origin null, and the server ignores X-Forwarded-For entirely, proven by a failing-first test through a real uvicorn process.**

## Performance

- **Duration:** 7 min
- **Started:** 2026-12-09T02:33:36Z (2026-12-08 21:33 US Eastern)
- **Completed:** 2026-12-09T02:41Z
- **Tasks:** 2 (task 1 is the tracer, task 2 the coverage)
- **Files modified:** 5

## Accomplishments

- `isLocal` is a pure function of one request: nothing carries over between requests on a kept-open connection.
- A DNS rebinding Host, a tunnel header, and a sandboxed page's `Origin: null` write no longer pass without the token. The token still works from anywhere.
- `main()` passes the app object (what the frozen exe in 01-04 needs) and sets `proxy_headers=False`, so `FORWARDED_ALLOW_IPS` has no effect.
- The dashboard token prompt is true for a tunnel, a PC name, another machine and the exe.

## Task Commits

1. **Task 1 RED: real server must judge each request** - `a07f043` (test)
2. **Task 1 GREEN: Trust this PC only for a plain loopback request** - `fe705c3` (fix)
3. **Task 2: both sides of the rule, token prompt text** - `d2364a8` (test)

**Plan metadata:** committed after this file (docs: complete plan).

## Proof the tests fail on the old rule

- Before the fix, the five requests of `testRealServerJudgesEachRequest` returned `[200, 200, 200, 200, 200]` on a real server with `FORWARDED_ALLOW_IPS=*` (measured with a scratch probe against the unfixed code). So the other Host, the `X-Forwarded-For: 127.0.0.1` request and the `Origin: null` peek were all let in without a token. The committed test fails on request 2.
- After task 2, the old `security.py` (from `a07f043`) was put back temporarily and `tests/test_trust.py` run: 13 failed (the real-server test and all 12 `testOneChangedThingNeedsTheToken` cases) and 7 passed (the plain-local, foreign Origin 403, setting off and `main()` tests, which describe behaviour the old code also had or that is not part of the old rule). The file was then restored with `git checkout -- plinkathon/security.py`.
- Tracer gate: auto mode is off and verification is automated only, so `<verify>` was re-run after the fix (`1 passed`) before task 2 started.

## Files Created/Modified

- `plinkathon/security.py` - `localHostHeader`, `forwardedHeaders`, `isLoopbackAddress`, `hasForwardedHeader`, rewritten `isLocal`; `localHosts` removed; docstring lists the four conditions
- `plinkathon/__main__.py` - imports the app inside `main()` and calls `uvicorn.run(app, ..., proxy_headers=False)`
- `plinkathon/static/dashboard.html` - token dialog text
- `tests/conftest.py` - `repoRoot`, `freePort`, `waitForHealth`, `startServer`, `startClient`, `localClient`; `client` now uses `startClient`
- `tests/test_trust.py` - new, 20 test cases (7 test functions)

## Decisions Made

None beyond the plan; the choices below are logged as assumptions.

## Deviations from Plan

None - plan executed exactly as written.

Small notes that are not deviations: a first draft of a comment in `__main__.py` repeated the string `proxy_headers=False`, which made the acceptance grep print 2 instead of 1, so the comment was reworded before the commit. A malformed heredoc of mine briefly left a stray `python -` process waiting on stdin; I found it by command line and ended it. Nothing was written by it.

## Assumptions (Tier 2)

- **Header list.** `forwardedHeaders` holds `forwarded`, `via`, `x-real-ip`, `x-client-ip`, `true-client-ip`, `cf-connecting-ip`, `cf-connecting-ipv6`, `fastly-client-ip`, `x-cluster-client-ip`, `x-original-forwarded-for`, and every `x-forwarded-*` header is matched by prefix. Reverse or extend by editing `forwardedHeaders` in `plinkathon/security.py`.
- **Helper split.** `hasForwardedHeader(request)` is a separate small function so `isLocal` stays short. Inline it to undo.
- **Test import.** `tests/test_trust.py` imports `freePort` with `from conftest import freePort`, which relies on pytest putting `tests/` on `sys.path` (the default import mode, no `__init__.py`). Move the helper into a `tests/helpers.py` if that mode changes.
- **Peek test side effect.** The real-server test calls `POST /api/widget/peek?seconds=1` in a throwaway data folder; with the fix it returns 401 and has no effect.
- **Header casing in tests.** Host variants are sent through the TestClient as literal header values, so `127.0.0.1@other.example` is checked as sent, not as a URL.

## Issues Encountered

None.

## Known Stubs

None.

## Threat Flags

None. No new endpoint, auth path or schema; the change only narrows an existing one. Threat register T-01-01, T-01-02, T-01-03 and T-01-05 are covered by tests named above. T-01-04 (a tunnel that sends Host localhost and no header cannot be told from this PC) stays accepted for now; the README wording is plan 01-05 and the setting text is plan 01-02.

## Deferred

- The test run prints a `StarletteDeprecationWarning` about `httpx` and `starlette.testclient` (`.venv/Lib/site-packages/fastapi/testclient.py:1`). Pre-existing and from a dependency; not touched.

## Verification run

- `.venv/Scripts/python.exe -m pytest -q`: 61 passed (baseline 41, plus 20 new)
- `.venv/Scripts/python.exe -m pytest tests/test_trust.py -q`: 20 passed
- `grep -c "proxy_headers=False" plinkathon/__main__.py`: 1
- `grep -c "opened as 127.0.0.1 or localhost" plinkathon/static/dashboard.html`: 1
- No em dash in `plinkathon` or `tests` outside the fonts
- No existing test in `tests/test_api.py`, `tests/test_core.py` or `tests/test_obs.py` was edited
- Not run: a browser check of the dialog text (copy only; end-of-phase UAT), the secret scan and SAST tools named in the global rules (`gitleaks`, `semgrep`) were not run in this plan

## Next Phase Readiness

- Plan 01-02 can change the "Trust this PC" setting text in `config.py`; this plan did not touch it.
- Plan 01-03 can reuse `startServer` for its startup checks; `main()` reads `PLINKATHON_DATA`, `PLINKATHON_PORT` and `PLINKATHON_OPEN_BROWSER` as before.
- Plan 01-04 (frozen exe) is unblocked on the app-object start.

## Self-Check: PASSED

- FOUND: tests/test_trust.py, plinkathon/security.py, plinkathon/__main__.py, tests/conftest.py, plinkathon/static/dashboard.html
- FOUND commits: a07f043, fe705c3, d2364a8 (all ancestors of HEAD)

*Phase: 01-foundations-and-windows-download*
*Completed: 2026-12-08*
