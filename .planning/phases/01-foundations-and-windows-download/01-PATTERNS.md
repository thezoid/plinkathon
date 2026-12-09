# Phase 1: Foundations and Windows download - Pattern Map

**Mapped:** 2026-12-08
**Files analyzed:** 20 (7 new source or script files, 3 new test files, 1 new packaging data file, 9 modified)
**Analogs found:** 17 / 20 (3 have no in-repo analog; use RESEARCH.md)

All analog paths below were checked with `git ls-files` and are tracked source. No gitignored mirror paths are used. The repo has no `packaging/` folder yet.

## File Classification

| New or modified file | Role | Data flow | Closest analog | Match quality |
| :-- | :-- | :-- | :-- | :-- |
| `plinkathon/paths.py` (new) | utility | transform | `plinkathon/config.py` lines 29 and 414-418 (the code it replaces) | role-match |
| `plinkathon/security.py` (modify `isLocal`) | middleware | request-response | itself, lines 20-24 and 34-37 | exact |
| `plinkathon/config.py` (modify) | config | transform | itself, lines 29, 405-412, 424 | exact |
| `plinkathon/engine.py` (modify, line 22 and 43) | service | CRUD (file I/O) | itself | exact |
| `plinkathon/app.py` (modify schema route, optional themes auth) | route | request-response | itself, lines 100-109 | exact |
| `plinkathon/__main__.py` (modify) | entry point | request-response (server start) | itself, lines 17-23 | exact |
| `plinkathon/static/dashboard.js` (modify `secretFields`, `stripSecrets`) | component | transform | itself, line 9 and lines 127-131 | exact |
| `tests/conftest.py` (add `localClient`) | test fixture | request-response | `client` fixture, lines 27-42 | exact |
| `tests/test_trust.py` (new) | test | request-response | `tests/test_api.py` lines 30-40 | exact |
| `tests/test_paths.py` (new) | test | transform | `tests/test_core.py` (pure logic style, `FakeClock` at line 170) | role-match |
| `tests/test_secrets.py` (new) | test | transform | `tests/test_api.py` plus `tests/test_core.py` | role-match |
| `packaging/entry.py` (new) | entry point | request-response | `plinkathon/__main__.py` lines 26-27 | role-match |
| `packaging/plinkathon.spec` (new) | config | batch | none in repo | no analog |
| `packaging/build.ps1` (new) | script | batch | `run.ps1` | role-match |
| `packaging/smokeTest.ps1` (new) | script | request-response | `run.ps1` (PowerShell 5.1 style only) | partial |
| `packaging/checkRunScripts.ps1` (new) | script | batch | `run.ps1` and `run.bat` | partial |
| `packaging/requirements.lock` (new) | config | batch | `requirements.txt` | role-match |
| `packaging/nativeNotices.txt` (new) | docs | static | `plinkathon/static/fonts/OFL-*.txt` (license text shipped as is) | partial |
| `run.ps1`, `run.bat`, `run.sh` (verify only, no change expected) | script | batch | themselves | exact |
| `README.md`, `docs/handoff.md`, `docs/architecture.md` (update) | docs | static | existing docs | exact |

## Pattern Assignments

### `plinkathon/security.py` (middleware, request-response): strict `isLocal`

**Analog:** itself. Keep the file shape, replace one function, add two module constants.

**Current imports and constant** (lines 13-24), extend with `ipaddress` and `re` (stdlib only):
```python
from __future__ import annotations

import hmac
from urllib.parse import urlparse

from fastapi import HTTPException, Request

localHosts = {"127.0.0.1", "::1", "localhost"}


def isLocal(request: Request) -> bool:
    return bool(request.client) and request.client.host in localHosts
```

