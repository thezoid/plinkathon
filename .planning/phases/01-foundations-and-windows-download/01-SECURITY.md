---
phase: "01"
slug: "foundations-and-windows-download"
status: verified
threats_open: 0
asvs_level: 1
block_on: high
created: "2026-12-09"
---

# Phase 01: Security

Per-phase security record: trust boundaries, threat register, accepted risks and audit trail. The public disclosure policy is the repo's `SECURITY.md`.

## Trust boundaries

| Boundary | Description | Data crossing |
|----------|-------------|---------------|
| Browser or tool to the local API | Requests from this PC may skip the token when `allowLocalWithoutToken` is on and `isLocal` holds; everything else needs it | Settings, API token, output URLs and headers |
| Plinkathon to downstream timers and bots | Outputs send results to URLs the streamer configures | Result values, optional signing |
| Settings export file | A file the streamer may share | Settings without secrets or header values; URLs and bodies stay |
| Windows zip | A download run on the streamer's PC | Program files, license, source and notices |

## Threat register

Built from the threat models in the five PLAN.md files and checked against the code at commit 859cd86.

| Threat ID | Category | Component | Severity | Disposition | Mitigation evidence | Status |
|-----------|----------|-----------|----------|-------------|---------------------|--------|
| T-01-01 | Spoofing | `isLocal`, Host header | high | mitigate | security.py:25 `localHostHeader` (fullmatch of 127.0.0.1, localhost or [::1], optional port) and :50-52 (exactly one Host header, must match). Tests: test_trust.py `testOneChangedThingNeedsTheToken` (:47-67: other.example, 127.0.0.1.other.example, 127.0.0.1@other.example, "localhost."), `testPlainLocalHostFormsNeedNoToken` (:35). Mutation: isLocal reduced to `return True` in a scratch copy fails test_trust.py. | CLOSED |
| T-01-02 | Elevation of privilege | `isLocal`, tunnel or proxy requests | high | mitigate | security.py:28-31 `forwardedHeaders` (the 10 planned names), :42-43 `hasForwardedHeader` (also any `x-forwarded-*`), :55. `proxy_headers=False` at `__main__.py:73`. Every start path goes through `main()` (Dockerfile CMD, run.ps1, run.bat, run.sh, `pyproject` script, `packaging/entry.py`), and nothing else calls uvicorn. Tests: `testOneChangedThingNeedsTheToken` (X-Forwarded-For, X-Forwarded-Host, Forwarded, Via, X-Real-IP, CF-Connecting-IP), `testMainHandsUvicornTheAppWithProxyHeadersOff` (:80), `testRealServerJudgesEachRequest` (:13, FORWARDED_ALLOW_IPS=*). Mutation: `proxy_headers=True` fails :80. | CLOSED |
| T-01-03 | Tampering | write routes without a body, Origin null | medium | mitigate | security.py:53-54 (`Origin: null` is never local); `requireAuth` still accepts the token. Tests: `testOneChangedThingNeedsTheToken[Origin=null]`, `testRealServerJudgesEachRequest` (:30, POST peek with Origin null gives 401). | CLOSED |
| T-01-04 | Spoofing | tunnel that sends Host localhost and no header | medium | mitigate (by documentation, residual by design) | Setting text config.py:383-387 ("Turn this off if you use a tunnel or proxy"), README.md:171, SECURITY.md:22 (known gap and what to do), docs/decisions.md entry 14, docs/handoff.md known limitations. The rule cannot detect this case, as the plan states. | CLOSED |
| T-01-05 | Denial of service | normal local use refused by a strict rule | low | mitigate | Tests: `testPlainLocalHostFormsNeedNoToken` (:35), `testNormalLocalWritesNeedNoToken` (:40, JSON POST and same-origin dashboard write). | CLOSED |
| T-01-SC (01-01) | Tampering | pip installs | high | mitigate | No new package: pyproject.toml, requirements.txt and requirements-dev.txt were last touched by 70cdadb, which predates the phase. | CLOSED |
| T-01-06 | Information disclosure | export and defaults, fields marked secret | high | mitigate | redact.py:52-57 and :74-77 `withoutSecrets` is driven by the schema `widget == "secret"` hint. Used by app.py:110 (`getDefaults`) and app.py:116 (`exportSettings`). No `secretPaths`, `secretFields` or `stripSecrets` remains in plinkathon/, tests/ or docs/ (grep). Tests: test_secrets.py `testAddedSecretFieldIsStrippedFromDefaultsAndExport` (:65, probe field stripped with no second list), `testPlainFieldSharingASecretNameStays` (:78), `testRealSettingsExportHasNoSecrets` (:85). Browser check run here: "export holds no secret or header value" ok. | CLOSED |
| T-01-07 | Information disclosure | export, output header values | high | mitigate | config.py:311 `secretPart="headerValues"` on `OutputTarget.headers`. redact.py:13-15 and :56-57 keep header names only. `parseHeaders` drops lines with no colon. Tests: `testHeaderNamesStayInOrderAndValuesGo` (:93). Mutation: removing the `secretPart` branch fails it. checkExport.py was run here: the marker value is absent from the downloaded file and "Authorization:" is present. | CLOSED |
| T-01-08 | Information disclosure | export, keys inside output URLs and bodies | medium | accept | Owner's decision in 01-CONTEXT.md (Settings export). The warning is in place: dashboard.js:811 toast, README.md:172, docs/customizing.md:14. checkExport.py "export message warns about keys" ok. See accepted-risk log below. | CLOSED (accepted) |
| T-01-09 | Information disclosure | import, header values saved on this PC | medium | mitigate | dashboard.js:816-824 `completeTargets` fills gaps only from `itemDefaults` of the schema, never from `ui.draft`. importSettings:836-841 replaces `targets` with the file's list. checkExport.py run here: "saved header has the name and no value" (the draft held a marker value, the saved header is exactly "Authorization:") and "output without a headers key imports as an empty box". The 01-02 summary said no test asserts this, but the browser script does cover it. | CLOSED |
| T-01-10 | Information disclosure | `POST /api/settings/export` | low | mitigate | app.py:113 `dependencies=[Depends(requireAuth)]`. Test: `testExportNeedsAccess` (test_secrets.py:123). Mutation: removing the dependency fails it. | CLOSED |
| T-01-11 | Information disclosure | `GET /api/themes` folder path | low | mitigate | app.py:124 `Depends(requireAuth)`. Test: `testPeekAndThemes` (test_api.py:118, 401 and no "folder" in the body without a token). Mutation: removing the dependency fails it. | CLOSED |
| T-01-SC (01-02) | Tampering | pip installs | high | mitigate | No package added (manifests untouched since 70cdadb). Playwright is used from the system Python only. | CLOSED |
| T-01-12 | Tampering | `queue.json` and outputs when a second copy starts | high | mitigate | `__main__.py:63` `claimPort` runs before `from .app import app` (:68). The Engine is only built in the app lifespan (app.py:29-31), so a second copy never creates one. The socket is held into `server.run(sockets=[listener])` (:75). Tests: test_paths.py `testSecondCopyStopsBeforeTouchingTheFirstCopysFiles` (:172, real processes, byte-for-byte files, exit 1) and `testTwoCopiesStartedTogetherRunStartupOnce` (:197). Mutation: removing the `claimPort` call fails :172. Residual outside the declared scope: two copies on different ports sharing one data folder, documented at docs/handoff.md:95 and README.md:156. | CLOSED |
| T-01-13 | Tampering | data split over two folders after a write failure | medium | mitigate | paths.py:47-61 `folderProblem` creates the folder, writes a temp file, never picks another folder. `serve()` at `__main__.py:61-66` prints the message and raises `SystemExit(1)`. `Engine` (engine.py:44) and `SettingsStore` (config.py:421) both resolve through `paths.dataDir()`. Test: `testFolderProblemNamesTheFolderAndTheSetting` (test_paths.py:115) and `testRealProcessKeepsEveryFileInOneDataFolder` (:94). The failure test is at function level, and the `serve()` wiring was verified by reading. | CLOSED |
| T-01-14 | Information disclosure | settings.json with the API token in the data folder | low | accept | Default is the account's own profile folder (paths.py:33-35). See accepted-risk log. | CLOSED (accepted) |
| T-01-15 | Tampering | `data` folder placed next to the exe by someone else | low | accept | Startup prints the folder and the reason: `__main__.py:58-59`. See accepted-risk log. | CLOSED (accepted) |
| T-01-SC (01-03) | Tampering | pip installs | high | mitigate | Standard library only. Manifests unchanged. | CLOSED |
| T-01-16 | Information disclosure | zip contents | high | mitigate | build.ps1:84-91 `makeStage` copies only the PyInstaller output, and :100-104 adds LICENSE and START-HERE. smokeTest.ps1:187-200 fails on `data`, `.venv`, `.git`, settings.json, queue.json, results.jsonl, .env and on backslash entry names. The zip in `dist/` was inspected here: 124 entries, 0 forbidden names, no backslashes, one top folder, LICENSE, SOURCE.txt, THIRD_PARTY_NOTICES.txt, START-HERE.txt and plinkathon.exe present. | CLOSED |
| T-01-17 | Tampering | untested dependency versions in the exe | medium | mitigate | requirements.lock:4-36: every line uses `==`, marker at :26. build.ps1:53 `--no-deps`, :54 `pip check`, :59-70 `checkNoticeVersions`. `pip-audit --no-deps -r packaging/requirements.lock` re-run here on 2026-12-09: no known vulnerabilities. The suite run on locked versions is recorded in 01-04-SUMMARY.md and was not re-run. | CLOSED |
| T-01-18 | Repudiation | SOURCE.txt naming the wrong source | medium | mitigate | build.ps1:106-128 `writeSource` reads the version and URL from code and the commit and tree state from git. smokeTest.ps1:213-223 compares them. The built zip's SOURCE.txt says "Working tree: modified" with commit 5a6b2db, so the modified-tree wording works. The prohibition (never present modified files as the exact source) holds. | CLOSED |
| T-01-19 | Spoofing | unsigned exe can be imitated | medium | accept | Signing is deferred (REL-06). build.ps1:214-215 writes SHA256SUMS (present in `dist/`). packaging/startHere.txt:9-11 says to run it only when it came from the project's GitHub page. See accepted-risk log. | CLOSED (accepted) |
| T-01-20 | Tampering | smoke test touching real data or other processes | medium | mitigate | smokeTest.ps1:85-86 `startExe` throws unless LOCALAPPDATA (and PLINKATHON_DATA when set) is below the scratch folder. :103-110 `stopExe` uses `Stop-Process -Id` on its own process. :418-428 `cleanUp` stops only recorded ids whose path is under scratch and removes only the scratch folder. :437-443 compares the real folder before and after. | CLOSED |
| T-01-SC (01-04) | Tampering | pip installs of PyInstaller, hooks, pip-licenses | high | mitigate | Exact pins (pyinstaller 6.22.3, hooks-contrib 2026.11, pip-licenses 6.0.1) below the marker in requirements.lock. Installed only into `build/venv` (build.ps1:45-53). App manifests unchanged. | CLOSED |
| T-01-21 | Information disclosure | recorded results and docs in a public repo | medium | mitigate | gitleaks re-run here: 64 commits scanned, no leaks found. A literal search for user profile paths gives one hit, at 01-05-SUMMARY.md:206, which quotes a CI runner account name from an upstream wheel, not a person or this PC. No home path appears in README, docs, packaging or SECURITY.md. | CLOSED |
| T-01-22 | Repudiation | docs that promise more than was checked | medium | mitigate | docs/handoff.md:30-42 "Not verified yet" lists a clean Windows 11 PC, browser open from the exe, the py launcher case and a strict execution policy. :26 gives one result per shell with its version. The Docker row states it ran at 20e2b81 and that later changes were not re-run. The test count in the handoff (112) equals the collected count at HEAD (111 passed plus 1 skipped). README.md:171 and SECURITY.md:22 name the tunnel case. | CLOSED |
| T-01-23 | Denial of service | `checkRunScripts.ps1` stopping or deleting things it did not create | medium | mitigate | checkRunScripts.ps1:98-104 `stopTree` uses `taskkill /PID <own id> /T`. :106-138 leftovers are matched only under the script's own clone path. :157-182 a separate clone per script. :184-198 `removeScratch` refuses any folder outside TEMP. | CLOSED |
| T-01-SC (01-05) | Tampering | pip installs in scratch clones | high | mitigate | The run scripts install the existing requirements.txt, which is unchanged. | CLOSED |

