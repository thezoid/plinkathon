---
phase: "6"
slug: "native-twitch-intake"
status: approved
shadcn_initialized: false
preset: none
created: "2026-12-09"
---

# Phase 6: UI design contract

Visual and interaction contract for the phase 6 surfaces. It adds no new page and no overlay change. It covers four places on the dashboard:

1. A new settings tab, "Twitch", placed right after "Subs and gifts". It holds a connection card (status, Connect, the device code and link, Disconnect, the possible-gap note, two short notes) followed by the schema-rendered fields: the Client ID field (each streamer's own Twitch app, first) and the per-sub-type extra-ball switches
2. A "Twitch" pill in the top bar, next to the OBS pill, so a lost login is visible from any tab
3. The existing confirm dialog, reused for Disconnect
4. The existing toast, reused for request failures

The overlay (`overlay.*`) is not touched, so the Chromium 103 limits in CLAUDE.md are not in play. The dashboard rules below add nothing beyond what `dashboard.css` already uses.

Sources used, in the order they won: `CLAUDE.md` (UI copy rules, no framework, no CDN, schema-driven settings, widget not timer, `/ws` public and secret free), `06-CONTEXT.md` (locked decisions: status vocabulary, endpoints, Client ID field, switches default off, Prime as tier 1), `.planning/ROADMAP.md` phase 6 success criteria, `.planning/REQUIREMENTS.md` (TWI-01 to TWI-06), `.planning/research/ARCHITECTURE.md` (device flow, status vocabulary, gap note, tokens never in settings), `05-UI-SPEC.md` (house style, copy rules, dialog and toast reuse), existing code (`dashboard.css`, `dashboard.js`, `dashboard.html`, `config.py`). The owner is away, so every choice no source answered is marked "Provisional, owner to confirm" and collected in the section of that name near the end. Provisional items already in `06-CONTEXT.md` are not repeated there.

## Design system

| Property | Value |
|----------|-------|
| Tool | none (plain HTML, CSS and JS, no build step: CLAUDE.md) |
| Preset | not applicable |
| Component library | none. The dashboard's own widget renderers in `dashboard.js` (`renderField`, `fieldShell`, `sectionExtrasBefore`) and the classes in `dashboard.css` are the design system |
| Icon library | none. Every control is a text button or a text link, so there is no icon-only action |
| Font | Body: Atkinson Hyperlegible (local, `fonts.css`), fallback "Segoe UI", system-ui. Display: Bungee (local), fallback "Arial Black". Mono: Consolas, "Cascadia Mono" |

shadcn gate: not applicable. The stack is not React, Next.js or Vite, and CLAUDE.md forbids frameworks and bundlers.

### Widget renderers and reused building blocks

Enumerated by `grep -oE 'widget === "[a-zA-Z]+"' plinkathon/static/dashboard.js | sort -u`, 9 widget renderers, plinkathon@0.2.0, 2026-12-09.

The renderers are `color`, `duration`, `objectList`, `secret`, `slots`, `soundFile`, `template`, `textarea`, `themeFile`, plus the untyped branches for booleans (switch), enums (select), range fields and plain text and numbers. The Client ID field is a plain text field, so it needs no new widget. The table below is a non-exhaustive list of what this phase reuses, not an allowlist.

| Building block | Where it lives | Used for |
|----------------|----------------|----------|
| `sectionExtrasBefore(section)` | `dashboard.js` line 731 | Returns the connection card for `twitch`, drawn above the schema fields like the "Start from a look" box on the overlay tab |
| `.extraBox` | `dashboard.css` | The connection card surface (plum fill, 16px padding, grid) |
| Boolean switch (`.switchField`, `.switch`) through `renderField` | `renderField` boolean branch | The extra-ball switches. No hand-built form |
| `fieldShell` plain text branch | `renderField` | The Client ID field |
| `.hint`, `.statusDot`, `.statusDot.ok`, `.statusDot.problem` | `dashboard.css` | Status line dot (existing scoped to `.soundStatus`, extended, see Color) and note text |
| `.pill`, `.pill.good`, `.pill.bad` and `setStatus(status)` | `dashboard.html`, `dashboard.css`, `dashboard.js` line 173 | The Twitch pill, driven by the public `status.twitch` string on `/ws` |
| `confirmAction(title, text, okLabel, cancelLabel)` and `#confirmDialog` | `dashboard.js` line 153, `dashboard.html` | The Disconnect confirmation. No change to the dialog |
| `toast(message, isError, ms)` | `dashboard.js` | Failure messages |
| `copyText(text)` | `dashboard.js` line 105 | "Copy code" |
| `formatClock(ms)` | `dashboard.js` line 72 | The expiry countdown, `29:41` |
| `apiFetch(path, options)` | `dashboard.js` line 130 | The three endpoints, with the existing token prompt on 401 |
| `el(tag, attrs, children)` | `dashboard.js` line 60 | Every node is built with `textContent` or attributes, never as HTML |
| `sectionOrder` array | `dashboard.js` line 8 | Gains `"twitch"` after `"events"` |

## Where the pieces live

| Piece | Home | Why |
|-------|------|-----|
| Connection card | `sectionExtrasBefore("twitch")` in the Twitch tab, above the fields | Connect and Disconnect act at once on the server and are not part of the Save draft, so they are not schema fields. The card is the one hand-built part of the tab |
| Extra-ball switches | `TwitchSettings` in `config.py`, rendered by the existing boolean branch | CLAUDE.md: settings are defined once, no hand-built settings forms |
| Client ID field | Last field of `TwitchSettings`, plain text, empty by default | A Client ID is not a secret (ARCHITECTURE), so it uses no `secret` widget, is saved with Settings and appears in exports |
| Twitch pill | Top bar, after `#obsPill`, fed by the public `status.twitch` string | A needs-login state during a stream must not hide on a tab nobody has open |
| Device code, link, expiry | Memory only in the dashboard (`ui.twitch.login`) | CONTEXT: they go only to the authenticated dashboard request. Never stored in `localStorage`, `sessionStorage`, the URL or a log. The card survives `renderSettings()` re-renders because it reads this object |

`TwitchSettings` follows the pattern of `ObsSettings`: `model_config = {"title": "Twitch"}`, a docstring that becomes the tab intro (`.tabIntro`), and a new `twitch: TwitchSettings` entry on `Settings`.

### Data the card needs

Names are the planner's to fix; the UI needs these facts. The three endpoints are those in CONTEXT, all behind `requireAuth`.

| Need | Source |
|------|--------|
| Public status string: `off`, `connecting`, `connected`, `needsLogin`, `error` | `status.twitch` in the `hello` and `status` messages on `/ws` (public vocabulary, coarse strings only), and `status` in the status endpoint |
| Whether a Client ID is available (the streamer's saved Client ID) | `configured` boolean in `GET /api/sources/twitch/status`. When false the dashboard shows "not set up" whatever the status string says. The public vocabulary does not grow a sixth word |
| Possible-gap note | `gap` in `GET /api/sources/twitch/status`: absent, or an object with the start and end of the missed interval as ISO 8601 timestamps with an offset. No other detail |
| Device login | The response of `POST /api/sources/twitch/connect`: `userCode`, `verificationUri`, `expiresIn` in seconds |
| Failure reason | A short fixed code in the error body (`notConfigured`, `clientRejected`, `unreachable`), mapped to copy by the dashboard. No Twitch response text reaches the page |

The card reads `GET /api/sources/twitch/status` when the tab is drawn, after Save, after Import, and whenever the public `status.twitch` string changes. While the status is `connecting` it also polls every 2000 ms, and stops when the status is anything else.

## Spacing scale

Declared values (all multiples of 4, standard set only):

| Token | Value | Usage in this phase |
|-------|-------|---------------------|
| xs | 4px | Gap between note lines (`gap: 4px`), gap between a hint and the text above it |
| sm | 8px | Status dot to text gap, status dot top offset (`margin-top: 8px`, centers an 8px dot on a 24px line; the gap note's dot uses 6px, because its line is 21px), gap inside the code box, notes block top margin |
| md | 16px | Code box padding, gap between the card's rows (`.twitchCard { gap: 16px }`) |
| lg | 24px | Card bottom margin above the fields (`margin: 0 0 24px`) |
| xl | 32px | Not used by new rules |
| 2xl | 48px | Not used by new rules |
| 3xl | 64px | Not used by new rules |

Non-spacing values: notes `max-width: 75ch` (the existing `.tabIntro` measure); code box `border-radius: 12px` (the existing `.evBox` radius); status dot 8px (the existing `.statusDot` size).

Exceptions: none added by this phase. Existing rules use off-scale values (`.extraBox` gap 12px, `.fieldGrid` 18px gap, the 22px panel padding). They are out of scope and stay as they are; this phase does not copy them into new rules. The card inherits `.extraBox`'s 16px padding, which is on the scale.

## Typography

The surfaces of this phase are the Twitch tab panel (`#panel-twitch`), the Twitch pill, and the Disconnect dialog. They render exactly four font sizes, 14, 16, 20 and 26, and two weights, 400 and 700. All four sizes already exist on the dashboard, but two global rules use other sizes (`button` and `input` at 15px, `button.small` at 13px), so this phase overrides them on its own surfaces instead of inheriting them.

| Role | Size | Weight | Line height | Where |
|------|------|--------|-------------|-------|
| Display | 26px | 400 (Bungee ships one weight) | 1.1 | The device user code (`.twitchCode`), the same size and face as the stats values |
| Heading | 20px | 700 | 1.25 | Disconnect dialog title (`h2#confirmTitle`, existing rule) |
| Body | 16px | 400 for card text, 700 for the status line and labels | 1.5 | Status line, body sentences, the card heading (`h3`), field labels, inputs, text buttons ("Connect Twitch", "Disconnect Twitch", "Cancel login", dialog buttons), dialog text (`dialog p`), toasts |
| Hint | 14px | 400, 700 for small buttons | 1.5 | Notes, expiry line, verification address and its `code` element, field descriptions (`.hint`), the pill text (`.pill`), "Copy code" and "Hide gap note" (`button.small`) |

Weights: exactly two, 400 and 700. Body line height 1.5 (page default `font: 16px/1.5`), heading 1.25 (the existing `h2` rule), display 1.1 (the `.stats dd` value).

Overrides, all scoped so no other tab changes:

```
#panel-twitch button { font-size: 16px; }
#panel-twitch button.small { font-size: 14px; }
#panel-twitch input, #panel-twitch select { font-size: 16px; }
#panel-twitch .field > label, #panel-twitch .fieldLabel { font-size: 16px; }
#panel-twitch code { font-size: 14px; }
#confirmDialog.twitchDialog button { font-size: 16px; }
```

* `#panel-twitch code` is needed because the global `code` rule is `0.9em`, which inside a 14px hint would render 12.6px
* The Disconnect handler adds `twitchDialog` to `#confirmDialog` before calling `confirmAction` and removes it when the promise settles, so the Remove, Reset and resend dialogs keep their own sizes. No change to `confirmAction`
* The pill is already 14px and the `h3` already 16px, so they need no override
* Out of scope and unchanged: the tab strip, top bar wordmark, the "Settings" panel heading and the save bar. They are page chrome shared by every tab, not Twitch surfaces. The Twitch tab's own button in the strip keeps the strip's 15px, like every other tab

The user code gets `letter-spacing: 0.12em` and `overflow-wrap: anywhere`, so a long code wraps inside a 320px wide window instead of overflowing.

## Color

Dashboard:

| Role | Value | Usage |
|------|-------|-------|
| Dominant (60%) | `#1E1433` (`--plum`) | Page background, the connection card fill (`.extraBox`), inputs |
| Secondary (30%) | `#2A1E47` (`--panel`), `#35295A` (`--raised`) | Settings panel, the code box fill (`--panel`), small buttons, the dialog |
| Accent (10%) | `#FF5D8F` (`--candy`) | Reserved list below |
| Destructive | `#FF5D8F` (`--candy`) | The problem dot (needs login, cannot reach Twitch) and the bad pill border. The Disconnect confirm button is the existing accent fill. Nothing else new |

Accent reserved for, and only for:
1. The "Save changes" button (`button.primary` in the save bar)
2. The selected settings tab underline
3. The filled track of range sliders (`accent-color`, existing rule)
4. "Add output" (`button.primary.small`, existing)
5. The confirm button inside a modal dialog (`#confirmOk`, existing); for this phase "Disconnect Twitch"; only one dialog is open at a time
6. New: "Connect Twitch" (`button.primary`), the one filled accent element on the Twitch tab, shown only when the status is off or needs login
7. Existing semantic exception, not an action: the problem markers `.statusDot.problem` (status line dot for needs login and cannot reach Twitch) and the `.pill.bad` border and glow on the Twitch pill. They mean "needs attention" exactly as on the OBS pill, always with words beside them

The user code, the status line, the code box, the verification link, the switches and the notes use no candy. The code is cream (`--cream`) on the panel fill, large type being the signal, so the one accent element on the tab stays the action.

Semantic colors (existing meaning kept):
* `#3DDC97` (`--mint`): status dot when connected, the `good` pill dot, switch on. Nothing new beyond the pill and dot
* `#9B8AC4` (`--lilac`): status dot for off, connecting and not set up. Neutral, so "not set up" never reads as a failure
* `#FF5D8F` (`--candy`): status dot for needs login and cannot reach Twitch (`.statusDot.problem`), `pill.bad`. The words always say what is wrong, so color is never the only signal
* `#C2B6DC` (`--muted`): notes, hints, expiry line, dialog text
* `#5BC0EB` (`--sky`): the "Open the Twitch approval page" link (existing `a` rule)
* `#F2C14E` (`--brass`): focus ring, unsaved dot on the tab, save bar. The gap note is not brass: brass already means "unsaved", so the gap note uses the lilac dot and plain text

CSS note: `.statusDot` and its `ok` and `problem` modifiers are defined as `.soundStatus .statusDot, .keyframeStatus .statusDot` for the base box. The executor extends that selector list with `.twitchStatus .statusDot`; the modifiers `.statusDot.ok` and `.statusDot.problem` are already global.

## Screens and elements

### Twitch tab: layout and focal point

Order, top to bottom: tab intro, connection card, Client ID field, switch fields. The Save bar appears only when a field is dirty, as on every tab.

Focal point: the status line with its action. In the connecting state with a code showing, the focal point is the user code. Visual order inside the card: heading, status line, state body, buttons, the code box (connecting only), the gap note (when present), the two notes.

Tab placement (Provisional, owner to confirm, question 1): `sectionOrder` becomes `["board", "events", "twitch", "overlay", "animation", "text", "outputs", "obs", "access"]`. The tab title is "Twitch" from the schema model title. Arrow key, Home and End navigation work as today because they read `sectionOrder`.

### Connection card

Markup contract (built with `el()`, classes in the contract; the executor chooses ids):

* Container `div.extraBox.twitchCard`, `display: grid; gap: 16px; margin: 0 0 24px`
* Heading `h3` "Twitch connection", `tabindex="-1"` so script can move focus to it
* Status line `div.twitchStatus` with `role="status"` (a polite live region): `display: flex; gap: 8px; align-items: flex-start; font-weight: 700`. Contains `span.statusDot` and the status words
* State body `p`, 16px muted-free cream text, one or two sentences, copy below
* Button row `div.buttonRow`, holds at most two buttons
* Code box, notes and gap note as below

State table. "Dot" is the `.statusDot` modifier. Button label is the exact text.

| State | When | Dot | Status words | Body | Buttons |
|-------|------|-----|--------------|------|---------|
| Checking | First draw, before the first status answer | lilac | "Checking Twitch" | none | "Connect Twitch" disabled |
| Check failed | The first status request failed | candy | "Couldn't check Twitch" | "The dashboard couldn't read the Twitch status. Make sure Plinkathon is still running, then press Check again." | "Check again" (default look) |
| Not set up | `configured` is false | lilac | "Not set up" | See copy table | "Connect Twitch" disabled, `aria-describedby` points at the body |
| Off | `configured`, status `off`, no recent login attempt | lilac | "Not connected" | See copy table | "Connect Twitch" (primary) |
| Connecting with a code | Status `connecting` and `ui.twitch.login` holds an unexpired code | lilac | "Waiting for you to approve it on Twitch" | See copy table, plus the code box | "Cancel login" (default look) |
| Connecting without a code | Status `connecting`, no code in memory (page reloaded, or the socket is being opened after approval) | lilac | "Connecting to Twitch" | See copy table | "Cancel login" |
| Code expired | The local countdown reached 0 while still `connecting` or `off` | lilac | "The code expired" | See copy table | "Connect Twitch" (primary) |
| Connected | Status `connected` | mint | "Connected" | See copy table | "Disconnect Twitch" (ghost) |
| Needs login | Status `needsLogin` | candy | "Needs login" | See copy table | "Connect Twitch" (primary) |
| Cannot reach Twitch | Status `error` | candy | "Can't reach Twitch" | See copy table | "Disconnect Twitch" (ghost) |
| Declined or cancelled | Status returns to `off` while a code was showing, and the user did not press Cancel login or let it expire | lilac | "Login not finished" | See copy table | "Connect Twitch" (primary) |

Rules that apply to every state:
* "Connect Twitch" is disabled with `aria-disabled` semantics via the `disabled` attribute while a request is in flight (its text becomes "Starting login") and while the draft Client ID differs from the saved one. In the second case a `.hint` line under the buttons reads the "unsaved Client ID" copy
* A button the user just pressed may disappear in the next state. When the focused element is removed by a state change, focus moves to the card heading (`h3`, `tabindex="-1"`), never to the page top. When the code box appears after "Connect Twitch", focus moves to the code box (`tabindex="-1"`, `aria-label="Twitch login code"`) so a keyboard user lands next to "Copy code" and the link
* State changes are announced by the status line (`role="status"`). The countdown is not a live region
* Every string comes from a fixed table in `dashboard.js` keyed by the status word. Twitch response text is never shown (CONTEXT, invariant 4)

### Device code box

Shown only in the "Connecting with a code" state. Built from `ui.twitch.login = { userCode, verificationUri, expiresAt }`, where `expiresAt = Date.now() + expiresIn * 1000`.

* Container `div.twitchCode`: `display: grid; gap: 8px; padding: 16px; background: var(--panel); border: 1px solid var(--line); border-radius: 12px`
* Line 1, `.hint`: "Your code"
* Line 2, the code: `font: 26px/1.1 var(--display); letter-spacing: 0.12em; overflow-wrap: anywhere; user-select: all`, set with `textContent`
* Line 3, a `button.small` "Copy code" (existing `copyText`, existing "Copied" toast)
* Line 4, a link "Open the Twitch approval page" (`a`, `target="_blank" rel="noopener"`), rendered as a link only when `verificationUri` starts with `https://`; otherwise the address is shown as plain text and no link is made (same rule as phase 5's docs link)
* Line 5, `.hint` holding the address in a `code` element (`overflow-wrap: anywhere`), so it can be typed on another device
* Line 6, `.hint`: the "If it asks for a code" sentence
* Line 7, `.hint` with `role="timer"`: "Expires in {m}:{ss}", updated once a second with `formatClock`. A timer role is not announced, so it does not chatter

When the countdown reaches 0 the box is removed, `ui.twitch.login` is cleared and the "Code expired" state shows.

No code in a URL, a `data-` attribute, a log line, `localStorage` or the document title.

### Connect flow

1. The user presses "Connect Twitch". The button disables and says "Starting login"
2. `POST /api/sources/twitch/connect`. On success the dashboard stores the login in memory and draws the code box. The status is `connecting`, so the 2000 ms poll starts
3. The user approves on Twitch. The poll sees `connected`. The card shows the Connected state, the code box and its timer are removed, and focus moves to the heading. The pill turns good. No toast, because the live status line already announces it
4. On failure the dashboard maps the error code to copy (below), shows an error toast (5500 ms), puts the button back to "Connect Twitch", and keeps the card in its previous state

"Cancel login" (the button in the connecting states) calls `POST /api/sources/twitch/disconnect`, which must also stop an unfinished device login (planner to confirm, question 4). No confirmation dialog, because nothing is stored yet. The card returns to Off.

### Disconnect flow

* "Disconnect Twitch" in the Connected state asks first with `confirmAction`. Title "Disconnect Twitch?". Text and labels in the copywriting table. The confirm button reads "Disconnect Twitch" in the existing accent fill, the cancel button reads "Keep connected", and focus starts on "Keep connected" (first button in the form, existing order), so Enter or Escape right away disconnects nothing
* "Disconnect Twitch" in the Cannot reach Twitch state acts at once with no dialog: nothing is flowing, and it only clears the stored login
* Confirm: `POST /api/sources/twitch/disconnect`, then the toast "Twitch disconnected. The saved login is deleted from this PC." The card shows Off and the pill goes neutral
* Failure: error toast with what to do (copy below), card unchanged

### Gap note

Shown under the buttons when `gap` is present in the status answer, in the Connected state and in the other states if Twitch dropped again. A short block, not a toast, because the streamer may not be looking when it happens.

* `div.twitchGap` with the lilac `.statusDot` (neutral, not an error) and the body text (copy below), 14px `.hint` color, `max-width: 75ch`
* Times are formatted with `new Date(isoString).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })`. These are full timestamps with an offset, unlike the date-only values phase 5 refused to parse, so parsing is safe here
* A "Hide gap note" `button.small.ghost` hides the note for this page load only (kept in `ui.twitch.dismissedGap` keyed by the gap end timestamp). A new gap with a different end timestamp shows again
* The note is not a failure: it never sets the pill to bad and never changes the status line

### Notes block

Two plain paragraphs at the bottom of the card, always shown (`div.twitchNotes`, `display: grid; gap: 4px; margin-top: 8px; max-width: 75ch`, text `.hint`). Copy in the table. The rule shares the `.presetNote` declarations by grouping the selector: `.presetNote, .twitchNotes { ... }`, so there is one rule for both.

### Schema fields below the card

Order in `TwitchSettings` (this decides the on-screen order):

1. `clientId`, string, default empty, max length 64, letters and digits only
2. `extraBallOnTierUpgrade`, boolean, default false
3. `extraBallOnPaidSwitch`, boolean, default false

The names are Provisional, owner to confirm (question 2); `06-CONTEXT.md` leaves exact names to the planner and this spec fixes the intent and copy.

The two switches:
* Rendered by the existing boolean branch as `.switchField` rows with label, switch and description, one per grid cell (280px minimum column)
* Split as finely as EventSub allows (CONTEXT). The payloads let the dashboard tell a higher tier from the same tier; they cannot say whether an earlier sub was gifted, Prime or paid. So there are two switches: one for a tier upgrade, one shared by "gifted to paid" and "Prime to paid", and its description says Twitch cannot tell them apart. If the planner finds a payload field that does separate two kinds, it adds one switch per distinguishable kind and copies the same two sentence shape; it never adds a switch for a case that is the same real sub reported twice (a subscribe followed by its resub message), because that must always count once
* No switch hides or disables another field

The Client ID field (owner decision 2026-12-09: each streamer registers their own Public Twitch app; Plinkathon ships no Client ID):
* A plain text input through `fieldShell`, `autocomplete="off"`, `spellcheck="false"`, placeholder "Paste your Twitch app's Client ID"
* Title "Client ID", the first field, because nothing on the tab works until it is filled in
* It is not a secret, so no masking, no "Show" button. It is included in exports
* Saving a changed value signs out Twitch (CONTEXT). The description says so before the user does it
* A value with spaces or other characters than letters and digits fails server validation and shows through the existing "Not saved" toast with `formatErrors`

### Top bar Twitch pill

A fourth pill after `#obsPill`: `<span class="pill" id="twitchPill"><span class="dot"></span><span class="pillText">Twitch off</span></span>`. `setStatus` toggles `good` and `bad` as it does for OBS, from the public `status.twitch` string. `pill.title` holds the raw status word (not shown in the text), as OBS does.

| Public status | Pill text | Class |
|---------------|-----------|-------|
| `off` (also when not set up) | "Twitch off" | neutral |
| `connecting` | "Connecting to Twitch" | neutral |
| `connected` | "Twitch connected" | `good` |
| `needsLogin` | "Twitch needs login" | `bad` |
| `error` | "Twitch not reachable" | `bad` |
| missing (older server) | "Twitch off" | neutral |

The pill is not a button. It is inside the existing polite live region (`.statusRow`), so a change to "Twitch needs login" is announced.

## Copywriting contract

All copy is sentence case, plain verbs, no all-caps labels, no exclamation marks, no em dashes (CLAUDE.md). Errors say what happened and what to do. The wording of every row is Provisional, owner to confirm, except rows marked as from CONTEXT or fixed by a requirement. Words in braces are filled in by the dashboard.

| Element | Copy |
|---------|------|
| Tab title | "Twitch" |
| Tab intro (`TwitchSettings` docstring) | "Connect your Twitch account so subs, resubs and gifts drop balls without a bot." |
| Card heading | "Twitch connection" |
| Primary CTA | "Connect Twitch" |
| CTA while the request runs | "Starting login" |
| Secondary action, connected | "Disconnect Twitch" |
| Secondary action, connecting | "Cancel login" |
| Copy action | "Copy code" |
| Status: checking | "Checking Twitch" |
| Status: not set up | "Not set up" |
| Status: off | "Not connected" |
| Status: waiting for approval | "Waiting for you to approve it on Twitch" |
| Status: connecting | "Connecting to Twitch" |
| Status: connected | "Connected" |
| Status: needs login | "Needs login" |
| Status: error | "Can't reach Twitch" |
| Status: expired | "The code expired" |
| Status: declined | "Login not finished" |
| Empty state heading (not set up) | The status words "Not set up" |
| Empty state body (not set up) | "Twitch needs a Client ID from your own Twitch app before it can connect. Follow the Twitch setup guide to register one (about five minutes), paste the Client ID below and save. Or send subs in from Streamer.bot (see API access)." with "Twitch setup guide" as a link to the guide page |
| Body: off | "Connect your Twitch account to drop a ball for every sub, resub and gift, with no bot. Plinkathon only asks to see your subscriptions, and never stores a password." |
| Body: waiting for approval | "Open the Twitch approval page, sign in as the channel owner, and approve Plinkathon." |
| Code box line 6 | "If Twitch asks for a code, enter the one above." |
| Code box expiry | "Expires in {m}:{ss}" |
| Body: connecting without a code | "This usually takes a few seconds. If it lasts more than a minute, press Cancel login and connect again." |
| Body: code expired | "The code is only valid for a short time. Press Connect Twitch to get a new one." |
| Body: declined | "The login was declined or stopped before it finished. Press Connect Twitch to try again." |
| Body: connected | "Subs, resubs and gifts on your channel now drop balls." |
| Body: needs login | "Twitch no longer accepts the saved login, so new subs are not reaching the board. This also happens after you change the Client ID. Connect again to carry on." |
| Body: cannot reach Twitch | "Plinkathon can't reach Twitch right now and keeps trying by itself. If this lasts, check your internet connection, or press Disconnect Twitch and connect again." |
| Gap note | "Twitch dropped from {start} to {end}. Subs in that time may be missing, because Twitch doesn't send them again. Check your Twitch activity feed and add any that are missing with Try it." |
| Gap note dismiss | "Hide gap note" |
| Unsaved Client ID hint | "Save your changes first, so Connect Twitch uses the new Client ID." |
| Note 1 (Prime) | "Prime subs reach Plinkathon from Twitch as tier 1 subs, so they use the Tier 1 multiplier. The Prime multiplier does not apply to Twitch subs that Plinkathon receives directly. Prime subs sent from Streamer.bot still use it." |
| Note 2 (silent renewals) | "Twitch sends no event when a sub renews on its own. Only resubs a viewer shares in chat drop a ball, so the count can differ from a bot that reports every renewal." |
| Title `extraBallOnTierUpgrade` | "Extra ball for a tier upgrade" |
| Description `extraBallOnTierUpgrade` | "A viewer who moves to a higher tier soon after subscribing gets another ball. Off: the upgrade counts as the sub they already got." |
| Title `extraBallOnPaidSwitch` | "Extra ball when a gifted or Prime sub turns paid" |
| Description `extraBallOnPaidSwitch` | "A viewer whose gifted or Prime sub becomes a paid sub soon after gets another ball. Twitch doesn't say which kind the earlier sub was, so this one switch covers both. Off: it counts as the sub they already got." |
| Title `clientId` | "Client ID" |
| Description `clientId` | "The Client ID of your own Public Twitch app. The Twitch setup guide shows how to register one. It is not a secret. Changing it signs Twitch out, and you connect again." |
| Placeholder `clientId` | "Paste your Twitch app's Client ID" |
| Error toast: not set up | "Twitch isn't set up. Paste your Twitch app's Client ID under Client ID and save, then press Connect Twitch." |
| Error toast: Client ID rejected | "Twitch didn't accept the Client ID. Check it matches your app in the Twitch developer console, and that the app is set to Public." |
| Error toast: unreachable | "Couldn't reach Twitch. Check your internet connection, then press Connect Twitch again." |
| Error toast: any other connect failure | "Couldn't start the Twitch login. Wait a moment and press Connect Twitch again." |
| Error toast: disconnect failed | "Couldn't disconnect Twitch. Press Disconnect Twitch again, or delete tokens.json in the data folder." |
| Success toast: disconnected | "Twitch disconnected. The saved login is deleted from this PC." |
| Destructive confirmation: title | "Disconnect Twitch?" |
| Destructive confirmation: text | "Subs, resubs and gifts will stop dropping balls until you connect again. Plinkathon deletes the Twitch login it saved on this PC." |
| Destructive confirmation: buttons | Confirm "Disconnect Twitch", dismiss "Keep connected" |
| Pill texts | See the pill table: "Twitch off", "Connecting to Twitch", "Twitch connected", "Twitch needs login", "Twitch not reachable" |

README wording for the Twitch recipe is maintainer copy and not part of this contract. The README and the Prime note must say the same thing about `primeMultiplier` (CONTEXT: documentation only).

## UI considerations

Applicable state considerations resolved: 21 covered, 4 backstop, 0 unresolved. Copy for every state lives in the copywriting table above.

| Category | Element(s) | Status | Resolution / reason |
|----------|------------|--------|---------------------|
| empty | Connection card with no Client ID (static-content) | covered | "Not set up" status, body names the two ways forward, Connect disabled |
| empty | Connection card with a Client ID and no login | covered | "Not connected" with the one primary action |
| loading | Connection card before the first status answer | covered | "Checking Twitch" with Connect disabled, so no early press |
| loading | Connect request in flight | covered | Button text "Starting login", disabled |
| loading | Waiting for the user to approve | covered | Code box with a countdown, 2000 ms status poll, "Cancel login" available |
| populated | Connected | covered | Mint dot, "Connected", the Disconnect button, the notes |
| populated | Code box | covered | Code, copy, link, address, expiry |
| error | Connect request fails (not set up, Client ID rejected, unreachable, other) | covered | One toast per reason, card unchanged |
| error | Code expires | covered | Local countdown reaches 0, box removed, "The code expired" with a new Connect |
| error | Login declined or stopped | covered | Status falls back to off while a code was showing, "Login not finished" |
| error | Refresh fails after the connection was live | covered | `needsLogin`, candy dot, pill bad, body says what to do |
| error | Twitch unreachable while connected | covered | `error`, candy dot, pill bad, body says it keeps trying |
| error | Disconnect request fails | covered | Error toast names the manual fix |
| error | Dashboard is signed out of its own API | covered | `apiFetch` already asks for the token on 401 and retries |
| partial | Unsaved Client ID change | covered | Connect disabled with the "Save your changes first" hint, because the server connects with the saved value |
| partial | Client ID saved or imported with a new value | covered | The card refetches status after Save and Import and shows Needs login; the field description warned first |
| partial | Gap after a reconnect | covered | Gap note with times and a page-load dismiss, never a failure state |
| partial | Page reloaded while a login is waiting | covered | No code in memory, so the "Connecting without a code" state offers Cancel login |
| partial | Extra-ball switches all off (the default) | covered | Descriptions state what off does; nothing else on the tab depends on them |
| zero-one-many | Buttons in the card | covered | At most two buttons in the row, one of them the only accent element |
| long-text | User code, address and Client ID | backstop | Code and address wrap with `overflow-wrap: anywhere`; checked by a Playwright screenshot with a 40 character code and a 300 character address at 1280px and 560px |
| long-text | Switch titles and descriptions | backstop | The longer title ("Extra ball when a gifted or Prime sub turns paid") wraps inside the 280px cell; checked in the same screenshot run |
| long-text | Note paragraphs and the gap note | backstop | Wrap at 75ch; checked at 1280px and 560px |
| overflow | Three states changing quickly (poll answers arrive late) | covered | The card redraws from the latest answer only; a stale poll answer is discarded when its request started before the last user action |
| overflow | Tab dirty dot | backstop | Behavior is the existing one; checked by a Playwright run that edits the Client ID and sees the dirty dot, then Discard |
| a11y | State change announcements | covered | `role="status"` on the status line; focus moves to the heading or code box when a button disappears |

The backstop rows are checked by a new `tests/checkTwitchCard.py` (Playwright, same pattern as `tests/checkPresets.py`) that drives the card through every state against a stubbed status endpoint and saves screenshots at 1280px and 560px.

## Registry safety

| Registry | Blocks used | Safety gate |
|----------|-------------|-------------|
| none | none | not applicable: no shadcn, no third-party registry, no CDN (CLAUDE.md invariant 7) |

## Provisional, owner to confirm

Choices this spec made that no source answered. Each is cheap to change. Provisional items already in `06-CONTEXT.md` are not repeated.

| # | Question | Options and trade-offs | Chose | Why |
|---|----------|------------------------|-------|-----|
| 1 | Where the Twitch controls live | A a new "Twitch" settings tab after "Subs and gifts". B a card in the left column beside "Try it": always visible, but the Client ID and switches are schema fields and would sit in a different place from the card. C inside the "Subs and gifts" tab: fewer tabs, the card pushes the existing fields down | A | The card and its schema fields stay together, and the extras hook (`sectionExtrasBefore`) already exists for this |
| 2 | Names of the switches and how they split | A two switches: tier upgrade, and one shared by gifted-to-paid and Prime-to-paid. B three switches including a Prime-to-paid one: not possible, Twitch reports Prime as tier 1 with no flag. C one switch for all upgrades: simpler, loses the tier-only choice | A | CONTEXT asks for the finest split the payloads allow, and says to merge what Twitch cannot tell apart |
| 3 | A Twitch pill in the top bar | A add it. B card only: fewer elements, but a lost login hides on any other tab, and a lost login means silently missed subs | A | Costs one `span` and four lines of `setStatus`, and matches the OBS pill |
| 4 | Cancel login during a waiting login | A reuse the disconnect endpoint, which must stop an unfinished device login. B a fourth endpoint: cleaner, adds surface. C no cancel, wait for expiry: the user is stuck for up to 30 minutes | A | CONTEXT fixes three endpoints. The planner confirms Disconnect stops the poll and clears the in-memory login, or adds the fourth endpoint |
| 5 | Do not repeat the code after a page reload | A the status endpoint never returns the code, a reload shows "Connecting to Twitch" with Cancel login. B return the code again: friendlier after a reload, one more place a live code travels | A | CONTEXT: code and link go only to the connect response. A reload during approval is rare, and Cancel login plus Connect Twitch fixes it |
| 6 | Dismiss for the gap note | A dismiss for this page load only. B persist the dismissal: needs state and a place to keep it. C no dismiss: the note stays until the next gap or restart | A | A missed sub is worth a second look on the next visit, and no new state is stored |
| 7 | Copy "keeps trying by itself" for the error state | A say it. B say only "Can't reach Twitch": true whatever the implementation does | A | TWI-04 requires the connection to recover by itself. If the executor finds the error state does not retry, drop the clause |
| 8 | Wording of the notes | A the Prime note names Streamer.bot because `/api/hook` still accepts tier `prime`. B drop the Streamer.bot sentence: shorter, loses a true distinction | A | Streamers who use both sources need to know which multiplier applies |
| 9 | "Soon after" in the switch descriptions | A no number. B the dedupe window length from its settings constant, built into the description in `config.py` so it cannot drift | A for now | CONTEXT makes the window a constant not yet fixed. When the planner sets it, replace "soon after" with "within {n} minutes" using that constant, never a hand-typed number |
| 10 | Disconnect confirmation only when connected | A confirm only while live intake would stop. B confirm always: more clicks for a stale login. C never confirm: one slip stops intake mid-stream | A | The cost of a slip is highest when connected |
| 11 | Pill text "Twitch off" for a build with no Client ID | A the same text as off. B "Twitch not set up": needs a sixth public status word, which CONTEXT keeps to five | A | Keeps the public vocabulary as CONTEXT locked it; the card holds the detail |

## Open owner questions

Planned around, not decided here (from `06-CONTEXT.md`), with their UI effect:
1. Plinkathon ships no Twitch app and no Client ID (owner decision 2026-12-09). UI effect: every fresh install shows "Not set up" with Connect disabled until the streamer pastes the Client ID of their own Public Twitch app and saves. The not-set-up body links to the setup guide page `docs/guide/twitch.md`, which walks through registering the app.
2. The live login on the owner's channel is owner UAT. UI effect: the card is built and screenshot-checked against a stubbed status endpoint and the fake Twitch servers only.

## Deferred (found while writing this spec)

* `.statusDot` base box styling is scoped to `.soundStatus` and `.keyframeStatus`, so a third user needs the selector list extended. A shared `.statusDot` base rule would be tidier. Out of scope for this phase, which adds one selector to the list.
* The existing inline style `margin:0 0 20px` on the overlay tab's extra box is off the 4 point scale. This phase uses a class with 24px for its own card and leaves the overlay box alone.

## Checker sign-off

Self-check against the seven dimensions in `gsd-ui-checker`, 2026-12-09:

- [x] Dimension 1 Copywriting: PASS. The CTA "Connect Twitch" and the confirm action "Disconnect Twitch" and the secondary action "Cancel login" are verb plus noun, the gap note action is "Hide gap note", the dismiss is "Keep connected"; no bare OK, Cancel or Dismiss label remains; the not-set-up empty state names the next step; every error row says what happened and what to do; the one risky action (Disconnect while live) has a confirmation
- [x] Dimension 2 Visuals: PASS. Focal point declared (status line with its action, the user code while waiting); focus management declared for every state change that removes a button; no icon-only actions
- [x] Dimension 3 Color: PASS. 60/30/10 declared; accent reserved for six named elements plus one named semantic exception for the problem markers, one element new ("Connect Twitch"); neutral lilac used for not set up, off and connecting so they never read as failures; color is never the only signal
- [x] Dimension 4 Typography: PASS. Four sizes rendered on the Twitch surfaces (14, 16, 20, 26) and two weights (400, 700). The global 13px and 15px control sizes are overridden by rules scoped to `#panel-twitch` and to the Disconnect dialog (see Typography); page chrome shared by every tab (tab strip, top bar, save bar) is out of scope
- [x] Dimension 5 Spacing: PASS. New rules use 4, 8, 16 and 24 only; the 75ch measure and the 12px radius are declared as non-spacing values; existing off-scale values are out of scope and not copied
- [x] Dimension 6 Registry Safety: PASS. No registry, no third-party blocks
- [x] Dimension 7 Inventory Provenance: PASS. The widget renderer list carries a complete provenance line (command, count, package and version, date) above its table, and the table is declared non-exhaustive

**Approval:** pending (self-check only, no BLOCK; owner confirmation of the Provisional table still open)

_Researcher: gsd-ui-researcher_
