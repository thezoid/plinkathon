# Phase 2: Real-world verification - Research

**Researched:** 2026-12-21
**Domain:** driving portable OBS Studio on Windows from a Python script (config files, obs-websocket v5, browser source)
**Confidence:** HIGH for OBS 30.2.3 (everything below was run). For OBS 33.0.3: HIGH for start, stop, browser source, console log, idle cost; MEDIUM for obs-websocket requests, which were only read in source.

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

#### Assumed in autonomous session
Owner-facing choices taken with the recommended option, queued for confirmation in `.planning/HUMAN-QUEUE.md`.
- After an upgrade the overlay reloads itself when the server it reconnects to reports another version. A streamer does nothing. The dashboard does not reload itself, because it can hold unsaved changes.
- A refused or missing OBS password stops the retries. The status line says the password was refused and what to do. Saving other OBS settings or pressing **Fetch OBS sources** tries again.
- A text or media source that OBS does not have shows as a readable line on the OBS tab, with the name. The name never goes over `/ws`, which is public.
- New wording follows the existing tone. The owner can edit it.

#### Decided autonomously
- [Cache] Q: "How does OBS get new files?" → Selected: "`Cache-Control: no-cache` on `/overlay`, `/dashboard`, `/static/*` and `/themes/*`, as `/sounds/*` already has, plus `version` in the `hello` message" (headers and one field; the version is already public at `/api/health`)
- [Reload] Q: "How is a reload loop ruled out?" → Selected: "The page remembers the version of its first `hello` and reloads only when a later one differs, so a fresh page never reloads" (one place in `overlay.js`)
- [OBS order] Q: "How are updates kept in order?" → Selected: "One worker in `ObsClient` takes actions from a queue and awaits each one. Nothing uses a bare `create_task`. Actions for a connection that is gone are dropped, not replayed late" (internal)
- [OBS text] Q: "When is a text counted as sent?" → Selected: "Only after OBS answers with success, and the memory is cleared on every new connection" (internal)
- [Real OBS] Q: "Which OBS does the script use?" → Selected: "Portable copies in the gitignored `local/` folder of the checkout, each with its own config, a free WebSocket port and a made-up password. The installed OBS, its scenes and port 4455 are never touched" (test-only)
- [Real OBS] Q: "Is the script part of CI?" → Selected: "No. It is run by hand like the other `tests/check*.py` scripts and takes the OBS folder as an argument" (test-only)

### Claude's Discretion
- How the script sees inside the browser source: `GetSourceScreenshot` for pixels and transparency, the `InputVolumeMeters` event for sound, the OBS log for console errors, and `--remote-debugging-port` if the build supports it.
- How idle cost is measured. Say what was measured (which processes, how long, widget hidden and shown, ghost balls off and on) and on what hardware.

### Deferred Ideas (OUT OF SCOPE)
- "Test text source" and "test media source" buttons. The readable error covers the need.
- Pausing drawing on `obsSourceVisibleChanged`: only if the measured idle cost calls for it.
- `docs/handoff.md` backlog item "import can set Trust this PC" (owner decision).
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| VER-01 | The overlay runs as a browser source in OBS 30 and in current OBS with transparency, entrance, drops, sound and exit working | 30.2.3: screenshot alpha, meters and log all worked. 33.0.3: page, drop, exit and log worked; pixels were checked through DevTools and sound only as "the page started it" |
| VER-02 | The overlay's idle CPU cost in OBS is measured and recorded | Per-process CPU with `ctypes` works in both. First numbers are below |
| VER-03 | Text updates, media triggers and custom events work against real OBS with password auth | Proven on 30.2.3, with the app itself connected. Not run on 33.0.3: see "Decision needed" |
| VER-04 | A sub sent from a real Streamer.bot action drops a ball, and the result arrives in a Streamer.bot action with the right seconds | Not scriptable. Stays in the owner's queue (CONTEXT.md) |
| VER-06 | After an app upgrade, OBS loads the new overlay without the streamer clearing a cache | Stale page reproduced in OBS 30.2.3, and the `no-cache` header shown to fix the reload |
</phase_requirements>

## Summary