## Accepted risks log

| Risk ID | Threat ref | Rationale | Accepted by | Date |
|---------|------------|-----------|-------------|------|
| AR-01 | T-01-08 | Output URLs and bodies stay in exports and may hold keys; the export message and docs say so | Owner (01-CONTEXT.md) | 2026-12-08 |
| AR-02 | T-01-14 | `settings.json` with the API token sits in the user's own profile folder, or a folder the user picked | Plan 01-03 | 2026-12-08 |
| AR-03 | T-01-15 | A `data` folder next to the exe can be planted only by someone who can also replace the exe; startup names the folder in use | Plan 01-03 | 2026-12-08 |
| AR-04 | T-01-19 | The exe is unsigned until REL-06; SHA256SUMS is produced and START-HERE.txt says to download it only from the project page | Plan 01-04 | 2026-12-08 |

## Open item for the owner (not in the register yet)

UF-1, tampering through settings import: import merges whole sections, including `access.apiToken`, `access.allowLocalWithoutToken`, `obs.host`, `obs.password` and `outputs.signingSecret`, once the user presses Save. Exports never hold these, so only a hand-made file does this. It waits on the owner's choice (protect, ask or leave) and gets a threat ID then.

## Security audit trail

| Audit date | Threats total | Closed | Open | Run by |
|------------|---------------|--------|------|--------|
| 2026-12-09 | 28 | 28 | 0 | gsd-security-auditor, ASVS level 1 |

## Sign-off

- [x] All threats have a disposition (mitigate, accept or transfer)
- [x] Accepted risks are in the accepted risks log
- [x] `threats_open: 0` confirmed
- [x] `status: verified` set in the frontmatter

Approval: verified 2026-12-09
