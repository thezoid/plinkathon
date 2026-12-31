# Phase 4: Bigger moments - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md. This log preserves the alternatives considered.

**Date:** 2026-12-09
**Phase:** 04-bigger-moments
**Areas discussed:** Big events, Ghost balls, Jackpot zoom, Custom keyframes, Verification scope

The owner was asleep and asked for the run to go ahead without them. No question was put to them. Each answer below is either taken from a cited source or marked "Provisional, owner to confirm" with the options weighed, so it can be changed in the morning.

## Big events

### Who picks the big entrance?
| Option | Description | Selected |
|--------|-------------|----------|
| Server | Server picks the sequence and waits its length; overlays follow | yes |
| Overlay | Simpler, but the server would launch after the short entrance and outputs would fire early | |

**Choice:** Server. Source: docs/decisions.md 5, CLAUDE.md invariant 3, ARCHITECTURE.md section 4.

### What is compared with the threshold?
| Option | Description | Selected |
|--------|-------------|----------|
| Unit count, marked on the first drop at enqueue | Works when batches are split into several balls; one moment per gift bomb | yes |
| Each drop's count at the entering transition | ARCHITECTURE.md's first sketch; misses split batches, whose drops carry only a share | |

**Choice:** Unit count, first drop marked `big`. Refines ARCHITECTURE.md section 4 step 2.

### Threshold setting and default
| Option | Description | Selected |
|--------|-------------|----------|
| `bigEventAt`, 0 means off, default 0 | Same switch style as `jackpotAt`; old settings behave as before | yes |
| Separate toggle plus threshold | One more field to find | |
| Default on at 10 | Visible out of the box, but changes behavior for existing users | |

**Choice:** Provisional, owner to confirm: `bigEventAt`, default 0.

### Big sequence fields
| Option | Description | Selected |
|--------|-------------|----------|
| Big entrance effect, length, easing and pause; normal exit | Matches the requirement (entrance, pause, banner) | yes |
| Also a big exit | More settings, not asked for | |

**Choice:** Provisional on defaults (zoom, 1200 ms, bounce, 1500 ms pause).

### A big event while already shown
| Option | Description | Selected |
|--------|-------------|----------|
| Hold the big drop for the pause, show the banner, queue waits behind it | The handoff asks for a longer pause and banner; server waits, overlay decorates | yes |
| Nothing special when already shown | Simpler, but criterion 1 then fails whenever the widget is up | |
| Replay the entrance | Board flickers out and in mid-stream | |

**Choice:** Hold. Source: ARCHITECTURE.md section 4 step 5, docs/handoff.md.

### Banner text and element
| Option | Description | Selected |
|--------|-------------|----------|
| New `incomingText`, own `.incoming` element | Does not collide with the jackpot banner; themes can style it | yes |
| Reuse `.banner` with a modifier class | Fewer elements, but a jackpot inside the moment overwrites it | |

**Choice:** Provisional, owner to confirm: `"Incoming: {user} gifted {count}"`, empty hides it, `.incoming` element.

## Ghost balls

### Who rolls the ghost path?
| Option | Description | Selected |
|--------|-------------|----------|
| Server sends an `attract` message | Invariant 1 keeps its wording | yes |
| Overlay rolls it | No server change, but invariant 1 would need new wording (Tier 3) | |

**Choice:** Server. Source: ARCHITECTURE.md section 4, STATE.md. Kept as open owner question 1 for confirmation.

### When does a ghost roll?
| Option | Description | Selected |
|--------|-------------|----------|
| Shown, nothing queued or falling, interval since last landing, launch or ghost | Never holds the widget up; "idle" means idle | yes |
| First ghost as soon as the widget is shown | Would roll during the entrance pause, confusing next to real balls | |

**Choice:** Provisional on the description copy that explains the auto-hide interaction.

### Settings
| Option | Description | Selected |
|--------|-------------|----------|
| `ghostBalls` toggle and `ghostEveryMs`, default off, 8000 ms | Requirement wording in the UI; message type stays `attract` | yes |
| Interval only, 0 means off | One field, but a slider with "0 = off" is less clear than a toggle | |

**Choice:** Provisional, owner to confirm.

## Jackpot zoom

### What moves?
| Option | Description | Selected |
|--------|-------------|----------|
| The canvas or an inner wrapper | Does not fight the presence animation and shake on `boardBlock` | yes |
| `boardBlock` | Concurrent transform animations override each other | |

**Choice:** Canvas or wrapper. Source: ARCHITECTURE.md section 4.

### Settings
| Option | Description | Selected |
|--------|-------------|----------|
| One toggle, default off; scale and timing in `tuning` | Easy configuration; feel constants stay in one place | yes |
| Toggle plus strength and length fields | More control, more settings to explain | |

**Choice:** Provisional, owner to confirm.

### Reduced motion
| Option | Description | Selected |
|--------|-------------|----------|
| The `reduceMotion` setting through `motionOk()` | One rule for all motion, as today | yes |
| Also the OS `prefers-reduced-motion` query | Unverified in OBS; would make zoom follow a different rule from shake and confetti | |

**Choice:** `motionOk()`. OS query deferred.

## Custom keyframes

