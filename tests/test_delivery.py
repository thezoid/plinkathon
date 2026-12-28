# SPDX-License-Identifier: AGPL-3.0-or-later
"""Delivery rules for timers: skipping 0 second results and not retrying after a timeout that may have been applied."""

import asyncio
import json
import os
import shutil
import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import httpx
import pytest

from plinkathon.config import OutputTarget
from plinkathon.engine import Engine
from plinkathon.events import InboundEvent
from plinkathon.outputs import OutputDispatcher
from plinkathon.presets import outputPresets
from plinkathon.templates import buildPayload, templateValues

notRetried = "no answer within 3000 ms. Not retried, because the first try may have added the time. Check your timer, then resend if it's missing."


def sampleValues(**over):
    entry = {
        "dropId": "fixture01", "user": "fixture_viewer", "type": "sub", "tier": "1", "count": 1, "slotIndex": 3, "label": "1x",
        "color": "#5BC0EB", "mode": "multiply", "slotValue": 1, "baseMs": 90_000, "resultMs": 90_000,
        "jackpot": False, "instant": False, "source": "api", "eventId": None, "ts": 1_800_000_000_000,
    }
    entry.update(over)
    return templateValues(buildPayload(entry))


def targetWith(**over):
    return OutputTarget(url="http://timer.local/add", method="GET", sign=False, **over)


def deliverThrough(handler, target, values=None):
    """Runs deliver on a MockTransport (no socket is opened) and returns the record."""

    async def run():
        dispatcher = OutputDispatcher(httpx.MockTransport(handler))
        await dispatcher.start()
        try:
            return await dispatcher.deliver(target, values or sampleValues(), "secret")
        finally:
            await dispatcher.stop()

    return asyncio.run(run())


class Counter:
    def __init__(self, raises=None, status=200):
        self.calls = 0
        self.raises = raises
        self.status = status

    def __call__(self, request):
        self.calls += 1
        if self.raises:
            raise self.raises("slow", request=request)
        return httpx.Response(self.status, text="x")


def waitFor(predicate, timeout=6.0):
    end = time.time() + timeout
    while time.time() < end:
        if predicate():
            return True
        time.sleep(0.05)
    return False


def setUp(client, value=0, **over):
    """One output, and a board whose every slot multiplies by `value`. A full queue rolls at once, so no ball has to fall."""
    target = {"name": "Timer", "url": "http://timer.local/add", "bodyTemplate": '{"seconds":{resultSeconds}}', **over}
    slots = client.get("/api/settings/defaults").json()["board"]["slots"]
    slots = [{**slot, "mode": "multiply", "value": value} for slot in slots]
    body = {"outputs": {"targets": [target]}, "board": {"slots": slots, "maxQueuedBalls": 0}, "events": {"secondsPerSub": 90}}
    assert client.put("/api/settings", headers=client.authHeaders, json=body).status_code == 200


def results(client):
    return client.get("/api/results", headers=client.authHeaders).json()


def sendSub(client, user="a"):
    client.post("/api/events", headers=client.authHeaders, json={"type": "sub", "user": user})


# skipZero


def testZeroSecondResultIsSkippedThroughTheApp(client, receiver, tmp_path):
    setUp(client, skipZero=True)
    with client.websocket_connect("/ws?role=dashboard") as ws:
        assert ws.receive_json()["type"] == "hello"
        sendSub(client)
        message = ws.receive_json()
        while message["type"] != "delivery":
            message = ws.receive_json()
    assert set(message) == {"type", "dropId", "target", "ok", "status", "skipped"}
    assert message["skipped"] is True and message["ok"] is True and message["status"] is None
    assert receiver.requests == []
    record = results(client)[0]["deliveries"]["Timer"]
    assert (record["ok"], record["skipped"], record["status"], record["error"], record["attempts"]) == (True, True, None, None, 0)
    assert client.get("/api/public").json()["status"]["failingOutputs"] == []
    dropId = results(client)[0]["dropId"]
    assert client.post(f"/api/results/{dropId}/resend", headers=client.authHeaders).json() == {"resending": []}
    assert Engine(tmp_path).byId[dropId]["deliveries"]["Timer"]["skipped"] is True  # survives a restart


