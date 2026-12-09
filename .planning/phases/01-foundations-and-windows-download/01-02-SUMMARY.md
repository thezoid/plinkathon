---
phase: 01-foundations-and-windows-download
plan: 02
subsystem: api
tags: [pydantic, json-schema, secrets, settings-export, fastapi, playwright]

requires:
  - phase: 01-foundations-and-windows-download
    provides: "plan 01-01: strict isLocal and the localClient and startServer fixtures"
provides:
  - "redact.withoutSecrets(data, model): strips by the schema's secret widget hint and the secretPart headerValues hint, nothing else"
  - "POST /api/settings/export (requireAuth): the draft as typed, minus secrets and output header values"
  - "GET /api/settings/defaults uses the same function; secretPaths, the old withoutSecrets and the JS secretFields and stripSecrets are gone"
  - "Import that completes outputs from the file with schema defaults and asks for header values"
  - "GET /api/themes needs access; Trust this PC description matches the 01-01 rule"
  - "tests/checkExport.py: scripted browser check of Export and Import"
affects: [01-03, 01-05, README trust wording, docs/handoff.md]

actuals:
  tokens: 5200
  tasks: 3
  commits: 5

tech-stack:
  added: []
  patterns:
    - "A secret is a schema hint on a field. Server code reads the hint from model_json_schema(); no module keeps a list of secret names or paths"
    - "Stripping follows the schema position and the data together, so a plain field with a secret's name stays"

key-files:
  created:
    - plinkathon/redact.py
    - tests/test_secrets.py
    - tests/checkExport.py
  modified:
    - plinkathon/config.py
    - plinkathon/app.py
    - plinkathon/static/dashboard.js
    - tests/test_api.py
    - docs/customizing.md

key-decisions:
  - "Strip on the server through POST /api/settings/export, not in the browser, so there is one implementation and pytest covers it"
  - "Imported outputs get header values from nowhere: not from the current draft, only from the file or empty"

patterns-established:
  - "To make a new field secret: add json_schema_extra=widget('secret') in config.py. Nothing else"
  - "tests/checkExport.py style: standalone script, project .venv for the server, system Python for Playwright, one ok or FAIL line per check"

requirements-completed: [FND-02]

coverage:
  - id: D1
    description: "A field added with the secret hint is missing from defaults and export with no other file edited, in a nested model, list, Optional model, dict and self-referencing model"
    requirement: FND-02
    verification:
      - kind: unit
        ref: "tests/test_secrets.py#testAddedSecretFieldIsStrippedFromDefaultsAndExport"
        status: pass
    human_judgment: false
  - id: D2
    description: "A plain field sharing a name with a secret in another section stays in the export (adjacency)"
    requirement: FND-02
    verification:
      - kind: unit
        ref: "tests/test_secrets.py#testPlainFieldSharingASecretNameStays"
        status: pass
    human_judgment: false
  - id: D3
    description: "The real settings export holds no API token, signing secret or OBS password; header values are gone, names and URL and body stay in order"
    requirement: FND-02
    verification:
      - kind: unit
        ref: "tests/test_secrets.py#testRealSettingsExportHasNoSecrets, testHeaderNamesStayInOrderAndValuesGo"
        status: pass
      - kind: integration
        ref: "tests/checkExport.py: export holds no secret or header value, export keeps header names and the URL"
        status: pass
    human_judgment: false
  - id: D4
    description: "Empty draft, missing or empty output list, output without headers and an unset optional section export unchanged with 200 (empty)"
    requirement: FND-02
    verification:
      - kind: unit
        ref: "tests/test_secrets.py#testPartialDraftsExportUnchanged (7 cases)"
        status: pass
    human_judgment: false
  - id: D5
    description: "An exported file imports and saves; this PC's token, secret and OBS password are unchanged; header names come back empty and the message says to fill them in; a test send still returns a record"
    requirement: FND-02
    verification:
      - kind: unit
        ref: "tests/test_secrets.py#testExportedFileImportsAndSavesWithoutTouchingSecrets"
        status: pass
      - kind: integration
        ref: "tests/checkExport.py: import asks for header values, secrets unchanged after import and save, saved header has the name and no value, output without a headers key imports as an empty box"
        status: pass
    human_judgment: false
  - id: D6
    description: "POST /api/settings/export and GET /api/themes answer 401 from another machine without the token, and the themes answer holds no folder path"
    requirement: FND-02
    verification:
      - kind: unit
        ref: "tests/test_secrets.py#testExportNeedsAccess, tests/test_api.py#testPeekAndThemes"
        status: pass
    human_judgment: false
  - id: D7
    description: "The export message and the Trust this PC description read well to a streamer"
    verification: []
    human_judgment: true
    rationale: "Copy wording is judged by taste. Text is exactly as the plan specified; a browser check confirms the export message appears and holds 'may hold keys'"

