# SPDX-License-Identifier: AGPL-3.0-or-later
"""The server's choice of entrance sequence, its holds and its announcements, driven by a fake clock."""

import asyncio
import json
import random

from conftest import FakeClock

from plinkathon.config import AnimationSettings, Settings, TextSettings
from plinkathon.engine import Engine
from plinkathon.events import InboundEvent
from plinkathon.moments import attractMessage, ghostDue, ghostLandMarginMs


def bigEngine(tmp_path, threshold=10, **animation):
    clock = FakeClock()
    engine = Engine(tmp_path, clock=clock)
    for name, value in {"bigEventAt": threshold, **animation}.items():
        setattr(engine.settings.animation, name, value)
    engine.settings.board.dropSpacingMs = 0  # so every ball behind a released one goes in the same tick
    engine.sent, engine.sentAt = [], []

    def record(message):
        engine.sent.append(message)
        engine.sentAt.append(clock.now)

    engine.broadcast = record
    return engine, clock


def runTicks(engine, clock, ms, stepMs=100):
    """Advance the fake clock and tick the engine inside a loop, with balls that never land."""

    async def hover(drop, durationMs):
        try:
            await asyncio.sleep(3600)
        finally:
            engine.inFlight.pop(drop["dropId"], None)

    async def run():
        engine.fly = hover
        for _ in range(ms // stepMs):
            clock.now += stepMs
            engine.tickOnce()
            await asyncio.sleep(0)  # let a launched ball's task start, so it can be cancelled cleanly below
        tasks = list(engine.inFlight.values())
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)

    asyncio.run(run())


def timesOf(engine, kind):
    return [at for at, m in zip(engine.sentAt, engine.sent) if m["type"] == kind]


def gift(engine, count, user="a"):
    engine.handleEvent(InboundEvent(type="gift", user=user, count=count))


def widgetMessages(engine):
    return [m for m in engine.sent if m["type"] == "widget"]


# the settings side


def testBigFieldsFollowBeatMsWithDefaults():
    names = list(AnimationSettings.model_json_schema()["properties"])
    start = names.index("beatMs")
    assert names[start + 1 : start + 6] == ["bigEventAt", "bigEnterEffect", "bigEnterDurationMs", "bigEnterEasing", "bigBeatMs"]
    anim = AnimationSettings()
    assert (anim.bigEventAt, anim.bigEnterEffect, anim.bigEnterDurationMs, anim.bigEnterEasing, anim.bigBeatMs) == (0, "zoom", 1200, "bounce", 1500)


def testSequenceReadsTheFieldsOfItsName():
    anim = AnimationSettings()
    assert anim.sequence("normal") == {"effect": "pop", "durationMs": 650, "easing": "bounce", "beatMs": 250}
    assert anim.sequence("big") == {"effect": "zoom", "durationMs": 1200, "easing": "bounce", "beatMs": 1500}
    assert anim.sequence() == anim.sequence("normal")


def testEntranceTotalsForBothSequences():
    anim = AnimationSettings()
    assert anim.entranceTotalMs() == 650 + 120 + 250
    assert anim.entranceTotalMs("big") == 1200 + 120 + 1500
    anim.reduceMotion = True
    assert anim.entranceTotalMs() == min(650, 300) + 250
    assert anim.entranceTotalMs("big") == min(1200, 300) + 1500


# the choice at the entering transition


def testBigGiftOpensTheBigEntranceAndTheBallWaitsForAllOfIt(tmp_path):
    engine, clock = bigEngine(tmp_path)
    gift(engine, 10)
    start = clock.now
    engine.updatePresence()
    assert widgetMessages(engine)[-1] == {"type": "widget", "state": "enter", "sequence": "big"}
    assert engine.presenceUntil == start + engine.settings.animation.entranceTotalMs("big")
    assert engine.queue[0]["big"] is True and engine.queue[0]["unitCount"] == 10
    clock.now = engine.presenceUntil - 1
    engine.updatePresence()
    engine.launchReady()
    assert engine.presence == "entering" and engine.queue[0]["state"] == "queued"
    clock.now = engine.presenceUntil
    engine.updatePresence()
    assert engine.presence == "shown"