def testSkippedResultKeepsAFailingOutputFailing(client, receiver):
    receiver.status = 500
    setUp(client, value=1, skipZero=True, retries=0)
    sendSub(client, "first")
    assert waitFor(lambda: results(client) and results(client)[0]["deliveries"].get("Timer"))
    assert client.get("/api/public").json()["status"]["failingOutputs"] == ["Timer"]
    setUp(client, value=0, skipZero=True, retries=0)
    sendSub(client, "second")
    assert waitFor(lambda: results(client)[0]["user"] == "second" and results(client)[0]["deliveries"].get("Timer"))
    assert results(client)[0]["deliveries"]["Timer"]["skipped"] is True
    assert client.get("/api/public").json()["status"]["failingOutputs"] == ["Timer"]


def testZeroSecondResultIsSentWhenSkipIsOff(client, receiver):
    setUp(client)
    sendSub(client)
    assert waitFor(lambda: receiver.requests)
    assert json.loads(receiver.requests[0].content)["seconds"] == 0
    assert waitFor(lambda: results(client)[0]["deliveries"].get("Timer"))
    assert not results(client)[0]["deliveries"]["Timer"].get("skipped")


def testResultAboveZeroIsSentWhenSkipIsOn(client, receiver):
    setUp(client, value=1, skipZero=True)
    sendSub(client)
    assert waitFor(lambda: receiver.requests)
    assert json.loads(receiver.requests[0].content)["seconds"] == 90


def testSendTestFollowsTheSkipRule(client, receiver):
    client.put("/api/settings", headers=client.authHeaders, json={"events": {"secondsPerSub": 0}})
    target = {"name": "Draft", "url": "http://draft.local/x", "skipZero": True}
    record = client.post("/api/outputs/test", headers=client.authHeaders, json=target).json()
    assert record["ok"] is True and record["skipped"] is True and receiver.requests == []
    off = client.post("/api/outputs/test", headers=client.authHeaders, json={**target, "skipZero": False}).json()
    assert off["ok"] is True and not off.get("skipped") and len(receiver.requests) == 1


def testSkipComparesTheRenderedWholeSeconds():
    handler = Counter()
    record = deliverThrough(handler, targetWith(skipZero=True), sampleValues(resultMs=400))  # 400 ms renders as 0
    assert handler.calls == 0
    assert record == {"ok": True, "skipped": True, "status": None, "error": None, "attempts": 0, "ms": 0}


def testTimerPresetsSkipZeroAndTheOthersSetNothing():
    skipping = {preset["key"] for preset in outputPresets if preset["target"].get("skipZero") is True}
    assert skipping == {"subathonManager", "mixItUp", "stagetimer"}
    assert not any("skipZero" in preset["target"] for preset in outputPresets if preset["key"] not in skipping)


def testSkipZeroSchemaTextAndPlace():
    props = OutputTarget.model_json_schema()["properties"]
    assert props["skipZero"]["title"] == "Skip results of 0 seconds"
    assert props["skipZero"]["description"] == (
        "A ball that lands on 0 seconds sends nothing to this output. Turn this on for timers that turn 0 into a default amount, like Subathon Manager."
    )
    assert props["skipZero"]["default"] is False


# resendSafe and the timeout rule


@pytest.mark.parametrize("raises", [httpx.ReadTimeout, httpx.WriteTimeout])
def testTimeoutAfterTheRequestWentOutIsNotRetriedByDefault(raises):
    handler = Counter(raises)
    record = deliverThrough(handler, targetWith(retries=2))
    assert handler.calls == 1
    assert (record["ok"], record["attempts"], record["error"]) == (False, 1, notRetried)


@pytest.mark.parametrize("raises", [httpx.ReadError, httpx.WriteError, httpx.RemoteProtocolError])
def testDroppedConnectionAfterSendingIsNotRetriedByDefault(raises):
    handler = Counter(raises)
    record = deliverThrough(handler, targetWith(retries=2))
    assert handler.calls == 1
    assert (record["ok"], record["attempts"]) == (False, 1)
    assert record["error"] == "slow" + notRetried[len("no answer within 3000 ms"):]


def testDroppedConnectionIsRetriedWhenSafeToResend():
    handler = Counter(httpx.RemoteProtocolError)
    record = deliverThrough(handler, targetWith(retries=1, resendSafe=True))
    assert (handler.calls, record["attempts"], record["error"]) == (2, 2, "slow")


