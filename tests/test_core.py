# SPDX-License-Identifier: AGPL-3.0-or-later
import json
import random
from collections import Counter

import pytest
from conftest import FakeClock
from pydantic import ValidationError

from plinkathon.config import EventSettings, LookSettings, OutputSettings, OutputTarget, PlinkoSlot, Settings, defaultSlots
from plinkathon.engine import Engine
from plinkathon.filenames import problemMessage
from plinkathon.events import EventIntake, InboundEvent, baseMsFor, normalizeTier, planDrops
from plinkathon.outputs import buildRequest, sign
from plinkathon.plinko import applySlot, buildPath, expectedMs, passThrough, pickSlot, rollDrop
from plinkathon.templates import buildPayload, formatClock, render, templateValues


# plinko


def testPathRightsEqualSlot():
    rng = random.Random(1)
    for slot in range(9):
        path = buildPath(8, slot, rng)
        assert len(path) == 8 and sum(path) == slot


def testWeightsRespected():
    rng = random.Random(7)
    slots = [PlinkoSlot(weight=0), PlinkoSlot(weight=3), PlinkoSlot(weight=1)]
    counts = Counter(pickSlot(slots, rng) for _ in range(4000))
    assert counts[0] == 0
    assert 2.5 < counts[1] / counts[2] < 3.5


def testApplySlotModes():
    assert applySlot(PlinkoSlot(mode="multiply", value=2), 60_000) == 120_000
    assert applySlot(PlinkoSlot(mode="add", value=30), 60_000) == 90_000
    assert applySlot(PlinkoSlot(mode="add", value=-120), 60_000) == 0


def testDefaultBoardIsSlightlyGenerous():
    ev = expectedMs(defaultSlots(), 60_000) / 60_000
    assert 1.0 < ev < 1.1


def testRollAndPassThrough():
    drop = rollDrop(defaultSlots(), 60_000, random.Random(3))
    assert sum(drop["path"]) == drop["slotIndex"] and len(drop["path"]) == 8
    assert passThrough(60_000)["resultMs"] == 60_000


# events


def testTierNormalization():
    assert normalizeTier("1000") == "1"
    assert normalizeTier("Tier 3") == "3"
    assert normalizeTier("Prime") == "prime"
    assert normalizeTier("weird") == "1"


def testAliasesAccepted():
    event = InboundEvent.model_validate({"type": "GiftBomb", "username": "bob", "gifts": 20, "fromGiftBomb": "True"})
    assert event.type == "gift" and event.user == "bob" and event.count == 20 and event.fromBomb


def testSingleGiftsMergeIntoOneBatch():
    intake, cfg = EventIntake(), EventSettings(giftBatchWindowMs=1000)
    for i in range(5):
        status, units = intake.receive(InboundEvent(type="gift", user="Alice"), cfg, now=i * 100)
        assert status == "batched" and units == []
    assert intake.flushDue(now=1000) == []  # the window keeps extending
    ready = intake.flushDue(now=1500)
    assert len(ready) == 1 and ready[0]["count"] == 5


def testBombSuppressesPerRecipientEvents():
    intake, cfg = EventIntake(), EventSettings()
    status, units = intake.receive(InboundEvent(type="gift", user="Big", count=3), cfg, now=0)
    assert status == "accepted" and units[0]["count"] == 3
    statuses = [intake.receive(InboundEvent(type="gift", user="big"), cfg, now=10)[0] for _ in range(4)]
    assert statuses == ["suppressed", "suppressed", "suppressed", "batched"]


def testBombWindowExpires():
    intake, cfg = EventIntake(), EventSettings(bombSuppressSeconds=5, giftBatchWindowMs=0)
    intake.receive(InboundEvent(type="gift", user="big", count=3), cfg, now=0)
    assert intake.receive(InboundEvent(type="gift", user="big"), cfg, now=6000)[0] == "accepted"


def testDedupe():
    intake, cfg = EventIntake(), EventSettings()
    assert intake.receive(InboundEvent(id="abc"), cfg, 0)[0] == "accepted"
    assert intake.receive(InboundEvent(id="abc"), cfg, 1)[0] == "duplicate"


