---
phase: "4"
slug: "bigger-moments"
status: approved
shadcn_initialized: false
preset: none
created: "2026-12-09"
reviewed_at: "2026-12-09"
---

# Phase 4: UI design contract

Visual and interaction contract for the phase 4 surfaces. It adds no new page and no new dashboard widget. It covers four places:

1. The Animations tab of the dashboard: big moment fields, ghost ball and jackpot zoom toggles, two custom keyframe text areas with a live check line, a second timeline row and a "Play big entrance" button
2. The Text tab: one new field, "Incoming banner"
3. The preview panel: "Play big entrance" beside the existing replay buttons
4. The overlay: the incoming banner, ghost balls, the jackpot zoom and custom keyframe entrances and exits

Everything follows the existing look in `plinkathon/static/dashboard.css` and `overlay.css`. Nothing existing is restyled. New CSS rules use only the spacing and type values below.

Sources used, in the order they won: `CLAUDE.md` (UI copy rules, Chromium 103 overlay, no framework, no CDN, schema-driven settings, stable class names, `tuning` as the home of feel constants), `04-CONTEXT.md` (locked decisions and its own provisional items), `.planning/ROADMAP.md` phase 4 success criteria, `.planning/REQUIREMENTS.md` (MOM-01 to MOM-04), `.planning/research/ARCHITECTURE.md` sections 4 and 5, `03-UI-SPEC.md` (house style), existing code (`dashboard.css`, `dashboard.js`, `dashboard.html`, `overlay.css`, `overlay.html`, `overlay.js`, `config.py`). Choices no source answered are marked "Provisional, owner to confirm" and collected in the section of that name near the end. Provisional items already listed in `04-CONTEXT.md` are not repeated there.

## Design system

| Property | Value |
|----------|-------|
| Tool | none (plain HTML, CSS and JS, no build step: CLAUDE.md) |
| Preset | not applicable |
| Component library | none. The dashboard's own widget renderers in `dashboard.js` (`renderField`, `fieldShell`) and the classes in `dashboard.css` are the design system |
| Icon library | none. Every control is a text button, so there is no icon-only action |
| Font | Body: Atkinson Hyperlegible (local, `fonts.css`), fallback "Segoe UI", system-ui. Display: Bungee (local), fallback "Arial Black". Mono: Consolas, "Cascadia Mono" |

shadcn gate: not applicable. The stack is not React, Next.js or Vite, and CLAUDE.md forbids frameworks and bundlers.

### Widget renderers and reused building blocks

Enumerated by `/usr/bin/grep -oE 'widget === "[a-zA-Z]+"' plinkathon/static/dashboard.js | sort -u`, 9 widget renderers, plinkathon@0.2.0, 2026-12-09.

The renderers are `color`, `duration`, `objectList`, `secret`, `slots`, `soundFile`, `template`, `textarea`, `themeFile`, plus the untyped branches for booleans (switch), enums (select), range fields and numbers. The table below is a non-exhaustive list of what this phase reuses, not an allowlist.

| Building block | Where it lives | Used for |
|----------------|----------------|----------|
| `fieldShell` + `.field`, `.hint` | `dashboard.js`, `dashboard.css` | Label, control and description for every new field |
| Boolean switch (`.switchField`, `.switch`) | `renderField` boolean branch | `ghostBalls`, `jackpotZoom` |
| Enum select with `enumLabels` | `renderField` enum branch, `labels(...)` | `bigEnterEffect`, `bigEnterEasing`, the new "Custom keyframes" effect option |
| Number input with `aria-invalid` | `renderField` number branch | `bigEventAt`, `bigEnterDurationMs`, `bigBeatMs`, `ghostEveryMs` |
| `textarea` widget (mono 14px, wide) | `renderField` textarea branch | `customEnterKeyframes`, `customExitKeyframes`, with a new `check` schema hint |
| Status line (`.soundStatus` look, `.statusDot` ok, neutral, problem) | `dashboard.css`, `soundfield.js` | Keyframe check line under each keyframe text area |
| `.timeline`, `.timelineLegend`, `updateTimeline` | `dashboard.css`, `dashboard.js` | Second timeline row for big moments |
| `button.small` | `dashboard.css` | "Play big entrance" |
| `toast(message, isError)` and `formatErrors` | `dashboard.js` | Save and import refusals (existing 422 path) |
| `.banner` (jackpot) | `overlay.css`, `celebrate` | Model for the new `.incoming` banner, kept as a separate element |
| `spawnBall`, `keepAnimating`, `motionOk`, `frames`, `playPresence`, `settle`, `tuning` | `overlay.js` | Ghost balls, zoom, custom keyframes and the overlay guard |