def testTimeoutIsRetriedWhenSafeToResend():
    handler = Counter(httpx.ReadTimeout)
    record = deliverThrough(handler, targetWith(retries=1, resendSafe=True))
    assert handler.calls == 2
    assert (record["ok"], record["attempts"], record["error"]) == (False, 2, "no answer within 3000 ms")


@pytest.mark.parametrize("raises", [httpx.ConnectTimeout, httpx.ConnectError])
def testNoConnectionIsStillRetried(raises):
    handler = Counter(raises)
    deliverThrough(handler, targetWith(retries=1))
    assert handler.calls == 2


@pytest.mark.parametrize("raises, status, expected", [
    (httpx.ReadTimeout, 200, True),
    (httpx.RemoteProtocolError, 200, True),
    (None, 502, True),
    (httpx.ConnectError, 200, False),
    (httpx.ConnectTimeout, 200, False),
    (None, 400, False),
    (None, 429, False),
])
def testFailureSaysWhetherTheTimerMayHaveActed(raises, status, expected):
    if raises is None:
        record = deliverThrough(Counter(status=status), targetWith(retries=0))
    else:
        record = deliverThrough(Counter(raises), targetWith(retries=0))
    assert (record["ok"], record["mayHaveApplied"]) == (False, expected)


def testMayHaveAppliedStaysTrueWhenALaterTryIsRefused():
    answers = iter([httpx.Response(503, text="x"), httpx.ConnectError("refused")])

    def handler(request):
        answer = next(answers)
        if isinstance(answer, Exception):
            raise answer
        return answer

    record = deliverThrough(handler, targetWith(retries=1))
    assert (record["attempts"], record["mayHaveApplied"]) == (2, True)


def testMayHaveAppliedSurvivesARestart(client, receiver, tmp_path):
    receiver.status = 500
    setUp(client, value=1, retries=0)
    sendSub(client)
    assert waitFor(lambda: results(client) and results(client)[0]["deliveries"].get("Timer"))
    dropId = results(client)[0]["dropId"]
    assert Engine(tmp_path).byId[dropId]["deliveries"]["Timer"]["mayHaveApplied"] is True


@pytest.mark.parametrize("over", [
    {"url": "http://[::1/x"},
    {"url": "http://"},
    {"headers": "Authorization: Bearer kéy"},
])
def testARequestThatCannotBeBuiltIsARecordNotAnException(over):
    handler = Counter()
    target = OutputTarget(**{"url": "http://timer.local/add", "method": "GET", "sign": False, "retries": 2, **over})
    record = deliverThrough(handler, target)  # `http://` only fails after MockTransport answers, so calls are not asserted
    assert (record["ok"], record["attempts"], record["mayHaveApplied"]) == (False, 1, False)
    assert record["error"].startswith("the request could not be built: ") and record["error"].endswith("Check the URL and Headers.")


@pytest.mark.parametrize("over", [
    {"url": "http://timer.local/add?u={user}"},
    {"method": "POST", "bodyTemplate": "u={user}"},
])
def testANameThatCannotBeEncodedIsARecordNotAnException(over):
    handler = Counter()
    target = OutputTarget(**{"url": "http://timer.local/add", "method": "GET", "sign": False, "retries": 2, **over})
    record = deliverThrough(handler, target, sampleValues(user="a\ud800b"))
    assert handler.calls == 0
    assert (record["ok"], record["attempts"], record["mayHaveApplied"]) == (False, 0, False)
    assert record["error"].startswith("the request could not be built: ") and record["error"].endswith("Check the URL, Headers and Body.")


@pytest.mark.parametrize("raises", [httpx.LocalProtocolError, httpx.UnsupportedProtocol])
def testALocalRefusalIsNotCalledMaybeApplied(raises):
    handler = Counter(raises)
    record = deliverThrough(handler, targetWith(retries=2))
    assert handler.calls == 1
    assert (record["ok"], record["attempts"], record["mayHaveApplied"]) == (False, 1, False)
    assert "Not retried" not in record["error"] and "slow" not in record["error"]


def testTestSendWithAStrayCharacterInAHeaderAnswersWithARecord(client):
    target = {"name": "Draft", "url": "http://timer.local/add", "method": "GET", "headers": "Authorization: Bearer kéy"}
    response = client.post("/api/outputs/test", headers=client.authHeaders, json=target)
    assert response.status_code == 200
    assert (response.json()["ok"], response.json()["mayHaveApplied"]) == (False, False)