def testBigGiftBehindANormalBallKeepsTheNormalEntranceAndIsAnnouncedWhenItIsNext(tmp_path):
    engine, clock = bigEngine(tmp_path, **quick)
    engine.handleEvent(InboundEvent(type="sub", user="ahead"))
    gift(engine, 10)
    runTicks(engine, clock, 100)
    assert widgetMessages(engine)[-1] == {"type": "widget", "state": "enter", "sequence": "normal"}
    assert engine.holds == {}
    until = engine.presenceUntil
    runTicks(engine, clock, until - clock.now + 2000)
    assert timesOf(engine, "drop")[0] == until
    assert timesOf(engine, "moment") == [until]  # announced when the big ball reaches the front, not at the end of an entrance meant for it
    assert timesOf(engine, "drop")[1] == until + 1500


def testSmallerGiftGetsTheNormalSequenceAndWait(tmp_path):
    engine, clock = bigEngine(tmp_path)
    gift(engine, 9)
    engine.updatePresence()
    assert widgetMessages(engine)[-1] == {"type": "widget", "state": "enter", "sequence": "normal"}
    assert engine.presenceUntil == clock.now + engine.settings.animation.entranceTotalMs()
    assert "big" not in engine.queue[0] and "unitCount" not in engine.queue[0]


def testBigMarkSurvivesARestart(tmp_path):
    engine, clock = bigEngine(tmp_path)
    gift(engine, 10)
    saved = json.loads((tmp_path / "queue.json").read_text(encoding="utf-8"))
    assert saved[0]["big"] is True and saved[0]["unitCount"] == 10
    revived = Engine(tmp_path, clock=clock)
    revived.settings.animation.bigEventAt = 10
    revived.broadcast = sent = []
    revived.broadcast = sent.append
    revived.updatePresence()
    assert sent[-1] == {"type": "widget", "state": "enter", "sequence": "big"}


# the settings that go with the banner

emptyBigEnter = "Big entrance is set to Custom keyframes, so add keyframes here or pick another big entrance."


def testIncomingTextDefaultAndPlace():
    props = TextSettings.model_json_schema()["properties"]
    names = list(props)
    assert names[names.index("jackpotText") + 1] == "incomingText"
    assert props["incomingText"]["title"] == "Incoming banner"
    assert props["incomingText"]["default"] == "Incoming: {user} gifted {count}"
    assert props["incomingText"]["description"] == "Shown during a big moment's pause. Leave it empty for no banner."


def testBigEntranceCustomWithNoKeyframesIsRefusedOnSave(client):
    response = client.put("/api/settings", headers=client.authHeaders, json={"animation": {"bigEnterEffect": "custom", "customEnterKeyframes": ""}})
    assert response.status_code == 422
    assert response.json()["detail"][0]["msg"] == emptyBigEnter


def testBigEntranceCustomWithNoKeyframesOnDiskFallsBackToFade(tmp_path):
    settings = Settings().model_dump()
    settings["animation"]["bigEnterEffect"] = "custom"
    (tmp_path / "settings.json").write_text(json.dumps(settings), encoding="utf-8")
    assert Engine(tmp_path).settings.animation.bigEnterEffect == "fade"


# the pause and the announcement

quick = {"bigEnterDurationMs": 1000, "staggerMs": 0, "bigBeatMs": 1500}


def testBigEntrancePausesInsideItsOwnTimeAndAnnouncesOnce(tmp_path):
    engine, clock = bigEngine(tmp_path, **quick)
    gift(engine, 10)
    runTicks(engine, clock, 100)
    until = engine.presenceUntil
    runTicks(engine, clock, until - clock.now + 200)
    assert timesOf(engine, "moment") == [until - 1500]
    assert timesOf(engine, "drop") == [until]  # the pause is not added a second time
    moment = next(m for m in engine.sent if m["type"] == "moment")
    assert moment["durationMs"] == 1500
    assert [m["type"] for m in engine.sent if m["type"] in ("widget", "moment", "drop")][:3] == ["widget", "moment", "drop"]
    assert engine.holds == {}


