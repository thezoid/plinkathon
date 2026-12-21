# SPDX-License-Identifier: AGPL-3.0-or-later
"""Kick events: their own base time and a mass gift counted once, pure and through the API."""

import json
import re
import shutil
from pathlib import Path

import pytest
from conftest import FakeClock

from plinkathon.config import EventSettings
from plinkathon.engine import Engine
from plinkathon.events import EventIntake, InboundEvent, baseMsFor

fixturesDir = Path(__file__).parent / "fixtures"
oddEvents = EventSettings(secondsPerSub=45, tier1Multiplier=3, kickSecondsPerSub=90, globalMultiplier=2)


def baseOf(fields: dict, cfg: EventSettings = oddEvents) -> int:
    """Base ms of the one unit a single event makes (gifts of 1 skipped: batching is off or a bomb)."""
    status, units = EventIntake().receive(InboundEvent.model_validate(fields), cfg, 0)
    assert status == "accepted", status
    return baseMsFor(units[0], cfg)


def testRecipeShapedKickEventsDropWithTheKickBase(localClient):
    settings = {
        "events": {"secondsPerSub": 45, "tier1Multiplier": 3, "kickSecondsPerSub": 90, "giftBatchWindowMs": 0},
        "board": {"dropDurationMs": 800, "dropSpacingMs": 0},
    }
    assert localClient.put("/api/settings", json=settings).status_code == 200
    events = [
        {"type": "sub", "user": "kickSub", "count": 1, "source": "kick"},
        {"type": "resub", "user": "kickResub", "count": 1, "source": "kick"},
        {"type": "gift", "user": "kickGifter", "count": 1, "source": "kick"},
        {"type": "gift", "user": "kickMassGifter", "count": 5, "source": "kick"},
    ]
    with localClient.websocket_connect("/ws?role=dashboard") as ws:
        assert ws.receive_json()["type"] == "hello"
        answer = localClient.post("/api/events", json=events)
        assert answer.status_code == 200, answer.text
        assert answer.json()["results"] == ["accepted"] * 4
        landed = {}
        while len(landed) < 4:
            message = ws.receive_json()
            if message["type"] == "landed":
                landed[message["entry"]["user"]] = message["entry"]
    assert [landed[name]["baseMs"] for name in ("kickSub", "kickResub", "kickGifter")] == [90000] * 3
    assert landed["kickMassGifter"]["baseMs"] == 450000
    for entry in landed.values():
        assert (entry["source"], entry["tier"], entry["instant"]) == ("kick", "1", False)


def testKickBaseTimesCountAndHappyHour():
    assert baseOf({"type": "gift", "user": "a", "count": 5, "source": "kick"}) == 900000
    assert baseOf({"type": "sub", "user": "a", "source": "kick"}) == 180000
    assert baseOf({"type": "custom", "user": "a", "seconds": 30, "source": "kick"}) == 60000


@pytest.mark.parametrize("source", ["kick", " KICK "])
def testKickWithATierUsesTierRules(source):
    cfg = EventSettings(secondsPerSub=45, kickSecondsPerSub=77)
    assert baseOf({"type": "sub", "user": "a", "tier": "2", "source": source}, cfg) == 90000
    assert baseOf({"type": "sub", "user": "a", "tier": "1", "source": source}, cfg) == 45000


@pytest.mark.parametrize("tier", [None, "", "   ", "missing"])
def testBlankTierCountsAsNotSent(tier):
    fields = {"type": "sub", "user": "a", "source": " Kick "}
    if tier != "missing":
        fields["tier"] = tier
    assert baseOf(fields) == 180000


@pytest.mark.parametrize("tier", [None, "", "missing"])
def testOtherSourcesWithoutATierStayTierOne(tier):
    fields = {"type": "sub", "user": "a", "source": "api"}
    if tier != "missing":
        fields["tier"] = tier
    assert baseOf(fields) == 45 * 3 * 2 * 1000


