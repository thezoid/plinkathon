<!-- SPDX-License-Identifier: AGPL-3.0-or-later -->
# Test fixtures

The files in this folder are test data under the project license (AGPL-3.0-or-later). Binary files cannot carry the SPDX header themselves, so this note stands in for it.

`beep.ogg` and `beepOpus.ogg` are project-made: a 0.3 second sine tone each, generated with ffmpeg 8.1, so no third-party audio is in the repository. Nothing in the app or the tests calls ffmpeg; it was run once to make these files.

```
ffmpeg -hide_banner -loglevel error -y -f lavfi -i "sine=frequency=880:duration=0.3" -c:a libvorbis -q:a 2 tests/fixtures/beep.ogg
ffmpeg -hide_banner -loglevel error -y -f lavfi -i "sine=frequency=660:duration=0.3" -c:a libopus -b:a 48k tests/fixtures/beepOpus.ogg
```

`beep.ogg` is Ogg Vorbis and `beepOpus.ogg` is Ogg Opus. `tests/test_sounds.py` copies them into a scratch sounds folder.

`settings-0.2.0.json` is a settings file written by the 0.2.0 model (commit `70cdadb`). It was made by running the 0.2.0 `Settings` class from `git archive 70cdadb plinkathon`, with a few non-default values so a round trip means something, and dumping `model_dump()` as JSON. Every secret in it (`apiToken`, `signingSecret`, the OBS password and the output header value) is fake and starts with `fake-`. `tests/test_sounds.py` copies it into a scratch data folder and checks it loads unchanged.

`settings-phase3.json` is a settings file written by the phase 3 model, the last commit before phase 4 (`5defcdc`). It was made the same way: `git archive 5defcdc plinkathon` into a scratch folder, that folder's `Settings` class run with it first on the import path, the 0.2.0 file loaded into it, then a few phase 3 values set (a `soundVolume`, `tickSound` `tick.wav`, one slot with a `landSound`, `confetti` `on` and a `floaterColor`) and `model_dump()` written as indented JSON. Its secrets are fake and start with `fake-`. `tests/test_sounds.py` checks that both settings files load with every written value kept and every field they lack at its default.

The files in `presets/` are recorded requests, one per timer preset. Each was written from the product's documentation (and, for Subathon Manager, its v2.0.5 source) on the date in its `checkedOn` field, never captured from a live product. They are project-made test data under the project license, and this note stands in for the SPDX header JSON cannot carry. `tests/test_presets.py` renders each preset with fixed sample values and compares the result with its file. The Subathon Manager `id` is the uuid5 of `fixture01` under `dropGuidNamespace`, so changing the namespace fails the test on purpose. The placeholders (`PASTE_COMMAND_ID`, `PASTE_ROOM_ID`, `PASTE_API_KEY`) and the viewer `fixture_viewer` are made up.

The files in `twitch/` are Twitch EventSub WebSocket notifications, one per file, in the full envelope (`metadata` and `payload`). They were written from Twitch's EventSub channel reference (`channel.subscribe`, `channel.subscription.gift`, `channel.subscription.message`) on 2026-12-09 and were not captured from a live channel. A real gift bomb captured later joins them, and this paragraph says which files are which. They are project-made test data under the project license, and this note stands in for the SPDX header JSON cannot carry. The ids, names and the broadcaster `1337` are made up. `giftMatching.json` has a `total` larger than the gifter's own `cumulative_total`, which pins that a gift's count comes from `total` (gift-matching promotions add subs to it) and never from the cumulative field. `tests/test_twitchmap.py` maps each file and checks the result.
