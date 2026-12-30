# Phase 1: Foundations and Windows download - Research

**Researched:** 2026-12-08
**Domain:** Local trust hardening, data folder resolution, schema-derived secret handling, PyInstaller one-folder Windows zip, PowerShell run scripts (FastAPI monolith, plain JS)
**Confidence:** HIGH for code behavior and the frozen build (all run on this PC), MEDIUM for anything about other machines (Defender, Smart App Control, clean installs)

Provenance tags used below: `[VERIFIED: ...]` means I ran it or read the file this session (paths and line ranges are given, values are quoted verbatim), `[CITED: url]` means read in official documentation, `[ASSUMED]` means not verified here and listed in the Assumptions Log. Experiments ran in a scratch folder outside the repo (venv, frozen builds, throwaway clones), always on a spare loopback port. Application source, tests, `.venv` and git branches were not changed.

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

### Local trust
- Token-free access needs all of: a loopback client address, a Host of 127.0.0.1, localhost or ::1, no forwarded or proxy headers, and no `Origin: null`. Anything else needs the token, even with "Trust this PC" on. Normal dashboard and Streamer.bot use stays unchanged. **Reversibility:** costly: streamers' tools and tunnels come to depend on what is trusted

### Exe data folder
- The exe uses `PLINKATHON_DATA` if set, then a `data` folder next to the exe if one exists, then `%LOCALAPPDATA%\Plinkathon`. **Reversibility:** one-way: moving it later needs a migration of streamers' settings, queue and results
- The Python install keeps using the project's `data` folder through `run.ps1`, `run.bat` and `run.sh`

### Decided autonomously
- [Paths] Q: "Where does path logic live?" → Selected: "one small `paths.py`, the only module that checks `sys.frozen`": internal module, easy to move
- [Secrets] Q: "How is the secret list built?" → Selected: "derived from the schema's `secret` widget hint, for the server and the dashboard": no stored data changes
- [Packaging] Q: "Which build shape?" → Selected: "PyInstaller, one-folder, console build, no UPX, as a build-time dependency only": the build script can be swapped without touching the app
- [Packaging] Q: "How is the zip checked?" → Selected: "a smoke script that starts the exe on a scratch data folder and fetches `/api/health`, `/overlay` and `/static/overlay.js`": script only

### Claude's Discretion
None. The owner answered every question asked.

### Deferred Ideas (OUT OF SCOPE)
- Signed Windows builds (REL-06, v2)
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
| :-- | :-- | :-- |
| FND-01 | Settings, queue and results land in a predictable data folder however the app was started, and `PLINKATHON_DATA` still overrides it | `paths.py` design and resolution order (Pattern 1); the three code sites that bind the data folder at import time; frozen probe showing `sys.frozen`, `sys.executable` and the working directory differ; run script experiment showing data lands in the clone from another working directory |
| FND-02 | Every setting marked secret in the schema is masked or left out of exports without a second hand-kept list | Schema walker prototype that finds all three current secrets and handles nested, list, Optional and dict fields (Pattern 3); catalogue of every place a secret is listed; one gap found (output `headers` and `url`, Open Question 1) |
| FND-03 | A request that arrives through a tunnel or with an unexpected Host header never counts as coming from this PC | Measured table of what passes today (rebinding Host and `Origin: null` both pass); strict check prototype validated through real uvicorn; `proxy_headers=False`; fixture changes (Pattern 2) |
| VER-05 | `run.bat` and `run.ps1` start the app from a fresh clone in Windows PowerShell 5.1 and PowerShell 7 | Eight fresh-clone starts recorded (both scripts, both shells, other working directory, path with a space), negative runs without Python, and the downloaded-file block on `run.ps1` |
| REL-02 | A streamer can download a zip, unzip it and start Plinkathon on Windows without Python | Frozen trial that ran with Python removed from PATH; spec, entry point and zip layout (Patterns 4 to 6); smoke script design |
| REL-04 | The Windows zip carries the license, a link to its exact source and third-party notices | Bundle inventory of native libraries and Python packages, license sources for each, SOURCE.txt rules (Pattern 6) |
</phase_requirements>

## Project Constraints (from CLAUDE.md)

Directives from `E:\repos\plinkathon\CLAUDE.md` that this phase must respect (the global instructions also apply: tiered decisions, branch commits, no mid-plan `checkpoint:human-verify`, copyleft dependencies are Tier 3):

- camelCase for Python functions, variables, JSON keys and Pydantic fields, PascalCase classes, single lowercase word module names (so `paths.py`, not `data_paths.py`).
- No em dashes and no horizontal rules in code, comments, docs or UI copy. Done check: `rtk grep -rnP "\x{2014}" .` finds nothing outside the license and fonts.
- Every source file starts with `SPDX-License-Identifier: AGPL-3.0-or-later` in its own comment syntax (new `.py`, `.ps1`, `.spec` files too).
- Windows scripts are PowerShell 5.1 compatible (no `??`, no `?:`) and `run.sh` keeps working.
- Settings are defined once in `plinkathon/config.py`; do not hand-build settings forms.
- Invariant 4: `/ws` is public and read only, no secrets, URLs or delivery error text. Invariant 5: every write endpoint uses `requireAuth`, GET hooks use `requireToken`, cross-site Origins are refused. Invariant 7: no third-party requests from the overlay.
- Add a test with every behaviour change. Docs updated (`README.md` for users, `docs/` for maintainers), `docs/handoff.md` status refreshed, anything not verified listed as such.
- Docker must keep working: requests there do not come from loopback and need the token by design.

## Summary

All five success criteria are reachable with no new runtime dependency. The work splits into four independent pieces. (1) A small `paths.py` that resolves the data folder lazily and is the only module that reads `sys.frozen`. (2) A stricter `isLocal` in `security.py` plus `proxy_headers=False` in `uvicorn.run`. (3) A secret list derived from the settings JSON schema, used by the server and handed to the dashboard. (4) A PyInstaller one-folder spec, an entry file, `build.ps1` and `smokeTest.ps1`, with a zip layout that carries the license, SOURCE.txt and third-party notices.

The experiments changed several assumptions in the earlier research. Today a request with `Host: evil.example` from a loopback client is trusted and can read `GET /api/settings` (which returns the API token and OBS password), so DNS rebinding works against the existing check. `Origin: null` from loopback is trusted and can call `POST /api/widget/peek`, the one write endpoint that needs no JSON body, so a sandboxed page or a `no-referrer` form post can write blind; endpoints that take a body already refuse non-JSON bodies with 422. Uvicorn's default proxy handling does not make tunnels safe: `X-Forwarded-For: 127.0.0.1` makes `request.client` read 127.0.0.1, so only a header-based rule plus `proxy_headers=False` closes it. A naive freeze of the current `__main__` fails with `Could not import module "plinkathon.app"`; passing the app object and shipping `static` and `themes` as data files is enough, no hidden imports are needed because `hook-uvicorn.py` collects all uvicorn submodules. Both run scripts started a fresh clone in both shells from another working directory.

**Primary recommendation:** Build in this order, one plan each: (a) the failing trust tests, then `isLocal` and `proxy_headers=False`; (b) `paths.py` with its tests and the lazy data folder; (c) the schema-derived secret list with the server and dashboard changes; (d) `packaging/` (entry, spec, build, smoke) and the zip contents; (e) the per-shell run script check and the `docs/handoff.md` record. Pin the build with a lock file and run the smoke script against the extracted zip, not against the `dist` folder.

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
| :-- | :-- | :-- | :-- |
| Decide whether a request counts as "this PC" | API / Backend (`security.py`, uvicorn config) | Browser (sends Host and Origin) | The server sees the TCP peer, Host and Origin together; the browser cannot be trusted to enforce it |
| Resolve the data folder | API / Backend (`paths.py`) | Build / packaging (exe location), OS (`LOCALAPPDATA`) | Only the process knows whether it is frozen and where `sys.executable` is |
| Derive the secret list | API / Backend (`config.py` schema) | Browser (dashboard export strips what the server lists) | One rule in one place; the dashboard consumes it |
| Strip secrets on export | Browser (`dashboard.js`, export is client side) | API (defaults endpoint) | Export serialises the unsaved draft in the browser, so the browser must strip |
| Serve static files and themes from the bundle | API / Backend (`StaticFiles`, `FileResponse`) | Build / packaging (spec data files) | The frozen app finds them through `__file__`, so the spec must place them under `plinkathon/` |
| Freeze, zip, notices, SOURCE.txt | Build / release tooling (`packaging/`) | CI later (Phase 8 reuses the scripts) | Pure build concern, no app code |
| Start scripts (`run.ps1`, `run.bat`, `run.sh`) | OS shell | API (`python -m plinkathon`) | They choose the working directory and the Python; the app only reads the environment |

## Standard Stack

### Core

| Library | Version | Purpose | Why Standard |
| :-- | :-- | :-- | :-- |
| PyInstaller | 6.22.3 (published 2026-09-12) | Freeze the app into a one-folder Windows bundle | Locked by CONTEXT. `pip index versions pyinstaller` lists 6.22.3 as latest and it built Python 3.13.13 here [VERIFIED: ran, build completed in 24 to 33 s] |
| pyinstaller-hooks-contrib | 2026.11 (pulled in by PyInstaller) | Hooks for uvicorn, websockets, certifi, anyio, pydantic | `hook-uvicorn.py` reads `hiddenimports = collect_submodules('uvicorn')` [VERIFIED: file in scratch venv `_pyinstaller_hooks_contrib/stdhooks/hook-uvicorn.py`] so no hand-written hidden imports |
| Python (build interpreter) | 3.13 | Interpreter that gets frozen | The 41 tests pass on it [VERIFIED: ran `.venv` Python 3.13.13, 41 passed]; `py -3` resolves to 3.14.4 on this PC, so the build script must ask for `py -3.13` explicitly |
| pip-licenses | 6.0.1 (MIT) | Generate the Python package part of the notices | Installed and ran [VERIFIED: ran]. Flags in 6.0.1 are `--with-license-files` and `--with-notice-files` [VERIFIED: `--help`], not the singular names written in STACK.md |

