# SPDX-License-Identifier: AGPL-3.0-or-later
"""Kick events: their own base time and a mass gift counted once, pure and through the API."""

import json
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