def testBigGiftWhileShownHoldsItselfAndTheBallsBehindIt(tmp_path):
    engine, clock = bigEngine(tmp_path, **quick)
    engine.presence = "shown"
    gift(engine, 10)
    engine.handleEvent(InboundEvent(type="sub", user="behind"))
    runTicks(engine, clock, 100)
    start = clock.now
    assert timesOf(engine, "moment") == [start]
    runTicks(engine, clock, 1300)
    assert timesOf(engine, "drop") == []
    runTicks(engine, clock, 200)
    assert timesOf(engine, "drop") == [start + 1500, start + 1500]
    users = [m["drop"]["user"] for m in engine.sent if m["type"] == "drop"]
    assert users == ["a", "behind"]
    assert len(timesOf(engine, "moment")) == 1


def testBigBallBehindANormalBallIsHeldWithNoSpacingBetweenBalls(tmp_path):
    engine, clock = bigEngine(tmp_path, **quick)
    engine.presence = "shown"
    engine.handleEvent(InboundEvent(type="sub", user="ahead"))
    gift(engine, 10)
    runTicks(engine, clock, 300)
    start = timesOf(engine, "drop")[0]
    assert timesOf(engine, "drop") == [start]  # only the normal ball goes out
    assert timesOf(engine, "moment") == [start]
    runTicks(engine, clock, 1100)
    assert timesOf(engine, "drop") == [start]
    runTicks(engine, clock, 200)
    assert timesOf(engine, "drop") == [start, start + 1500]
    assert [m["drop"]["user"] for m in engine.sent if m["type"] == "drop"] == ["ahead", "a"]
    assert len(timesOf(engine, "moment")) == 1


def testAlwaysOnBoardHoldsABigBallTheSameWay(tmp_path):
    engine, clock = bigEngine(tmp_path, autoHide=False, **quick)
    engine.presence = "shown"  # as it is when the app starts with auto-hide off
    gift(engine, 10)
    runTicks(engine, clock, 100)
    start = clock.now
    assert timesOf(engine, "moment") == [start]
    runTicks(engine, clock, 1500)
    assert timesOf(engine, "drop") == [start + 1500]


def testSplitBatchOpensOneMomentCarryingTheWholeBatch(tmp_path):
    engine, clock = bigEngine(tmp_path, **quick)
    engine.settings.events.groupGiftBatches = False
    engine.settings.events.maxBallsPerBatch = 4
    gift(engine, 20)
    assert [d.get("big") for d in engine.queue] == [True, None, None, None]
    assert engine.queue[0]["count"] == 5
    runTicks(engine, clock, 100 + 2500 + 1000)
    moments = [m for m in engine.sent if m["type"] == "moment"]
    assert len(moments) == 1 and moments[0]["drop"]["count"] == 20
    assert len(timesOf(engine, "drop")) == 4


def testMomentMessageHoldsPublicFieldsOnly(tmp_path):
    engine, clock = bigEngine(tmp_path, **quick)
    gift(engine, 10)
    runTicks(engine, clock, 100 + 1500)
    moment = next(m for m in engine.sent if m["type"] == "moment")
    assert set(moment) == {"type", "kind", "durationMs", "drop"} and moment["kind"] == "incoming"
    assert set(moment["drop"]) == {"dropId", "user", "type", "tier", "count"}
    assert moment["drop"]["user"] == "a" and moment["drop"]["count"] == 10


def testHoldsForBallsNoLongerQueuedAreDropped(tmp_path):
    engine, clock = bigEngine(tmp_path, **quick)
    engine.presence = "shown"
    gift(engine, 10)
    runTicks(engine, clock, 100)
    assert len(engine.holds) == 1
    engine.queue = []
    runTicks(engine, clock, 100)
    assert engine.holds == {}


# what stays normal

def momentsSent(engine):
    return [m for m in engine.sent if m["type"] == "moment"]


def testBoardOffAndFullQueueSettleInstantlyWithNoMoment(tmp_path):
    engine, clock = bigEngine(tmp_path)
    engine.settings.board.enabled = False
    gift(engine, 50)
    assert engine.queue == [] and engine.recent[0]["instant"] is True
    engine.settings.board.enabled = True
    engine.settings.board.maxQueuedBalls = 0
    gift(engine, 50, user="b")
    assert engine.queue == [] and engine.recent[0]["instant"] is True
    runTicks(engine, clock, 3000)
    assert momentsSent(engine) == []
    assert all(m.get("sequence") != "big" for m in widgetMessages(engine))


