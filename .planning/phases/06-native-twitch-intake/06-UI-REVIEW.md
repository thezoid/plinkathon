# Phase 6 - UI Review

**Audited:** 2026-12-20
**Baseline:** 06-UI-SPEC.md (approved, owner confirmation of Provisional table still open)
**Screenshots:** Existing captures reviewed (checkTwitchCard, 1280 and 560 widths, states: not set up, off, code, connected with gap, needs login, disconnect dialog). No server started. Not viewed: twitchOff, twitchNotSet1280, twitchCode560, twitchNeedsLogin560, twitchDisconnectDialog560, and the top bar pill in any state, so pill and mobile dialog findings are code-derived.
**Interaction captures:** off (workflow.ui_interaction_capture is false). Interaction findings are code-derived.

## Pillar Scores

| Pillar | Score | Key Finding |
|--------|-------|-------------|
| 1. Copywriting | 3/4 | Every contract string matches; three unspecced strings and a dead-end first-check failure message |
| 2. Visuals | 3/4 | Clear focal point and hierarchy; disabled Connect still reads as an accent button; Client ID shares a row with switches at 1280 |
| 3. Color | 3/4 | Accent discipline holds; disabled primary keeps candy tint; needs-login shows three candy elements at once |
| 4. Typography | 4/4 | Four sizes, two weights, scoped overrides present and match the contract (CSS verified, computed sizes not measured) |
| 5. Spacing | 3/4 | Scale respected; gap-note dot offset is wrong for a 14px hint line; base dot rule duplicated |
| 6. Experience Design | 3/4 | States, focus, busy and stale-poll handling are thorough; a failed first status check strands the card |

**Overall: 19/24**

## Top 3 Priority Fixes

1. **A failed first status check leaves the card stuck on "Checking Twitch" with Connect disabled** (plinkathon/static/twitchcard.js:194, with :61 and :107) - WARNING. The toast says "Reload this page", but `view` stays null, nothing retries, and the card offers no in-place recovery. Fix: on a first-check failure, schedule one retry (or retry on the next `/ws` status change) and, after the second failure, render a visible "Couldn't check Twitch" body with a "Check again" button, so recovery does not rely on a toast that disappears.
2. **Disabled "Connect Twitch" still looks like the accent action** (plinkathon/static/twitchcard.js:61-66, no disabled rule in plinkathon/static/twitchcard.css) - WARNING. In the Not set up screenshot a faded candy button sits as the card's most colourful element on a state where nothing can be done. Fix: add `#panel-twitch button.primary:disabled` using `--raised` fill and `--muted` text, so the 10% accent is not spent on an inert control.
3. **Gap note dot is misaligned** (plinkathon/static/twitchcard.css:8) - WARNING. `.twitchGap .statusDot` takes `margin-top: 8px`, which centres on a 24px line, but the note text is a 14px/1.5 hint (21px line). Fix: use `margin-top: 6px` in a `.twitchGap .statusDot` override. The spec's own 8px figure assumed the wrong line height, so update 06-UI-SPEC.md as well.

Further, lower priority:

4. Client ID field sits in the three-column field grid beside the switches at 1280px (screenshots twitchCode1280, twitchNeedsLogin1280), so the field the spec calls "first, because nothing works until it is filled in" is a narrow column with no visual precedence and its label baseline differs from the switch titles. Consider a full-width first row for `clientId` in the Twitch section (dashboard.js field grid, schema driven).
5. The `Checking Twitch` and `Not set up` buttons carry no visible reason next to the button; only the body text above and `aria-describedby` explain it (twitchcard.js:64). Acceptable, but the unsaved-Client-ID hint (twitchcard.js:116) is only shown for states that have a Connect button, so Cancel/Disconnect states never warn that a draft Client ID differs from the saved one.
6. Three strings are not in the UI-SPEC table (twitchcopy.js:55-56 `cancelFailed`, `checkFailed`); logged as Tier 2 in the file comment, confirm in the Provisional table.
7. Declined state is only reachable when a code was on screen (twitchcard.js:176). After a page reload during approval the user who declines on Twitch lands on "Not connected" with no "Login not finished" message. The spec accepts this (Provisional 5), noting it for UAT.

## Detailed Findings

### Pillar 1: Copywriting (3/4)
- All contract rows were compared with plinkathon/static/twitchcopy.js: headings, ten status words, nine bodies, button labels, dialog title/text/buttons ("Keep connected" and "Disconnect Twitch"), gap note, two notes, pill texts (twitchcopy.js:80-86), toasts. All match verbatim. No em dashes, no exclamation marks, sentence case throughout.
- No generic labels (no bare OK, Submit or Cancel). The one "Cancel login" is verb plus noun.
- Deduction: `checkFailed` ("Reload this page to try again", twitchcopy.js:56) gives the user the only recovery path as a transient toast on a card that stays disabled (see fix 1). `cancelFailed` and `checkFailed` are additions outside the contract.
- The gap note ends "add any that are missing with Try it" (twitchcopy.js:71), pointing at a control on another part of the page. It is contract copy, but the screenshot shows nothing on the Twitch tab that says what "Try it" is.