The recipe works. Five config files written before the first start, plus five flags, start either portable OBS straight into the tray: no wizard, no update check, no "what's new" window, no audio devices. The same files work in 30.2.3 and 33.0.3, so the script needs one config writer. obs-websocket then drives everything on 30.2.3, and `WM_CLOSE` to the hidden main window stops OBS cleanly in under 3 seconds.

**One thing broke a rule of this task and needs a decision.** obs-websocket always listens on every network interface. It has no loopback setting. Starting OBS 30.2.3 with the server on made Windows show its firewall prompt and write two inbound Block rules (the dialogs were still open when the rules were found) for `local/obs30/bin/64bit/obs64.exe`. That is a write outside the worktree. After seeing it, OBS 33.0.3 was run only with its WebSocket server off, and no rule or prompt appeared for it. So nothing that needs obs-websocket has been run on 33.0.3.

**Primary recommendation:** build `tests/checkObs.py` from the recipe below, run it in full on 30.2.3, and get the owner's yes before the first full run on 33.0.3.

## Decision needed: the firewall rules

| | Fact | Evidence |
|---|---|---|
| Cause | `_server.listen(port)`, or IPv4 any-address with `--websocket_ipv4_only`. No bind address option | Read: `WebSocketServer.cpp` 5.5.2 and 5.7.3 |
| Effect | One TCP and one UDP inbound Block rule, `Profile=Public`, keyed on the full exe path | Seen in the registry's `FirewallRules` key during the second 30.2.3 start |
| Harm | None seen. Loopback clients connected normally with the rules in place | Later 30.2.3 starts connected on 127.0.0.1 |
| Repeats | No more rules for the same path in later runs | Still 2 at the end, three 30.2.3 starts later |
| New path | Another folder (the main checkout, for example) means a new prompt and two new rules | Follows from the rule being keyed on the path; not run |
| Avoided | `server_enabled: false` gives no rule and no prompt on 33.0.3 | Run: a watchdog polled the registry twice a second and never fired |

Options, recommended first:
1. The owner accepts one prompt and two Block rules for `local/obs33/bin/64bit/obs64.exe`. The full script then runs on 33.0.3.
2. The owner declines. The script runs 33.0.3 with `--no-websocket` (server off): criterion 1 is then checked through DevTools, and criterion 3 is claimed for 30.2.3 only.

The two rules already written were left alone, because removing them needs an elevated shell. For the owner, as administrator:

```powershell
Get-NetFirewallApplicationFilter -Program 'E:\repos\plinkathon\.claude\worktrees\auto-20261220-171904\local\obs30\bin\64bit\obs64.exe' | Get-NetFirewallRule | Remove-NetFirewallRule
```

Two "Windows Security" firewall dialogs were on the desktop at the end. One was already there at the first look, after OBS had started, so whether both belong to this work is not known. The script must not close such a dialog: that answers it.

## What was run

PC: Ryzen 9 3900X, 128 GB, RTX 3080 Ti, Windows 11 Pro 25H2 build 26200. Python 3.13.13, `websockets` from the project's venv. Probe scripts and raw output are in `build/obsProbe/` (gitignored): `out30.txt`, `out33.txt`, `outUpgrade.txt`.

| Item | OBS 30.2.3 | OBS 33.0.3 (WebSocket server off) |
|---|---|---|
| Browser | CEF 103.0.5060.134, obs-browser 2.23.6 | CEF 150.0.7871.287, obs-browser 2.27.6 |
| obs-websocket | 5.5.2, RPC 1 | 5.7.6, RPC 1 (loaded, not listening) |
| Start to ready | 50 to 69 s | 36 to 50 s |
| Visible OBS windows after start | none | none |
| Clean stop with `WM_CLOSE` | exit code 0 in 0.4 to 2.9 s | exit code 0 in 0.5 to 0.9 s |
| Remote debugging port | works, loopback only | works, loopback only |
| Start after a kill | blocked by a "Safe Mode" window | blocked by an "OBS Studio Crash Detected" window |
| Start after a kill, marker file removed | normal | normal |

### obs-websocket on 30.2.3 (run)