def testCustomEventNeverCountsAsBig(tmp_path):
    engine, clock = bigEngine(tmp_path, threshold=10)
    engine.settings.events.customEventsDrop = True
    engine.handleEvent(InboundEvent(type="custom", user="c", count=50, seconds=60))
    assert len(engine.queue) == 1 and "big" not in engine.queue[0]
    engine.updatePresence()
    assert widgetMessages(engine)[-1]["sequence"] == "normal"


def testThresholdOffMeansNormalForAnySize(tmp_path):
    engine, clock = bigEngine(tmp_path, threshold=10)
    engine.settings.animation.bigEventAt = 0
    gift(engine, 50)
    assert "big" not in engine.queue[0]
    engine.updatePresence()
    assert widgetMessages(engine)[-1]["sequence"] == "normal"


def testQueueFileWithoutTheBigKeyLoadsAsNormalDrops(tmp_path):
    engine, clock = bigEngine(tmp_path, threshold=0)
    gift(engine, 3)
    saved = json.loads((tmp_path / "queue.json").read_text(encoding="utf-8"))
    assert "big" not in saved[0]
    revived = Engine(tmp_path, clock=clock)
    revived.settings.animation.bigEventAt = 10
    revived.broadcast = sent = []
    revived.broadcast = sent.append
    revived.updatePresence()
    assert sent[-1] == {"type": "widget", "state": "enter", "sequence": "normal"}


def testExitInterruptedByABigEventReentersWithTheBigSequence(tmp_path):
    engine, clock = bigEngine(tmp_path)
    engine.presence, engine.presenceUntil = "exiting", clock.now + 400
    gift(engine, 10)
    engine.updatePresence()
    assert engine.presence == "entering"
    assert widgetMessages(engine)[-1] == {"type": "widget", "state": "enter", "sequence": "big"}


def testPeekWithAnEmptyQueueIsNormal(tmp_path):
    engine, clock = bigEngine(tmp_path)
    engine.peek(5)
    assert widgetMessages(engine)[-1] == {"type": "widget", "state": "enter", "sequence": "normal"}


def testEmptyBannerTextStillPausesAndAnnounces(tmp_path):
    engine, clock = bigEngine(tmp_path, **quick)
    engine.settings.text.incomingText = ""
    gift(engine, 10)
    runTicks(engine, clock, 100)
    until = engine.presenceUntil
    runTicks(engine, clock, until - clock.now + 100)
    assert timesOf(engine, "moment") == [until - 1500] and timesOf(engine, "drop") == [until]


def testReduceMotionShortensBothSequencesTheSameWay(tmp_path):
    engine, clock = bigEngine(tmp_path, reduceMotion=True)
    gift(engine, 10)
    engine.updatePresence()
    assert engine.presenceUntil == clock.now + min(1200, 300) + 1500
    clock.now = engine.presenceUntil - 1
    engine.updatePresence()
    engine.launchReady()
    assert engine.presence == "entering" and engine.queue[0]["state"] == "queued"


def testRestartReplaysTheBigMomentWithItsHold(tmp_path):
    engine, clock = bigEngine(tmp_path, **quick)
    gift(engine, 10)
    revived = Engine(tmp_path, clock=clock)
    revived.settings.animation.bigEventAt = 10
    for name, value in quick.items():
        setattr(revived.settings.animation, name, value)
    revived.settings.board.dropSpacingMs = 0
    revived.sent, revived.sentAt = [], []
    revived.broadcast = revived.sent.append
    runTicks(revived, clock, 100)
    assert widgetMessages(revived)[-1]["sequence"] == "big" and len(revived.holds) == 1
    runTicks(revived, clock, revived.presenceUntil - clock.now)
    assert [m["type"] for m in revived.sent if m["type"] in ("moment", "drop")] == ["moment", "drop"]


