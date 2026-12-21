# SPDX-License-Identifier: AGPL-3.0-or-later
"""The three Twitch routes through the real app, with the fake Twitch HTTP API and a threaded fake EventSub.

TestClient runs the app's loop in its own thread, so the fake EventSub runs in a thread too
(fakeeventsub.runInThread). Nothing here reaches Twitch.
"""

import time

import httpx
import pytest
from faketwitch import approved, connectPath, connected, disconnectPath, formOf, pending, saveClientId, statusOf, statusPath, waitUntil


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


threeRoutes = [("POST", connectPath), ("POST", disconnectPath), ("GET", statusPath)]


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


def testGapShowsInStatusRoute(twitchClientFactory):
    client = twitchClientFactory(keepaliveS=0.05, watchdogS=0.3)
    connected(client)
    assert "gap" not in statusOf(client)
    client.eventSub.silence()
    assert waitUntil(lambda: client.eventSub.fake.connections == 2 and statusOf(client)["status"] == "connected")
    gap = statusOf(client)["gap"]
    assert set(gap) == {"start", "end"} and gap["start"].endswith("+00:00") and gap["end"].endswith("+00:00")
    client.post(disconnectPath, headers=client.authHeaders)
    assert "gap" not in statusOf(client)


def testALoginThatCannotBeSavedLeavesConnectingAndSaysSoInTheLog(twitchClient, capsys):
    def refuse(tokens):
        raise PermissionError("locked")

    twitchClient.engine.twitch.store.save = refuse
    saveClientId(twitchClient)
    twitchClient.api.pollAnswers = [approved]
    assert twitchClient.post(connectPath, headers=twitchClient.authHeaders).status_code == 200
    assert waitUntil(lambda: statusOf(twitchClient)["status"] == "error")
    assert twitchClient.engine.twitch.tokens is None
    out = capsys.readouterr().out
    assert "the login could not be saved" in out and "fake-access-sentinel" not in out


def lockTokenFile(client):
    """Makes deleting tokens.json fail like a file another program holds open. Returns the real delete."""
    store = client.engine.twitch.store
    realClear = store.clear

    def locked():
        raise PermissionError("locked")

    store.clear = locked
    return realClear


def testADisconnectThatCannotDeleteTheFileFailsCleanlyAndCanBeRepeated(twitchClient, capsys):
    connected(twitchClient)
    realClear = lockTokenFile(twitchClient)
    resp = twitchClient.post(disconnectPath, headers=twitchClient.authHeaders)
    assert (resp.status_code, resp.json()["detail"]) == (500, {"code": "deleteFailed"})
    assert statusOf(twitchClient)["status"] == "connected" and twitchClient.engine.twitch.tokens is not None
    assert (twitchClient.dataDir / "tokens.json").exists() and "tokens.json could not be deleted" in capsys.readouterr().out
    twitchClient.engine.twitch.store.clear = realClear
    assert twitchClient.post(disconnectPath, headers=twitchClient.authHeaders).json()["status"] == "off"
    assert not (twitchClient.dataDir / "tokens.json").exists()


def testCancellingALoginWithALockedStaleFileGoesOffInsteadOfSticking(twitchClient):
    connected(twitchClient)
    lockTokenFile(twitchClient)
    twitchClient.engine.twitch.endLogin()  # signed out in memory, the locked file stays (fileStuck)
    assert waitUntil(lambda: statusOf(twitchClient)["status"] == "needsLogin")
    twitchClient.api.pollAnswers = [pending]
    assert twitchClient.post(connectPath, headers=twitchClient.authHeaders).status_code == 200
    assert statusOf(twitchClient)["status"] == "connecting"
    resp = twitchClient.post(disconnectPath, headers=twitchClient.authHeaders)
    assert resp.status_code == 200 and resp.json()["status"] == "off"
    assert statusOf(twitchClient)["status"] == "off" and twitchClient.engine.twitch.tokens is None
    assert twitchClient.engine.twitch.fileStuck is True


def testSavingANewClientIdStillSignsOutWhenTheFileIsLocked(twitchClient):
    connected(twitchClient)
    lockTokenFile(twitchClient)
    saveClientId(twitchClient, "anotherappsclientid")  # asserts a 200
    assert waitUntil(lambda: statusOf(twitchClient)["status"] == "needsLogin")
    assert twitchClient.engine.twitch.tokens is None


def testADeadLoginWithALockedFileIsNotReloadedByTheRunLoop(twitchClient):
    connected(twitchClient)
    lockTokenFile(twitchClient)
    twitchClient.engine.twitch.endLogin()
    assert waitUntil(lambda: statusOf(twitchClient)["status"] == "needsLogin")
    time.sleep(0.15)
    assert twitchClient.engine.twitch.tokens is None and statusOf(twitchClient)["status"] == "needsLogin"
    assert len(twitchClient.api.requestsTo("validate")) <= 2