def resendAndWait(client, previousAt):
    dropId = results(client)[0]["dropId"]
    assert client.post(f"/api/results/{dropId}/resend", headers=client.authHeaders).json() == {"resending": ["Timer"]}
    assert waitFor(lambda: results(client)[0]["deliveries"]["Timer"]["at"] != previousAt)
    return results(client)[0]["deliveries"]["Timer"]


def testRefusedResendKeepsTheWarningFromAnEarlierTryThatMayHaveApplied(client, receiver, tmp_path):
    receiver.status = 500
    setUp(client, value=1, retries=0)
    sendSub(client)
    assert waitFor(lambda: results(client) and results(client)[0]["deliveries"].get("Timer"))
    first = results(client)[0]["deliveries"]["Timer"]
    assert first["mayHaveApplied"] is True
    receiver.raises = httpx.ConnectError
    second = resendAndWait(client, first["at"])
    assert (second["ok"], second["mayHaveApplied"]) == (False, True)
    assert Engine(tmp_path).byId[results(client)[0]["dropId"]]["deliveries"]["Timer"]["mayHaveApplied"] is True  # and across a restart


def testRefusedResendAfterARefusedTryStillSaysNothingWasApplied(client, receiver):
    receiver.raises = httpx.ConnectError
    setUp(client, value=1, retries=0)
    sendSub(client)
    assert waitFor(lambda: results(client) and results(client)[0]["deliveries"].get("Timer"))
    first = results(client)[0]["deliveries"]["Timer"]
    assert first["mayHaveApplied"] is False
    assert resendAndWait(client, first["at"])["mayHaveApplied"] is False


def testServerErrorsRetryAndOtherClientErrorsDoNot():
    server = Counter(status=500)
    deliverThrough(server, targetWith(retries=1))
    assert server.calls == 2
    client = Counter(status=400)
    deliverThrough(client, targetWith(retries=1))
    assert client.calls == 1


def testTimerPresetsAreNeverSafeToResendYet():
    timers = [preset for preset in outputPresets if preset["key"] in ("subathonManager", "mixItUp", "stagetimer")]
    assert [preset["target"]["resendSafe"] for preset in timers] == [False, False, False]
    assert not any(preset["target"].get("resendSafe") for preset in outputPresets)


def testOutputCardFieldOrderAndCopy():
    props = OutputTarget.model_json_schema()["properties"]
    assert list(props) == [
        "name", "enabled", "fireOn", "method", "url", "headers", "bodyTemplate", "sign", "skipZero", "timeoutMs", "retries", "resendSafe",
    ]
    assert props["resendSafe"]["title"] == "Safe to resend"
    assert props["resendSafe"]["description"] == "Turn on only if this target ignores a result it already has, so a resend can't add the time twice."
    assert props["resendSafe"]["default"] is False
    assert props["retries"]["description"] == (
        "Tries again after a refused connection or a server error. After no answer in time, or a dropped or reset connection, "
        "it tries again only when Safe to resend is on, since the first try may have added the time."
    )


# a restart, a locked file and a system proxy


async def until(check):
    end = time.monotonic() + 6
    while not check():
        assert time.monotonic() < end, "timed out"
        await asyncio.sleep(0.02)


async def cutPower(engine):
    """Ends an engine without stop(), so nothing gets a last chance to save."""
    tasks = [*engine.tasks, *engine.inFlight.values(), *engine.outputs.tasks]
    for task in tasks:
        task.cancel()
    await asyncio.gather(*tasks, return_exceptions=True)


def engineWith(folder, handler, *targets):
    """An engine that is not started, with short waits. Its settings are on disk, for the engine that comes after a restart."""
    engine = Engine(folder, transport=httpx.MockTransport(handler))
    engine.settings.animation.enterDurationMs = engine.settings.animation.beatMs = 0
    engine.settings.board.dropDurationMs = 800
    engine.settings.outputs.targets = [targetWith(retries=0, **over) for over in targets]
    for target in engine.settings.outputs.targets:
        target.url = f"http://timer.local/{target.name}"
    engine.store.save(engine.settings)
    return engine


earlyAndLate = {"name": "early", "fireOn": "drop"}, {"name": "late", "fireOn": "land"}