| Check | Result |
|---|---|
| Input kinds, versioned | `browser_source`, `text_gdiplus_v3`, `text_ft2_source_v2`, `ffmpeg_source` |
| Input kinds, unversioned | `browser_source`, `text_gdiplus`, `text_ft2_source`, `ffmpeg_source` |
| Browser source settings | `url`, `width`, `height`, `reroute_audio` ("Control audio via OBS", default false) |
| Monitoring on new inputs | `OBS_MONITORING_TYPE_NONE` for the browser and the media source |
| Screenshot, widget hidden | 640x900 RGBA PNG, alpha 0 on 100 % of pixels |
| Screenshot, widget shown | alpha 0 on 50.2 %, partial on 49.3 %, corners `00000000`. Looked at: board, pegs, ball and name tag are right |
| Screenshot, after the exit | alpha 0 on 100 % |
| Sound | `InputVolumeMeters` peak 0 while quiet, 0.13 during a drop (sound volume 60) |
| Text, both kinds | `SetInputSettings {"text": ...}` returned 100 and `GetInputSettings` returned the new text |
| Media RESTART | ENDED, then PLAYING (cursor 1088 of 3000 ms), then ENDED, with started and ended events |
| The app connected to real OBS | status `connected`, version read, text source updated, clip restarted, `CustomEvent` received with realm `plinkathon` |
| The app after an OBS restart | reconnected by itself |

Exact replies on 30.2.3:

| Case | Reply |
|---|---|
| Source name OBS does not have (text or media request) | code `600`, "No source was found by the name of `Nope`." |
| Name of a scene instead of an input | code `602`, "The specified source is not an input." |
| Text sent to a media source | code `100`, **success**. OBS stores the useless `text` key |
| RESTART sent to a text or browser source | code `100`, **success**. Nothing happens |
| Wrong password | close `4009`, "Authentication failed." |
| No password sent | close `4009`, "Your payload's data is missing an `authentication` string, however authentication is required." |
| OBS closed cleanly | close `1001`, "Server stopping." |
| OBS killed | connection lost with no close frame (`ConnectionClosedError`, `rcvd=None`) |

### Console errors (run, same in both)

`console.error`, an uncaught error and an unhandled rejection each write one line, live, to `config/obs-studio/logs/<newest>.txt`:

```
08:18:22.882: [obs-browser: 'Thrower'] Error: probe console.error line (http://127.0.0.1:59728/throw:2)
08:18:22.884: [obs-browser: 'Thrower'] Error: Uncaught (in promise) Error: probe unhandled rejection (http://...)
08:18:23.084: [obs-browser: 'Thrower'] Error: Uncaught Error: probe uncaught error (http://...)
```

`console.log` and `console.warn` do not appear, and neither did a failed fetch (404). Check with the prefix `[obs-browser: 'Overlay']`. Keep a throwing page in the script as the control that proves the log is being read.

### Upgrade on one port (run in 30.2.3)

Four copies of the app, marked A to D, took turns on one port and data folder while OBS showed the page. C and D sent `Cache-Control: no-cache` on every reply.

| Step | Build the page ran |
|---|---|
| A replaced by B, page reconnected by itself | A (stale) |
| `location.reload()` with today's headers | A (**still stale**, `overlay.js` came from the cache) |
| B replaced by C, then a cache-ignoring reload | C |
| C replaced by D, page reconnected by itself | C (stale: a reload is needed) |
| `location.reload()` with `no-cache` | D |

A stub page showed the same caching rule in both versions: on a plain reload, a script with only `ETag` and `Last-Modified` was not requested again, and one with `no-cache` was revalidated. So the header and the self-reload are both needed. **Limit:** an overlay from before this phase has neither, so the first upgrade to this version still needs one manual refresh. The docs should say so.

### Idle cost, first numbers (run)

CPU milliseconds per second, 30 s windows, canvas 1280x1000 at 60 fps, browser source 640x900 at 30 fps, preview off (in the tray). Windows counts CPU time in 15.6 ms steps, so 0.5 ms/s here is one step.

