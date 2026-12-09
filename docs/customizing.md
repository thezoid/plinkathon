# Customizing Plinkathon

From least to most effort.

## In the dashboard

* **Board:** slots, odds, jackpot threshold, pacing, queue limit. Presets for common boards.
* **Subs and gifts:** base time per tier, happy hour, gift grouping.
* **Look:** size, peg and ball scale, row spacing, list position and length, colors per tier, fonts, sound, theme file, custom CSS. One-click starting looks.
* **Animations:** entrance and exit effects, easing, timing, every board effect, reduced motion. A timeline shows the whole sequence.
* **Text:** every word the overlay shows, with `{user}`, `{count}` and `{tier}`.
* **Send results:** outputs with templated URL, headers and body.

**Export** and **Import** move a setup between PCs or share it with other streamers. Exports leave out your token, signing secret, OBS password and output header values (the header names stay, and Import asks you to fill the values in again). Output URLs and bodies are included and may hold keys, so check them before you share a file. The server does the stripping (`POST /api/settings/export`), reading the schema hints, so the file you download is already clean.

## Theme files

Drop a `.css` file in `data/themes/` and pick it under **Look > Theme file**. It loads after the dashboard colors, so it wins. Override the variables at the top of `plinkathon/static/overlay.css`; the canvas reads them too:

```css
:root {
  --peg: #35F0FF;
  --board: transparent;
  --ballGift: #FF2BD6;
  --feedBackground: rgba(7, 18, 26, 0.78);
}
.feedItem { border: 1px solid #35F0FF; }
```

Stable class names: `.stage .widget .boardBlock .banner .feed .feedItem .feedChip .feedText .feedUser .feedResult .jackpot`. See `plinkathon/themes/neon.css` and `daylight.css`.

## Code

| You want | Edit |
| :-- | :-- |
| A new setting | Add a `Field` to the right model in `plinkathon/config.py`. It appears in the dashboard. Use `json_schema_extra=widget("color")` etc. for special inputs and `labels(...)` for dropdown names. The `secret` hint masks the field and keeps it out of exports and defaults, with no other list to update |
| A new output preset | `outputPresets` in `plinkathon/static/dashboard.js` |
| A new slot preset or starting look | `slotPresets`, `themePresets` in `dashboard.js` |
| A new template variable | `templateValues` and `templateVariables` in `plinkathon/templates.py` |
| A new entrance or exit effect | add the name to `effectNames` in `config.py` and its keyframes to `frames()` in `overlay.js` |
| Animation feel (glow length, hop height, trail) | the `tuning` object at the top of `overlay.js` |
| A new sound | the `sound` object in `overlay.js` (Web Audio, no files) |
| Accept a new event shape | aliases on `InboundEvent` in `plinkathon/events.py` |

Run `python -m pytest -q` after any change, and look at `/overlay?demo&bg` for visual ones.
