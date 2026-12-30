# SPDX-License-Identifier: AGPL-3.0-or-later
"""Token refresh and validate: one refresh at a time, saved before use, a dead login told from a network blip."""

import asyncio
import json

import httpx
import pytest
from faketwitch import FakeTwitchApi, formOf, invalidRefresh, sampleTokens, serverError, waitFor
from test_eventsub import eventSubEngine

from plinkathon.twitchauth import makeClient, refreshTokens


def refreshOnce(api, tokens):
    async def run():
        async with makeClient(api.endpoints("ws://unused")) as http:
            return await refreshTokens(http, api.endpoints("ws://unused"), tokens)

    return asyncio.run(run())


def testRefreshGivesNewTokensAndKeepsTheIdentity():
    api, old = FakeTwitchApi(), sampleTokens()
    state, new = refreshOnce(api, old)
    assert state == "ok" and new.accessToken == "fake-access-1" and new.refreshToken == "fake-refresh-1"
    assert (new.clientId, new.userId, new.login) == (old.clientId, old.userId, old.login)
    assert new.expiresAt > new.obtainedAt
    form = formOf(api.requestsTo("token")[0])
    assert form == {"client_id": "fixtureclientid", "grant_type": "refresh_token", "refresh_token": "fake-refresh-token"}


@pytest.mark.parametrize("answer", [invalidRefresh, {"status": 401, "json": {"status": 401, "message": "Invalid refresh token"}}])
def testRefreshRefusedIsRejected(answer):
    api = FakeTwitchApi()
    api.refreshAnswers = [answer]
    assert refreshOnce(api, sampleTokens()) == ("rejected", None)


@pytest.mark.parametrize("trouble", ["503", "transport"])
def testRefreshThatCouldNotBeAnsweredIsUnreachable(trouble):
    api = FakeTwitchApi()
    if trouble == "503":
        api.refreshAnswers = [serverError(503)]
    else:
        api.raises["token"] = httpx.ConnectError
    assert refreshOnce(api, sampleTokens()) == ("unreachable", None)


def testTwoCallersWithTheSameStaleTokenMakeOneRefresh(tmp_path):
    async def scenario():
        async with eventSubEngine(tmp_path) as (engine, fake, api, words):
            assert await waitFor(lambda: engine.twitch.status == "connected")
            stale = engine.twitch.tokens.accessToken
            first, second = await asyncio.gather(engine.twitch.freshTokens(stale), engine.twitch.freshTokens(stale))
            assert api.refreshCount == 1 and first is second and first.accessToken == "fake-access-1"

    asyncio.run(scenario())


def testAStaleValidateRefreshesBeforeTheConnectAndSavesBeforeUse(tmp_path):
    async def scenario():
        async with eventSubEngine(tmp_path, before=lambda api, fake: setattr(api, "validateAnswers", [401, 200])) as (engine, fake, api, words):
            assert await waitFor(lambda: engine.twitch.status == "connected")
            assert api.refreshCount == 1 and api.savedBeforeUse and all(api.savedBeforeUse)
            for request in api.requestsTo("subscriptions"):
                assert request.headers["Authorization"] == "Bearer fake-access-1"
            assert json.loads((tmp_path / "tokens.json").read_text(encoding="utf-8"))["refreshToken"] == "fake-refresh-1"
            assert words == ["connecting", "connected"]

    asyncio.run(scenario())


def testARefusedRefreshNeedsANewLoginAndStopsTrying(tmp_path):
    def script(api, fake):
        api.validateAnswers, api.refreshAnswers = [401], [invalidRefresh]

    async def scenario():
        async with eventSubEngine(tmp_path, before=script) as (engine, fake, api, words):
            assert await waitFor(lambda: engine.twitch.status == "needsLogin")
            assert not (tmp_path / "tokens.json").exists()
            await asyncio.sleep(0.1)  # many backoff periods
            assert api.refreshCount == 1 and fake.connections == 0 and engine.twitch.status == "needsLogin"

    asyncio.run(scenario())


