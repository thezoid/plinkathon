<!-- SPDX-License-Identifier: AGPL-3.0-or-later -->
# Test fixtures

The files in this folder are test data under the project license (AGPL-3.0-or-later). Binary files cannot carry the SPDX header themselves, so this note stands in for it.

`beep.ogg` and `beepOpus.ogg` are project-made: a 0.3 second sine tone each, generated with ffmpeg 8.1, so no third-party audio is in the repository. Nothing in the app or the tests calls ffmpeg; it was run once to make these files.

```
ffmpeg -hide_banner -loglevel error -y -f lavfi -i "sine=frequency=880:duration=0.3" -c:a libvorbis -q:a 2 tests/fixtures/beep.ogg
ffmpeg -hide_banner -loglevel error -y -f lavfi -i "sine=frequency=660:duration=0.3" -c:a libopus -b:a 48k tests/fixtures/beepOpus.ogg
```

`beep.ogg` is Ogg Vorbis and `beepOpus.ogg` is Ogg Opus. `tests/test_sounds.py` copies them into a scratch sounds folder.
