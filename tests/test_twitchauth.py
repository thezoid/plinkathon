# SPDX-License-Identifier: AGPL-3.0-or-later
"""The device login against the fake Twitch HTTP API. Sleeps and the clock are injected, so nothing waits."""

import asyncio

import httpx
import pytest
from faketwitch import FakeTwitchApi, approved, denied, expired, formOf, invalidDevice, pending, serverError, slowDown, unknownRefusal

from plinkathon.tokens import TokenSet
from plinkathon.twitchauth import DeviceStart, finishLogin, startDevice

clientId = "fixtureclientid"


def run(api: FakeTwitchApi, work, **timings):
    """Runs `work(http, endpoints)` against the fake and returns its result."""

    async def scenario():
        endpoints = api.endpoints("ws://unused", **timings)
        async with httpx.AsyncClient(transport=endpoints.transport) as http:
            return await work(http, endpoints)

    return asyncio.run(scenario())


def fakeDevice(expiresIn: int = 1800) -> DeviceStart:
    return DeviceStart("fake-device-sentinel", "FAKECODE", "https://www.twitch.test/activate", expiresIn, 5)


def login(api: FakeTwitchApi, sleeps: list | None = None, monotonic=None, **timings):
    async def sleep(seconds):
        if sleeps is not None:
            sleeps.append(seconds)
        await asyncio.sleep(0)

    async def work(http, endpoints):
        extra = {"monotonic": monotonic} if monotonic else {}
        return await finishLogin(http, endpoints, clientId, fakeDevice(), sleep=sleep, clock=lambda: 5_000, **extra)

    return run(api, work, **timings)


def testStartDeviceGivesTheCodesAndHidesThemInRepr():
    api = FakeTwitchApi()
    code, device = run(api, lambda http, endpoints: startDevice(http, endpoints, clientId))
    assert code == "ok"
    assert (device.userCode, device.expiresIn, device.interval) == ("FAKECODE", 1800, 5)
    assert "fake-device-sentinel" not in repr(device) and "FAKECODE" not in repr(device)
    form = formOf(api.requests[0])
    assert form == {"client_id": clientId, "scopes": "channel:read:subscriptions"}


@pytest.mark.parametrize("status", [400, 401])
def testStartDeviceRefusedClientIdIsClientRejected(status):
    api = FakeTwitchApi()
    api.routeStatus["device"] = status
    assert run(api, lambda http, endpoints: startDevice(http, endpoints, clientId)) == ("clientRejected", None)


def testStartDeviceServerTroubleIsUnreachable():
    for setup in (lambda api: api.routeStatus.update(device=500), lambda api: api.raises.update(device=httpx.ConnectError)):
        api = FakeTwitchApi()
        setup(api)
        assert run(api, lambda http, endpoints: startDevice(http, endpoints, clientId)) == ("unreachable", None)


def testStartDeviceAnswerWithoutTheKeysIsUnreachable():
    api = FakeTwitchApi()
    api.deviceAnswer = lambda: httpx.Response(200, json={"user_code": "FAKECODE"})
    assert run(api, lambda http, endpoints: startDevice(http, endpoints, clientId)) == ("unreachable", None)


def testPendingThenApprovedGivesTokensAfterThreePolls():
    api = FakeTwitchApi()
    api.pollAnswers = [pending, pending, approved]
    result = login(api)
    assert isinstance(result, TokenSet)
    assert (result.userId, result.login, result.clientId) == ("1337", "fixture_channel", clientId)
    assert result.accessToken == "fake-access-sentinel" and result.refreshToken == "fake-refresh-sentinel"
    assert result.scopes == ["channel:read:subscriptions"]
    assert (result.obtainedAt, result.expiresAt) == (5_000, 5_000 + 14_400_000)
    polls = api.requestsTo("token")
    assert len(polls) == 3
    for request in polls:
        assert formOf(request) == {
            "client_id": clientId,
            "scopes": "channel:read:subscriptions",
            "device_code": "fake-device-sentinel",
            "grant_type": "urn:ietf:params:oauth:grant-type:device_code",
        }


def testSlowDownMakesTheNextWaitLonger():
    api = FakeTwitchApi()
    api.pollAnswers = [pending, slowDown, pending, approved]
    sleeps: list = []
    assert isinstance(login(api, sleeps), TokenSet)
    assert sleeps == [5, 5, 10, 10]


def testTheConfiguredPollIntervalReplacesTwitchsAndSlowDownAddsToIt():
    api = FakeTwitchApi()
    api.pollAnswers = [slowDown, approved]
    sleeps: list = []
    login(api, sleeps, pollIntervalS=0.5, slowDownStepS=2.0)
    assert sleeps == [0.5, 2.5]


@pytest.mark.parametrize("answer", [denied, expired, invalidDevice, unknownRefusal])
def testAnyOtherAnswerEndsTheLoginAfterOnePollAndKeepsNothing(answer):
    api = FakeTwitchApi()
    api.pollAnswers = [answer, approved]
    assert login(api) == "ended"
    assert len(api.requestsTo("token")) == 1
    assert api.requestsTo("validate") == []


@pytest.mark.parametrize("trouble", [serverError(503), {"raises": httpx.ConnectError}])
def testServerTroubleOnAPollIsRetriedAfterTheInterval(trouble):
    api = FakeTwitchApi()
    api.pollAnswers = [trouble, approved]
    sleeps: list = []
    assert isinstance(login(api, sleeps), TokenSet)
    assert len(api.requestsTo("token")) == 2 and len(sleeps) == 2


def testTheLoginExpiresWithoutAnotherPoll():
    api = FakeTwitchApi()
    api.pollAnswers = [pending]
    readings = iter([0.0, 1801.0])
    assert login(api, monotonic=lambda: next(readings)) == "expired"
    assert api.requestsTo("token") == []


def testPollsNeverOverlap():
    api = FakeTwitchApi()
    api.pollAnswers = [pending, pending, pending, approved]
    assert isinstance(login(api), TokenSet)
    assert api.maxInFlight == 1


def testNoSecretIsEverSent():
    api = FakeTwitchApi()
    api.pollAnswers = [pending, approved]
    login(api)
    for request in api.requests:
        sent = request.content.decode() + str(request.url) + str(dict(request.headers))
        assert "secret" not in sent.lower()


@pytest.mark.parametrize(
    "change",
    [
        {"clientId": "someoneelsesapp"},
        {"userId": ""},
        {"validateScopes": ["user:read:email"]},
        {"validateScopes": []},
    ],
)
def testALoginIsKeptOnlyWhenValidateNamesTheAppTheUserAndTheScope(change):
    api = FakeTwitchApi()
    for key, value in change.items():
        setattr(api, key, value)
    assert login(api) == "rejected"
    assert len(api.requestsTo("validate")) == 1


def testValidateRefusingTheTokenRejectsTheLogin():
    api = FakeTwitchApi()
    api.routeStatus["validate"] = 401
    assert login(api) == "rejected"