**Keep unchanged** (the guard chain that calls `isLocal`, lines 46-52). `checkOrigin` still runs first, so `Origin: http://evil.example` stays 403; only token-free trust is tightened:
```python
async def requireAuth(request: Request) -> None:
    checkOrigin(request)
    cfg = request.app.state.engine.settings.access
    if cfg.allowLocalWithoutToken and isLocal(request):
        return
    if not tokenMatches(request):
        raise HTTPException(401, "Missing or wrong API token. Find it in the dashboard under API access.")
```

**Replacement body:** copy the `isLoopbackAddress` plus `isLocal` design from RESEARCH.md Pattern 2 (lines 276-305): loopback peer via `ipaddress`, one anchored Host regex, reject `Origin: null`, reject any header in the `forwardedHeaders` set. Do not parse Host with `urlparse`. Error text style stays: say what happened and what to do. Update the module docstring bullet "Requests from this PC can skip the token" to describe the four conditions.

---

### `plinkathon/__main__.py` (entry point): app object, `proxy_headers=False`, data folder message

**Analog:** itself (lines 10-27).

**Current core** to modify:
```python
def main() -> None:
    host = os.environ.get("PLINKATHON_HOST", "127.0.0.1")
    port = int(os.environ.get("PLINKATHON_PORT", "8777"))
    print(f"[plinkathon] dashboard: http://127.0.0.1:{port}/dashboard   overlay: http://127.0.0.1:{port}/overlay")
    if os.environ.get("PLINKATHON_OPEN_BROWSER", "1") == "1" and host in ("127.0.0.1", "localhost"):
        threading.Timer(1.5, webbrowser.open, args=[f"http://127.0.0.1:{port}/dashboard"]).start()
    uvicorn.run("plinkathon.app:app", host=host, port=port, log_level="warning")
```

Changes (design in RESEARCH.md Pattern 4): import `app` inside `main()` and pass the object (`uvicorn.run(app, ..., proxy_headers=False)`); keep the browser timer and env var names exactly; print the folder and reason from `paths.resolveDataDir`; probe writability before starting uvicorn; when frozen, catch failure, print what to do, wait for Enter. Update the docstring line `PLINKATHON_DATA  default ./data` to describe the new order. Keep the SPDX first line. The existing `if __name__ == "__main__": main()` tail stays.

---

### `plinkathon/config.py` (config): lazy data folder and schema-derived secrets

**Analog:** itself.

**Import-time binding to remove** (line 29), plus the default in `SettingsStore` (line 424):
```python
dataDir = Path(os.environ.get("PLINKATHON_DATA", Path.cwd() / "data"))
...
        self.path = path or dataDir / "settings.json"
```
Replace both with a call into `paths.dataDir()` made at construction time, not at import. Same change in `plinkathon/engine.py`: line 22 imports `dataDir` from `.config` and line 43 reads `self.root = root or dataDir`; change to `root or paths.dataDir()` and drop the name from the import. Tests already pass `tmp_path` as the root, so they are unaffected.

**Hand-kept secret list to replace** (lines 405-412):
```python
secretPaths = [("outputs", "signingSecret"), ("obs", "password"), ("access", "apiToken")]


def withoutSecrets(data: dict) -> dict:
    clean = json.loads(json.dumps(data))
    for section, key in secretPaths:
        clean.get(section, {}).pop(key, None)
    return clean
```
Replace with the `secretPaths(model=None)` schema walker from RESEARCH.md Pattern 3 (lines 340-365). It keys off the existing hint helper at lines 32-33 (`widget("secret")` returns `{"widget": "secret", ...}`). `withoutSecrets(data, model=None)` must take the model so a test can pass its own. Note `secretPaths` changes from a list to a function; grep for every user of the name (`app.py` imports `withoutSecrets`; `dashboard.js` has its own copy). Keep `atomicWriteJson` (lines 415-419) untouched, it is the reusable write pattern.

---

### `plinkathon/app.py` (route, request-response)

