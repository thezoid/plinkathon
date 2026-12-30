---
phase: 01-foundations-and-windows-download
verified: 2026-12-09T05:28:03Z
status: human_needed
score: 6/6 must-haves verified
covered_files:
  - .planning/phases/01-foundations-and-windows-download/01-01-PLAN.md
  - .planning/phases/01-foundations-and-windows-download/01-01-SUMMARY.md
  - .planning/phases/01-foundations-and-windows-download/01-02-PLAN.md
  - .planning/phases/01-foundations-and-windows-download/01-02-SUMMARY.md
  - .planning/phases/01-foundations-and-windows-download/01-03-PLAN.md
  - .planning/phases/01-foundations-and-windows-download/01-03-SUMMARY.md
  - .planning/phases/01-foundations-and-windows-download/01-04-PLAN.md
  - .planning/phases/01-foundations-and-windows-download/01-04-SUMMARY.md
  - .planning/phases/01-foundations-and-windows-download/01-05-PLAN.md
  - .planning/phases/01-foundations-and-windows-download/01-05-SUMMARY.md
  - README.md
  - SECURITY.md
  - docs/architecture.md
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
  - plinkathon/static/dashboard.js
  - run.bat
  - run.ps1
  - tests/checkExport.py
  - tests/test_paths.py
  - tests/test_secrets.py
covered_digest: "v4:sha256:0ada692334d219af924658aafc17a4c28fd998547563008b14ef35dfcec1de10"
behavior_unverified: 0
overrides_applied: 0
human_verification:
  - test: "Unzip the Windows zip on a clean Windows 11 PC with Smart App Control or Defender on, double-click plinkathon.exe in Explorer"
    expected: "The console window opens, the dashboard opens in the browser, and any warning matches START-HERE.txt (More info, Run anyway); nothing is quarantined"
    why_human: "Smart App Control and Defender are off on the test PC, and a double-click in Explorer (which also opens the browser) was never tried; the smoke test turns the browser off"
  - test: "REL-02: after the first tagged release exists, download the zip from the GitHub release, check it against SHA256SUMS, unzip and start it with Python removed from PATH"
    expected: "It starts and serves /dashboard; SOURCE.txt names a commit that is pushed and a tag that resolves, and says Working tree: clean"
    why_human: "No release exists, so there is nothing to download yet. The local zip's SOURCE.txt says the working tree was modified when it was built, so the release zip must be rebuilt from a clean tagged commit (Phase 8)"
  - test: "run.bat and run.ps1 on a PC that has the py launcher but no Python, and on a PC whose execution policy is Restricted"
    expected: "run.bat starts or prints its Python-required message; run.ps1 fails with a message the README explains (use run.bat or Unblock-File)"
    why_human: "Neither machine state could be set up on the test PC; handoff lists both under Not verified yet"
  - test: "Read packaging/nativeNotices.txt and THIRD_PARTY_NOTICES.txt once before the first release"
    expected: "The Python, OpenSSL, libffi, bzip2, zlib, liblzma, libmpdec, expat, font and package notices are complete and correct"
    why_human: "Legal reading; the checks only prove the names are present. The owner has not yet read them (flagged in 01-04 for Phase 8)"
  - test: "Press a physical Ctrl+C in the exe's console window and in a run.bat window"
    expected: "The window closes quietly with no traceback"
    why_human: "Only SIGINT inside a child process was tested; a real console Ctrl+C event was not pressed"
---

# Phase 1: Foundations and Windows download Verification Report

**Phase Goal:** On Windows, however Plinkathon is started (unzipped exe, `run.bat`, `run.ps1`), it finds its files, keeps its data in one predictable folder, never mistakes a tunnel or a Host-spoofing page for this PC, and runs from a zip without Python
**Verified:** 2026-12-09T05:28:03Z
**Status:** human_needed
**Re-verification:** No, initial verification
**Checked at:** branch `gsd/phase-01-foundations-and-windows-download`, commit `859cd86`. Code is unchanged since `5a6b2db`, the commit the zip was built at (`git diff --stat 5a6b2db HEAD` lists only planning files and two docs files).

## Goal Achievement

