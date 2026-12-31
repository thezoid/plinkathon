# SPDX-License-Identifier: AGPL-3.0-or-later
"""The sound file and audio device checks of tests/checkObs.py. Each takes the running Stage and reports what it saw."""

import re
import time

from checkHarness import call, report, writeWav
from checkObsParts import forceSlot, presenceIs, sendSub
from obsHarness import waitUntil

sleepRounds = 6


def checkSoundFile(stage):
    """A tone of a known level as the landing sound, with nothing else audible: the mixer has to show that level times both volumes."""
    writeWav(stage.folder / "data" / "sounds" / "land.wav", 1)  # peaks at 9000 of 32768
    slots = forceSlot(stage, False)
    call(stage.port, "PUT", "/api/settings", {"overlay": {"landSound": "land.wav", "tickVolume": 0, "jackpotVolume": 0}})
    for landVolume in (100, 50):
        call(stage.port, "PUT", "/api/settings", {"overlay": {"landVolume": landVolume}})
        waitUntil(lambda: stage.inPage(f"state.config.overlay.landVolume === {landVolume} && soundFiles.isReady('land.wav')"), 10)
        stage.inPage("window.__audit.files.length = 0")
        start, wanted = time.time(), 9000 / 32768 * 0.6 * landVolume / 100
        sendSub(stage)
        presenceIs(stage, "shown")
        presenceIs(stage, "hidden")
        report(f"the page plays the landing sound file, landing volume {landVolume}", len(stage.inPage("window.__audit.files")) == 1, f"{stage.inPage('window.__audit.files')}")
        if stage.obs.session:
            level = stage.loudest(start)
            report(f"OBS meters the file at {wanted:.3f}", abs(level - wanted) < 0.01, f"{level:.3f}")
    call(stage.port, "PUT", "/api/settings", {"overlay": {"landSound": "", "landVolume": 100, "tickVolume": 100, "jackpotVolume": 100}, "board": {"slots": slots}})


def audioDelay(stage):
    """The delay OBS added to all its audio so far, in ms. It only ever grows, until OBS restarts."""
    totals = [int(found.group(1)) for line in stage.obs.log() if (found := re.search(r"total audio buffering is now (\d+) milliseconds", line))]
    return max(totals, default=0)


def checkSleep(stage):
    """Every wake starts the page's audio stream again. OBS answers audio that comes late with more delay for the whole
    stream, so many wakes must not add up."""
    stage.inPage("soundFiles.restAfterMs = 1000; window.__wakes = 0; soundFiles.ctx.onstatechange = () => { if (soundFiles.ctx.state === 'running') __wakes += 1; }; soundFiles.audio();")
    isAsleep = lambda: waitUntil(lambda: stage.inPage("soundFiles.ctx.state === 'suspended'"), 10)
    slept, before = [isAsleep()], audioDelay(stage)
    for _ in range(sleepRounds):
        sendSub(stage)
        presenceIs(stage, "shown")
        presenceIs(stage, "hidden")
        slept.append(isAsleep())
    wakes, after = stage.inPage("__wakes"), audioDelay(stage)
    report(f"the audio device sleeps after each of {sleepRounds} balls and wakes for the next", all(slept) and wakes >= sleepRounds, f"slept {slept}, woke {wakes} times")
    report("waking it again and again adds no audio delay in OBS", after == before, f"{before} ms before, {after} ms after")
    print(f"     OBS delays its audio by {after} ms")
    stage.inPage("soundFiles.restAfterMs = 20000")