# ghost balls: the server sends a path now and then, and changes nothing else


def ghostEngine(tmp_path, dropMs=1500, **animation):
    """Ghost balls on, auto-hide off, a landing just now; every call that could count is a spy."""
    engine, clock = bigEngine(tmp_path, threshold=0, **{"ghostBalls": True, "autoHide": False, "ghostEveryMs": 2000, **animation})
    engine.settings.board.dropDurationMs = dropMs
    engine.presence = "shown"
    engine.lastActivityMs = clock.now
    engine.calls = []
    for name in ("dispatch", "notifyObs", "writeLog"):
        setattr(engine, name, lambda *args, _name=name, **kwargs: engine.calls.append(_name))
    return engine, clock


def attracts(engine):
    return [m for m in engine.sent if m["type"] == "attract"]


def firstExit(tmp_path, ghostBalls, dropMs=1500, **animation):
    """Run an idle shown widget with auto-hide on until it starts to exit. Returns the tick time and the ghosts sent on the way."""
    engine, clock = ghostEngine(tmp_path, dropMs, **{**animation, "autoHide": True, "ghostBalls": ghostBalls})
    engine.presence = "shown"
    for _ in range(300):
        runTicks(engine, clock, 100)
        if engine.presence == "exiting":
            break
    return timesOf(engine, "widget")[-1], timesOf(engine, "attract")


def testGhostBallsAreOffByDefault(tmp_path):
    engine, clock = ghostEngine(tmp_path, ghostBalls=False)
    runTicks(engine, clock, 60000)
    assert attracts(engine) == [] and AnimationSettings().ghostBalls is False


def testFirstGhostComesAfterTheIntervalAndTheNextOneAfterItLands(tmp_path):
    engine, clock = ghostEngine(tmp_path)
    start = clock.now
    runTicks(engine, clock, 12000)
    times = timesOf(engine, "attract")
    assert times[0] == start + 2000
    assert [b - a for a, b in zip(times, times[1:])] == [1500 + 2000] * (len(times) - 1) and len(times) >= 3


def testAttractMessageHoldsOnlyTheFieldsOfAPath(tmp_path):
    slots = Settings().board.slots
    for _ in range(50):
        message = attractMessage(slots, 1500)
        assert set(message) == {"type", "path", "slotIndex", "slotCount", "durationMs"}
        assert message["type"] == "attract" and message["slotCount"] == len(slots) and message["durationMs"] == 1500
        assert len(message["path"]) == len(slots) - 1 and sum(message["path"]) == message["slotIndex"] < len(slots)


def testAttractFollowsTheSlotWeights():
    slots = [slot.model_copy(update={"weight": 0 if i % 2 else 1}) for i, slot in enumerate(Settings().board.slots)]
    rng = random.Random(7)
    picked = {attractMessage(slots, 1500, rng)["slotIndex"] for _ in range(500)}
    assert picked and all(i % 2 == 0 for i in picked)


def testGhostsChangeNothingThatCounts(tmp_path):
    engine, clock = ghostEngine(tmp_path)
    engine.stats["drops"] = 4
    before = (engine.lastActivityMs, engine.lastLaunchMs, engine.presence, engine.presenceUntil, list(engine.recent), dict(engine.stats), list(engine.queue))
    runTicks(engine, clock, 30000)
    after = (engine.lastActivityMs, engine.lastLaunchMs, engine.presence, engine.presenceUntil, list(engine.recent), dict(engine.stats), list(engine.queue))
    assert len(attracts(engine)) >= 6 and before == after and engine.calls == []
    assert {m["type"] for m in engine.sent} <= {"widget", "attract"}


def testNoGhostWhenSomethingBlocksIt(tmp_path):
    engine, clock = ghostEngine(tmp_path)
    clock.now += 10000
    engine.presence = "shown"
    assert ghostDue(engine, clock.now)
    for presence in ("hidden", "entering", "exiting"):
        engine.presence = presence
        assert not ghostDue(engine, clock.now), presence
    engine.presence = "shown"
    engine.inFlight["x"] = object()
    assert not ghostDue(engine, clock.now)
    engine.inFlight.clear()
    engine.queue.append({"dropId": "q", "state": "queued"})
    assert not ghostDue(engine, clock.now)
    engine.queue.clear()
    for name, value in (("reduceMotion", True),):
        setattr(engine.settings.animation, name, value)
        assert not ghostDue(engine, clock.now)
        setattr(engine.settings.animation, name, False)
    engine.settings.board.enabled = False
    assert not ghostDue(engine, clock.now)