**Analog:** itself, lines 100-109.
```python
@app.get("/api/settings/schema", tags=["settings"])
async def getSchema():
    return Settings.model_json_schema()


@app.get("/api/settings/defaults", tags=["settings"])
async def getDefaults():
    """Factory settings, minus generated secrets. Used by Reset tab to defaults."""
    return withoutSecrets(Settings().model_dump())
```
Change `getSchema` to return `{**Settings.model_json_schema(), "x-secretPaths": secretPaths()}`. `getDefaults` needs no edit if `withoutSecrets` keeps its signature. Optional Tier 2: put `/api/themes` behind `Depends(requireAuth)` using the same dependency style the other protected routes in this file use (find one with `grep -n "requireAuth" plinkathon/app.py` before copying). The startup print at `app.py:32` (`[plinkathon] v... ready. Settings and API token live in {engine.root}`) is the line to extend with the reason if `main()` does not already print it. `staticDir = Path(__file__).parent / "static"` (line 23) already works frozen; add no frozen branch.

---

### `plinkathon/paths.py` (utility, transform), new

**Analog:** the two code sites in `config.py` it replaces (role-match only; no existing path-resolution module). Use the design sketch in RESEARCH.md Pattern 1 (lines 213-240) verbatim as the starting point: `isFrozen`, pure `resolveDataDir(env, frozen, exePath, cwd) -> (Path, reason)`, thin `dataDir()`.

Conventions to copy from the repo: SPDX first line, a one-line module docstring (see `security.py` lines 1-11 style), camelCase names, single lowercase word module name, no em dashes. Empty `PLINKATHON_DATA` counts as unset; relative values become absolute. This is the only file allowed to read `sys.frozen`.

---

### `plinkathon/static/dashboard.js` (component, transform)

**Analog:** itself. Current duplicate list and strip (line 9 and lines 127-131):
```js
const secretFields = { outputs: ["signingSecret"], obs: ["password"], access: ["apiToken"] };

function stripSecrets(data) {
  const out = clone(data);
  for (const [section, keys] of Object.entries(secretFields)) keys.forEach((k) => out[section] && delete out[section][k]);
  return out;
}
```
Replace both with a short path stripper reading `ui.schema["x-secretPaths"]` (the schema is already held as `ui.schema`; `dashboard.js:383` uses `ui.schema.properties[section]`). Path segment `*` means "every element of an array or every value of an object". Keep using the existing `clone` helper. The caller (`exportSettings`, lines 806-813) needs no change. Plain JS, no frameworks, no CDN (CLAUDE.md); the dashboard may use modern syntax. No JS test runner exists: verify once with a Playwright script on a scratch instance and record it, add no dev dependency.

---

### `tests/conftest.py` (test fixture): add `localClient`

**Analog:** the `client` fixture, lines 27-42.
```python
@pytest.fixture
def client(tmp_path, receiver):
    transport = httpx.MockTransport(receiver.handler)

    def factory():
        engine = Engine(tmp_path, transport=transport)
        engine.store.settings.animation.autoHide = False  # most tests don't care about entrances
        engine.presence = "shown"
        return engine

    app.state.engineFactory = factory
    with TestClient(app) as testClient:
        testClient.engine = app.state.engine
        testClient.token = app.state.engine.settings.access.apiToken
        testClient.authHeaders = {"Authorization": f"Bearer {testClient.token}"}
        yield testClient
```
Add `localClient` beside it with the same factory and the same attached attributes, but `TestClient(app, client=("127.0.0.1", 50000), base_url="http://127.0.0.1:8777")`. Do not enter two TestClient contexts in one test (each entry runs the lifespan and replaces `app.state.engine`); the two fixtures must not be requested together. Consider factoring the shared `factory` into a helper only if the duplication is more than the lines above (DRY, but no new abstraction for two uses).

---

### `tests/test_trust.py` (test, request-response), new