| State | 30.2.3 obs64 | 30.2.3 renderer | 30.2.3 GPU process | 33.0.3 obs64 | 33.0.3 renderer | 33.0.3 GPU process |
|---|---|---|---|---|---|---|
| Widget hidden | 84 | 0 | 1.0 | 72 | 0 | 6.3 |
| Shown, ghost balls off | 80 | 0 | 3.1 | 78 | 0.5 | 0 |
| Shown, ghost ball every 2 s | 104 | 151 | 113 | 119 | 91 | 173 |
| Source hidden in OBS, ghost balls on | 83 | 0 | 0.5 | not run | not run | not run |
| No browser source at all | 88 | n/a | 1.0 | not run | not run | not run |

An idle overlay costs nothing that can be told from OBS on its own. Ghost balls cost about a third of one core. Hiding the source in OBS already stops that cost, so the deferred `obsSourceVisibleChanged` work is not called for by these numbers.

## What was only read

- 33.0.3 pins obs-websocket at a commit whose `CMakeLists.txt` says 5.7.6. The probe log confirms that version. [CITED: github.com/obsproject/obs-websocket]
- In that version the missing-source text is longer: "No source was found by the name of `X` within the canvas `Y`." The code is still 600. **Match on the code, never on the text.** [CITED: `src/requesthandler/rpc/Request.cpp`]
- `WebSocketServer_Protocol.cpp` showed no differences between tags 5.5.2 and 5.7.3, so 4009 and its reasons should be the same. The 5.7.6 file was not compared.
- Text source versions in the 33.0.3 source are still `text_gdiplus` version 3 and `text_ft2_source` version 2. The script should read them from `GetInputKindList` rather than hard-code them.
- Loading `win-capture` calls `init_hook_files()`. From memory, that updates capture files in the shared ProgramData `obs-studio-hook` folder when the copy there is older [ASSUMED]. The 32-bit file on this PC is older than the one in `local/obs33`.
- The firewall documentation says rules appear after the user answers. Here they were present while the dialogs were still open. [CITED: learn.microsoft.com, Windows Firewall rules]

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| Cache headers, `version` in `hello` | API / Backend (`app.py`, `engine.py`) | n/a | The server owns headers and its own version |
| Reload on another version | Browser (`overlay.js`) | n/a | Only the page can reload itself |
| Ordered OBS actions, stop on 4009, source errors | API / Backend (`obs.py`, `engine.py`) | Dashboard for the wording | The client lives in the server |
| Starting, driving and measuring OBS | Test script (`tests/checkObs.py`) | `tests/checkHarness.py` | Never shipped |

## Standard Stack

No new packages. `websockets` (already a dependency) has a sync client, `websockets.sync.client.connect`, which suits a script. Everything else is the standard library: `ctypes`, `zlib`, `struct`, `subprocess`, `winreg`, `http.server`. There is no Pillow in the venv, so the script decodes PNG itself (30 lines, see `pngRgba` in `build/obsProbe/obsLib.py`).

## Package Legitimacy Audit

Not applicable: this phase installs nothing.

## Architecture Patterns

### System Architecture Diagram

```
checkObs.py --obs <folder>
   |-- writes config files --> <folder>/config/obs-studio
   |-- starts --> scratch Plinkathon (free port, scratch data)
   |-- starts --> obs64.exe (in a job object, in the tray)
   |                 |-- browser source --> /overlay and /ws of the scratch Plinkathon
   |                 |-- log file        --> console errors
   |                 `-- obs-websocket   <-- script (screenshots, meters, requests)
   |                                     <-- Plinkathon's ObsClient (text, media, custom event)
   |-- POST /api/events --> Plinkathon --> ball, sound, OBS actions
   `-- reads CPU time of obs64 and its obs-browser-page children
```

### Pattern 1: prepare the folder

Do this on every run, because OBS rewrites the ini files when it exits.

1. Refuse to go on if any `obs64.exe` or `obs-browser-page.exe` is running.
2. Require `portable_mode.txt` in the folder, and pass `--portable` as well. Without either, OBS uses the owner's real settings.
3. Move `win-capture` out of the plugin folder, so nothing is written to ProgramData. This is already done in both copies:
   - 30.2.3: `obs-plugins/64bit/win-capture.dll` is now in `notLoaded/`
   - 33.0.3: `core/win-capture` is now in `notLoaded/`. OBS logs "Failed to load core module win-capture" and shows no window