### Observable Truths

| # | Truth (ROADMAP success criterion) | Status | Evidence |
| --- | --- | --- | --- |
| 1 | The exe always uses its one data folder; `run.ps1` and `run.bat` always use the project's `data` folder from any "Start in" folder; `PLINKATHON_DATA` overrides | VERIFIED | `plinkathon/paths.py` `resolveDataDir`: override, then `data` beside the exe, then `%LOCALAPPDATA%\Plinkathon`, else `cwd/data`; `config.py:421` and `engine.py:44` call `paths.dataDir()`. `run.ps1` does `Set-Location $PSScriptRoot`, `run.bat` does `cd /d "%~dp0"`. `checkRunScripts.ps1` re-run by me (see below) starts each script from another folder and asserts `data\settings.json` is in the clone and the start folder stays empty. Smoke test checks all three exe branches against scratch folders and that the real `%LOCALAPPDATA%\Plinkathon` stayed absent |
| 2 | A test adds a `secret` widget field and it is missing from export and from the defaults endpoint with no second list edited | VERIFIED | `secretPaths` has no reference left in `plinkathon/`. `redact.py` reads `widget == "secret"` and `secretPart == "headerValues"` from the schema; `/api/settings/defaults` and `/api/settings/export` both go through `withoutSecrets`. `tests/test_secrets.py::testAddedSecretFieldIsStrippedFromDefaultsAndExport` subclasses `Settings` with a probe field in five shapes (plain, list item, optional, mapped, self-referencing) and asserts none of the five values appear; passes in my run. `tests/checkExport.py` (Playwright) passed every check |
| 3 | Forwarded headers, a null Origin, or a Host outside 127.0.0.1, localhost, ::1 need the token even with Trust this PC on, while a plain local request still works; regression test covers both | VERIFIED | `security.py` `isLocal`: loopback peer address, exactly one Host header matching the allow regex, no `forwardedHeaders` and no `x-forwarded-*`, and Origin is not `null`. `__main__.py` builds `uvicorn.Config(..., proxy_headers=False)` so the peer address is never rewritten. `tests/test_trust.py` (committed version): 12 parametrized single-change cases each get 401 and then 200 with the token, three plain Host forms and normal writes get 200, and `testRealServerJudgesEachRequest` runs a real uvicorn process on one kept-open connection (200, 401 on Host, 401 on X-Forwarded-For, 401 on Origin null, 200). `testMainHandsUvicornTheAppWithProxyHeadersOff` guards the setting. The exe returned 200 plain and 401 with X-Forwarded-For in my smoke run |
| 4 | From a fresh clone with no `.venv`, `run.bat` and `run.ps1` start in Windows PowerShell 5.1 and PowerShell 7, recorded per shell | VERIFIED | I ran `packaging/checkRunScripts.ps1` at `859cd86`. Windows PowerShell 5.1.26100.9818: run.ps1 ok in 27 s, run.bat ok in 26 s, exit 0. PowerShell 7.6.10: run.ps1 ok in 27 s, run.bat ok in 24 s, exit 0. Per-shell results are recorded in `docs/handoff.md` (Run scripts row, with the RemoteSigned policy noted) and the README names the `run.bat` fallback. Stricter execution policy and a py-launcher-only PC are listed as not checked, as the criterion allows |
| 5 | Unzip the Windows zip and start with Python off PATH; zip holds the license, a SOURCE.txt with tag URL and commit, and third-party notices (runtime, native libraries, fonts); a smoke script builds, starts the exe on a scratch folder and fetches `/api/health`, `/overlay`, `/static/overlay.js` | VERIFIED (local PC only, as the criterion says) | `dist/plinkathon-v0.2.0-windows.zip` exists and its SHA-256 equals `dist/SHA256SUMS`. Unpacked by me: `LICENSE` identical to the repo file, `SOURCE.txt` (tag URL, full commit, commit page, honest "Working tree: modified" line), `THIRD_PARTY_NOTICES.txt` (2674 lines: 22 packages, Python and native libraries, Bungee and Atkinson fonts), `START-HERE.txt`, `plinkathon.exe`, `_internal/`. A text scan of the unzipped tree for this PC's user name and repo path found nothing. I ran `packaging/smokeTest.ps1` without `-Build`: 34 checks ok including exe start with Python off PATH, `/api/health` version 0.2.0, `/overlay` board, `/static/overlay.js` constants, `/themes/neon.css`, the three data-folder branches, second copy exit 1 with the port message, no stray process, scratch removed, real profile folder unchanged. One check fails by construction, see Warnings. The build step itself was not re-run, as instructed |
| 6 | REL-02 is deliberately pending until a real release, and ROADMAP and REQUIREMENTS agree and do not claim it done | VERIFIED, with a documentation defect | `REQUIREMENTS.md`: REL-02 unchecked, traceability row `Pending`. `ROADMAP.md`: REL-02 is listed under Phase 1 requirements, no plan is marked as completing it, the Progress row says `5/5 In Progress`. `README.md` line 31: "The first Windows zip is published with the first release." `01-05-SUMMARY.md` and `01-VALIDATION.md` both say REL-02 stays Pending until a real release. Defect: `01-03-SUMMARY.md` frontmatter says `requirements-completed: [FND-01, REL-02]`, which contradicts all of the above (see Warnings) |

