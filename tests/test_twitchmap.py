# SPDX-License-Identifier: AGPL-3.0-or-later
"""Every documented Twitch sub, resub and gift payload maps to the event the board expects. Pure: no network, no clock."""

import json
from pathlib import Path

import pytest

from plinkathon.config import EventSettings, Settings, TwitchSettings
from plinkathon.engine import Engine
from plinkathon.events import EventIntake
from plinkathon.twitchmap import SubMemory, TwitchMapper, mapNotification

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


# the decision table: upgrades and paid switches follow the opt-in switches, inside the window only

secondsMs = 1000
upgradeOn = TwitchSettings(extraBallOnTierUpgrade=True)
paidOn = TwitchSettings(extraBallOnPaidSwitch=True)
bothOff = TwitchSettings()


def admitAll(steps: list[tuple[str, str, int]], switches: TwitchSettings, countsMessages: bool = True) -> list[bool]:
    """Runs (kind, tier, seconds) steps for one viewer and returns what each one decided."""
    memory = SubMemory()
    return [memory.admit(kind, "4242", tier, secs * secondsMs, switches, countsMessages) for kind, tier, secs in steps]


@pytest.mark.parametrize(
    ("switches", "second"),
    [(bothOff, False), (paidOn, False), (upgradeOn, True)],
)
def testTierUpgradeNeedsItsSwitch(switches, second):
    assert admitAll([("paid", "1", 0), ("paid", "2", 30)], switches) == [True, second]


@pytest.mark.parametrize(("switches", "second"), [(bothOff, False), (upgradeOn, False), (paidOn, True)])
def testPaidThenPaidAtTheSameTierNeedsThePaidSwitch(switches, second):
    assert admitAll([("paid", "1", 0), ("paid", "1", 30)], switches) == [True, second]


@pytest.mark.parametrize(("switches", "second"), [(bothOff, False), (upgradeOn, False), (paidOn, True)])
def testGiftedSubTurningPaidNeedsThePaidSwitch(switches, second):
    assert admitAll([("giftRecipient", "1", 0), ("paid", "1", 30)], switches) == [False, second]


@pytest.mark.parametrize(("switches", "second"), [(bothOff, False), (upgradeOn, True), (paidOn, True)])
def testGiftedSubUpgradingAtTheSameTimeNeedsEitherSwitch(switches, second):
    assert admitAll([("giftRecipient", "1", 0), ("paid", "2", 30)], switches) == [False, second]


@pytest.mark.parametrize("switches", [bothOff, upgradeOn, paidOn, TwitchSettings(extraBallOnTierUpgrade=True, extraBallOnPaidSwitch=True)])
def testLowerTierAfterAHigherOneNeverDropsABall(switches):
    assert admitAll([("paid", "2", 0), ("paid", "1", 30)], switches) == [True, False]


def testMessageThenSubscribeAtAHigherTierFollowsTheUpgradeRule():
    steps = [("message", "1", 0), ("paid", "2", 5)]
    assert admitAll(steps, bothOff) == [True, False]
    assert admitAll(steps, upgradeOn) == [True, True]


def testAMessageNeverAddsABallInsideTheWindow():
    on = TwitchSettings(extraBallOnTierUpgrade=True, extraBallOnPaidSwitch=True)
    assert admitAll([("paid", "1", 0), ("message", "1", 5)], on) == [True, False]
    assert admitAll([("giftRecipient", "1", 0), ("message", "1", 5)], on) == [False, False]


def testSubscribeHalfCountsOnceWhenResubsDropNoBall():
    assert admitAll([("message", "1", 0), ("paid", "1", 5)], bothOff, countsMessages=False) == [False, True]


def testOutsideTheWindowItCountsAsANewSub():
    assert admitAll([("paid", "1", 0), ("paid", "1", 601)], bothOff) == [True, True]
    assert admitAll([("paid", "1", 0), ("paid", "2", 601)], bothOff) == [True, True]


def testRecordKeepsTheHighestTier():
    on = TwitchSettings(extraBallOnTierUpgrade=True)
    assert admitAll([("paid", "2", 0), ("paid", "1", 10), ("paid", "2", 20)], on) == [True, False, False]


def testMemoryIsBoundedByAgeAndSize():
    memory = SubMemory()
    for i in range(6000):
        memory.admit("paid", f"user{i}", "1", i, bothOff, True)
    assert len(memory.records) == 5000
    memory.admit("paid", "late", "1", 10_000_000, bothOff, True)
    assert list(memory.records) == ["late"]


# layer 1 and gifts through the intake


def testRepeatedMessageIdIsADuplicate():
    intake, cfg = EventIntake(), EventSettings()
    mapper = TwitchMapper(lambda: Settings())
    event = loadFixture("subscribe")["payload"]["event"]
    mapped = mapper.interpret("channel.subscribe", event, "same-id", 0)
    assert intake.receive(mapped, cfg, 0)[0] == "accepted"
    again = mapNotification("channel.subscribe", event, "same-id")
    assert intake.receive(again, cfg, 5000)[0] == "duplicate"


def testGiftPlusItsRecipientEventsIsOneUnit():
    intake, cfg = EventIntake(), EventSettings()
    mapper = TwitchMapper(lambda: Settings())
    gift = loadFixture("gift")["payload"]["event"]
    recipient = loadFixture("subscribeRecipient")["payload"]["event"]
    units = intake.receive(mapper.interpret("channel.subscription.gift", {**gift, "total": 3}, "g1", 0), cfg, 0)[1]
    for i in range(3):
        event = {**recipient, "user_id": f"r{i}", "user_name": f"Recipient{i}"}
        assert mapper.interpret("channel.subscribe", event, f"s{i}", 10 + i) is None
    assert [u["count"] for u in units] == [3]