@pytest.mark.parametrize("event, cfg", [
    ({"type": "sub"}, {"secondsPerSub": 0}),
    ({"type": "sub"}, {"globalMultiplier": 0}),
    ({"type": "sub", "tier": "2000"}, {"tier2Multiplier": 0}),
    ({"type": "gift"}, {"secondsPerSub": 0}),  # one gift, which would wait in a batch and then drop nothing
    ({"type": "custom"}, {}),
])
def testAnEventWorthZeroSecondsIsNotCalledAccepted(event, cfg):
    assert EventIntake().receive(InboundEvent(**event), EventSettings(**cfg), now=0)[0] == "zero"


def testPlanDropsGroupedVsSplit():
    unit = {"type": "gift", "tier": "1", "count": 50, "seconds": None}
    assert planDrops(unit, EventSettings(secondsPerSub=60), True) == (True, [3_000_000])
    useBoard, parts = planDrops(unit, EventSettings(secondsPerSub=60, groupGiftBatches=False, maxBallsPerBatch=10), True)
    assert useBoard and len(parts) == 10 and sum(parts) == 3_000_000
    assert planDrops(unit, EventSettings(secondsPerSub=60), False) == (False, [3_000_000])


def testBaseMsUsesTierAndHappyHour():
    cfg = EventSettings(secondsPerSub=60, tier3Multiplier=5, globalMultiplier=2)
    assert baseMsFor({"type": "sub", "tier": "3", "count": 1}, cfg) == 600_000
    assert baseMsFor({"type": "custom", "seconds": 30, "count": 1, "tier": "1"}, cfg) == 60_000


# templates and outputs


def sampleEntry(**over):
    entry = {
        "dropId": "abc123", "user": 'Q"uote', "type": "gift", "tier": "1", "count": 5, "slotIndex": 2, "label": "1.5x",
        "color": "#3DDC97", "mode": "multiply", "slotValue": 1.5, "baseMs": 300_000, "resultMs": 450_000,
        "jackpot": False, "instant": False, "source": "api", "eventId": None, "ts": 1_800_000_000_000,
    }
    entry.update(over)
    return entry


def testPayloadNumbers():
    payload = buildPayload(sampleEntry())
    assert payload["resultSeconds"] == 450 and payload["bonusSeconds"] == 150 and payload["multiplier"] == 1.5


def testJsonTemplateEscapesText():
    values = templateValues(buildPayload(sampleEntry()))
    body = render('{"user":"{user}","seconds":{resultSeconds},"all":{json},"keep":"{nope}"}', values, "json")
    parsed = json.loads(body)
    assert parsed["user"] == 'Q"uote' and parsed["seconds"] == 450 and parsed["all"]["count"] == 5
    assert parsed["keep"] == "{nope}"


def testBuildRequestGetUrlEncodes():
    target = OutputTarget(method="GET", url="http://127.0.0.1:9/add?s={resultSeconds}&u={user}", sign=False)
    req = buildRequest(target, templateValues(buildPayload(sampleEntry(user="a b&c"))), "secret")
    assert req["url"] == "http://127.0.0.1:9/add?s=450&u=a%20b%26c" and req["body"] == b""


def testBuildRequestSignsBody():
    target = OutputTarget(url="http://x/hook", headers="Authorization: Bearer t\nX-Extra: 1")
    req = buildRequest(target, templateValues(buildPayload(sampleEntry())), "secret")
    assert req["headers"]["Authorization"] == "Bearer t" and req["headers"]["Content-Type"] == "application/json"
    assert req["headers"]["X-Plinkathon-Signature"] == sign("secret", req["body"])


def testOutputNamesMadeUnique():
    cfg = OutputSettings(targets=[OutputTarget(name="Timer"), OutputTarget(name="timer"), OutputTarget(name="Timer")])
    assert [t.name for t in cfg.targets] == ["Timer", "timer 2", "Timer 3"]


