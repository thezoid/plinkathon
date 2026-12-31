---
phase: "03"
slug: "slot-effects-and-sound-packs"
status: verified
# threats_open = count of OPEN threats at or above workflow.security_block_on severity (the blocking gate)
threats_open: 0
# open items below the block threshold that wait on an owner call (not counted in threats_open)
open_owner_items: 1
asvs_level: 1
block_on: high
register_authored_at_plan_time: true
diff_base: "5635f2c"
audited_at: "38c55b1"
created: "2026-12-09"
---

# Phase 3: Security

> Per-phase security contract for slot effects and sound packs: threat register, accepted risks, open owner items and audit trail.

Result: 31 of 32 threats CLOSED, 1 OPEN and non-blocking (T-03-09, medium, below the `high` block threshold, waiting on owner question 1). `threats_open: 0`. ASVS level 1, so each mitigation was verified as present in the cited file (grep depth), plus the phase's own tests that exercise the server-side controls.

## Trust Boundaries

| Boundary | Description | Data Crossing |
|----------|-------------|---------------|
| Any page on this PC to `GET /sounds/{name}` | Public read route, no token. The name is untrusted input | A file name in, audio bytes out |
| Files in `data/sounds` to the server | The streamer copies arbitrary files there, from anywhere | Untrusted audio files |
| HTTP client to `GET /api/sounds` | Listing of the streamer's files, behind `requireAuth` | File names, sizes, status, limits (no folder path) |
| `PUT /api/settings`, import and `settings.json` on disk to `Settings` | New sound name and color fields | File names and color text |
| Public `/ws` and `/api/public` to the overlay in OBS | Overlay reads config and plays or draws it | Sound file names, colors, confetti choice (no secrets) |
| Settings and file names to the dashboard DOM | Names and imported slot text rendered in the page | Strings from disk, import and the folder listing |

## Threat Register

Status: closed, open (blocking), or open below the `high` threshold (non-blocking). Severity order: critical > high > medium > low.

