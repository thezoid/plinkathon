# SPDX-License-Identifier: AGPL-3.0-or-later
"""The three Twitch routes through the real app, with the fake Twitch HTTP API and a threaded fake EventSub.

TestClient runs the app's loop in its own thread, so the fake EventSub runs in a thread too
(fakeeventsub.runInThread). Nothing here reaches Twitch.
"""

import time

import httpx
import pytest
from conftest import Receiver
from fakeeventsub import runInThread
from faketwitch import FakeTwitchApi, approved, formOf, pending
from fastapi.testclient import TestClient

from plinkathon.app import app
from plinkathon.engine import Engine

connectPath = "/api/sources/twitch/connect"
statusPath = "/api/sources/twitch/status"


def waitUntil(condition, seconds: float = 2.0) -> bool:
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        if condition():
            return True
        time.sleep(0.01)
    return bool(condition())


@pytest.fixture
def twitchClient(tmp_path):
    """A TestClient that behaves like another machine (every call needs authHeaders), with fake Twitch behind it."""
    eventSub, api, receiver = runInThread(), FakeTwitchApi(), Receiver()

    def factory():
        endpoints = api.endpoints(eventSub.url, pollIntervalS=0.01, backoffBaseS=0.01)
        engine = Engine(tmp_path, transport=httpx.MockTransport(receiver.handler), twitchEndpoints=endpoints)
        engine.store.settings.animation.autoHide = False
        engine.presence = "shown"
        return engine

    app.state.engineFactory = factory
    try:
        with TestClient(app) as testClient:
            testClient.engine = app.state.engine
            testClient.api = api
            testClient.eventSub = eventSub
            testClient.dataDir = tmp_path
            testClient.authHeaders = {"Authorization": f"Bearer {app.state.engine.settings.access.apiToken}"}
            yield testClient
    finally:
        eventSub.stop()


def saveClientId(client, clientId: str = "fixtureclientid") -> None:
    resp = client.put("/api/settings", headers=client.authHeaders, json={"twitch": {"clientId": clientId}})
    assert resp.status_code == 200


def statusOf(client) -> dict:
    return client.get(statusPath, headers=client.authHeaders).json()


def testConnectShowsCodeAndGoesLive(twitchClient):
    saveClientId(twitchClient)
    twitchClient.api.pollAnswers = [pending, approved]
    resp = twitchClient.post(connectPath, headers=twitchClient.authHeaders)
    assert resp.status_code == 200
    assert set(resp.json()) == {"userCode", "verificationUri", "expiresIn"}
    assert "fake-device-sentinel" not in resp.text
    assert waitUntil(lambda: statusOf(twitchClient)["status"] == "connected")
    assert statusOf(twitchClient)["configured"] is True
    assert (twitchClient.dataDir / "tokens.json").exists()
    for route in ("device", "token"):
        sent = twitchClient.api.requestsTo(route)
        assert sent
        for request in sent:
            form = formOf(request)
            assert form["client_id"] == "fixtureclientid" and form["scopes"] == "channel:read:subscriptions"
            assert not any("secret" in key for key in form)


disconnectPath = "/api/sources/twitch/disconnect"
threeRoutes = [("POST", connectPath), ("POST", disconnectPath), ("GET", statusPath)]


def connected(client) -> None:
    """Saves the Client ID, connects and waits until the fake user's approval has gone live."""
    saveClientId(client)
    assert client.post(connectPath, headers=client.authHeaders).status_code == 200
    assert waitUntil(lambda: statusOf(client)["status"] == "connected")


def testConnectWithoutAClientIdIs409NotConfigured(twitchClient):
    resp = twitchClient.post(connectPath, headers=twitchClient.authHeaders)
    assert (resp.status_code, resp.json()["detail"]) == (409, {"code": "notConfigured"})
    assert twitchClient.api.requests == []


@pytest.mark.parametrize("status", [400, 401])
def testTwitchRefusingTheClientIdIs400AndNeverOur401(twitchClient, status):
    saveClientId(twitchClient)
    twitchClient.api.routeStatus["device"] = status
    resp = twitchClient.post(connectPath, headers=twitchClient.authHeaders)
    assert (resp.status_code, resp.json()["detail"]) == (400, {"code": "clientRejected"})
    assert "fake twitch refusal text" not in resp.text


@pytest.mark.parametrize("trouble", ["status", "raises"])
def testTwitchBeingUnreachableIs502(twitchClient, trouble):
    saveClientId(twitchClient)
    if trouble == "status":
        twitchClient.api.routeStatus["device"] = 503
    else:
        twitchClient.api.raises["device"] = httpx.ConnectError
    resp = twitchClient.post(connectPath, headers=twitchClient.authHeaders)
    assert (resp.status_code, resp.json()["detail"]) == (502, {"code": "unreachable"})
    assert "fake twitch refusal text" not in resp.text and statusOf(twitchClient)["status"] == "off"


