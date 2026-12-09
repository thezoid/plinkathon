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

**9. Local assets only.** Fonts are bundled (OFL) and sounds are synthesized with Web Audio, so the overlay works offline and makes no third-party requests.

**10. Security defaults for a local tool.** Bind to 127.0.0.1, refuse cross-site Origins, trust local requests optionally, token for everything else, GET hooks always need the token, `/ws` carries nothing sensitive, outgoing requests can be HMAC signed.

**11. camelCase in Python.** Zoid's convention across his projects. Linters that expect snake_case (ruff N8xx) should be configured off, not obeyed.

**12. AGPL-3.0-or-later.** Copyleft so improvements to hosted forks come back. The dashboard footer links to the source (section 13); `sourceUrl` in `plinkathon/__init__.py` must point at the real repository.