**Analog:** `tests/test_api.py` lines 30-40 (naming `testXxx` camelCase, no class wrapper, one assertion theme per function, `client.authHeaders` for the token cases).
```python
def testWritesNeedToken(client):
    # TestClient is not 127.0.0.1, so it behaves like another machine
    assert client.post("/api/events", json={"type": "sub"}).status_code == 401
    assert client.get("/api/settings").status_code == 401
    assert client.post("/api/events", headers=client.authHeaders, json={"type": "sub"}).status_code == 200


def testCrossSiteBlocked(client):
    resp = client.post("/api/events", headers={**client.authHeaders, "Origin": "https://evil.example"}, json={"type": "sub"})
    assert resp.status_code == 403
```
Cases to write (from the RESEARCH.md matrix, one changed factor per test so each names its cause): plain loopback with Host 127.0.0.1, localhost and `[::1]` returns 200; Host `evil.example`; spoofed hosts `127.0.0.1.evil.example`, `127.0.0.1@evil.example`, `localhost.`; `Origin: null` (write the failing test first against `POST /api/widget/peek?seconds=600`, which returns 200 today); each forwarded header in `forwardedHeaders` with values `203.0.113.9` and `127.0.0.1`; and the same requests with a valid token still succeed. Default `client` fixture stays the "another machine" case. Docker is the reason these must stay token-required.

---

### `tests/test_paths.py` (test, transform), new

**Analog:** `tests/test_core.py` style (pure functions, no app; seeded and injected inputs like `random.Random(1)` at lines 15-20 and `FakeClock` at line 170). Test `resolveDataDir` as a pure function with a plain dict for `env`: override wins, empty override counts as unset, frozen with `data` beside the exe (use `tmp_path`), frozen with `LOCALAPPDATA`, frozen without `LOCALAPPDATA`, not frozen uses `cwd/data`, relative override becomes absolute. No monkeypatching of `sys.frozen` needed because `frozen` is a parameter.

---

### `tests/test_secrets.py` (test, transform), new

**Analog:** `tests/test_api.py` for the endpoint checks; plain functions for the walker. Tests to write are listed in RESEARCH.md Pattern 3 (a) to (d): `secretPaths()` returns the three known paths; `withoutSecrets` on a throwaway pydantic model with nested, list and Optional secrets strips all; `/api/settings/defaults` contains none of `secretPaths()`; schema response `x-secretPaths` equals `secretPaths()`. Define the throwaway model inside the test file using `Field(json_schema_extra=widget("secret"))` as `config.py` does.

---

### `packaging/entry.py` (entry point), new

**Analog:** `plinkathon/__main__.py` tail. Two lines after the SPDX header: `from plinkathon.__main__ import main` and `main()`. The frozen pause-on-failure wrapper lives in `main()`, not here.

---

### `packaging/build.ps1`, `smokeTest.ps1`, `checkRunScripts.ps1` (scripts, batch)

**Analog:** `run.ps1` (tracked). Copy these conventions:

**Header, params, strict errors, working directory** (lines 1-11):
```powershell
# SPDX-License-Identifier: AGPL-3.0-or-later
# Plinkathon for Windows PowerShell. ...
param(
  [int]$Port = 8777,
  [switch]$NoBrowser
)
$ErrorActionPreference = "Stop"
Set-Location -Path $PSScriptRoot
```

**5.1-safe idioms** (lines 15-20 and 25): `Get-Command ... -ErrorAction SilentlyContinue`, `& $launcher.Source -3 -m venv .venv`, and `if (...) { "0" } else { "1" }` as an expression (no `??`, no `?:`). Env vars are set with `$env:NAME = "value"` before launching the child.

Differences to apply: the build script asks for `py -3.13` explicitly (not `-3`), and unlike `run.ps1` it must check `$LASTEXITCODE` after each native call. Resolve the repo root as the parent of `$PSScriptRoot` since these live in `packaging/`. `smokeTest.ps1`: free port via `[System.Net.Sockets.TcpListener]::new([System.Net.IPAddress]::Loopback, 0)`, scratch data folder, redirected `LOCALAPPDATA`, Python off PATH, stop only its own process with a plain terminate. `build.ps1` reads `sourceUrl` and `__version__` from `plinkathon/__init__.py` rather than retyping them.

