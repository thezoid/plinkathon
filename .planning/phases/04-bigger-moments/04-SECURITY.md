---
phase: "04"
slug: "bigger-moments"
status: verified
# threats_open = count of OPEN threats at or above workflow.security_block_on severity (the blocking gate)
threats_open: 0
asvs_level: 1
block_on: high
created: "2026-12-09"
---

# Phase 4: Bigger moments, security

> Per-phase security contract: threat register, accepted risks, open items and audit trail. Verified at ASVS level 1 (mitigation present in the cited file) against the branch `gsd/phase-04-bigger-moments` at the commit that adds this file.

## Result

34 of 34 registered threats are closed (27 distinct threats, plus the supply chain row repeated once per plan). 0 are open at or above the `high` block threshold and 0 are open below it. No unregistered attack surface found. Five owner questions are still pending and are recorded under Open items; none of them is a missing mitigation, and none counts toward `threats_open`.

Evidence run during this audit, all on scratch data folders and free ports, nothing on the owner's port, data folder or OBS:

* `.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider`: 356 passed, 2 skipped.
* `tests/checkMoments.py`, `checkMomentsDashboard.py`, `checkGhosts.py`, `checkIdle.py` and `checkZoom.py` (system Python, headless Chromium): all checks passed, and each stopped its own server.
* Not re-run here: `packaging/smokeTest.ps1` (the frozen exe build). Its checks are present in the code (T-04-26) and plan 04-07 records 49 passing checks at commit `3a223ee`.

## Trust Boundaries

| Boundary | Description | Data crossing |
|----------|-------------|---------------|
| API client or dashboard to `PUT /api/settings` | keyframe text and banner text are untrusted input that reaches every overlay through public `/ws` | free text, up to 4 KB of keyframes |
| hand-edited or imported `settings.json` to the server | read at start with no human checking it | the same text |
| any page on this PC to `POST /api/keyframes/check` | new write-method route, untrusted body | keyframe text, 65536 characters at most |
| server to any `/ws` client | public, read only, no token (invariant 4); new `widget.sequence`, `moment` and `attract` content | viewer name, type, tier, count, ghost path |
| event sender to the queue | an untrusted event sets the count that decides a big moment | sub count |
| tick loop to results, outputs and OBS | ghosts run in the same loop that settles real drops | none by design |
| dashboard to the preview iframe | `postMessage` with draft settings, same origin only | unsaved settings, keyframe text a check passed |
| the frozen exe and the docs to a streamer's PC and the public repo | the zip must carry the same validator and scripts as the source; anything committed is public | built files, docs, planning files |

## Threat Register