def testKickResubFollowsTheResubsSwitch():
    resub = InboundEvent(type="resub", user="a", source="kick")
    assert EventIntake().receive(resub, EventSettings(resubsCount=False), 0) == ("ignored", [])
    status, units = EventIntake().receive(resub, EventSettings(), 0)
    assert status == "accepted" and units[0]["type"] == "resub"


def testRestartKeepsTheKickBaseDecidedAtQueueTime(tmp_path):
    first = Engine(tmp_path, clock=FakeClock())
    first.settings.events.kickSecondsPerSub = 90
    first.handleEvent(InboundEvent(type="sub", user="a", source="kick"))
    assert first.queue[0]["baseMs"] == 90000
    stored = json.loads((tmp_path / "queue.json").read_text(encoding="utf-8"))
    assert "tierless" not in stored[0] and stored[0]["tier"] == "1"
    second = Engine(tmp_path, clock=FakeClock())
    second.settings.events.kickSecondsPerSub = 10
    assert [drop["baseMs"] for drop in second.queue] == [90000]


def testOldSettingsAndTheSchemaOfferTheKickBase(tmp_path, client):
    old = tmp_path / "old"
    old.mkdir()
    shutil.copyfile(fixturesDir / "settings-0.2.0.json", old / "settings.json")
    assert Engine(old).settings.events.kickSecondsPerSub == 60
    field = client.get("/api/settings/schema").json()["$defs"]["EventSettings"]["properties"]["kickSecondsPerSub"]
    assert (field["title"], field["widget"]) == ("Base time per Kick sub", "duration")


class Tally:
    """Feeds events into one intake and totals the subs that would drop, open batches drained at the end."""

    def __init__(self, **settings):
        self.intake = EventIntake()
        self.cfg = EventSettings(**settings)
        self.units: list[dict] = []

    def send(self, now: int, source: str, kind: str = "gift", count: int = 1, user: str = "Gifter", **fields) -> str:
        event = InboundEvent(type=kind, source=source, user=user, count=count, **fields)
        status, ready = self.intake.receive(event, self.cfg, now)
        self.units += ready
        return status

    def drained(self) -> list[dict]:
        return self.units + self.intake.flushDue(10**9, force=True)

    def total(self) -> int:
        return sum(unit["count"] for unit in self.drained())


@pytest.mark.parametrize("before, after", [(0, 5), (3, 2), (5, 0)])
def testMassGiftWithRecipientsInAnyOrderCountsOnce(before, after):
    tally = Tally()
    for i in range(before):
        assert tally.send(i * 100, "kick") == "batched"
    assert tally.send(500, "kick", count=5) == "accepted"
    assert [tally.send(600 + i, "kick") for i in range(after)] == ["suppressed"] * after
    units = tally.drained()
    assert [unit["count"] for unit in units] == [5]


def testKickIsStoredInOneSpellingAndSharesOneLane():
    tally = Tally()
    tally.send(0, "kick", count=2)
    assert tally.send(100, " KICK ") == "suppressed"
    tally.send(200, " Kick", kind="sub")
    assert {unit["source"] for unit in tally.drained()} == {"kick"}


def testTwoMassGiftsInARowKeepBothBudgets():
    tally = Tally()
    sent = [tally.send(at, "kick", count=count) for at, count in [(0, 3), (50, 1), (100, 2)] + [(150 + i, 1) for i in range(4)]]
    assert sent == ["accepted", "suppressed", "accepted"] + ["suppressed"] * 4
    assert tally.total() == 5
    assert tally.send(200, "kick") == "batched"


def testSinglesBeyondTheMassGiftStillCount():
    tally = Tally()
    for i in range(7):
        tally.send(i * 100, "kick")
    tally.send(800, "kick", count=5)
    assert tally.total() == 7
    tally = Tally()
    for i in range(3):
        tally.send(i * 100, "kick")
    tally.send(400, "kick", count=5)
    statuses = [tally.send(500 + i, "kick") for i in range(3)]
    assert statuses == ["suppressed", "suppressed", "batched"]
    assert tally.total() == 6


