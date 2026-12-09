# Decisions

Short records of choices that shape the code. Add one when you make a structural call. Newest last.

**1. A widget, not a timer (v0.2).** v0.1 shipped its own subathon timer. Streamers already have timers they trust, so Plinkathon now only rolls the board and sends results out. Integrations happen through outputs, OBS custom events and `/ws`. Don't reintroduce timer state.

**2. Monolith.** One FastAPI process, files on disk, no database or queue service. A streamer runs it on the streaming PC with a double click. If load ever matters, the engine is the seam to split on.

**3. Server-authoritative results.** The browser never rolls. Every overlay shows the same outcome, results go out with no overlay open, and a streamer can't be accused of a rigged client. Randomness is `random.SystemRandom`.

**4. Roll at enqueue, persist the queue.** The result exists before the ball falls, so `fireOn: drop` is safe and a restart replays the same ball rather than re-rolling.

**5. Presence lives on the server.** Entrance animations delay the first ball. If only the overlay knew, outputs would fire before viewers saw anything. The server waits `entranceTotalMs()` before launching, and overlays follow its `widget` messages.

**6. Outputs are templates, not integrations.** One generic, templated HTTP output with presets covers Streamer.bot, webhooks and simple GET APIs without per-vendor code. Values are escaped by context so a viewer name can't break a JSON body or URL.

**7. Schema-driven settings.** `config.py` is the single source. The dashboard renders `model_json_schema()`, with `widget` and `enumLabels` hints. Adding a setting is one line.

**8. Plain JS, no build step.** Streamers and forkers can edit the overlay and refresh OBS. The overlay targets OBS 30's Chromium 103.

**9. Local assets only.** Fonts are bundled (OFL) and sounds are synthesized with Web Audio or are the streamer's own files from `data/sounds` (decision 17), so the overlay works offline and makes no third-party requests.

**10. Security defaults for a local tool.** Bind to 127.0.0.1, refuse cross-site Origins, trust local requests optionally, token for everything else, GET hooks always need the token, `/ws` carries nothing sensitive, outgoing requests can be HMAC signed.

**11. camelCase in Python.** Zoid's convention across his projects. Linters that expect snake_case (ruff N8xx) should be configured off, not obeyed.

**12. AGPL-3.0-or-later.** Copyleft so improvements to hosted forks come back. The dashboard footer links to the source (section 13); `sourceUrl` in `plinkathon/__init__.py` must point at the real repository.

**13. One data folder rule, decided at start (v0.2, 2026-12-08).** `paths.py` picks the folder when the app starts, not when a module is imported, and prints it. Order: `PLINKATHON_DATA`; for the exe, a `data` folder next to it if one exists, otherwise `%LOCALAPPDATA%\Plinkathon`; for the Python install, `data` in the current folder, which is the project's folder through `run.bat`, `run.ps1` and `run.sh`. The exe keeps data outside its own folder so a streamer can unzip a newer version anywhere and keep their settings, queue and results. Moving the default later needs a migration of those files, so change it only with one.

**14. Strict local trust (v0.2, 2026-12-08).** This narrows decision 10. A request skips the token only when all four hold: a loopback client address, a Host of `127.0.0.1`, `localhost` or `[::1]`, no forwarded or proxy header, and no `Origin: null`. Before, the client address alone decided, so a DNS rebinding page, a tunnel client on the same PC and a sandboxed page all counted as this PC. Uvicorn's proxy header handling is off, so the client address is always the real peer. Known gap: a tunnel that sends `localhost` as the host and adds no header cannot be told from this PC, so the setting text, the README and `SECURITY.md` say to turn **Trust this PC** off before using one. Streamer.bot and the dashboard on the same PC are unchanged.

**15. The schema hint defines a secret (v0.2, 2026-12-08).** A field is secret when its schema carries the `secret` widget hint, and output headers carry `secretPart="headerValues"`. `redact.py` reads those hints and the server strips exports (`POST /api/settings/export`) and the defaults, so there is one implementation and no list of secret paths to keep in step with the models. Header names stay in an export so the streamer knows what to fill in again, values go. URLs and bodies stay and may hold keys, which the export message and `docs/customizing.md` say.

**16. PyInstaller builds the Windows zip, as a build-time tool only (v0.2, 2026-12-08).** The zip is one folder, console build, no UPX, built from exact pins in `packaging/requirements.lock` by `packaging/build.ps1`. PyInstaller is GPL-2.0-or-later with an exception that lets the built app carry its own license, so the zip stays AGPL-3.0-or-later. The owner approved it on 2026-12-08 for building only. It lives in `build/venv`, never in `requirements.txt` or `pyproject.toml`, and never becomes an app dependency. Swapping the build tool must not touch the app.

**17. Sound files from `data/sounds`, served without the token for now (v0.3, 2026-12-09, provisional).** The streamer's own WAV and Ogg files live in `data/sounds`, created empty at start. `GET /sounds/{name}` serves a file with `Cache-Control: no-cache`, `X-Content-Type-Options: nosniff` and `Cross-Origin-Resource-Policy: same-origin`, a fixed `audio/wav` or `audio/ogg` type, and no token, like `/themes/{name}`, because an OBS browser source has no token to send. `GET /api/sounds`, the listing with a status per file and the limits, needs the token from other machines, like the rest of `/api`. This is a new unauthenticated read path, so it is provisional: the owner has not yet answered whether it may stay public. The narrower option is to serve only names the current settings reference (the tick, landing and jackpot sounds and each slot's landing sound), which is one more condition in `findSound` in `plinkathon/sounds.py`, the one place that decides what is served. The name rule is shared with theme files in `plinkathon/filenames.py`: plain ASCII, up to 64 characters, no Windows device names, and a name is judged before any file is touched, then matched against a folder listing and never joined to a path. Symlinks are skipped. A file is served only if it is at most 2 MB, has a WAV or Ogg header and is at most 15 seconds long by its header (the overlay checks the decoded length again), and the listing shows the first 60 files. The limits are constants at the top of `sounds.py`. A missing, refused or undecodable file plays the synthesized sound with one console line and nothing on screen, and a slot's file falls back to the global choice first. The new per-slot fields (`landSound`, `confetti`, `floaterColor`) and the six sound fields are optional with defaults, so a 0.2.0 `settings.json` loads unchanged, and a bad name or color found on disk is cleared with a console line instead of resetting the file. Playback inside real OBS has not been checked.
