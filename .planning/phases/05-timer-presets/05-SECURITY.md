---
phase: "05"
slug: timer-presets
status: verified
# threats_open = count of OPEN threats at or above workflow.security_block_on severity (the blocking gate)
threats_open: 0
asvs_level: 1
block_on: high
created: "2026-12-09"
---

# Phase 5: Security

Per-phase security contract for timer presets: threat register, accepted risks, open items and audit trail. Verified at ASVS L1 (a mitigation counts when it is present at the cited place and a test or check pins it), blocking on high.

Register source: the `<threat_model>` block of each of 05-01 to 05-05 PLAN.md (register authored at plan time). Branch `gsd/phase-05-timer-presets` at b050375.

## Trust Boundaries

| Boundary | Description | Data Crossing |
|----------|-------------|---------------|
| `GET /api/settings/schema` to any local page | Unauthenticated. The Add output presets ride along in it | Preset URLs, header placeholders, check and help text |
| Plinkathon to a timer on this PC (Subathon Manager, Mix It Up) | Loopback HTTP built from templates with viewer names in it | Viewer name, seconds, result id |
| Plinkathon to Stagetimer's cloud API | A result crosses from this PC to a third party over the internet | Room id and seconds only, plus an API key in a header |
| Settings export to a file the streamer shares | Header values must not leave | Output URLs and bodies (kept), header values (stripped) |
| Plinkathon to the streamer's timer (delivery) | A delivery changes a public subathon total, and a timed-out request may or may not have been applied | Retry and resend decisions |
| Server to every `/ws` client | Public and read only (invariant 4) | Delivery message with a `skipped` boolean |
| `settings.json` and `results.jsonl` on disk to the server | Read at start with no human checking them | Old and new output fields, delivery records |
| Settings schema to the dashboard page | Preset text is server data rendered in the page | Help lines, check record, docs link |
| Dashboard draft to `PUT /api/settings` | What Add output puts in the draft is what gets saved | Preset `target` only |
| A downstream timer's error text to the dashboard | Untrusted text shown in the resend dialog and badge titles | Error strings up to 160 characters of a response body |
| Dashboard to `POST /api/results/{dropId}/resend` | A write that can change the subathon total | Resend request, token-gated |
| Scripted callers to the same route | Unchanged, token-gated, no confirm | Resend request |
| Browser checks to the outside world | A check must never reach a real timer or Stagetimer's cloud | Loopback ports only |
| Frozen exe to a streamer's PC | The zip must carry the same presets, rules and scripts as the source | Packaged files |
| Docs and SUMMARY files to the public repo | Anything committed is public | Paths, names, claims |
| README to a streamer's setup | Wrong docs can claim a check that never ran, hide a cloud data flow or lead to double-added time | Setup instructions |

## Threat Register

Twenty-two named threats plus the supply-chain row repeated once per plan (T-05-SC, five rows). All 27 are closed. None is open, so none is blocking.

