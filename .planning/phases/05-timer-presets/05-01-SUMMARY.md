---
phase: 05-timer-presets
plan: 01
subsystem: output-presets
tags: [presets, schema-hint, uuid5, contract-tests, fixtures]

requires:
  - phase: 04-bigger-moments
    provides: the old-settings fixture method and the objectList schema hint pattern
provides:
  - plinkathon/presets.py with outputPresets, the one list of seven output presets
  - presets on the targets schema property of GET /api/settings/schema
  - the dropGuid template variable (uuid5 of the dropId)
  - recorded requests for Subathon Manager, Mix It Up and Stagetimer and their contract tests
affects: [05-02, 05-03, 05-04, 05-05]

actuals:
  tokens: 4800
  tasks: 2
  commits: 3
plan_head_before: a1b7bab92fe2eef1d4d046d5fc567b7434d4c79d
plan_head_after: a85d8d9fe77539ebc28531dcbde78a23e3320541
commits: 3

tech-stack:
  added: []
  patterns:
    - "Presets are plain JSON-safe dicts in a module that config.py imports, never the reverse"
    - "One recorded request per timer preset, compared with buildRequest and with what a Receiver got"

key-files:
  created:
    - plinkathon/presets.py
    - tests/test_presets.py
    - tests/fixtures/presets/subathonManager.json
    - tests/fixtures/presets/mixItUp.json
    - tests/fixtures/presets/stagetimer.json
  modified:
    - plinkathon/config.py
    - plinkathon/templates.py
    - tests/fixtures/README.md

key-decisions:
  - "The Subathon Manager and Mix It Up presets leave Content-Type out of headers, because buildRequest adds it and an export would strip an empty value that blocks it"
  - "dropGuid is added to templateValues only, so {json}, /ws and OBS payloads keep their shape"

patterns-established:
  - "Adding a preset is an entry in presets.py, a fixture in tests/fixtures/presets and a key in the parametrized contract tests"

requirements-completed: [TMR-01, TMR-02, TMR-03]

coverage:
  - id: D1
    description: "GET /api/settings/schema with no token lists seven presets in the planned order with key, label and target, and holds neither the API token nor the signing secret"
    requirement: TMR-01
    verification:
      - kind: integration
        ref: "tests/test_presets.py#testSchemaHandsOutPresetsWithoutAToken"
        status: pass
      - kind: unit
        ref: "tests/test_presets.py#testPresetOrderAndLabels"
        status: pass
    human_judgment: false
  - id: D2
    description: "The Subathon Manager preset sends POST to port 14040 with type ExternalSub, amount 1, seconds as a number, points equal to the sub count, the viewer and a GUID id, equal to its recorded request"
    requirement: TMR-01
    verification:
      - kind: unit
        ref: "tests/test_presets.py#testPresetBuildsItsRecordedRequest"
        status: pass
      - kind: integration
        ref: "tests/test_presets.py#testPresetSendsItsRecordedRequestThroughTheApp"
        status: pass
    human_judgment: false
  - id: D3
    description: "A result keeps one dropGuid across resends, two results and two Send tests get different ones"
    requirement: TMR-01
    verification:
      - kind: integration
        ref: "tests/test_presets.py#testResendCarriesTheSameGuidAndTwoTestsCarryTwo"
        status: pass
      - kind: unit
        ref: "tests/test_presets.py#testDropGuidIsStablePerDropAndDiffersBetweenDrops"
        status: pass
    human_judgment: false
  - id: D4
    description: "The Mix It Up preset sends its recorded POST with Platform Twitch, Arguments seconds then viewer and IgnoreRequirements false; a viewer name with quotes still gives parseable JSON"
    requirement: TMR-02
    verification:
      - kind: unit
        ref: "tests/test_presets.py#testMixItUpBodyKeepsQuotesInANameParseable"
        status: pass
    human_judgment: false
  - id: D5
    description: "The Stagetimer preset sends its recorded GET over https with a bearer header, nothing about the viewer, and an export keeps the header name and drops the key"
    requirement: TMR-03
    verification:
      - kind: unit
        ref: "tests/test_presets.py#testStagetimerSendsNothingAboutTheViewer"
        status: pass
      - kind: integration
        ref: "tests/test_presets.py#testStagetimerExportKeepsTheHeaderNameAndDropsTheKey"
        status: pass
    human_judgment: false
  - id: D6
    description: "Each timer preset carries check info matching its fixture and saying documentation, never a replay; no preset carries a secret and no output exists by default"
    requirement: TMR-03
    verification:
      - kind: unit
        ref: "tests/test_presets.py#testTimerPresetsCarryCheckInfoThatMatchesTheirFixture"
        status: pass
      - kind: unit
        ref: "tests/test_presets.py#testNoPresetCarriesASecret"
        status: pass
      - kind: unit
        ref: "tests/test_presets.py#testNoPresetIsEverADefaultOutput"
        status: pass
    human_judgment: false