## Spacing scale

Declared values (all multiples of 4, standard set only):

| Token | Value | Usage in this phase |
|-------|-------|---------------------|
| xs | 4px | Gap between a keyframe text area and its check line (`margin-top`, same as the sound status line) |
| sm | 8px | Gap inside the check line (dot to text), incoming banner padding top and bottom |
| md | 16px | Incoming banner padding left and right, its distance from the board top, its side margin (`max-width: calc(100% - 32px)`), gap above the second timeline row, banner entry slide distance |
| lg | 24px | Not used by new rules |
| xl | 32px | Not used by new rules |
| 2xl | 48px | Not used by new rules |
| 3xl | 64px | Not used by new rules |

Non-spacing values: incoming banner radius 12px (the existing `.feedItem` radius), banner ring 2px, check line dot 8px by 8px.

Exceptions: none added by this phase. Existing rules use some off-scale values (for example 6px, 10px, 18px, 22px, the `.timeline` 10px top margin and the `.buttonRow` 10px gap). They are out of scope and stay as they are; this phase does not copy them into new rules.

## Typography

Sizes used by the new elements. The three dashboard sizes map to existing classes; the overlay banner is the one new size.

| Role | Size | Weight | Line height | Where |
|------|------|--------|-------------|-------|
| Small label (small buttons, keyframe check line, timeline row labels) | 13px | 700 for buttons, 400 for the check line and row labels | 1 for buttons, 1.4 otherwise | `button.small`, `.soundStatus`, `.timelineLegend` |
| Hint (field descriptions) and keyframe text (mono) | 14px | 400 | 1.5 | `.hint`, `textarea` |
| Field (labels, inputs, selects) | 15px | 700 for labels, 400 for inputs | 1.5 for labels, 1.4 for inputs | `.field > label`, `input, select` |
| Overlay incoming banner | 24px | 700 | 1.2 | new `.incoming`, body font (`--bodyFont`) |

Weights: exactly two, 400 and 700. Body line height 1.5 (page default `font: 16px/1.5`). The incoming banner uses the body font, not Bungee, so viewer names stay readable at a glance; the jackpot banner keeps Bungee and its larger size, so a jackpot still reads as the bigger moment. Existing overlay sizes (jackpot banner up to 64px, feed 17px, floater up to 34px) are unchanged and out of scope.

## Color

Dashboard:

| Role | Value | Usage |
|------|-------|-------|
| Dominant (60%) | `#1E1433` (`--plum`) | Page background, every input, select and text area, the timeline box |
| Secondary (30%) | `#2A1E47` (`--panel`), `#35295A` (`--raised`) | Settings panel, small buttons |
| Accent (10%) | `#FF5D8F` (`--candy`) | Reserved list below |
| Destructive | `#FF5D8F` (`--candy`) | Error only in this phase: `aria-invalid` border on a refused keyframe text area, the problem dot on its check line, the error toast |

Accent reserved for, and only for (unchanged from phase 3):
1. The "Save changes" button (`button.primary`), the one filled accent element on screen
2. The selected settings tab underline
3. The filled track of range sliders (`accent-color`, existing rule)

No new element in this phase uses a candy fill. Accent and destructive share one hex in the existing palette; they stay apart by form (fill or thin track for accent, 1px border or 8px dot next to words for errors).

Semantic colors (existing meaning kept):
* `#3DDC97` (`--mint`): ok dot. New use: "Looks good" on the keyframe check line
* `#9B8AC4` (`--lilac`): neutral dot. New use: check could not run
* `#C2B6DC` (`--muted`): check line text, timeline row labels, hints
* `#F2C14E` (`--brass`): focus ring, unsaved dot, save bar. Nothing new

Timeline segment colors are categorical data colors, already hard-coded in `updateTimeline` (Entrance `#3DDC97`, Pause `#9B8AC4`, Ball falls `#5BC0EB`, Stays `#F2C14E`, Exit `#FF5D8F`). They are not accent use. The big moment row reuses the same color per kind of segment, so "Big entrance" is mint and "Longer pause" is lilac; the row label tells the rows apart.

Overlay (theming variables from `overlay.css`, so themes recolor everything):

