---
phase: "3"
slug: "slot-effects-and-sound-packs"
status: approved
shadcn_initialized: false
preset: none
created: "2026-12-09"
reviewed_at: "2026-12-09"
---

# Phase 3: UI design contract

Visual and interaction contract for the phase 3 surfaces. It covers three places and adds no new page:

1. The Look tab of the dashboard: six new sound fields beside "Sound effects" and "Sound volume"
2. The slot table on the Board tab: a toggle per row that opens a detail row with the slot's landing sound, confetti and number color
3. The overlay: what plays and what is drawn when a ball lands (no new on-screen text, no new CSS)

Everything here follows the existing dashboard look in `plinkathon/static/dashboard.css`. Nothing is restyled. New CSS rules use only the spacing and type values below.

Sources used, in the order they won: `CLAUDE.md` (UI copy rules, Chromium 103 overlay, no framework, no CDN, schema-driven settings), `03-CONTEXT.md` (locked decisions and its own provisional items), `.planning/ROADMAP.md` phase 3 success criteria, `.planning/REQUIREMENTS.md` (SND-01 to SND-03, SLOT-01 to SLOT-03), existing code (`dashboard.css`, `dashboard.js`, `dashboard.html`, `overlay.js`, `config.py`). Choices no source answered are marked "Provisional, owner to confirm" and collected in the section of that name near the end.

## Design system

| Property | Value |
|----------|-------|
| Tool | none (plain HTML, CSS and JS, no build step: CLAUDE.md) |
| Preset | not applicable |
| Component library | none. The dashboard's own widget renderers in `dashboard.js` (`renderField`, `renderSlotEditor`) and the classes in `dashboard.css` are the design system |
| Icon library | none. Every control is a text button, so there is no icon-only action |
| Font | Body: Atkinson Hyperlegible (local, `fonts.css`), fallback "Segoe UI", system-ui. Display: Bungee (local), fallback "Arial Black". Mono: Consolas, "Cascadia Mono" |

shadcn gate: not applicable. The stack is not React, Next.js or Vite, and CLAUDE.md forbids frameworks and bundlers. There is no component package to enumerate, so there is no component inventory section (Tool: none).

### Reused building blocks (what this phase uses, not an inventory)

| Building block | Where it lives | Used for |
|----------------|----------------|----------|
| `fieldShell` + `.field`, `.hint` | `dashboard.js`, `dashboard.css` | Label, control and description for each new Look field |
| `themeFile` text input + `<datalist>` | `renderField`, `#themeFiles` in `dashboard.html` | Model for the new `soundFile` widget and its `#soundFiles` datalist |
| `rangeFields` + `.rangeRow` | `dashboard.js` line 14, `dashboard.css` | The three new volume sliders (0 to 100, step 1) |
| `.inline` | `dashboard.css` | Input plus "Play sound" button on one line; picker plus text plus "Use slot color" |
| `button.small` | `dashboard.css` | "Show effects", "Hide effects", "Play sound", "Use slot color" |
| `button.small.ghost.dangerText` | slot table "Remove" | Unchanged, stays in the same cell |
| `.extraBox` look (plum inset, 12px radius) | `dashboard.css` | Visual model for the detail row inset |
| Color widget logic (picker + hex text, `#RRGGBB` sync) | `renderField` color branch, slot color cell | "Number color" in the detail row |
| `toast(message, isError)` | `dashboard.js` | Errors from "Play sound" |
| `sound` object, `tuning` | `overlay.js` | File playback beside the synthesized notes, new gap and cap constants |

## Spacing scale

Declared values (all multiples of 4, standard set only):

| Token | Value | Usage in this phase |
|-------|-------|---------------------|
| xs | 4px | Gap between a control and its status line (`margin-top`) |
| sm | 8px | Gap inside `.inline` rows, gap between "Show effects" and "Remove", status dot size, detail cell padding top and sides |
| md | 16px | Detail inset padding, row gap inside the detail grid, detail cell padding bottom |
| lg | 24px | Column gap inside the detail grid (matches `.fieldGrid` column gap) |
| xl | 32px | Not used by new rules |
| 2xl | 48px | Not used by new rules |
| 3xl | 64px | Not used by new rules |