| Threat ID | Category | Component | Severity | Disposition | Evidence | Status |
|-----------|----------|-----------|----------|-------------|----------|--------|
| T-04-01 | Information disclosure | keyframe values that load a third-party resource (`url(`, `image-set`, unknown keys) | high | mitigate | `plinkathon/keyframes.py:25` `blockedTokens` (`url(`, `var(`, `attr(`, `image-set`, `@`, `;`, braces, backslash, `/*`) is tested on the lowercased parsed string at `:115-120`; key allowlist `frameKeys` `:19` and `keyProblem` `:105-112` refuse `backgroundImage` and every other key; function tables `:51-66` have no `url`, `drop-shadow` or `polygon`. Second guard in the overlay: `static/moments.js:31-46` keeps only allowlisted keys and throws on `url(`, `image-set` or a backslash. Tests: `tests/test_keyframes.py:74` (backgroundImage), `:174` (token rows incl. `URL(`), `:179` (`\u0075rl(`); `tests/checkMoments.py:80-90` (`url(` and escaped `url(` frames, foreign-request recorder empty), passed | closed |
| T-04-02 | Denial of service | huge blur, scale, frame count or text | medium | mitigate | `keyframes.py:16-18,26` (4096 bytes, 2 to 12 frames, 8 functions), per-function caps `:44-66`, size checked before parsing in `problem()` `:288`; deep nesting is caught at `:100`; route field `max_length=65536` at `app.py:237`. Tests: `test_keyframes.py:157,285`, `test_api.py:158` | closed |
| T-04-03 | Tampering | hand-edited `settings.json` with bad keyframes leaving the board invisible | high | mitigate | `config.py:62-73` clears bad text on the `fromDisk` path with a console line; `config.py:431-445` sets an effect with no text to `fade` on disk; `keyframes.py:261-268` refuses an entrance whose last frame is below opacity 1; the only disk read passes `context={"fromDisk": True}` at `config.py:622` and the only other settings write path is `PUT /api/settings` (`app.py:228`). Tests: `test_keyframes.py:268,322`, `test_moments.py:170` | closed |
| T-04-04 | Tampering | an imported file with bad keyframes | medium | mitigate | Import fills the draft only (`static/dashboard.js:823`); saving goes through `PUT /api/settings` (`dashboard.js:780`), which validates (`app.py:228`) and answers 422 with the message (`app.py:229-230`). Test: `test_keyframes.py:105` (refused on save, nothing changes) | closed |
| T-04-05 | Spoofing | a cross-site page or another machine calling the check route | medium | mitigate | `app.py:240` `dependencies=[Depends(requireAuth)]`; `security.py:77-83` runs `checkOrigin` first, then the loopback and token rules. Test: `test_api.py:161-164` (401 with no token, 403 with a foreign Origin) | closed |
| T-04-06 | Denial of service | `NaN` or `Infinity` accepted by Python and throwing `JSON.parse` in every overlay | medium | mitigate | `keyframes.py:80-102` `parse_constant=refuseConstant`; the overlay also catches a parse failure and plays a fade (`moments.js:49-55`). Test: `test_keyframes.py:151-154` (`NaN`, `Infinity`, `-Infinity`) | closed |
| T-04-07 | Information disclosure | `moment` message on public `/ws` | medium | mitigate | `moments.py:27-31` copies only `dropId`, `user`, `type`, `tier`, `count`, the same fields `publicEntry` already puts in `drop` (`engine.py:150-153`, `:292`). Tests: `test_moments.py:253-260` (exact key set of the message and of `drop`), `test_api.py:191-204` (over `/ws`, no `deliveries`, `url` or `headers`) | closed |
| T-04-08 | Tampering | a big ball launching, and its `fireOn: drop` outputs firing, before viewers see the entrance and pause | high | mitigate | `engine.py:273` returns unless presence is `shown`; `:280-285` starts a hold for any big ball and breaks while `now < releaseAt`; `:293` dispatches only after both. Tests: `test_moments.py:97-111` and `:350-358` (state at `presenceUntil - 1` and `+ 0`), `:196-230` (hold, also behind a normal ball, also with zero spacing) | closed |
| T-04-09 | Denial of service | a gift flood turning into many big moments, each pausing the queue | medium | mitigate | `engine.py:179,188-189` one big mark per unit, on its first queued ball; `:182-185` instant results never carry `big`; `config.py:340` the threshold defaults to 0 (off); `moments.py:14-16` custom events never count. Tests: `test_moments.py:240-250,280-309` | closed |
| T-04-10 | Tampering | a restart changing which ball is big | low | mitigate | `big` and `unitCount` live in the drop dict, which `saveQueue` writes (`engine.py:430`) and `loadQueue` replays (`:433-442`). Tests: `test_moments.py:137-147,312-322,361-378` | closed |
| T-04-11 | Tampering | custom keyframes that throw or are dropped leaving the board offstage | high | mitigate | `static/overlay.js:760-771` (`readCustom` falls back to fade), `:786-798` (`playCustom`: try, fade fallback, then `settle`), `:779-781` (`onfinish` settles), `:739-743` (`settle` cancels animations). Browser: `tests/checkMoments.py:79-89` (not JSON, backwards offsets that make `animate` throw, `url(`, escaped `url(`: fade, board on screen, no running animation), passed | closed |
| T-04-12 | Information disclosure | a keyframe value reaching the overlay unchecked (preview message) and loading a third-party resource | medium | mitigate | `moments.js:31-46` allowlist plus `url(` refusal runs in the overlay for every source; `dashboard.js:315-324` plus `keyframefield.js:45-47` send the preview only text a check passed. Browser: `checkMoments.py:90` foreign-request recorder empty, passed | closed |
| T-04-13 | Tampering | a viewer name with markup in the incoming banner | medium | mitigate | `overlay.js:691-693` `els.incoming.textContent = text`; `moments.js:23-26` plain replacement. Browser: `checkMoments.py:187` (`a&b <i>` name stays text), passed. No `innerHTML` in `moments.js`; the one `innerHTML` in `overlay.js:673` is the older feed, which escapes every value | closed |
| T-04-14 | Spoofing | another origin posting replay or config messages to the preview | low | mitigate | `overlay.js:896-898`: the listener exists only in preview mode and returns unless `event.origin === location.origin`; the dashboard posts with `location.origin` as the target (`dashboard.js:327`) | closed |
| T-04-15 | Tampering | a ghost reaching `results.jsonl`, stats, outputs or OBS | high | mitigate | `engine.py:295-302` `maybeGhost` only calls `broadcast` and sets `lastGhostLandsMs`; no `dispatch`, `notifyObs`, `writeLog`, queue or `lastActivityMs` touch. Tests: `test_moments.py:438-445` (spies on `dispatch`, `notifyObs`, `writeLog`; recent, stats and queue unchanged over 30 s); browser `checkGhosts.py` (results list and stats empty after a ghost), passed | closed |
| T-04-16 | Tampering | a ghost keeping the widget up or delaying a real ball | medium | mitigate | `engine.py:211-213` `wantsVisible` has no ghost term; `moments.py:40-46` a ghost is sent only if it lands before the widget wants to hide. Tests: `test_moments.py:479-521` (same exit tick and same launch tick with ghosts off and on) | closed |
| T-04-17 | Information disclosure | `attract` on public `/ws` | low | mitigate | `moments.py:34-37` the message holds `type`, `path`, `slotIndex`, `slotCount`, `durationMs`. Tests: `test_moments.py:422-428`; browser `checkGhosts.py` "the attract message carries only the public keys", passed | closed |
| T-04-18 | Denial of service | render cost while idle, and ghosts flooding the overlay | medium | mitigate | `config.py:396-398` `ghostEveryMs` has `ge=2000`; `moments.py:56-57` counted from the last ghost's landing (`engine.py:301`); the overlay frame loop is request-driven (`overlay.js:112,937-953`). Tests: `test_moments.py:413-419`; browser `checkIdle.py`: ghosts off gives 0 frames and 0.08 ms/s against a 5 ms/s limit, passed (see Observations for the ghosts-on cost) | closed |
| T-04-19 | Tampering | a zoom fighting the presence animation and leaving the board offstage or scaled | medium | mitigate | `overlay.js:408-419` the zoom animates `els.canvas`, not `boardBlock`, with no `fill`, and a running zoom is never restarted. Browser: `checkZoom.py` "1.5 s after the jackpot the board has no animation and scale 1" and "the board ends visible at scale 1", passed | closed |
| T-04-20 | Denial of service | motion for viewers who asked for less, and a jackpot flood zooming nonstop | low | mitigate | `overlay.js:435` `a.jackpotZoom && motionOk()`; `:425` the `jackpotGapMs` gate in `celebrate` (400 ms, `:45`). Browser: `checkZoom.py` "with Reduce motion on there is no zoom" and "a flood of 6 instant jackpots inside one gap zooms once", passed | closed |
| T-04-21 | Information disclosure | unchecked keyframe text reaching the preview page and loading a third-party resource | medium | mitigate | `keyframefield.js:44-47` `keyframePreviewText` returns text only when it equals the last text a check passed (seeded from saved text at `dashboard.js:781,898,919`); `dashboard.js:315-324` is the only builder of the preview config. Browser: `checkMomentsKeyframes.py:91` `checkUrlNeverReachesPreview` (run by `checkMomentsDashboard.py`), passed | closed |
| T-04-22 | Spoofing | check requests without the token from another machine | low | mitigate | `keyframefield.js:99` the only caller uses `apiFetch`, which sends the stored token and opens the token dialog on 401 (the helper every dashboard call uses); server side is T-04-05. Browser: `checkMomentsKeyframes.py:208` `checkUnauthorised`, passed | closed |
| T-04-23 | Tampering | a validator message or keyframe text inserted as HTML in the dashboard | medium | mitigate | `keyframefield.js:81` sets `textContent`; the `innerHTML` count is 0 in `keyframefield.js`, `timeline.js`, `moments.js` and `dashboard.js` | closed |
| T-04-24 | Denial of service | a request per keystroke while typing | low | mitigate | `keyframefield.js:7,113-121` 400 ms debounce and no request for blank, passed or already answered text; `:105` stale answers dropped by ticket and by text; no retry loop (`:101-104`). Browser: `checkMomentsKeyframes.py:169,197` `checkStale` and `checkFailure`, passed | closed |
| T-04-25 | Information disclosure | home paths or user names in committed docs and SUMMARY files | medium | mitigate | Re-run here: the three plan 04-07 `git grep` gates (em dash, horizontal rule, home path) print nothing; a scan of every added line in the phase (`5defcdc..HEAD`) for user paths, account names and AI co-author trailers finds nothing; all 51 phase commits carry the repository's no-reply identity | closed |
| T-04-26 | Tampering | a frozen exe missing `keyframes.py` or the new static files | medium | mitigate | `packaging/smokeTest.ps1` `checkMomentFiles` (fetches `moments.js`, `keyframefield.js` and `timeline.js`, and posts a bad and a good keyframe to the exe's check route) is called from `checkFirstStart`. The exe build itself was not re-run in this audit | closed |
| T-04-27 | Elevation of privilege | docs that list the check route as public or suggest arbitrary CSS in keyframes | low | mitigate | `README.md:238` marks `/api/keyframes/check` as needing the token; `docs/customizing.md:54-78` limits and blocked text match `keyframes.py` (caps, keys and token list compared) | closed |
| T-04-SC (04-01) | Tampering | pip installs | high | mitigate | `pyproject.toml`, `requirements.txt`, `requirements-dev.txt` and `packaging/requirements.lock` have no diff between `5defcdc` and `HEAD`; only `packaging/smokeTest.ps1` changed under `packaging/` | closed |
| T-04-SC (04-02) | Tampering | pip installs | high | mitigate | same diff check | closed |
| T-04-SC (04-03) | Tampering | pip or npm installs | high | mitigate | same diff check; no `package.json` exists | closed |
| T-04-SC (04-04) | Tampering | pip or npm installs | high | mitigate | same diff check | closed |
| T-04-SC (04-05) | Tampering | npm or pip installs | high | mitigate | same diff check; no bundler or CDN reference added (the browser checks record no foreign request) | closed |
| T-04-SC (04-06) | Tampering | npm or pip installs | high | mitigate | same diff check | closed |
| T-04-SC (04-07) | Tampering | pip installs during the build | high | mitigate | `packaging/requirements.lock` unchanged since `5defcdc`; the plan adds no package | closed |

*Status: open, closed, or open below the `high` threshold (non-blocking). Only open threats at or above `block_on` count toward `threats_open`.*

## Accepted Risks Log

No accepted risks.

## Unregistered Flags

None. Every `## Threat Flags` section in the seven SUMMARY files says "None beyond the plan's register", and a read of the new surface found nothing outside the register: the new public `/ws` messages (`widget.sequence`, `moment`, `attract`), the one new write route (`POST /api/keyframes/check`), the three new static scripts and the preview `postMessage` types are all covered above.

## Open items

Owner questions from plan 04-07, still pending. They are decisions, not missing mitigations: the current build behaves as the recommended answer. None counts toward `threats_open`. What each answer would change for this register:

| Question | Recommended | Security relevance |
|----------|-------------|--------------------|
| 1. Ghost paths chosen by the server or rolled in the overlay (decision 18) | `server` | Touches T-04-15 and T-04-17. `overlay` removes the `attract` message and its key set, and invariant 1 would be reworded. Nothing in the register weakens, but the T-04-15 test (`test_moments.py:438`) and the T-04-17 rows would need to be rewritten. |
| 2. Keep `POST /api/keyframes/check`, or errors on save only (decision 19) | `keep` | Touches T-04-05, T-04-21, T-04-22 and T-04-24. `save` removes the route, but T-04-21's gate (the preview plays only text a check passed) depends on the route, so the preview would need another way to stay free of unchecked text before the route could go. |
| 3. `moment` nested under `drop`, or flat (research F1) | `nested` | Touches T-04-07. A public `/ws` contract. Flattening changes the pinned key set in `test_moments.py:258-259` and the overlay handler (`overlay.js:854-855`); what is disclosed does not change. |
| 4. Keep the auto-hide sentence in the Ghost balls description (research F5) | `keep` | None. Copy only. |
| 5. Custom events never count as big (research F4) | `never` | Touches T-04-09. `count` would let a custom event's amount (bits, tips) reach the threshold, so the flood argument in T-04-09 would need to be checked again. |

## Observations (not threats, not counted)

* **Ghost cost when on.** With ghost balls on at the 2 s floor, `checkIdle.py` measured the renderer at 130 ms/s (898 frames in 20 s) in headless Chromium. The declared mitigation (a loop that stops when idle, and a 2000 ms floor) is present, and ghosts are off by default with an 8000 ms default interval, so T-04-18 stays closed. A streamer who turns ghosts on at the minimum interval pays that cost; the Ghost balls description does not say so.
* **Body is read before auth.** FastAPI reads and parses the JSON body before it runs the `requireAuth` dependency (`fastapi/routing.py:472-485` before `:529`, version 0.165.2), so the 65536 character cap on the check route is a field cap applied after the framework has the whole body. This is the same for every POST route in the app and the server binds to loopback by default; it is not new in phase 4.
* **`incomingText` has no length cap** (`config.py:481`). It is set only through authenticated settings writes and shown with `textContent`, so the exposure is cosmetic.

## Security Audit Trail

| Audit Date | Threats Total | Closed | Open | Run By |
|------------|---------------|--------|------|--------|
| 2026-12-09 | 34 | 34 | 0 | gsd-security-auditor |

## Sign-Off

- [x] All threats have a disposition (mitigate / accept / transfer)
- [x] Accepted risks documented in Accepted Risks Log (none)
- [x] `threats_open: 0` confirmed
- [x] `status: verified` set in frontmatter

**Approval:** verified 2026-12-09 at ASVS level 1. The five owner questions above are still open and stay open items.

_Auditor: gsd-security-auditor_
