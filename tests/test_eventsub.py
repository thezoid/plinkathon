# SPDX-License-Identifier: AGPL-3.0-or-later
"""The EventSub session lifecycle against a fake server: drops, hand-offs, closes, revocations and refusals.

Every timing is a fraction of a second from TwitchTimings and every wait polls a condition, so
nothing here sleeps for real seconds.
"""

import asyncio
import random
from contextlib import asynccontextmanager
from datetime import datetime

import pytest
from fakeeventsub import FakeEventSub
from faketwitch import FakeTwitchApi, sampleTokens, waitFor

from plinkathon.engine import Engine
from plinkathon.eventsub import backoffDelay
from plinkathon.tokens import TokenStore
from plinkathon.twitchauth import TwitchTimings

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
async def eventSubEngine(tmp_path, keepaliveS=None, fakeOptions=None, before=None, **timings):
    """A started Engine with saved tokens on a fake EventSub server, yielded as (engine, fake, api, words).

    `words` collects every status word the Twitch source reports, in order. `fakeOptions` go to the fake
    server and `before(api, fake)` runs before the engine starts, to script the first answers.
    """
    fake, api = FakeEventSub(keepaliveS=keepaliveS, **(fakeOptions or {})), FakeTwitchApi()
    await fake.start()
    api.tokenFile = tmp_path / "tokens.json"
    if before is not None:
        before(api, fake)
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


def otherViewer(userId: str, name: str) -> dict:
    return {**subscribeEvent, "user_id": userId, "user_name": name}


def testSessionReconnectHandsOverWithoutResubscribing(tmp_path):
    async def scenario():
        options = {"reconnectWelcomeDelayS": 0.1}
        async with eventSubEngine(tmp_path, fakeOptions=options) as (engine, fake, api, words):
            assert await waitFor(lambda: engine.twitch.status == "connected")
            await fake.sendReconnect()
            assert await waitFor(lambda: fake.connections == 2)
            await fake.notify("channel.subscribe", otherViewer("1", "Old_Socket"), socket=0)  # before the new welcome
            assert await waitFor(lambda: hasDrop(engine, "Old_Socket"))
            assert fake.closedCount == 0  # the old socket stays open until the new welcome
            assert await waitFor(lambda: fake.closedCount == 1)
            await fake.notify("channel.subscribe", otherViewer("2", "New_Socket"))
            assert await waitFor(lambda: hasDrop(engine, "New_Socket"))
            assert len(api.subscriptions) == 3 and "gap" not in engine.twitch.statusView()
            assert words == ["connecting", "connected"] and fake.received == []

    asyncio.run(scenario())


def testReconnectUrlWithAnotherSchemeIsNotFollowed(tmp_path):
    async def scenario():
        async with eventSubEngine(tmp_path) as (engine, fake, api, words):
            assert await waitFor(lambda: engine.twitch.status == "connected")
            await fake.sendReconnect(fake.url.replace("ws://", "wss://") + "/reconnect")
            assert await waitFor(lambda: fake.connections == 2 and engine.twitch.status == "connected")
            assert fake.paths == ["/", "/"]  # the fresh connect went to the base URL
            assert len(api.subscriptions) == 6 and "gap" in engine.twitch.statusView()

    asyncio.run(scenario())


def testANewSocketWithoutAWelcomeEndsTheSessionAsLost(tmp_path):
    async def scenario():
        async with eventSubEngine(tmp_path, fakeOptions={"welcomeOnReconnect": False}, welcomeTimeoutS=0.15) as (engine, fake, api, words):
            assert await waitFor(lambda: engine.twitch.status == "connected")
            await fake.sendReconnect()
            assert await waitFor(lambda: fake.connections == 3 and engine.twitch.status == "connected")
            assert fake.paths[0] == "/" and fake.paths[1].startswith("/reconnect") and fake.paths[2] == "/"
            assert len(api.subscriptions) == 6 and "gap" in engine.twitch.statusView()

    asyncio.run(scenario())


