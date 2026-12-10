# SPDX-License-Identifier: AGPL-3.0-or-later
"""The Twitch source end to end: a fake EventSub server, a fake Helix API and a real Engine."""

import asyncio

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
    "tier": "2000",
    "is_gift": False,
}


def hasDrop(engine, user: str) -> bool:
    return any(d["user"] == user for d in list(engine.queue) + list(engine.recent))


def testTwitchSubBecomesABall(tmp_path):
    async def scenario():
        fake, api = FakeEventSub(), FakeTwitchApi()
        await fake.start()
        engine = Engine(tmp_path, twitchEndpoints=api.endpoints(fake.url, backoffBaseS=0.01))
        settings = engine.settings.model_copy(deep=True)
        settings.twitch.clientId = "fixtureclientid"
        engine.store.save(settings)
        TokenStore(tmp_path / "tokens.json").save(sampleTokens())
        await engine.start()
        assert await waitFor(lambda: engine.twitch.status == "connected")
        assert [s["type"] for s in api.subscriptions] == ["channel.subscribe", "channel.subscription.gift", "channel.subscription.message"]
        assert {s["sessionId"] for s in api.subscriptions} == {fake.sessionIds[0]}
        for request in api.requests:
            assert request.headers["Authorization"] == "Bearer fake-access-token"
            assert request.headers["Client-Id"] == "fixtureclientid"
        await fake.notify("channel.subscribe", subscribeEvent)
        assert await waitFor(lambda: hasDrop(engine, "Fixture_Viewer"))
        drop = next(d for d in list(engine.queue) + list(engine.recent) if d["user"] == "Fixture_Viewer")
        assert drop["tier"] == "2" and drop["source"] == "twitch"
        assert engine.statusView()["twitch"] == "connected"
        assert fake.received == []  # the client sent nothing
        await engine.stop()
        await fake.stop()

    asyncio.run(scenario())


def testTwitchStaysOffWithoutClientId(tmp_path):
    async def scenario():
        fake, api = FakeEventSub(), FakeTwitchApi()
        await fake.start()
        engine = Engine(tmp_path, twitchEndpoints=api.endpoints(fake.url, backoffBaseS=0.01))
        await engine.start()
        await asyncio.sleep(0.05)
        assert engine.twitch.status == "off" and engine.statusView()["twitch"] == "off"
        assert api.requests == [] and fake.sessionIds == []
        await engine.stop()
        await fake.stop()

    asyncio.run(scenario())