4. Delete `config/`, then write these files under `config/obs-studio/`:

| File | Used by | Content |
|---|---|---|
| `global.ini` | 30 (everything), 33 (`[General]` app keys) | the ini below |
| `user.ini` | 33 (`FirstRun`, `[Basic]`, `[BasicWindow]`) | the same ini. 30.2.3 ignores the file |
| `plugin_config/obs-websocket/config.json` | both | below |
| `basic/profiles/plinkathonCheck/basic.ini` | both | canvas size, 60 fps, 48000 Hz |
| `basic/scenes/plinkathonCheck.json` | both | one empty scene |

```ini
[General]
FirstRun=true
LastVersion=503447555
EnableAutoUpdates=false
InfoLastVersion=32993938964480
InfoIncrement=9999
ConfirmOnExit=false

[Basic]
Profile=plinkathonCheck
ProfileDir=plinkathonCheck
SceneCollection=plinkathonCheck
SceneCollectionFile=plinkathonCheck

[BasicWindow]
SysTrayEnabled=true
SysTrayWhenStarted=true
SysTrayMinimizeToTray=true
```

`LastVersion` is `major << 24 | minor << 16 | patch`: 503447555 for 30.2.3, 553648131 for 33.0.3. `InfoLastVersion` is that number `<< 16`. `FirstRun` and `LastVersion` stop the wizard. `InfoLastVersion` with a high `InfoIncrement` stops the "what's new" window.

```json
{"first_load": false, "server_enabled": true, "server_port": 59726, "alerts_enabled": false, "auth_required": true, "server_password": "made-up"}
```

```json
{"name": "plinkathonCheck", "current_scene": "Board", "current_program_scene": "Board",
 "scene_order": [{"name": "Board"}], "sources": [{"id": "scene", "name": "Board", "settings": {}}]}
```

A ready-made collection also keeps OBS from adding the desktop sound and microphone (`GetSpecialInputs` came back empty).

### Pattern 2: start, connect, stop

```python
args = [obs64, "--portable", "--minimize-to-tray", "--disable-updater", "--disable-missing-files-check", "--only-bundled-plugins"]
process = subprocess.Popen(args, cwd=folder / "bin" / "64bit")  # OBS finds its data from the working directory
```

- `--only-bundled-plugins` matters for `local/obs33`: that copy holds StreamElements and Logitech plugins.
- Put the process in a job object with `JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE`, so a crashed script leaves no OBS behind (`makeJob` in the probe).
- Ready means: the login works **and** `GetSceneList` returns success. Allow 120 s.
- Add inputs with `CreateInput`, using the versioned kinds. A source written by hand into the collection JSON without `versioned_id` loads as the old version 1 text source.
- Stop: `EnumWindows`, pick the window of this process id with a title starting `OBS ` and a class starting `Qt`, visible or not, and `PostMessageW(hwnd, WM_CLOSE, 0, 0)`. Wait 60 s, then kill as a last resort.
- After any stop, wait until no `obs-browser-page.exe` child is left before the next start.
- After a kill, delete the marker or the next start waits for a click: `config/obs-studio/safe_mode` (30.2.3), `config/obs-studio/.sentinel/run_*` (33.0.3). `--disable-shutdown-check` works in 30.2.3 only.

### Pattern 3: CPU per process

List processes with `CreateToolhelp32Snapshot`. Keep the OBS process and the ones that are **named `obs-browser-page.exe` and have it as parent**. All of them are direct children. Read `GetProcessTimes` (kernel plus user) before and after the window. The role of each child is `--type=` in its command line (`NtQueryInformationProcess`, class 60). Working code: `cpuSeconds`, `commandLine` and `role` in `obsLib.py`, `idleOwn` in `probe33.py`.

Measure without `--remote-debugging-port`, for at least 60 s per window, and include a window with no browser source as the baseline.

### Pattern 4: see inside the page

`--remote-debugging-port=<free port>` serves `/json/list` on 127.0.0.1 in both versions. Connect to `webSocketDebuggerUrl` of the target whose URL holds `/overlay`, and use `Runtime.evaluate`. It gives the running version for criterion 5, and `Page.captureScreenshot` returns an alpha channel. This is the way to check 33.0.3 with its WebSocket server off.