---

### `packaging/requirements.lock` (config)

**Analog:** `requirements.txt` (runtime list; `requirements-dev.txt` for dev). Produce by `pip freeze` from a runtime-only venv, before build tools are installed. Pins are exact.

---

### `packaging/nativeNotices.txt`

**Analog (partial):** the OFL license files under `plinkathon/static/fonts/OFL-*.txt`, which ship as verbatim license text. Hand-kept, reviewed, no em dashes.

---

### Run scripts (`run.ps1`, `run.bat`, `run.sh`): verify only

Both Windows scripts already change into their own folder (`run.ps1:11` `Set-Location -Path $PSScriptRoot`, `run.bat:4` `cd /d "%~dp0"`), so the project `data` folder lands in the clone from any working directory. No edit is expected for FND-01. Do not add a second place that knows the data folder rule. VER-05 is a recorded check via `packaging/checkRunScripts.ps1`, results go in `docs/handoff.md`.

## Shared Patterns

### SPDX header and house style
**Source:** every file, first line, e.g. `plinkathon/security.py` line 1.
**Apply to:** all new `.py`, `.ps1`, `.spec` files, in their own comment syntax (`#` for Python and PowerShell, `rem` for `.bat`). camelCase for functions and variables, PascalCase classes, single lowercase word module names, no em dashes, no horizontal rules.

### Auth and origin guard
**Source:** `plinkathon/security.py` lines 34-58 (`checkOrigin`, `requireAuth`, `requireToken`).
**Apply to:** any new or newly protected route (optional `/api/themes`). Writes use `requireAuth`, GET hooks `requireToken`. Do not duplicate trust logic outside `isLocal`.

### Atomic JSON persistence
**Source:** `plinkathon/config.py` `atomicWriteJson` (lines 415-419).
**Apply to:** nothing new is persisted this phase; reuse it if the writability probe or any state file needs writing.

### Test style
**Source:** `tests/test_api.py` and `tests/conftest.py`.
**Apply to:** all new tests: plain `testCamelCase` functions, fixtures from `conftest.py`, `httpx.MockTransport` for downstream systems, `tmp_path` for the data root.
**Run command on this machine:** `rtk .venv\Scripts\python.exe -m pytest -q` (the `pytest` on PATH is not the project's, RESEARCH.md Pitfall 1).

### Single source of truth
**Apply to:** data folder rule lives only in `paths.py`; secret list derived only from the schema hint, consumed by server and dashboard; trust rule only in `isLocal`.

## No Analog Found

| File | Role | Data flow | Reason |
| :-- | :-- | :-- | :-- |
| `packaging/plinkathon.spec` | config | batch | No build tooling exists. Use RESEARCH.md Pattern 5 (lines 401-415); confirm the `SPECPATH` and `packaging/entry.py` substitutions on the first build. |
| `packaging/smokeTest.ps1` | script | request-response | Only `run.ps1` conventions carry over; the HTTP checks and process handling follow RESEARCH.md Pattern 4 and the Validation Architecture section. |
| `SOURCE.txt`, `THIRD_PARTY_NOTICES.txt`, `START-HERE.txt` (generated by `build.ps1`) | docs | batch | Nothing generates release docs yet. Follow RESEARCH.md Pattern 6. |

## Metadata

**Analog search scope:** `plinkathon/`, `tests/`, repo root scripts, `plinkathon/static/dashboard.js`
**Files read:** security.py, `__main__.py`, conftest.py, run.ps1, run.bat, selected ranges of config.py, app.py, test_api.py, dashboard.js
**Not read in full:** the last 235 lines of 01-RESEARCH.md (past line 523, includes the Validation Architecture); planner should read it for smoke script details.
**Pattern extraction date:** 2026-12-08
