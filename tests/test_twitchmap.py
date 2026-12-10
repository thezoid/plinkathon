# SPDX-License-Identifier: AGPL-3.0-or-later
"""Every documented Twitch sub, resub and gift payload maps to the event the board expects. Pure: no network, no clock."""

import json
from pathlib import Path

from plinkathon.engine import Engine
from plinkathon.twitchmap import TwitchMapper, mapNotification

fixtures = Path(__file__).parent / "fixtures" / "twitch"


def loadFixture(name: str) -> dict:
    return json.loads((fixtures / f"{name}.json").read_text(encoding="utf-8"))


def mapFixture(name: str, **changes):
    envelope = loadFixture(name)
    event = {**envelope["payload"]["event"], **changes}
    return mapNotification(envelope["metadata"]["subscription_type"], event, envelope["metadata"]["message_id"])


def testSubscribeMapsToSub():
    mapped = mapFixture("subscribe")
    assert (mapped.type, mapped.user, mapped.tier, mapped.source) == ("sub", "Fixture_Viewer", "1", "twitch")
    assert mapped.id == "twitch:fixture-message-01"


def testTiersMapToOneTwoThree():
    assert [mapFixture("subscribe", tier=t).tier for t in ("1000", "2000", "3000")] == ["1", "2", "3"]


def testRecipientSubscribeMapsToNothing():
    assert mapFixture("subscribeRecipient") is None


def testResubKeepsTheSharedMessage():
    mapped = mapFixture("resub")
    assert (mapped.type, mapped.user, mapped.message) == ("resub", "Fixture_Viewer", "Fixture resub message")


def testResubWithoutAMessageHasNone():
    mapped = mapFixture("resubEmpty")
    assert mapped.type == "resub" and mapped.message is None and mapped.tier == "2"


def testGiftOfFiveIsOneBomb():
    mapped = mapFixture("gift")
    assert (mapped.type, mapped.user, mapped.count, mapped.fromBomb) == ("gift", "Fixture_Gifter", 5, True)


def testSingleGiftIsNotABomb():
    mapped = mapFixture("giftSingle")
    assert mapped.count == 1 and mapped.fromBomb is False


def testAnonymousGiftIsNamedAnonymous():
    mapped = mapFixture("giftAnonymous")
    assert mapped.user == "anonymous" and mapped.count == 3


def testGiftCountComesFromTotalNeverFromTheMonthsField():
    mapped = mapFixture("giftMatching")
    assert mapped.count == 12


def testHugeTotalIsCappedAndZeroIsDropped():
    assert mapFixture("gift", total=20000).count == 10000
    assert mapFixture("gift", total=0) is None


def testMalformedPayloadsMapToNothing():
    cases = [
        mapNotification("channel.subscribe", {"is_gift": False, "user_name": "x"}, "m"),  # no tier
        mapNotification("channel.subscription.message", {"user_name": "x", "tier": "1000", "message": "text"}, "m"),
        mapNotification("channel.subscription.gift", {"user_name": "x", "tier": "1000", "total": "many", "is_anonymous": False}, "m"),
        mapNotification("channel.subscribe", "not an object", "m"),
        mapNotification("channel.subscribe", {"is_gift": False, "user_name": None, "tier": "1000"}, "m"),
        mapNotification("channel.follow", {"user_name": "x"}, "m"),
    ]
    assert cases == [None] * len(cases)


# the same viewer reported twice by Twitch (layer 2)


def feedFixture(engine: Engine, mapper: TwitchMapper, name: str, messageId: str, now: int = 1000, **changes) -> None:
    envelope = loadFixture(name)
    event = {**envelope["payload"]["event"], **changes}
    mapped = mapper.interpret(envelope["metadata"]["subscription_type"], event, messageId, now)
    if mapped is not None:
        engine.handleEvent(mapped)


def testSubscribeThenMessageIsOneBall(tmp_path):
    engine = Engine(tmp_path)
    mapper = TwitchMapper(lambda: engine.settings)
    feedFixture(engine, mapper, "subscribe", "m1")
    feedFixture(engine, mapper, "resub", "m2", now=1500)
    assert len(engine.queue) == 1


def testMessageThenSubscribeIsOneBall(tmp_path):
    engine = Engine(tmp_path)
    mapper = TwitchMapper(lambda: engine.settings)
    feedFixture(engine, mapper, "resub", "m1")
    feedFixture(engine, mapper, "subscribe", "m2", now=1500)
    assert len(engine.queue) == 1


def testReturningSubscriberStillCountsOnceWhenResubsDropNoBall(tmp_path):
    engine = Engine(tmp_path)
    engine.settings.events.resubsCount = False
    mapper = TwitchMapper(lambda: engine.settings)
    feedFixture(engine, mapper, "resub", "m1")
    feedFixture(engine, mapper, "subscribe", "m2", now=1500)
    assert len(engine.queue) == 1
