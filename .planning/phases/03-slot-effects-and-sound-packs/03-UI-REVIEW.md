# Phase 3 UI Review

**Audited:** 2026-12-09
**Baseline:** 03-UI-SPEC.md (approved)
**Screenshots:** captured with Playwright against a scratch data folder on port 8791: dashboard Look tab and Board tab (slot effects rows open) at 1280px and 560px, and `/overlay?demo&bg` at 1280x720. Files are in the scratchpad, not in the repo. Landing-time overlay behavior (slot sound, confetti, floater color) was not driven; those are code and test derived.
**Interaction captures:** off (workflow.ui_interaction_capture not enabled). Typed-state checks (tick.ogg found, nope.wav not found, `../x` invalid) were done with Playwright fills.

## Pillar Scores

| Pillar | Score | Key Finding |
|--------|-------|-------------|
| 1. Copywriting | 3/4 | Matches the contract; two small deviations in the not-audio and long-name strings |
| 2. Visuals | 3/4 | Detail row is clearly subordinate; disabled controls are very faint |
| 3. Color | 4/4 | No new accent use; dots follow ok, neutral, problem |
| 4. Typography | 3/4 | Reuses existing sizes; status text sits at 13px as declared |
| 5. Spacing | 3/4 | New rules use 4, 8, 16, 24 only; `.soundStatus` dot has a 4px offset, fine |
| 6. Experience Design | 2/4 | At 560px the detail row is clipped inside the scroll wrapper; the landing field is hard to reach |

**Overall: 18/24**

## Top 3 Priority Fixes

1. **Detail row hides its fields at 560px** (WARNING) - On a narrow window the open row's Landing sound input and Play button are cut off at the left edge of the wrapper, and only Confetti shows without horizontal scrolling. The fix is to give `.slotDetail td` a width limited to the wrapper (for example `position: sticky; left: 0` on the inner box with `max-width: calc(100vw - 64px)`), or stack the detail box in one column below 600px.
2. **Disabled Play sound and Use slot color are barely readable** (WARNING) - Both sit at roughly 35 percent opacity on plum, so a streamer cannot read that the button exists or why it is off. The `title` explains it, but only on hover. Raise the disabled opacity for `.soundControl button:disabled` and `.slotDetailBox button:disabled` to about 0.6, or keep full text color with a muted border.
3. **Not-audio status copy drifts from the spec** (WARNING, minor) - `soundfield.js` says "Not a WAV or Ogg Vorbis or Opus file" where the contract says "Not a WAV or Ogg file". The long-name copy also starts uppercase ("Keep the file name...") where the contract lists the status variant. Align the strings, or update the spec if Opus is now supported on purpose.

## Detailed Findings

### Pillar 1: Copywriting (3/4)
* Match the contract: "Play sound", "Show effects" / "Hide effects", "Use slot color", "Slot color" placeholder, "Auto (jackpots only)" / "Always" / "Never" (via schema `enumLabels`), the detail hint, "Pick a file to play it", "Built-in sound", "Uses the landing sound from the Look tab", "Not found in data/sounds, the built-in sound plays", "Use a plain file name ending in .wav or .ogg, like tick.wav" (all seen on screen).
* Deviation: `soundfield.js:26` "Not a WAV or Ogg Vorbis or Opus file" differs from the spec string.
* Deviation: `soundfield.js` `soundCopy.long` is sentence case with a capital K, correct for a status line, but the spec text lists the lowercase validator form only for save errors; acceptable.
* Added beyond the spec: `tooLong` status ("Longer than N seconds ...") and the emptyFolder append. Both follow the copy rules and are reasonable.
* No em dashes in the audited static files, no exclamation marks, no all-caps labels.
* Generic labels: none found.

### Pillar 2: Visuals (3/4)
* Focal points hold: on the Look tab the file input leads each field; on the Board tab the main row stays the anchor and the plum inset is subordinate (screenshot confirms no borders, lighter text).
* The "Show effects" ghost button sits in the last cell before the red "Remove"; "Hide effects" shows the brass focus ring when open. Clear.
* No icon-only controls; all new buttons carry text plus an `aria-label`.
* Weakness: disabled "Play sound" and "Use slot color" are very faint (see fix 2).
* Weakness: the floating save bar covers table rows on the Board tab at 1280px (existing behavior, but this phase makes the page much taller, so it overlaps content more often).
* Overlay: the demo board renders unchanged. Floater color and confetti per slot were not visually verified.

### Pillar 3: Color (4/4)
* No candy fill added. Status dots: mint for found, lilac for neutral and not found, candy only for problems (seen: `nope.wav` lilac, `../x` candy plus words).
* Volume sliders show the candy track through the existing rule.
* Detail inset uses `--plum`, as declared. No hardcoded hex in the new CSS rules.
* Not-found uses a neutral dot and the contract says lilac; matches.

### Pillar 4: Typography (3/4)
* New rules add no font sizes: status line 13px / 1.4, hints and labels inherit existing classes. Two weights only.
* The 13, 14, 15 closeness flagged in the spec is visible in the dense Look grid; hierarchy still reads through weight and color.

### Pillar 5: Spacing (3/4)
* `.slotDetail td` 8px 8px 16px, `.slotDetailBox` 16px padding, grid gap 16px 24px, 12px radius, minmax 240px: all as declared.
* `.soundStatus` uses 8px gap and 4px margin-top as declared. `margin-top: 4px` on the dot is an extra but on scale.
* No arbitrary bracket values found. The Look grid shows uneven row heights where a field has a three-line hint next to a short one; that is the existing auto-fill grid, not a regression.

### Pillar 6: Experience Design (2/4)
* Covered and seen working: empty status ("Uses the landing sound from the Look tab"), found, not found, invalid border on `../x` with the rule message, Play disabled when empty, "Unsaved changes" bar appears on edit, several rows open at once, `aria-expanded` and `aria-controls` present.
* BLOCKER-free, but WARNING: at 560px the detail row is clipped (fix 1). The spec said the detail row scrolls with the table; in practice the user must scroll sideways and the inset reads as broken.
* Not verified: toast on failed play, throttled listing refresh, open state kept across redraw, overlay landing effects, flood gates. These rely on `tests/checkSlotTable.py`, `checkSounds*.py` and `checkSlotEffects.py` and were not re-run here.
* No destructive action added, matching the spec.

## Files Audited
* `plinkathon/static/soundfield.js`
* `plinkathon/static/slotdetail.js`
* `plinkathon/static/dashboard.css` (new rules)
* `plinkathon/static/dashboard.html`, `dashboard.js`, `overlay.js` (surface check)
* Live screenshots of `/dashboard` (Look, Board) and `/overlay?demo&bg`

_Reviewer: gsd-ui-auditor_