@pytest.mark.parametrize("which, answer, sentTo, isOk", [
    ("early", "ok", ["/early", "/late"], True),
    ("early", "refused", ["/early", "/early", "/late"], True),  # nothing arrived, so a second try can't add the time twice
    ("early", "error", ["/early", "/late"], False),
    ("early", "never", ["/early", "/late"], False),
    ("late", "never", ["/early", "/late"], False),
])
def testASendCutOffByARestartIsNeitherDoubledNorLost(tmp_path, which, answer, sentTo, isOk):
    paths = []

    async def respond(request):
        paths.append(request.url.path)
        if request.url.path != f"/{which}" or paths.count(request.url.path) > 1 or answer == "ok":
            return httpx.Response(200)
        if answer == "refused":
            raise httpx.ConnectError("down", request=request)
        if answer == "never":
            await asyncio.sleep(60)
        return httpx.Response(500)

    async def run():
        first = engineWith(tmp_path, respond, *earlyAndLate)
        await first.start()
        first.handleEvent(InboundEvent(type="sub", user="a"))
        await until(lambda: f"/{which}" in paths and (answer == "never" or first.targetHealth))
        await cutPower(first)
        second = engineWith(tmp_path, respond, *earlyAndLate)
        await second.start()
        await until(lambda: second.recent and len(second.recent[0]["deliveries"]) == 2)
        await second.stop()

    asyncio.run(run())
    assert paths == sentTo
    [entry] = Engine(tmp_path).recent  # and the record is still there after one more restart
    record = entry["deliveries"][which]
    assert (record["ok"], record.get("mayHaveApplied")) == (isOk, None if isOk else True)


@pytest.mark.parametrize("maxQueuedBalls", [10, 0])  # a ball that falls, and a result that is settled at once
def testAStopAtAnyMomentLosesNoResultWithoutAWord(tmp_path, receiver, maxQueuedBalls):
    """A copy of the folder after each write is what a stop at that moment leaves behind."""
    folder, copies = tmp_path / "data", []

    def copyAfter(write):
        def writeAndCopy(*args, **kwargs):
            result = write(*args, **kwargs)
            copies.append(shutil.copytree(folder, tmp_path / f"stop{len(copies)}"))
            return result

        return writeAndCopy

    async def run():
        engine = engineWith(folder, receiver.handler, *earlyAndLate)
        engine.settings.board.maxQueuedBalls = maxQueuedBalls
        engine.saveQueue, engine.writeLog = copyAfter(engine.saveQueue), copyAfter(engine.writeLog)
        await engine.start()
        engine.handleEvent(InboundEvent(type="sub", user="a"))
        await until(lambda: engine.recent and len(engine.recent[0]["deliveries"]) == 2)
        await engine.stop()

    asyncio.run(run())
    assert len(copies) >= 6
    for copy in copies:
        revived = Engine(copy)
        assert len(revived.queue) + len(revived.recent) == 1, copy.name
        assert all(set(entry["deliveries"]) == {"early", "late"} and "outputs" not in entry for entry in revived.recent), copy.name


@pytest.mark.parametrize("before, after", [("drop", "land"), ("land", "drop")])
def testChangingSendWhenWhileABallFallsSendsItOnce(tmp_path, receiver, before, after):
    async def run():
        engine = engineWith(tmp_path, receiver.handler, {"name": "Timer", "fireOn": before})
        await engine.start()
        engine.handleEvent(InboundEvent(type="sub", user="a"))
        await until(lambda: engine.airborne and (before == "land" or receiver.requests))
        changed = engine.settings.model_copy(deep=True)
        changed.outputs.targets[0].fireOn = after
        engine.updateSettings(changed)
        await until(lambda: engine.recent and engine.recent[0]["deliveries"])
        await engine.stop()

    asyncio.run(run())
    assert len(receiver.requests) == 1


