---
phase: 06-native-twitch-intake
plan: 05
subsystem: dashboard-twitch-card
tags: [twitch, dashboard, ui, device-login, a11y, playwright]

requires:
  - phase: 06-01
    provides: TwitchSettings (clientId with placeholder, the two extra-ball switches), the status vocabulary
  - phase: 06-03
    provides: connect, disconnect and status routes, fixed failure codes
  - phase: 06-04
    provides: the gap object in the status answer, needsLogin and error words
provides:
  - Twitch settings tab (after Subs and gifts) with the connection card above the schema fields
  - twitchCard state machine (ten states), device code box, countdown, 2000 ms poll, Cancel login, Disconnect with confirmation, gap note, notes
  - Twitch pill in the top bar driven by status.twitch
  - twitchcopy.js, the one table of Twitch strings
  - Browser check tests/checkTwitchCard.py (74 checks) with five helper modules and 12 screenshots
affects: [06-06, 06-07]

actuals:
  tokens: 13600
  tasks: 3
  commits: 4

plan_head_before: 1acc748aa4eb0fa15bc21688d0f963f71b64c724
plan_head_after: b871b494525c89438d21795eaf4f373c1a3ee708

tech-stack:
  added: []
  patterns:
    - "Classic scripts that share dashboard.js's scope, every top-level name prefixed twitch"
    - "One signature string decides whether the card redraws, so a poll that changes nothing leaves a text selection alone"
    - "The status line node survives each redraw so the live region announces the new words"
    - "Playwright route stubs that can park a request and answer it later, to prove late answers are dropped"

key-files:
  created:
    - plinkathon/static/twitchcard.js
    - plinkathon/static/twitchcopy.js
    - plinkathon/static/twitchcard.css
    - tests/checkTwitchCard.py
    - tests/checkTwitchStub.py
    - tests/checkTwitchFlow.py
    - tests/checkTwitchStates.py
    - tests/checkTwitchShots.py
  modified:
    - plinkathon/static/dashboard.js
    - plinkathon/static/dashboard.html
    - plinkathon/static/dashboard.css

key-decisions:
  - "The status answer is the only source of the card's state: no Twitch text is ever shown, every string is a row of twitchCopy chosen by a state word or a fixed failure code"
  - "Cancel login and Disconnect share one request path; a cancel clears the code box only after the server answered, so a failed cancel leaves the code on screen"
  - "A status answer that left before the last Connect, Cancel or Disconnect is dropped (performance.now stamps, not a counter or Date.now)"

requirements-completed: [TWI-01, TWI-04, TWI-06]

coverage:
  - id: D1
    description: "A streamer reaches Connect Twitch from Not set up (Client ID saved) and sees the code box with code, Copy code, https-only approval link, address text and an Expires in m:ss timer; the user code is in no URL, title, storage or attribute"
    requirement: TWI-01
    verification:
      - kind: browser
        ref: "tests/checkTwitchFlow.py (checkConnectFlow, checkPlainAddress) and tests/checkTwitchCard.py (checkFirstStates)"
        status: pass
    human_judgment: false
  - id: D2
    description: "Every connect failure (409, 400, 502, 500) shows its fixed toast and leaves the card as it was; expiry, decline, cancel and a reload mid-login each land in the right state"
    requirement: TWI-01
    verification:
      - kind: browser
        ref: "tests/checkTwitchFlow.py"
        status: pass
    human_judgment: false
  - id: D3
    description: "Needs login and Can't reach Twitch show their words, bodies and candy dot; the pill turns bad; the gap note shows with times, hides for one end only, and never changes the status line or the pill"
    requirement: TWI-04
    verification:
      - kind: browser
        ref: "tests/checkTwitchStates.py (checkPopulated, checkPill, checkGap)"
        status: pass
    human_judgment: false
  - id: D4
    description: "Disconnect from the dashboard: confirmation with Keep connected focused while connected, no dialog when Twitch is unreachable, toast on success, error toast naming tokens.json on failure"
    requirement: TWI-06
    verification:
      - kind: browser
        ref: "tests/checkTwitchStates.py#checkDisconnect"
        status: pass
    human_judgment: false
  - id: D5
    description: "Layout: the 40 character code, 300 character address, gap note, notes and the longer switch title stay inside their boxes at 1280 and 560 px; the tab's dirty dot follows the Client ID field"
    requirement: TWI-01
    verification:
      - kind: browser
        ref: "tests/checkTwitchShots.py"
        status: pass
      - kind: human
        ref: "12 screenshots in the owner UAT list (plan 06-07)"
        status: pending
    human_judgment: true