def testARefreshThatCouldNotBeAnsweredKeepsTheTokensAndRetries(tmp_path):
    def script(api, fake):
        api.validateAnswers, api.refreshAnswers = [401], [serverError(503), serverError(503), None]

    async def scenario():
        async with eventSubEngine(tmp_path, before=script) as (engine, fake, api, words):
            assert await waitFor(lambda: engine.twitch.status == "connected")
            assert api.refreshCount == 3 and api.issued == 1
            assert words == ["connecting", "error", "connected"]  # error stays through the retries
            assert json.loads((tmp_path / "tokens.json").read_text(encoding="utf-8"))["refreshToken"] == "fake-refresh-1"

    asyncio.run(scenario())


def testAValidateThatCannotBeAnsweredDoesNotBlockTheConnect(tmp_path):
    async def scenario():
        async with eventSubEngine(tmp_path, before=lambda api, fake: api.raises.update(validate=httpx.ConnectError)) as (engine, fake, api, words):
            assert await waitFor(lambda: engine.twitch.status == "connected")
            assert api.refreshCount == 0

    asyncio.run(scenario())


def testAHourlyValidateRefreshesWithoutDroppingTheSocket(tmp_path):
    async def scenario():
        script = lambda api, fake: setattr(api, "validateAnswers", [200, 401, 200])  # noqa: E731  connect, first hourly check, then good
        async with eventSubEngine(tmp_path, before=script, validateIntervalS=0.05) as (engine, fake, api, words):
            assert await waitFor(lambda: api.refreshCount == 1)
            assert await waitFor(lambda: api.validations >= 4)  # the loop keeps checking after the refresh
            assert fake.connections == 1 and engine.twitch.status == "connected" and words == ["connecting", "connected"]
            assert engine.twitch.tokens.accessToken == "fake-access-1"
            assert all(api.savedBeforeUse)

    asyncio.run(scenario())


def testASubscribe401RefreshesOnceAndRetriesThatSubscription(tmp_path):
    async def scenario():
        async with eventSubEngine(tmp_path, before=lambda api, fake: setattr(api, "subscriptionAnswers", [401, 202])) as (engine, fake, api, words):
            assert await waitFor(lambda: engine.twitch.status == "connected")
            sent = [r.headers["Authorization"] for r in api.requestsTo("subscriptions")]
            assert sent == ["Bearer fake-access-token"] + ["Bearer fake-access-1"] * 3
            assert api.refreshCount == 1 and len(api.subscriptions) == 3

    asyncio.run(scenario())


def testASecondSubscribe401AfterAGoodRefreshEndsTheLogin(tmp_path):
    async def scenario():
        async with eventSubEngine(tmp_path, before=lambda api, fake: setattr(api, "subscriptionAnswers", [401])) as (engine, fake, api, words):
            assert await waitFor(lambda: engine.twitch.status == "needsLogin")
            assert not (tmp_path / "tokens.json").exists()
            await asyncio.sleep(0.1)
            assert api.refreshCount == 1 and fake.connections == 1

    asyncio.run(scenario())


@pytest.mark.parametrize("state", ["rejected", "unreachable"])
def testARefreshAnswerThatLandsAfterADisconnectChangesNothing(tmp_path, monkeypatch, state):
    from pathlib import Path

    from plinkathon.config import Settings
    from plinkathon.twitch import TwitchSource

    async def scenario():
        source = TwitchSource(Path(tmp_path), lambda: Settings(), lambda event: "ok", lambda word: None)
        source.tokens = sampleTokens()

        async def lateAnswer(*args, **kwargs):
            source.tokens = None  # the streamer pressed Disconnect while the refresh was in flight
            source.setStatus("off")
            return state, None

        monkeypatch.setattr("plinkathon.twitchtokens.refreshTokens", lateAnswer)
        assert await source.freshTokens("fake-access-token") is None
        assert source.status == "off" and source.loginLost is False

    asyncio.run(scenario())
