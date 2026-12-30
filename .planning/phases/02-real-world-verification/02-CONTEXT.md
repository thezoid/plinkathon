# Phase 2: Real-world verification - Context

**Gathered:** 2026-12-21
**Status:** Ready for planning

<domain>
## Phase Boundary

The overlay and the obs-websocket client run against real OBS on this PC, in OBS 30.2.3 (Chromium 103) and in the current OBS 33.0.3, driven by a script that can be run again. The fixes that research already found (stale overlay after an upgrade, lost and reordered OBS updates, an endless retry on a wrong password, silent wrong source names) are built first and tested against the fake server. Versions, results and idle cost go into `docs/handoff.md`.

Streamer.bot (criterion 4, VER-04) needs hands in its window, so its checks stay in the owner's queue with exact steps. No new outputs, no new OBS features, no change to how results are rolled.

</domain>

<decisions>
## Implementation Decisions

### Assumed in autonomous session
Owner-facing choices taken with the recommended option, queued for confirmation in `.planning/HUMAN-QUEUE.md`.
- After an upgrade the overlay reloads itself when the server it reconnects to reports another version. A streamer does nothing. The dashboard does not reload itself, because it can hold unsaved changes.
- A refused or missing OBS password stops the retries. The status line says the password was refused and what to do. Saving other OBS settings or pressing **Fetch OBS sources** tries again.
- A text or media source that OBS does not have shows as a readable line on the OBS tab, with the name. The name never goes over `/ws`, which is public.
- New wording follows the existing tone. The owner can edit it.

### Decided autonomously
- [Cache] Q: "How does OBS get new files?" → Selected: "`Cache-Control: no-cache` on `/overlay`, `/dashboard`, `/static/*` and `/themes/*`, as `/sounds/*` already has, plus `version` in the `hello` message" (headers and one field; the version is already public at `/api/health`)
- [Reload] Q: "How is a reload loop ruled out?" → Selected: "The page remembers the version of its first `hello` and reloads only when a later one differs, so a fresh page never reloads" (one place in `overlay.js`)
- [OBS order] Q: "How are updates kept in order?" → Selected: "One worker in `ObsClient` takes actions from a queue and awaits each one. Nothing uses a bare `create_task`. Actions for a connection that is gone are dropped, not replayed late" (internal)
- [OBS text] Q: "When is a text counted as sent?" → Selected: "Only after OBS answers with success, and the memory is cleared on every new connection" (internal)
- [Real OBS] Q: "Which OBS does the script use?" → Selected: "Portable copies in the gitignored `local/` folder of the checkout, each with its own config, a free WebSocket port and a made-up password. The installed OBS, its scenes and port 4455 are never touched" (test-only)
- [Real OBS] Q: "Is the script part of CI?" → Selected: "No. It is run by hand like the other `tests/check*.py` scripts and takes the OBS folder as an argument" (test-only)

### Claude's Discretion
- How the script sees inside the browser source: `GetSourceScreenshot` for pixels and transparency, the `InputVolumeMeters` event for sound, the OBS log for console errors, and `--remote-debugging-port` if the build supports it.
- How idle cost is measured. Say what was measured (which processes, how long, widget hidden and shown, ghost balls off and on) and on what hardware.

</decisions>

<code_context>
## Existing Code Insights

### Reusable Assets
- `plinkathon/obs.py` (`ObsClient`: `runForever`, `session`, `request`, `setText`, `restartMedia`, `broadcastCustomEvent`, `listInputs`, `describeError`) and `Engine.notifyObs`, `Engine.updateSettings`, `Engine.helloMessage`, `Engine.statusView`.
- `tests/test_obs.py`: `fakeObs`, a fake obs-websocket v5 server that closes with 4009 on a bad password.
- `plinkathon/sounds.py` `soundHeaders`: the `no-cache` header to match.
- `tests/checkHarness.py`: `startServer`, `freePort`, `call`, `report`, `finish`, `startLimitS`. The other `tests/check*.py` scripts show the layout.
- `tests/checkIdle.py`: how idle cost was measured in headless Chromium.
- `.planning/research/PITFALLS.md` pitfalls 9, 10, 11 and 16: causes, sources and fixes.
- `docs/guide/03-obs.md` and `08-obs-websocket.md`: what the pages promise a streamer. They say "not run" today and can say more once this phase has run.

### Established Patterns
- `/ws` carries no secrets, URLs or delivery error text (invariant 4). Details need the token.
- The overlay must run in Chromium 103: no `color-mix()`, CSS nesting or `:has()` in `overlay.*`.
- A check that was not run says so. A real run names the product version.

### Integration Points
- `plinkathon/app.py` (static mount, pages, themes, `/api/obs/sources`), `plinkathon/static/overlay.js` (`handle`, `connect`), `plinkathon/static/dashboard.js` (OBS tab status line, top bar label), `plinkathon/static/twitchcard.js` is not touched.
- `docs/handoff.md` "Not verified yet" items 1, 2, 3, 7 and 8, `docs/decisions.md`, the guide pages 03, 08, 10 and 11, `.planning/HUMAN-QUEUE.md`.

</code_context>

<specifics>
## Specific Ideas

- This PC loads programs very slowly right now (a Python start takes 10 to 25 seconds). Use generous ceilings, few process launches, and never record a slow start as a product fault or a pass that did not happen.
- OBS opens a window on the owner's desktop. Start it minimized to the tray, never record or stream, keep audio monitoring off, and stop only the process the script started.
- Both text source kinds (GDI+ and FreeType 2) and one media source are needed for criterion 3.
- Criterion 5 is a real upgrade: a server from one version, OBS showing it, then the next version on the same port and data folder, with no refresh in OBS.

</specifics>

<deferred>
## Deferred Ideas

- "Test text source" and "test media source" buttons. The readable error covers the need.
- Pausing drawing on `obsSourceVisibleChanged`: only if the measured idle cost calls for it.
- `docs/handoff.md` backlog item "import can set Trust this PC" (owner decision).

</deferred>
