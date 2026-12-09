# SPDX-License-Identifier: AGPL-3.0-or-later
import hashlib
import hmac
import json
import time


def waitFor(predicate, timeout=6.0):
    end = time.time() + timeout
    while time.time() < end:
        if predicate():
            return True
        time.sleep(0.05)
    return False


def addOutput(client, **over):
    target = {"name": "Timer", "url": "http://timer.local/add", "bodyTemplate": '{"user":"{user}","seconds":{resultSeconds}}', **over}
    resp = client.put("/api/settings", headers=client.authHeaders, json={"outputs": {"targets": [target]}, "board": {"dropDurationMs": 800, "dropSpacingMs": 0}})
    assert resp.status_code == 200, resp.text


def testPublicReadsNeedNoToken(client):
    assert client.get("/api/health").json()["license"] == "AGPL-3.0-or-later"
    public = client.get("/api/public").json()
    assert public["type"] == "hello" and "apiToken" not in json.dumps(public)
    assert client.get("/api/stats").json()["drops"] == 0


def testWritesNeedToken(client):
    # TestClient is not 127.0.0.1, so it behaves like another machine
    assert client.post("/api/events", json={"type": "sub"}).status_code == 401
    assert client.get("/api/settings").status_code == 401
    assert client.post("/api/events", headers=client.authHeaders, json={"type": "sub"}).status_code == 200


def testCrossSiteBlocked(client):
    resp = client.post("/api/events", headers={**client.authHeaders, "Origin": "https://evil.example"}, json={"type": "sub"})
    assert resp.status_code == 403


def testSettingsPartialUpdateKeepsSecrets(client):
    before = client.get("/api/settings", headers=client.authHeaders).json()
    after = client.put("/api/settings", headers=client.authHeaders, json={"events": {"secondsPerSub": 120}}).json()
    assert after["events"]["secondsPerSub"] == 120
    assert after["access"]["apiToken"] == before["access"]["apiToken"]
    assert client.put("/api/settings", headers=client.authHeaders, json={"board": {"slots": []}}).status_code == 422


def testDefaultsHaveNoSecrets(client):
    defaults = client.get("/api/settings/defaults").json()
    assert "apiToken" not in defaults["access"] and len(defaults["board"]["slots"]) == 9


def testSubLandsAndReachesOutput(client, receiver):
    addOutput(client)
    with client.websocket_connect("/ws?role=dashboard") as ws:
        assert ws.receive_json()["type"] == "hello"
        client.post("/api/events", headers=client.authHeaders, json={"type": "sub", "user": "tester", "tier": "1000"})
        seen = set()
        while not {"drop", "landed", "delivery"} <= seen:
            seen.add(ws.receive_json()["type"])
    sent = json.loads(receiver.requests[0].content)
    assert sent["user"] == "tester" and isinstance(sent["seconds"], int)
    result = client.get("/api/results", headers=client.authHeaders).json()[0]
    assert result["deliveries"]["Timer"]["ok"] is True
    assert client.get("/api/stats").json()["drops"] == 1


def testFailedOutputCanBeResent(client, receiver):
    receiver.status = 500
    addOutput(client, retries=0)
    client.put("/api/settings", headers=client.authHeaders, json={"board": {"enabled": False}})
    client.post("/api/events", headers=client.authHeaders, json={"type": "sub", "user": "x"})
    assert waitFor(lambda: client.get("/api/results", headers=client.authHeaders).json()[0]["deliveries"].get("Timer"))
    result = client.get("/api/results", headers=client.authHeaders).json()[0]
    assert result["deliveries"]["Timer"]["ok"] is False
    assert client.get("/api/public").json()["status"]["failingOutputs"] == ["Timer"]
    receiver.status = 200
    assert client.post(f"/api/results/{result['dropId']}/resend", headers=client.authHeaders).json()["resending"] == ["Timer"]
    assert waitFor(lambda: client.get("/api/results", headers=client.authHeaders).json()[0]["deliveries"]["Timer"]["ok"])