@pytest.mark.parametrize("log", ["unreadable", "another name"])
def testAWaitingBallIsNotSentAgainWhenTheLogCannotTell(tmp_path, log):
    """The first ball waits from before the restart. The second one comes after it."""
    sent = []

    async def run():
        waiting = engineWith(tmp_path, lambda request: None, *earlyAndLate)
        waiting.handleEvent(InboundEvent(type="sub", user="a"))
        if log == "unreadable":
            waiting.logPath.mkdir()  # stands in for a file that another program holds
        else:
            line = {"dropId": waiting.queue[0]["dropId"], "target": "the name it had before", "at": 1}
            waiting.logPath.write_text("".join(json.dumps({**line, "kind": kind, "ok": True}) + "\n" for kind in ("sending", "delivery")))

        def respond(request):
            sent.append((request.url.path, len(engine.recent)))
            return httpx.Response(200)

        engine = Engine(tmp_path, transport=httpx.MockTransport(respond))
        await engine.start()
        engine.handleEvent(InboundEvent(type="sub", user="b"))
        await until(lambda: len(engine.recent) == 2 and all(len({"early", "late"} & set(entry["deliveries"])) == 2 for entry in engine.recent))
        await engine.stop()
        return engine.recent[1]["deliveries"]["early"]

    record = asyncio.run(run())
    assert (record["ok"], record["mayHaveApplied"]) == (False, True)
    assert sorted(path for path, _ in sent) == ["/early", "/late", "/late"]
    [landedBefore] = [landed for path, landed in sent if path == "/early"]
    if log == "unreadable":
        assert landedBefore == 2  # it can't be written either, so the second ball's early output waits for the landing


def testAQueueFileThatIsInUseAtTheStartIsReadLater(tmp_path, monkeypatch):
    engineWith(tmp_path, lambda request: None).handleEvent(InboundEvent(type="sub", user="a"))
    realRead, refused = Path.read_text, []

    def readLater(self, *args, **kwargs):
        if self.name == "queue.json" and len(refused) < 2:
            refused.append(self)
            raise PermissionError(13, "in use")
        return realRead(self, *args, **kwargs)

    monkeypatch.setattr(Path, "read_text", readLater)
    assert [drop["user"] for drop in Engine(tmp_path).queue] == ["a"] and len(refused) == 2


def testABallThatLandedWhileTheQueueFileWasInUseDoesNotFallAgain(tmp_path, receiver, monkeypatch):
    realReplace, inUse, tries = os.replace, set(), []

    def replace(source, target):
        if Path(target).name in inUse:
            tries.append(target)
            raise PermissionError(13, "in use")
        return realReplace(source, target)

    monkeypatch.setattr(os, "replace", replace)

    (tmp_path / "results.jsonl").write_text('{"kind": "lan', encoding="utf-8")  # half a line from a power cut hides nothing after it

    async def run():
        engine = engineWith(tmp_path, receiver.handler, {"name": "Timer"})
        await engine.start()
        engine.handleEvent(InboundEvent(type="sub", user="a"))
        inUse.add("queue.json")
        await until(lambda: receiver.requests)
        started = time.monotonic()
        for i in range(50):
            engine.handleEvent(InboundEvent(type="sub", user=f"raider{i}"))
        assert time.monotonic() - started < 0.5  # a raid does not wait for the file once per ball
        await cutPower(engine)

    asyncio.run(run())
    assert tries and len(json.loads((tmp_path / "queue.json").read_text())) == 1  # the file still holds the ball that landed
    revived = Engine(tmp_path)
    assert (len(revived.recent), revived.queue) == (1, [])


@pytest.mark.parametrize("stepS", [-3600, 3600])
def testACorrectedClockChangesNoWaitAndNoCount(client, monkeypatch, stepS):
    """Windows sets its clock back or forward now and then. Every wait keeps its length, and a gift bomb still counts once."""
    engine, realTime = client.engine, time.time
    engine.settings.animation.autoHide, engine.presence = True, "hidden"
    engine.settings.animation.enterDurationMs, engine.settings.board.dropDurationMs = 600, 800
    engine.settings.events.giftBatchWindowMs = 500
    gift, viewer = {"type": "gift", "user": "a", "source": "bot"}, {"user_id": "7", "user_name": "seven", "tier": "1000"}

    def send(*events):
        assert client.post("/api/events", headers=client.authHeaders, json=list(events)).status_code == 200

    send({**gift, "count": 5}, {**gift, "user": "b"})  # a bomb whose five single gifts come later, and one gift in its batch window
    client.portal.call(engine.twitch.onNotification, "channel.subscribe", {**viewer, "is_gift": False}, "m1")
    assert waitFor(lambda: engine.presence == "entering")
    monkeypatch.setattr(time, "time", lambda: realTime() + stepS)
    send(*[gift] * 5)
    client.portal.call(engine.twitch.onNotification, "channel.subscription.message", {**viewer, "cumulative_months": 2}, "m2")
    assert waitFor(lambda: len(results(client)) == 3, timeout=9)
    assert not engine.queue and sorted((r["user"], r["count"]) for r in results(client)) == [("a", 5), ("b", 1), ("seven", 1)]
    assert abs(results(client)[0]["ts"] / 1000 - time.time()) < 60  # the times people see follow the clock


