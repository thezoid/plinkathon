# SPDX-License-Identifier: AGPL-3.0-or-later
"""The Twitch source end to end: a fake EventSub server, a fake Helix API and a real Engine."""

import asyncio
import json
from contextlib import asynccontextmanager
from pathlib import Path

from fakeeventsub import FakeEventSub
from faketwitch import FakeTwitchApi, sampleTokens, waitFor

from plinkathon.engine import Engine
from plinkathon.tokens import TokenStore

fixtures = Path(__file__).parent / "fixtures" / "twitch"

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


def fixtureEvent(name: str) -> tuple[str, dict]:
    envelope = json.loads((fixtures / f"{name}.json").read_text(encoding="utf-8"))
    return envelope["metadata"]["subscription_type"], envelope["payload"]["event"]


@asynccontextmanager
async def twitchEngine(tmp_path, clientId="fixtureclientid", withTokens=True, tokensFor=None):
    """A started Engine on a fake EventSub server, yielded as (engine, fake, api). Stopped afterwards.

    `tokensFor` names the Client ID the saved tokens were issued to (default: the saved one).
    """
    fake, api = FakeEventSub(), FakeTwitchApi()
    await fake.start()
    engine = Engine(tmp_path, twitchEndpoints=api.endpoints(fake.url, backoffBaseS=0.01))
    settings = engine.settings.model_copy(deep=True)
    settings.twitch.clientId = clientId
    engine.store.save(settings)
    if withTokens:
        TokenStore(tmp_path / "tokens.json").save(sampleTokens(tokensFor or clientId))
    await engine.start()
    try:
        yield engine, fake, api
    finally:
        await engine.stop()
        await fake.stop()


def dropsFor(engine, user: str) -> list[dict]:
    return [d for d in list(engine.queue) + list(engine.recent) if d["user"] == user]


def testTwitchSubBecomesABall(tmp_path):
    async def scenario():
        async with twitchEngine(tmp_path) as (engine, fake, api):
            assert await waitFor(lambda: engine.twitch.status == "connected")
            assert [s["type"] for s in api.subscriptions] == ["channel.subscribe", "channel.subscription.gift", "channel.subscription.message"]
            assert {s["sessionId"] for s in api.subscriptions} == {fake.sessionIds[0]}
            assert len(api.requestsTo("validate")) == 1  # Twitch's own check came before the connect
            for request in api.requestsTo("subscriptions"):
                assert request.headers["Authorization"] == "Bearer fake-access-token"
                assert request.headers["Client-Id"] == "fixtureclientid"
            await fake.notify("channel.subscribe", subscribeEvent)
            assert await waitFor(lambda: dropsFor(engine, "Fixture_Viewer"))
            drop = dropsFor(engine, "Fixture_Viewer")[0]
            assert drop["tier"] == "2" and drop["source"] == "twitch"
            assert engine.statusView()["twitch"] == "connected"
            assert fake.received == []  # the client sent nothing

    asyncio.run(scenario())


def testTwitchStaysOffWithoutClientId(tmp_path):
    async def scenario():
        async with twitchEngine(tmp_path, clientId="", withTokens=False) as (engine, fake, api):
            await asyncio.sleep(0.05)
            assert engine.twitch.status == "off" and engine.statusView()["twitch"] == "off"
            assert api.requests == [] and fake.sessionIds == []

    asyncio.run(scenario())


def testGiftOfFiveIsOneUnit(tmp_path):
    async def scenario():
        for grouped, balls in ((True, 1), (False, 5)):
            sub = tmp_path / str(grouped)
            sub.mkdir()
            async with twitchEngine(sub) as (engine, fake, api):
                engine.settings.events.groupGiftBatches = grouped
                assert await waitFor(lambda: engine.twitch.status == "connected")
                await fake.notify(*fixtureEvent("gift"))
                assert await waitFor(lambda: dropsFor(engine, "Fixture_Gifter"))
                drops = dropsFor(engine, "Fixture_Gifter")
                assert len(drops) == balls and sum(d["count"] for d in drops) == 5

    asyncio.run(scenario())


def testRecipientSubscribeAddsNothing(tmp_path):
    async def scenario():
        async with twitchEngine(tmp_path) as (engine, fake, api):
            assert await waitFor(lambda: engine.twitch.status == "connected")
            await fake.notify(*fixtureEvent("subscribeRecipient"))
            other = {**subscribeEvent, "user_id": "9001", "user_name": "Other_Viewer"}
            await fake.notify("channel.subscribe", other)  # arrives after, so the first was handled by then
            assert await waitFor(lambda: dropsFor(engine, "Other_Viewer"))
            assert len(engine.queue) + len(engine.recent) == 1

    asyncio.run(scenario())


def testTokensFromAnotherClientIdAreDiscardedAtStart(tmp_path):
    async def scenario():
        for saved, word in (("fixtureclientid", "needsLogin"), ("", "off")):
            sub = tmp_path / word
            sub.mkdir()
            async with twitchEngine(sub, clientId=saved, tokensFor="anotherclientid") as (engine, fake, api):
                assert await waitFor(lambda: engine.twitch.status == word)
                await asyncio.sleep(0.05)
                assert engine.twitch.status == word
                assert not (sub / "tokens.json").exists()
                assert api.requests == [] and fake.sessionIds == []

    asyncio.run(scenario())


def testNewClientIdSignsTwitchOut(tmp_path):
    async def scenario():
        async with twitchEngine(tmp_path) as (engine, fake, api):
            assert await waitFor(lambda: engine.twitch.status == "connected")
            changed = engine.settings.model_copy(deep=True)
            changed.twitch.clientId = "anotherclientid"
            engine.updateSettings(changed)
            assert engine.twitch.status == "needsLogin" and engine.statusView()["twitch"] == "needsLogin"
            assert not (tmp_path / "tokens.json").exists()
            await asyncio.sleep(0.1)
            assert engine.twitch.status == "needsLogin" and len(fake.sessionIds) == 1

    asyncio.run(scenario())


def testFirstClientIdPasteStaysOff(tmp_path):
    async def scenario():
        async with twitchEngine(tmp_path, clientId="", withTokens=False) as (engine, fake, api):
            pasted = engine.settings.model_copy(deep=True)
            pasted.twitch.clientId = "firstpaste"
            engine.updateSettings(pasted)
            await asyncio.sleep(0.05)
            assert engine.twitch.status == "off" and engine.twitch.configured
            assert api.requests == []

    asyncio.run(scenario())
