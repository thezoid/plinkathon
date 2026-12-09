# Customizing Plinkathon

From least to most effort.

## In the dashboard

* **Board:** slots, odds, jackpot threshold, pacing, queue limit. Presets for common boards. **Show effects** on a slot row sets that slot's landing sound, confetti (Auto, Always, Never) and number color.
* **Subs and gifts:** base time per tier, happy hour, gift grouping.
* **Look:** size, peg and ball scale, row spacing, list position and length, colors per tier, fonts, sound and your own sound files with a volume each, theme file, custom CSS. One-click starting looks.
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

## Sound files

Copy `.wav` or `.ogg` files (Ogg Vorbis or Opus) into `data/sounds` (the data folder is printed when Plinkathon starts) and pick them on the **Look** tab for the tick, landing and jackpot sounds, or per slot under **Board > Show effects**. The README's Sounds section has the limits (2 MB, 15 seconds, 60 files, plain file names). A file that is missing or can't be read plays the built-in sound, and the Look tab says why. A slot's landing sound falls back to the global landing or jackpot sound first, then the built-in one.

To change the limits, edit the constants at the top of `plinkathon/sounds.py` and `maxClipSeconds` in `plinkathon/static/sound.js`; a test keeps the two clip limits equal.

## Code

| You want | Edit |
| :-- | :-- |
| A new setting | Add a `Field` to the right model in `plinkathon/config.py`. It appears in the dashboard. Use `json_schema_extra=widget("color")` etc. for special inputs and `labels(...)` for dropdown names. The `secret` hint masks the field and keeps it out of exports and defaults, with no other list to update |
| A new output preset | `outputPresets` in `plinkathon/static/dashboard.js` |
| A new slot preset or starting look | `slotPresets`, `themePresets` in `dashboard.js` |
| A new template variable | `templateValues` and `templateVariables` in `plinkathon/templates.py` |
| A new entrance or exit effect | add the name to `effectNames` in `config.py` and its keyframes to `frames()` in `overlay.js` |
| Animation feel (glow length, hop height, trail) | the `tuning` object at the top of `overlay.js` |
| A new built-in sound | the synthesized notes in the `sound` object in `overlay.js` (Web Audio) |
| How sound files load, decode and play | `plinkathon/static/sound.js` (`soundFiles`), shared by the overlay and the dashboard's Play sound |
| Which sound or confetti a landing gets | `plinkathon/static/landing.js` (`landingSound`, `wantsConfetti`, `floaterColorFor`) |
| Sound and confetti feel numbers (gaps between sounds, file voice cap, confetti cap) | `landGapMs`, `jackpotGapMs`, `maxFileVoices` and `maxConfetti` in `tuning` at the top of `overlay.js` |
| The confetti or number color labels in the slot table | `PlinkoSlot` in `plinkathon/config.py` (titles and `labels(...)`) |
| Accept a new event shape | aliases on `InboundEvent` in `plinkathon/events.py` |

Run `python -m pytest -q` after any change, and look at `/overlay?demo&bg` for visual ones.