@pytest.mark.parametrize("code", [4000, 4003, 4004, 4007])
def testEveryCloseCodeLeadsToAFreshConnect(tmp_path, code):
    async def scenario():
        async with eventSubEngine(tmp_path) as (engine, fake, api, words):
            assert await waitFor(lambda: engine.twitch.status == "connected")
            await fake.closeWith(code)
            assert await waitFor(lambda: fake.connections == 2 and engine.twitch.status == "connected")
            assert fake.paths == ["/", "/"] and fake.received == []
            assert len(api.subscriptions) == 6 and "gap" in engine.twitch.statusView()

    asyncio.run(scenario())


def testTheClientNeverSendsAFrame(tmp_path):
    async def scenario():
        async with eventSubEngine(tmp_path, keepaliveS=0.02) as (engine, fake, api, words):
            assert await waitFor(lambda: fake.keepalivesSent >= 10)
            await fake.notify("channel.subscribe", subscribeEvent)
            assert await waitFor(lambda: hasDrop(engine, "Fixture_Viewer"))
            assert fake.received == [] and fake.connections == 1  # a frame would have been answered with 4001

    asyncio.run(scenario())


@pytest.mark.parametrize("status", ["authorization_revoked", "user_removed"])
def testARevokedLoginNeedsANewOne(tmp_path, status):
    async def scenario():
        async with eventSubEngine(tmp_path) as (engine, fake, api, words):
            assert await waitFor(lambda: engine.twitch.status == "connected")
            await fake.sendRevocation(status)
            assert await waitFor(lambda: engine.twitch.status == "needsLogin")
            assert not (tmp_path / "tokens.json").exists()
            await asyncio.sleep(0.1)  # many backoff periods: nothing may connect without a new login
            assert fake.connections == 1 and engine.twitch.status == "needsLogin"

    asyncio.run(scenario())


def testAVersionThatTwitchRemovedKeepsTheLoginAndReconnects(tmp_path):
    async def scenario():
        async with eventSubEngine(tmp_path) as (engine, fake, api, words):
            assert await waitFor(lambda: engine.twitch.status == "connected")
            await fake.sendRevocation("version_removed")
            assert await waitFor(lambda: fake.connections == 2 and engine.twitch.status == "connected")
            assert (tmp_path / "tokens.json").exists()
            assert words == ["connecting", "connected", "error", "connected"]

    asyncio.run(scenario())


def testSubscribeRefusedAs403EndsTheLogin(tmp_path):
    async def scenario():
        async with eventSubEngine(tmp_path) as (engine, fake, api, words):
            api.subscriptionStatus["channel.subscribe"] = 403
            assert await waitFor(lambda: engine.twitch.status == "needsLogin")
            assert not (tmp_path / "tokens.json").exists()
            await asyncio.sleep(0.1)
            assert fake.connections == 1

    asyncio.run(scenario())


@pytest.mark.parametrize("status,kept", [(429, True), (400, False)])
def testSubscribeAnswersThatAreRetriedAfterABackoff(tmp_path, status, kept):
    async def scenario():
        async with eventSubEngine(tmp_path) as (engine, fake, api, words):
            api.subscriptionStatus["channel.subscribe"] = status
            assert await waitFor(lambda: fake.connections >= 2 and engine.twitch.status == "error")
            assert (tmp_path / "tokens.json").exists()
            api.subscriptionStatus.clear()
            assert await waitFor(lambda: engine.twitch.status == "connected")
            assert words == ["connecting", "error", "connected"]  # the pill did not flap between attempts

    asyncio.run(scenario())


def testWithTwitchDownTheStatusIsConnectingThenErrorAndStaysThere(tmp_path):
    async def scenario():
        async with eventSubEngine(tmp_path, fakeOptions={"refuse": True}) as (engine, fake, api, words):
            assert await waitFor(lambda: engine.twitch.attempt >= 4)
            assert words == ["connecting", "error"] and (tmp_path / "tokens.json").exists()

    asyncio.run(scenario())


def testBackoffGrowsFromTheBaseToTheCapWithJitter():
    timings = TwitchTimings(backoffBaseS=1.0, backoffCapS=60.0)
    for _ in range(50):
        assert 0.5 <= backoffDelay(0, timings, random.random) <= 1.0
        assert backoffDelay(20, timings, random.random) <= 60.0
    delays = [backoffDelay(attempt, timings, lambda: 0.5) for attempt in range(5)]
    assert delays == sorted(delays) and delays[0] < delays[4]
    assert backoffDelay(5000, timings, lambda: 1.0) == 60.0  # a huge attempt count cannot overflow