**Score:** 6/6 truths verified (0 present but behavior-unverified)

### Requirements Coverage

| Requirement | Source plan | Description | Status | Evidence |
| --- | --- | --- | --- | --- |
| FND-01 | 01-03 | Predictable data folder, `PLINKATHON_DATA` overrides | SATISFIED | Truth 1; `tests/test_paths.py` (order, and a real process keeping every file in one folder) |
| FND-02 | 01-02, 01-05 | Secrets come from the schema, no second list | SATISFIED | Truth 2; `tests/test_secrets.py` 7 test functions pass |
| FND-03 | 01-01 | Tunnel or odd Host never counts as this PC | SATISFIED | Truth 3 |
| VER-05 | 01-05 | `run.bat` and `run.ps1` start from a fresh clone in 5.1 and 7 | SATISFIED | Truth 4, re-run by me in both shells |
| REL-04 | 01-04, 01-05 | Zip carries the license, an exact-source link and third-party notices | SATISFIED | Truth 5 (limit: the commit link only resolves once pushed, and the zip's SOURCE.txt says the tree was modified, see Warnings) |
| REL-02 | 01-03, 01-04, 01-05 | A streamer can download a zip, unzip and start without Python | PENDING (deliberate) | Unzip and start without Python is proven locally. Nothing is downloadable until a release exists (Phase 8). Not marked complete anywhere in ROADMAP or REQUIREMENTS |

No orphaned requirements: every Phase 1 ID in REQUIREMENTS.md appears in a plan.

### Required Artifacts

| Artifact | Expected | Status | Details |
| --- | --- | --- | --- |
| `plinkathon/paths.py` | Only module that checks `sys.frozen` | VERIFIED | The only `frozen` check in `plinkathon/` besides an unrelated `frozenset`; used by config, engine and `__main__` |
| `plinkathon/security.py` | Strict `isLocal` | VERIFIED | Wired through `requireAuth`; every write route uses it, GET hook uses `requireToken` |
| `plinkathon/redact.py` | Schema-driven stripping | VERIFIED | Used by `/api/settings/defaults` and `/api/settings/export` |
| `plinkathon/__main__.py` | Port claim, app object, no proxy headers, quiet Ctrl+C | VERIFIED | Passes the app object, `proxy_headers=False`, holds the listener from check into uvicorn |
| `packaging/build.ps1`, `plinkathon.spec`, `entry.py`, `requirements.lock`, `nativeNotices.txt`, `startHere.txt` | Reproducible zip | VERIFIED | Zip exists and passes the smoke checks |
| `packaging/smokeTest.ps1`, `checkRunScripts.ps1` | Check scripts | VERIFIED | Both ran green for what they can see at HEAD |
| `run.ps1`, `run.bat`, `run.sh` | Start scripts that fix the working folder | VERIFIED | Each changes to its own folder first |
| `tests/test_paths.py`, `test_secrets.py`, `test_trust.py`, `checkExport.py` | Regression coverage | VERIFIED | See spot-checks |

### Key Link Verification

| From | To | Via | Status | Details |
| --- | --- | --- | --- | --- |
| `__main__.serve` | `uvicorn.Server` | app object, `proxy_headers=False`, `sockets=[listener]` | WIRED | `tests/test_trust.py::testMainHandsUvicornTheAppWithProxyHeadersOff` asserts all three |
| `app.getDefaults` / `exportSettings` | `redact.withoutSecrets` | direct call with `Settings` model | WIRED | Schema hints are the only source |
| `SettingsStore`, `Engine` | `paths.dataDir()` | direct call | WIRED | Resolved when the app starts, not at import |
| `requireAuth` | `isLocal` | `allowLocalWithoutToken and isLocal(request)` | WIRED | |
| `build.ps1` | `SOURCE.txt`, `THIRD_PARTY_NOTICES.txt`, `LICENSE` in the zip | writeSource, writeNotices, copyStaticFiles | WIRED | Present in the zip I unpacked |

### Data-Flow Trace (Level 4)

Not applicable: this phase changes where data lives and who is trusted, and renders no new dynamic values. The one rendered path that changed (export toast and import) is exercised end to end by `tests/checkExport.py` in a real browser.

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
| --- | --- | --- | --- |
| Full test suite | `.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider` | 111 passed, 1 skipped (real dual-stack socket check, Windows) in 21.7 s | PASS |
| Export and import in the real dashboard | system Python `tests/checkExport.py`, run from a scratch folder | 13 ok lines, `no page errors`, `server stopped`, exit 0 | PASS |
| Zip checksum | `sha256sum` of the zip against `dist/SHA256SUMS` | equal | PASS |
| Shipped static files match the repo | `cmp` on overlay.js, dashboard.js, dashboard.html, overlay.css, neon.css | identical | PASS |
| Frozen exe | `powershell -NoProfile -File packaging/smokeTest.ps1` (no `-Build`) | 34 ok, 1 FAIL (SOURCE.txt commit, expected, see Warnings) | PASS with note |
| Run scripts, PowerShell 5.1 | `powershell -NoProfile -File packaging/checkRunScripts.ps1` | run.ps1 ok 27 s, run.bat ok 26 s, exit 0 | PASS |
| Run scripts, PowerShell 7 | `pwsh -NoProfile -File packaging/checkRunScripts.ps1` | run.ps1 ok 27 s, run.bat ok 24 s, exit 0 | PASS |

### Probe Execution

No `probe-*.sh` scripts exist or are declared by the plans. The smoke and run-script checks above stand in as the phase's runnable checks and were run in my own process.

### Done-means from CLAUDE.md

| Item | Status | Evidence |
| --- | --- | --- |
| Tests pass | PASS | 111 passed, 1 skipped |
| No em dashes outside license and fonts | FAIL (two planning files) | Found in `.planning/STATE.md` (4 lines, written by the GSD tool, already listed as deferred in 01-05-SUMMARY) and `.planning/phases/01-foundations-and-windows-download/01-REVIEW-DISPOSITION.md` (1 line, the generated footer text). None in code, docs, README, UI or packaging. Note: the `rtk grep -rnP "\x{2014}"` form from CLAUDE.md printed nothing in my shell; a byte search with the UTF-8 sequence found these |
| SPDX header on every source file | PASS for code, 2 gaps in assets | Every `.py`, `.js`, `.html`, `.ps1`, `.bat`, `.sh`, `.spec` and the app's CSS carries it. `plinkathon/themes/neon.css` and `daylight.css` do not (present since the first commit, not touched by this phase). `Dockerfile` and `docker-compose.yml` have none either |
| Docs updated | PASS | README (data folder table, trust rule, tunnel advice, zip section), `docs/decisions.md` entries 13, 14, 16, `docs/architecture.md`, `docs/handoff.md` (test count 112 matches 111 + 1; Verified rows name commits), `SECURITY.md`, `packaging/startHere.txt` |
| `docs/handoff.md` status refreshed, unverified items listed | PASS | "Not verified yet" lists clean Windows 11, Explorer double-click, py-launcher-only PC, Restricted policy |
| No personal data in tracked files or the zip | PASS | Searches for user name, home and scratch paths and email domains over `git ls-files` and over the unzipped zip found nothing |

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
| --- | --- | --- | --- | --- |
| (none) | | `TBD`, `FIXME`, `XXX`, `TODO`, `HACK` searched across `plinkathon/`, `packaging/`, `tests/`, run scripts, README and docs | None found | |
| `packaging/smokeTest.ps1`, `plinkathon/engine.py`, `plinkathon/config.py` | | Over 300 lines (470, 435, 438) | Info | Guideline from the global rules; carried as Deferred in 01-04 and 01-05; not a goal blocker |

### Warnings (non-blocking)

1. **Smoke test fails one check against HEAD.** `SOURCE.txt holds the commit` fails because the zip names `5a6b2db4463105dd9a608f3959f9793aa8931e66` and HEAD is `859cd86`. Expected: only planning and docs files changed in between, and the check compares against `git rev-parse HEAD`. Consequence: the smoke script only reports green at the exact commit it built from. Any later code commit needs a rebuild before the zip is claimed.
2. **The zip's SOURCE.txt says "Working tree: modified".** It was built with uncommitted changes, so "exact source" is commit `5a6b2db` plus unknown local changes. Static files match the repo and no code differs between that commit and HEAD, but this cannot be proven for the Python archive inside the exe. A release build must come from a clean tagged tree. Phase 8 owns this.
3. **Stale requirement claim.** `01-03-SUMMARY.md` frontmatter lists `requirements-completed: [FND-01, REL-02]`. REL-02 is Pending everywhere else. If a tool reads that field it could mark REL-02 done. Suggested fix: remove REL-02 from that list.
4. **Em dashes in two tracked planning files** (see Done-means). `STATE.md` is regenerated by the GSD tool, so it will return; `01-REVIEW-DISPOSITION.md` can be fixed by editing the footer sentence.
5. **SPDX missing** on the two theme CSS files, `Dockerfile` and `docker-compose.yml`. Pre-existing, outside this phase's changes, but CONTRIBUTING.md says every source file carries the line.
6. **Working tree was not clean while I verified.** `tests/test_trust.py` (added tests for a repeated Host header, an unlisted `X-Forwarded-*` header and a LAN peer with a local Host) and `01-VALIDATION.md` appeared as modified during my run. I did not make those changes and did not touch them. My test run used the committed file contents (111 passed, 1 skipped, matching the handoff). Whoever owns those edits should commit them or drop them before the phase closes.

### Human Verification Required

1. **Clean Windows 11 PC, Explorer double-click.** Test: unzip on a PC with Smart App Control or Defender on and double-click `plinkathon.exe`. Expected: console opens, dashboard opens in the browser, the warning matches START-HERE.txt. Why human: both protections are off on the test PC and the browser opening was never tried.
2. **REL-02 on a real release.** Test: after Phase 8 publishes, download the zip, check SHA256SUMS, unzip with Python off PATH and start. Expected: starts; SOURCE.txt names a pushed commit and a resolving tag with a clean tree. Why human: no release exists yet.
3. **py launcher with no Python, and a Restricted execution policy.** Expected: the README's fallback guidance holds. Why human: could not be set up here.
4. **Read the third-party notices once.** Why human: legal reading, owner has not done it.
5. **Physical Ctrl+C** in the exe window and a `run.bat` window. Expected: quiet close, no traceback. Why human: only an in-process SIGINT was tested.

### Gaps Summary

No gaps block the phase goal. All five ROADMAP success criteria hold in the code and in what I ran myself, FND-01, FND-02, FND-03, VER-05 and REL-04 are met, and REL-02 is correctly left Pending in ROADMAP and REQUIREMENTS (with one contradicting line in the 01-03 SUMMARY frontmatter). The status is `human_needed` because five checks need a human or a real release, listed above, and the warnings should be cleaned up before the phase is closed: the stale `REL-02` completion claim, the two em dashes in planning files, and the uncommitted edits in the working tree.

_Verified: 2026-12-09T05:28:03Z_
_Verifier: gsd-verifier_
