# SPDX-License-Identifier: AGPL-3.0-or-later
import hashlib
import hmac
import json
import re
import threading
import time

import pytest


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


def testViewerNameWithALoneSurrogateIsCleanedAtIntake(client, receiver):
    addOutput(client, method="GET", url="http://timer.local/add?u={user}", bodyTemplate="")
    client.put("/api/settings", headers=client.authHeaders, json={"board": {"enabled": False}})
    raw = rb'{"type":"sub","user":"a\ud800b"}'
    assert client.post("/api/events", headers={**client.authHeaders, "Content-Type": "application/json"}, content=raw).status_code == 200
    assert waitFor(lambda: receiver.requests)
    assert receiver.requests[0].url.query == b"u=ab"
    listing = client.get("/api/results", headers=client.authHeaders)
    assert listing.status_code == 200 and listing.json()[0]["user"] == "ab"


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


def readUntilDrop(ws, seconds=10.0):
    """Collect /ws messages until the first drop. A thread with a limit, so a missing message fails instead of hanging."""
    seen = []

    def pump():
        while True:
            seen.append(ws.receive_json())
            if seen[-1]["type"] == "drop":
                return

    reader = threading.Thread(target=pump, daemon=True)
    reader.start()
    reader.join(seconds)
    assert not reader.is_alive(), f"no drop within {seconds} s, saw {[m['type'] for m in seen]}"
    return [m for m in seen if m["type"] in ("widget", "moment", "drop")]


def hideWidgetWithShortBigMoments(client):
    animation = {"autoHide": True, "bigEventAt": 5, "bigEnterDurationMs": 100, "bigBeatMs": 200, "staggerMs": 0, "enterDurationMs": 100, "beatMs": 100}
    resp = client.put("/api/settings", headers=client.authHeaders, json={"animation": animation, "board": {"dropDurationMs": 800, "dropSpacingMs": 0}})
    assert resp.status_code == 200, resp.text
    client.engine.presence = "hidden"


def testBigGiftSendsEnterBigThenOneMomentThenTheDrop(client):
    hideWidgetWithShortBigMoments(client)
    with client.websocket_connect("/ws?role=dashboard") as ws:
        assert ws.receive_json()["type"] == "hello"
        client.post("/api/events", headers=client.authHeaders, json={"type": "gift", "user": "bomber", "count": 5})
        seen = readUntilDrop(ws)
    assert [m["type"] for m in seen] == ["widget", "moment", "drop"]
    assert seen[0] == {"type": "widget", "state": "enter", "sequence": "big"}
    moment = seen[1]
    assert set(moment["drop"]) == {"dropId", "user", "type", "tier", "count"}
    assert moment["drop"]["user"] == "bomber" and moment["drop"]["count"] == 5
    assert moment["drop"]["dropId"] == seen[2]["drop"]["dropId"]
    text = json.dumps(moment)
    assert "deliveries" not in text and "url" not in text and "headers" not in text


def testNormalSubSendsEnterNormalAndNoMoment(client):
    hideWidgetWithShortBigMoments(client)
    with client.websocket_connect("/ws?role=dashboard") as ws:
        assert ws.receive_json()["type"] == "hello"
        client.post("/api/events", headers=client.authHeaders, json={"type": "sub", "user": "small"})
        seen = readUntilDrop(ws)
    assert [m["type"] for m in seen] == ["widget", "drop"]
    assert seen[0] == {"type": "widget", "state": "enter", "sequence": "normal"}


@pytest.mark.parametrize("path", ["/overlay", "/dashboard", "/static/overlay.js", "/static/overlay.css", "/themes/neon.css"])
def testPagesAndScriptsAreAskedForAgainAfterAnUpgrade(client, path):
    first = client.get(path)
    assert first.status_code == 200 and first.headers["cache-control"] == "no-cache"
    again = client.get(path, headers={"If-None-Match": first.headers["etag"]})
    assert again.headers["cache-control"] == "no-cache" and again.status_code == (304 if path.startswith("/static/") else 200)


def testHelloCarriesTheVersion(client):
    version = client.get("/api/health").json()["version"]
    with client.websocket_connect("/ws?role=overlay") as ws:
        assert ws.receive_json()["version"] == version


def testNoPageRunsAScriptFromAnotherSite(client):
    """A script on this address can read the token when Trust this PC is on. FastAPI's own pages load one from a CDN."""
    assert [client.get(path).status_code for path in ("/docs", "/redoc", "/openapi.json")] == [404, 404, 200]
    for path in ("/dashboard", "/overlay"):
        page = client.get(path).text
        assert not re.findall(r'<(?:script|link)[^>]+(?:src|href)="(?:https?:)?//', page)
