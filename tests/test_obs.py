# SPDX-License-Identifier: AGPL-3.0-or-later
"""The OBS client against a fake obs-websocket v5 server (tests/fakeobs.py)."""

import asyncio
import json
import time
from contextlib import asynccontextmanager

import pytest

from fakeobs import FakeObs, ThreadedObs
from plinkathon import obs as obsModule
from plinkathon.config import ObsSettings
from plinkathon.obs import ObsClient


@pytest.fixture(autouse=True)
def quickRetries(monkeypatch):
    monkeypatch.setattr(obsModule, "retrySeconds", 0.05)


async def until(check, seconds=5.0):
    end = time.monotonic() + seconds
    while not check():
        assert time.monotonic() < end, "timed out"
        await asyncio.sleep(0.01)


@asynccontextmanager
async def running(fake, **settings):
    """The client, connected as soon as the fake accepts it. `client.cfg` can be replaced to act like a save."""
    await fake.start()
    client = ObsClient(lambda: client.cfg)
    client.cfg = ObsSettings(enabled=True, **{"port": fake.port, "password": "hunter2", **settings})
    client.log = []
    client.onStatus = client.log.append
    runner = asyncio.create_task(client.runForever())
    try:
        yield client
    finally:
        runner.cancel()
        await asyncio.gather(runner, return_exceptions=True)
        await fake.stop()


def testConnectsReadsTheVersionAndSendsATextOnce():
    async def scenario():
        fake = FakeObs()
        async with running(fake) as client:
            await until(lambda: client.connected and client.obsVersion)
            assert client.obsVersion == "30.2.3"
            client.enqueue(client.setText, "Last drop", "1:00:00")
            client.enqueue(client.setText, "Last drop", "1:00:00")
            client.enqueue(client.restartMedia, "Clip")
            await until(lambda: fake.of("TriggerMediaInputAction"))
            assert [d["inputSettings"]["text"] for d in fake.of("SetInputSettings")] == ["1:00:00"]

    asyncio.run(scenario())


@pytest.mark.parametrize("password, words", [("nope", "refused the password"), ("", "wants a password")])
def testARefusedPasswordStopsAfterOneLoginUntilSomeoneActs(password, words):
    async def scenario():
        fake = FakeObs()
        async with running(fake, password=password) as client:
            await until(lambda: client.status.startswith("error"))
            tries = client.log.count("connecting")
            await asyncio.sleep(0.5)  # ten retry delays
            assert words in client.status and client.log.count("connecting") == tries == 1
            assert fake.logins == (1 if password else 0)
            await client.retry()  # the button, with the same password
            assert client.log.count("connecting") == 2 and words in client.status
            client.cfg = client.cfg.model_copy(update={"password": "hunter2"})
            client.reconnect()  # a save
            await until(lambda: client.connected)

    asyncio.run(scenario())


def testObsThatIsClosedIsTriedAgain():
    async def scenario():
        fake = FakeObs()
        async with running(fake) as client:
            await until(lambda: client.connected)
            port = fake.port
            await fake.closeConnections()
            await fake.stop()
            await until(lambda: client.status.startswith("error"))
            await fake.start(port)
            await until(lambda: client.connected)

    asyncio.run(scenario())


def testRetryWhileConnectingOrConnectedDoesNotDropTheConnection():
    async def scenario():
        fake = FakeObs()
        async with running(fake) as client:
            while client.status != "connecting":
                await asyncio.sleep(0)  # until() would look too late, the login takes a few milliseconds
            await client.retry()
            assert client.connected
            await client.retry()
            await asyncio.sleep(0.2)
            assert client.connected and fake.logins == 1

    asyncio.run(scenario())


def testActionsGoOutOneAtATimeInOrder():
    async def scenario():
        fake = FakeObs()
        async with running(fake) as client:
            await until(lambda: client.obsVersion and fake.of("GetInputList"))
            fake.delayS = 0.05
            for number in range(5):
                client.enqueue(client.setText, "Last drop", f"drop {number}")
            unanswered = set()
            await until(lambda: unanswered.add(len(client.pending)) or client.lastText == {"Last drop": "drop 4"})
            assert unanswered <= {0, 1}  # each one went out only after OBS had answered the one before
            assert [d["inputSettings"]["text"] for d in fake.of("SetInputSettings")] == [f"drop {n}" for n in range(5)]

    asyncio.run(scenario())