| Role | Variable | Usage |
|------|----------|-------|
| Dominant | `--board` | The board, unchanged |
| Secondary | `--peg`, `--feedBackground`, `--nameTagBackground` | Pegs and the feed; new: the incoming banner fill (`--nameTagBackground`) and its 2px ring and 16px glow (`--peg`) |
| Accent | `--accent` | Stays reserved for jackpot moments (jackpot banner, jackpot feed glow, confetti). Phase 4 adds no accent use |
| Ghost ball | `--ball` at `tuning.ghostAlpha` | Faint ball, see Overlay below |

Color is never the only signal: every check dot sits next to words that say the same thing, and `aria-invalid` comes with the message.

## Screens and elements

### Animations tab: field order and new fields

Focal point: the existing "What happens when a sub comes in" box at the top of the tab (timeline and replay buttons). It stays first. The new fields are subordinate form fields in the schema grid; the two keyframe text areas are wide and sit after the presence fields, so they never push the toggles out of reach.

Field order in `AnimationSettings` (the schema order decides the form order; CONTEXT gives the grouping, the exact order is implementer's discretion within it, this is the contract default):

1. `autoHide`, `enterEffect`, `enterDurationMs`, `enterEasing`, `beatMs`
2. New: `bigEventAt`, `bigEnterEffect`, `bigEnterDurationMs`, `bigEnterEasing`, `bigBeatMs`
3. `holdAfterMs`, `exitEffect`, `exitDurationMs`, `exitEasing`, `slideDistance`, `staggerMs`
4. New, wide: `customEnterKeyframes`, `customExitKeyframes`
5. `ballEntry`, `pegWobble`, `ballSquash`, `ballTrail`, `bucketPulse`
6. New: `ghostBalls`, `ghostEveryMs`
7. `floaterStyle`, `feedAnimation`, `confetti`, `confettiAmount`, `jackpotFlash`, `jackpotShake`
8. New: `jackpotZoom`
9. `reduceMotion` (last, as today)

Big moment fields and `ghostEveryMs` stay visible and enabled when their feature is off, the same as `confettiAmount` with confetti off and `jackpotAt` at 0 today. No field is hidden or disabled by another field.

`bigEnterEffect` and the existing `enterEffect` and `exitEffect` gain one option, `custom`, labelled "Custom keyframes" through `effectLabels`.

### Animations tab: keyframe text areas and check line

Each keyframe field is the existing `textarea` widget, 6 rows, wide, mono 14px, `spellcheck="false"`, with a new schema hint `check="keyframes"` (beside `rows`, the way `secretPart` rides on `headers`). The textarea branch of `renderField` adds the check line when the hint is present. Settings stay defined once, in `config.py`.

Layout, top to bottom: label, text area (placeholder shows a valid example, copy below), check line, description `.hint`.

Check line: the same look as the phase 3 sound status line (8px dot plus 13px muted text, 4px above, `aria-live="polite"`). Implement by adding the new class to the existing `.soundStatus` selector, not by copying values.

Behavior:
* While typing, the dashboard calls `POST /api/keyframes/check` (behind `requireAuth`, through the existing `api()` helper, so a missing token opens the existing token dialog) 400 ms after the last keystroke, with the field kind (entrance or exit) and the text
* A response for text that has changed since the request is dropped
* While a check is in flight the line keeps its previous state; there is no spinner (the request is local and short)
* Passing text: mint dot and the "used by" copy below; `aria-invalid` removed
* Refused text: candy dot, the validator message, `aria-invalid="true"` on the text area (candy border)
* Empty text: the line is hidden, unless an effect that reads this field is set to Custom keyframes, then the problem dot and the empty-and-custom copy show
* Changing `enterEffect`, `bigEnterEffect` or `exitEffect` re-runs the "used by" and empty-and-custom rules without a request
* Check request failed (network or server error, not 401): lilac dot and the check-failed copy; retried on the next keystroke
* Preview: the dashboard sends a keyframe text to the preview only after a check of exactly that text passed. Until then `previewView` sends an empty string for it, and the overlay plays `fade` for a Custom keyframes effect. A typed `url(` never reaches the preview page
* Save and import keep the existing 422 path: "Not saved." toast with `formatErrors`, the validator message text unchanged

### Animations tab: timeline and replay buttons

The "What happens when a sub comes in" box gets:
* When `bigEventAt` is 0: today's single row, unchanged, with no row label
* When `bigEventAt` is above 0: two rows. Each row is a 13px muted label, then the existing `.timeline` bar, then its `.timelineLegend`. The second row sits 16px below the first row's legend
  * Row 1 label: "Normal event"
  * Row 2 label: "Big moment ({n} or more subs)", with `{n}` = `bigEventAt`
  * Row 2 segments: "Big entrance" (`bigEnterDurationMs + staggerMs`), "Pause and banner" (`bigBeatMs`; "Longer pause" when `incomingText` is empty), "Ball falls", "Stays", "Exit", using the same formulas and auto-hide rules as row 1
  * Row 2 legend ends with one more span: the already-shown note (copy below)
* The bar stays `aria-hidden="true"`; the legend text carries the same information, as today
* Known limit, kept from today: neither row reflects Reduce motion (the server shortens entrances to 300 ms with it on). Recorded as a deferred item, not fixed here

Buttons in the box: "Play entrance", "Play exit", then new "Play big entrance" (`button.small`). The preview panel's button row gets "Play big entrance" after "Play exit", before "Show on stream for 10 s". Both copies do the same thing:
* Always enabled, even with big moments off, so a streamer can try the look before turning it on
* Posts the replay message with the big sequence to the preview; the preview plays the big entrance from the draft settings, waits `bigBeatMs` with a sample incoming banner, then marks itself shown
* Sample banner values: `{user}` = "test_viewer" (the Try it default), `{count}` = `bigEventAt` when above 0, else 10, `{tier}` = "1"
* With `incomingText` empty, no sample banner shows, matching the stream
* "Play entrance" now also waits `beatMs` before marking the preview shown (CONTEXT fix)

### Text tab

One new field, `incomingText`, placed after `jackpotText` (the two banners side by side). Plain text input like the other text fields.

### Overlay: incoming banner

New element in `overlay.html`, inside `boardBlock`, after `.boardView` and before `.banner`, so a jackpot banner paints over it if they ever overlap:

`<div class="incoming" id="incoming" aria-live="polite"></div>`

Look (new rule in `overlay.css`, Chromium 103 safe: no `color-mix()`, nesting or `:has()`):
* `position: absolute; left: 0; right: 0; top: 16px; margin: 0 auto; width: max-content; max-width: calc(100% - 32px)` (centered without using `transform`, so the animation owns `transform`)
* `padding: 8px 16px; border-radius: 12px; background: var(--nameTagBackground); color: var(--text); box-shadow: 0 0 0 2px var(--peg), 0 0 16px var(--peg)`
* `font: 700 24px/1.2 var(--bodyFont); text-align: center; overflow-wrap: anywhere`
* At most two lines: `display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden`
* `opacity: 0; pointer-events: none` at rest
* `.incoming.show`: CSS animation `incoming`, duration from a custom property `--incomingMs` set by JS, easing `cubic-bezier(.2, 1.5, .4, 1)` (the jackpot banner's), `forwards`. Frames: 0% `translateY(-16px) scale(0.85)`, opacity 0; 15% `translateY(0) scale(1.05)`, opacity 1; 25% `scale(1)`; 85% opacity 1; 100% opacity 0
* `.incoming.show.reduced`: animation `incomingFade` (opacity only: 0, 1 at 15%, 1 at 85%, 0), `ease-out`. Used when `motionOk()` is false
* `show` and `reduced` are state classes. `.incoming` and `.boardView` join the stable class list in the `overlay.css` header comment and in `docs/customizing.md`

Behavior:
* Shown on a `moment` message with `kind: "incoming"`. Text is `incomingText` with `{user}`, `{count}` and `{tier}` filled the way `describe` fills feed text (escaped, `{user}` falls back to "someone"), set with `textContent`
* Duration: `max(durationMs, tuning.incomingMinMs)`, `incomingMinMs` 1200
* A second incoming message restarts the banner with the new text (remove `show`, reflow, add `show`, as the jackpot banner does)
* Empty `incomingText`: nothing shows
* `?only=feed` shows no incoming banner (it lives in the board block), same as the jackpot banner
* Visual order during a big moment: the board's big entrance first, then the banner during the pause, then the big ball. The banner never covers the slot row

### Overlay: ghost balls

* Drawn through `spawnBall` with a ghost flag, at `tuning.ghostAlpha` (0.45) with the tier 1 ball color (`--ball`); an `attract` message carries no tier
* No name tag, no feed entry, no floater, no sound, no bucket pulse, no confetti, no flash. Peg wobble, peg glow, ball squash and trail follow their toggles; the trail is drawn at the ghost alpha
* A ghost in the air when the exit starts is removed. A ghost message while the page is hidden, or while presence is not shown, is ignored
* Never the focal point: ghosts are deliberately low contrast so a real ball always reads first
* The dashboard shows nothing for ghosts: no stat, no recent result, no queue pill

### Overlay: jackpot zoom

* New wrapper `<div class="boardView" id="boardView">` around the canvas inside `boardBlock`; `.boardView { overflow: hidden; }`. The canvas keeps `display: block`
* On `celebrate`, under the existing `jackpotGapMs` gate, when `jackpotZoom` is on and `motionOk()` is true, `boardView.animate` runs `scale(1)` to `scale(tuning.zoomScale)` and back over `tuning.zoomMs`: frames at offset 0 (`scale(1)`), 0.25 (`scale(1.25)`), 0.65 (`scale(1.25)`), 1 (`scale(1)`), `ease-in-out`
* `tuning.zoomScale` 1.25, `tuning.zoomMs` 1200
* `transform-origin` at the winning slot's center x and the bucket row's center y, in canvas CSS pixels
* The zoom stays inside the canvas box (the wrapper clips it). Banners, the feed and the shake on `boardBlock` are not scaled. Flash and confetti are drawn on the canvas, so they zoom with it
* The canvas bitmap is scaled, so it is slightly soft while zoomed; accepted for a 1.2 s moment

### Overlay: custom keyframes

* Custom keyframes play on both parts (board block and feed) with the existing duration, easing and stagger. Entrance keyframes go from hidden to shown, exit keyframes from shown to hidden
* Guard (required): parse and `animate` inside `try`; on any failure play `fade` and call `settle` in every case, so the board always ends visible when entering. Failures go to `console.warn` only, never to the page
* An interrupted custom entrance restarts from its first frame; a visible jump is accepted
* Reduce motion forces `fade` and skips custom keyframes, as today

## Copywriting contract

All copy is sentence case, plain verbs, no all-caps, no exclamation marks, no em dashes (CLAUDE.md). Field titles follow the existing "(ms)" unit style. The wording of every row below is Provisional, owner to confirm, except where marked as from CONTEXT.

| Element | Copy |
|---------|------|
| Primary CTA | "Save changes" (existing save bar button, unchanged). New settings reach open overlays when saved |
| Phase action | "Play big entrance" (Animations box and preview panel) |
| Effect option label `custom` | "Custom keyframes" |
| Title `bigEventAt` | "Subs for a big moment" |
| Description `bigEventAt` | "An event with at least this many subs gets the big entrance, a longer pause and the incoming banner. A gift batch counts every sub in it. 0 turns big moments off." |
| Title `bigEnterEffect` | "Big entrance" |
| Description `bigEnterEffect` | "Plays instead of the entrance for a big moment. Custom keyframes uses the entrance keyframes below." |
| Title `bigEnterDurationMs` | "Big entrance length (ms)" |
| Title `bigEnterEasing` | "Big entrance easing" |
| Title `bigBeatMs` | "Pause before a big moment's ball (ms)" |
| Description `bigBeatMs` | "The incoming banner shows during this pause. If the widget is already on screen, the big ball waits this long and the balls behind it wait too." |
| Title `customEnterKeyframes` | "Entrance keyframes" |
| Description `customEnterKeyframes` | "Used when Entrance or Big entrance is Custom keyframes. A list of 2 to 12 frames from hidden to shown. Length and easing come from the fields above. The preview plays a fade until the keyframes pass the check. docs/customizing.md lists what you can use." |
| Placeholder `customEnterKeyframes` | `[{"opacity": 0, "transform": "scale(0.6)"}, {"opacity": 1, "transform": "scale(1)"}]` |
| Title `customExitKeyframes` | "Exit keyframes" |
| Description `customExitKeyframes` | "Used when Exit is Custom keyframes. A list of 2 to 12 frames from shown to hidden. Length and easing come from the fields above. The preview plays a fade until the keyframes pass the check." |
| Placeholder `customExitKeyframes` | `[{"opacity": 1, "transform": "scale(1)"}, {"opacity": 0, "transform": "scale(0.6)"}]` |
| Title `ghostBalls` | "Ghost balls" |
| Description `ghostBalls` | "Faint balls roll now and then while the widget is on screen with nothing falling. They have no name, sound or result, and never keep the widget up. Off while Reduce motion is on." |
| Title `ghostEveryMs` | "Time between ghost balls (ms)" |
| Description `ghostEveryMs` | "Counted from the last landing, launch or ghost ball." |
| Title `jackpotZoom` | "Zoom toward the slot on a jackpot" |
| Description `jackpotZoom` | "A short zoom into the winning slot and back. Off while Reduce motion is on." |
| Description `reduceMotion` (updated) | "Plain fades only: no shake, zoom, ghost balls or confetti, and custom keyframes are skipped. Results still play out the same." |
| Title `incomingText` | "Incoming banner" |
| Default `incomingText` | "Incoming: {user} gifted {count}" (from CONTEXT) |
| Description `incomingText` | "Shown during a big moment's pause. Leave it empty for no banner." |
| Timeline row labels | "Normal event", "Big moment ({n} or more subs)" |
| Timeline big segments | "Big entrance", "Pause and banner" ("Longer pause" when the banner text is empty), "Ball falls", "Stays", "Exit" |
| Timeline already-shown note | "Already on screen: the big ball waits {s} s with the banner, and balls behind it wait too." ("with the banner" dropped when the banner text is empty) |
| Check: passed, used by the entrance | "Looks good. Press Play entrance to see it." |
| Check: passed, used only by the big entrance | "Looks good. Press Play big entrance to see it." |
| Check: passed, exit keyframes in use | "Looks good. Press Play exit to see it." |
| Check: passed, not used by any effect | "Looks good. Set Entrance or Big entrance to Custom keyframes to use it." (exit field: "Looks good. Set Exit to Custom keyframes to use it.") |
| Empty state heading (field empty, no effect uses it) | No line shown; the placeholder example is the empty state |
| Empty state body (field empty, an effect is set to Custom keyframes) | "Entrance is set to Custom keyframes, so add keyframes here or pick another entrance." Variants: "Big entrance is set to Custom keyframes, so add keyframes here or pick another big entrance." and "Exit is set to Custom keyframes, so add keyframes here or pick another exit." The same text is the save refusal |
| Error state: check could not run | "Couldn't check these keyframes, so the preview plays a fade. Check that Plinkathon is running; it checks again as you type." |
| Validator: bad JSON | "{field} aren't valid JSON (line {line}, column {col}). Check for a missing comma, quote or bracket there." |
| Validator: not a list | "{field} must be a list of frames in square brackets, like the example in the empty field." |
| Validator: frame count | "{field} need 2 to 12 frames. These have {count}." |
| Validator: too large | "{field} are over 4 KB. Use fewer frames or shorter values." |
| Validator: frame not an object | "{field}, frame {n}: each frame must be in curly braces, like {"opacity": 1}." |
| Validator: separate `translate`, `rotate`, `scale` | "{field}, frame {n}: {key} is not supported in OBS 30. Put it inside transform, like transform: {key}({example})." Example values: `scale(1.2)`, `rotate(10deg)`, `translate(0px, 40px)`. CONTEXT's own example: "Entrance keyframes, frame 2: scale is not supported in OBS 30. Put it inside transform, like transform: scale(1.2)." |
| Validator: timing key (`duration`, `delay`, `iterations`, `fill`, `direction`) | "{field}, frame {n}: {key} comes from the length and easing fields, not from keyframes. Remove it." |
| Validator: other unknown key | "{field}, frame {n}: {key} can't be animated here. Use opacity, transform, filter, clipPath, offset or easing." |
| Validator: blocked text (`url(`, `var(`, `attr(`, `image-set`, `@`, `;`, braces, backslash, `/*`) | "{field}, frame {n}: {key} can't contain {token}. Keyframes take plain numbers with px, %, deg, rad or turn." |
| Validator: function not allowed | "{field}, frame {n}: {name}() isn't allowed in {key}. Allowed: {list}." |
| Validator: bad number or unit | "{field}, frame {n}: {value} in {key} needs a number with px, %, deg, rad or turn." |
| Validator: past a cap | "{field}, frame {n}: {name}({value}) is past the limit of {limit}. Use a smaller value." |
| Validator: opacity | "{field}, frame {n}: opacity must be a number from 0 to 1." |
| Validator: offset | "{field}, frame {n}: offset must be a number from 0 to 1, and not smaller than the frame before." |
| Validator: easing | "{field}, frame {n}: easing must be smooth, snappy, bounce, gentle, linear, cubic-bezier(...) or steps(...)." |
| Validator: entrance ends invisible | "Entrance keyframes, last frame: leave out opacity or set it to 1, so the board ends up visible." |
| Validator: exit starts invisible | "Exit keyframes, first frame: leave out opacity or set it to 1, so the exit starts from the visible board." |
| `{field}` values | "Entrance keyframes", "Exit keyframes" (the field titles). `{n}` counts from 1 |
| Save refused | Existing toast: "Not saved. " then `formatErrors` output, which carries the validator message unchanged |
| Server console, bad keyframes found on disk (developer only) | "plinkathon: {field} in settings.json were invalid and were cleared ({message}). Custom keyframes effects play a fade." |
| Overlay console (developer only, never on screen) | "plinkathon: custom keyframes could not play ({reason}), playing a fade" |
| Destructive confirmation | None new. This phase adds no destructive action. Keyframe and big moment edits only change the unsaved draft, which "Discard" restores. "Reset this tab" keeps its existing confirm dialog and now also resets the new Animations and Text fields. Clearing bad keyframes found on disk at startup is automatic, follows the phase 3 disk rule, and is reported on the server console |

## UI considerations

Applicable state considerations resolved: 18 covered, 3 backstop, 0 unresolved. Copy for every state lives in the copywriting table above.

| Category | Element(s) | Status | Resolution / reason |
|----------|------------|--------|---------------------|
| empty | Keyframe text area (form) | covered | Empty and unused shows the placeholder example and no check line; empty with a Custom keyframes effect shows the empty-and-custom copy with the problem dot |
| empty | Incoming banner (static-content) | covered | Empty `incomingText` shows no banner on stream or in "Play big entrance", and the timeline says "Longer pause" |
| empty | Big moments off (form) | covered | `bigEventAt` 0 keeps today's single timeline row; the big fields stay visible and enabled |
| loading | Keyframe check (interactive-control) | covered | A pending check keeps the previous line; stale responses are dropped |
| loading | Preview of unchecked keyframes (media) | covered | The preview plays a fade until a check of that exact text passes |
| error | Keyframe check refused | covered | Validator message on the line, `aria-invalid="true"` on the text area |
| error | Keyframe check could not run | covered | Lilac dot and the check-failed copy; retried on the next keystroke; 401 opens the existing token dialog |
| error | Save or import with bad keyframes | covered | Existing 422 toast with the validator message |
| error | Bad keyframes in `settings.json` at startup | covered | Value cleared, Custom keyframes effects fall back to fade, one server console line; the board still appears |
| error | Custom keyframes fail in the overlay | covered | Guard plays fade and always settles; `console.warn` only |
| populated | Keyframe check passed | covered | Mint dot and the "used by" copy that names the button to press |
| populated | Big moments on | covered | Two timeline rows with labels, segments and the already-shown note |
| partial | Big entrance set to Custom keyframes with entrance keyframes refused | covered | Same check line and save refusal as the entrance; the preview plays fade |
| partial | Ghost balls on with Reduce motion on | covered | No ghosts; both descriptions say so |
| partial | Jackpot zoom on with Reduce motion on | covered | No zoom (`motionOk()`); flash and shake already follow the same rule |
| overflow | Keyframe text over 4 KB | covered | Refused with the too-large copy |
| overflow | Flood of jackpots with zoom on | covered | One zoom per `jackpotGapMs`, through `celebrate` |
| zero-one-many | Incoming banner `{count}` | covered | Copy has no plural forms besides the streamer's own text; the threshold-1 case is provisional question 5 |
| long-text | Incoming banner with a 25-character name and a 4-digit count | backstop | Wraps to at most two lines inside the board; checked by a Playwright screenshot of `/overlay?bg` during "Play big entrance" at the default 560px board and at a 360px board |
| long-text | Keyframe check line with the longest validator message | backstop | Wraps under the text area; checked by a Playwright screenshot of the Animations tab at 1280px and 560px |
| overflow | Jackpot zoom near an edge slot | backstop | The wrapper clips the zoom to the canvas box and banners stay still; checked by a `tests/checkMoments.py` capture of a jackpot in the first and last slot |

## Registry safety

| Registry | Blocks used | Safety gate |
|----------|-------------|-------------|
| none | none | not applicable: no shadcn, no third-party registry, no CDN (CLAUDE.md invariant 7) |

## Provisional, owner to confirm

Choices this spec made that no source answered. Each is cheap to change. Provisional items already in `04-CONTEXT.md` (setting names and defaults, banner text default and element, button names in general, validator rules, the check route) are not repeated.

| # | Question | Options and trade-offs | Chose | Why |
|---|----------|------------------------|-------|-----|
| 1 | Look of the incoming banner | A body font 700 at 24px on a dark pill with a `--peg` ring at the top of the board: readable names, clearly smaller than a jackpot. B Bungee like the jackpot banner: louder, harder to read long names, competes with jackpots. C plain text with a shadow, no pill: lighter, weaker on busy backgrounds | A | Names must read in one glance on stream; the jackpot stays the biggest moment and keeps the accent color |
| 2 | Where the banner sits | A 16px from the board top, centered: never covers the slots or the jackpot banner. B centered on the board: more dramatic, covers pegs and the falling ball. C over the feed: invisible with `?only=board` | A | Keeps the play area clear and works for both browser source layouts |
| 3 | "Play big entrance" placement and state | A in the Animations box and the preview panel, always enabled, sample banner "test_viewer" with the threshold count (10 when off). B Animations box only. C disabled while big moments are off | A | Mirrors "Play entrance", which is in both places; lets a streamer try the look before turning it on; avoids a faint disabled button (phase 3 UI review) |
| 4 | Keyframe check line wording and the 400 ms debounce | A "Looks good" lines that name the button to press, 400 ms. B a plain "Valid" or "Invalid" badge: shorter, says nothing about what to do next. C check only on blur: fewer requests, slower feedback | A | Every state says what happened and what to do (CLAUDE.md); one local request per pause in typing is cheap |
| 5 | Threshold set to 1 with the gift wording | A keep the CONTEXT default text and let `bigEventAt` accept 1: at 1 every sub is a big moment and a single sub reads "gifted 1". B type-neutral default "Incoming: {count} from {user}". C refuse 1 ("use 0 to turn it off, or 2 or more") | A | Smallest change from CONTEXT; the case needs a deliberate odd setting. B or C is one edit in `config.py` if the owner prefers |
| 6 | Timeline row labels | A "Normal event" and "Big moment ({n} or more subs)". B "Under {n} subs" and "{n} subs or more": reads oddly at small thresholds. C no labels, rely on segment names | A | Names the threshold where the streamer sets it, with no awkward grammar at any value |
| 7 | Field order inside the CONTEXT grouping | A keyframe text areas after `staggerMs`, ghost fields after `bucketPulse`, zoom after `jackpotShake`. B keyframe areas at the end of the tab: tidier grid, far from the effect selects that use them | A | Keyframes sit next to the presence fields that read them; toggles sit with their kind |
| 8 | Field title for the threshold | A "Subs for a big moment". B "Big moment at (subs)": terse. C "Big event threshold": jargon | A | Plain words, says the unit |

## Open owner questions

Planned around, not decided here (from `04-CONTEXT.md`):
1. Invariant 1 wording for ghost balls. No UI effect either way: ghosts look the same whether the server or the overlay rolls the path.
2. The new `POST /api/keyframes/check` route (authenticated, not public). If the owner wants no new route, the narrower option is one edit: drop the debounced call. The check line then shows only after "Save changes" (the 422 message is copied under the field as well as in the toast), and the preview plays custom keyframes only after a successful save. The copy rows stay the same except the check-failed row, which goes away.

## Deferred (found while writing this spec)

* `plinkathon/static/dashboard.js` `updateTimeline` (line 734): the timeline ignores Reduce motion, while the server shortens entrances to 300 ms with it on. Kept as is for both rows; a fix belongs with the deferred OS reduced-motion work.

## Checker sign-off

Self-check against the seven dimensions in `gsd-ui-checker`, 2026-12-09:

- [x] Dimension 1 Copywriting: PASS. The primary CTA "Save changes" and the phase action "Play big entrance" are verb plus noun; empty, error and status copy each say what happened and what to do; every validator message names the field, the frame and the fix; no destructive action is added and that is stated
- [x] Dimension 2 Visuals: PASS. A focal point is declared for the Animations tab (the timeline box) and the overlay (entrance, then banner, then ball); ghosts are declared subordinate; there are no icon-only actions
- [x] Dimension 3 Color: PASS. 60/30/10 declared for the dashboard and the overlay; accent reserved for three named dashboard elements and for jackpot moments on the overlay; the shared accent and destructive hex is separated by form; timeline colors are declared as categorical data colors
- [x] Dimension 4 Typography: FLAG. Four sizes (13, 14, 15, 24) and two weights (400, 700), within limits. 13, 14 and 15 are close together; they are the existing dashboard classes and hierarchy comes from weight and color. Not a blocker, same as phase 3
- [x] Dimension 5 Spacing: PASS. New rules use 4, 8 and 16 only; radius, ring and dot sizes are declared as non-spacing values; existing off-scale values are out of scope and not copied
- [x] Dimension 6 Registry Safety: PASS. No registry, no third-party blocks
- [x] Dimension 7 Inventory Provenance: PASS. The widget renderer list carries a complete provenance line (command, count, package and version, date) above its table, and the table is declared non-exhaustive

**Approval:** approved 2026-12-09 (self-check, no BLOCK)

_Researcher: gsd-ui-researcher_