duration: 13min
completed: 2026-12-08
status: complete
plan_head_before: 2756d60e9daf6628105bb95d8c9b62e5a51571f1
plan_head_after: 6383fde6d4087bf05ce62c38ce7abc9595f3c96b
commits: 5
---

# Phase 1 Plan 02: Schema-derived secrets and safe settings export Summary

**The schema's `secret` hint is now the only definition of a secret: one `redact.withoutSecrets` strips defaults and the new server-side export, output header values leave as names only, import fills what a file omits, and a test that adds a hinted field and edits nothing else proves it.**

## Performance

- **Duration:** about 13 min (start time was not recorded; taken from the end of plan 01-01 at 02:41Z)
- **Completed:** 2026-12-09T02:55Z (2026-12-08 21:55 US Eastern)
- **Tasks:** 3 (task 1 is the tracer)
- **Files modified:** 8 (7 in the plan plus `docs/customizing.md`, see Deviations)

## Accomplishments

- `redact.py` walks the data and `model_json_schema()` together: it follows `$ref`, `anyOf` and `allOf`, handles lists, dicts of models, Optional models and self-referencing models, and drops a key whose node says `widget: secret`. A node with `secretPart: headerValues` becomes header names only.
- `GET /api/settings/defaults` and the new `POST /api/settings/export` call the same function. The export works on the unsaved draft and validates and saves nothing.
- The dashboard downloads the server's answer, shows the longer message for 9000 ms, and shows the error toast and downloads nothing when the request fails.
- Import completes every imported output with the schema defaults (no more `undefined` in the headers box), never copies header values from the current draft, and asks for header values when a name has none.
- `GET /api/themes` needs access; the "Trust this PC" description matches the rule 01-01 enforces.

## Task Commits

1. **Task 1 RED: probe tests for export and defaults** - `df69178` (test)
2. **Task 1 GREEN: schema-derived secrets and server export** - `dd3d8a1` (feat)
3. **Task 2: import without header values, browser check** - `ddd5c0a` (feat)
4. **Task 3: themes path needs access, trust text** - `b0dd2c4` (fix)
5. **Docs: what an export leaves out** - `6383fde` (docs)

**Plan metadata:** committed after this file (docs: complete plan).

## Proof the new tests fail on the old behaviour

- **Server export, RED run at `df69178`:** all 12 new tests failed before `redact.py` and the route existed (the route returned 404).
- **Old stripper on the probe model:** the old `withoutSecrets(data)` from `df69178`, run in a scratch process on `ProbeSettings().model_dump()`, left all five probe secrets in the output (`['fake-probe-secret', 'fake-probe-listed', 'fake-probe-optional', 'fake-probe-mapped', 'fake-probe-selfref']`). So a field added with the hint alone was leaking under the old fixed list.
- **Browser check, old dashboard (`df69178`):** `python tests/checkExport.py` failed (the export message never contained "may hold keys").
- **Browser check, dashboard after task 1 only (`dd3d8a1`):** two checks failed: "import asks for header values" (message was "Imported 8 sections. Check them, then save.") and "output without a headers key imports as an empty box" (the box held `'undefined'`).
- **Themes:** `testPeekAndThemes` failed with `200 == 401` before the one-line change.
- Tracer gate: auto mode is off and the tracer's `<verify>` is automated only, so `tests/test_secrets.py` was re-run after the fix (12 passed) before task 2 started.