@pytest.mark.parametrize(("method", "path"), threeRoutes)
def testEveryRouteNeedsTheTokenFromAnotherMachine(twitchClient, method, path):
    assert twitchClient.request(method, path).status_code == 401
    assert twitchClient.request(method, path, headers=twitchClient.authHeaders).status_code not in (401, 403)


@pytest.mark.parametrize(("method", "path"), threeRoutes)
def testEveryRouteRefusesACrossSiteOrigin(twitchClient, method, path):
    saveClientId(twitchClient)
    headers = {**twitchClient.authHeaders, "Origin": "https://evil.example"}
    assert twitchClient.request(method, path, headers=headers).status_code == 403
    assert twitchClient.api.requestsTo("device") == []


def testDisconnectWhileALoginWaitsStopsItAndGoesOff(twitchClient):
    saveClientId(twitchClient)
    twitchClient.api.pollAnswers = [pending]
    twitchClient.post(connectPath, headers=twitchClient.authHeaders)
    assert waitUntil(lambda: len(twitchClient.api.requestsTo("token")) >= 2)
    assert statusOf(twitchClient)["status"] == "connecting"
    resp = twitchClient.post(disconnectPath, headers=twitchClient.authHeaders)
    assert resp.status_code == 200 and resp.json() == {"status": "off", "configured": True}
    seen = len(twitchClient.api.requestsTo("token"))
    time.sleep(0.1)
    assert len(twitchClient.api.requestsTo("token")) == seen
    assert twitchClient.api.requestsTo("revoke") == []


def testDisconnectWhileConnectedClosesTheSocketDeletesTokensAndRevokes(twitchClient):
    connected(twitchClient)
    assert (twitchClient.dataDir / "tokens.json").exists()
    resp = twitchClient.post(disconnectPath, headers=twitchClient.authHeaders)
    assert resp.status_code == 200 and resp.json() == {"status": "off", "configured": True}
    assert waitUntil(lambda: twitchClient.eventSub.fake.closedCount == 1)
    assert not (twitchClient.dataDir / "tokens.json").exists()
    revoked = twitchClient.api.requestsTo("revoke")
    assert [formOf(r) for r in revoked] == [{"client_id": "fixtureclientid", "token": "fake-access-sentinel"}]
    assert statusOf(twitchClient) == {"status": "off", "configured": True}


@pytest.mark.parametrize("trouble", ["status", "raises"])
def testARevokeThatFailsNeverFailsDisconnect(twitchClient, trouble):
    connected(twitchClient)
    if trouble == "status":
        twitchClient.api.routeStatus["revoke"] = 500
    else:
        twitchClient.api.raises["revoke"] = httpx.ConnectError
    resp = twitchClient.post(disconnectPath, headers=twitchClient.authHeaders)
    assert resp.status_code == 200 and resp.json()["status"] == "off"
    assert not (twitchClient.dataDir / "tokens.json").exists()


def testDisconnectTwiceAnswersBothTimes(twitchClient):
    connected(twitchClient)
    for _ in range(2):
        resp = twitchClient.post(disconnectPath, headers=twitchClient.authHeaders)
        assert resp.status_code == 200 and resp.json()["status"] == "off"
    assert len(twitchClient.api.requestsTo("revoke")) == 1


def testSavingANewClientIdCancelsAWaitingLogin(twitchClient):
    saveClientId(twitchClient)
    twitchClient.api.pollAnswers = [pending]
    twitchClient.post(connectPath, headers=twitchClient.authHeaders)
    assert waitUntil(lambda: len(twitchClient.api.requestsTo("token")) >= 2)
    saveClientId(twitchClient, "anotherappsclientid")
    seen = len(twitchClient.api.requestsTo("token"))
    time.sleep(0.1)
    assert len(twitchClient.api.requestsTo("token")) <= seen + 1
    assert waitUntil(lambda: statusOf(twitchClient)["status"] == "off")
    time.sleep(0.05)
    assert len(twitchClient.api.requestsTo("token")) <= seen + 1


def testNoCodeOrTokenLeavesTheApiOrTheLog(twitchClient, capsys):
    connected(twitchClient)
    sentinels = ("fake-device-sentinel", "fake-access-sentinel", "fake-refresh-sentinel", "FAKECODE")
    twitchClient.post(disconnectPath, headers=twitchClient.authHeaders)
    connected(twitchClient)
    headers = twitchClient.authHeaders
    seen = [twitchClient.get(path, headers=headers).text for path in (statusPath, "/api/settings", "/api/public")]
    seen.append(twitchClient.post("/api/settings/export", headers=headers, json=twitchClient.engine.settings.model_dump()).text)
    seen.append(capsys.readouterr().out)
    for text in seen:
        assert not any(sentinel in text for sentinel in sentinels)
