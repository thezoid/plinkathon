---
phase: 01-foundations-and-windows-download
plan: 04
subsystem: infra
tags: [pyinstaller, windows, zip, powershell, smoke-test, third-party-notices, source-offer, agpl]

requires:
  - phase: 01-foundations-and-windows-download
    provides: "plan 01-01: the app object start in main(); plan 01-03: the data folder rule in paths.py, port and folder checks, exit code 1 for a second copy"
provides:
  - "packaging/build.ps1: one command builds dist/plinkathon-v<version>-windows.zip and dist/SHA256SUMS from the checkout"
  - "packaging/smokeTest.ps1: one command (-Build, -Zip) proves the zip: contents, start without Python on PATH, data folder order, second copy, token rule"
  - "packaging/requirements.lock: exact pins of what ships and, below a marker line, of the build tools"
  - "Zip top folder with LICENSE, SOURCE.txt, THIRD_PARTY_NOTICES.txt, START-HERE.txt, plinkathon.exe and _internal"
affects: [01-05, docs/handoff.md, Phase 2 to 7 (each ends with this smoke test), Phase 8 release workflow]

actuals:
  tokens: 19100
  tasks: 3
  commits: 3

tech-stack:
  added: ["pyinstaller 6.22.3, pyinstaller-hooks-contrib 2026.11, pip-licenses 6.0.1 (build tools only, in build/venv, never app dependencies)"]
  patterns:
    - "The artifact is the zip: the smoke test extracts it and never looks at build/dist"
    - "A test harness may only point the exe at scratch data locations (startExe guard), and compares the real LOCALAPPDATA folder before and after"

key-files:
  created:
    - packaging/entry.py
    - packaging/plinkathon.spec
    - packaging/requirements.lock
    - packaging/build.ps1
    - packaging/smokeTest.ps1
    - packaging/nativeNotices.txt
    - packaging/startHere.txt
  modified: []

key-decisions:
  - "The zip is written with System.IO.Compression.ZipArchive and forward slash names, because Compress-Archive in Windows PowerShell 5.1 writes some entry names with a backslash (the plan's own contingency)"
  - "setuptools, pkg_resources and _distutils_hack are excluded; the exe starts without them and neither they nor the packaging package are in the bundle"
  - "SOURCE.txt labels its lines Tag and Commit and states a modified tree plainly, so it never presents a commit as the exact source of a zip built from changed files"

requirements-completed: []

coverage:
  - id: D1
    description: "One command builds the Windows zip from the checkout and writes SHA256SUMS; one command proves the zip works"
    requirement: REL-02
    verification:
      - kind: integration
        ref: "powershell -NoProfile -File packaging/smokeTest.ps1 -Build (exit 0, smoke ok line)"
        status: pass
    human_judgment: false
  - id: D2
    description: "The unzipped exe starts with Python removed from PATH and serves /api/health (ok, version), /overlay, /static/overlay.js and /themes/neon.css"
    requirement: REL-02
    verification:
      - kind: integration
        ref: "packaging/smokeTest.ps1 checks 'exe starts and answers /api/health without Python on PATH' through '/themes/neon.css is served', in 5.1 and 7"
        status: pass
    human_judgment: false
  - id: D3
    description: "The exe data folder order is PLINKATHON_DATA, then data next to the exe if it exists, then Plinkathon under LOCALAPPDATA, started from another folder; nothing lands in the start folder"
    requirement: FND-01
    verification:
      - kind: integration
        ref: "packaging/smokeTest.ps1 checks 'LOCALAPPDATA default', 'data next to the exe', 'PLINKATHON_DATA override', in 5.1 and 7"
        status: pass
    human_judgment: false
  - id: D4
    description: "A second copy exits 1 within 20 seconds naming the port, leaves the data folder byte for byte and leaves the first copy answering"
    requirement: REL-02
    verification:
      - kind: integration
        ref: "packaging/smokeTest.ps1 checks 'second copy ...' (4 lines), in 5.1 and 7"
        status: pass
    human_judgment: false
  - id: D5
    description: "The zip carries LICENSE (equal to the repo file), SOURCE.txt with the tag URL, full commit and tree state, THIRD_PARTY_NOTICES.txt naming all 22 packages plus the Python license, OpenSSL, libffi, bzip2, zlib, liblzma, libmpdec, expat and both fonts, and START-HERE.txt; no data, settings, .env, .venv or .git; every dll is a known one"
    requirement: REL-04
    verification:
      - kind: integration
        ref: "packaging/smokeTest.ps1 zip checks (14 lines), in 5.1 and 7"
        status: pass
    human_judgment: false
  - id: D6
    description: "The exe is built from exact pins, and the test suite passes on those versions"
    verification:
      - kind: integration
        ref: "build/lockCheck venv with packaging/requirements.lock plus pytest: 93 passed; pip-audit --no-deps -r packaging/requirements.lock: no known vulnerabilities"
        status: pass
    human_judgment: false
  - id: D7
    description: "The notices wording for code compiled into Python (nativeNotices.txt) and the START-HERE.txt text read correctly and completely"
    verification: []
    human_judgment: true
    rationale: "Legal completeness of the notices and the tone of the start text are judged by the owner. The plan flags both as an assumption to read once before the first release in Phase 8"