duration: 40min
completed: 2026-12-09
status: complete
---

# Phase 5 Plan 01: Output presets as server data Summary

**Seven output presets now live in `plinkathon/presets.py` and reach the dashboard through the `targets` schema hint, with a `{dropGuid}` variable for Subathon Manager and a recorded request plus contract test for each timer preset.**

## Performance

- **Duration:** about 40 min
- **Completed:** 2026-12-09
- **Tasks:** 2 of 2
- **Files modified:** 8 (5 created)
- **Tests:** 380 passed, 2 skipped (baseline 356 passed, 2 skipped; 24 new)

## Accomplishments

- `plinkathon/presets.py` (104 lines): the four dashboard presets moved unchanged (keys, labels, targets, the Streamer.bot body with real newlines), plus `subathonManager`, `mixItUp` and `stagetimer`, each with `check` and two `help` lines. It imports nothing from `config.py`.
- `config.py` imports `outputPresets` and passes `presets=outputPresets` in the `targets` hint; the module docstring names it.
- `templates.py`: `dropGuidNamespace`, `dropGuid` in `templateValues` right after `dropId`, and the variable row "Unique id for this ball, as a GUID". `buildPayload` is untouched.
- `tests/test_presets.py` (248 lines) and three fixtures in `tests/fixtures/presets/`, with a README paragraph. The contract test runs two ways per timer preset: `buildRequest` and a request a `Receiver` got through the app.
- The dashboard still has its own copy of the four old presets in `dashboard.js`; plan 05-03 switches it to the schema list, as planned.

## Task Commits

1. **Task 1: Subathon Manager output from the schema's preset sends exact seconds with a GUID id** - `95ef454` (feat)
2. **Task 2: Mix It Up and Stagetimer presets match their recorded requests** - `ebdadee` (feat)
3. **Fixture wording so the ExternalSub acceptance grep counts one line** - `a85d8d9` (test)

## Decisions Made

See Assumptions. The plan's design was followed as written.

## Assumptions

Provisional owner decisions from the plan, each with the one place to change it.

* **Presets live in `presets.py` and reach the dashboard as `presets` on the `targets` property.** Change: the hint in `config.py`.
* **Subathon Manager body uses `"points":{count}` and `"user":"{user}"`.** Alternatives: a fixed points value, or the fixed user `Plinkathon`. Change: `subathonManagerBody` in `presets.py` and the `json` of its fixture.
* **The variable name `dropGuid` and its uuid5 derivation.** Change: `templates.py`, the Subathon Manager body and its fixture. `dropGuidNamespace` (a uuid4 generated once and pasted in) has one role: it fixes every id ever sent. The fixture stores the uuid5 of `fixture01` under it, so changing the namespace fails the contract test on purpose.
* **Mix It Up sends `"Platform":"Twitch"`, `"Arguments":"{resultSeconds} {user}"` and `"IgnoreRequirements":false`.** 05-RESEARCH owner question 5 asks about `true`. Change: `mixItUpBody` in `presets.py` and its fixture.
* **The Stagetimer preset exists.** To remove it: delete the `stagetimer` entry, its fixture and its key in `timerKeys` in the tests.
* **The Subathon Manager preset exists** (AGPL-3.0-only product; Plinkathon only sends HTTP requests). To remove it: delete the `subathonManager` entry, its fixture and its key in `timerKeys`.
* **Help copy** is the 05-UI-SPEC text, with Subathon Manager line 2 reworded as 05-RESEARCH Finding 2 corrects it, and Mix It Up line 1 ended with the place research found (opening `http://localhost:8911/api/v2/commands`). Change: `help` in `presets.py`.
* **Tier 2:** `headers` is the empty string (written out) on the two JSON presets, so `Content-Type` comes from `buildRequest`. The fixtures assert the header that goes out. Revert by adding a `Content-Type` line, at the cost of the export problem noted in key-decisions.
* **Tier 2:** the sample values in the tests (`fixture01`, `fixture_viewer`, 90 second sub) are made up and live in `tests/test_presets.py` (`sampleEntry`), copied from the `test_core.py` shape because test modules import helpers only from `conftest.py`.