duration: 55min
completed: 2026-12-10
status: complete
---

# Phase 6 Plan 05: The Twitch tab Summary

**A Twitch tab after "Subs and gifts" walks the streamer from Not set up through the device code to Connected, says when the login needs renewing or Twitch is unreachable, shows a hideable gap note, and disconnects with a confirmation, with a matching pill in the top bar; 74 headless browser checks pass and nothing in them reaches Twitch.**

## Performance

- **Duration:** about 55 min
- **Tasks:** 3 (one tracer, two auto)
- **Files:** 11 changed, 8 of them new (1041 insertions, 5 deletions in 4 commits)
- **Suite:** 571 passed, 2 skipped (unchanged: no Python source changed)
- **Browser check:** `python tests/checkTwitchCard.py --shots <folder>` ends with 74 `ok`, 0 `FAIL`, "all checks passed"

## Accomplishments

- Tracer: the tab, card, pill, copy table and the three first states (Checking Twitch, Not set up, Not connected) against the real status route; saving a Client ID flips the card to Not connected with no reload.
- The full UI-SPEC state table: waiting (code box with countdown, 2000 ms poll, Cancel login), connecting without a code, expired, declined, connected, needs login, can't reach Twitch. Focus goes to the code box after Connect and to the heading when the focused element disappears.
- Late answers: a status answer that left before the last user action is dropped (proved by parking a request, pressing Cancel login, then answering it with a stale `connecting`; a mutation that removed the guard failed that check).
- The device code and link stay in `ui.twitch.login`: the check proves the code is in no URL, title, storage area or attribute, and the source has no storage, `innerHTML` or `insertAdjacentHTML` call.
- Disconnect: confirmation only while connected (focus on Keep connected), immediate in the can't reach state, fixed toasts for success and failure.
- The carried-over deferred item is fixed: `dashboard.js` now passes `placeholder: prop.placeholder` to the plain text input, so the Client ID placeholder from the schema shows (checked).

## Task Commits

1. Task 1 (tracer): `cfb77cf` feat: Twitch tab reads the status route and shows the first states
2. Task 2: `465b2ab` test: the login flow in the card, from code box to every failure
3. Refactor: `529fb2f` refactor: split the Twitch browser check into three modules
4. Task 3: `b871b49` test: connected, needs login, disconnect, gap, pill and screenshots

Tracer feedback gate: the plan's `<verify>` (both `node --check` runs, the browser check and the full suite) ran end to end after Task 1 and passed, so expansion proceeded.

## Deviations from Plan

**1. [Rule 3 - Blocking] The browser check would have passed 550 lines, over the plan's 300 line limit for new files**
- **Found during:** Task 2 (387 lines already)
- **Fix:** split into `checkTwitchStub.py` (stub, answers, page helpers), `checkTwitchFlow.py`, `checkTwitchStates.py`, `checkTwitchShots.py` and the entry script `checkTwitchCard.py` (100 lines). The plan names only `checkTwitchCard.py`; the command and its output are unchanged.
- **Commit:** `529fb2f`

**2. Commit contents differ from the task split.** I wrote `twitchcard.js`, `twitchcopy.js` and `twitchcard.css` in one pass because the card is one state machine, so the Task 1 commit holds all production code and the Task 2 and Task 3 commits hold their browser checks only. No production line changed after Task 1 because the Task 2 and Task 3 checks passed first time. To confirm the Task 2 checks guard the code I mutated the stale-answer guard (one check failed, as it should), then restored it. I did not mutate the Task 3 checks.

No bugs were found in the code by the new checks.

## Assumptions (Tier 2)