def testATextCountsAsSentOnlyAfterObsSaysYes():
    async def scenario():
        fake = FakeObs()
        async with running(fake, lastDropTextSource="Last drop") as client:
            await until(lambda: client.obsVersion and fake.of("GetInputList"))
            fake.failures["SetInputSettings"] = (207, "OBS is not ready to perform the request.")
            await client.setText("Last drop", "a")
            assert client.lastText == {} and "not ready" in client.sourceProblems["Last drop"]
            fake.failures.clear()
            await client.setText("Last drop", "a")
            assert client.lastText == {"Last drop": "a"} and client.sourceProblems == {}

    asyncio.run(scenario())


def testATextObsMayHaveTakenLateIsNotRemembered(monkeypatch):
    """OBS can apply a text after we stopped waiting for its answer, so the text before it has to be sent again."""

    async def scenario():
        fake = FakeObs()
        async with running(fake) as client:
            await until(lambda: client.obsVersion and fake.of("GetInputList"))
            monkeypatch.setattr(obsModule, "answerSeconds", 0.1)
            await client.setText("Last drop", "a")
            fake.silent.add("SetInputSettings")
            await client.setText("Last drop", "b")
            fake.silent.clear()
            await client.setText("Last drop", "a")
            assert [d["inputSettings"]["text"] for d in fake.of("SetInputSettings")] == ["a", "b", "a"]

    asyncio.run(scenario())


def testAStrangeHostPutsNoAddressInTheStatus():
    """The status is on the public /ws, and the library's own error text quotes the whole address."""

    async def scenario():
        async with running(FakeObs(), host="someone@my-pc") as client:
            await until(lambda: client.status.startswith("error"))
            assert "my-pc" not in client.status and "ws://" not in client.status and "Host and Port" in client.status

    asyncio.run(scenario())


def testANewConnectionForgetsWhatTheOldOneSentAndNeverReplaysIt():
    async def scenario():
        fake = FakeObs()
        async with running(fake) as client:
            await until(lambda: client.obsVersion and fake.of("GetInputList"))
            await client.setText("Last drop", "same")
            fake.silent.add("SetInputSettings")
            client.enqueue(client.setText, "Last drop", "asked, never answered")
            client.enqueue(client.setText, "Last drop", "still waiting in line")
            await until(lambda: len(fake.of("SetInputSettings")) == 2)
            await fake.closeConnections()
            await until(lambda: not client.connected)
            client.enqueue(client.setText, "Last drop", "landed while OBS was gone")
            fake.silent.clear()
            await until(lambda: client.connected and len(fake.of("GetInputList")) == 2)
            await client.setText("Last drop", "same")
            assert [d["inputSettings"]["text"] for d in fake.of("SetInputSettings")] == ["same", "asked, never answered", "same"]

    asyncio.run(scenario())


def testAMissingSourceIsNamedAfterConnectingAndAfterALanding():
    async def scenario():
        fake = FakeObs()
        async with running(fake, lastDropTextSource="Lst drop", dropMediaSource="Clip") as client:
            await until(lambda: client.sourceProblems)
            assert list(client.sourceProblems) == ["Lst drop"] and 'no source named "Lst drop"' in client.sourceProblems["Lst drop"]
            fake.inputs.append("Lst drop")
            await client.setText("Lst drop", "x")
            assert client.sourceProblems == {}
            fake.inputs.remove("Clip")
            await client.restartMedia("Clip")
            assert list(client.sourceProblems) == ["Clip"]
            await fake.closeConnections()
            await until(lambda: not client.connected)
            assert client.sourceProblems == {}

    asyncio.run(scenario())


def testAFailedSourceListBlamesNoName():
    async def scenario():
        fake = FakeObs()
        fake.failures["GetInputList"] = (207, "OBS is not ready to perform the request.")
        async with running(fake, lastDropTextSource="Last drop") as client:
            await until(lambda: fake.of("GetInputList"))
            await asyncio.sleep(0.1)
            assert client.sourceProblems == {} and await client.listInputs() is None

    asyncio.run(scenario())


def saveObs(client, **settings):
    answer = client.put("/api/settings", headers=client.authHeaders, json={"obs": {"enabled": True, "password": "hunter2", **settings}, "board": {"enabled": False}})
    assert answer.status_code == 200, answer.text


