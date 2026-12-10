# SPDX-License-Identifier: AGPL-3.0-or-later
"""The EventSub session lifecycle against a fake server: drops, hand-offs, closes, revocations and refusals.

Every timing is a fraction of a second from TwitchTimings and every wait polls a condition, so
nothing here sleeps for real seconds.
"""

import asyncio
from contextlib import asynccontextmanager
from datetime import datetime

from fakeeventsub import FakeEventSub
from faketwitch import FakeTwitchApi, sampleTokens, waitFor

from plinkathon.engine import Engine
from plinkathon.tokens import TokenStore

subscribeEvent = {
    "user_id": "4242",
    "user_login": "fixture_viewer",
    "user_name": "Fixture_Viewer",
    "broadcaster_user_id": "1337",
    "broadcaster_user_login": "fixture_streamer",
    "broadcaster_user_name": "Fixture_Streamer",
    "tier": "1000",
    "is_gift": False,
}


@asynccontextmanager
async def eventSubEngine(tmp_path, keepaliveS=None, **timings):
    """A started Engine with saved tokens on a fake EventSub server, yielded as (engine, fake, api, words).

    `words` collects every status word the Twitch source reports, in order.
    """
    fake, api = FakeEventSub(keepaliveS=keepaliveS), FakeTwitchApi()
    await fake.start()
    timings.setdefault("backoffBaseS", 0.01)
    engine = Engine(tmp_path, twitchEndpoints=api.endpoints(fake.url, **timings))
    settings = engine.settings.model_copy(deep=True)
    settings.twitch.clientId = "fixtureclientid"
    engine.store.save(settings)
    TokenStore(tmp_path / "tokens.json").save(sampleTokens())
    words: list[str] = []
    report = engine.twitch.onStatus
    engine.twitch.onStatus = lambda word: (words.append(word), report(word))
    await engine.start()
    try:
        yield engine, fake, api, words
    finally:
        await engine.stop()
        await fake.stop()


def hasDrop(engine, user: str) -> bool:
    return any(d["user"] == user for d in list(engine.queue) + list(engine.recent))


def testSilentSocketReconnectsAndReportsGap(tmp_path):
    async def scenario():
        async with eventSubEngine(tmp_path, keepaliveS=0.05, watchdogS=0.3) as (engine, fake, api, words):
            assert await waitFor(lambda: engine.twitch.status == "connected")
            assert "gap" not in engine.twitch.statusView()  # the first connect after start is no gap
            fake.silence()
            assert await waitFor(lambda: fake.connections == 2 and engine.twitch.status == "connected")
            assert len(api.subscriptions) == 6
            assert {s["sessionId"] for s in api.subscriptions[3:]} == {fake.sessionIds[1]}
            gap = engine.twitch.statusView()["gap"]
            assert gap["start"].endswith("+00:00") and gap["end"].endswith("+00:00")
            assert datetime.fromisoformat(gap["start"]) <= datetime.fromisoformat(gap["end"])
            assert words == ["connecting", "connected", "connecting", "connected"]  # a drop is not an error
            await fake.notify("channel.subscribe", subscribeEvent)
            assert await waitFor(lambda: hasDrop(engine, "Fixture_Viewer"))

    asyncio.run(scenario())