@pytest.mark.parametrize("massFirst", [False, True])
def testLateRecipientsAndTheSwitchOffAreKnownDoubleCounts(massFirst):
    """Limits, pinned so a change is noticed: no grouping window, or no bomb rule, means N recipients plus the mass gift."""
    tally = Tally(giftBatchWindowMs=0, suppressBombChildren=False)
    if massFirst:
        tally.send(0, "kick", count=5)
    for i in range(5):
        tally.send(100 + i, "kick")
    if not massFirst:
        tally.send(900, "kick", count=5)
    assert tally.total() == 10
    early = Tally(giftBatchWindowMs=0)
    for i in range(5):
        early.send(i, "kick")
    early.send(900, "kick", count=5)
    assert early.total() == 10


@pytest.mark.parametrize("first, second", [("kick", "twitch"), ("twitch", "kick")])
def testKickNeverMatchesNativeTwitch(first, second):
    tally = Tally()
    assert tally.send(0, first, kind="sub", user="Viewer") == "accepted"
    assert tally.send(1000, second, kind="sub", user="Viewer") == "accepted"
    assert tally.total() == 2


def testKickKeepsItsOwnBudgetsAndBatches():
    tally = Tally()
    tally.send(0, "api", count=5)
    assert tally.send(100, "kick") == "batched"
    assert tally.send(200, "api") == "suppressed"
    other = Tally()
    other.send(0, "kick", count=5)
    assert other.send(100, "api") == "batched"
    batches = Tally()
    batches.send(0, "api")
    batches.send(100, "kick")
    assert len(batches.intake.openBatches) == 2
    assert batches.total() == 2


def testTieredAndTierlessKickGiftsStayApart():
    tally = Tally(secondsPerSub=45, kickSecondsPerSub=90)
    tally.send(0, "kick")
    tally.send(100, "kick", tier="1")
    assert len(tally.intake.openBatches) == 2
    assert sorted(baseMsFor(unit, tally.cfg) for unit in tally.drained()) == [45000, 90000]


def testAnonymousKickGiftsShareOneLane():
    tally = Tally()
    tally.send(0, "kick", count=3, user="anonymous")
    assert tally.send(100, "kick", user="anonymous") == "suppressed"


# The recipe: the C# file the streamer pastes and the README that links it

repoDir = Path(__file__).parent.parent
kickAction = repoDir / "examples" / "streamerbotKick.cs"


def testKickActionSendsWhatTheIntakeReads():
    code = kickAction.read_text(encoding="utf-8")
    assert code.splitlines()[0] == "// SPDX-License-Identifier: AGPL-3.0-or-later"
    for name in ("KickSubscription", "KickResubscription", "KickGiftSubscription", "KickMassGiftSubscription"):
        assert f"EventType.{name}" in code
    assert re.search(r'static readonly string token = "";', code)
    assert "IsSuccessStatusCode" in code and "was refused with status" in code
    bodies = re.findall(r"JsonConvert\.SerializeObject\(new \{([^}]*)\}\)", code)
    assert len(bodies) == 1
    members = [part.strip() for part in bodies[0].split(",")]
    assert members == ["type", "user", "count", 'source = "kick"']


def testReadmeKickRecipeNamesRealThings():
    readme = (repoDir / "README.md").read_text(encoding="utf-8")
    start = readme.index("### Kick, through Streamer.bot")
    section = readme[start:re.compile(r"\n#{1,3} ").search(readme, start + 5).start()]
    assert "examples/streamerbotKick.cs" in section
    assert kickAction.is_file()
    assert EventSettings.model_fields["kickSecondsPerSub"].title in section
    for trigger in ("Subscription", "Resubscription", "Gift Subscription", "Mass Gift Subscription"):
        assert trigger in section
    assert "not run" in section