def testAHiddenWidgetNeverGetsAGhost(tmp_path):
    engine, clock = ghostEngine(tmp_path, autoHide=True)
    engine.presence = "hidden"
    engine.lastActivityMs = 0
    runTicks(engine, clock, 30000)
    assert engine.presence == "hidden" and attracts(engine) == []


def testAutoHideDefaultsGetNoGhostAndTheSameExit(tmp_path):
    withGhosts = firstExit(tmp_path, True, dropMs=3500, holdAfterMs=3500)
    without = firstExit(tmp_path / "off", False, dropMs=3500, holdAfterMs=3500)
    assert withGhosts == without and withGhosts[1] == []


def testAutoHideWithALongHoldGetsGhostsThatLandBeforeTheExit(tmp_path):
    engine, clock = ghostEngine(tmp_path, autoHide=True, holdAfterMs=20000)
    engine.presence = "shown"
    start = clock.now
    runTicks(engine, clock, 25000)
    times = timesOf(engine, "attract")
    assert len(times) >= 3 and all(at + 1500 + ghostLandMarginMs <= start + 20000 for at in times)
    off = firstExit(tmp_path / "off", False, holdAfterMs=20000)
    on = firstExit(tmp_path / "on", True, holdAfterMs=20000)
    assert on[0] == off[0] and on[1]


def testPeekWidensTheGhostWindowTheSameWay(tmp_path):
    def run(path, ghostBalls):
        engine, clock = ghostEngine(path, autoHide=True, ghostBalls=ghostBalls, holdAfterMs=0)
        engine.lastActivityMs = 0
        engine.presence = "hidden"
        engine.peek(12)
        runTicks(engine, clock, 20000)
        return engine.peekUntil, timesOf(engine, "widget")[-1], timesOf(engine, "attract")

    until, exitAt, times = run(tmp_path / "on", True)
    assert times and all(at + 1500 + ghostLandMarginMs <= until for at in times)
    assert (until, exitAt) == run(tmp_path / "off", False)[:2]


def testASubDuringAGhostLaunchesAtTheSameTickAsWithoutGhosts(tmp_path):
    def launchTime(path, ghostBalls):
        engine, clock = ghostEngine(path, ghostBalls=ghostBalls)
        runTicks(engine, clock, 2500)
        engine.handleEvent(InboundEvent(type="sub", user="viewer", count=1))
        runTicks(engine, clock, 500)
        return timesOf(engine, "drop"), len(attracts(engine))

    with_ghost, ghosts = launchTime(tmp_path / "on", True)
    without, none = launchTime(tmp_path / "off", False)
    assert ghosts == 1 and none == 0 and with_ghost == without and len(with_ghost) == 1


def testAClockSetBackChangesNoWait(tmp_path):
    """Windows corrects its clock now and then. A gift batch, an entrance and the gap between balls keep their length."""

    def ticksToTheBalls(path, stepBackMs):
        engine, clock = bigEngine(path)
        engine.settings.events.giftBatchWindowMs = 2000
        engine.settings.board.dropSpacingMs = 1500
        clock.now += 50_000_000
        seen = []
        gift(engine, 1)
        for ms in (1000, 1500, 800, 3000):  # in the batch window, in the entrance, between the two balls
            runTicks(engine, clock, ms)
            seen.append([m["type"] for m in engine.sent if m["type"] in ("widget", "drop")])
            if len(seen) == 1:
                engine.handleEvent(InboundEvent(type="sub", user="next"))
            engine.sent.clear()
            clock.now -= stepBackMs
        return seen

    normal = ticksToTheBalls(tmp_path / "steady", 0)
    assert sum(kinds.count("drop") for kinds in normal) == 2
    assert ticksToTheBalls(tmp_path / "corrected", 3_600_000) == normal
