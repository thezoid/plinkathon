# Phase 3: Slot effects and sound packs - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md. This log preserves the alternatives considered.

**Date:** 2026-12-09
**Phase:** 03-slot-effects-and-sound-packs
**Areas discussed:** Sound files, Sound settings, Overlay playback, Per-slot effects, Verification scope

The owner was asleep and asked for the run to go ahead without them. No question was put to them. Each answer below is either taken from a cited source or marked "Provisional, owner to confirm" with the options weighed, so it can be changed in the morning.

## Sound files

### Which formats?
| Option | Description | Selected |
|--------|-------------|----------|
| WAV and Ogg | Royalty free, decode in stock Chromium, named in the roadmap | yes |
| WAV, Ogg and mp3 | What streamers usually have, but OBS CEF mp3 support is unverified | |

**Choice:** WAV and Ogg. Source: ROADMAP phase 3 criterion 1, PITFALLS.md pitfall 7.

### How does the overlay get a file?
| Option | Description | Selected |
|--------|-------------|----------|
| Token-free `GET /sounds/{name}`, plain names from an `iterdir()` listing | Same as `/themes/{name}`; the overlay holds no token | yes (open owner question 1) |
| Same route, serving only names the current settings reference | Smaller exposure, but the dashboard "Play" needs a second, authenticated path | |
| Inline audio in the `/ws` config message | No new route, but large messages to every overlay and secret-free `/ws` grows heavy | |

**Choice:** first option, as the plan's assumption. Source: ARCHITECTURE.md section 3. Recorded as an open owner question because a new public route is a human call in CLAUDE.md.

### Size limits (Provisional, owner to confirm)
| Option | Description | Selected |
|--------|-------------|----------|
| 2 MB per file, 60 files, 15 s decoded | Fits long Ogg clips and about 11 s of CD-quality WAV; bounded memory | yes |
| 5 MB per file | Longer WAV clips, about 2.5 times the decoded memory | |
| 10 MB per file | Fits nearly anything, risks large decodes on the stream PC | |

**Why:** 2 MB is the research suggestion; WAV users can convert to Ogg, and the dashboard says so.

### Bundled default sounds (open owner question 2)
| Option | Description | Selected |
|--------|-------------|----------|
| Ship none, keep synth as the default | No license work; requirement says streamers bring their own | yes |
| Ship a few CC0 or project-made clips | Nicer first run, needs provenance and notices | |

## Sound settings

### Where do the settings live?
| Option | Description | Selected |
|--------|-------------|----------|
| Six fields in `LookSettings` beside `soundVolume` | No new tab, schema-driven | yes |
| A new "Sounds" section | Tidier, but a new `sectionOrder` entry and `publicView` change | |

**Choice:** first. Source: ARCHITECTURE.md section 3.

### What does a per-sound volume scale? (Provisional, owner to confirm)
| Option | Description | Selected |
|--------|-------------|----------|
| Multiplies master volume, for files and synth | Every slider always does something | yes |
| Multiplies master volume, files only | Synth stays as in 0.2.0, but a slider does nothing until a file is chosen | |
| Replaces master volume when set | No hierarchy, but master no longer turns everything down | |

### Audition button (Provisional, owner to confirm)
| Option | Description | Selected |
|--------|-------------|----------|
| "Play" button next to each sound field | Hear it without a test event; small JS | yes |
| No button, use "Send test event" | Less UI, but slow to compare files | |

## Overlay playback

### Slot sound against jackpot sound (Provisional, owner to confirm)
| Option | Description | Selected |
|--------|-------------|----------|
| Slot sound wins when set | Most specific choice wins; a 5x slot can own its sound | yes |
| Jackpot sound always wins on a jackpot | Jackpots sound the same everywhere, slot sound only on normal landings | |
| Play both | Loudest moment, risks clashing clips | |

### Reporting broken files
| Option | Description | Selected |
|--------|-------------|----------|
| Server checks size, name and header bytes in `/api/sounds`; overlay only logs | Keeps the overlay read only | yes |
| Overlay posts decode failures to the server | Exact, but a write path from a token-free page | |

**Choice:** first. Source: CLAUDE.md invariants 4 and 5.

## Per-slot effects

### Confetti rules (Provisional, owner to confirm)
| Option | Description | Selected |
|--------|-------------|----------|
| `on` always throws, `off` never, reduce motion overrides both | Slot choice is literal; accessibility wins | yes |
| `on` still needs the global jackpot confetti toggle | One master switch, but `on` would look broken when the toggle is off | |

### Slot table layout (Provisional, owner to confirm)
| Option | Description | Selected |
|--------|-------------|----------|
| "More" toggle opens a detail row under the slot | Main table stays readable at 17 slots; matches the roadmap wording | yes |
| Three extra columns in the main row | Everything visible, too wide for 17 slots | |
| A separate "Slot effects" table | Simple to build, but effects live away from their slot | |

## Verification scope

| Option | Description | Selected |
|--------|-------------|----------|
| Headless Chromium plus frozen exe smoke, OBS marked not verified | Phase 2 has not run here | yes |
| Wait for Phase 2 to run real OBS first | Stronger evidence, blocks the phase on owner installs | |

**Choice:** first. Source: ROADMAP phase 3 criterion 5, STATE.md.

## Decided autonomously

[auto] [Sound files] Q: "How are replaced files picked up?" Selected: "no-cache with ETag and Last-Modified, refetch on config" (reversible technical, decided autonomously: headers and one overlay function)
[auto] [Sound files] Q: "Where does the sounds folder path live?" Selected: "engine.soundsDir created at start like themesDir" (reversible technical, decided autonomously: internal attribute)
[auto] [Sound files] Q: "How are imported settings with unknown sound names handled?" Selected: "keep names, synth fallback, dashboard marks them not found" (reversible technical, decided autonomously: no stored shape change)
[auto] [Overlay] Q: "Where do gap and voice caps live?" Selected: "tuning in overlay.js" (reversible technical, decided autonomously: constants only)
[auto] [Overlay] Q: "Does the tick sound use the slot's sound?" Selected: "no, global tick sound only" (reversible technical, decided autonomously: overlay logic only)
[auto] [Slots] Q: "What happens to effects on preset load, Add slot and Mirror?" Selected: "presets give defaults, Add slot and Mirror copy effects" (reversible technical, decided autonomously: dashboard JS only)
[auto] [Slots] Q: "How is floaterColor validated?" Selected: "same rule as the other color fields, empty allowed" (reversible technical, decided autonomously: validator only)
[auto] [Tests] Q: "Where do new tests go?" Selected: "test_core, test_api and a new test_sounds.py" (reversible technical, decided autonomously: test layout only)

## Implementer's discretion

- Exact tuning numbers for gaps, voice cap and confetti cap
- Internal names and module split

## Deferred Ideas

- Sound upload from the dashboard (SND-04, v2)
- mp3 support after Phase 2 verifies it in OBS
- "Click to enable sound" prompt outside OBS (PITFALLS.md pitfall 8)
- Per-slot jackpot flash, shake or banner