Layout widths (not spacing): detail grid columns `repeat(auto-fill, minmax(240px, 1fr))`, status dot 8px by 8px.

Exceptions: none added by this phase. Existing rules in `dashboard.css` already use some off-scale values (for example 6px, 10px, 12px, 14px, 18px, 22px). They are out of scope and stay as they are; this phase does not copy them into new rules.

## Typography

Sizes used by the new elements. Every one maps to an existing class, so the new UI matches what is already on the page.

| Role | Size | Weight | Line height | Existing class |
|------|------|--------|-------------|----------------|
| Small label (small buttons, sound status line) | 13px | 700 for buttons, 400 for status | 1 for buttons, 1.4 for status | `button.small`, `.durationReadout` |
| Hint (field descriptions, detail row hint) | 14px | 400 | 1.5 | `.hint` |
| Field (labels, text inputs, selects, number inputs) | 15px | 700 for labels, 400 for inputs | 1.5 for labels, 1.4 for inputs | `.field > label`, `input, select` |
| Display (overlay floater, unchanged) | up to 34px (`min(34, slotW * 0.55)`) | 400 (Bungee has one weight) | canvas baseline | `overlay.js` floater draw |

Weights: exactly two, 400 and 700. Body line height 1.5 (page default `font: 16px/1.5`). Hierarchy inside the dense settings form comes from weight and color (700 cream labels over 400 muted hints), not from size. Slot labels keep the display font in their input as today.

## Color

| Role | Value | Usage |
|------|-------|-------|
| Dominant (60%) | `#1E1433` (`--plum`) | Page background, every input and select, the detail row inset |
| Secondary (30%) | `#2A1E47` (`--panel`), `#35295A` (`--raised`) | Settings panel, small buttons, the slot table rows |
| Accent (10%) | `#FF5D8F` (`--candy`) | Reserved list below |
| Destructive | `#FF5D8F` (`--candy`) | Destructive and error only: "Remove" text, error toast, `aria-invalid` border, problem status dot |

Accent reserved for, and only for:
1. The "Save changes" button (`button.primary`), the one filled accent element on screen
2. The selected settings tab underline
3. The filled track of the three new volume sliders (`accent-color` on `input[type="range"]`, existing rule)

Accent and destructive share one hex in the existing palette. They stay apart by form: the accent is a fill (primary button) or a thin track, destructive is text-only or a 1px border or an 8px dot next to words. No new element in this phase uses a candy fill.

Semantic colors (not accent, existing meaning kept):
* `#F2C14E` (`--brass`): focus ring, unsaved-tab dot, save bar border. Not used for anything new
* `#3DDC97` (`--mint`): "ok" status dot. New use: the dot beside "Found in data/sounds"
* `#9B8AC4` (`--lilac`): neutral status dot. New use: the dot beside "Built-in sound" and "Not found in data/sounds"
* `#C2B6DC` (`--muted`): status line text and hints

Color is never the only signal: every status dot sits next to words that say the same thing.

Overlay: no new colors. The floater fills with the slot's `floaterColor` when set, otherwise the slot color (today's behaviour), and keeps its 6px `--shadow` stroke so any picked color stays readable on the board. Confetti colors stay as today (slot color, accent, peg, ball).

## Screens and elements

### Look tab: sound fields

Focal point: the file name input of each sound field. Visual order on the tab is unchanged (the schema order decides it); the new fields come straight after "Sound volume".

Field order in `LookSettings` (Provisional, owner to confirm, question 4): `tickSound`, `tickVolume`, `landSound`, `landVolume`, `jackpotSound`, `jackpotVolume`. In the auto-fill grid (280px minimum columns) each file field sits next to its own volume.