def waitFor(check, seconds=5.0):
    end = time.monotonic() + seconds
    while not check():
        assert time.monotonic() < end, "timed out"
        time.sleep(0.02)


def testALandingReachesObsAndASourceNameNeverReachesThePublicStream(client):
    with ThreadedObs() as fake, client.websocket_connect("/ws?role=overlay") as ws:
        saveObs(client, port=fake.port, lastDropTextSource="Secret name", dropMediaSource="Clip")
        waitFor(lambda: client.engine.obs.sourceProblems)
        client.post("/api/events", headers=client.authHeaders, json={"type": "sub", "user": "tester"})
        waitFor(lambda: fake.of("BroadcastCustomEvent"))
        assert [r["requestType"] for r in fake.received if r["requestType"] not in ("GetVersion", "GetInputList")] == ["SetInputSettings", "TriggerMediaInputAction", "BroadcastCustomEvent"]
        assert client.get("/api/obs/problems").status_code == 401
        assert "Secret name" in client.get("/api/obs/problems", headers=client.authHeaders).json()["problems"][0]
        client.post("/api/widget/peek?seconds=1", headers=client.authHeaders)
        seen, counts = "", set()
        client.portal.call(client.engine.broadcast, {"type": "endOfTest"})
        while "endOfTest" not in seen:
            message = ws.receive_json()
            seen += json.dumps(message)
            counts.add((message.get("status") or {}).get("obsProblems"))
        assert 1 in counts and "Secret name" not in seen
        assert "Secret name" not in json.dumps(client.get("/api/public").json())


def testFetchSourcesTriesAgainAfterARefusedPassword(client):
    with ThreadedObs(password="right") as fake:
        saveObs(client, port=fake.port, password="wrong")
        waitFor(lambda: client.engine.obs.status.startswith("error"))
        assert "refused" in client.post("/api/obs/sources", headers=client.authHeaders).json()["status"] and fake.logins == 2
        fake.password = "wrong"  # changed in OBS to what Plinkathon has
        answer = client.post("/api/obs/sources", headers=client.authHeaders).json()
        assert answer["status"] == "connected" and [i["name"] for i in answer["inputs"]] == ["Last drop", "Clip"]


def testAnySaveTriesAgainAfterARefusedPassword(client):
    with ThreadedObs(password="right") as fake:
        saveObs(client, port=fake.port, password="wrong")
        waitFor(lambda: client.engine.obs.status.startswith("error"))
        fake.password = "wrong"  # changed in OBS to what Plinkathon has, so there is nothing to change here
        saveObs(client, port=fake.port, password="wrong")
        waitFor(lambda: client.engine.obs.connected)


def testAnotherSiteCannotMakeItLogInToObs(client):
    with ThreadedObs(password="right") as fake:
        saveObs(client, port=fake.port, password="wrong")
        waitFor(lambda: client.engine.obs.status.startswith("error"))
        foreign = {**client.authHeaders, "Origin": "https://evil.example"}
        assert client.post("/api/obs/sources", headers=foreign).status_code == 403
        assert client.get("/api/obs/sources", headers=client.authHeaders).status_code == 405  # an image or a link sends no Origin
        assert fake.logins == 1


def testFetchSourcesWaitsForTheAttemptWithTheNewSettings(monkeypatch):
    monkeypatch.setattr(obsModule, "openSeconds", 0.3)

    async def scenario():
        async def saySilent(reader, writer):
            await reader.read()
            writer.close()

        silent = await asyncio.start_server(saySilent, "127.0.0.1", 0)  # something else on the old port, that never answers
        fake = FakeObs()
        async with running(fake, port=silent.sockets[0].getsockname()[1]) as client:
            await until(lambda: client.status == "connecting")
            client.cfg = client.cfg.model_copy(update={"port": fake.port})
            client.reconnect()  # a save, and Fetch OBS sources right after it
            await client.retry()
            assert client.connected
        silent.close()

    asyncio.run(scenario())


def testASystemProxyIsNotUsedForObs(monkeypatch):
    for name in ("HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY"):
        monkeypatch.setenv(name, "http://127.0.0.1:9")  # nothing listens there
    for name in ("NO_PROXY", "no_proxy"):
        monkeypatch.delenv(name, raising=False)

    async def scenario():
        async with running(FakeObs()) as client:
            await until(lambda: client.connected)

    asyncio.run(scenario())
