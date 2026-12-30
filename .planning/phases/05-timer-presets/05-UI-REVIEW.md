# Phase 5 - UI Review

**Audited:** 2026-12-09
**Baseline:** 05-UI-SPEC.md (approved)
**Screenshots:** captured with Playwright against a scratch-data server on a free port (stopped by exact PID): Send results tab at 1280 and 560 px, the preset notes and toast (checkPresets.py), the resend dialog and skipped badges (checkResend.py), and /overlay?demo&bg. Files are in the session scratchpad, not the repo. Both browser check scripts pass.
**Interaction captures:** off (not enabled; interaction states come from the existing check scripts and code reading)

## Pillar Scores

| Pillar | Score | Key Finding |
|--------|-------|-------------|
| 1. Copywriting | 3/4 | Matches the contract; Mix It Up id hint is a bare URL in prose, retries hint is long |
| 2. Visuals | 3/4 | Hierarchy as specified; cards are tall and the 7 s toast covers fields |
| 3. Color | 4/4 | No new accent use; skipped badge is neutral lilac |
| 4. Typography | 3/4 | No new font size; existing 13/15px chrome and Bungee card titles stay as declared |
| 5. Spacing | 3/4 | New rules use 4 and 8 only; the grid leaves uneven gaps on cards |
| 6. Experience Design | 3/4 | Resend dialog and skip flow work; resend warning is narrower than the contract |

**Overall: 19/24**

No BLOCKER found. The overlay is unchanged by this phase and renders as before.

## Top 3 Priority Fixes (all WARNING, none applied: this audit does not fix)

1. **Resend warning skips refused connections and 4xx answers** - the spec and CONTEXT say the warning shows per target for every reason, but `plinkathon/static/resend.js` (`resendTargets`) leaves out records with `mayHaveApplied === false`. The saved record is also trusted from the server. Either record the deviation in the spec as an accepted decision, or restore the contract.
2. **Add-output toast is not dismissible and covers form fields for 7 s** - `toast()` in `dashboard.js` is a fixed box; in the 1280 capture it sits over the Subathon Manager card's Timeout field, right where the streamer looks next. Shorten to about 5 s, or place it clear of the card area.
3. **Output cards read as long, gappy forms** - each timer card is about 700 px tall at 1280 (Method alone on a row, an empty cell beside Timeout on the Subathon card). The two new switches add a row each. Group `skipZero` and `resendSafe` in a shared row, or accept the density and record it.

Smaller items: the Mix It Up id hint prints `http://localhost:8911/api/v2/commands` as plain text, which cannot be clicked or selected cleanly; the `retries` description runs four lines at 560 px and could lose its second sentence; the `skipZero` description mentions Subathon Manager on a Stagetimer card.

## Detailed Findings

### Pillar 1: Copywriting (3/4)
* Option labels, check sentences, help lines, docs link, empty-list line, switch titles and descriptions, skipped badge, dialog title and text, and the "Don't resend" and "Resend result" labels all match the contract (`presets.js`, `resend.js`, `dashboard.html:129`). Test run confirms each.
* Dates show as stored ("2026-12-09"), no parsing.
* WARNING: the Mix It Up line uses the "place" extension the spec allowed, but as an unlinked URL.
* WARNING: `retries` hint is long (four lines at 560 px).
* No em dashes, no exclamation marks, sentence case throughout.

### Pillar 2: Visuals (3/4)
* Visual order is cards, add row, note, as specified; the select keeps its value after adding. The note wraps at 75ch at 1280 and fits 560 px with no horizontal scroll.
* The resend dialog opens with focus on "Don't resend"; long 40-character names and 160-character errors wrap inside the dialog at 560 px (title takes five lines in Bungee, still readable).
* The skipped badge reads "Zero timer skipped" with a lilac dot, distinct from the pink failed badge.
* WARNING: toast overlap and card height, as above. Text buttons only, so no icon-only label problem.

### Pillar 3: Color (4/4)
* The phase diff adds no accent rule. The accent stays on "Add output", "Save changes" and "Resend result". The note, switches and skipped badge use muted, lilac, mint and sky as declared. No hardcoded colors added.

### Pillar 4: Typography (3/4)
* No new font-size rule in the phase CSS diff. Weights stay at 400 and 700.
* Existing 13px and 15px chrome carries the new words as the spec accepted; card titles in Bungee uppercase are the existing style.
* Sizes in use across the page exceed four, but this is inherited, not new.

### Pillar 5: Spacing (3/4)
* `.presetNote` is `gap: 4px; margin-top: 8px; max-width: 75ch`, as declared. `#confirmText` and `#confirmTitle` add wrapping only.
* The phase CSS also adds `padding: 0 8px`, 16px and 34px line-height values on the timeline (phase 4 carry-over, on scale except the 34px height).
* WARNING: grid leaves empty cells on the cards (see fix 3).

### Pillar 6: Experience Design (3/4)
* Covered and checked by scripts: empty list, placeholder URL errors in the failed look, timeout not-retried text, resend dialog for one, two and many targets, Escape and backdrop sending nothing, unsaved Safe to resend following saved settings, skipped never counting as failed, skipped Send test copy, Remove dialog still says Cancel, no page errors.
* WARNING: resend warning scope (fix 1) and toast (fix 2).
* Registry audit: not applicable, no shadcn and no third-party registry.

## Files Audited
`plinkathon/static/presets.js`, `resend.js`, `dashboard.js`, `dashboard.css`, `dashboard.html`, 05-UI-SPEC.md, 05-CONTEXT.md, tests/checkPresets.py, tests/checkResend.py, plus captures of `/dashboard` and `/overlay?demo&bg`.

_Reviewer: gsd-ui-auditor_