Each sound file field (`soundFile` widget hint):
* Label from the Field title, then one `.inline` row: the text input (`list="soundFiles"`, `autocomplete="off"`, `spellcheck="false"`) and a `button.small` "Play sound"
* Under the row, a status line: 8px dot plus 13px muted text, `aria-live="polite"`, 4px above it. Copy per state is in the copywriting table
* Under the status line, the Field description as a `.hint`
* The status updates as the streamer types (match against the listing, case-insensitive on the extension) and after every listing refresh
* A name that breaks the file name rule gets `aria-invalid="true"` (candy border) while typing, and the save is refused by the server with the validator message

Each volume field: the existing range plus number `.rangeRow` (0 to 100, step 1, default 100), added to `rangeFields` like `overlay.soundVolume`.

"Play sound":
* Disabled while the input is empty (the built-in sounds live in the overlay, not the dashboard). Its `title` then reads "Pick a file to play it"
* Plays the file in the dashboard tab through `GET /sounds/{name}` at `soundVolume * thisVolume / 10000` using the unsaved draft values, so it matches what the preview will do after save
* Plays even when "Sound effects" is off, because it is an audition
* A second click while playing stops the clip and starts it again
* While fetching and decoding (usually under 200 ms) the button stays enabled and nothing changes on screen. On failure: an error toast (copy below) and the status line updates
* Accessible name: `aria-label="Play tick sound"`, "Play landing sound", "Play jackpot sound"

Listing (`GET /api/sounds`, behind `requireAuth`): fetched with the other startup calls in `init()`, and again when any sound input gets focus, at most once every 2 seconds. A streamer who copies files into `data/sounds` sees them by clicking back into the field, with no page reload (Provisional, owner to confirm, question 3). The datalist holds every `ok` file. Files with another status are left out of the datalist but still explain themselves on the status line if typed.

### Board tab: slot table detail row

Focal point: the main slot row stays the anchor. The detail row is visually subordinate: plum inset, no table borders, lighter text.

Main row: columns stay "Label, Mode, Value, Weight, Chance, Color" and the last cell. The last cell becomes a flex row (8px gap) with "Show effects" before the existing "Remove".

Toggle:
* `button.small.ghost`, text "Show effects" when closed, "Hide effects" when open (Provisional, owner to confirm, question 1)
* `aria-expanded="false"` or `"true"`, `aria-controls="slotDetail-{i}"`, accessible name `aria-label="Show effects for slot {n}"` or "Hide effects for slot {n}"
* Several rows may be open at once. Open state is kept by index across `redraw()`. "Add slot" and "Mirror left half" keep it; "Remove" and "Load a preset" close every detail row

Detail row (`<tr class="slotDetail" id="slotDetail-{i}">` with one `<td colspan="7">`):
* Cell padding 8px top and sides, 16px bottom
* Inside, an inset box: background `--plum`, 12px radius, 16px padding, grid `repeat(auto-fill, minmax(240px, 1fr))`, 16px row gap, 24px column gap
* Three `.field` blocks in this order:
  1. "Landing sound": the same `soundFile` input (`id="slot-{i}-landSound"`, datalist `soundFiles`), "Play sound" (`aria-label="Play slot {n} landing sound"`, plays at `soundVolume * landVolume / 10000`), and the status line
  2. "Confetti": a select with "Auto (jackpots only)" (`auto`), "Always" (`on`), "Never" (`off`)
  3. "Number color": `.inline` row with color picker, hex text input (placeholder "Slot color") and `button.small` "Use slot color". When the value is empty the picker shows the slot's own color and the text input is empty. Picking or typing sets the value. "Use slot color" clears it and is disabled while it is already empty
* Under the grid, spanning all columns, one `.hint` (copy below)
* Every edit calls `markDirty()` like the other slot cells, so the save bar appears and "Discard" undoes it

Narrow screens: the table already sits in an `overflow-x: auto` wrapper, so the detail row scrolls with it. At 17 slots with every row open the page grows taller, nothing overlaps.

### Overlay: landing

