# Phase 5: Timer presets - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md. This log preserves the alternatives considered.

**Date:** 2026-12-09
**Phase:** 05-timer-presets
**Areas discussed:** Presets, Subathon Manager, Mix It Up, Stagetimer, Resend warning and retries, Verification scope

The owner was asleep and asked for the run to go ahead without them. No question was put to them. Each answer below is either taken from a cited source or marked "Provisional, owner to confirm" with the options weighed, so it can be changed in the morning.

## Presets

### Where do presets live?
| Option | Description | Selected |
|--------|-------------|----------|
| `plinkathon/presets.py`, sent through the `targets` schema hint | One source; Python contract tests import it; no new route | yes |
| Stay in `dashboard.js` | No change, but Python tests cannot assert the shapes the dashboard actually adds | |
| Static `outputPresets.json` fetched by the dashboard | Tests can read it, but JSON carries no SPDX header | |
| New `GET /api/outputs/presets` route | Clear, but a new route for static data | |

**Choice:** Provisional, owner to confirm: `presets.py` through the schema. Source: docs/decisions.md 6 and 7.

### Where does the check note show?
| Option | Description | Selected |
|--------|-------------|----------|
| Under the preset select, repeated in the toast after Add output, not saved | Criterion 3 asks for a dashboard note; nothing new persisted | yes |
| Saved on the output card as a field | Visible later, but a persisted field that goes stale | |

**Choice:** Provisional, owner to confirm.

## Subathon Manager

### Request type
| Option | Description | Selected |
|--------|-------------|----------|
| `ExternalSub` with amount 1, numeric seconds, per-result id | Criterion 1 names this shape; id lets Subathon Manager drop repeats | yes |
| `Command` with `AddTime` | Exact seconds, no multipliers, but ignores id, so a resend double-adds | |

**Choice:** `ExternalSub`. Source: ROADMAP criterion 1, research SUMMARY.md.

### `points`
| Option | Description | Selected |
|--------|-------------|----------|
| `{count}` | One point per sub in the ball | yes |
| 1 | One point per ball | |
| 0 | No points; risks the seconds-0 fallback rule | |

**Choice:** Provisional, owner to confirm: `{count}`.

### `user`
| Option | Description | Selected |
|--------|-------------|----------|
| `{user}` | Viewer shows in Subathon Manager's event list | yes |
| `Plinkathon` | Matches the docs example of a service name | |

**Choice:** Provisional, owner to confirm: `{user}`.

### Id per result
| Option | Description | Selected |
|--------|-------------|----------|
| New `dropGuid` variable, uuid5 from `dropId` | GUID format, stable on resend, fresh per test send | yes |
| Use `dropId` as is | No new variable, but 12 hex characters may not parse as a GUID | |
| Random GUID per send | Fresh, but a resend gets a new id and can double-add | |

**Choice:** Provisional, owner to confirm: `dropGuid`.

### Zero second results
| Option | Description | Selected |
|--------|-------------|----------|
| New `skipZero` output field, on in the timer presets | Stops the 60 second default; existing outputs unchanged | yes |
| Engine never sends 0 seconds anywhere | Simpler, but changes Streamer.bot and webhook outputs that may want every result | |
| Leave it, document it | A 0x slot would add a minute in Subathon Manager | |

**Choice:** Provisional, owner to confirm: `skipZero`. Source: research SUMMARY.md.

### How it was checked
| Option | Description | Selected |
|--------|-------------|----------|
| Documentation and source (v2.0.5), date recorded, live replay as owner UAT | Honest; no install on the owner's PC while asleep | yes |
| Install Subathon Manager and replay now | Stronger check, but installs third-party software unattended | |

**Choice:** Documentation and source. Source: ROADMAP criterion 3, PROJECT.md context.

## Mix It Up

### Platform field
| Option | Description | Selected |
|--------|-------------|----------|
| Fixed `Twitch` | Matches the docs example; Twitch is the only platform today | yes |
| From the event source | Needs Phases 6 and 7 | |

**Choice:** Provisional, owner to confirm: `Twitch`.

### How values reach the command
| Option | Description | Selected |
|--------|-------------|----------|
| `Arguments` "{resultSeconds} {user}" | Documented; seconds first so `$arg1text` works | yes |
| `SpecialIdentifiers` map | Named values, but the full reference was not read | |

**Choice:** Provisional, owner to confirm: `Arguments`.

## Stagetimer

### Ship it, and how
| Option | Description | Selected |
|--------|-------------|----------|
| Opt-in preset, HTTPS, only room id and seconds, key in a stripped header, documentation only | Meets TMR-03 with the smallest data flow; owner can remove it with one edit | yes |
| Leave it out until the owner decides | Safest, but TMR-03 unmet | |
| Ship and replay live | Needs a paid plan: the owner's call | |