def testFormatClock():
    assert formatClock(150_000) == "2:30"
    assert formatClock(3_723_000) == "1:02:03"
    assert formatClock(-30_000) == "-0:30"


def testThemeFileMustBePlainName():
    messages = {
        "../x.css": "use a plain file name ending in .css, like neon.css",
        "a/b.css": "use a plain file name ending in .css, like neon.css",
        "x.js": "use a plain file name ending in .css, like neon.css",
        "NUL.css": "Windows reserves that name, so rename the file, like neon.css",
        "a" * 61 + ".css": "keep the file name to 64 characters or fewer",
    }
    for bad, message in messages.items():
        with pytest.raises(ValidationError) as caught:
            Settings.model_validate({"overlay": {"themeFile": bad}})
        assert caught.value.errors()[0]["msg"] == message, bad
    assert Settings.model_validate({"overlay": {"themeFile": " neon.css "}}).overlay.themeFile == "neon.css"


# widget presence


def testEntranceGatesTheFirstBall(tmp_path):
    clock = FakeClock()
    engine = Engine(tmp_path, clock=clock)
    anim = engine.settings.animation
    assert engine.presence == "hidden"
    engine.handleEvent(InboundEvent(type="sub", user="a"))
    engine.updatePresence()
    assert engine.presence == "entering"
    engine.launchReady()
    assert engine.queue[0]["state"] == "queued"  # no ball until the entrance is done
    clock.now += anim.entranceTotalMs()
    engine.updatePresence()
    assert engine.presence == "shown"


def testExitAfterHold(tmp_path):
    clock = FakeClock()
    engine = Engine(tmp_path, clock=clock)
    engine.presence = "shown"
    engine.lastActivityMs = clock.now
    clock.now += engine.settings.animation.holdAfterMs - 1
    engine.updatePresence()
    assert engine.presence == "shown"
    clock.now += 2
    engine.updatePresence()
    assert engine.presence == "exiting"
    clock.now += engine.settings.animation.exitTotalMs()
    engine.updatePresence()
    assert engine.presence == "hidden"


def testNewEventDuringExitComesBack(tmp_path):
    clock = FakeClock()
    engine = Engine(tmp_path, clock=clock)
    engine.presence, engine.presenceUntil = "exiting", clock.now + 400
    engine.handleEvent(InboundEvent(type="sub", user="late"))
    engine.updatePresence()
    assert engine.presence == "entering"


def testTurningAutoHideOffStillWaitsForTheEntrance(tmp_path):
    clock = FakeClock()
    engine = Engine(tmp_path, clock=clock)
    engine.settings.animation.autoHide = False  # saved while the widget is hidden
    engine.handleEvent(InboundEvent(type="sub", user="a"))
    engine.updatePresence()
    assert engine.presence == "entering"
    engine.launchReady()
    assert engine.queue[0]["state"] == "queued"  # viewers have not seen the board yet
    clock.now += engine.settings.animation.entranceTotalMs()
    engine.updatePresence()
    assert engine.presence == "shown"
    clock.now += engine.settings.animation.holdAfterMs * 10
    engine.queue.clear()
    engine.updatePresence()
    assert engine.presence == "shown"


def testQueueSurvivesRestart(tmp_path):
    engine = Engine(tmp_path)
    engine.handleEvent(InboundEvent(type="sub", user="a"))
    engine.queue[0]["state"] = "falling"
    engine.saveQueue()
    revived = Engine(tmp_path)
    assert len(revived.queue) == 1 and revived.queue[0]["state"] == "queued"
    assert revived.queue[0]["resultMs"] == engine.queue[0]["resultMs"]  # same result after a restart


def testBallsFromBeforeARestartWaitForTheEntranceOnAnAlwaysVisibleBoard(tmp_path):
    engine = Engine(tmp_path)
    engine.settings.animation.autoHide = False
    engine.updateSettings(engine.settings)
    assert Engine(tmp_path).presence == "shown"  # nothing waits, so nothing has to come in
    engine.handleEvent(InboundEvent(type="sub", user="a"))
    clock = FakeClock()
    revived = Engine(tmp_path, clock=clock)
    revived.tickOnce()
    assert revived.presence == "entering" and revived.queue[0]["state"] == "queued"