def testAFileInUseCostsNoLandingAndTheQueueIsSavedLater(client, receiver, monkeypatch, tmp_path, capsys):
    realReplace, inUse = os.replace, {"queue.json"}

    def replace(source, target):
        if Path(target).name in inUse:
            raise PermissionError(13, "in use")
        return realReplace(source, target)

    monkeypatch.setattr(os, "replace", replace)
    (tmp_path / "results.jsonl").mkdir()  # cannot be opened for writing either
    target = {"name": "Timer", "url": "http://timer.local/add"}
    client.put("/api/settings", headers=client.authHeaders, json={"outputs": {"targets": [target]}, "board": {"dropDurationMs": 800}})
    sendSub(client)
    assert waitFor(lambda: receiver.requests and results(client))
    assert client.engine.isQueueUnsaved
    inUse.clear()
    assert waitFor(lambda: not client.engine.isQueueUnsaved) and json.loads((tmp_path / "queue.json").read_text()) == []
    printed = capsys.readouterr().out
    assert printed.count("could not save queue.json") == 1 and "one landed line is missing" in printed


@pytest.mark.parametrize("status, location, isOk, mayHaveApplied", [
    (301, "https://timer.local/add?key=fake-secret", False, False),
    (308, None, False, False),
    (302, "https://timer.local/add?key=fake-secret", False, True),
    (302, "http://timer.local/done", True, None),  # how many apps answer a request they did take
    (303, "https://elsewhere.local/done", True, None),
])
def testAnAddressThatMovedIsNotASentResult(status, location, isOk, mayHaveApplied):
    answers = []

    def respond(request):
        answers.append(request.url)
        return httpx.Response(status, headers={"Location": location} if location else {})

    record = deliverThrough(respond, targetWith(retries=2))
    assert (record["ok"], record["status"], record.get("mayHaveApplied"), len(answers)) == (isOk, status, mayHaveApplied, 1)
    if location and not isOk:
        assert "https://timer.local" in record["error"] and "fake-secret" not in record["error"]


class Answer(BaseHTTPRequestHandler):
    def do_GET(self):
        self.rfile.read(int(self.headers.get("Content-Length") or 0))
        self.send_response(204)
        self.end_headers()

    do_POST = do_GET

    def log_message(self, *args):
        pass


def deliverToARealServer(**over):
    """Through the real transport, which checks more than the mock one."""

    async def run(port):
        dispatcher = OutputDispatcher()
        await dispatcher.start()
        try:
            return await dispatcher.deliver(OutputTarget(url=f"http://127.0.0.1:{port}/add", retries=0, **over), sampleValues(), "secret")
        finally:
            await dispatcher.stop()

    with HTTPServer(("127.0.0.1", 0), Answer) as server:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            return asyncio.run(run(server.server_address[1]))
        finally:
            server.shutdown()


def testASystemProxyIsNotAskedForAnAddressOnThisPc(monkeypatch):
    for name in ("HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY"):
        monkeypatch.setenv(name, "http://127.0.0.1:9")  # nothing listens there
    for name in ("NO_PROXY", "no_proxy"):
        monkeypatch.delenv(name, raising=False)
    record = deliverToARealServer(method="GET")
    assert record["ok"], record["error"]


def testAContentLengthLineIsLeftOut():
    record = deliverToARealServer(headers="Content-Length: 3\nX-Room: 7")
    assert record["ok"], record["error"]


def testAnUnknownFailureIsARecordAndNotAnException():
    record = deliverThrough(Counter(raises=lambda *args, **kwargs: RuntimeError("Authorization: fake-secret")), targetWith(retries=2))
    assert (record["ok"], record["attempts"], record["mayHaveApplied"]) == (False, 1, True)
    assert "RuntimeError" in record["error"] and "fake-secret" not in record["error"]
