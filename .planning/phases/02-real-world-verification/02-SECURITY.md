---
phase: "02"
slug: real-world-verification
status: verified
# threats_open = count of OPEN threats at or above workflow.security_block_on severity (the blocking gate)
threats_open: 0
asvs_level: 1
block_on: high
created: "2026-12-28"
---

# Phase 2: Security

Per-phase security contract for the runs in real OBS and the fixes they led to. Checked at ASVS L1: a mitigation counts when it is present at the cited place. Blocking on high.

Register source: the threat tables of 02-01, 02-02 and 02-03 PLAN.md. A security reviewer checked every row at `1a450a4` by reading and by running it against a fake OBS. The reviewer found T-02-06 open (low), one product invariant broken (outputs never raise), and one threat in no register (the API pages with a CDN script). All three are fixed in `dfaf80c` and `c3276f3`. The places below are those of `c0671a0`.

## Trust Boundaries

| Boundary | Description |
|----------|-------------|
| OBS to Plinkathon | Source names and error comments from OBS reach the dashboard |
| Plinkathon to `/ws` | The stream is public and read only |
| An output's settings to the network | Addresses, headers and names that a person typed go into requests |
| A CDN to the dashboard's address | A script that runs there can read what the dashboard can read |
| The test scripts to the owner's PC | They start a real OBS, open ports and write files |

## Threat Register

| Threat ID | Category | Component | Severity | Disposition | Evidence | Status |
|-----------|----------|-----------|----------|-------------|----------|--------|
| T-02-01 | Information disclosure | source names, OBS comments or addresses on `/ws` | medium | mitigate | `engine.py:183` `publicEntry`, `app.py:277` behind `requireAuth`, `test_obs.py:234`. The reviewer put 9 marker values in settings and answers and found none on `/ws`, `/api/public`, `/api/health` or `/api/stats` | closed |
| T-02-02 | Tampering | markup from OBS runs in the dashboard | medium | mitigate | `dashboard.js:64` uses `textContent`. `checkUpgrade.py` shows a source named `<b>Lst drop</b>` as plain text | closed |
| T-02-03 | Denial of service | the overlay reloads in a loop | medium | mitigate | `overlay.js:848` and `:875`. `checkUpgrade.py`: one reload after an upgrade, none after a restart of the same version | closed |
| T-02-04 | Denial of service | endless logins with a refused password | medium | mitigate | `obs.py:141` raises `LoginRefused`, which sets no retry. `test_obs.py:62` | closed |
| T-02-05 | Denial of service | actions pile up while OBS hangs | low | accept | AR-01 | closed |
| T-02-06 | Spoofing | the test OBS listens on the network while it runs | low | mitigate | `obsHarness.py:146` and `:147`: the server is on only when an active rule blocks this copy, or with `--allow-websocket`. `:158`: a new made-up password per run. Open at `1a450a4`, because the rules of `local/obs30` allow that copy and were counted as blocking | closed |
| T-02-07 | Tampering | the script changes the owner's OBS or stops a program it did not start | high | mitigate | `obsHarness.py:140` needs `portable_mode.txt`, `:179` stops while any OBS runs, `:184` starts with `--portable`, `:187` a job object. The reviewer ran all three refusals. The installed OBS settings folder has no file newer than 2026-12-08 | closed |
| T-02-08 | Information disclosure | OBS logs or pictures with paths reach the repo | low | mitigate | `.gitignore` has `build/` and `local/`, and no such file is tracked | closed |
| T-02-09 | Repudiation | a page claims a check that did not run | medium | mitigate | The reviewer compared the figures in 02-02-SUMMARY.md with the logs, and they match. The missing row in the handoff is added with the gate | closed |
| T-02-10 | Elevation of privilege | `/docs` and `/redoc` run a script from a CDN on the app's own address, where Trust this PC lets it read the token and the OBS password. Found by the review, older than this phase | medium | mitigate | `app.py:56` turns both off, `test_api.py:245` fails when a page asks another site for a script (decision 29) | closed |

## Invariants checked again

| Invariant | Result |
|-----------|--------|
| 4: `/ws` carries no secret, address or error text | holds, same marker run as T-02-01 with four failing outputs |
| 5: write endpoints need the token and refuse another site | holds on all 10 write routes. Fetch OBS sources became a POST for this reason (`bf00776`) |
| 6: outputs never raise | was broken by a `Content-Length` line in an output's headers. `outputs.py:27` leaves that line out and `:123` turns anything unknown into a failed record. `test_delivery.py:537` |
| 7: no third-party request | the overlay and the dashboard ask no other host for anything, seen in Chromium with every other host blocked. The API pages were the one exception, see T-02-10 |

## Accepted Risks

Accepted in the plan by the autonomous session, not yet confirmed by the owner. Low.

| ID | Threat | Why accepted |
|----|--------|--------------|
| AR-01 | T-02-05 | A request ends after 3 seconds and the queue goes with the connection. With an OBS that answers pings and nothing else, 20 landings took 0.04 s and all counted. The cost is a late clip |

## Left for the owner

* The two firewall rules for `local\obs30` and 56 rules for deleted test builds allow inbound connections on public networks. Removing them needs an administrator (queue item "2: Clean up after the test runs in Windows Firewall").
* An import file can still set **Trust this PC** (`docs/handoff.md`, "From phase 07.1").

## Not run

No other PC was used to try to reach the test OBS. That it could be reached rests on the rules and the network profile. A hanging OBS was tried with the fake one only.