| Threat ID | Category | Component | Severity | Disposition | Mitigation (evidence) | Status |
|-----------|----------|-----------|----------|-------------|-----------------------|--------|
| T-03-01 | Information disclosure | `/sounds/{name}` path traversal (`..`, `%5C`, `%00`, `%2F`) | high | mitigate | `findSound` refuses on `fileNameProblem` first (`plinkathon/sounds.py:162`), allowlist `^[A-Za-z0-9][A-Za-z0-9 _.-]*$` plus extension (`plinkathon/filenames.py:12,26`), then matches only against a `scandir` listing (`sounds.py:164-166`) and returns the listing entry's own path (`sounds.py:169`); the client string is never joined to a path. Route at `plinkathon/app.py:88-93`. Test `testHostileSoundNamesGet404` (`tests/test_sounds.py:67`) covers `..%5C`, `%00`, `%2F`, leading dot, wrong extension. Passed | closed |
| T-03-02 | Denial of service | Device names (`COM1.wav`, `NUL.wav`) opened on Windows | medium | mitigate | `deviceNames` check (`filenames.py:13,28`, mirrors ntpath: part before first dot, trailing spaces stripped). `open()` is reached only through `soundStatus` after `fileNameProblem` (`sounds.py:135,140`), and a serve only after `status == "ok"` (`sounds.py:167`). `testDeviceNamedFilesAreBadNames` (`tests/test_sounds.py:272`, 5 names) ran and passed on this build, none skipped. Wording note: `soundEntries` stats each listing entry before the name rule (`sounds.py:53`), but that is the `DirEntry` data from the directory scan, not an open of the path, so the device-open vector stays closed | closed |
| T-03-03 | Information disclosure | Alternate data streams `a:b.wav` | medium | mitigate | No colon in the allowlist (`filenames.py:12`); `testFileNameRuleRefusesNonPlainNames` (`tests/test_sounds.py:39`) passed | closed |
| T-03-04 | Information disclosure | Symlink or junction in `data/sounds` pointing elsewhere | medium | mitigate | `is_file(follow_symlinks=False)` and `stat(follow_symlinks=False)` in `isPlainFile` (`sounds.py:65,67`), used by `soundEntries` for both listing and serving (`sounds.py:53`). `testSymlinkIsNeitherListedNorServed` (`tests/test_sounds.py:282`) ran and passed, not skipped | closed |
| T-03-05 | Denial of service | Decode bomb: small file that decodes to hundreds of MB in OBS | high | mitigate | Size cap `maxSoundBytes` 2 MB (`sounds.py:26,138-139`) and header duration cap `maxClipSeconds` 15 (`sounds.py:28,140-143`) before serving; `findSound` serves only `ok` (`sounds.py:167`). Overlay backstop in `plinkathon/static/sound.js:63-64` (plan 03-03, T-03-17). Tests `testTooBigFileIsListedAndRefused` (`:101`), `testClipLengthLimitUsesHeaderDuration` (`:116`), `testLongOggIsTooLong` (`:265`) passed. Present at L1. Residual at L2 depth, see Observations O-1 | closed |
| T-03-06 | Information disclosure | A web page probing file names with `<audio src=...>` | low | mitigate | `Cross-Origin-Resource-Policy: same-origin` in `soundHeaders` (`sounds.py:21`), passed to `FileResponse` (`app.py:93`); asserted in `testServesWavWithoutTokenAndFixedHeaders` (`tests/test_sounds.py:63`) | closed |
| T-03-07 | Information disclosure | `/api/sounds` leaking folder path or file list | medium | mitigate | `dependencies=[Depends(requireAuth)]` (`app.py:137`); `listSounds` returns name, size, status and limits only (`sounds.py:146-151`); `testListingNeedsTokenAndCarriesLimits` (`tests/test_sounds.py:207`, 401 without a token) and `testListingHoldsNoFolderPath` (`:238`) passed | closed |
| T-03-08 | Spoofing | Content sniffing of a served file | low | mitigate | Fixed type from `soundTypes[path.suffix.lower()]` (`app.py:93`, `sounds.py:17`) and `X-Content-Type-Options: nosniff` (`sounds.py:20`); asserted at `tests/test_sounds.py:60-61` | closed |
| T-03-09 | Elevation of privilege | New unauthenticated route `/sounds/{name}` (open owner question 1) | medium | accept | Provisional controls are present: GET only, no write route added (`app.py:88-93`; the only other new route is the token-gated `/api/sounds`), bind default `127.0.0.1` (`plinkathon/__main__.py:52`), plain names from one folder, only `ok` files (`sounds.py:162-169`), decision 17 marks it provisional (`docs/decisions.md:37`). No owner sign-off exists, so no Accepted Risks Log entry may be written. See Open Owner Items | open (non-blocking, medium is below `high`, owner decision pending) |
| T-03-10 | Tampering | `PUT /api/settings` and import with hostile file names | medium | mitigate | Shared strict rule via `checkFileName` and `checkSoundName` (`plinkathon/config.py:62-71`) on per-slot `landSound` (`config.py:108-111`) and `tickSound`, `landSound`, `jackpotSound`, `themeFile` (`config.py:282-290`). `putSettings` validates with `Settings.model_validate(...)` and no `fromDisk` context, so the validator raises and the route returns 422 (`app.py:226-228`, `config.py:59`). Tests `testBadSoundNameIsRefusedWithAPlainSentence` (`:335`), `testSlotLandSoundIsRefusedWithPathToTheField` (`:355`), `testSameBadValuesAreRefusedOnSave` (`:395`), `testReservedThemeNamesAreRefused` (`:432`) passed | closed |
| T-03-11 | Denial of service | `SettingsStore.load` turning one bad value into a factory reset and a new token | high | mitigate | `clearOrRefuse` clears the value and prints one line when `info.context["fromDisk"]` is set (`config.py:56-58`); `load` passes `context={"fromDisk": True}` (`config.py:507`), the only place that sets it (grep over `plinkathon` and `tests`). `testBadValuesOnDiskAreClearedAndNothingElseIsLost` (`tests/test_sounds.py:382`) asserts the API token is kept and no `settings.broken.json` appears; passed | closed |
| T-03-12 | Tampering | `floaterColor` text reaching the canvas | low | mitigate | `checkColor` (`config.py:74-83`, hex or 3 to 20 letters, stripped first) wired at `config.py:113-115`, on save and load; overlay's own `isColor` in `plinkathon/static/landing.js:43-51` (plan 03-04). `testSameBadValuesAreRefusedOnSave` refuses `url(x)` | closed |
| T-03-13 | Information disclosure | Console line printing a value from disk | low | mitigate | Printed with `{value!r}` (`config.py:57`); `testBadValuesOnDiskAreClearedAndNothingElseIsLost` reads the printed line | closed |
| T-03-14 | Information disclosure | The 0.2.0 fixture carrying real secrets into a public repo | high | mitigate | `tests/fixtures/settings-0.2.0.json:118,125,131,139` hold only `fake-` values (header value, signing secret, OBS password, API token); these are the four secret-typed fields in `config.py` (`secretPart` at `:391`, `widget("secret")` at `:412,440,461`). `tests/fixtures/README.md` states the rule. A grep of added non-planning lines in `5635f2c..HEAD` for token, secret, password, key or bearer assignments without `fake-` found nothing. gitleaks was not run | closed |
| T-03-15 | Denial of service | Render loop, a zero per-sound volume | high | mitigate | `if (!(level > 0)) return;` before any audio node (`plinkathon/static/overlay.js:214`), and `sound.on()` requires `soundVolume > 0` (`overlay.js:192-195`). The phase's browser check `tests/checkSounds.py` was not re-run in this audit (see Audit Notes) | closed |
| T-03-16 | Denial of service | Sound stacking in a flood of instant results | medium | mitigate | Per-kind gaps `tickThrottleMs`, `landGapMs`, `jackpotGapMs` and `maxFileVoices` in `tuning` (`overlay.js:42-45`), enforced in `playKind` (`overlay.js:204-216`) and `soundFiles.play` (`sound.js:84`) | closed |
| T-03-17 | Denial of service | Decoded memory in OBS from a long or bogus clip | high | mitigate | Server cap (T-03-05) plus the zero-length and decoded-duration backstop in `sound.js:63-64` (`buffer.length === 0`, `buffer.duration > maxClipSeconds`); clip limit kept equal to the server by `testOverlayClipLimitMatchesServer` (`tests/test_sounds.py:450`), passed. Present at L1. The backstop runs after `decodeAudioData`, see Observations O-1 | closed |
| T-03-18 | Information disclosure | Reporting decode failures from a public page | medium | mitigate | Failures go to `console.warn` only (`sound.js:72`); no `sendBeacon`, `XMLHttpRequest` or `.send(` write path in `overlay.js`, `sound.js` or `landing.js`, and the only network calls are the read `GET /api/public` (`overlay.js:778`), the read `GET /sounds/` (`sound.js:46`) and the receive-only `/ws` (`overlay.js:754`) | closed |
| T-03-19 | Information disclosure | Third-party requests from the overlay | medium | mitigate | The only new request is ``fetch(`/sounds/${encodeURIComponent(name)}`)`` (`sound.js:46`), same origin; no `http(s)://` literal in `overlay.js`, `sound.js` or `landing.js` | closed |
| T-03-20 | Denial of service | Confetti and shake in a jackpot flood | medium | mitigate | `tuning.maxConfetti` 600 cap in `throwConfetti` (`overlay.js:38,378`) and the `jackpotGapMs` gate on `celebrate` (`overlay.js:396`) | closed |
| T-03-21 | Tampering | Malformed `floaterColor` drawing in a stale color | low | mitigate | Server validator (T-03-12) plus `isColor` with two sentinels (`landing.js:43-51`), used by `floaterColorFor` (`landing.js:54-56`) | closed |
| T-03-22 | Tampering | Effects stored in the roll or `queue.json` | medium | mitigate | Lookup by `slotIndex` at landing time only (`overlay.js:363`, `landing.js:9-13`); no Python module outside `config.py` references `landSound`, `floaterColor` or `confetti`, so the roll and `queue.json` carry none | closed |
| T-03-23 | Denial of service | Slot index past the end after the board shrank | low | mitigate | `slotFor` returns `{}` for a non-integer, negative or out-of-range index (`landing.js:9-13`) | closed |
| T-03-24 | Tampering | File name with markup reaching the page | medium | mitigate | Names set only through `el("option", { value })` attributes and `textContent` (`soundfield.js:54,111`); `el` uses `setAttribute` and `textContent` (`dashboard.js:66-76`); `toast` uses `textContent` (`dashboard.js:57-60`). `innerHTML` appears once in the static scripts, `overlay.js:642`, which is the pre-phase feed code that escapes every value and was not changed by this phase | closed |
| T-03-25 | Information disclosure | The listing outside this PC | low | mitigate | Listing fetched through `apiFetch("/api/sounds")` (`soundfield.js:43`), which sends the token (`dashboard.js:136-148`); the route needs it (T-03-07) | closed |
| T-03-26 | Tampering | A typed name turned into a request path | low | mitigate | `encodeURIComponent` in the `soundFiles.load` fetch path (`sound.js:46`), same origin only; the server's rule decides (T-03-01) | closed |
| T-03-27 | Tampering | Imported slot text reaching the page | medium | mitigate | Slot values set through `el()` attributes, `.value` and `textContent` only (`slotdetail.js:46,58,59,73-77`); no `innerHTML` in `slotdetail.js`, `soundfield.js` or `dashboard.js` | closed |
| T-03-28 | Tampering | Bad name or color saved from the detail row | low | mitigate | Server validators (T-03-10, T-03-12) refuse with 422, shown as "Not saved." (`dashboard.js:804`); `testSlotLandSoundIsRefusedWithPathToTheField` passed | closed |
| T-03-29 | Information disclosure | `/sounds/{name}` in the frozen exe | medium | mitigate | `packaging/smokeTest.ps1` `checkSoundFiles` (`:359`, called from `checkFirstStart`) serves a WAV from the scratch data folder and expects 404 for a missing name; the real `%LOCALAPPDATA%\Plinkathon` is compared before and after (`smokeTest.ps1:493`). Handoff row at `docs/handoff.md:32` records 43 checks at `67a60b0` | closed |
| T-03-30 | Information disclosure | README access statements | medium | mitigate | README Security bullet (`README.md:194`) says `/sounds/<name>` needs no token and `/api/sounds` does; API table rows at `README.md:214-215`; decision 17 marks it provisional with the narrower option (`docs/decisions.md:37`) | closed |
| T-03-31 | Repudiation | Claims of what was verified | low | mitigate | Phase 3 rows in `docs/handoff.md:30-32` name commits (`67a60b0`, `da0f0e7`) and say what was not repeated; OBS playback is listed as not verified (`docs/handoff.md:45`, item 7) | closed |
| T-03-SC | Tampering | pip installs (plans 03-01 through 03-07) | high | mitigate | `git diff --name-only 5635f2c HEAD` over `pyproject.toml`, `packaging/requirements.lock`, `requirements*.txt`, `Dockerfile` and `package.json` lists nothing: no dependency added. ffmpeg was used once for the committed fixtures and is not a dependency (`tests/fixtures/README.md`) | closed |