duration: 28min
completed: 2026-12-08
status: complete
plan_head_before: 1b2ee67a88b354272c77a9a44ad32bfa1b873860
plan_head_after: 3fd28705bc58eb4ab879050c48b756dad003e376
commits: 3
---

# Phase 1 Plan 04: Windows zip with license, source and notices Summary

**A PyInstaller one-folder zip (15.5 MB, 122 files) built by one script from a pinned lock file, and a smoke test that extracts it, starts the exe with Python off PATH on scratch folders, and checks its pages, data folder order, second-copy behavior, token rule, license, SOURCE.txt and notices, passing in Windows PowerShell 5.1 and PowerShell 7.**

## Performance

- **Duration:** 28 min
- **Started:** 2026-12-09T03:12Z (2026-12-08 22:12 US Eastern)
- **Completed:** 2026-12-09T03:40Z (2026-12-08 22:40 US Eastern)
- **Tasks:** 3 (task 1 is the tracer)
- **Files modified:** 7 (all new, all under `packaging/`)

## Accomplishments

- `packaging/build.ps1` makes `build/venv` from the lock file (`--no-deps`, `pip check`, reused while a stamp holds the lock's hash), runs PyInstaller, stages the folder, writes the four extra files and zips to `dist/plinkathon-v0.2.0-windows.zip` with `dist/SHA256SUMS`. A repeat build takes about 40 seconds.
- `packaging/smokeTest.ps1` prints 35 `ok` lines and `smoke ok: plinkathon-v0.2.0-windows.zip, commit 3fd2870`, or exits 1 with the exe's output.
- The zip is 15.5 MB (32.9 MB unpacked). SHA-256 of the final zip: `122d6d585f3f6c89cebabf24ea928c11434b3c09be0f05263abd7ef638cc0852`.
- SOURCE.txt in a build from the committed tree says `Working tree: clean`; with an untracked scratch file in the repo it says `Working tree: modified. This zip holds changes that are not in that commit.` Both were built and checked once, and the scratch file was removed.
- The lock file's packages pass `pip-audit` (no known vulnerabilities), and the full suite passes on exactly those versions (93 passed in `build/lockCheck`). Dev venv suite: 93 passed.

## Task Commits

1. **Task 1 (tracer): build the zip, start the exe without Python, fetch pages** - `69fe918` (feat)
2. **Task 2: license, exact source and notices in the zip** - `c9875f6` (feat)
3. **Task 3: data folder order, trust rule and second copy on the exe** - `3fd2870` (test)

**Plan metadata:** committed after this file (docs: complete plan).

Tracer gate: auto mode is off and `<verify>` is automated only, so it was re-run on the committed code before task 2 (both commands passed; the lock check ran 93 passed).

## Final smoke output

Windows PowerShell 5.1.26100.9818, `powershell -NoProfile -File packaging/smokeTest.ps1 -Build`, exit 0 (the build log lines above the first `ok` are left out; they only name the repo and the PyInstaller version):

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
smoke ok: plinkathon-v0.2.0-windows.zip, commit 3fd2870
```

PowerShell 7.6.10, `pwsh -NoProfile -File packaging/smokeTest.ps1` (zip from the 5.1 run), exit 0: the same 35 `ok` lines and `smoke ok: plinkathon-v0.2.0-windows.zip, commit 3fd2870`. Neither output contains a user profile path (checked with a search).

## Files Created/Modified

- `packaging/entry.py` - imports and calls `main()` from `plinkathon.__main__`
- `packaging/plinkathon.spec` - one folder, console, no UPX, static and themes as data, three unused modules excluded
- `packaging/requirements.lock` - 22 shipped packages, then `# build tools, not in the zip` and 10 build packages, all `==`
- `packaging/build.ps1` - build environment, freeze, license files, zip, checksum (219 lines)
- `packaging/smokeTest.ps1` - checks on the extracted zip and the running exe (470 lines)
- `packaging/nativeNotices.txt` - hand-reviewed notices for code inside the Python runtime (list of native files, Python 3.13.13 `Doc/license.rst` section in plain text, liblzma public domain, PyInstaller bootloader)
- `packaging/startHere.txt` - copied into the zip as `START-HERE.txt`

## Decisions Made

None beyond the plan; choices are logged as assumptions below.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Compress-Archive in Windows PowerShell 5.1 wrote a backslash in entry names**
- **Found during:** Task 2 (the smoke test's new "no backslash" check failed on the first zip that held top-level files: `plinkathon-v0.2.0-windows\LICENSE`)
- **Issue:** Python's `zipfile` and the research listing hide the backslash (they convert it to a slash on Windows), so the task 1 check by eye had passed. .NET `ZipArchiveEntry.FullName` shows the raw name.
- **Fix:** The plan's own contingency: `writeZip` in `build.ps1` writes the zip with `System.IO.Compression.ZipArchive` and forward slash names, sorted by name, in both shells. `makeZip` keeps the checksum and `dist/` handling.
- **Files modified:** packaging/build.ps1
- **Verification:** the smoke test line `ok no backslash in zip entry names` in both shells
- **Committed in:** `c9875f6`

---

**Total deviations:** 1 auto-fixed (1 bug, a contingency the plan named)
**Impact on plan:** None on scope. The plan said `Compress-Archive`; the zip is now written by .NET directly so both shells produce the same bytes layout.

## Assumptions (Tier 2)

- **Zip layout.** One top folder `plinkathon-v<version>-windows/` in the zip. Explorer's "Extract all" doubles the folder name. To reverse: change `$prefixLength` and the stage name in `build.ps1` and the `one top folder` check.
- **One lock file with a marker.** `packaging/requirements.lock` holds what ships above the line `# build tools, not in the zip` and the build tools below it. Both scripts read the marker. To reverse: split the file and change `readShippedPackages` in both scripts.
- **Excluded modules.** `setuptools`, `pkg_resources` and `_distutils_hack` are excluded in the spec. The exe starts and serves every checked URL without them, so `setuptools` stayed in the build-tools part of the lock (PyInstaller itself needs it in `build/venv`). The bundle holds neither `setuptools` nor `packaging`. To reverse: delete `excludes=unused` and move `setuptools==84.2.1` above the marker.
- **opentelemetry-api.** It comes with fastapi (a locked package), and its `dist-info` is in the bundle, so it is in the first part of the lock and the notices.
- **Notices read as the plan says.** Part 1 is pip-licenses output for the first part of the lock (`-X utf8` so license text keeps its characters), part 2 is the build Python's `LICENSE.txt` and `nativeNotices.txt`, part 3 is both OFL texts. Reading of "third-party notices" is the plan's flagged assumption: owner reads the file once before Phase 8.
- **SOURCE.txt wording.** Lines are labelled Project, Tag, Commit, Commit page. Only a clean tree gets no warning line; a modified tree says so in the plan's words. The tag line is shown as before publishing: "The tag is created when this version is published. Until then, use the commit." To reverse: edit `writeSource`.
- **Smoke guard is stricter than the plan.** `startExe` needs `LOCALAPPDATA` below the scratch folder in every start (the plan said either variable) and `PLINKATHON_DATA` null or below it. Every start sets `LOCALAPPDATA` to a scratch folder, so nothing can reach the real one.
- **Task 3 check 3 uses its own start.** The plan allowed reusing the task 1 start; a separate fourth start keeps the task 1 check "no data folder next to the exe" true.
- **Zip entry check scope.** "No entry is or is under `data`, `.venv` or `.git`" is checked on every path segment, not just the first. It passes, so no package in the bundle has a folder with one of those names.
- **`-Build` runs in a child process** of the same PowerShell edition (`Get-Process -Id $PID`), so `pwsh ... -Build` builds with 7 and `powershell ... -Build` with 5.1.
- **`build/lockVenv` and `build/lockCheck` stay on disk** (gitignored). `build.ps1` does not touch them. Delete them by hand if the space matters.
- **Notices are generated from the checkout's own copy of `nativeNotices.txt`**, built once from the CPython v3.13.13 `Doc/license.rst` by a conversion script kept outside the repo (role markup removed, literal blocks indented by four spaces, heading underlines dropped so no horizontal rules, license wording unchanged, no em dash in the source).

## Issues Encountered

- My first listing of the zip used Python's `zipfile`, which reported no backslashes; the smoke test found them (see the deviation). A heredoc-fed `python -` of mine also waited on stdin; I found it by its process id and ended it. Nothing was written by it.
- No security product or execution policy blocked a build or a run on this PC.

## Known Stubs

None.

## Packages without a license text

None. All 22 shipped packages carry a license text in their wheel (checked in the generated file: every entry has text after its URL line). The licenses are MIT, BSD-3-Clause, Apache-2.0, PSF-2.0 and MPL-2.0 (certifi). Code written in Rust or C inside pydantic-core, watchfiles, httptools and PyYAML is covered only by the file each wheel ships (plan's flagged assumption).

## Found in the zip, to report

- A scan of every file in the zip (binary files included) for this PC's user name, home folder, repo folder, scratch folder and AppData found no path from this PC. The only absolute paths are build-farm paths inside upstream wheels (`C:\Users\runneradmin\.cargo\...` in `_pydantic_core` and `_rust_notify`), which come from their authors' CI and are not ours. Other hits are substrings (the CSS class `brand`, OpenSSL's `set-brand`, `APPDATA` in python313.dll, `%LOCALAPPDATA%` in START-HERE.txt).
- `START-HERE.txt` and the notices say the Microsoft Distributable Code terms are in Python's `LICENSE.txt`. Whether those terms fit an AGPL zip was not reviewed by a lawyer; the plan flagged it.

## Deferred

- `packaging/smokeTest.ps1` is 470 lines, over the 300-line file guideline in the global rules. Splitting would add a file the plan does not list, so it is left. Suggest splitting zip checks from exe checks if it grows again.
- `docs/handoff.md` and the README are not updated here (plan 01-05 owns them). The smoke output above is what 01-05 needs.
- Signing (REL-06), the exe icon and version resource, and refusing a modified tree in a release build are left out on purpose (Phase 8 or later).
- Carried over: `StarletteDeprecationWarning` about `httpx` from a dependency.
- The release workflow (REL-03, Phase 8) must call `packaging/build.ps1` and `packaging/smokeTest.ps1`, and must fail on a modified tree.

## Verification run

- `powershell -NoProfile -File packaging/smokeTest.ps1 -Build`: exit 0, 35 `ok`, `smoke ok` line (output above)
- `pwsh -NoProfile -File packaging/smokeTest.ps1`: exit 0, 35 `ok`, `smoke ok` line
- `build/lockCheck` (lock file plus pytest): 93 passed. `.venv/Scripts/python.exe -m pytest -q`: 93 passed (baseline 93)
- `pip-audit --no-deps -r packaging/requirements.lock`: no known vulnerabilities
- `pyproject.toml`, `requirements.txt`, `requirements-dev.txt` unchanged; `git diff --stat 1b2ee67 HEAD` lists only the seven files under `packaging/`
- `git grep -l` for an em dash in `packaging`: no output. No user profile path, person's name or e-mail address in `packaging/` outside license text (e-mail addresses are inside verbatim license text in `nativeNotices.txt`)
- No `plinkathon` process left, no `plinkathon-smoke-*` folder left in the temp folder, no `data` folder in the repo, `%LOCALAPPDATA%\Plinkathon` does not exist
- Not run: a clean Windows machine, Smart App Control and Defender behavior, opening a browser from the exe (the smoke test sets `PLINKATHON_OPEN_BROWSER=0`), double-clicking the exe in Explorer (the pause on failure only runs on a terminal), `semgrep`, `bandit`, `gitleaks`, `trivy` (not installed in this project), the exe's Ctrl+C shutdown

## Threat Flags

None new. T-01-16 (zip contents) mitigated by the stage folder and the zip checks; T-01-17 by the lock, `--no-deps`, `pip check`, the suite on the locked versions and `pip-audit`; T-01-18 by `SOURCE.txt` read from code and git and compared by the smoke test; T-01-19 accepted (`SHA256SUMS`, START-HERE.txt wording); T-01-20 by the `startExe` guard, stopping only its own process ids and removing only its own scratch folder; T-01-SC by exact pins and `build/venv` only.

## Requirements

`requirements.ready-ids` reports REL-02, REL-04 and FND-01 as blocked, because plan 01-05 declares them too and has no SUMMARY yet, so none was marked here. REL-04 is met by this plan (the zip carries license, source link and notices, tested). REL-02 is met for unzip and start without Python on this PC; the word "download" needs the Phase 8 release, so it should not be ticked until then or until the owner says the local zip is enough.

## Next Phase Readiness

- Plan 01-05 can paste the smoke lines above into `docs/handoff.md` and point the README at `START-HERE.txt` wording.
- Every later phase can end with `powershell -NoProfile -File packaging/smokeTest.ps1 -Build` and `pwsh -NoProfile -File packaging/smokeTest.ps1`.
- Owner action before Phase 8: read `packaging/nativeNotices.txt` and the generated `THIRD_PARTY_NOTICES.txt` once.

## Self-Check: PASSED

- FOUND: packaging/entry.py, packaging/plinkathon.spec, packaging/requirements.lock, packaging/build.ps1, packaging/smokeTest.ps1, packaging/nativeNotices.txt, packaging/startHere.txt
- FOUND commits: 69fe918, c9875f6, 3fd2870 (ancestors of HEAD)

*Phase: 01-foundations-and-windows-download*
*Completed: 2026-12-08*