## Files Created/Modified

- `plinkathon/redact.py` - new: `withoutSecrets`, `stripNode`, `headerNames` and small helpers
- `plinkathon/config.py` - `secretPart="headerValues"` on `OutputTarget.headers`; `secretPaths` and old `withoutSecrets` removed; module docstring documents both hints; Trust this PC description
- `plinkathon/app.py` - `POST /api/settings/export`, defaults use `withoutSecrets(..., Settings)`, `requireAuth` on `GET /api/themes`
- `plinkathon/static/dashboard.js` - `secretFields` and `stripSecrets` removed; async `exportSettings`; `toast(message, isError, ms)`; `completeTargets`; import message
- `tests/test_secrets.py` - new, 13 cases (7 test functions, one with 7 parameters)
- `tests/checkExport.py` - new script, not collected by pytest
- `tests/test_api.py` - `testPeekAndThemes` asserts 401 without the token
- `docs/customizing.md` - one line about what Export leaves out and keeps

## Decisions Made

- Stripping runs on the server (plan decision, Tier 2); see Assumptions.
- Imported outputs never receive values from the draft on this PC (prohibition 2, judged by reading `completeTargets`: it only reads the imported object and the schema defaults).

## Deviations from Plan

**1. [Rule 2 - Missing critical functionality] Corrected the user doc line about exports**
- **Found during:** final scan of docs for the old wording
- **Issue:** `docs/customizing.md` said exports leave out the token, signing secret and OBS password. After this plan that is incomplete, and it omits the warning that URLs and bodies may hold keys (the plan's first prohibition is about not overstating what is stripped).
- **Fix:** one sentence rewritten to name header values, the kept header names and the keys warning.
- **Files modified:** `docs/customizing.md` (outside the plan's `files_modified`)
- **Commit:** `6383fde`

**Total deviations:** 1 auto-fixed (1 missing doc accuracy). **Impact:** the plan's "only the seven files changed" check now reads eight; the extra file is a one-line doc change.

Not a deviation: while editing, my first scripted edit of `app.py` and `config.py` wrote Windows line endings into files the repo keeps as LF; I converted both back before any commit (`git ls-files --eol` shows `w/lf`).

## Assumptions (Tier 2)

- **Strip on the server.** The dashboard posts its draft to `POST /api/settings/export` and downloads the answer. Why: one implementation, covered by pytest, and the export still holds unsaved changes. To reverse: port `stripNode` to JS and feed it the schema (`ui.schema` already has the hints), then delete the route.
- **Module name `redact.py`.** Plain single lowercase word, matches the project convention. Rename the file and the two imports (`app.py`) to change it.
- **Bodies in the export message.** The message says "Output URLs and bodies are included and may hold keys". The plan text only named URLs in 01-CONTEXT.md; bodies were added because a body template can hold a key too (T-01-08 accepts that). Reverse by editing the one string in `exportSettings`.
- **`dropped` sentinel.** `stripNode` returns a module-level sentinel for a secret node so parents omit the key or list element. A secret list item is removed from the list.
- **Header lines that are not `Name: value`** (blank lines, lines without a colon) are dropped from the export, and a repeated header name is exported once, because `headerNames` reuses `outputs.parseHeaders`.
- **Import field completion** keeps an imported value only when its type matches the schema default's type, otherwise it takes the default. A `null` headers key therefore becomes an empty box too.
- **`toast` third parameter** has a default of 5500 for errors and 2400 otherwise, so every existing call keeps its timing.
- **`tests/checkExport.py` selector** targets the headers box by its generated id `f-outputs.targets-0-headers`. If the id scheme in `renderObjectList` changes, update the script.

## Issues Encountered

None that blocked work. `git grep` with a leading `/` pattern was rewritten by Git Bash path conversion once; re-run with `MSYS_NO_PATHCONV=1` it printed the expected counts.

## Known Stubs

None.

## Threat Flags

None new. Register status: T-01-06 and T-01-07 mitigated and tested; T-01-08 accepted, shown in the message and in `docs/customizing.md`; T-01-09 mitigated (checked by reading `completeTargets`, no test asserts it); T-01-10 and T-01-11 mitigated with 401 tests; T-01-SC no package added.

## Deferred

- **Import can overwrite this PC's access settings (Tier 3 for the owner).** `importSettings` merges whole sections, so a file someone hands you that contains `access.apiToken`, `access.allowLocalWithoutToken`, `obs.host`/`obs.password` or `outputs.signingSecret` replaces the local values once you press Save. Exports never contain these, so only a hand-made file does this. A fix would drop secret-hinted keys on import using the same schema hint. Not done: outside this plan's scope and it changes what an import may do. `plinkathon/static/dashboard.js` `importSettings`.
- **`docs/handoff.md` status and the README user text** were not refreshed here; the plan fixed the file list and 01-05 owns the README trust wording.
- The run prints a `StarletteDeprecationWarning` about `httpx` (carried over from 01-01, from a dependency).

## Verification run

- `.venv/Scripts/python.exe -m pytest -q`: 74 passed (baseline 61, plus 13 new)
- `.venv/Scripts/python.exe -m pytest tests/test_secrets.py -q`: 13 passed
- `.venv/Scripts/python.exe -m pytest --collect-only -q` lists no test from `checkExport.py` (count 0)
- `git grep -n "signingSecret" -- plinkathon`: `config.py:331` and `engine.py:301`, `engine.py:337`; none in `dashboard.js` or `redact.py`
- `grep -c "/api/settings/export" plinkathon/static/dashboard.js`: 1; `grep -c "may hold keys"`: 1; `grep -c "through a tunnel or proxy" plinkathon/config.py`: 1
- `pyproject.toml` and `requirements-dev.txt` unchanged
- No em dash in `plinkathon` or `tests` outside the fonts (`rtk grep -rnP "\x{2014}"`)
- `gitleaks detect` over the plan's commits: no leaks found. Test secrets are obviously fake strings (`fake-...`)
- After the script ends the port is closed (the script's own "server stopped" check)

Output of `python tests/checkExport.py` (exit 0):

```
ok   export holds no secret or header value
ok   export keeps header names and the URL
ok   export message warns about keys
ok   import asks for header values
ok   secrets unchanged after import and save
ok   saved header has the name and no value
ok   output without a headers key imports as an empty box
ok   no page errors
ok   server stopped
```

- Not run: `semgrep`, `bandit`, `ruff` (not installed in the project venv; `gitleaks` is). A look at the copy by taste (export message, trust description) is left to end-of-phase UAT. No visual change was made, so no screenshot was taken.

## Next Phase Readiness

- Plan 01-03 and later can add a secret by hinting the field; nothing else needs to know.
- Plan 01-05 can describe the "Trust this PC" rule in the README using the same words as the setting.

## Self-Check: PASSED

- FOUND: plinkathon/redact.py, tests/test_secrets.py, tests/checkExport.py, plinkathon/config.py, plinkathon/app.py, plinkathon/static/dashboard.js, tests/test_api.py, docs/customizing.md
- FOUND commits: df69178, dd3d8a1, ddd5c0a, b0dd2c4, 6383fde (all ancestors of HEAD)

*Phase: 01-foundations-and-windows-download*
*Completed: 2026-12-08*