## Accepted Risks Log

No accepted risks. T-03-09 has disposition `accept` in the plan, but only the executor planned around it. The owner has not answered, so it is not entered here. It is tracked under Open Owner Items.

## Open Owner Items

| Item | Threat Ref | Tier | What is open | Options | Where the change lives |
|------|------------|------|--------------|---------|------------------------|
| Owner question 1: may `/sounds/{name}` stay readable without the token, like `/themes/{name}` | T-03-09 (medium, non-blocking) | Tier 3 (new public endpoint, a human call under the project decision authority rules) | Pending. Nothing here treats it as answered. Decision 17 (`docs/decisions.md:37`) and `docs/handoff.md` carry it as provisional, and `03-07-SUMMARY.md` lists it for UAT | `yes`: keep as built, then add an Accepted Risks Log entry signed by the owner. `no`: serve only names the current settings reference (tick, landing, jackpot and each slot's landing sound); the overlay needs no change | One extra condition around `findSound` in `plinkathon/sounds.py:154-169`, called from `plinkathon/app.py:90` |

Until the owner answers, the route stays public on loopback by default (`PLINKATHON_HOST` defaults to `127.0.0.1`). The residual exposure is the names and bytes of plain-named, size-limited, header-valid WAV and Ogg files that the streamer put in `data/sounds`.

## Observations

Not registered threats and not counted in `threats_open`. No action is required to pass the gate.

* **O-1 (T-03-05 and T-03-17, beyond L1 depth, would be open at ASVS L2).** The server's duration cap trusts numbers the file declares. For WAV it uses the `fmt` byte rate field (`sounds.py:89-92`) and for Ogg the last page's granule position (`sounds.py:104-111`). A probe run in this audit built a 1,900,044 byte, 8-bit mono 1 kHz WAV (about 1,900 seconds of audio). With an honest byte rate `clipSeconds` returned 1900.0 (`tooLong`). With the byte rate field set to 4,000,000 it returned 0.475 (`ok`, so listed and served). The overlay's backstop (`sound.js:63-64`) then rejects it, but only after `decodeAudioData` has decoded the whole clip, so the transient allocation in OBS is not prevented. Likelihood is low because the file must be placed in the streamer's own `data/sounds` folder (a downloaded sound pack is the realistic route). A fix for a later phase: for PCM compute seconds from sample rate, channels and bits per sample and reject a file whose byte rate disagrees, and treat the Ogg granule as advisory with a tighter size cap.
* **O-2.** The sound file names a streamer selects reach `/api/public` and `/ws` through the public config (`tests/test_sounds.py:314`). Names only, no path, no listing. The same is true of `themeFile`. Consistent with invariant 4, noted for completeness.
* **O-3.** `findSound` checks the entry and `FileResponse` opens the path afterwards, so a symlink swapped in between check and open is not caught. It needs write access to the data folder, which already is the trust anchor. Not a gate item at L1.
* **O-4.** `docs/handoff.md:84` already lists that `getThemes` returns a folder path behind the token; the sounds listing does not. Pre-existing and tracked.
* **O-5.** `03-01-SUMMARY.md` has no `## Threat Flags` section (the other six summaries each say "None"). The plan 03-01 register already covers the routes it added, so nothing is unmapped.

## Unregistered Flags

None. Every `## Threat Flags` section present (plans 03-02 through 03-07) reads "None", and the diff `5635f2c..HEAD` adds exactly two routes, `GET /sounds/{name}` (T-03-01 to T-03-09) and `GET /api/sounds` (T-03-07), and no write route (invariant 5 holds).

## Audit Notes

* Scope: `git diff 5635f2c HEAD` outside `.planning` (32 files), read at `38c55b1` on branch `gsd/phase-03-slot-effects-and-sound-packs`.
* Run in this audit: `.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider tests/test_sounds.py tests/test_core.py tests/test_api.py tests/test_secrets.py` gave 123 passed, 1 skipped (the case-sensitive folder test). A second run of the 11 threat-relevant sound tests (symlink, 5 device names, hostile names, listing token, disk clearing, 0.2.0 load, save refusal) gave 11 passed, 0 skipped, so no skip hides a control.
* Not run in this audit: the Playwright check scripts (`tests/checkSounds.py`, `checkSlotEffects.py`, `checkSoundsDashboard.py`, `checkSlotTable.py`) and `packaging/smokeTest.ps1 -Build`. Overlay and dashboard controls (T-03-15 to T-03-28, T-03-29) were verified by reading the code at the cited lines, which is the L1 depth. The phase's handoff rows record the browser and exe runs and say the exe run predates the review fixes. Port 8777, the real data folder, the Plinkathon folder under LOCALAPPDATA and OBS were not touched.
* Not verified anywhere: playback in a real OBS browser source (`docs/handoff.md:45`).
* gitleaks and semgrep were not run. The secret check was a grep of the phase diff.

## Security Audit Trail

| Audit Date | Threats Total | Closed | Open | Run By |
|------------|---------------|--------|------|--------|
| 2026-12-09 | 32 | 31 | 1 (0 blocking) | gsd-security-auditor |

## Sign-Off

- [x] All threats have a disposition (mitigate / accept / transfer)
- [ ] Accepted risks documented in Accepted Risks Log (T-03-09 waits on the owner, see Open Owner Items)
- [x] `threats_open: 0` confirmed (no open threat at or above `high`)
- [x] `status: verified` set in frontmatter (gate satisfied; one non-blocking owner item remains open)

Approval: verified 2026-12-09, with owner question 1 still open.

_Auditor: gsd-security-auditor_
