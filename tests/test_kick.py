# SPDX-License-Identifier: AGPL-3.0-or-later
"""Kick events: their own base time and a mass gift counted once, pure and through the API."""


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