| Threat ID | Category | Component | Severity | Disposition | Mitigation and evidence | Status |
|-----------|----------|-----------|----------|-------------|-------------------------|--------|
| T-05-01 | Information disclosure | Presets in the public schema | medium | mitigate | Preset header values are placeholders only: `presets.py:84` (`Bearer PASTE_API_KEY`), `:63` and `:83` (`PASTE_COMMAND_ID`, `PASTE_ROOM_ID`); all other targets have empty headers. Pinned by `tests/test_presets.py:220` (`testNoPresetCarriesASecret`: every header value matches `(Bearer )?PASTE_[A-Z_]+`, no `api_key` in a URL) and `:114` (`testSchemaHandsOutPresetsWithoutAToken`: neither the API token nor the signing secret appears in the schema text). Fixtures hold only placeholders (`tests/fixtures/presets/*.json`, grep for key, token and secret finds the Stagetimer placeholder only) | closed |
| T-05-02 | Tampering | Viewer name with quotes in a preset body or URL | medium | mitigate | `templates.py:100-112` `escapeValue` (JSON mode uses `json.dumps`, URL mode uses `quote(safe="")`), applied by `outputs.py:34,40` (`renderUrl`, `render(..., "json")`). Pinned by `test_presets.py:199` (`Ann "the" Bear` rendered into the Mix It Up body and parsed) and `test_delivery.py:261-271` (an unencodable name is a record, not an exception) | closed |
| T-05-03 | Information disclosure | Viewer data sent to Stagetimer's servers | medium | mitigate | The Stagetimer preset URL is `https://api.stagetimer.io/...?room_id=PASTE_ROOM_ID&amount={resultSeconds}s`, method GET, `sign` false, no body, no `{user}` anywhere (`presets.py:76-94`). Help line 1 says only the room id and seconds are sent (`presets.py:91`). Pinned by `test_presets.py:205` (`testStagetimerSendsNothingAboutTheViewer`: https, empty body, viewer name absent from the built request). README says the same (`README.md:121-129`) | closed |
| T-05-04 | Information disclosure | Stagetimer API key in an export | medium | mitigate | Key sits in a header value. `config.py:508` marks `headers` with `secretPart="headerValues"`, `redact.py:52-58` reduces it to `Name:` lines, `app.py:123-126` runs every export through `withoutSecrets`. Pinned by `test_presets.py:211` (exported header is exactly `Authorization:`, `PASTE_API_KEY` absent from the response) | closed |
| T-05-05 | Tampering | Same result added twice by Subathon Manager on a resend, or a fixed id that works once | medium | mitigate | `templates.py:21-22,92`: `dropGuid` is `uuid5(fixed namespace, dropId)`, in the Subathon Manager body as `"id":"{dropGuid}"` (`presets.py:24`). `dropId` is `uuid4().hex[:12]` per result (`engine.py:197`) and `"test" + uuid4().hex[:8]` per Send test (`engine.py:383`). Pinned by `test_presets.py:132` (stable per drop, differs between drops, version 5) and `:178` (a resend carries the same id, two tests carry two) | closed |
| T-05-06 | Tampering | Subathon total, through an automatic retry after a read or write timeout the timer already applied | high | mitigate | `outputs.py:114-121`: `httpx.TimeoutException` (read and write timeouts) and the generic `httpx.HTTPError` (reset, dropped connection, protocol error) return `final: not target.resendSafe`, with `maybeApplied: True`; connect and pool timeouts and refused connections (never sent) are caught first at `:112-113,117-118` and still retry. `resendSafe` defaults to False (`config.py:529-533`) and is False in all three timer presets (`presets.py:46,65,82`). Pinned by `test_delivery.py:172-199` (read, write, read error, write error, protocol error each make one call by default, two when `resendSafe`), `:202-206` (connect timeout and connect error still retry), `:320-326` (5xx retried, 400 not), `:329-332` (no preset is `resendSafe`). `deliver` is the only caller of `attempt` and `engine.py` reaches the network only through `deliver` (`engine.py:351,390`; no other `httpx` use outside `outputs.py`). Residual: a 5xx is still retried, documented in decision 20 and the README (see Open items, question 3) | closed |
| T-05-07 | Tampering | Subathon total, through a 0 second result that Subathon Manager turns into its default time | medium | mitigate | `outputs.py:71-72` skips before any request is built when `target.skipZero` and the rendered whole-second `resultSeconds` is 0. `skipZero` is True on the three timer presets (`presets.py:46,65,82`), default False elsewhere (`config.py:516-520`). Both delivery paths, dispatch and resend (`engine.py:351`) and Send test (`engine.py:390`), go through `deliver`, so there is no bypass. Pinned by `test_delivery.py:90` (through the app, nothing sent), `:138` (Send test follows the rule), `:147` (400 ms renders as 0 and is skipped), `:154` (exactly the three timer presets set it) | closed |
| T-05-08 | Information disclosure | `delivery` message on public `/ws` | low | mitigate | `engine.py:359` broadcasts exactly `type, dropId, target, ok, status, skipped`; `publicEntry` still strips `deliveries` (`engine.py:151-153`). `mayHaveApplied` and error text stay in the token-gated log and `/api/results`. Pinned by the exact key-set assertion at `test_delivery.py:98` | closed |
| T-05-09 | Repudiation | A skipped delivery that reads as sent after a restart | low | mitigate | `engine.py:464-469` `loadLog` keeps `skipped` (and `mayHaveApplied`) when replaying `results.jsonl`; the log line is written from the full record at `engine.py:358`. Pinned by `test_delivery.py:106` (a fresh `Engine` over the same folder still reads `skipped` true) and `:239`, `:297` (`mayHaveApplied` survives a restart) | closed |
| T-05-10 | Denial of service | An older `settings.json` refused or reset by the new fields | medium | mitigate | Both fields are optional with defaults (`config.py:516-534`). Pinned by `tests/test_sounds.py:432-452` (`testOldSettingsKeepValuesAndTakeNewDefaults` over both fixtures, each with one output lacking the new keys: values kept, new fields take defaults, no `settings.broken.json`, file bytes unchanged) | closed |
| T-05-11 | Tampering | Preset text rendered as markup, or a `javascript:` docs link | medium | mitigate | `presets.js:24-34` builds every line with `el("span", {text})` and the link only when `sourceUrl.startsWith("https://")`; `el` (`dashboard.js:53-63`) uses `textContent` for `text` and `setAttribute` otherwise; no `innerHTML`, `outerHTML` or `insertAdjacentHTML` in `presets.js`, `resend.js` or `dashboard.js` (the only `innerHTML` in `static/` is `overlay.js:673`, untouched by this phase). Pinned by `tests/checkPresets.py:145-157` (a help line `<b>x</b>` yields no `<b>` and an `http://` source yields no link). Re-run during this audit: all checks passed | closed |
| T-05-12 | Information disclosure | Check info or help copied into saved settings and exports | low | mitigate | `dashboard.js` Add output spreads `clone(preset.target)` only (`{ ...itemDefaults(def), ...(preset ? clone(preset.target) : {}) }`). Pinned by `checkPresets.py:116-118` (draft has no `check`, `help`, `checkedOn` or `sourceUrl`) and `:130` (saved targets have no `check` or `help` keys). Re-run: passed | closed |
| T-05-13 | Information disclosure | A browser check sending a placeholder room id or key to Stagetimer, or time to a real timer | medium | mitigate | `checkPresets.py` never presses Send test and posts no event (the only `/api/events` use is in `checkResendKit.py`, whose output URLs are loopback). Every saved card is pointed at a freed local port before saving (`pointAtClosedPort`, `addPreset`, `checkPresets.py:122-166`), the server runs on a scratch data folder and free port (`checkHarness.py:58-60`) and is stopped by its process handle (`:74-81`). No `https://` or vendor host appears in `checkPresets.py` or `checkResend*.py` | closed |
| T-05-14 | Tampering | Downstream error text with markup in the dialog | medium | mitigate | `dashboard.js:146-157` `confirmAction` sets title and text with `textContent`; `resend.js` builds plain strings only; badge titles go through `setAttribute`; Send test result uses `textContent`. `innerHTML` count in `resend.js` is 0. `#confirmText` is styled `white-space: pre-line` only (`dashboard.css`). No dynamic markup-in-error check exists, the mitigation is structural | closed |
| T-05-15 | Tampering | Subathon total, through an Escape that resolves as a stale confirm | high | mitigate | `dashboard.js:154` clears `dialog.returnValue = ""` before every `showModal()`; only `"ok"` resolves true (`:153`). Pinned by `checkResend.py:67-82` (Escape after an earlier confirmed dialog sends no request; a dialog closed with no choice answers false even when the last value was `ok`). Re-run: passed | closed |
| T-05-16 | Tampering | Subathon total, through a warning decided on unsaved edits | medium | mitigate | `dashboard.js:268` computes the resend set from `ui.saved?.outputs.targets` (the saved settings, as `Engine.resend` does), and `resend.js:16-20` mirrors the server rule including the `mayHaveApplied !== false` default. Pinned by `checkResend.py:85-91` (switching Safe to resend on without saving still gives the dialog). Re-run: passed | closed |
| T-05-17 | Elevation of privilege | A script calling the resend route without being warned | low | accept | See Accepted Risks Log, AR-01. The route is `requireAuth`-gated (`app.py:187`), which runs `checkOrigin` and the token or local-trust rule (`security.py:requireAuth`). Documented in 05-CONTEXT (resend API unchanged), `README.md:142,285`, `docs/architecture.md` and decision 20 | closed |
| T-05-18 | Information disclosure | Home paths or user names in committed docs and SUMMARY files | medium | mitigate | Re-run during this audit over tracked files: `git grep` for Windows and POSIX home folder shapes, the local app data folder name, and owner and machine names across `README.md`, `docs` and `.planning/phases/05-timer-presets` finds nothing from this phase (the matches that exist are the name of the local app data environment variable in phase 1 files, and the public repo name and maintainer handle in `docs/handoff.md:62-63` and `docs/decisions.md:25`, all committed before phase 5). No email address, no em dash outside `LICENSE` and fonts, no co-author line anywhere in the phase folder | closed |
| T-05-19 | Tampering | A frozen exe missing `presets.py` or the new static files | medium | mitigate | `packaging/plinkathon.spec:13-16` collects the whole `static` folder, and `presets.py` is a plain import of `config.py` so PyInstaller analysis includes it. `packaging/smokeTest.ps1:408-425` (`checkPresetFiles`, called at `:460`) fetches `/static/presets.js` and `/static/resend.js`, reads the exe's own schema presets, requires the three timer keys, `{dropGuid}` in the Subathon Manager body and its `v2.0.5` record. Not re-run here: it needs a full build. The phase gate recorded it passing at 50d27b8 (05-05-SUMMARY) | closed |
| T-05-20 | Repudiation | A README that says a preset was replayed or verified when it was only checked against documentation | medium | mitigate | `README.md:98` ("Nothing here was replayed against the real product yet"), `:109`, `:119`, `:131` each carry version, date and "Not yet replayed" or "Not replayed". The versions and dates match `presets.py` and the three fixtures (`test_presets.py:231-239` ties preset `check` to fixture `version`, `how`, `checkedOn`). The words "replayed on this PC" and "Replayed against" appear nowhere in the README, docs or fixtures. Checked by hand during this audit | closed |
| T-05-21 | Information disclosure | A README that still promises no third-party requests while Stagetimer sends results to a cloud service | medium | mitigate | `README.md:18` and `:272` are qualified ("unless you point an output at a cloud service, like the Stagetimer preset"), and `:121-129` says what is sent (room id and seconds), where (Stagetimer's servers, over HTTPS) and that nothing about the viewer is sent. The old unqualified wording is gone. In-app: `presets.py:91` and the dashboard note | closed |
| T-05-22 | Tampering | Double-added time from Subathon Manager also listening to the same subs | low | mitigate | README recipe step, `README.md:106` ("turn off its own time for the events that go through Plinkathon, or the time is added twice"). No code, as planned | closed |
| T-05-SC (05-01) | Tampering | pip installs | high | mitigate | No package added. `git diff gsd/phase-04-bigger-moments..HEAD` touches none of `pyproject.toml`, `requirements.txt`, `requirements-dev.txt` or `packaging/requirements.lock`; the only new import is stdlib `uuid` (`templates.py`) | closed |
| T-05-SC (05-02) | Tampering | pip installs | high | mitigate | Same evidence: no dependency file changed, no new third-party import in `outputs.py`, `engine.py`, `config.py` | closed |
| T-05-SC (05-03) | Tampering | npm or pip installs | high | mitigate | Same evidence, plus no `package.json` exists and the browser checks use the system Python's Playwright (`checkHarness.py` docstring), not a project dependency | closed |
| T-05-SC (05-04) | Tampering | npm or pip installs | high | mitigate | Same evidence. The long-error server in `checkResend.py:27,133` is the standard library `http.server` | closed |
| T-05-SC (05-05) | Tampering | pip installs during the build | high | mitigate | `packaging/` diff is `smokeTest.ps1` only (+20 lines); `packaging/requirements.lock` is unchanged | closed |

*Status: open, closed, or open below the block threshold (non-blocking). Severity order: critical, high, medium, low. Only open threats at or above `block_on` (high) count toward `threats_open`.*

## Accepted Risks Log

| Risk ID | Threat Ref | Rationale | Accepted By | Date |
|---------|------------|-----------|-------------|------|
| AR-01 | T-05-17 | `POST /api/results/{dropId}/resend` resends without the dashboard's warning. A caller that reaches it already holds the API token (or is on this PC under the local-trust rule) and has had cross-site Origins refused, so it is making a deliberate choice, and a required confirm flag would break existing callers. Documented behavior: 05-CONTEXT, README (`:142`, `:285`), `docs/architecture.md`, decision 20 | Phase 5 plan 05-04 register (approved plan); not separately signed by the owner | 2026-12-09 |

*Accepted risks do not resurface in future audit runs.*

## Open Items

These are owner decisions pending from 05-05-SUMMARY and decision 20 (provisional). They are not unmitigated threats: each has its mitigation verified above, and each names a narrower option. They do not count toward `threats_open`. They stay open until the owner answers.

| Item | Question | Related threats | State of the controls today | Narrower option if the owner chooses it |
|------|----------|-----------------|-----------------------------|-----------------------------------------|
| OQ-1 | Keep the Stagetimer preset, a paid cloud vendor that receives the room id and seconds (a new data flow across a trust boundary and a new vendor)? | T-05-03, T-05-04, T-05-21 | Only room id and seconds leave the PC, over HTTPS, nothing about the viewer, key stripped from exports, README discloses it | Remove the `presets.py` entry, fixture and README section |
| OQ-2 | Keep the Subathon Manager preset given its AGPL-3.0-only license? | None (licensing, not a security threat) | The README states Plinkathon only sends HTTP requests and bundles none of its code | Same three deletions |
| OQ-3 | Apply the no-retry-after-timeout rule to every output that is not Safe to resend (wide), or only the three timer presets (narrow)? | T-05-06 | Wide, as implemented. A 5xx is still retried for every output, and a gateway 5xx can add the time twice, which decision 20 and the README call out | Narrow: `retries: 0` on the three timer presets and `final` false in the two timeout clauses, keeping the catch-all clauses |
| OQ-4 | Keep Skip results of 0 seconds on for Subathon Manager now that points also stop its default time? | T-05-07 | On, one flag per preset | Turn off in `presets.py` |
| OQ-5 | Mix It Up `IgnoreRequirements` false (documented example) or true? | T-05-06 context (a streamer's own cooldown and cost rules) | False, so the streamer's cooldown and cost rules still apply | `true` is one value in `mixItUpBody` and its fixture |

Not performed and still needed from the owner (outside this audit's reach): replaying Subathon Manager and Mix It Up on the stream PC, so the `check` records can move from "documentation" to "replayed". Until then the README and dashboard correctly say they were not replayed (T-05-20).

## Unregistered Flags

SUMMARY `## Threat Flags` in all five plans: "None beyond the plan's register". No flag lacks a threat mapping.

One surface appeared during review rather than in a SUMMARY, and it is informational because it is already mitigated and tested:

| Ref | Surface | Where mitigated | Evidence |
|-----|---------|-----------------|----------|
| UF-01 | A viewer name with a lone surrogate could make `deliver` raise (breaking invariant 6) and make `/api/results` return 500. Found by code review iteration 3 (WR-01) | `events.py` `encodable()` drops unencodable characters at intake; `outputs.py:75-78` builds the request inside `deliver`'s guard and returns a record | `tests/test_api.py` `testViewerNameWithALoneSurrogateIsCleanedAtIntake`; `tests/test_delivery.py:261-271` and `:248-258` |

## Verification Performed

* `.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider`: 420 passed, 2 skipped.
* `python tests/checkPresets.py` and `python tests/checkResend.py` (system Python with Playwright, scratch data folder, free port, server stopped by process handle, temp folder under a scratch location): all checks passed for both.
* Not re-run: `packaging/smokeTest.ps1 -Build` (needs a full exe build). T-05-19 is closed on the code and the recorded gate result.
* Not touched: the owner's copy on port 8777, its folder, the repo's data folder, the real local app data folder and OBS.

## Security Audit Trail

| Audit Date | Threats Total | Closed | Open | Run By |
|------------|---------------|--------|------|--------|
| 2026-12-09 | 27 | 27 | 0 | gsd-security-auditor |

## Sign-Off

- [x] All threats have a disposition (mitigate, accept or transfer)
- [x] Accepted risks documented in the Accepted Risks Log
- [x] `threats_open: 0` confirmed
- [x] `status: verified` set in frontmatter
- [ ] Owner answers to OQ-1 to OQ-5 (open items, not blocking)

**Approval:** verified 2026-12-09 for the threat register; five owner questions remain open.

_Auditor: gsd-security-auditor_
