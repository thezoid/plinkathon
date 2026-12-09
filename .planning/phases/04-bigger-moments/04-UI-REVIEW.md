# Phase 4 UI review

**Audited:** 2026-12-09
**Baseline:** 04-UI-SPEC.md (approved)
**Screenshots:** captured with Playwright against a scratch server: dashboard Animations tab (full page, bigEventAt 10, refused entrance keyframes) and Text tab at 1280 and 560 px, and `/overlay?demo&bg` at 1280 px. Stored outside the repo. Not captured: the incoming banner mid-animation, ghost balls, the jackpot zoom and a custom keyframe entrance on the overlay (these need a moment to be in flight; `tests/checkMoments.py`, `checkGhosts.py` and `checkZoom.py` cover them, so those findings are code-derived).
**Interaction captures:** off (not enabled for this run). The check line state shown is from a scripted fill, not a driver capture.

## Pillar scores

| Pillar | Score | Key finding |
|--------|-------|-------------|
| 1. Copywriting | 3/4 | Spec copy matches, except the ghost balls description gained an extra sentence |
| 2. Visuals | 3/4 | Timeline box stays the focal point; 560 px segment labels clip in the narrow bars |
| 3. Color | 4/4 | No new accent fills; check dot and aria-invalid border follow the contract; overlay banner uses theme variables |
| 4. Typography | 4/4 | New rules use only the declared 13, 14, 15 and 24 px sizes and weights 400 and 700 |
| 5. Spacing | 3/4 | New rules use 4, 8 and 16; the banner padding is a border-width workaround, not a spacing deviation |
| 6. Experience Design | 3/4 | Check line, stale-response drop, preview gate and guards present; unsaved bar covers fields at 560 px (inherited) |

**Overall: 20/24**

## Top fixes (all WARNING, nothing fixed in this review)

1. WARNING, Copywriting: `plinkathon/config.py` ghostBalls description is longer than the contract row. It adds "With auto-hide on, they need Stay on screen after the last landing to be longer than the time between ghost balls plus one fall." The sentence is useful but is not in the approved copy and makes the field about 7 lines tall at 1280 px, taller than every sibling and pushing its row out of line. Either move it into the spec or shorten it.
2. WARNING, Visuals: at 560 px the timeline segment labels clip inside short segments. "Entrance" in the normal row fills its segment edge to edge, and "Big entrance" and "Pause and banner" in the big row are squeezed against their segment edges. The bar is `aria-hidden` and the legend repeats the data, so no information is lost, but it reads as a defect. Hide the label in a segment narrower than its text, or shorten the labels below a breakpoint.
3. WARNING, Experience Design: the fixed unsaved-changes bar sits over the Exit keyframes text area and its check line at 560 px (and at 1280 px in a full-page capture). This is the existing phase 3 save bar and is likely a full-page screenshot artifact at 1280, but at 560 px it is wide enough to hide a field the streamer is editing. Add bottom padding to the settings panel while the bar is shown.
4. WARNING, Visuals, unverified: incoming banner long name (25 characters, 4 digit count) at the 360 px board is a spec backstop that was not captured here. Run the capture from the spec before shipping.

## Detailed findings

### Pillar 1: Copywriting (3/4)
Verified in the screenshots: "Play big entrance" in the Animations box and the preview panel, "Subs for a big moment", "Big entrance", "Pause before a big moment's ball (ms)", "Zoom toward the slot on a jackpot", the timeline labels "Normal event" and "Big moment (10 or more subs)", the already-shown note, and the refused-keyframe message ("Entrance keyframes, frame 1: matrix() isn't allowed in transform. Allowed: ..."). All match the contract and carry no em dashes (a grep of the static files and `config.py` finds none). The one deviation is the ghostBalls description above.

### Pillar 2: Visuals (3/4)
The Animations box is first, with two labelled rows and three buttons in a row; the big row reads clearly with mint, lilac, blue, yellow and pink segments. The new text areas sit after the presence fields as ordered. Buttons are text-only, so no icon-label gap. `/overlay?demo&bg` renders normally (board, tag, ball, pegs, slots) with no regression. The 560 px label clipping is the defect.

### Pillar 3: Color (4/4)
`.incoming` uses `--nameTagBackground`, `--peg` and `--text`; no hardcoded hex was added to the new overlay rule and no `color-mix()` or nesting. The only candy on the Animations tab is the Save button, the tab dot and the refused text area and its dot, as specified. The Chromium 103 constraints hold in `overlay.css`.

### Pillar 4: Typography (4/4)
Banner: `700 24px / 1.2 var(--bodyFont)`. Check line: 13px via the shared `.soundStatus, .keyframeStatus` selector (`dashboard.css:162`). Row label: 13px (`dashboard.css:232`). No new sizes or weights.

### Pillar 5: Spacing (3/4)
New rules use 4px (status gap), 8px (dot gap), 16px (row gap at `dashboard.css:233`, banner top and margin). The banner padding is expressed as `border-width: 8px 16px` with a comment explaining the line clamp reason; the values match the contract. Score held at 3 because the ghost description's extra height (finding 1) breaks the grid rhythm in its row.

### Pillar 6: Experience Design (3/4)
Present and visible in the capture: the check line with the problem dot and `aria-invalid` border on refusal, the used-by copy, the second timeline row driven by the threshold, "Play big entrance" always enabled, and the two row labels disappearing at threshold 0 (per tests). Big fields stay enabled when features are off. Overlay guards (try, fade fallback, `settle`) and reduced-motion handling are covered by the existing check scripts and were not re-driven here. No page errors at 1280 or 560 px. Docked at 3 for the save bar overlap at 560 px.

## Registry safety
Not applicable: no shadcn, no registries.

## Files audited
`plinkathon/static/dashboard.css`, `overlay.css`, `dashboard.html`, `keyframefield.js`, `timeline.js`, `plinkathon/config.py` (descriptions), plus screenshots of the running dashboard and overlay.

_Reviewer: gsd-ui-auditor_