**Choice:** Open owner question 1, planned narrowest. Source: CLAUDE.md (money and vendors are the owner's call), REQUIREMENTS TMR-03.

## Resend warning and retries

### Which targets warn?
| Option | Description | Selected |
|--------|-------------|----------|
| New `resendSafe` field, default off, so every target warns unless marked safe | Cautious; the streamer can mark a target that drops repeats | yes |
| Only the three timer presets warn | Fewer dialogs, but Streamer.bot and webhooks can double-add too | |
| Guess from the URL | No new field, but brittle | |

**Choice:** Provisional, owner to confirm: `resendSafe`, default off. Source: research PITFALLS.md pitfall 12.

### Subathon Manager `resendSafe`
| Option | Description | Selected |
|--------|-------------|----------|
| Off until a live check confirms id dedupe | No claim without a check | yes |
| On, trusting the "works once" note | No dialog, but unverified | |

**Choice:** Provisional, owner to confirm: off.

### Where the confirm lives
| Option | Description | Selected |
|--------|-------------|----------|
| Dashboard only, existing `confirmAction` dialog, API unchanged | No contract change; dashboard has the settings | yes |
| API requires a confirm flag | Covers scripts, but breaks existing callers | |

**Choice:** Dashboard only.

### Warning rule
| Option | Description | Selected |
|--------|-------------|----------|
| Per target | The rule criterion 4 names; one wording | yes |
| Per failure reason (skip after a refused connection) | Fewer dialogs, more wording | |

**Choice:** Provisional, owner to confirm: per target.

### Automatic retries after a timeout
| Option | Description | Selected |
|--------|-------------|----------|
| No retry after a timeout when `resendSafe` is off; other retries unchanged | Closes the same double-add hole the warning closes | yes |
| `retries: 0` on the three timer presets only | Narrower, leaves existing outputs as they are | |
| Leave retries as they are | Simplest, keeps the hole | |

**Choice:** Provisional, owner to confirm; open owner question 3 because it changes existing outputs.

## Verification scope

### Contract tests
| Option | Description | Selected |
|--------|-------------|----------|
| `buildRequest` against recorded fixtures per preset | Criterion 1 and 2; no live service | yes |
| Live calls in tests | Flaky and needs installs and a paid plan | |

**Choice:** Recorded fixtures. Source: research PITFALLS.md pitfall 12.

### Live replay
| Option | Description | Selected |
|--------|-------------|----------|
| None in this run; notes say documentation only with the date; live replay is owner UAT | Honest record | yes |
| Replay what can be installed | Unattended installs | |

**Choice:** None in this run. Source: ROADMAP criterion 3.

## Decided autonomously

[auto] [Presets] Q: "Module name for presets?" Selected: "plinkathon/presets.py, a list of dicts" (reversible technical, decided autonomously: module layout)
[auto] [Presets] Q: "Order in the Add output select?" Selected: "Streamer.bot, Subathon Manager, Mix It Up, Stagetimer, webhook, GET link, blank" (reversible technical, decided autonomously: list order)
[auto] [Presets] Q: "Default output name?" Selected: "the product name, made unique by uniqueNames" (reversible technical, decided autonomously: streamer can rename)
[auto] [Presets] Q: "Placeholder text?" Selected: "PASTE_COMMAND_ID, PASTE_ROOM_ID, PASTE_API_KEY" (reversible technical, decided autonomously: preset text only)
[auto] [dropGuid] Q: "Which UUID namespace?" Selected: "a fixed uuid5 namespace constant in templates.py" (reversible technical, decided autonomously: internal constant, set once)
[auto] [Tests] Q: "Where do fixtures live?" Selected: "tests/fixtures/presets/<key>.json" (reversible technical, decided autonomously: test layout only)
[auto] [Docs] Q: "Which docs change?" Selected: "README, architecture, a decisions entry, handoff" (reversible technical, decided autonomously: docs only)

## Implementer's discretion

- Wording of preset help lines and the note layout
- Shape of the skipped delivery record beyond `ok`, `skipped` and `error`
- Paragraph or details element for the note
- Internal names and file split

## Deferred Ideas

- Importable Streamer.bot action and verified DoAction preset (Phase 2)
- Mix It Up chat-command timers, once tested
- Per-failure-reason resend warning
- Confirm flag on the resend API
- More timer presets as APIs appear
- Mix It Up `Platform` from the event source after Phases 6 and 7

_Author: gsd-discuss-phase (smart discuss, autonomous run)_