No new elements, no new text on screen, no change to `overlay.css`. Rules for the planner and executor:
* Effects are read from `state.config.board.slots[drop.slotIndex]` at landing time. If that slot no longer exists (the board shrank while balls waited), the defaults apply: slot color, `auto`, global sounds
* Floater color: `slot.floaterColor || drop.color`
* Landing sound: the slot's `landSound` if set, at `landVolume`; else for a jackpot the global jackpot sound at `jackpotVolume`; else the global landing sound at `landVolume`. Each falls back to the synthesized note at the same volume when the file is empty, missing, still loading, undecodable or longer than 15 seconds
* Confetti: `on` throws on every landing in the slot, `off` never, `auto` keeps today's rule (jackpot and the global toggle on). "Reduce motion" turns all confetti off. Amount is the global "Confetti pieces"
* Floods: land and jackpot sounds go through a minimum gap each, file voices have a cap, and confetti pieces on screen have a cap, all as new `tuning` entries. Instant results replay through the same gates
* Failures go to `console.warn` only, never to the page
* Chromium 103: only Web Audio, `fetch` and `decodeAudioData` (promise form), all available in 103. No CSS changes, so the CSS limits in CLAUDE.md are not touched

## Copywriting contract

All copy is sentence case, plain verbs, no all-caps, no exclamation marks, no em dashes (CLAUDE.md).

