---
phase: "5"
slug: "timer-presets"
status: approved
shadcn_initialized: false
preset: none
created: "2026-12-09"
reviewed_at: "2026-12-09"
---

# Phase 5: UI design contract

Visual and interaction contract for the phase 5 surfaces. It adds no new page, no new tab and no overlay change. It covers three places on the dashboard:

1. The Send results tab: the "Add output" preset select reads presets from the settings schema, shows a check note under it, and every output card gets two new switches, "Skip results of 0 seconds" and "Safe to resend"
2. Recent results: a "skipped" delivery badge, and "Resend failed" asks first when a target could add the time twice
3. The existing confirm dialog, toast and output card result line, reused with new copy

The overlay (`overlay.*`) is not touched, so the Chromium 103 limits in CLAUDE.md are not in play; the dashboard rules below still avoid anything new beyond what `dashboard.css` already uses.

Sources used, in the order they won: `CLAUDE.md` (UI copy rules, no framework, no CDN, schema-driven settings, widget not timer), `05-CONTEXT.md` (locked decisions and its own provisional items), `.planning/ROADMAP.md` phase 5 success criteria, `.planning/REQUIREMENTS.md` (TMR-01 to TMR-04), `.planning/research/FEATURES.md` and `SUMMARY.md` (request shapes, Subathon Manager's 0 second default), `04-UI-SPEC.md` and `03-UI-SPEC.md` (house style), existing code (`dashboard.css`, `dashboard.js`, `dashboard.html`, `config.py`, `outputs.py`, `engine.py`). Choices no source answered are marked "Provisional, owner to confirm" and collected in the section of that name near the end. Provisional items already listed in `05-CONTEXT.md` are not repeated there.

## Design system

| Property | Value |
|----------|-------|
| Tool | none (plain HTML, CSS and JS, no build step: CLAUDE.md) |
| Preset | not applicable |
| Component library | none. The dashboard's own widget renderers in `dashboard.js` (`renderField`, `fieldShell`, `renderObjectList`) and the classes in `dashboard.css` are the design system |
| Icon library | none. Every control is a text button or a text link, so there is no icon-only action |
| Font | Body: Atkinson Hyperlegible (local, `fonts.css`), fallback "Segoe UI", system-ui. Display: Bungee (local), fallback "Arial Black". Mono: Consolas, "Cascadia Mono" |

shadcn gate: not applicable. The stack is not React, Next.js or Vite, and CLAUDE.md forbids frameworks and bundlers.

### Widget renderers and reused building blocks

Enumerated by `/usr/bin/grep -oE 'widget === "[a-zA-Z]+"' plinkathon/static/dashboard.js | sort -u`, 9 widget renderers, plinkathon@0.2.0, 2026-12-09.

The renderers are `color`, `duration`, `objectList`, `secret`, `slots`, `soundFile`, `template`, `textarea`, `themeFile`, plus the untyped branches for booleans (switch), enums (select), range fields and numbers. The table below is a non-exhaustive list of what this phase reuses, not an allowlist.

| Building block | Where it lives | Used for |
|----------------|----------------|----------|
| `renderObjectList` and `.slotTools` row | `dashboard.js`, `dashboard.css` | The preset select, "Add output" and the new check note under them |
| `outputPresets` (to be removed) | `dashboard.js` line 23 | Replaced by `prop.presets` from the schema; the dashboard keeps no copy |
| Boolean switch (`.switchField`, `.switch`) through `fieldShell` | `renderField` boolean branch | `skipZero`, `resendSafe` on each output card |
| `.hint` | `dashboard.css` | Check note text and the new field descriptions |
| `.badge`, `.badge.ok`, `.badge.failed` | `renderResults`, `dashboard.css` | New `skipped` state on the default neutral badge |
| `confirmAction(title, text, okLabel)` and `#confirmDialog` | `dashboard.js`, `dashboard.html` | The resend warning, with one new optional cancel label argument |
| `toast(message, isError, ms)` | `dashboard.js` | Toast after adding a timer preset; existing resend toasts |
| `.cardResult` | `renderObjectList` | "Send test" result for a skipped or not-retried test |
| `template` widget chips | `renderField`, `templateVariables` | `dropGuid` shows up as a chip with no dashboard change |

## Spacing scale

Declared values (all multiples of 4, standard set only):

| Token | Value | Usage in this phase |
|-------|-------|---------------------|
| xs | 4px | Gap between the lines inside the check note (`gap: 4px`) |
| sm | 8px | Check note distance below the select row (`margin-top: 8px`) |
| md | 16px | Not used by new rules (the confirm dialog keeps its existing 16px text margin) |
| lg | 24px | Not used by new rules |
| xl | 32px | Not used by new rules |
| 2xl | 48px | Not used by new rules |
| 3xl | 64px | Not used by new rules |

Non-spacing values: check note `max-width: 75ch` (the existing `.tabIntro` measure).

Exceptions: none added by this phase. Existing rules use off-scale values (for example the `.slotTools` 10px gap and 12px top margin, the 6px badge gap, the 22px panel padding). They are out of scope and stay as they are; this phase does not copy them into new rules.

## Typography

The phase adds no new font size. New copy lands in four existing roles:

| Role | Size | Weight | Line height | Where |
|------|------|--------|-------------|-------|
| Badge | 12px | 400 | 1.5 (inherited) | The new "skipped" delivery badge (`.badge`) |
| Hint | 14px | 400 | 1.5 | The check note under the preset select, descriptions of `skipZero`, `resendSafe` and `retries` (`.hint`) |
| Body | 16px | 400 for dialog text, 700 for the toast | 1.5 | Resend dialog text (`dialog p`), the toast after "Add output" (`.toast`) |
| Heading | 20px | 700 | 1.25 | Resend dialog title (`h2#confirmTitle`) |

Weights: exactly two, 400 and 700. Body line height 1.5 (page default `font: 16px/1.5`), heading 1.25 (the existing `h2` rule).

Existing chrome that this phase fills with new words but does not restyle keeps its own size and is not part of the scale above: field labels on the output cards (15px bold, `.field > label`, the generated form's label size), the preset select and its option labels (15px, `select`), "Add output" and "Resend failed" (13px bold, `button.small`), the card result line (13px, `.cardResult`). No new CSS rule sets a font size.

## Color

Dashboard:

| Role | Value | Usage |
|------|-------|-------|
| Dominant (60%) | `#1E1433` (`--plum`) | Page background, inputs and selects, the output card fill |
| Secondary (30%) | `#2A1E47` (`--panel`), `#35295A` (`--raised`) | Settings panel, the confirm dialog, small buttons, badges |
| Accent (10%) | `#FF5D8F` (`--candy`) | Reserved list below |
| Destructive | `#FF5D8F` (`--candy`) | Failed delivery badge tint and dot, failed card result, the error toast. Nothing new |

Accent reserved for, and only for:
1. The "Save changes" button (`button.primary` in the save bar)
2. The selected settings tab underline
3. The filled track of range sliders (`accent-color`, existing rule)
4. "Add output" (`button.primary.small`, existing), the one filled accent element on the Send results tab
5. The confirm button inside a modal dialog (`#confirmOk`, existing), for this phase "Resend result"; only one dialog is open at a time

Items 4 and 5 are existing uses that the phase 3 and 4 lists left out; they are listed here so the list matches the code. This phase adds no new accent use. The check note, the switches, the skipped badge and the dialog text use no candy.

Semantic colors (existing meaning kept):
* `#3DDC97` (`--mint`): ok badge dot, ok card result, switch on. Nothing new
* `#9B8AC4` (`--lilac`): neutral badge dot. New use: the "skipped" badge, so a skip never reads as a failure
* `#C2B6DC` (`--muted`): check note text, hints, dialog text
* `#5BC0EB` (`--sky`): links (existing `a` rule). New use: the "Open the {product} docs" link in the check note
* `#F2C14E` (`--brass`): focus ring, unsaved dot, save bar. Nothing new

Color is never the only signal: the skipped badge says "skipped" in words, and every failed badge already carries the target name and a title with the error.

## Screens and elements

### Send results tab: preset select and check note

Focal point: the list of output cards. The add row under it (preset select plus "Add output", the tab's one accent element) is the primary action; the check note under the row is subordinate text. Visual order: cards, then the add row, then the note.

Preset select:
* Options come from `prop.presets` on the `targets` schema property (CONTEXT). `dashboard.js` keeps no preset list of its own; "Blank" is an entry in `presets.py` like the others
* Order and labels (order from CONTEXT, labels Provisional, owner to confirm, question 1):
  1. "Streamer.bot action"
  2. "Subathon Manager"
  3. "Mix It Up command"
  4. "Stagetimer (cloud, paid plan)"
  5. "Webhook (full JSON)"
  6. "Simple GET link"
  7. "Blank"
* The select keeps its existing `aria-label="Output type"` and its first option selected on load
* The select keeps its value after "Add output", so the note stays readable next to the card that was just added

Check note (new element, `p.hint.presetNote` holding lines, placed directly after the `.slotTools` row inside the object list wrapper):
* CSS: `.presetNote { display: grid; gap: 4px; margin-top: 8px; max-width: 75ch; }`. Color and size come from `.hint`
* `aria-live="polite"`, so a screen reader hears the note when the choice changes
* Rendered on load for the selected option and again on every `change` of the select
* Hidden (`hidden` attribute) when the chosen preset has neither check info nor help lines. That is the case for the four presets that move unchanged (Streamer.bot, webhook, GET link, blank)
* Line 1, the check sentence, built from the preset's check info (copy below). Always present for the three timer presets
* Lines 2 and 3, the preset's help lines, one `span` each (copy below)
* Last line: a link "Open the {product} docs" to the source URL, `target="_blank" rel="noopener"`. Rendered only when the URL starts with `https://`
* Dates are shown exactly as stored (`2026-12-09`), never parsed with `new Date`, so a date-only value cannot shift a day in a timezone west of UTC
* Every value is set with `textContent` or as an attribute through `el()`, never as HTML

After "Add output" with a preset that has check info, a toast repeats the check record (copy below), not an error toast, shown for 7000 ms, and every toast goes away at once on a click (it sits over the top right of the page, where a card's fields can be). Presets without check info keep today's behavior (no toast). The new card appears at the end of the list as today.

Empty list: the existing paragraph under an empty list gets presets-aware copy (below).

### Output cards: new switches

Two new `OutputTarget` fields, rendered by the existing boolean branch as `.switchField` rows with label and description. Schema field order, which decides the card order (Provisional, owner to confirm, question 2): `name`, `enabled`, `fireOn`, `method`, `url`, `headers`, `bodyTemplate`, `sign`, `skipZero`, `timeoutMs`, `retries`, `resendSafe`. `resendSafe` sits right after `retries` because it changes what retries do.

Card density (05-UI-REVIEW fix 3): the field order above stays, so the two switches are not moved into a shared row. Instead `.outputCard .fieldGrid` uses 220px minimum columns, so at 1280px Name, On, Send when and Method share a row, the four settings from Sign with HMAC to Retries share the next one, and only Safe to resend sits alone at the end. Other tabs keep the 280px grid.

* `skipZero`: off by default, on in the three timer presets
* `resendSafe`: off by default, off in all presets (CONTEXT)
* `retries` gets a description for the first time, because its behavior now depends on `resendSafe` (copy below)
* Neither switch hides or disables another field

"Send test" on a card:
* The test result goes through the same skip rule as a real result. If a test with `skipZero` on rolls 0 seconds (only possible when the base time is 0), the card result shows the skipped copy in the neutral `.cardResult` look, not the ok or failed look
* A test that timed out with `resendSafe` off shows the not-retried error text below in the failed look (`.cardResult.failed`)
* Placeholder values (`PASTE_COMMAND_ID`, `PASTE_ROOM_ID`, `PASTE_API_KEY`) are sent as typed, and the receiver's own error shows in the failed look (CONTEXT). The dashboard adds no placeholder check

### Recent results: skipped badge

* A delivery record with `skipped: true` renders as `span.badge.skipped`, text "{name} skipped", title the skipped copy below. No new CSS rule: the default `.badge` already has the neutral lilac dot; `skipped` is a state hook only
* `renderResults` checks `record.skipped` before `record.ok` in both loops (enabled targets and records for targets no longer enabled)
* A skipped record never counts as failed anywhere on the dashboard: it does not show "Resend failed", is never in the resend dialog, does not fire the "didn't accept a result" toast on a `delivery` message, and does not put the target in the outputs pill's failing list
* For the toast rule, the `delivery` message on `/ws` carries `skipped: true` for a skipped record (a boolean, no secret, invariant 4 holds), or the record is not broadcast as a failure at all; the engine picks the shape, the dashboard rule above is fixed

### Recent results: resend warning

"Resend failed" keeps its label, place and look. Its condition becomes: at least one delivery record that is not ok and not skipped.

On press:
1. Work out the resend set the same way `Engine.resend` does: every target in the saved settings (`ui.saved.outputs.targets`, not the unsaved draft, because the server resends with saved settings) whose record for this result exists, is not ok and is not skipped
2. The caution set is the resend targets with `resendSafe` off
3. Caution set empty: resend at once, no dialog, today's toast ("Resending to {names}")
4. Caution set not empty: open the existing confirm dialog with the copy below
   * Title names the whole resend set; the text names only the caution set
   * Under the warning, one line per caution target with its last error from the record, so the streamer can judge (a refused connection could not have added time). The warning is still shown for every reason (CONTEXT: per target, not per reason)
   * The confirm button reads "Resend result" (accent fill, existing `#confirmOk`), the cancel button reads "Don't resend"
   * The dialog opens with focus on "Don't resend" (first button in the form, existing order), so Enter or Escape right away sends nothing
5. Confirm: one `POST /api/results/{dropId}/resend` as today, then today's toast
6. Don't resend, Escape or closing the dialog: nothing is sent, no toast
7. Resend set empty but the button was shown (a failed record whose target was removed or renamed): send as today and show today's "Nothing to resend" toast

Dialog changes, kept small:
* `confirmAction(title, text, okLabel, cancelLabel = "Cancel")`: the new optional argument sets the cancel button text and is reset to "Cancel" on every call, so the Remove and Reset dialogs are unchanged. The cancel button gets an id (`confirmCancel`) for this
* New rule `#confirmText { white-space: pre-line; overflow-wrap: anywhere; }`, so the per-target lines break where the text has a newline and a long error or URL wraps inside the 460px dialog. Existing dialog texts have no newlines, so they look the same
* Error text comes from a downstream server and is set with `textContent` (as `confirmAction` already does), never as HTML

The resend API and its README note are unchanged (CONTEXT): a script calling it resends without asking.

## Copywriting contract

All copy is sentence case, plain verbs, no all-caps labels, no exclamation marks, no em dashes (CLAUDE.md). Placeholder tokens such as `PASTE_COMMAND_ID` are values in preset text, not labels, so their capitals are intended (CONTEXT). The wording of every row is Provisional, owner to confirm, except rows marked as from CONTEXT. Words in braces are filled in by the dashboard.

| Element | Copy |
|---------|------|
| Primary CTA | "Add output" (existing). Saving stays "Save changes" |
| Phase action in the dialog | "Resend result" |
| Dialog dismiss | "Don't resend" |
| Option labels | "Streamer.bot action", "Subathon Manager", "Mix It Up command", "Stagetimer (cloud, paid plan)", "Webhook (full JSON)", "Simple GET link", "Blank" |
| Check sentence, documentation and source | "Checked against the {product} {version} documentation and source code on {checkedOn}. Not replayed on this PC." |
| Check sentence, documentation only | "Checked against the {product} documentation on {checkedOn} ({version}). Not replayed on this PC." With no version in the docs, `{version}` is "version not stated in the docs" (CONTEXT) |
| Check sentence, replayed | "Replayed against {product} {version} on this PC on {checkedOn}." Used when a later owner UAT replays a preset; no preset ships with it in this phase |
| Docs link | "Open the {product} docs" |
| Subathon Manager help, line 1 | "Sends each result's seconds to Subathon Manager on this PC (port 14040) as one external sub. Multipliers you turned on in Subathon Manager still apply on top." |
| Subathon Manager help, line 2 | "Results of 0 seconds are skipped, because Subathon Manager would add its 60 second default instead." |
| Mix It Up help, line 1 | "Turn on Mix It Up's Developer API (Services, Developer API, Connect), then paste your command's id over PASTE_COMMAND_ID in the URL." If the docs re-read by the executor name where the id is shown, add that place in the same sentence: "You'll find the id under {place}." |
| Mix It Up help, line 2 | "Your command gets the seconds as its first argument and the viewer's name as its second, and adds them to whatever timer it drives." |
| Stagetimer help, line 1 | "Sends only your room id and the seconds to Stagetimer's servers over the internet. Its API needs a paid Stagetimer plan." (CONTEXT: the note must say both) |
| Stagetimer help, line 2 | "Paste your room id over PASTE_ROOM_ID in the URL and your API key over PASTE_API_KEY in Headers. Exports leave the key out." |
| Toast after adding a timer preset | "{product} added, {short check}. Send test adds real time to your timer." `{short check}` is "checked against its documentation and source on {checkedOn}", "checked against its documentation on {checkedOn}" or "replayed on this PC on {checkedOn}" |
| Empty state heading (no outputs) | None; the empty list is one line of body text |
| Empty state body (no outputs) | "No outputs yet. Pick your timer or bot below, then press Add output." (replaces "No outputs yet. Add one below to send results to your timer or bot.") |
| Empty state (preset with no note) | The note is hidden; nothing shows under the select |
| Title `skipZero` | "Skip results of 0 seconds" (CONTEXT) |
| Description `skipZero` | "A ball that lands on 0 seconds sends nothing to this output. Turn this on for timers that turn 0 into a default amount, like Subathon Manager." |
| Title `resendSafe` | "Safe to resend" (CONTEXT) |
| Description `resendSafe` | "Turn on only if this target ignores a result it already has, so a resend can't add the time twice." (CONTEXT) |
| Description `retries` (new) | "Tries again after a refused connection or a server error. After no answer in time, or a dropped or reset connection, it tries again only when Safe to resend is on, since the first try may have added the time." |
| Skipped badge | "{name} skipped" |
| Skipped badge title and skipped test result | "Not sent: this result was 0 seconds and Skip results of 0 seconds is on." For a test: "Skipped: the test result was 0 seconds and Skip results of 0 seconds is on. Set a base time above 0 to test." |
| Error state: timeout without retry | Delivery error text: "no answer within {timeoutMs} ms. Not retried, because the first try may have added the time. Check your timer, then resend if it's missing." Shown in the failed badge title, the card result line and the resend dialog |
| Error state: placeholder still in place | The receiver's own error in the existing failed look (CONTEXT); the help lines above say what to paste where |
| Dialog title, one target | "Resend to {name}?" (CONTEXT) |
| Dialog title, two targets | "Resend to {name} and {name}?" |
| Dialog title, three or more | "Resend to {n} outputs?" |
| Dialog text (destructive confirmation) | "{names} may already have added this time, even though the send looked like it failed. Resending could add it twice, so check your timer first." Then one line per caution target: "{name}, last try: {error}" `{names}` joins with commas and "and". Reworded from CONTEXT's "even though Plinkathon didn't get an answer", which is wrong for a failure that did get an answer, such as HTTP 500 |
| Resend toasts | Existing: "Resending to {names}" and "Nothing to resend" |
| Destructive confirmation | Resend result: the dialog above (could add time twice). Remove output keeps its existing dialog. No other new risky action |

README wording for timers without a preset stays "no documented API found", never "has no API" (CONTEXT). README recipes are maintainer copy, not part of this UI contract.

## UI considerations

Applicable state considerations resolved: 16 covered, 3 backstop, 0 unresolved. Copy for every state lives in the copywriting table above.

| Category | Element(s) | Status | Resolution / reason |
|----------|------------|--------|---------------------|
| empty | Output list (list-collection) | covered | No outputs shows the presets-aware empty line |
| empty | Check note for a preset with no check info (static-content) | covered | The note is hidden |
| populated | Check note for a timer preset | covered | Check sentence, help lines and the docs link; repeated as a toast after "Add output" |
| loading | Preset select (form) | covered | Options arrive with the settings schema in `init()`; until then the settings panel is not drawn, as today. A failed schema load keeps the existing "Couldn't load settings" toast |
| error | Send to a placeholder URL or key | covered | Receiver's own error in the failed badge and card result |
| error | Timeout with Safe to resend off | covered | One attempt, then the not-retried error text |
| error | Resend dialog with a downstream error that holds markup | covered | `textContent` only; long text wraps inside the dialog |
| partial | Resend set mixes safe and unsafe targets | covered | Title names all, text names only the unsafe ones, one request resends all |
| partial | Resend set all safe | covered | No dialog, resend at once |
| partial | Unsaved change to Safe to resend | covered | The dialog follows saved settings, the same ones the server resends with |
| partial | Result of 0 seconds with Skip results of 0 seconds on | covered | Skipped badge, no failure toast, no resend, not failing in the outputs pill |
| partial | Test send that rolls 0 seconds | covered | Skipped test copy in the neutral card result look |
| zero-one-many | Resend dialog title | covered | One name, two names with "and", three or more as a count |
| zero-one-many | Failed record for a removed or renamed target | covered | Button shows, resend returns "Nothing to resend" as today |
| overflow | 20 outputs (the most allowed) | covered | Existing "That's the most outputs allowed" toast |
| overflow | Dialog dismissed by Escape or the backdrop | covered | Counts as "Don't resend": nothing is sent |
| long-text | Dialog title and text with 40-character output names and a 160-character error | backstop | Wraps inside the 460px dialog; checked by a `tests/checkPresets.py` screenshot of the open dialog |
| long-text | Check note for Mix It Up and Stagetimer | backstop | Wraps at 75ch under the select; checked by a Playwright screenshot of the Send results tab at 1280px and 560px |
| long-text | Toast after adding a timer preset | backstop | Wraps inside the 420px toast; captured in the same `tests/checkPresets.py` run |

## Registry safety

| Registry | Blocks used | Safety gate |
|----------|-------------|-------------|
| none | none | not applicable: no shadcn, no third-party registry, no CDN (CLAUDE.md invariant 7) |

## Provisional, owner to confirm

Choices this spec made that no source answered. Each is cheap to change. Provisional items already in `05-CONTEXT.md` (preset values, the `skipZero` and `resendSafe` names and defaults, the CONTEXT dialog copy, the retry rule) are not repeated.

| # | Question | Options and trade-offs | Chose | Why |
|---|----------|------------------------|-------|-----|
| 1 | Option labels in the preset select | A "Subathon Manager", "Mix It Up command", "Stagetimer (cloud, paid plan)": the cloud and cost facts are visible before picking. B product names only: shorter, the facts wait for the note. C group timers under an optgroup "Timers": tidier, one more element | A | The Stagetimer open owner question is about cost and data leaving the PC; saying so in the option label is the narrowest honest form |
| 2 | Where the new switches sit on the card | A `skipZero` after `sign`, `resendSafe` after `retries`. B both at the end. C both near the top under `enabled`: more visible, crowds the request fields | A | Each switch sits next to the field it changes |
| 3 | Check note form | A always-visible hint lines under the select. B a `details` element: hidden until opened, easy to miss the "not replayed" fact. C only the toast: gone after 7 s | A | Criterion 3 wants the dashboard to say how it was checked; a visible line can't be missed |
| 4 | Dialog dismiss label | A "Don't resend" through a new optional `cancelLabel`. B keep "Cancel": no code change, says less. C "Check my timer first": longer, sounds like it does something | A | The safe choice names what it does; other dialogs keep "Cancel" |
| 5 | Last error in the dialog | A one "{name}, last try: {error}" line per caution target. B no error, warning only: shorter. C hide the dialog for refused connections: that is the deferred per-reason idea | A | Lets the streamer judge without changing the per-target rule CONTEXT set |
| 6 | Dialog text wording | A "may already have added this time, even though the send looked like it failed": true for timeouts and error answers. B CONTEXT's "even though Plinkathon didn't get an answer": wrong after an HTTP 500 answer | A | Accuracy; same meaning and length |
| 7 | Toast after adding a timer preset | A check record plus "Send test adds real time to your timer.", 7000 ms. B check record only. C no toast | A | CONTEXT asks for the check record in the toast; the test warning matters during a live subathon |
| 8 | Empty list copy | A "No outputs yet. Pick your timer or bot below, then press Add output." B keep today's line | A | Points at the presets, names the button to press |
| 9 | Not-retried error text | A the timeout text plus "Not retried, because the first try may have added the time. Check your timer, then resend if it's missing." B the bare timeout text: no explanation for the single attempt | A | Errors say what happened and what to do (CLAUDE.md) |

## Open owner questions

Planned around, not decided here (from `05-CONTEXT.md`), with their UI effect:
1. Stagetimer as a paid cloud vendor. UI: the option label and help line 1 say "cloud" and "paid plan" and what is sent. Removing the preset removes its option and note with no other dashboard change.
2. Subathon Manager's AGPL-3.0-only license. UI: none beyond the option and its note; removing the preset removes both.
3. Timeout retries for all targets with Safe to resend off. UI: the `retries` description and the not-retried error text assume the wide rule. With the narrower option (`retries: 0` on the three timer presets only), drop the second sentence of the `retries` description and the "Not retried" sentence of the timeout text; nothing else changes.

## Deferred (found while writing this spec)

* `.planning/phases/03-slot-effects-and-sound-packs/03-UI-SPEC.md` line 90 and `.planning/phases/04-bigger-moments/04-UI-SPEC.md` line 98: the accent lists name three uses, while `dashboard.js` line 702 ("Add output") and `dashboard.html` lines 120 and 130 (token and confirm dialogs) also fill with the accent. Corrected in this spec's list; the earlier specs stay as written.

## Checker sign-off

Self-check against the seven dimensions in `gsd-ui-checker`, 2026-12-09:

- [x] Dimension 1 Copywriting: PASS. The CTA "Add output" and the dialog action "Resend result" are verb plus noun, the dismiss is "Don't resend", not "Cancel"; the empty list line names the next step; every error row says what happened and what to do; the one risky action (a resend that could add time twice) has a confirmation with copy for one, two and many targets
- [x] Dimension 2 Visuals: PASS. Focal point declared for the Send results tab (output cards, then the add row, then the note); the resend dialog's focus starts on the safe button; no icon-only actions
- [x] Dimension 3 Color: PASS. 60/30/10 declared; accent reserved for five named elements, two of them existing uses now listed; the shared accent and destructive hex is separated by form; the skipped state uses the neutral lilac dot, never candy
- [x] Dimension 4 Typography: FLAG. Four sizes (12, 14, 16, 20) and two weights (400, 700), within limits, and no new CSS font size. Existing chrome that gets new words keeps its own 13px and 15px sizes, declared separately; not a blocker
- [x] Dimension 5 Spacing: PASS. New rules use 4 and 8 only; the 75ch measure is declared as a non-spacing value; existing off-scale values are out of scope and not copied
- [x] Dimension 6 Registry Safety: PASS. No registry, no third-party blocks
- [x] Dimension 7 Inventory Provenance: PASS. The widget renderer list carries a complete provenance line (command, count, package and version, date) above its table, and the table is declared non-exhaustive

**Approval:** approved 2026-12-09 (self-check, no BLOCK)

_Researcher: gsd-ui-researcher_