### Supporting

| Library | Version | Purpose | When to Use |
| :-- | :-- | :-- | :-- |
| (none new at runtime) | | The runtime stays fastapi, uvicorn, websockets, httpx | `pyproject.toml` dependencies unchanged [VERIFIED: pyproject.toml:20-25] |
| `ipaddress`, `re` (stdlib) | | Loopback test and strict Host match | Replaces hand-parsing; see Don't Hand-Roll |
| `Compress-Archive` (PowerShell) | built in | Make the zip | Produced forward-slash entry names in both shells on this PC [VERIFIED: ran, 0 backslashes in 123 entries, 17.3 and 17.7 MB] |

### Alternatives Considered

| Instead of | Could Use | Tradeoff |
| :-- | :-- | :-- |
| Server-supplied secret list in the schema response | A second walker written in dashboard JS | Two implementations of the same rule can drift, which is the problem being fixed; the server list is one implementation and a ten line strip function in JS |
| `Compress-Archive` | Python `shutil.make_archive` | Same result here (17.3 MB, forward slashes); Python gives reproducible timestamps if wanted later. Not needed for Phase 1 |
| Separate `packaging/entry.py` | Using `plinkathon/__main__.py` as the PyInstaller script | A relative import inside `__main__` fails when it runs as the top script; the two line entry file avoids the question [ASSUMED, reasoned from import semantics, not run] |

**Installation (build machine only, nothing added to `pyproject.toml`):**

```bash
py -3.13 -m venv build/venv
build/venv/Scripts/python.exe -m pip install -r packaging/requirements.lock
build/venv/Scripts/python.exe -m pip install pyinstaller==6.22.3 pip-licenses==6.0.1
```

**Version verification:** `pip index versions pyinstaller` showed 6.22.3 as the newest [VERIFIED: ran 2026-12-08]. A fresh resolve of `requirements.txt` already differs from the dev venv: the dev venv has fastapi 0.165.2 and the fresh scratch venv got fastapi 0.166.0 and two new transitive packages (`annotated-doc` 0.0.7, `opentelemetry-api` 1.46.1) [VERIFIED: both `pip list` outputs]. That is the reason for `packaging/requirements.lock`, produced by `pip freeze` in a venv that has only the runtime requirements installed, before the build tools go in.

## Package Legitimacy Audit

Run: `gsd-tools query package-legitimacy check --ecosystem pypi pyinstaller pyinstaller-hooks-contrib pip-licenses` [VERIFIED: ran]. Every package got `SUS`, including `fastapi` in the same run, because PyPI exposes no download counts (`unknown-downloads`) and two releases are days old (`too-new`). The signals do not point at a doubtful identity. Names come from the official PyInstaller documentation and the project's own STACK.md, and each package's installed metadata names its upstream repository.

