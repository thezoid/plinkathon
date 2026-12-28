# Customizing Plinkathon

From least to most effort.

## In the dashboard

* **Board:** slots, odds, jackpot threshold, pacing, queue limit. Presets for common boards. **Show effects** on a slot row sets that slot's landing sound, confetti (Auto, Always, Never) and number color.
* **Subs and gifts:** base time per tier, happy hour, gift grouping.
* **Look:** size, peg and ball scale, row spacing, list position and length, colors per tier, fonts, sound and your own sound files with a volume each, theme file, custom CSS. One-click starting looks.
* **Animations:** entrance and exit effects, easing, timing, every board effect, reduced motion. A timeline shows the whole sequence. Also here: **Subs for a big moment** with its own **Big entrance**, length, easing and pause, **Ghost balls** and their interval, **Zoom toward the slot on a jackpot**, and the **Entrance keyframes** and **Exit keyframes** boxes for Custom keyframes (see below). **Play big entrance** tries the big sequence in the preview.
* **Text:** every word the overlay shows, with `{user}`, `{count}` and `{tier}`. **Incoming banner** is the line shown during a big moment's pause.
* **Send results:** outputs with templated URL, headers and body.

**Export** and **Import** move a setup between PCs or share it with other streamers. Exports leave out your token, signing secret, OBS password and output header values (the header names stay, and Import asks you to fill the values in again). Output URLs and bodies are included and may hold keys, so check them before you share a file. The server does the stripping (`POST /api/settings/export`), reading the schema hints, so the file you download is already clean. Import goes by the same hints: a token, signing secret or OBS password in a hand-made file is left out, and the ones on this PC stay. So do the OBS host and port. The outputs in the file replace yours, header values included if a hand-made file has them.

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

Stable class names: `.stage .widget .boardBlock .boardView .banner .incoming .feed .feedItem .feedChip .feedText .feedUser .feedResult .jackpot`. `.incoming` is the big moment banner and `.boardView` is the box that clips the jackpot zoom around the canvas. It also clips anything painted outside the canvas, such as a `drop-shadow` filter on the canvas, so put a glow on `.boardView` instead. See `plinkathon/themes/neon.css` and `daylight.css`.

## Custom keyframes

Pick **Custom keyframes** for **Entrance**, **Big entrance** or **Exit** and paste a list of frames into `customEnterKeyframes` (the **Entrance keyframes** box, used by both entrances) or `customExitKeyframes` (the **Exit keyframes** box). The text is JSON: a list of 2 to 12 frames, each in curly braces. Length and easing come from the fields above, not from the frames.

An entrance that drops in from above with a bounce inside the frames, and the matching exit:

```json
[
  {"opacity": 0, "transform": "translateY(-400px) scale(0.9)"},
  {"opacity": 1, "transform": "translateY(30px) scale(1.05)", "offset": 0.6},
  {"opacity": 1, "transform": "translateY(-10px) scale(0.98)", "offset": 0.8, "easing": "cubic-bezier(0.2, 0.8, 0.4, 1)"},
  {"opacity": 1, "transform": "translateY(0) scale(1)"}
]
```

```json
[
  {"opacity": 1, "transform": "translateY(0) scale(1)"},
  {"opacity": 0, "transform": "translateY(300px) scale(0.9)"}
]
```

The rules live in one module, `plinkathon/keyframes.py`, and the same check runs on save, import, start-up and the dashboard's check line (`POST /api/keyframes/check`). The tables below are copied from it, and the module is the source if they ever disagree.

* **Keys per frame:** `opacity`, `transform`, `filter`, `clipPath`, `offset` and `easing`. Any other key is refused. `duration`, `delay`, `iterations`, `fill` and `direction` are refused with their own message, because the length and easing fields decide them.
* **No separate `scale`, `translate` or `rotate` keys.** OBS 30 is Chromium 103, and those properties arrive in Chromium 104. Put them inside `transform`, like `"transform": "scale(1.2)"`.
* **`opacity`** is a number from 0 to 1. **`offset`** is a number from 0 to 1 and no frame may be smaller than the one before. **`easing`** is `smooth`, `snappy`, `bounce`, `gentle`, `linear`, `cubic-bezier(x1, y1, x2, y2)` with x1 and x2 from 0 to 1, or `steps(n)` with n from 1 to 60. The app names are mapped to CSS for you.
* **Visible ends.** The last frame of an entrance and the first frame of an exit must have opacity 1 (or leave it out), so the board is never left invisible.
* **Size.** At most 4 KB of text, 12 frames, and 8 functions in one value. Numbers are plain: a number with `px`, `%`, `deg`, `rad` or `turn`, or a bare 0.

| Key | Allowed functions | Limits |
| :-- | :-- | :-- |
| `transform` | `translate`, `translateX`, `translateY` | 3000px or 300% |
| | `scale`, `scaleX`, `scaleY` | -4 to 4, no unit |
| | `rotate`, `rotateX`, `rotateY`, `rotateZ` | 3600deg, 62.83rad or 10turn |
| | `skew`, `skewX`, `skewY` | 80deg, 1.39rad or 0.22turn |
| | `perspective` | 100px to 10000px |
| `filter` | `blur` | 0 to 40px |
| | `brightness`, `contrast`, `saturate` | 0 to 4, or 0% to 400% |
| | `grayscale`, `invert`, `sepia`, `opacity` | 0 to 1, or 0% to 100% |
| | `hue-rotate` | 3600deg, 62.83rad or 10turn |
| `clipPath` | `inset` (1 to 4 values), `circle` (a radius, optionally `at x y`) | edges and radius up to 3000px or 100% |

