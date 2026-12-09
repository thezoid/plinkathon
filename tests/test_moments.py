# SPDX-License-Identifier: AGPL-3.0-or-later
"""The server's choice of entrance sequence, its holds and its announcements, driven by a fake clock."""

import asyncio
import json

from conftest import FakeClock

from plinkathon.config import AnimationSettings, Settings, TextSettings
from plinkathon.engine import Engine
from plinkathon.events import InboundEvent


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
    assert engine.presenceSequence == "big"
    assert engine.presenceUntil == start + engine.settings.animation.entranceTotalMs("big")
    assert engine.queue[0]["big"] is True and engine.queue[0]["unitCount"] == 10
    clock.now = engine.presenceUntil - 1
    engine.updatePresence()
    engine.launchReady()
    assert engine.presence == "entering" and engine.queue[0]["state"] == "queued"
    clock.now = engine.presenceUntil
    engine.updatePresence()
    assert engine.presence == "shown"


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


def testAlwaysOnBoardHoldsABigBallTheSameWay(tmp_path):
    engine, clock = bigEngine(tmp_path, autoHide=False, **quick)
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