### Pillar 2: Visuals (3/4)
- Focal point works: heading, status line with dot, body, one button. In the code state (twitchCode1280.png) the 26px code is the dominant element, with Copy code, link, address and countdown below in the contract order.
- Long text backstop verified: the 40 character code and 300 character address wrap inside the box at 1280 with no overflow; at 560 the gap note and notes wrap cleanly (twitchConnectedGap560.png).
- Deductions: disabled primary button (fix 2); Client ID versus switch row alignment (item 4); notes capped at 75ch leave a dead right third of the card at 1280, which is as specified but makes the card look unfinished next to the full-width code box.
- No icon-only controls, so no aria-label gaps. Dialog (twitchDisconnectDialog1280.png) shows a clear two-button layout with the accent confirm button and focus on "Keep connected".

### Pillar 3: Color (3/4)
- Accent use matches the reserved list: `button.primary` Connect, the problem dot and bad pill (twitchcard.js:10, 113), dialog confirm. User code uses `--cream`, notes use muted, link uses sky, gap dot lilac. Gap note correctly avoids brass.
- Hardcoded colors in the Twitch files: none (twitchcard.css uses variables only).
- Deductions: the disabled Connect button keeps candy (fix 2). Needs login (twitchNeedsLogin1280.png) shows candy dot, candy button and candy pill together; allowed by the contract (items 6 and 7) but that is the heaviest accent density of the phase, and the dot is the only signal tied to the words, which is fine.
- Pill: `good` and `bad` toggled at twitchcard.js:144-145 from the public word only, as OBS does. Not viewed in a screenshot.

### Pillar 4: Typography (4/4)
- twitchcard.css:7, 13, 21-26 carry every override the contract lists (16px buttons and inputs, 14px small buttons and code, 26px display code with 0.12em tracking and `overflow-wrap: anywhere`, dialog buttons scoped through `twitchDialog`, which twitchcard.js:279-283 adds and removes in a `finally`).
- Weights: 700 for status line and labels, 400 elsewhere. No third weight introduced.
- Caveat: sizes were read from CSS, not measured in the browser.

### Pillar 5: Spacing (3/4)
- Rules use 4, 8, 16 and 24 only (twitchcard.css:5, 8-12, 16-17); 75ch and 12px radius match the declared non-spacing values. No arbitrary `[..px]` values.
- Deduction: twitchcard.css:8 sets the gap dot offset for the wrong line height (fix 3). twitchcard.css:9 re-declares the dot base box instead of extending the shared selector list at dashboard.css:166, which the spec told the executor to extend; the status-line dot uses the extended list (correct) but the gap dot does not, so two copies of the same rule can drift.
- `.presetNote, .twitchNotes` grouping at dashboard.css:208 follows the contract.

### Pillar 6: Experience Design (3/4)
- State coverage: all ten card states exist in `twitchStateKey` (twitchcard.js:21-29), plus busy text "Starting login", disabled Connect when the draft Client ID differs, and the unsaved hint. Destructive confirm only while connected (twitchcard.js:291-292). Cannot-reach state disconnects without a dialog, as specified.
- Robustness: stale poll answers are discarded by `lastActionAt` (twitchcard.js:190); redraw is signature gated so a poll does not drop a text selection (twitchcard.js:34, 129); focus returns to the button or the heading (twitchcard.js:130-137, 205); status line node is kept for the live region (twitchcard.js:132-135); countdown uses `role="timer"` not a live region; code held in page memory only.
- Deductions: failed first check strands the card (fix 1); polling failures after a view exists are silent by design (twitchcard.js:194) so a dead server leaves a stale "Connected" until the socket status changes; `twitchConnect` focuses the code box unconditionally (twitchcard.js:253), harmless but it fires on failure paths too.
- Registry audit: not applicable (no shadcn, no third-party registry).

## Files Audited
- plinkathon/static/twitchcard.js
- plinkathon/static/twitchcopy.js
- plinkathon/static/twitchcard.css
- plinkathon/static/dashboard.css (lines 166, 208)
- plinkathon/static/dashboard.html (pill, script and stylesheet tags)
- plinkathon/static/dashboard.js (grep of Twitch hooks)
- .planning/phases/06-native-twitch-intake/06-UI-SPEC.md
- Screenshots: twitchCode1280, twitchConnectedGap560, twitchNeedsLogin1280, twitchDisconnectDialog1280, twitchNotSet560 (under C:/Users/brand/.claude/jobs/30f9b353/tmp/shots/checkTwitchCard)