| Package | Registry | Age | Downloads | Source Repo | Verdict | Disposition |
| :-- | :-- | :-- | :-- | :-- | :-- | :-- |
| pyinstaller | PyPI | releases back to 2.0 (`pip index versions`), 6.22.3 on 2026-09-12 | not exposed by PyPI | github.com/pyinstaller/pyinstaller (Project-URL "Source Code") | SUS (unknown-downloads) | Approved with note: `pyinstaller` [WARNING: flagged as suspicious by the seam for missing download stats only; identity checked against its own metadata and the docs] |
| pyinstaller-hooks-contrib | PyPI | 2026.11 published 2026-12-07 (monthly rolling release) | not exposed | github.com/pyinstaller/pyinstaller-hooks-contrib | SUS (too-new, unknown-downloads) | Approved with note, pulled in by PyInstaller, not installed directly |
| pip-licenses | PyPI | 6.0.1 published 2026-12-03 | not exposed | github.com/raimon49/pip-licenses (Project-URL "repository") | SUS (too-new, unknown-downloads, no-repository from the seam's field) | Approved with note: the repository is present in the package's own Project-URL entries |

**Packages removed due to SLOP:** none.
**Packages flagged SUS:** all three above. The protocol asks for a `checkpoint:human-verify` before install, but the owner's global rule forbids mid-plan `checkpoint:human-verify` (visual checks go to end-of-phase UAT). Recommended resolution for the planner: pin exact versions in the build script, record this table in the plan, and treat the identity check here as done. Raise it once with the other Tier 3 items if the orchestrator disagrees (Open Question 3).

License note for the owner: PyInstaller is GPLv2-or-later with a special exception that allows building and distributing non-free programs [VERIFIED: `pyinstaller-6.22.3.dist-info/METADATA`, field "License"]. It is a build tool, not a runtime dependency, and CONTEXT locks it, but the global rule lists GPL dependencies as Tier 3 (Open Question 2).

## Architecture Patterns

### System Architecture Diagram

```
 Start paths                         One data folder rule (paths.py)
 +---------------------------+        +-----------------------------------------------+
 | run.ps1 / run.bat / run.sh|        | PLINKATHON_DATA set and not empty -> that     |
 |  cd to repo root, python  |------->| frozen: data next to exe exists -> that       |
 |  -m plinkathon            |        | frozen: else %LOCALAPPDATA%\Plinkathon        |
 +---------------------------+        | not frozen: ./data of the working directory   |
 | plinkathon.exe (zip)      |------->+-----------------------+-----------------------+
 |  entry.py -> main()       |                                |
 +---------------------------+                                v
                                         Engine root: settings.json, queue.json,
        main(): app object, proxy_headers=False,              results.jsonl, themes/
        prints data folder and why
                    |
                    v
 HTTP request ---> uvicorn (no proxy rewrite) ---> FastAPI
                                                     |
              +--------------------------------------+------------------------+
              |                                      |                        |
        public reads                       requireAuth (writes,        requireToken
   (/overlay, /static, /ws,                GET /api/settings, ...)     (GET /api/hook)
    /api/health, schema, defaults)                   |
                                          checkOrigin (cross-site 403)
                                                     |
                                  allowLocalWithoutToken AND isLocal(request)?
                                  isLocal = loopback peer + Host literal + no forwarded
                                  headers + Origin not "null"
                                        |yes                     |no
                                     allowed             token must match, else 401

 Build: build.ps1 -> venv (lock + PyInstaller) -> spec -> dist folder -> add LICENSE,
        SOURCE.txt, notices -> zip -> smokeTest.ps1 extracts the zip, starts the exe on
        a scratch data folder with Python off PATH, fetches /api/health, /overlay,
        /static/overlay.js
```

### Recommended Project Structure

```
plinkathon/
  paths.py            NEW  resourceDir, isFrozen, resolveDataDir, dataDir (only place that reads sys.frozen)
  security.py         changed: strict isLocal
  config.py           changed: no import-time dataDir; secretPaths/withoutSecrets derived from the schema
  engine.py           changed: root = root or paths.dataDir()
  app.py              changed: schema response carries the secret paths; /api/themes behind auth (optional)
  __main__.py         changed: app object, proxy_headers=False, data folder message, pause on frozen failure
packaging/            NEW (all files carry the SPDX header)
  entry.py            two lines: from plinkathon.__main__ import main; main()
  plinkathon.spec     PyInstaller spec, console, upx off, data files
  build.ps1           venv, freeze, assemble, notices, zip, SHA256SUMS
  smokeTest.ps1       extract zip, start exe, fetch URLs, assert contents
  checkRunScripts.ps1 fresh clone, start via run.ps1 and run.bat from another directory, print one result line
  requirements.lock   exact versions of the runtime closure (Windows, Python 3.13)
  nativeNotices.txt   hand-kept notice text for the Python runtime and native libraries
tests/
  conftest.py         changed: localClient fixture
  test_trust.py       NEW
  test_paths.py       NEW
  test_secrets.py     NEW
```

### Pattern 1: One lazy data folder rule in `paths.py` (FND-01)

**What:** A pure function takes the environment, frozen flag, exe path and working directory and returns the folder plus a plain-language reason. A thin `dataDir()` feeds it the real values. `config.py` stops computing the folder at import.

**Where the folder is bound today** [VERIFIED: read this session]:
- `config.py:29` `dataDir = Path(os.environ.get("PLINKATHON_DATA", Path.cwd() / "data"))`
- `config.py:424` `self.path = path or dataDir / "settings.json"`
- `engine.py:22` `from .config import OutputTarget, Settings, SettingsStore, atomicWriteJson, dataDir` and `engine.py:43` `self.root = root or dataDir`

Everything else (`queue.json`, `results.jsonl`, `themes`) hangs off `engine.root`, so these are the only three places to change. Tests already pass `tmp_path` as the root, so they are unaffected.

**Facts that shape the rule** (frozen probe, ran as an exe launched from a different working directory) [VERIFIED: ran]: `sys.frozen` is True, `sys.executable` is the exe, `sys._MEIPASS` is `<exe folder>/_internal`, the working directory is the launch directory and not the exe folder, `plinkathon.engine.__file__` resolves under `_MEIPASS`, so `Path(__file__).parent / "static"` and `/ "themes"` keep working (that is `app.py:23` `staticDir = Path(__file__).parent / "static"` and `engine.py:29` `packagedThemes = Path(__file__).parent / "themes"`). `importlib.metadata` finds no distribution for plinkathon, fastapi or uvicorn inside the bundle and the app still runs, because no app code reads package metadata (`__version__` is a constant in `plinkathon/__init__.py`).

**Example (design sketch, not yet run):**

```python
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Where Plinkathon keeps its files. The only module that checks sys.frozen."""
import os
import sys
from pathlib import Path


def isFrozen() -> bool:
    return bool(getattr(sys, "frozen", False))


def resolveDataDir(env, frozen: bool, exePath: str, cwd: str) -> tuple[Path, str]:
    override = (env.get("PLINKATHON_DATA") or "").strip()  # an empty value counts as unset
    if override:
        return Path(override).expanduser().absolute(), "PLINKATHON_DATA"
    if frozen:
        beside = Path(exePath).parent / "data"
        if beside.is_dir():
            return beside, "the data folder next to the exe"
        base = env.get("LOCALAPPDATA")
        if base:
            return Path(base) / "Plinkathon", "your user profile (LOCALAPPDATA)"
        return beside, "next to the exe (LOCALAPPDATA is not set)"
    return Path(cwd) / "data", "the data folder in the current directory"


def dataDir() -> Path:
    return resolveDataDir(os.environ, isFrozen(), sys.executable, os.getcwd())[0]
```

Notes for the plan:
- An empty `PLINKATHON_DATA` must count as unset. Today `Path("")` is `.`, so an empty value would put data in the working directory (reasoned from `config.py:29`, `Path("")` equals `Path(".")`) [ASSUMED for the empty-env case, not run].
- Print the folder and the reason at startup (the existing line is `app.py:32` `print(f"[plinkathon] v{__version__} ready. Settings and API token live in {engine.root}")`).
- Do not silently fall back when a `data` folder next to the exe is not writable: that would split a streamer's data across two folders. Probe writability in `main()` before starting uvicorn and print what to do (set `PLINKATHON_DATA`, or move the folder).
- The zip must not contain a `data` folder (Phase 8 criterion), so zip users get `%LOCALAPPDATA%\Plinkathon` by default and "portable" is opt-in by creating `data` beside the exe.
- Test the real default order without touching the real profile by pointing the child's `LOCALAPPDATA` at a scratch folder. This keeps the exe off the owner's real data and still exercises the default branch (the smoke script does this, see Validation Architecture).

**Run scripts need no change for criterion 1.** Both start by changing directory to the script's own folder: `run.ps1:11` `Set-Location -Path $PSScriptRoot` and `run.bat:4` `cd /d "%~dp0"`. Experiment: in all eight starts the data folder appeared in the clone and nothing appeared in the other working directory [VERIFIED: ran `runScripts.py`, see Experiment Log]. An optional hardening (set `PLINKATHON_DATA` inside the scripts when it is not already set) is not needed and would add a second place that knows the rule.

### Pattern 2: Strict local trust (FND-03)

**What passes today** [VERIFIED: ran in-process with `TestClient(app, client=..., base_url=...)` and live against a scratch instance]:

| Request (client is 127.0.0.1 unless noted) | `GET /api/settings` today | Strict check |
| :-- | :-- | :-- |
| Host 127.0.0.1:port, no Origin | 200 | 200 |
| Host localhost:port, or `[::1]:port` | 200 | 200 |
| Host `evil.example` (DNS rebinding), no Origin | 200 (returns apiToken and OBS password) | 401 |
| Host `evil.example` with matching Origin | 200 | 401 |
| `Origin: null`, Host 127.0.0.1 | 200 (and `POST /api/widget/peek` returns 200) | 401 |
| `Origin: http://evil.example`, Host 127.0.0.1 | 403 | 403 (unchanged, `checkOrigin`) |
| `X-Forwarded-For: 203.0.113.9` | 401 (uvicorn rewrites `request.client`) | 401 |
| `X-Forwarded-For: 127.0.0.1` or `::1` | 200 | 401 |
| `Forwarded`, `X-Real-IP`, `CF-Connecting-IP`, `Via`, `X-Forwarded-Host` | 200 | 401 |
| No Host header (raw HTTP/1.1) | 200 | 401 |
| Default `TestClient` (client `testclient`, Host `testserver`) | 401 | 401 |

Reading of the current code [VERIFIED: security.py]: `localHosts = {"127.0.0.1", "::1", "localhost"}` (line 20), `isLocal` returns `bool(request.client) and request.client.host in localHosts` (lines 23-24), and `checkOrigin` only compares `urlparse(origin).netloc` with the Host header and explicitly lets `origin != "null"` skip the check (lines 34-37). Both Host and Origin are attacker-chosen under rebinding, so the comparison proves nothing.

**What uvicorn does by default** [VERIFIED: uvicorn 0.56.0 `config.py:224` `proxy_headers: bool = True` and `config.py:360-364` where `forwarded_allow_ips` defaults to `os.environ.get("FORWARDED_ALLOW_IPS", "127.0.0.1,::1")`]: for a peer in that list it replaces `request.client` from `X-Forwarded-For`. Measured: `203.0.113.9` becomes the client (so a tunnel that sends a real address looks remote), but a header value of `127.0.0.1` or `::1` makes a remote caller look local. With `FORWARDED_ALLOW_IPS=*` the leftmost value wins (`127.0.0.1, 203.0.113.9` gave 200), so the setting is also an environment-controlled weakness. A tunnel that sends no forwarded header at all connects from 127.0.0.1 and is local. Whether specific tunnels send `X-Forwarded-For` is not verified here; the earlier research says ngrok does [CITED: .planning/research/SUMMARY.md, Corrections].

**Recommendation (validated by prototype, `proto.py`, in-process and through real uvicorn with `proxy_headers` on and off):** Keep `checkOrigin` and `requireAuth` as they are and replace `isLocal`. Add `proxy_headers=False` to `uvicorn.run` so `request.client` is always the TCP peer and logs are honest; the header rule works with or without it (both runs gave the same `local` column for every case).

```python
# security.py (proposed). Header names are a design choice, not read from any source file.
import ipaddress
import re

localHostHeader = re.compile(r"^(?:127\.0\.0\.1|localhost|\[::1\])(?::\d{1,5})?$", re.IGNORECASE)
forwardedHeaders = frozenset({
    "forwarded", "x-forwarded-for", "x-forwarded-host", "x-forwarded-proto", "x-forwarded-port", "x-forwarded-server",
    "x-real-ip", "x-client-ip", "true-client-ip", "cf-connecting-ip", "cf-connecting-ipv6", "fastly-client-ip",
    "x-cluster-client-ip", "x-original-forwarded-for", "via",
})


def isLoopbackAddress(host: str) -> bool:
    try:
        address = ipaddress.ip_address(host)
    except ValueError:  # "testclient", hostnames, unix sockets
        return False
    return (getattr(address, "ipv4_mapped", None) or address).is_loopback


def isLocal(request: Request) -> bool:
    if not request.client or not isLoopbackAddress(request.client.host):
        return False
    if not localHostHeader.match(request.headers.get("host", "")):
        return False
    if request.headers.get("origin") == "null":
        return False
    return not any(name in request.headers for name in forwardedHeaders)
```

Prototype results worth turning into tests [VERIFIED: ran]: `127.0.0.1.evil.example`, `localhost.evil.example`, `127.0.0.1@evil.example`, `evil.example:80@127.0.0.1`, `127.0.0.1:99999x` and a trailing-dot `localhost.` are all rejected; `LOCALHOST:port` (case) and `[::1]:port` are accepted. The `ipv4_mapped` handling was only checked on Python 3.12 and 3.13 (3.10 and 3.11 are not installed here), where the plain `is_loopback` already treats `::ffff:127.0.0.1` as loopback; the `getattr` form is harmless on older versions [ASSUMED for 3.10 and 3.11].

**Behavior after the change that the plan and README must state:** the dashboard opened as `http://127.0.0.1:8777` or `http://localhost:8777` keeps working with no token. Opened under any other name (a hosts-file alias, the PC name), or through a proxy or tunnel, it prompts for the token, which the dashboard already supports (`dashboard.js:148-151` calls `askForToken()` on a 401). `Origin: null` with a valid token still succeeds, because only token-free trust is removed. `/ws` and the overlay stay public (invariant 4); read-only, so no change.

**Test fixtures** [VERIFIED: tests/conftest.py:28-41 and tests/test_api.py:30-34]: the `client` fixture builds `TestClient(app)`, whose default peer is `testclient` and Host is `testserver`, and every existing test sends `client.authHeaders`. The comment at `test_api.py:31` already says "TestClient is not 127.0.0.1, so it behaves like another machine". So no existing test relies on local trust and none breaks when it gets stricter. New tests need a client that is local on purpose: `TestClient(app, client=("127.0.0.1", 50000), base_url="http://127.0.0.1:8777")` (constructor arguments `client` and `base_url` exist [VERIFIED: starlette `testclient.py:448,456`]). Add a `localClient` fixture next to `client` that reuses `app.state.engineFactory`; do not enter two TestClient contexts at once, because each entry runs the lifespan and replaces `app.state.engine`. Forwarded-header cases need only a raw header on a local client, because the rule reads headers and not `request.client`; the TestClient does not run uvicorn's proxy middleware (measured: `X-Forwarded-For: 203.0.113.9` stayed 200 in-process).

**Failing test first (CONTEXT asks to prove it):** `POST /api/widget/peek?seconds=600` with `Origin: null` from a loopback client returns 200 today and puts the widget on screen [VERIFIED: ran, `presence shown`, `peekUntil` set]. Bodies are not a route for the same trick: `PUT /api/settings` and `POST /api/events` returned 422 for `text/plain`, `application/x-www-form-urlencoded`, `multipart/form-data` and no content type, and JSON content type needs a CORS preflight that the app never answers [VERIFIED: ran]. So the provable null-origin write is the body-less endpoints (`/api/widget/peek`, and `/api/results/{dropId}/resend` if a drop id is known). Browsers send `Origin: null` for sandboxed iframes, `data:` and `file:` pages, cross-origin redirects and basic form posts under some Referrer-Policy values [CITED: https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Origin].

### Pattern 3: Secret list derived from the schema (FND-02)

**Where secrets live and are listed today** [VERIFIED: read this session]:

| Place | What it does | Status |
| :-- | :-- | :-- |
| `config.py:405` `secretPaths = [("outputs", "signingSecret"), ("obs", "password"), ("access", "apiToken")]` | server list, used by `withoutSecrets` (`config.py:408-412`) | replace by derivation |
| `dashboard.js:9` `const secretFields = { outputs: ["signingSecret"], obs: ["password"], access: ["apiToken"] };` | second list, used by `stripSecrets` (`dashboard.js:127-131`) for export (`:806-813`) | replace |
| `GET /api/settings/defaults` (`app.py:106-109`, public) | `withoutSecrets(Settings().model_dump())`; the Reset tab relies on it (`dashboard.js:832-833`) | uses the server list |
| `GET /api/settings/schema` (public) | JSON Schema, no defaults for `default_factory` secret fields | clean [VERIFIED: ran, sentinel scan] |
| `GET /api/settings`, `PUT /api/settings` response | full settings including secrets, behind `requireAuth` | by design, the dashboard needs them |
| `/ws` hello, `/api/public`, `helloMessage` | `publicView()` is an allowlist (`config.py:393-402`) | clean [VERIFIED: ran, sentinel scan] |
| import (`dashboard.js:815-826`) | merges sections from a file the user picks; exported files carry no secrets | no leak, but no secret-aware step either |

A sentinel scan with known secret values in the signing secret, OBS password, an output URL and an output header found none of them in `/api/health`, `/api/public`, `/api/settings/schema`, `/api/settings/defaults`, `/api/templates/variables`, `/api/themes`, `/api/stats`, `/openapi.json`, `/docs`, `/dashboard`, `/overlay`, `/static/*.js` or the `/ws` hello message [VERIFIED: ran `leaks.py`].

**Gaps found:**
1. `OutputTarget.headers` is documented as "One per line, like Authorization: Bearer abc" and `url` accepts query strings, neither carries the `secret` hint, and the export strips only the three top-level keys, so a bearer token typed into an output header is exported in plain text while the toast says "Exported without your token, secret or OBS password" (`dashboard.js:812`). Out of FND-02's literal wording ("marked secret"), real in practice. Open Question 1.
2. `GET /api/themes` is public and returns `str(engine.themesDir)` (`app.py:117-119`), an absolute path. With the exe default that path contains the Windows user name under `%LOCALAPPDATA%`. Recommend putting the route behind `requireAuth` (the dashboard's `apiFetch` already sends the token when it has one) or returning a relative label. Tier 2.
3. The walker must handle lists: the only list of sub-models today is `outputs.targets` (`OutputSettings.targets`, widget `objectList`), and any later secret in a target (a future Twitch token field, a per-target signing key) would be missed by a top-level-only strip.

**Recommended derivation (prototype ran, `walker.py`).** It reads `model_json_schema()`, follows `$ref`, `items`, `additionalProperties`, `anyOf` and `allOf`, guards against self-referencing models, and returns paths where a list or dict level is the segment `*`. On the real `Settings` it returns exactly `[('outputs', 'signingSecret'), ('obs', 'password'), ('access', 'apiToken')]`; on a probe model with a nested model, a list of models, an `Optional` model, a dict of models and a top-level secret it found all five and stripped them while keeping plain fields [VERIFIED: ran].

```python
# config.py (proposed): replaces the hand-kept list and the body of withoutSecrets
def secretPaths(model=None) -> list[tuple[str, ...]]:
    schema = (model or Settings).model_json_schema()
    defs = schema.get("$defs", {})
    found: list[tuple[str, ...]] = []

    def walk(node: dict, path: tuple[str, ...], seen: frozenset) -> None:
        ref = node.get("$ref")
        if ref:
            name = ref.rsplit("/", 1)[-1]
            if name not in seen:
                walk(defs[name], path, seen | {name})
            return
        if node.get("widget") == "secret":
            found.append(path)
            return
        for key, child in node.get("properties", {}).items():
            walk(child, path + (key,), seen)
        if isinstance(node.get("items"), dict):
            walk(node["items"], path + ("*",), seen)
        if isinstance(node.get("additionalProperties"), dict):
            walk(node["additionalProperties"], path + ("*",), seen)
        for alt in node.get("anyOf", []) + node.get("allOf", []):
            walk(alt, path, seen)

    walk(schema, (), frozenset())
    return found
```

The `secret` hint is `widget("secret")` from `config.py:32-33` (`return {"widget": name, **extra}`), and it appears on the property node in the schema [VERIFIED: ran, e.g. `{'title': 'API token', 'type': 'string', 'widget': 'secret'}` for `AccessSettings.apiToken`].

**Dashboard side.** Return the list from the server so the rule exists once: add it to the schema response (for example `{**Settings.model_json_schema(), "x-secretPaths": secretPaths()}`; the dashboard reads only `properties` and `$defs` of the schema, `dashboard.js:383` `resolveDef(ui.schema.properties[section])`, so an extra top-level key is harmless [VERIFIED: grep and read]). Replace `secretFields` and `stripSecrets` with a short path stripper that reads `ui.schema["x-secretPaths"]`. The secret input widget (`dashboard.js:481`) already keys off the same hint. Choose the key name; `x-` is the JSON Schema convention for custom keywords [ASSUMED].

**Tests:** (a) `secretPaths()` returns the three known paths (guards against a walker that finds nothing); (b) `withoutSecrets` on a throwaway model with a nested, a list and an Optional secret strips all of them (this is the "adds a field with the secret hint" test, and it needs `withoutSecrets(data, model=None)` to take the model, so a test can pass its own); (c) `/api/settings/defaults` contains none of `secretPaths()`; (d) the schema response's `x-secretPaths` equals `secretPaths()`; (e) the JS strip: there is no JS test runner in the repo, so verify once with a Playwright script against a scratch instance (CLAUDE.md says Playwright works here; the system Python has the module and Chromium builds are installed [VERIFIED: import succeeded, `ms-playwright` folder present]) and record the result; do not add a dev dependency.

### Pattern 4: Frozen entry point and uvicorn (REL-02)

**What breaks, measured.** Freezing `plinkathon.__main__` unchanged produced a build that starts and prints `ERROR:    Error loading ASGI app. Could not import module "plinkathon.app".` and exits [VERIFIED: ran]. The cause is `__main__.py:23` `uvicorn.run("plinkathon.app:app", host=host, port=port, log_level="warning")` importing by string, which PyInstaller's static analysis cannot see. Passing the object fixes it; no `hiddenimports` entry is needed.

**Proposed `main()` changes:**

```python
# plinkathon/__main__.py (proposed shape; env var names are the existing ones)
def main() -> None:
    from .app import app  # import the object so the frozen build sees it
    host = os.environ.get("PLINKATHON_HOST", "127.0.0.1")
    port = int(os.environ.get("PLINKATHON_PORT", "8777"))
    # print the dashboard line as today, plus the data folder and why (paths.resolveDataDir)
    uvicorn.run(app, host=host, port=port, log_level="warning", proxy_headers=False)
```

- Keep the browser-opening timer exactly as it is (`PLINKATHON_OPEN_BROWSER`, `webbrowser.open`). `webbrowser` imports fine inside the frozen exe (the trial entry imported it at module level and started). Opening the browser itself was not exercised, to keep the run off the desktop; Windows opens URLs through the shell [ASSUMED].
- **Pause on failure when frozen.** A double-clicked console exe closes its window the moment it exits, so a port already in use or an unwritable data folder shows for a fraction of a second. Wrap `main()` for the frozen case: catch the exception or `SystemExit`, print what happened and what to do, and wait for Enter (the same idea as the `pause` at the end of `run.bat`). Reasoned, not run [ASSUMED]. Tier 2.
- `multiprocessing.freeze_support()` is not needed because nothing spawns worker processes (uvicorn runs one worker, no `reload`) [ASSUMED].
- Console, not windowed: windowed builds leave `sys.stdout` as `None` and uvicorn logging can raise [CITED: .planning/research/STACK.md section 1, from the PyInstaller common-issues page].
- Closing the console window kills the server (README and zip start text should say "keep this window open"). Clicking inside a classic Windows console enters selection mode (QuickEdit) and can pause a program that prints; the app prints rarely, but say so in the start text [ASSUMED].
- Shutdown: Ctrl+Break gave exit code 3 with the output unflushed in the frozen trial, so the smoke script should stop only its own process with a plain terminate and not rely on a graceful exit [VERIFIED: ran, observed; cause not investigated].

### Pattern 5: The spec file and what the bundle contains

A trial spec ran and produced a 33 MB, 118-file folder (17.3 MB zipped) that served every URL below on a scratch port [VERIFIED: ran, `plinkB.spec`]:

```python
# packaging/plinkathon.spec (adapted from the trial; the trial used absolute paths)
# SPDX-License-Identifier: AGPL-3.0-or-later
from pathlib import Path

repo = Path(SPECPATH).parent  # SPECPATH is injected by PyInstaller [VERIFIED: present in build_main.py:1189]
a = Analysis(
    [str(repo / "packaging" / "entry.py")],
    pathex=[str(repo)],
    datas=[(str(repo / "plinkathon" / "static"), "plinkathon/static"), (str(repo / "plinkathon" / "themes"), "plinkathon/themes")],
)
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name="plinkathon", console=True, upx=False)
coll = COLLECT(exe, a.binaries, a.datas, strip=False, upx=False, name="plinkathon")
```

The trial ran with the repo path written out and the entry as a plain relative name; switching to `SPECPATH` and a `packaging/entry.py` path is untested, so the first build in the plan must confirm it [ASSUMED for those two substitutions].

URLs served by the frozen trial (200 each, from a scratch working directory, data on a scratch folder) [VERIFIED: ran]: `/api/health` (body `{"ok":true,"version":"0.2.0","license":"AGPL-3.0-or-later","source":...}`), `/overlay`, `/dashboard`, `/static/overlay.js`, `/static/dashboard.js`, `/static/fonts/bungee-400.woff2`, `/static/fonts/OFL-Bungee.txt`, `/api/themes`, `/themes/neon.css` (copied into the data folder on first run by `ensureThemes`), `/favicon.ico`, `/docs`, `/openapi.json`, a token-free `POST /api/events` from loopback, and a `/ws` connection whose first message is `hello`. Startup took 2.7 to 3.7 s to answer health. The working directory stayed empty and data appeared only in the data folder.

Build facts to carry into the plan:
- A warning `Hidden import "tzdata" not found!` appears and is harmless here [VERIFIED: ran, app worked].
- `setuptools` and an `opentelemetry_api-1.46.1.dist-info` folder are in the bundle without being asked for [VERIFIED: listing of `_internal`], so the notices cannot assume "only what requirements.txt names".
- The static OFL font licenses ship automatically inside `_internal/plinkathon/static/fonts/`. The longest relative path in the bundle is 62 characters (`_internal\plinkathon\static\fonts\OFL-AtkinsonHyperlegible.txt`), so extraction near the Windows path limit is not a concern [VERIFIED: ran].
- Native files in the bundle [VERIFIED: listing]: `python313.dll`, `python3.dll`, `libcrypto-3.dll`, `libssl-3.dll`, `libffi-8.dll`, `VCRUNTIME140.dll`, `VCRUNTIME140_1.dll`, `ucrtbase.dll`, 42 `api-ms-win-*` forwarder DLLs, stdlib extension modules (`_ssl`, `_hashlib`, `_decimal`, `_bz2`, `_lzma`, `pyexpat`, `unicodedata`, ...), and package extensions `_pydantic_core`, `watchfiles/_rust_notify`, `httptools` parsers, `websockets/speedups`, `yaml/_yaml`. The build Python reports `OpenSSL 3.0.19 27 Jan 2026` [VERIFIED: `ssl.OPENSSL_VERSION`].

### Pattern 6: Zip contents, SOURCE.txt and notices (REL-04)

Layout (Tier 2, log it): one top-level folder in the zip so "Extract here" in third-party tools does not spill files; the cost is a doubled folder name under Explorer's "Extract all" [ASSUMED].

```
plinkathon-v<version>-windows.zip
  plinkathon-v<version>-windows/        (or just plinkathon/)
    plinkathon.exe
    _internal/...
    LICENSE                             copy of the repo LICENSE (AGPL-3.0-or-later)
    SOURCE.txt
    THIRD_PARTY_NOTICES.txt
    START-HERE.txt                      how to start, keep the window open, SmartScreen, data folder
```

No `data` folder, no `.env`, no `.venv`, no `__pycache__` of the project in the zip; the smoke script checks the zip listing for these.

**SOURCE.txt** (rules): the repo URL comes from `sourceUrl` in `plinkathon/__init__.py` (`sourceUrl = "https://github.com/thezoid/plinkathon"` at line 6, read by the script, not retyped); the tag URL is `<sourceUrl>/tree/v<__version__>`; the commit is `git rev-parse HEAD`; record "working tree: clean or modified" from `git status --porcelain`. A build from a modified tree must say so, and a release build must refuse it (the zip is only Corresponding Source if the commit is exact). Phase 1 builds before any tag exists, so the file says the tag URL "will exist once published" in that case.

**THIRD_PARTY_NOTICES.txt** has three parts:
1. Python packages in the runtime closure, generated by `pip-licenses --with-license-files --with-notice-files --format=plain-vertical --no-license-path` restricted to the lock file's package names, excluding the PyInstaller toolchain (`pyinstaller`, `pyinstaller-hooks-contrib`, `altgraph`, `pefile`, `pywin32-ctypes`, `pip-licenses`, `prettytable`, `wcwidth`) but keeping `setuptools` and `certifi` (MPL-2.0, text ships) because they are in the bundle. The packages currently resolved are MIT, BSD-3-Clause, Apache-2.0, PSF-2.0 and MPL-2.0 [VERIFIED: `pip-licenses --format=csv` output]. No GPL or LGPL runtime package is present.
2. Python runtime and native libraries, hand-kept in `packaging/nativeNotices.txt`: the PSF license text is `LICENSE.txt` in the build Python's `sys.base_prefix` (33,861 bytes, exists [VERIFIED: ran]); OpenSSL 3.x (Apache-2.0), libffi, expat (both MIT-style), zlib and libmpdec are covered on the Python license page [CITED: https://docs.python.org/3/license.html]; bzip2 and xz license names are not on that page [ASSUMED]; `VCRUNTIME140*.dll` and `ucrtbase.dll` are Microsoft redistributables, obligations not checked [ASSUMED]. Native code inside wheels (pydantic-core's Rust crates, watchfiles' notify crate, httptools' llhttp, libyaml) is covered only by the one license file each wheel ships, so full crate-level notices are not available from the packages [ASSUMED].
3. Fonts: the two OFL files are already in the bundle; copy their text into the notices as well so a reader finds them in one place (they are listed in `pyproject.toml:11` `license-files = ["LICENSE", "plinkathon/static/fonts/OFL-*.txt"]`).

No tool generates part 2 [ASSUMED], so keep it as a short reviewed file and re-read it whenever the build Python's minor version changes.

### Anti-Patterns to Avoid

- **Checking `sys.frozen` anywhere but `paths.py`:** CONTEXT locks one module. `Path(__file__).parent` for static files and themes is identical frozen or not, so it needs no frozen branch.
- **Keeping `dataDir` as an import-time constant:** tests and the exe cannot set the environment before first use, and the exe cannot decide after the process has started.
- **Trusting `request.client` after uvicorn proxy handling:** use `proxy_headers=False` and a header rule; never treat the rewritten client address as evidence.
- **Parsing Host with `urlparse` or `urlsplit` for the trust decision:** userinfo and odd forms change what counts as the host (`127.0.0.1@evil.example` has host `evil.example`). Use one anchored regular expression.
- **A second secret list "just for the dashboard":** that is the bug being fixed. The dashboard consumes the server's list.
- **Smoke-testing the `dist` folder:** the artifact is the zip. Extract it to a scratch folder and run from there with Python off PATH.
- **Running the smoke test with the default port or default data folder:** use a free port and a scratch data folder, and redirect `LOCALAPPDATA` when testing the default branch.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
| :-- | :-- | :-- | :-- |
| Is this address loopback | String compare against a set of names | `ipaddress.ip_address(host).is_loopback`, with the IPv4-mapped unwrap | Covers `127.0.0.0/8` and `::1`, and rejects names like `testclient` by raising [VERIFIED: ran] |
| Host header matching | A parser built on `urlparse`, or a startswith check | One anchored case-insensitive regex for 127.0.0.1, localhost and `[::1]` with an optional port | Eight spoofed forms all rejected in the matrix [VERIFIED: ran] |
| Frozen import discovery | A hand-written `hiddenimports` list for uvicorn and websockets | `hook-uvicorn.py` and the other contrib hooks, plus passing the app object | The trial built and served without any hidden import [VERIFIED: ran] |
| Zip with correct separators | A custom zip writer | `Compress-Archive` (or `shutil.make_archive`) | Zero backslash entries in both shells [VERIFIED: ran] |
| Package license collection | Copying `LICENSE` files by hand | `pip-licenses` for packages, one reviewed file for the Python runtime and native libraries | Package list changes with every dependency bump |
| Free port for the smoke test | A fixed port | `[System.Net.Sockets.TcpListener]::new([System.Net.IPAddress]::Loopback, 0)`, read the port, stop the listener | Avoids clashes with a running streamer setup [ASSUMED for PowerShell 5.1 syntax, standard .NET API] |
| Secret detection | A list of field names | The schema's `secret` widget hint | The thing FND-02 asks for |

**Key insight:** every piece of this phase is a rule that must exist in one place (where data lives, who is local, what is secret, what the zip contains). Each hand-kept duplicate (the two secret lists, the import-time data folder, a spec that lists hidden imports) is a place where the packaged exe and the dev install can disagree.

## Runtime State Inventory

Not a rename or migration phase. One adjacent point: the exe's data folder is new state that did not exist before (no streamer has data in `%LOCALAPPDATA%\Plinkathon` yet), so there is nothing to migrate. Python-install users keep `./data`. The decision is one-way for later moves (CONTEXT), which is why the resolution order and the startup message are worth getting right now.

## Common Pitfalls

### Pitfall 1: `pytest` on PATH is not the project's pytest
**What goes wrong:** `rtk pytest -q` printed "No tests collected" here, while the project's venv runs 41 tests [VERIFIED: ran both].
**Why it happens:** the `pytest` on PATH is a global Python 3.14 install without fastapi, so test modules fail to import and the rtk filter reports nothing collected.
**How to avoid:** run `rtk .venv\Scripts\python.exe -m pytest -q` (about 2 s). Say so in every plan's verify step; CLAUDE.md's table lists `rtk pytest -q`, which is wrong on this machine unless the venv is activated.
**Warning signs:** "No tests collected" with exit code 0 or a collection error.

### Pitfall 2: Frozen app imports the app by string
**What goes wrong:** the exe starts, prints the dashboard line, then `Could not import module "plinkathon.app"` [VERIFIED: ran].
**How to avoid:** pass the object; keep the smoke check on `/api/health`.

### Pitfall 3: `X-Forwarded-For: 127.0.0.1` turns a remote caller into a local one
**What goes wrong:** with uvicorn defaults, a client-supplied header makes `request.client` read loopback and the token is skipped [VERIFIED: ran].
**How to avoid:** `proxy_headers=False` and the forwarded-header rule; test both `203.0.113.9` and `127.0.0.1` values.

### Pitfall 4: Strict check fails the test client in the wrong direction
**What goes wrong:** a new "plain local request works" test written with `TestClient(app)` passes the token or fails for the wrong reason, because the default peer is not loopback and the default Host is `testserver`.
**How to avoid:** use the `localClient` fixture (peer 127.0.0.1, Host 127.0.0.1:8777) for token-free cases, and assert the negative cases by changing one thing at a time (Host, Origin, one forwarded header) so each test names its cause.

### Pitfall 5: Empty or relative `PLINKATHON_DATA`
**What goes wrong:** an empty value yields the working directory; a relative value follows whatever directory the exe was started from [ASSUMED from `Path` semantics].
**How to avoid:** treat empty as unset, make relative values absolute once at startup, print the result.

### Pitfall 6: Dependency drift between the dev venv and the frozen build
**What goes wrong:** the frozen exe contains versions nobody tested (fastapi 0.166.0 plus two new transitive packages in the scratch venv versus 0.165.2 in the dev venv) [VERIFIED: both `pip list` outputs].
**How to avoid:** `packaging/requirements.lock` from `pip freeze` of a runtime-only venv, installed before the build tools; run the test suite in that same venv (it needs pytest, so install `requirements-dev.txt` for a test pass, then rebuild or freeze from a venv without it).

### Pitfall 7: Downloaded `run.ps1` is blocked by the default execution policy
**What goes wrong:** a `run.ps1` that carries the downloaded-file mark (Zone.Identifier, ZoneId 3), as files from a GitHub "Download ZIP" source archive do after Explorer extraction, fails in both shells with "is not digitally signed" under RemoteSigned [VERIFIED: ran, both shells, on a scratch clone with the stream added]. A `git clone` carries no such mark, which is why the fresh-clone check passes.
**How to avoid:** this is outside VER-05 (fresh clone) but belongs in the README: `run.bat` is the Windows start path for a downloaded source zip, or `Unblock-File .\run.ps1`. The release zip has no `.ps1` for streamers to run. Whether `run.bat` shows an "Open File - Security Warning" dialog from Explorer was not tested [ASSUMED].

### Pitfall 8: Launching Windows PowerShell 5.1 from PowerShell 7 or Git Bash breaks its modules
**What goes wrong:** with `PSModulePath` inherited from a PowerShell 7 parent, `powershell.exe` could not load `Microsoft.PowerShell.Security` (`Get-ExecutionPolicy` failed) [VERIFIED: ran]. This is a harness artifact, not a streamer problem, but any script that starts 5.1 from a test harness must remove `PSModulePath` for the child (the experiment did, and 5.1 then ran everything).

### Pitfall 9: `py -3` is the newest Python, not the tested one
**What goes wrong:** both run scripts created `.venv` with Python 3.14.4 on this PC (`py -3`), while the tests and the frozen build use 3.13. The app started and served health on 3.14 in all eight runs [VERIFIED: ran], but the 41 tests were not run on 3.14.
**How to avoid:** the build script asks for 3.13 explicitly (`py -3.13`). Leave the run scripts alone unless a dependency stops installing on the newest Python.

### Pitfall 10: Failure paths in `run.ps1` swallow native exit codes
**What goes wrong:** `run.ps1` never checks `$LASTEXITCODE`, so a failed `venv` creation can leave a half-made `.venv` and a later confusing error [ASSUMED from reading `run.ps1:13-21`; with no Python on PATH both scripts printed the "Python 3.10 or newer is required" message and left no `.venv` behind, VERIFIED: ran, 4 negative runs].
**How to avoid:** not in scope to rewrite; record in handoff as a known weakness if the owner wants it fixed.

## Code Examples

### Strict trust test matrix (pytest, shape)

```python
# tests/test_trust.py (sketch). localClient = TestClient(app, client=("127.0.0.1", 50000), base_url="http://127.0.0.1:8777")
import pytest

cases = [
    ({}, 200),                                          # plain local request still works
    ({"Host": "localhost:8777"}, 200),
    ({"Host": "[::1]:8777"}, 200),
    ({"Host": "evil.example"}, 401),                    # rebinding
    ({"Host": "127.0.0.1@evil.example"}, 401),
    ({"Origin": "null"}, 401),                          # sandboxed page or no-referrer form
    ({"X-Forwarded-For": "127.0.0.1"}, 401),
    ({"X-Forwarded-For": "203.0.113.9"}, 401),
    ({"Forwarded": "for=203.0.113.9"}, 401),
    ({"CF-Connecting-IP": "203.0.113.9"}, 401),
]

@pytest.mark.parametrize("headers,status", cases)
def testLocalTrust(localClient, headers, status):
    assert localClient.get("/api/settings", headers=headers).status_code == status
```

Add: the same requests with `localClient.authHeaders` return 200; a cross-site Origin still returns 403; `POST /api/widget/peek` with `Origin: null` returns 401 (the failing-first test); the default `client` fixture still gets 401 without a token; and a monkeypatch test that `main()` calls `uvicorn.run` with an app object and `proxy_headers=False`.

### Smoke script behavior (PowerShell 5.1 compatible, steps not code)

1. Resolve the zip (build it first with `-Build`), extract to a new scratch folder under `$env:TEMP`.
2. Pick a free loopback port with `TcpListener` on port 0.
3. Build the child's environment: `PLINKATHON_PORT`, `PLINKATHON_OPEN_BROWSER=0`, `PLINKATHON_DATA` to a scratch folder, and `PATH` with every entry that holds `python.exe` or `py.exe` removed (the Python-based experiment did exactly this and the exe started; `C:\Windows` holds `py.exe` and was dropped without harm [VERIFIED: ran]). Remove `PYTHONHOME` and `PYTHONPATH`.
4. `Start-Process -PassThru` the exe from a different working directory; poll `/api/health` up to about 30 s with `Invoke-WebRequest -UseBasicParsing` (5.1 needs the switch).
5. Assert: health JSON `ok` is true and `version` equals `plinkathon.__version__`; `/overlay` contains `id="board"` (present in `overlay.html` [VERIFIED: read]); `/static/overlay.js` is non-trivial and contains `const tuning` (present at `overlay.js:30` [VERIFIED: grep]); `/themes/neon.css` returns 200; the data folder holds `settings.json`; the working directory and the exe folder have no new `data` folder.
6. Second and third start for the default branch: unset `PLINKATHON_DATA`, set `LOCALAPPDATA` to a scratch folder, expect `<scratch>\Plinkathon\settings.json`; then create a `data` folder beside the exe and expect it to win. (These need the Phase 1 `paths.py` change, so they are written against the final behavior.)
7. Assert the zip listing holds `LICENSE`, `SOURCE.txt` (with the commit hash and the tag URL), `THIRD_PARTY_NOTICES.txt`, and no `data/` entry.
8. Stop only the process it started (`Stop-Process -Id`), and clean its scratch folders.

### Per-shell run script check (one result line per shell)

`packaging/checkRunScripts.ps1`: clone the committed HEAD of the repo into a scratch folder, change to a different working directory, start `run.ps1 -NoBrowser -Port <free>` and then `run.bat` (with `PLINKATHON_OPEN_BROWSER=0` and `PLINKATHON_PORT` set because `run.bat` has no switches), poll health, report whether data landed in the clone and nothing landed in the other directory, stop the process tree it started, and print one line such as `PowerShell 5.1.26100.9818 run.ps1 ok 5 s, run.bat ok 21 s`. Run it once from `powershell.exe` and once from `pwsh.exe`, and paste the lines into `docs/handoff.md`; a shell that is not installed is recorded as "not checked". Commit the script changes before running it, because a clone sees only committed files. Remove `PSModulePath` before launching 5.1 from anywhere but a plain 5.1 console.

## Experiment Log

All runs on this PC (Windows 11 Pro, build 26200), scratch folder outside the repo, spare ports 18777 to 18797, no process left listening afterwards.

| # | What was run | Result |
| :-- | :-- | :-- |
| E1 | In-process `TestClient` matrix (peer, Host, Origin, forwarded header) against `GET /api/settings`, `POST /api/widget/peek`, `POST /api/events` | Rebinding Host and `Origin: null` pass the current check; see Pattern 2 table |
| E2 | Body-bearing writes with `text/plain`, form, multipart, no content type, from a local peer with `Origin: null` | `PUT /api/settings` and `POST /api/events` returned 422 in all four; `POST /api/widget/peek` returned 200 |
| E3 | Live scratch instance (`python -m plinkathon`, `PLINKATHON_DATA` scratch, port 18777) with raw headers, default and `FORWARDED_ALLOW_IPS=*` | `X-Forwarded-For` rewrites `request.client` as described; `Forwarded`, `X-Real-IP`, `CF-Connecting-IP`, `Origin: null`, rebinding Host and a missing Host all still 200 |
| E4 | Prototype strict `isLocal` on a scratch FastAPI app through real uvicorn with `proxy_headers` on and off, 21 request shapes | Identical `local` verdicts in both modes; plain, localhost, uppercase and `[::1]` true, everything else false |
| E5 | Sentinel scan of every public route and `/ws` hello for secret values | No leak; `/api/themes` returns an absolute path |
| E6 | Schema walker prototype on `Settings` and a probe model | Finds the three secrets; handles nested, list, Optional, dict, top-level; strips them, keeps plain fields |
| E7 | Freeze unmodified `__main__` with PyInstaller 6.22.3 | Builds, fails at start with `Could not import module "plinkathon.app"` |
| E8 | Freeze with app object, spec with data files, console, no UPX | Serves 12 URLs, token-free POST, `/ws` hello; 2.7 to 3.7 s to ready; 33 MB folder, 17.3 MB zip; data only in `PLINKATHON_DATA`; works with Python entries removed from PATH |
| E9 | Frozen probe of `sys.frozen`, `sys.executable`, `sys._MEIPASS`, `__file__`, working directory, metadata | See Pattern 1 |
| E10 | Fresh `git clone`, `run.ps1` and `run.bat` started from another directory, Windows PowerShell 5.1 (5.1.26100.9818) and PowerShell 7.6.10, one clone with a space in its path, both script orders | 8 of 8 started (first run 21 to 25 s with venv and pip, later runs 4 to 6 s); data in the clone, nothing in the other directory; venv Python 3.14.4 |
| E11 | Same scripts with no Python or `py` entries on PATH, both shells | Both print "Python 3.10 or newer is required"; no `.venv` left behind |
| E12 | `run.ps1` carrying the downloaded-file stream, both shells | Blocked: "is not digitally signed" |
| E13 | `Compress-Archive` in 5.1 and 7 on the bundle | 123 entries each, no backslashes, 17.3 and 17.7 MB |

Not run, on purpose: the exe with `PLINKATHON_DATA` unset (the brief says to run the app only with a scratch data folder; the default-folder branch is tested through a redirected `LOCALAPPDATA` once `paths.py` exists), opening a browser, a clean machine, Defender and Smart App Control behavior.

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
| :-- | :-- | :-- | :-- |
| `uvicorn.run("module:app")` string import | Import and pass the object when freezing | n/a | Required for PyInstaller; also lets `main()` own the config |
| Trust the proxy-rewritten client address | `proxy_headers=False` plus explicit header rule | n/a | Removes an environment-dependent trust path |
| Hand-listed hidden imports for uvicorn | Contrib hook `collect_submodules('uvicorn')` | present in hooks-contrib 2026.11 | No list to maintain |
| `pip-licenses --with-license-file` | `--with-license-files`, `--with-notice-files` | pip-licenses 6.x | STACK.md's flag name is stale |

**Deprecated or outdated:** `starlette.testclient` with httpx prints a deprecation warning ("install `httpx2` instead") in this environment [VERIFIED: pytest warning]; it does not affect Phase 1 and is not a reason to change dependencies now.

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
| :-- | :-- | :-- | :-- |
| A1 | A real browser can reach `127.0.0.1` from a rebinding page today (Chrome's Local Network Access prompts may block it) | Pattern 2 | The fix is justified by the server-side facts either way; only the urgency changes |
| A2 | Tunnel products differ in which forwarded headers they add (SUMMARY.md says ngrok sends `X-Forwarded-For`); not tested | Pattern 2 | A tunnel sending none is only caught by the Host rule (a tunnel Host is not 127.0.0.1 or localhost, so it is caught, but only if the tunnel does not rewrite Host to localhost) |
| A3 | `Origin: null` is the correct decision value for all sandbox cases; an unusual client that omits Origin entirely is treated as same-origin | Pattern 2 | A non-browser client is unaffected; a browser quirk could leave a gap, covered by the Host and token rules |
| A4 | `ipv4_mapped` unwrap behaves on Python 3.10 and 3.11 (only 3.12 and 3.13 checked) | Pattern 2 | Mapped-loopback peers only occur if the server binds `::`; default bind is IPv4 |
| A5 | Empty or relative `PLINKATHON_DATA` behavior (reasoned from `Path` semantics) | Pattern 1, Pitfall 5 | A test in `test_paths.py` settles it in seconds |
| A6 | `webbrowser.open` works inside the frozen exe | Pattern 4 | The owner sees no browser on start; the printed URL still works |
| A7 | A pause-on-error wrapper is wanted by streamers | Pattern 4 | Cosmetic; the exe still works |
| A8 | `multiprocessing.freeze_support()` is not needed | Pattern 4 | The exe would spawn copies of itself if something used multiprocessing; the smoke test would show it |
| A9 | QuickEdit selection can pause the console program | Pattern 4 | Wording in START-HERE.txt only |
| A10 | `SPECPATH` and an entry path under `packaging/` work as written in the spec | Pattern 5 | First build fails fast; fix the paths |
| A11 | Explorer "Extract all" doubles the folder name when the zip has a top folder | Pattern 6 | Cosmetic |
| A12 | bzip2 and xz license names, Microsoft redistributable obligations, Rust crate notices inside wheels | Pattern 6 | Notices file slightly incomplete; owner review before Phase 8 |
| A13 | No tool generates the Python runtime part of the notices | Pattern 6 | A tool may exist and save the hand-kept file |
| A14 | `run.ps1` and `run.bat` behavior on a machine with a `py` launcher but no installed Python (cannot be set up here) | Pitfall 10 | A confusing error instead of the friendly message |
| A15 | Smart App Control registry value 0 means off; Defender real-time protection reads as disabled here, so Defender behavior is not exercised on this PC | Environment Availability | "Works on this PC" says nothing about a default Windows 11 install; the roadmap already says a clean machine is not claimed |
| A16 | `x-secretPaths` as the key name | Pattern 3 | Cosmetic |

## Open Questions (RESOLVED)

1. **Output `headers` and `url` can carry credentials and are not treated as secrets (Tier 3 per CLAUDE.md: security defect adjacent to the scope).**
   - What we know: the export keeps them, the toast says the export has no secrets, the defaults endpoint is unaffected (it returns no targets).
   - What is unclear: whether the owner wants them stripped on export (and how import should treat targets without headers), masked in the form, or left as a documented limit.
   - Recommendation: put the choice in the one batched Tier 3 question. Preferred option: let the walker also honor a `secret: true` marker, mark `OutputTarget.headers`, strip it on export and defaults, and change the toast to say so. Phase 1 stays correct for FND-02 either way, because the requirement says "marked secret".
   - **RESOLVED:** owner decision, 01-CONTEXT.md, Settings export. Built in plan 01-02.

2. **PyInstaller's license (GPLv2-or-later with a distribution exception) falls under the global "copyleft dependency is Tier 3" rule, though CONTEXT locks the tool.**
   - Recommendation: record the license in the plan and in `docs/decisions.md`, and include a one-line confirmation in the same Tier 3 batch. It is a build-time tool, never installed by `pyproject.toml`, and its exception explicitly allows non-free output [VERIFIED: METADATA License field].
   - **RESOLVED:** approved by the owner as a build-time tool, 01-CONTEXT.md, Build tool license. Recorded in plan 01-05.

3. **SUS verdicts versus "no mid-plan human-verify".**
   - Recommendation: no checkpoint; pin exact versions and keep the audit table in the plan (see the Package Legitimacy Audit).
   - **RESOLVED:** no checkpoint, exact versions pinned in plan 01-04.

4. **`/api/themes` returns an absolute folder path to anyone.** Recommend `requireAuth` or a relative label, Tier 2, one test.
   - **RESOLVED:** `requireAuth` on the route, plan 01-02.

5. **Exe icon and Windows version resource.** Cheap (the spec can generate a version file from `__version__`) and SignPath later asks for product name and version metadata; not required by any Phase 1 criterion. Recommend a last, optional task.
   - **RESOLVED:** left out of this phase.

6. **Python 3.14 in the run scripts.** All starts worked on 3.14.4. Decide whether CI should add a 3.14 test leg; not a Phase 1 task.
   - **RESOLVED:** not a Phase 1 task. Decide with the CI files in Phase 8.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
| :-- | :-- | :-- | :-- | :-- |
| Python (project venv) | tests, dev run | yes | 3.13.13 | none needed |
| `py` launcher | run scripts, build venv | yes | 3.14.4 default, 3.13.13 and 3.12.10 also listed | none needed |
| Windows PowerShell 5.1 | VER-05 | yes | 5.1.26100.9818 | none |
| PowerShell 7 | VER-05 | yes | 7.6.10 at the standard install path | record "not checked" if absent elsewhere |
| PyInstaller | REL-02 | not in repo venv, installed in a scratch venv | 6.22.3 | none |
| Network access to PyPI | build venv, lock | yes | n/a | none |
| Node.js | optional JS check | yes | 24.19.0 | Playwright script |
| Playwright with Chromium | dashboard export check | yes (system Python module, browsers installed) | not queried | skip, manual check recorded as not run |
| git | SOURCE.txt, fresh-clone check | yes | n/a | none |
| Smart App Control | clean-machine claim | off here (registry value 0) | n/a | the roadmap already does not claim it |
| Windows Defender real-time protection | AV behavior | reads as disabled on this PC | n/a | no AV claim can be made from this PC |
| Docker | not needed in Phase 1 | not queried | n/a | Docker keeps working by design (non-loopback peers need the token) |

**Missing dependencies with no fallback:** none.
**Missing dependencies with fallback:** none blocking.

## Validation Architecture

### Test Framework

| Property | Value |
| :-- | :-- |
| Framework | pytest 9.2.0 (project venv), `testpaths = ["tests"]` in `pyproject.toml` |
| Config file | `pyproject.toml` `[tool.pytest.ini_options]` |
| Quick run command | `rtk .venv\Scripts\python.exe -m pytest -q` (about 2 s, 41 tests today) |
| Full suite command | same, plus `packaging\smokeTest.ps1 -Build` for the frozen build (build 25 to 35 s, start under 4 s) |

Use the venv interpreter explicitly: the `pytest` on PATH is a different Python and collects nothing (Pitfall 1).

### Phase Requirements to Test Map

| Req ID | Behavior | Test Type | Automated Command | File Exists? |
| :-- | :-- | :-- | :-- | :-- |
| FND-01 | Resolution order: env wins, empty env ignored, frozen with `data` beside exe, frozen without it (`LOCALAPPDATA`), frozen without `LOCALAPPDATA`, not frozen uses cwd `data` | unit | `.venv\Scripts\python.exe -m pytest tests/test_paths.py -q` | no, Wave 0 |
| FND-01 | `Engine()` and `SettingsStore()` read the folder lazily (set env after import, then construct) | unit | same file | no, Wave 0 |
| FND-01 | Exe writes settings only under the resolved folder; default branch via redirected `LOCALAPPDATA`; `data` beside exe wins; env wins | smoke | `powershell -NoProfile -File packaging\smokeTest.ps1` | no, Wave 0 |
| FND-01 | `run.ps1` and `run.bat` keep data in the clone from another directory | script check | `powershell -File packaging\checkRunScripts.ps1` and `pwsh -File packaging\checkRunScripts.ps1` | no, Wave 0 |
| FND-02 | `secretPaths()` returns the three known paths; throwaway model with nested, list and Optional secrets is stripped | unit | `... pytest tests/test_secrets.py -q` | no, Wave 0 |
| FND-02 | `/api/settings/defaults` has none of `secretPaths()`; schema response `x-secretPaths` equals the server list | API | same file | no, Wave 0 |
| FND-02 | Dashboard export lacks secrets (including a probe secret in a list item) | scripted browser check, recorded once | Playwright script against a scratch instance | no, Wave 0 (not part of the quick suite) |
| FND-03 | Trust matrix (Pattern 2 table), `Origin: null` peek returns 401, cross-site 403 unchanged, plain local 200, token still works, default client 401 | API | `... pytest tests/test_trust.py -q` | no, Wave 0 |
| FND-03 | `main()` passes an app object and `proxy_headers=False` | unit (monkeypatch `uvicorn.run`) | `... pytest tests/test_trust.py -k main -q` | no, Wave 0 |
| VER-05 | Fresh clone starts in each installed shell | script check | as above, results pasted into `docs/handoff.md` | no, Wave 0 |
| REL-02 | Extracted zip starts with Python off PATH, serves `/api/health`, `/overlay`, `/static/overlay.js` | smoke | `packaging\smokeTest.ps1` | no, Wave 0 |
| REL-04 | Zip lists `LICENSE`, `SOURCE.txt` (commit and tag URL), `THIRD_PARTY_NOTICES.txt`, no `data/` | smoke | same script | no, Wave 0 |

### Sampling Rate

- **Per task commit:** the quick pytest command (2 s).
- **Per wave merge:** quick pytest plus `smokeTest.ps1` once packaging exists.
- **Phase gate:** full pytest green, smoke green on the final zip, run script lines for both shells in `docs/handoff.md`, em dash grep clean, `docs/` and `README.md` updated.

### Wave 0 Gaps

- [ ] `tests/test_trust.py` and a `localClient` fixture in `tests/conftest.py` (FND-03)
- [ ] `tests/test_paths.py` (FND-01)
- [ ] `tests/test_secrets.py` (FND-02)
- [ ] `packaging/` files: `entry.py`, `plinkathon.spec`, `build.ps1`, `smokeTest.ps1`, `checkRunScripts.ps1`, `requirements.lock`, `nativeNotices.txt` (REL-02, REL-04, VER-05)
- [ ] No framework install needed; PyInstaller and pip-licenses go in the build venv only

## Security Domain

`security_enforcement` is enabled and ASVS level 1 per `.planning/config.json`.

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
| :-- | :-- | :-- |
| V2 Authentication | yes (API token) | existing `hmac.compare_digest` token check, unchanged |
| V3 Session Management | no | no sessions or cookies |
| V4 Access Control | yes | strict `isLocal`, `requireAuth` on every write, `checkOrigin` for cross-site |
| V5 Input Validation | yes | anchored regex for Host, `ipaddress` for the peer, existing Pydantic models |
| V6 Cryptography | no new use | token comparison stays `hmac.compare_digest`; nothing hand-rolled added |
| V8 Data Protection | yes | schema-derived secret stripping in exports and defaults; no secrets on public routes (sentinel scan) |
| V14 Configuration and build | yes | pinned lock file for the frozen build, no UPX, license and source notices, `proxy_headers=False` |

### Known Threat Patterns for this stack

| Pattern | STRIDE | Standard Mitigation |
| :-- | :-- | :-- |
| DNS rebinding reads the token through `GET /api/settings` | Spoofing, Information disclosure | Host literal check for token-free trust, token otherwise |
| Cross-site blind write through `Origin: null` (`/api/widget/peek`) | Tampering | `Origin: null` is never local; tokens still pass |
| Tunnel or proxy makes internet traffic look local | Spoofing, Elevation of privilege | Forwarded-header rule plus `proxy_headers=False`; README states "Trust this PC" does not apply behind a proxy |
| Client-supplied `X-Forwarded-For: 127.0.0.1` | Spoofing | Same as above [VERIFIED: ran] |
| Secrets in a shared settings export | Information disclosure | One schema-derived list used by server and dashboard; Open Question 1 for output headers |
| Absolute path with user name from a public route | Information disclosure | `/api/themes` behind auth or relative label |
| Unpinned or drifting dependencies in the shipped exe | Tampering | `requirements.lock`, exact PyInstaller and pip-licenses versions |
| Unsigned exe warnings and Smart App Control blocks | n/a (distribution risk) | The Python install stays supported; README and START-HERE.txt explain; signing is deferred (REL-06) |
| Zip carrying user data or secrets | Information disclosure | Smoke script asserts no `data/` and no `settings.json` in the zip |

## Sources

### Primary (HIGH confidence)
- Project files read this session at the cited lines: `plinkathon/security.py`, `config.py`, `engine.py`, `app.py`, `__main__.py`, `__init__.py`, `static/dashboard.js`, `static/overlay.html`, `run.ps1`, `run.bat`, `run.sh`, `pyproject.toml`, `tests/conftest.py`, `tests/test_api.py`, `.gitattributes`, `Dockerfile`, `docker-compose.yml`, `.planning/*` and `.planning/research/*`.
- Installed sources read: uvicorn 0.56.0 `config.py` (proxy defaults, lines 224 and 360-364), `server.py` (`SIGBREAK` handled, line 50), starlette 1.10.0 `testclient.py` (constructor, lines 448 and 456), PyInstaller 6.22.3 `build_main.py` (SPECPATH, line 1189), `hook-uvicorn.py`, package metadata for PyInstaller, hooks-contrib and pip-licenses.
- Runs listed in the Experiment Log.

### Secondary (MEDIUM confidence)
- https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Origin (cases where Origin is null) [CITED]
- https://docs.python.org/3/license.html (licenses of incorporated software: OpenSSL, expat, libffi, zlib, libmpdec) [CITED]
- `.planning/research/SUMMARY.md`, `STACK.md`, `ARCHITECTURE.md`, `PITFALLS.md` (project research; SUMMARY wins where they differ)

### Tertiary (LOW confidence)
- Reasoned items listed in the Assumptions Log (A1 to A16).

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH, PyInstaller 6.22.3 built and ran this app on Python 3.13.13; versions read from the registry and installed metadata.
- Architecture: HIGH for trust, paths, secrets and the frozen entry (each prototyped and run); MEDIUM for zip layout and notices (design, not yet built end to end).
- Pitfalls: HIGH for those marked verified, MEDIUM for the console and notice items marked assumed.

**Research date:** 2026-12-08
**Valid until:** 2026-12-22 for version numbers (PyInstaller and hooks-contrib release often), 2027-01-07 for the rest