def testSchemaHasWidgetHints():
    defs = Settings.model_json_schema()["$defs"]
    assert defs["BoardSettings"]["properties"]["slots"]["widget"] == "slots"
    assert defs["OutputSettings"]["properties"]["targets"]["widget"] == "objectList"
    look = defs["LookSettings"]["properties"]
    for name in ("tickSound", "landSound", "jackpotSound"):
        assert look[name]["widget"] == "soundFile"


def testSoundFieldsFollowSoundVolumeInPairs():
    look = Settings.model_json_schema()["$defs"]["LookSettings"]["properties"]
    names = list(look)
    start = names.index("soundVolume")
    assert names[start + 1 : start + 7] == ["tickSound", "tickVolume", "landSound", "landVolume", "jackpotSound", "jackpotVolume"]
    assert look["tickSound"]["title"] == "Peg tick sound"
    assert look["landVolume"]["title"] == "Landing volume"
    assert look["jackpotSound"]["title"] == "Jackpot sound"
    assert "Share of Sound volume" in look["jackpotVolume"]["description"]


def testSoundDefaultsAndVolumeBounds():
    look = LookSettings()
    assert (look.tickSound, look.landSound, look.jackpotSound) == ("", "", "")
    assert (look.tickVolume, look.landVolume, look.jackpotVolume) == (100, 100, 100)
    for field in ("tickVolume", "landVolume", "jackpotVolume"):
        for bad in (101, -1):
            with pytest.raises(ValidationError):
                LookSettings(**{field: bad})
        assert getattr(LookSettings(**{field: 0}), field) == 0


def testSlotEffectDefaults():
    slot = PlinkoSlot()
    assert (slot.landSound, slot.confetti, slot.floaterColor) == ("", "auto", "")
    assert all(s.landSound == "" and s.confetti == "auto" and s.floaterColor == "" for s in defaultSlots())
    assert len(defaultSlots()) == 9 and defaultSlots()[0].label == "5x"


def testSlotConfettiChoicesAndLabels():
    for choice in ("auto", "on", "off"):
        assert PlinkoSlot(confetti=choice).confetti == choice
    with pytest.raises(ValidationError):
        PlinkoSlot(confetti="maybe")
    props = Settings.model_json_schema()["$defs"]["PlinkoSlot"]["properties"]
    assert props["confetti"]["enumLabels"] == {"auto": "Auto (jackpots only)", "on": "Always", "off": "Never"}
    assert props["landSound"]["widget"] == "soundFile"
    assert props["floaterColor"]["widget"] == "color"


@pytest.mark.parametrize("good", ["", "#FFF", "#abcd", "#ff5d8f", "#FF5D8F80", "red", "rebeccapurple", "  red  "])
def testFloaterColorAcceptsHexAndWords(good):
    assert PlinkoSlot(floaterColor=good).floaterColor == good.strip()


@pytest.mark.parametrize("bad", ["url(x)", "#12", "#12345", "rgb(1,2,3)", "red;x", "a" * 21, "#gggggg", "re d"])
def testFloaterColorRefusesEverythingElse(bad):
    with pytest.raises(ValidationError) as caught:
        PlinkoSlot(floaterColor=bad)
    assert caught.value.errors()[0]["msg"] == "use a color like #FF5D8F or a color name, or leave it empty"


def testConfettiToggleNotesTheSlotOverride():
    props = Settings.model_json_schema()["$defs"]["AnimationSettings"]["properties"]
    assert props["confetti"]["description"] == "Slots set to Always or Never in the slot table override this."


def testProblemMessageNamesWhatToChange():
    assert problemMessage("plain", ".css", "neon.css") == "use a plain file name ending in .css, like neon.css"
    assert problemMessage("reserved", ".css", "neon.css") == "Windows reserves that name, so rename the file, like neon.css"
    assert problemMessage("long", ".css", "neon.css") == "keep the file name to 64 characters or fewer"