**Documentation reads (all fetched with a plain HTTP request on 2026-12-09, no personal detail sent):**

* Subathon Manager docs page and its release list: fetched. v2.0.5 is still marked Latest, so the version stays `v2.0.5`. The page matches research on the request shape (`type`, `amount`, `seconds`, `points`, `user`, `id`, "Supplied values are affected by active multipliers"). The source files were not re-read; the research reading stands for those.
* Mix It Up developer API page: fetched, "Developer API v2.0.0", "Last updated July 19, 2026", base URL `http://localhost:8911/api/v2`, `POST /commands/{commandId}`, `RunCommandParameters`, example body equal to the preset. It names no place in the app for the command id, only `GET /commands`. `https://mixitup.bot/desktopapidocs/` still returns 404.
* Stagetimer API page: fetched, `GET /v1/add_time` with `room_id`, `amount` like `30s`, bearer header form, "The API is accessible with any paid license".
* Nothing differed from 05-RESEARCH on anything not locked, and nothing contradicted a locked request shape.

## Deviations from Plan

None - plan executed exactly as written. The only extra step was a one-line wording change in the Subathon Manager fixture's `source` (commit `a85d8d9`) so the plan's grep for `ExternalSub` prints 1 rather than 2.

## Issues Encountered

None. `ruff` is not installed in `.venv`, so no lint run; style follows the surrounding code.

## Known Stubs

None. The `PASTE_COMMAND_ID`, `PASTE_ROOM_ID` and `PASTE_API_KEY` placeholders are the intended visible placeholders (05-CONTEXT), not stubs.

## Deferred

* Docs: `docs/architecture.md`, `docs/decisions.md`, `README.md` and `docs/handoff.md` do not yet describe presets, `dropGuid` or the check info. Not in this plan's `files_modified`; the docs plan in this phase covers them.
* `dashboard.js` still holds its own `outputPresets` object (line 23). Plan 05-03 replaces it with `prop.presets`.
* Subathon Manager's docs say a `user` of `SYSTEM` makes the event a Simulated source, and a blank `user` defaults to "External". A viewer literally named SYSTEM would be treated as simulated. Not handled; rare, and the alternative (a fixed user) is an owner decision above.
* `https://mixitup.bot/desktopapidocs/` (the "Full REST documentation" the developer-api page links to) still answers 404, so the Mix It Up check stays at the developer-api page.

## Threat Flags

None beyond the plan's register. The register's mitigations are covered: T-05-01 (placeholder-only header values, no secret in the schema text), T-05-02 (quote-in-name test), T-05-03 (https and no viewer in the Stagetimer request), T-05-04 (export test), T-05-05 (dropGuid stable on resend, new per result and per Send test).

## Verification

* `.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider`: 380 passed, 2 skipped.
* Acceptance greps: `outputPresets` in presets.py 2, `presets=outputPresets` in config.py 1, `dropGuid` in templates.py 4, `ExternalSub` in the Subathon Manager fixture 1, config imports in presets.py 0, `PASTE_COMMAND_ID` 2, `api.stagetimer.io` in its fixture 1, `IgnoreRequirements` in its fixture 1, `presets/` in the fixtures README 1, `replayed on this PC` in the fixtures 0. `presets.py` 104 lines, `test_presets.py` 248 lines.
* No em dash in any changed file (`git grep` for the byte sequence prints nothing).
* Nothing was sent to a real Subathon Manager, Mix It Up or Stagetimer: pytest used `httpx.MockTransport`.

## Self-Check: PASSED

_Implementer: gsd-executor_