| Element | Copy |
|---------|------|
| Primary CTA | "Save changes" (existing save bar button, unchanged). Sound and slot effect edits reach open overlays when saved |
| Phase action | "Play sound" (per sound field and per slot landing sound) |
| Slot toggle | "Show effects" / "Hide effects" |
| Clear number color | "Use slot color" |
| Field title `tickSound` | "Peg tick sound" |
| Field title `tickVolume` | "Peg tick volume" |
| Field title `landSound` | "Landing sound" |
| Field title `landVolume` | "Landing volume" |
| Field title `jackpotSound` | "Jackpot sound" |
| Field title `jackpotVolume` | "Jackpot volume" |
| Description `tickSound` | "A .wav or .ogg file from data/sounds. Leave it empty for the built-in tick." |
| Description `landSound` | "A .wav or .ogg file from data/sounds. Leave it empty for the built-in chime. A slot's own landing sound wins over this one." |
| Description `jackpotSound` | "A .wav or .ogg file from data/sounds. Leave it empty for the built-in fanfare. Slots with their own landing sound play that instead." |
| Description, each volume | "Share of Sound volume. It sets the built-in sound too." |
| Description `animation.confetti` (added) | "Slots set to Always or Never in the slot table override this." |
| Detail row labels | "Landing sound", "Confetti", "Number color" |
| Confetti options | "Auto (jackpots only)", "Always", "Never" |
| Number color placeholder | "Slot color" |
| Detail row hint | "These apply when a ball lands in this slot, including balls already waiting. A landing sound set here also replaces the jackpot sound for this slot. Reduce motion turns all confetti off." |
| "Play sound" disabled title | "Pick a file to play it" |
| Status: global field empty, files exist | "Built-in sound" |
| Status: slot field empty | "Uses the landing sound from the Look tab" |
| Empty state heading (data/sounds has no files, field empty) | "Built-in sound" |
| Empty state body (same case, status line continues) | "No files in data/sounds yet. Copy .wav or .ogg files there, then click this field again to see them." |
| Status: file found and usable | "Found in data/sounds" |
| Status: name not in the folder | "Not found in data/sounds, the built-in sound plays" (locked in CONTEXT) |
| Status: file over 2 MB | "Over 2 MB, so the built-in sound plays. Use a shorter clip or a smaller file." |
| Status: not WAV or Ogg inside | "Not a WAV or Ogg file, so the built-in sound plays. Export it again as .wav or .ogg." |
| Status: listed file has a name the app refuses | "Windows or Plinkathon can't use this file name, so the built-in sound plays. Rename the file, for example to tick.wav." |
| Status: typed name breaks the rule | "Use a plain file name ending in .wav or .ogg, like tick.wav" |
| Status: more than 60 files | "Only the first 60 files in data/sounds are listed. Remove some to see the rest." (shown on every sound field's status line while the listing is cut off, after the per-file status) |
| Error state: listing request failed | "Couldn't list data/sounds, so file checks are paused. Click the field again to retry." |
| Error toast: Play failed to fetch | "Couldn't play {name}. Check that it is still in data/sounds and Plinkathon is running, then try again." |
| Error toast: Play failed to decode | "Couldn't play {name}. It isn't a readable WAV or Ogg file. Export it again, or pick another file." |
| Error toast: clip too long | "{name} is longer than 15 seconds, so the board plays the built-in sound. Trim it and try again." |
| Save refused, validator (generic) | "use a plain file name ending in .wav or .ogg, like tick.wav" (lowercase start, same style as the existing theme file message, shown through `formatErrors` after "Not saved.") |
| Save refused, validator (reserved name such as NUL.wav) | "Windows reserves that name, so rename the file, like tick.wav" |
| Save refused, validator (over 64 characters) | "keep the file name to 64 characters or fewer" |
| Number color refused on save | Existing color validator message, unchanged |
| Overlay console (developer only, never on screen) | "plinkathon: sound {name} could not be loaded ({reason}), playing the built-in sound" |
| Destructive confirmation | None new. This phase adds no destructive action. "Use slot color" and every detail row edit only change the unsaved draft, which "Discard" restores. "Load a preset" now also resets per-slot effects; it stays unconfirmed like today because it changes only the draft. The confirm dialog is not used by this phase |

## UI considerations

Applicable state considerations resolved: 15 covered, 2 backstop, 0 unresolved. Copy for every state lives in the copywriting table above.

| Category | Element(s) | Status | Resolution / reason |
|----------|------------|--------|---------------------|
| empty | Sound file field (form) | covered | An empty field shows "Built-in sound" (global) or "Uses the landing sound from the Look tab" (slot), and "Play sound" is disabled |
| empty | Sound listing (list-collection) | covered | An empty `data/sounds` shows the empty state body on each empty field's status line |
| loading | Sound listing | covered | Until the first listing returns, status lines stay blank and the datalist is empty; no spinner, the request is local and short |
| loading | Play sound (interactive-control) | covered | Fetch and decode happen with no visual change; a slow load just starts later |
| loading | Overlay file playback (media) | covered | A buffer not ready yet plays the synthesized sound for that landing |
| error | Sound listing | covered | Failed listing shows the listing error copy and keeps the typed values |
| error | Play sound | covered | Fetch, decode and too-long failures raise the error toasts and update the status line |
| error | Overlay file playback | covered | Any failure plays the synthesized sound and writes `console.warn` only |
| error | Sound file field on save | covered | Refused names come back as a 422 shown by the existing "Not saved." toast with the validator copy |
| populated | Sound listing | covered | Every `ok` file appears in the datalist, sorted by name |
| partial | Sound listing | covered | Files marked `tooBig`, `notAudio` or `badName` are left out of the datalist and explained on the status line when typed |
| partial | Slot detail row (form) | covered | Each of the three effects is independent; an empty one keeps today's behaviour |
| overflow | Sound listing | covered | Over 60 files: the first 60 by name are listed and the more-than-60 status shows |
| overflow | Slot table with detail rows | covered | The existing horizontal scroll wrapper holds the table; open rows add height only |
| zero-one-many | Sound listing | covered | Zero shows the empty state, one or many fill the datalist; the copy has no counts, so no singular or plural forms |
| long-text | Sound file input and status line | backstop | A 64-character name scrolls inside the input, the status line wraps; checked by a Playwright screenshot of the Look tab and the detail row at 1280px and 560px widths |
| long-text | Overlay floater with picked color | backstop | The 6px shadow stroke keeps any color readable; checked by a screenshot of `/overlay?bg` with a pale and a dark `floaterColor` |

## Registry safety

| Registry | Blocks used | Safety gate |
|----------|-------------|-------------|
| none | none | not applicable: no shadcn, no third-party registry, no CDN (CLAUDE.md invariant 7, decision 9) |

## Provisional, owner to confirm

Choices this spec made that no source answered. Each is cheap to change in the morning. The provisional items already listed in `03-CONTEXT.md` (per-sound volume multiplies master, the Play button, slot sound against jackpot sound, confetti rules, slot table UI shape) are not repeated.

| # | Question | Options and trade-offs | Chose | Why |
|---|----------|------------------------|-------|-----|
| 1 | Label of the slot row toggle | A "Show effects" / "Hide effects": says what opens, a little wider. B "More" (CONTEXT wording): narrow, vague at 17 rows. C a chevron: narrowest, icon-only needs an aria label and adds an icon style the dashboard has none of | A | Verb plus noun, matches the existing "Show" / "Hide" on secret fields, no icons in the dashboard |
| 2 | How file status is shown | A text status line with a dot: plain, readable, no new style. B the existing `.badge` chip: adds a 12px size. C no status, rely on save errors: streamers would not learn a file is too big until the stream | A | Uses the existing 13px readout size and dots, keeps the type scale small |
| 3 | When the file list refreshes | A on page load and on field focus, throttled to 2 s: new files show up with no reload. B a "Refresh list" button: explicit, one more control. C page load only: needs a reload | A | Least effort for the streamer, one cheap local GET |
| 4 | Order of the six fields | A file then its volume, in pairs: each pair sits side by side. B three files then three volumes: groups like kinds, but a volume ends up far from its file | A | The grid reads as "this sound, this loud" |
| 5 | "Play sound" when the field is empty | A disabled: honest, no code duplication. B play the built-in sound: needs the synth copied into the dashboard. C play through the preview iframe: needs a new preview message | A | Smallest change; the preview and "Try it" already demo the built-in sounds |
| 6 | Volume of a slot's own landing sound | A the landing volume: one slider per kind of moment. B the jackpot volume on jackpot slots: louder jackpots, but a slot sound changes loudness by outcome. C a new per-slot volume: one more field per slot | A | Keeps the slot table small; the file itself can be louder |
| 7 | Note on the global confetti toggle | A add the description "Slots set to Always or Never in the slot table override this.": explains the override where it bites. B no note: shorter form, surprising behaviour | A | A setting that is overridden elsewhere should say so |

## Open owner questions

Planned around, not decided here (from `03-CONTEXT.md`):
1. The new token-free route `/sounds/{name}` (a new public endpoint). The UI above assumes it exists. If the owner narrows it to referenced names only, "Play sound" for an unsaved name fails until saved, and its error toast copy then needs one more case: "Save first, then play it."
2. Bundled default sounds. The UI assumes none ship, so the empty state copy points to `data/sounds`.

## Checker sign-off

Self-check against the seven dimensions in `gsd-ui-checker`, 2026-12-09:

- [x] Dimension 1 Copywriting: PASS. Every action is verb plus noun ("Save changes", "Play sound", "Show effects", "Use slot color"); empty, error and status copy each say what happened and what to do; no destructive action is added and that is stated
- [x] Dimension 2 Visuals: PASS. A focal point is declared for each surface, the detail row is declared subordinate, there are no icon-only actions
- [x] Dimension 3 Color: PASS. 60/30/10 declared, accent reserved for three named elements, the shared accent and destructive hex is justified by form, semantic colors are listed apart
- [x] Dimension 4 Typography: FLAG. Four sizes (13, 14, 15, 34) and two weights, within limits. 13, 14 and 15 are close together; they are the existing dashboard classes, and hierarchy is carried by weight and color. Not a blocker
- [x] Dimension 5 Spacing: PASS. New rules use 4, 8, 16 and 24 only; existing off-scale values are out of scope and not copied
- [x] Dimension 6 Registry Safety: PASS. No registry, no third-party blocks
- [x] Dimension 7 Inventory Provenance: PASS. Tool is none, so there is no component inventory; the reused building blocks table names what this phase uses and is not an allowlist

**Approval:** approved 2026-12-09 (self-check, no BLOCK)
