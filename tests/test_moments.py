# SPDX-License-Identifier: AGPL-3.0-or-later
"""The server's choice of entrance sequence, its holds and its announcements, driven by a fake clock."""

import asyncio
import json

from conftest import FakeClock

from plinkathon.config import AnimationSettings
from plinkathon.engine import Engine
from plinkathon.events import InboundEvent


def bigEngine(tmp_path, threshold=10, **animation):
    clock = FakeClock()
    engine = Engine(tmp_path, clock=clock)
    for name, value in {"bigEventAt": threshold, **animation}.items():
        setattr(engine.settings.animation, name, value)
    engine.sent = []
    engine.broadcast = engine.sent.append
    return engine, clock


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