### Where validation runs
| Option | Description | Selected |
|--------|-------------|----------|
| Pydantic model on every load path, plus an overlay guard | Import and hand-edited files cannot bypass it; the board always settles visible | yes |
| Dashboard only | Import and hand edits bypass it | |

**Choice:** Model plus guard. Source: ARCHITECTURE.md section 5, PITFALLS.md pitfall 7.

### When is the text validated?
| Option | Description | Selected |
|--------|-------------|----------|
| Whenever it is not empty | `/ws` never carries unchecked keyframes | yes |
| Only when an effect is `custom` | Keeps half-written text savable, but unchecked text reaches overlays | |

**Choice:** Provisional, owner to confirm.

### Bad keyframes in a file on disk
| Option | Description | Selected |
|--------|-------------|----------|
| Clear the value with a console line, `custom` falls back to `fade` | File loads, board appears; same rule as phase 3 sound names | yes |
| Reset the whole settings file | Loses everything for one bad field | |
| Keep text, switch effect only | Saving later fails on the kept text | |

**Choice:** Clear and fall back. Source: phase 3 CONTEXT, ROADMAP criterion 4.

### Must the entrance end visible?
| Option | Description | Selected |
|--------|-------------|----------|
| Last entrance frame and first exit frame must not set opacity below 1 | A valid entrance cannot end with an invisible board | yes |
| No end-state rule | `settle` restores visibility at the end, but the animation itself could play invisible | |

**Choice:** Provisional, owner to confirm.

### Big entrance with `custom`
| Option | Description | Selected |
|--------|-------------|----------|
| Shares `customEnterKeyframes` | No third text field | yes |
| Its own `bigEnterKeyframes` | Both entrances custom and different, at the cost of another field | |

**Choice:** Provisional, owner to confirm.

### Preview of unsaved keyframes
| Option | Description | Selected |
|--------|-------------|----------|
| `POST /api/keyframes/check` behind `requireAuth`, preview gets keyframes only after they pass | One validator; a typed `url(` never reaches the preview page; errors while typing | yes |
| No new route, errors on Save only | Narrowest, but the preview cannot show unsaved custom keyframes safely | |
| Validator copied into dashboard JS | Two validators to keep in step | |

**Choice:** Provisional, owner to confirm. Authenticated, not public, so not an open owner question; the narrower option is listed in CONTEXT.

## Verification scope

### Idle cost measurement
| Option | Description | Selected |
|--------|-------------|----------|
| Headless Chromium, ghosts off against on, record says browser | Autonomous runs do not drive OBS; Phase 2 reuses the script | yes |
| Wait for OBS in Phase 2 | Leaves criterion 2 unmeasured | |

**Choice:** Browser now. Source: ROADMAP criterion 2 ("in OBS if it is installed, otherwise in a browser, and the record says which"), run rules.

## Decided autonomously

[auto] [Big events] Q: "Where does the in-memory hold live?" Selected: "a dict of announced drop ids on the engine" (reversible technical, decided autonomously: engine internals, no stored data)
[auto] [Big events] Q: "Does peek use the big sequence?" Selected: "no, always normal" (reversible technical, decided autonomously: one branch in peek)
[auto] [Big events] Q: "How long does the banner stay?" Selected: "at least the pause, with a minimum in tuning" (reversible technical, decided autonomously: overlay constant)
[auto] [Ghost balls] Q: "Which slot does a ghost land in?" Selected: "picked with slot weights through pickSlot" (reversible technical, decided autonomously: one call, nothing recorded)
[auto] [Ghost balls] Q: "Do ghosts wobble pegs and leave trails?" Selected: "yes, same toggles" (reversible technical, decided autonomously: overlay drawing only)
[auto] [Ghost balls] Q: "How faint is a ghost?" Selected: "about half alpha, in tuning" (reversible technical, decided autonomously: overlay constant)
[auto] [Jackpot zoom] Q: "Do instant jackpots zoom?" Selected: "yes, through celebrate and its gap" (reversible technical, decided autonomously: overlay logic only)
[auto] [Keyframes] Q: "Where does the validator live?" Selected: "plinkathon/keyframes.py, called from a field validator" (reversible technical, decided autonomously: module layout)
[auto] [Keyframes] Q: "Does the overlay convert camelCase keys?" Selected: "no, Web Animations takes them as they are" (reversible technical, decided autonomously: no code)
[auto] [Tests] Q: "Where do new tests go?" Selected: "test_core, test_api, new test_keyframes.py and checkMoments.py" (reversible technical, decided autonomously: test layout only)
[auto] [Docs] Q: "Which docs change?" Selected: "README, customizing, architecture, a decisions entry, handoff" (reversible technical, decided autonomously: docs only)

## Implementer's discretion

- Exact defaults for the big sequence, zoom, ghost alpha and banner minimum
- Validator caps within the ARCHITECTURE.md section 5 table
- Field order in the Animations section
- Internal names and module split

## Deferred Ideas

- OS `prefers-reduced-motion` for all motion, after Phase 2
- A `{big}` template variable or big-event output
- A big exit sequence
- Per-slot jackpot banner, flash or zoom
- A separate Moments settings section
