# SPDX-License-Identifier: AGPL-3.0-or-later
"""One real sub or gift reported by Twitch and by a bot counts once. Pure: explicit `now` values, no engine."""

from plinkathon.config import EventSettings
from plinkathon.events import EventIntake, InboundEvent

cfg = EventSettings()


def send(intake: EventIntake, now: int, source: str, user: str = "Cool_User", **fields) -> str:
    return intake.receive(InboundEvent(source=source, user=user, **fields), cfg, now)[0]


class Tally:
    """Feeds events into one intake and totals the subs that would drop, batches drained at the end."""

    def __init__(self, settings: EventSettings | None = None):
        self.intake = EventIntake()
        self.cfg = settings or EventSettings()
        self.units: list[dict] = []
        self.statuses: list[str] = []

    def send(self, now: int, source: str, user: str = "Gifter", **fields) -> str:
        status, ready = self.intake.receive(InboundEvent(source=source, user=user, **fields), self.cfg, now)
        self.units += ready
        self.statuses.append(status)
        return status

    def gift(self, now: int, source: str, count: int = 1, user: str = "Gifter", tier: str = "1") -> str:
        return self.send(now, source, user=user, type="gift", count=count, tier=tier)

    def total(self) -> int:
        drained = self.intake.flushDue(10**9, force=True)
        return sum(unit["count"] for unit in self.units + drained)


def testBotBombThenItsSinglesThenNativeGiftIsFive():
    tally = Tally()
    tally.gift(0, "api", count=5)
    for i in range(5):
        assert tally.gift(100 + i, "api") == "suppressed"
    assert tally.gift(5000, "twitch", count=5) == "duplicate"
    assert tally.total() == 5


def testNativeGiftThenTheBotBombAndItsSinglesIsFive():
    tally = Tally()
    assert tally.gift(0, "twitch", count=5) == "accepted"
    assert tally.gift(2000, "api", count=5) == "duplicate"
    assert [tally.gift(2100 + i, "api") for i in range(5)] == ["suppressed"] * 5
    assert tally.total() == 5


def testBotSinglesBeforeTheNativeTotalLeaveTheRemainder():
    tally = Tally()
    for i in range(3):
        tally.gift(i * 100, "api")
    assert tally.gift(5000, "twitch", count=5) == "accepted"
    assert tally.units[-1]["count"] == 2
    assert tally.total() == 5


def testBotSinglesCoveringTheWholeNativeTotalMakeItADuplicate():
    tally = Tally()
    for i in range(5):
        tally.gift(i * 100, "api")
    assert tally.gift(5000, "twitch", count=5) == "duplicate"
    assert tally.total() == 5


def testNativeSingleGiftIsNeverSuppressedByItsOwnBomb():
    tally = Tally()
    tally.gift(0, "twitch", count=5)
    assert tally.gift(10_000, "twitch") != "suppressed"
    assert tally.total() == 6


def testAnonymousGiftsOfTheSameSizeBothCount():
    tally = Tally()
    assert tally.gift(0, "twitch", count=5, user="anonymous") == "accepted"
    assert tally.gift(1000, "twitch", count=5, user="anonymous") == "accepted"
    assert tally.gift(2000, "api", count=5, user="Anonymous") == "accepted"  # known limit: a bot and Twitch double count
    assert tally.total() == 15


def testTwoRealGiftsReportedByBothSourcesInterleavedAreTen():
    tally = Tally()
    for now, source in ((0, "api"), (500, "twitch"), (1000, "api"), (1500, "twitch")):
        tally.gift(now, source, count=5)
    assert tally.statuses == ["accepted", "duplicate", "accepted", "duplicate"]
    assert tally.total() == 10


def testTwoNonTwitchSourcesNeverMatch():
    tally = Tally()
    assert tally.send(0, "api", user="Viewer", type="sub") == "accepted"
    assert tally.send(1000, "dashboard", user="Viewer", type="sub") == "accepted"
    assert tally.total() == 2


def testTheWindowExpires():
    tally = Tally()
    tally.send(0, "api", user="Viewer", type="sub")
    assert tally.send(61_000, "twitch", user="Viewer", type="sub") == "accepted"


def testASuppressedBotSingleLeavesNoCreditForALaterNativeSingle():
    tally = Tally(EventSettings(giftBatchWindowMs=0))
    tally.gift(0, "api", count=2)
    assert tally.gift(100, "twitch", count=2) == "duplicate"
    assert [tally.gift(200 + i, "api") for i in range(2)] == ["suppressed"] * 2
    assert tally.gift(1000, "twitch") == "accepted"
    assert tally.total() == 3


def testBombCoveredByAnotherSourceStillKeepsItsFullBudget():
    tally = Tally()
    tally.gift(0, "twitch", count=4)
    assert tally.gift(100, "api", count=5) == "accepted"  # Twitch covered 4 of 5
    assert tally.units[-1]["count"] == 1
    assert [tally.gift(200 + i, "api") for i in range(5)] == ["suppressed"] * 5
    assert tally.total() == 5


def testLedgerIsBoundedByViewers():
    ledger = EventIntake().ledger
    for i in range(6000):
        ledger.credit((f"user{i}", "1", "paid"), "other", 1, i)
    assert len(ledger.entries) == 5000
    ledger.prune(10**9)
    assert ledger.entries == {}


def testBotThenNativeSubIsOne():
    intake = EventIntake()
    assert send(intake, 0, "api") == "accepted"
    assert send(intake, 2000, "twitch", user="cool_user") == "duplicate"


def testNativeThenBotResubIsOne():
    intake = EventIntake()
    assert send(intake, 0, "twitch", type="sub") == "accepted"
    assert send(intake, 1500, "api", type="resub") == "duplicate"
