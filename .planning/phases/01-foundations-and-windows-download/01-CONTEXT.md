# Phase 1: Foundations and Windows download - Context

**Gathered:** 2026-12-08
**Status:** Ready for planning

<domain>
## Phase Boundary

However Plinkathon is started on Windows (unzipped exe, `run.bat`, `run.ps1`), it finds its files, keeps its data in a predictable folder, never mistakes a tunnel or a hostile web page for this PC, and runs from a zip without Python. Publishing releases is Phase 8. This phase builds the zip locally.

</domain>

<decisions>
## Implementation Decisions

### Local trust
- Token-free access needs all of: a loopback client address, a Host of 127.0.0.1, localhost or ::1, no forwarded or proxy headers, and no `Origin: null`. Anything else needs the token, even with "Trust this PC" on. Normal dashboard and Streamer.bot use stays unchanged. **Reversibility:** costly: streamers' tools and tunnels come to depend on what is trusted

### Exe data folder
- The exe uses `PLINKATHON_DATA` if set, then a `data` folder next to the exe if one exists, then `%LOCALAPPDATA%\Plinkathon`. **Reversibility:** one-way: moving it later needs a migration of streamers' settings, queue and results
- The Python install keeps using the project's `data` folder through `run.ps1`, `run.bat` and `run.sh`

### Settings export
- Export leaves out output header values. Header names may stay so the streamer knows what to fill in again. The export message says URLs are included and may hold keys. Import must not fail when header values are missing. **Reversibility:** costly: shared export files already in use depend on the shape

### Build tool license
- PyInstaller is approved as a build-time tool only. It is GPL-2.0-or-later with an exception for the built app. Record it in `docs/decisions.md`. It never becomes an app dependency

### Decided autonomously
- [Paths] Q: "Where does path logic live?" → Selected: "one small `paths.py`, the only module that checks `sys.frozen`": internal module, easy to move
- [Secrets] Q: "How is the secret list built?" → Selected: "derived from the schema's `secret` widget hint, for the server and the dashboard": no stored data changes
- [Packaging] Q: "Which build shape?" → Selected: "PyInstaller, one-folder, console build, no UPX, as a build-time dependency only": the build script can be swapped without touching the app
- [Packaging] Q: "How is the zip checked?" → Selected: "a smoke script that starts the exe on a scratch data folder and fetches `/api/health`, `/overlay` and `/static/overlay.js`": script only

### Claude's Discretion
None. The owner answered every question asked.

</decisions>

<code_context>
## Existing Code Insights

### Reusable Assets
- `atomicWriteJson` and `SettingsStore` in `plinkathon/config.py`
- `requireAuth`, `requireToken`, `checkOrigin` and `isLocal` in `plinkathon/security.py`

### Established Patterns
- `dataDir` is computed at import time from `PLINKATHON_DATA` or the working directory (`plinkathon/config.py:29`)
- `secretPaths` is a hand-kept list of three entries (`plinkathon/config.py:405`)
- Tests run through FastAPI's TestClient. Its default client address and Host are not loopback, so check the fixtures when tightening local trust

### Integration Points
- `isLocal` trusts the client address alone, and `checkOrigin` only compares Origin with Host, so a DNS rebinding page passes both
- `checkOrigin` lets `Origin: null` through. Prove with a failing test whether a sandboxed page can write before fixing it
- `uvicorn.run("plinkathon.app:app")` imports by string, which a frozen build misses. Pass the app object. Uvicorn's proxy header handling can rewrite the client address, so decide it explicitly
- The overlay and `/ws` stay public and read only

</code_context>

<specifics>
## Specific Ideas

- Docker must keep working: requests there don't come from loopback and need the token by design

</specifics>

<deferred>
## Deferred Ideas

- Signed Windows builds (REL-06, v2)

</deferred>