### Pattern 5: a real upgrade

Copy the `plinkathon` package twice into the scratch folder, change `__version__` in one, and start each copy on the same port and data folder. `startServer` in `checkHarness.py` sets `PYTHONPATH` from `repoRoot`, so it needs an optional folder argument. Add a marker to the second copy's `overlay.js`, and pass when the page reports the marker with no refresh from the script.

### Anti-Patterns to Avoid
- **Pressing `refreshnocache` in the upgrade check:** that is the button criterion 5 says a streamer must not need.
- **Trusting "result: true" as proof:** OBS says yes to a text update on a media source. Compare the source kind from `GetInputList` if the app should warn about the wrong kind.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Scratch server, ports, reports | a second harness | `tests/checkHarness.py` | It already stops what it starts |
| Clicking through OBS windows | UI automation | config files and `WM_CLOSE` | No dialog appears when the files are right |
| Judging sound by ear | recording | `InputVolumeMeters` | Nothing is recorded, monitoring stays off |

## Common Pitfalls

| # | Pitfall | Fix |
|---|---|---|
| 1 | obs-websocket makes Windows add firewall rules and show a prompt | Get the owner's yes per exe path. Have the script print the rules for its path before and after. Never close the dialog |
| 2 | A kill leaves a marker, and the next start waits on a window with the port closed | Delete `safe_mode` or `.sentinel/run_*` first. If the port stays closed, print the visible window titles |
| 3 | Walking the process tree by parent id picks up strangers. Here it listed the owner's web browser, because Windows had reused a process id | Match name **and** parent. Never kill by tree. Kill through the process handle or the job |
| 4 | Browser children outlive OBS by a few seconds, and the "is OBS running" guard then stops the script | Wait up to 30 s for them to go |
| 5 | The port opens before OBS is ready | Retry until `GetSceneList` succeeds |
| 6 | The missing-source text differs between versions | Use code 600 |
| 7 | "Wrong kind of source" is silent | Code 100 comes back. Check the kind, or accept and document it |
| 8 | OBS rewrites its ini files on exit | Write all config files on every run |
| 9 | Without "Control audio via OBS" the page plays out loud and shows no meter | Always set `reroute_audio: true` |
| 10 | A slow PC looks like a fault | 120 s for OBS, 90 s for the server, and report a timeout as "not checked" |
| 11 | OBS 33's browser opened a connection to a Google address on its own | Not the overlay. Check the page's own requests, not the process |

## Code Examples

All of it ran: `build/obsProbe/obsLib.py` (config, processes, windows, obs-websocket client, PNG), `probe.py` (full run), `probe33.py` (server off, firewall watchdog), `probeUpgrade.py` (upgrade). `build/` is gitignored, so copy what is needed into the repo during the phase.

If the owner says yes to the rules, this fills the 33.0.3 gap in about 10 minutes:

```bash
E:/repos/plinkathon/.venv/Scripts/python.exe -u build/obsProbe/probe.py obs33
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| All settings in `global.ini` | `global.ini` plus `user.ini` | OBS 31 (the 33.0.3 source migrates anything older) | Write both |
| `safe_mode` marker, `--disable-shutdown-check` | `.sentinel/run_<id>`, no flag | between 30.2.3 and 33.0.3 | Delete the marker |
| Plugins in `obs-plugins/64bit` | bundled ones in `core/<name>` | between 30.2.3 and 33.0.3 | `win-capture` sits elsewhere |

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | obs-websocket 5.7.6 in OBS 33.0.3 answers as 5.5.2 does, apart from the longer 600 text | What was only read | Checks for 33.0.3 need small changes after the first full run |
| A2 | Starting 33.0.3 with its server on writes two rules for its path, as 30.2.3 did | Decision needed | None: the script reports rules either way |
| A3 | `win-capture` would update shared capture files if loaded | What was only read | None: moving it aside is harmless |

## Open Questions

1. **May OBS 33.0.3 run with its WebSocket server on?** Known: it needs the owner's yes, because Windows writes two rules. Recommendation: ask once, and build everything else first.
2. **Should the app warn about a source of the wrong kind?** Known: OBS reports success. Recommendation: the locked decision covers only missing sources, so document it and leave it out.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| Portable OBS 30 | VER-01, 02, 03, 06 | yes | 30.2.3 | none |
| Portable OBS, current | VER-01, 02, 03 | yes, WebSocket server waits for the owner | 33.0.3 | DevTools for VER-01 |
| Python with the project's packages | all | yes, `PLINKATHON_PYTHON` | 3.13.13 | none |
| Streamer.bot | VER-04 | not checked | n/a | owner's queue |

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest for product code, plus hand-run `tests/check*.py` |
| Config file | `pyproject.toml` |
| Quick run command | `rtk pytest -q tests/test_obs.py tests/test_api.py` |
| Full suite command | `rtk pytest -q` |
| Real OBS (by hand) | `python tests/checkObs.py --obs local/obs30` |

### Phase Requirements → Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| VER-01 | Alpha 0 when hidden and after the exit, board drawn when shown, meter above 0 on a drop, no `[obs-browser: 'Overlay']` line, and the throwing page does show one | real OBS | `checkObs.py` | Wave 0 |
| VER-02 | CPU per process, five states, 60 s each | real OBS | `checkObs.py --idle` | Wave 0 |
| VER-03 | Text changes in both kinds, media state moves to PLAYING, `CustomEvent` arrives, code 600 becomes a readable line, 4009 stops the retries, recovery after an OBS restart | unit plus real OBS | `pytest tests/test_obs.py`, then `checkObs.py` | partly: `tests/test_obs.py` |
| VER-04 | Streamer.bot round trip | manual | owner's queue | n/a |
| VER-06 | `no-cache` headers, `version` in `hello`, page runs the new build with no refresh | unit plus real OBS | `pytest tests/test_api.py`, then `checkObs.py --upgrade` | partly: `tests/test_api.py` |

### Sampling Rate
- **Per task commit:** quick run command
- **Per wave merge:** full suite
- **Phase gate:** full suite, then `checkObs.py` once per OBS version, with versions and numbers copied to `docs/handoff.md`

### Wave 0 Gaps
- [ ] `tests/checkObs.py`: VER-01, 02, 03, 06
- [ ] `tests/checkHarness.py`: `startServer` takes an optional package folder
- [ ] `tests/test_obs.py` fake server: a 600 reply, close 1001, a dropped connection, a slow reply (order), and a count of logins after 4009

## Security Domain

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | yes | obs-websocket challenge login, already in `obs.py`. Stop after 4009 |
| V3 Session Management | no | n/a |
| V4 Access Control | yes | Source names and OBS errors only behind `requireAuth`, never on `/ws` |
| V5 Input Validation | yes | OBS replies are data: show them as text, never as HTML |
| V6 Cryptography | no change | n/a |

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| OBS error text or a source name reaching the public `/ws` | Information disclosure | Keep them in the token-guarded API, with a test |
| The test OBS listens on the network while it runs | Spoofing | Made-up password per run, short runs, and leave the Block rules in place |

## Sources

### Primary (HIGH confidence)
- Runs of 2026-12-21 against OBS 30.2.3 and 33.0.3 on this PC (`build/obsProbe/out*.txt`)
- OBS source, tags 30.2.3 and 33.0.3: `obs-app.cpp`, `window-basic-main.cpp`, `OBSApp.cpp`, `obs-main.cpp`, `OBSBasic.cpp`, `CrashHandler.cpp`
- obs-websocket source, tags 5.5.2 and 5.7.3, and one file at the commit OBS 33.0.3 pins
- obs-browser source at the commits both OBS versions pin

### Secondary (MEDIUM confidence)
- https://learn.microsoft.com/en-us/windows/security/operating-system-security/network-security/windows-firewall/rules

## Metadata

**Confidence breakdown:**
- OBS recipe: HIGH, run in both versions
- obs-websocket behavior: HIGH for 30.2.3, MEDIUM for 33.0.3
- Pitfalls: HIGH, met in the runs, except 6 (read in source), the "plays out loud" half of 9 (OBS's documented default, not run) and new paths in 1 (not run)

**Research date:** 2026-12-21
**Valid until:** 2027-01-20, or the next OBS release