A value may also be `none`. Blocked text, anywhere in a value: `url(`, `var(`, `attr(`, `image-set`, `@`, `;`, `{`, `}`, a backslash and `/*`. This keeps a pasted file from loading a picture or breaking out of the value, so the overlay stays free of third-party requests.

If a file fails the check on load, the text is cleared, the effect becomes a fade, and one console line says which field was cleared and why, so the board always appears. If a custom entrance or exit still can't play in the overlay (the overlay re-checks the keys and throws on its own), the overlay plays a fade, leaves the board on screen and logs `custom keyframes could not play` once in the browser console. **Reduce motion** skips custom keyframes.

## Sound files

Copy `.wav` or `.ogg` files (Ogg Vorbis or Opus) into `data/sounds` (the data folder is printed when Plinkathon starts) and pick them on the **Look** tab for the tick, landing and jackpot sounds, or per slot under **Board > Show effects**. The README's Sounds section has the limits (2 MB, 15 seconds, 60 files, plain file names). A file that is missing or can't be read plays the built-in sound, and the Look tab says why. A slot's landing sound falls back to the global landing or jackpot sound first, then the built-in one.

To change the limits, edit the constants at the top of `plinkathon/sounds.py` and `maxClipSeconds` in `plinkathon/static/sound.js`; a test keeps the two clip limits equal.

## Code

| You want | Edit |
| :-- | :-- |
| A new setting | Add a `Field` to the right model in `plinkathon/config.py`. It appears in the dashboard. Use `json_schema_extra=widget("color")` etc. for special inputs and `labels(...)` for dropdown names. The `secret` hint masks the field and keeps it out of exports and defaults, with no other list to update |
| A new output preset | `outputPresets` in `plinkathon/presets.py`, with a recorded request in `tests/fixtures/presets/` and a contract test in `tests/test_presets.py`. A timer preset also carries a `check` record that says how and when it was checked |
| The skip and timeout rules for outputs | `deliver` and `attempt` in `plinkathon/outputs.py`; the switches are `skipZero` and `resendSafe` on `OutputTarget` in `plinkathon/config.py` |
| The resend warning and the skipped copy | `plinkathon/static/resend.js` (`resendTargets`, `resendText`, `skippedCopy`) |
| A new slot preset or starting look | `slotPresets`, `themePresets` in `dashboard.js` |
| A new template variable | `templateValues` and `templateVariables` in `plinkathon/templates.py` |
| A new entrance or exit effect | add the name to `effectNames` in `config.py` and its keyframes to `frames()` in `overlay.js` |
| How the entrance and big entrance are chosen | `AnimationSettings.sequence(name)` and `entranceTotalMs(name)` in `plinkathon/config.py`. The server's waits and the overlay's animation both read it |
| Which events count as big, the hold and the moment message, ghost ball rules | `plinkathon/moments.py` (`isBigUnit`, `momentMessage`, `attractMessage`, `ghostDue`, `ghostFitsBeforeHide`) |
| What custom keyframes may contain | `plinkathon/keyframes.py` (`problem(text, kind)` and the caps tables at the top) |
| Overlay helpers for the sequence, the banner text and custom frames | `plinkathon/static/moments.js` (`sequenceOf`, `entranceMs`, `fillIncoming`, `customKeyframes`) |
| The dashboard's keyframe check line and what the preview may play | `plinkathon/static/keyframefield.js` |
| The timeline rows and Play big entrance | `plinkathon/static/timeline.js` |
| Banner, ghost and zoom feel numbers | `incomingMinMs`, `ghostAlpha`, `zoomScale` and `zoomMs` in `tuning` at the top of `overlay.js` |
| Animation feel (glow length, hop height, trail) | the `tuning` object at the top of `overlay.js` |
| A new built-in sound | the synthesized notes in the `sound` object in `overlay.js` (Web Audio) |
| How sound files load, decode and play | `plinkathon/static/sound.js` (`soundFiles`), shared by the overlay and the dashboard's Play sound |
| Which sound or confetti a landing gets | `plinkathon/static/landing.js` (`landingSound`, `wantsConfetti`, `floaterColorFor`) |
| Sound and confetti feel numbers (gaps between sounds, file voice cap, confetti cap) | `landGapMs`, `jackpotGapMs`, `maxFileVoices` and `maxConfetti` in `tuning` at the top of `overlay.js` |
| The confetti or number color labels in the slot table | `PlinkoSlot` in `plinkathon/config.py` (titles and `labels(...)`) |
| Accept a new event shape | aliases on `InboundEvent` in `plinkathon/events.py` |

Run `python -m pytest -q` after any change, and look at `/overlay?demo&bg` for visual ones.