def testBoardOffPassesBaseValueThrough(client, receiver):
    addOutput(client)
    client.put("/api/settings", headers=client.authHeaders, json={"board": {"enabled": False}})
    client.post("/api/events", headers=client.authHeaders, json={"type": "gift", "user": "g", "count": 10})
    assert waitFor(lambda: receiver.requests)
    assert json.loads(receiver.requests[0].content)["seconds"] == 600


def testFullQueueRollsInstantly(client):
    client.put("/api/settings", headers=client.authHeaders, json={"board": {"maxQueuedBalls": 0}})
    client.post("/api/events", headers=client.authHeaders, json={"type": "sub", "user": "rush"})
    entry = client.get("/api/results", headers=client.authHeaders).json()[0]
    assert entry["instant"] is True and entry["slotIndex"] is not None


def testOutputTestUsesUnsavedTarget(client, receiver):
    record = client.post("/api/outputs/test", headers=client.authHeaders, json={"name": "Draft", "url": "http://draft.local/x", "sign": True}).json()
    assert record["ok"] and receiver.requests[-1].url.host == "draft.local"
    body = receiver.requests[-1].content
    secret = client.engine.settings.outputs.signingSecret
    expected = "sha256=" + hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
    assert receiver.requests[-1].headers["X-Plinkathon-Signature"] == expected


def testBadOutputUrlReported(client):
    record = client.post("/api/outputs/test", headers=client.authHeaders, json={"name": "Bad", "url": "ftp://nope"}).json()
    assert record["ok"] is False and "http" in record["error"]


def testGetHookAlwaysNeedsToken(client):
    assert client.get("/api/hook?type=sub&user=a").status_code == 401
    assert client.get(f"/api/hook?type=sub&user=a&tier=Tier%202&token={client.token}").json()["result"] == "accepted"


def testPeekAndThemes(client):
    client.put("/api/settings", headers=client.authHeaders, json={"animation": {"autoHide": True}})
    assert client.post("/api/widget/peek?seconds=2", headers=client.authHeaders).status_code == 200
    denied = client.get("/api/themes")
    assert denied.status_code == 401 and "folder" not in denied.text
    themes = client.get("/api/themes", headers=client.authHeaders).json()["files"]
    assert "neon.css" in themes
    assert client.get("/themes/neon.css").status_code == 200
    assert client.get("/themes/..%2Fsettings.json").status_code == 404


def testPagesServe(client):
    for path in ("/overlay", "/dashboard", "/favicon.ico"):
        assert client.get(path).status_code == 200


# keyframe check route

keyframeScale = '[{"opacity": 0, "scale": 0.6}, {"opacity": 1, "scale": 1}]'
keyframeFine = '[{"opacity": 0, "transform": "scale(0.6)"}, {"opacity": 1, "transform": "scale(1)"}]'


def checkKeyframes(client, body, **headers):
    return client.post("/api/keyframes/check", headers={**client.authHeaders, **headers}, json=body)


def testKeyframeCheckAnswersFromTheSameValidator(client):
    assert checkKeyframes(client, {"kind": "enter", "text": keyframeFine}).json() == {"ok": True, "message": ""}
    refused = checkKeyframes(client, {"kind": "enter", "text": keyframeScale})
    assert refused.status_code == 200
    assert refused.json() == {
        "ok": False,
        "message": "Entrance keyframes, frame 1: scale is not supported in OBS 30. Put it inside transform, like transform: scale(1.2).",
    }
    assert checkKeyframes(client, {"kind": "exit", "text": ""}).json() == {"ok": True, "message": ""}


def testKeyframeCheckRejectsBadRequests(client):
    assert checkKeyframes(client, {"kind": "big", "text": ""}).status_code == 422
    assert checkKeyframes(client, {"kind": "enter", "text": "x" * 65537}).status_code == 422


def testKeyframeCheckNeedsTheTokenAndASameSiteOrigin(client):
    body = {"kind": "enter", "text": keyframeFine}
    assert client.post("/api/keyframes/check", json=body).status_code == 401
    assert checkKeyframes(client, body, Origin="https://evil.example").status_code == 403