| Decision | Why | How to reverse |
|----------|-----|----------------|
| Copy and pill tables live in `twitchcopy.js` (plan choice) | Keeps `twitchcard.js` under 300 lines and gives every string one home | Fold the tables into `twitchcard.js` |
| Card rules live in `twitchcard.css` (plan choice) | `dashboard.css` would pass 300 lines; it grew by zero lines | Move the rules back into `dashboard.css` |
| Guide link is `ui.sourceUrl + "/blob/main/docs/guide/twitch.md"`, drawn only for an https source (plan choice) | The phase 5 docs link rule. `docs/guide/twitch.md` does not exist yet (plan 06-07 writes it), so the link 404s until then | Point `twitchGuideLink` at another base |
| The pill follows the public word only; not set up reads "Twitch off" (UI-SPEC Provisional 11) | The public vocabulary stays at five words | Add a sixth word server side |
| The tab sits after "events" (UI-SPEC Provisional 1) | Card and schema fields stay together | Move `"twitch"` in `sectionOrder` |
| Two toasts the UI-SPEC copy table lacks: "Couldn't cancel the Twitch login. Press Cancel login again, or wait for the code to expire." and "Couldn't check Twitch. Reload this page to try again." | A failed cancel and a failed first status fetch must not be silent, and "Press Disconnect Twitch" would name a button that is not on screen | Edit `twitchCopy.toast.cancelFailed` and `checkFailed`; the owner should confirm the wording with the rest of the Provisional copy |
| `twitchState` drops the plan's `cancelled` flag and adds `declined`, `checking`, `lastWord`, `refocus` and `sig`; `busy` is a string ("", "connect", "signOut") | The code is cleared by Cancel before any answer is read, so `cancelled` had no reader; the others carry the late-answer, one-first-fetch, focus and redraw rules | Add the flag back and test it in `twitchApply` |
| After a successful connect the card marks its own view `connecting` instead of asking the server again | The server sets connecting before it answers the connect request; one request fewer, and the poll takes over at 2 s | Call `twitchRefresh()` in `twitchStartLogin` |
| A Cancel that fails keeps the code box on screen (the code is cleared only after the server answers) | The login is still waiting at the server, and a code that vanished would be a lie | Clear the login before the request |
| A gap whose times do not parse is not drawn | `toLocaleTimeString` would print "Invalid Date" | Draw the note with the raw strings |
| The card redraws only when its signature changes, and keeps the status line node | A poll must not drop a text selection in the code, and a live region only announces when its content changes in place | Always redraw and drop the node swap |
| The disconnect answer (status view) replaces the card's view; a body without a status word is treated as off | The route returns `statusView()` | Call `twitchRefresh()` after a disconnect |

## Deferred

- `docs/guide/twitch.md` is written in plan 06-07; until then the "Twitch setup guide" link on a public source goes to a missing page. Not fixable here.
- `plinkathon/static/twitchcard.js` is 294 lines. The next change to it should move the gap note and code box builders into a third file.
- `plinkathon/static/dashboard.js` is 951 lines (was 945 before this plan's hook lines). Out of scope, carried from the plan note.
- `.statusDot` base rule is still scoped by a selector list (now three entries, plus a `.twitchGap .statusDot` copy in `twitchcard.css`). A shared base rule would be tidier (already in the UI-SPEC Deferred list).
- Not verified here: a live device login and a live lost login against the owner's channel (owner UAT, plan 06-07).

## Known Stubs

None. The card reads the real status route; only the browser check stubs connect and disconnect, by design.

## Threat Flags

None beyond the plan's register. Mitigations present: T-06-18 (code only in `ui.twitch.login`, absent from URL, title, storage and attributes in the check, and a grep gate: 0 storage calls in `twitchcard.js`), T-06-19 (every node via `el()`, 0 `innerHTML` or `insertAdjacentHTML` in both new scripts, links only for https, tested with an http address and a `<b>` code), T-06-20 (confirmation with Keep connected focused, tested). No package was added.

## For the owner's look (end of phase UAT, plan 06-07)

12 screenshots, each state at 1280 and 560 px, in `%TEMP%\plinkathonTwitchScratch\shots` (regenerate with `python tests/checkTwitchCard.py --shots <folder>`):

`twitchNotSet`, `twitchOff` (card plus Client ID and both switches), `twitchCode` (40 character code, 300 character address), `twitchConnectedGap`, `twitchNeedsLogin`, `twitchDisconnectDialog`, each suffixed `1280.png` or `560.png`.

## Self-Check: PASSED

- Created and modified files exist: twitchcard.js (294 lines), twitchcopy.js (86), twitchcard.css (26), dashboard.js, dashboard.html, dashboard.css (297, unchanged length), and the five check modules (all under 300 lines).
- Commits `cfb77cf`, `465b2ab`, `529fb2f`, `b871b49` are on the branch (measured with `git rev-list --count` from the ledger base: 4).
- `node --check` passes on both scripts; `pytest -q -p no:cacheprovider`: 571 passed, 2 skipped; the browser check: 74 ok, 0 FAIL; `ruff check --select F,E9` clean on the check modules; no em dashes in `plinkathon/static` or `tests/checkTwitch*.py`.
- `gitleaks detect --no-git` over `plinkathon/static` and `tests`: no leaks found.
- Not run: semgrep (not installed on this machine). No dependency changed, so no audit.
