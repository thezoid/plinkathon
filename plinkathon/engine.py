# SPDX-License-Identifier: AGPL-3.0-or-later
"""The core of the monolith: event intake, the ball queue, result delivery, OBS and live clients.

Flow: event in -> intake (dedupe, gift grouping) -> roll the result -> queue ->
launch (overlay animates) -> land -> send to outputs, OBS and /ws.
The result is decided when the ball is queued, so a crash or restart never changes it.
"""

from __future__ import annotations

import asyncio
import json
import os
import shutil
import uuid
from collections import deque
from pathlib import Path
from typing import Iterator

import httpx
from fastapi import WebSocket

from . import __version__, paths
from .clock import nowMs, steadyMs
from .config import OutputTarget, Settings, SettingsStore, atomicWriteJson, longWaits, whenFree
from .events import EventIntake, InboundEvent, planDrops
from .moments import attractMessage, ghostDue, isBigUnit, momentMessage, nextQueued
from .obs import ObsClient
from .outputs import OutputDispatcher, cutOffRecord, neverArrived
from .plinko import passThrough, rollDrop
from .templates import buildPayload, render, templateValues
from .twitch import TwitchSource
from .twitchauth import TwitchEndpoints

packagedThemes = Path(__file__).parent / "themes"


def readLines(path: Path) -> Iterator[dict]:
    """The lines of a .jsonl file. One that a power cut left half written is skipped, so it hides nothing after it."""
    with whenFree(lambda: path.open(encoding="utf-8", errors="replace"), longWaits) as fh:
        for number, raw in enumerate(fh, 1):
            try:
                yield json.loads(raw)
            except ValueError:
                print(f"[plinkathon] {path.name} line {number} is unreadable, so it is skipped")


def emptyStats() -> dict:
    return {"drops": 0, "subs": 0, "baseMs": 0, "resultMs": 0, "jackpots": 0, "best": None}


class Engine:
    def __init__(
        self,
        root: Path | None = None,
        transport: httpx.AsyncBaseTransport | None = None,
        clock=steadyMs,
        twitchEndpoints: TwitchEndpoints | None = None,
    ):
        self.clock = clock  # for waits; the times on results are nowMs()
        self.root = root or paths.dataDir()
        self.store = SettingsStore(self.root / "settings.json")
        self.queuePath = self.root / "queue.json"
        self.logPath = self.root / "results.jsonl"
        self.themesDir = self.root / "themes"
        self.soundsDir = self.root / "sounds"
        self.intake = EventIntake()
        self.outputs = OutputDispatcher(transport)
        self.obs = ObsClient(lambda: self.settings.obs, self.onObsStatus, self.broadcastStatus)
        self.twitch = TwitchSource(self.root, lambda: self.settings, self.handleEvent, self.onTwitchStatus, twitchEndpoints)
        self.clients: dict[WebSocket, str] = {}
        self.queue: list[dict] = []
        self.savedIds: set[str] = set()  # the balls in queue.json as it is on disk
        self.isQueueUnsaved = False  # the last save failed, so tickLoop saves again
        self.isQueueUnread = False  # queue.json was in use at the start, so tickLoop reads it later and nothing may overwrite it
        self.unwritten: list[dict] = []  # lines for results.jsonl while it is in use, oldest first; tickLoop writes them
        self.isLogBehind = False  # the last write failed, which is printed once
        self.isLogUnread = False  # results.jsonl could not be read at the start
        self.inFlight: dict[str, asyncio.Task] = {}
        self.airborne: dict[str, dict] = {}  # dropId -> result entry while the ball falls
        self.earlySends: dict[str, dict] = {}  # dropId -> what was sent before a restart, for a ball that has to fall again
        self.sendWhen: dict[str, dict[str, str]] = {}  # dropId -> output name -> its fireOn when the ball started, while it falls
        self.lastLaunchMs = 0
        self.lastGhostLandsMs = 0  # when the latest ghost ball lands; ghosts touch nothing else
        self.recent: deque[dict] = deque(maxlen=200)
        self.byId: dict[str, dict] = {}
        self.stats = emptyStats()
        self.targetHealth: dict[str, dict] = {}
        self.tasks: list[asyncio.Task] = []
        # widget visibility: hidden -> entering -> shown -> exiting -> hidden
        self.presence = "hidden"
        self.presenceUntil = 0
        self.holds: dict[str, dict] = {}  # dropId -> announceAt, releaseAt, announced (memory only)
        self.lastActivityMs = 0
        self.peekUntil = 0
        self.ensureThemes()
        self.soundsDir.mkdir(parents=True, exist_ok=True)
        self.loadLog()
        self.loadQueue()
        self.forgetOldResults()
        if not self.settings.animation.autoHide and not self.queue:  # balls from before a restart wait for an entrance, so viewers see them fall
            self.presence = "shown"

    @property
    def settings(self) -> Settings:
        return self.store.settings

    # lifecycle

    async def start(self) -> None:
        await self.outputs.start()
        self.tasks = [
            asyncio.create_task(self.tickLoop()),
            asyncio.create_task(self.obs.runForever()),
            asyncio.create_task(self.twitch.runForever()),
        ]

    async def stop(self) -> None:
        for task in self.tasks + list(self.inFlight.values()):
            task.cancel()
        await asyncio.gather(*self.tasks, *self.inFlight.values(), return_exceptions=True)
        for unit in self.intake.flushDue(self.clock(), force=True):
            self.enqueueUnit(unit)  # keep any half-open gift batch
        if self.isQueueUnread:
            self.loadQueue()
        self.saveQueue(isRetry=True)
        lost = sum(drop["dropId"] not in self.savedIds for drop in self.queue)
        if lost:
            print(f"[plinkathon] queue.json is still in use, so waiting balls that are not in it are lost: {lost}")
        await self.twitch.close()
        await self.outputs.stop()
        if not self.flushLog(longWaits):
            print(f"[plinkathon] results.jsonl is still in use, so {len(self.unwritten)} of its lines are lost")

    # live clients

    async def connect(self, ws: WebSocket, role: str) -> None:
        await ws.accept()
        self.clients[ws] = role
        await ws.send_json(self.helloMessage())
        self.broadcastStatus()

    def disconnect(self, ws: WebSocket) -> None:
        self.clients.pop(ws, None)
        self.broadcastStatus()

    def helloMessage(self) -> dict:
        return {
            "type": "hello",
            "version": __version__,
            "config": self.settings.publicView(),
            "recent": [self.publicEntry(e) for e in list(self.recent)[:20]],
            "status": self.statusView(),
            "stats": self.stats,
            "presence": self.presence,
        }

    def statusView(self) -> dict:
        targets = [t for t in self.settings.outputs.targets if t.enabled]
        failing = [t.name for t in targets if self.targetHealth.get(t.name, {}).get("ok") is False]
        roles = list(self.clients.values())
        return {
            "obs": self.obs.status,
            "obsVersion": self.obs.obsVersion,
            "obsProblems": len(self.obs.sourceProblems),  # a count only: the names need the token
            "twitch": self.twitch.status,
            "overlays": roles.count("overlay"),
            "dashboards": roles.count("dashboard"),
            "queued": sum(1 for d in self.queue if d["state"] == "queued"),
            "inFlight": len(self.inFlight),
            "outputs": len(targets),
            "failingOutputs": failing,
            "presence": self.presence,
        }

    def broadcast(self, message: dict) -> None:
        for ws in list(self.clients):
            asyncio.create_task(self.safeSend(ws, message))

    async def safeSend(self, ws: WebSocket, message: dict) -> None:
        try:
            await ws.send_json(message)
        except Exception:
            self.clients.pop(ws, None)

    def broadcastStatus(self) -> None:
        self.broadcast({"type": "status", "status": self.statusView()})

    def onObsStatus(self, status: str) -> None:
        print(f"[plinkathon] OBS: {status}")
        self.broadcastStatus()

    def onTwitchStatus(self, word: str) -> None:
        print(f"[plinkathon] Twitch: {word}")
        self.broadcastStatus()

    @staticmethod
    def publicEntry(entry: dict) -> dict:
        """Result without delivery details (those need the API token)."""
        return {k: v for k, v in entry.items() if k != "deliveries"}

    # settings

    def updateSettings(self, newSettings: Settings) -> None:
        obsChanged = newSettings.obs != self.settings.obs
        clientChanged = newSettings.twitch.clientId != self.settings.twitch.clientId
        self.store.save(newSettings)
        if obsChanged or (newSettings.obs.enabled and self.obs.status.startswith("error")):
            self.obs.reconnect()  # after a refused password a save is a request to try again, whatever it changed
        if clientChanged:
            self.twitch.clientIdChanged(newSettings.twitch.clientId)
        names = {t.name for t in newSettings.outputs.targets}
        self.targetHealth = {k: v for k, v in self.targetHealth.items() if k in names}
        self.broadcast({"type": "config", "config": newSettings.publicView()})
        self.updatePresence()
        self.broadcastStatus()

    # intake

    def handleEvent(self, event: InboundEvent) -> str:
        status, units = self.intake.receive(event, self.settings.events, self.clock())
        for unit in units:
            self.enqueueUnit(unit)
        return status

    def enqueueUnit(self, unit: dict) -> None:
        board = self.settings.board
        useBoard, parts = planDrops(unit, self.settings.events, board.enabled)
        bigPending = isBigUnit(unit, self.settings.animation.bigEventAt)
        for baseMs in parts:
            countShare = unit["count"] if len(parts) == 1 else max(1, round(unit["count"] / len(parts)))
            if not useBoard:
                self.resolve(self.makeDrop(unit, passThrough(baseMs), countShare), instant=True)
            elif len(self.queue) >= board.maxQueuedBalls:
                self.resolve(self.makeDrop(unit, rollDrop(board.slots, baseMs), countShare), instant=True)
            else:
                drop = self.makeDrop(unit, rollDrop(board.slots, baseMs), countShare)
                if bigPending:  # one moment per unit, on its first queued ball
                    drop["big"], drop["unitCount"], bigPending = True, unit["count"], False
                self.queue.append(drop)
        self.saveQueue()

    def makeDrop(self, unit: dict, roll: dict, count: int) -> dict:
        jackpotAt = self.settings.board.jackpotAt
        ratio = roll["resultMs"] / roll["baseMs"] if roll["baseMs"] else 0
        return {
            "dropId": uuid.uuid4().hex[:12],
            "state": "queued",
            "user": unit["user"],
            "type": unit["type"],
            "tier": unit["tier"],
            "count": count,
            "source": unit.get("source"),
            "eventId": unit.get("eventId"),
            "jackpot": bool(jackpotAt) and roll["slotIndex"] is not None and ratio >= jackpotAt,
            **roll,
        }

    # widget visibility

    def wantsVisible(self, now: int) -> bool:
        anim = self.settings.animation
        return not anim.autoHide or bool(self.queue) or bool(self.inFlight) or now < self.lastActivityMs + anim.holdAfterMs or now < self.peekUntil

    def setPresence(self, state: str, now: int, lastsMs: int = 0, sequence: str = "normal") -> None:
        self.presence = state
        self.presenceUntil = now + lastsMs
        if state == "entering":
            self.broadcast({"type": "widget", "state": "enter", "sequence": sequence})
        elif state == "exiting":
            self.broadcast({"type": "widget", "state": "exit"})

    def updatePresence(self) -> None:
        anim = self.settings.animation
        now = self.clock()
        wanted = self.wantsVisible(now)
        if self.presence in ("hidden", "exiting") and wanted:
            head = nextQueued(self.queue)  # only a big ball that falls next gets the big entrance; one behind a normal ball is held when it gets to the front
            bigDrop = head if head and head.get("big") else None
            name = "big" if bigDrop else "normal"
            self.setPresence("entering", now, anim.entranceTotalMs(name), name)
            if bigDrop:  # the pause sits inside the big entrance's own time, so it is not added twice
                self.startHold(bigDrop, self.presenceUntil - anim.bigBeatMs, self.presenceUntil)
        elif self.presence == "entering" and now >= self.presenceUntil:
            self.presence = "shown"
        elif self.presence == "shown" and not wanted:
            self.setPresence("exiting", now, anim.exitTotalMs())
        elif self.presence == "exiting" and now >= self.presenceUntil:
            self.presence = "hidden"

    def startHold(self, drop: dict, announceAt: int, releaseAt: int) -> None:
        self.holds[drop["dropId"]] = {"announceAt": announceAt, "releaseAt": releaseAt, "announced": False}

    def announceMoments(self) -> None:
        """Hold a big ball that reached the head of the queue on a shown widget, and announce each hold once."""
        now = self.clock()
        head = nextQueued(self.queue)
        if self.presence == "shown" and head and head.get("big") and head["dropId"] not in self.holds:
            self.startHold(head, now, now + self.settings.animation.bigBeatMs)
        queued = {d["dropId"]: d for d in self.queue if d["state"] == "queued"}
        self.holds = {k: v for k, v in self.holds.items() if k in queued}
        for dropId, hold in self.holds.items():
            if not hold["announced"] and now >= hold["announceAt"]:
                hold["announced"] = True
                self.broadcast(momentMessage(queued[dropId], hold["releaseAt"] - hold["announceAt"]))

    def peek(self, seconds: float) -> None:
        """Show the widget for a while with no event, for positioning it in OBS or testing animations."""
        self.peekUntil = self.clock() + int(seconds * 1000)
        self.updatePresence()

    # launching and landing

    def launchReady(self) -> None:
        board = self.settings.board
        now = self.clock()
        if self.presence != "shown":
            return  # wait for the entrance to finish
        for drop in self.queue:
            if len(self.inFlight) >= board.maxBallsInFlight or now - self.lastLaunchMs < board.dropSpacingMs:
                break
            if drop["state"] != "queued":
                continue
            if drop.get("big") and drop["dropId"] not in self.holds:
                self.startHold(drop, now, now + self.settings.animation.bigBeatMs)  # a big ball is held even when it is not first in the queue
                self.announceMoments()
            hold = self.holds.get(drop["dropId"])
            if hold and now < hold["releaseAt"]:
                break  # a big ball waits out its pause and the balls behind it wait too
            self.holds.pop(drop["dropId"], None)
            drop["state"] = "falling"
            self.lastLaunchMs = now
            entry = self.makeEntry(drop, instant=False)
            self.airborne[drop["dropId"]] = entry
            self.inFlight[drop["dropId"]] = asyncio.create_task(self.fly(drop, board.dropDurationMs))
            self.broadcast({"type": "drop", "drop": {**self.publicEntry(entry), "path": drop["path"], "slotCount": drop["slotCount"], "durationMs": board.dropDurationMs}})
            self.sendEarly(drop, entry)

    def sendEarly(self, drop: dict, entry: dict) -> None:
        """Outputs that fire when the ball starts. A ball that falls again after a restart sends only what surely never arrived."""
        targets = [t for t in self.settings.outputs.targets if t.enabled]
        early = [t for t in targets if t.fireOn == "drop"]
        known = entry["deliveries"] = self.earlySends.pop(drop["dropId"], {})
        names = {t.name for t in self.settings.outputs.targets}
        if any(name not in names and not neverArrived(record) for name, record in known.items()):
            for target in early:  # one without a record may be the one that sent under the name that is gone
                known.setdefault(target.name, cutOffRecord(nowMs()))
        self.sendWhen[drop["dropId"]] = {t.name: t.fireOn for t in targets}
        for target in early:
            if neverArrived(known.get(target.name)):
                self.outputs.spawn(self.sendTo(target, entry))

    def maybeGhost(self) -> None:
        """Send a ghost ball's path to the overlays. Only a broadcast: no queue, result, output, OBS call or activity time."""
        now = self.clock()
        if not ghostDue(self, now):
            return
        board = self.settings.board
        self.lastGhostLandsMs = now + board.dropDurationMs
        self.broadcast(attractMessage(board.slots, board.dropDurationMs))

    async def fly(self, drop: dict, durationMs: int) -> None:
        try:
            await asyncio.sleep(durationMs / 1000)
            self.queue = [d for d in self.queue if d["dropId"] != drop["dropId"]]
            entry = self.airborne.pop(drop["dropId"], None) or self.makeEntry(drop, instant=False)
            self.land(entry)
            self.saveQueue()  # after the landing is in the log, so a stop in between leaves the ball in one of the two files
        finally:
            self.inFlight.pop(drop["dropId"], None)

    def resolve(self, drop: dict, instant: bool) -> dict:
        """Settle a result with no animation (board off, or the queue is full)."""
        entry = self.makeEntry(drop, instant=instant)
        self.land(entry)
        return entry

    def makeEntry(self, drop: dict, instant: bool) -> dict:
        keys = ["dropId", "user", "type", "tier", "count", "slotIndex", "label", "color", "mode", "slotValue", "baseMs", "resultMs", "jackpot", "source", "eventId"]
        entry = {k: drop.get(k) for k in keys}
        entry.update({"ts": nowMs(), "instant": instant, "deliveries": {}})
        return entry

    def land(self, entry: dict) -> None:
        entry["ts"] = nowMs()
        self.lastActivityMs = self.clock()
        self.recent.appendleft(entry)
        self.byId[entry["dropId"]] = entry
        if len(self.byId) > 400:
            self.forgetOldResults()
        self.countStats(entry)
        targets = self.landingTargets(entry)
        names = [*entry["deliveries"], *(t.name for t in targets if t.name not in entry["deliveries"])]
        self.writeLog({"kind": "landed", **self.publicEntry(entry), "outputs": names})  # with the names, a stop before a send starts shows as failed too
        self.broadcast({"type": "landed", "entry": self.publicEntry(entry), "stats": self.stats})
        for target in targets:
            self.outputs.spawn(self.sendTo(target, entry))
        self.notifyObs(entry)

    # outputs

    def landingTargets(self, entry: dict) -> list[OutputTarget]:
        """The outputs that get this result when it lands: all of them for a result that never fell. What went out at the start
        of the fall doesn't go again, and what waited for the landing still goes, even when Send when was changed in between."""
        when = self.sendWhen.pop(entry["dropId"], {})
        targets = [t for t in self.settings.outputs.targets if t.enabled and neverArrived(entry["deliveries"].get(t.name))]
        return [t for t in targets if entry["instant"] or when.get(t.name, t.fireOn) == "land"]

    async def sendTo(self, target: OutputTarget, entry: dict) -> None:
        values = templateValues(buildPayload(entry))
        previous = entry["deliveries"].get(target.name)
        isFalling = entry["dropId"] in self.sendWhen
        isLogged = self.writeLog({"kind": "sending", "dropId": entry["dropId"], "target": target.name, "at": nowMs()}, canWait=not isFalling)  # so a restart can tell what it cut off
        if not isLogged and isFalling:
            self.sendWhen[entry["dropId"]][target.name] = "land"  # after a restart this ball would send it again, so it waits for the landing
            return
        record = await self.outputs.deliver(target, values, self.settings.outputs.signingSecret)
        if previous and not previous["ok"] and previous.get("mayHaveApplied") is not False and not record["ok"]:
            record["mayHaveApplied"] = True  # an earlier try may have been applied, and a later failure does not undo that
        record["at"] = nowMs()
        entry["deliveries"][target.name] = record
        if not record.get("skipped"):  # nothing was sent, so a skip says nothing about the output's health
            self.targetHealth[target.name] = {"ok": record["ok"], "at": record["at"], "error": record["error"]}
        self.writeLog({"kind": "delivery", "dropId": entry["dropId"], "target": target.name, **record})
        self.broadcast({"type": "delivery", "dropId": entry["dropId"], "target": target.name, "ok": record["ok"], "status": record["status"], "skipped": record.get("skipped", False)})
        if not record["ok"]:
            print(f"[plinkathon] output '{target.name}' failed for {entry['user']}: {record['error']}")
        self.broadcastStatus()

    def resend(self, dropId: str, targetName: str | None = None) -> list[str]:
        entry = self.byId.get(dropId)
        if not entry:
            return []
        names = []
        for target in self.settings.outputs.targets:
            previous = entry["deliveries"].get(target.name)
            wanted = target.name == targetName if targetName else (previous is not None and not previous["ok"])
            if wanted:
                names.append(target.name)
                self.outputs.spawn(self.sendTo(target, entry))
        return names

    async def testOutput(self, target: OutputTarget) -> dict:
        slots = self.settings.board.slots
        best = max(range(len(slots)), key=lambda i: slots[i].value if slots[i].mode == "multiply" else 0)
        baseMs = int(self.settings.events.secondsPerSub * 1000)
        drop = {
            "dropId": "test" + uuid.uuid4().hex[:8], "user": "test_viewer", "type": "sub", "tier": "1", "count": 1,
            "source": "dashboard test", "eventId": None, "jackpot": False,
            **rollDrop([slots[best]], baseMs),
        }
        drop["slotIndex"] = best
        entry = self.makeEntry(drop, instant=True)
        values = templateValues(buildPayload(entry))
        record = await self.outputs.deliver(target, values, self.settings.outputs.signingSecret)
        return record

    # OBS

    def notifyObs(self, entry: dict) -> None:
        if not self.obs.connected:
            return
        cfg = self.settings.obs
        payload = buildPayload(entry)
        values = templateValues(payload)
        if cfg.lastDropTextSource:
            self.obs.enqueue(self.obs.setText, cfg.lastDropTextSource, render(cfg.lastDropTextTemplate, values))
        if cfg.dropMediaSource:
            self.obs.enqueue(self.obs.restartMedia, cfg.dropMediaSource)
        if entry["jackpot"] and cfg.jackpotMediaSource:
            self.obs.enqueue(self.obs.restartMedia, cfg.jackpotMediaSource)
        if cfg.broadcastCustomEvents:
            self.obs.enqueue(self.obs.broadcastCustomEvent, {"realm": "plinkathon", "type": "landed", "payload": payload})

    # background loop

    def tickOnce(self) -> None:
        for unit in self.intake.flushDue(self.clock()):
            self.enqueueUnit(unit)
        self.updatePresence()
        self.announceMoments()
        self.launchReady()
        self.maybeGhost()

    async def tickLoop(self) -> None:
        tick = 0
        while True:
            await asyncio.sleep(0.1)
            tick += 1
            try:
                self.tickOnce()
                if tick % 10 == 0:
                    self.catchUpFiles()
                if tick % 100 == 0:
                    self.broadcastStatus()
            except Exception as err:  # never let the loop die mid-stream
                print(f"[plinkathon] tick error: {err}")

    # persistence

    def catchUpFiles(self) -> None:
        """Once a second: what could not be read or written while a file was in use."""
        self.flushLog()
        if self.isQueueUnread:
            self.loadQueue(waits=())
        if self.isQueueUnsaved:
            self.saveQueue(isRetry=True)

    def saveQueue(self, isRetry: bool = False) -> None:
        """Never raises for a disk problem: a result that lands now matters more than a queue file that is a second old.
        While the file is in use only tickLoop and stop try again, because each try waits a moment and a raid saves hundreds of times."""
        if self.isQueueUnread or (self.isQueueUnsaved and not isRetry):
            return
        try:
            atomicWriteJson(self.queuePath, self.queue)
            self.savedIds = {drop["dropId"] for drop in self.queue}
            self.isQueueUnsaved = False
        except OSError as err:
            if not self.isQueueUnsaved:
                print(f"[plinkathon] could not save queue.json ({err.strerror}). Trying again every second.")
            self.isQueueUnsaved = True

    def loadQueue(self, waits=longWaits) -> None:
        """Puts the balls from before a restart in front, with the same results. A file in use is read later."""
        wasUnread, self.isQueueUnread = self.isQueueUnread, self.queuePath.exists()
        if not self.isQueueUnread:
            return
        try:
            waiting = self.readQueue(waits)
        except OSError as err:
            if not wasUnread:
                print(f"[plinkathon] could not read queue.json ({err.strerror}). Trying again every second.")
            return
        self.isQueueUnread, self.isQueueUnsaved = False, wasUnread  # new balls came in meanwhile, and none of them is in the file yet
        self.queue = waiting + self.queue
        self.savedIds = {drop["dropId"] for drop in waiting}
        if self.isLogUnread:  # what these had sent is not known, so nothing goes out a second time by itself
            early = [t.name for t in self.settings.outputs.targets if t.enabled and t.fireOn == "drop"]
            for drop in waiting:
                self.earlySends[drop["dropId"]] = {**{name: cutOffRecord(nowMs()) for name in early}, **self.earlySends.get(drop["dropId"], {})}

    def readQueue(self, waits) -> list[dict]:
        """Raises OSError while the file is in use. A damaged one is kept as a copy."""
        text = whenFree(lambda: self.queuePath.read_text(encoding="utf-8", errors="replace"), waits)
        try:
            return [{**drop, "state": "queued"} for drop in json.loads(text) if drop["dropId"] not in self.byId]
        except Exception as err:  # bad hand edit, or half a file
            backup = self.queuePath.with_suffix(".broken.json")
            whenFree(lambda: os.replace(self.queuePath, backup), waits)
            print(f"[plinkathon] queue.json was unreadable ({err}); moved to {backup.name}")
            return []

    def writeLog(self, line: dict, canWait: bool = True) -> bool:
        """False while the file is in use. The line is then written later, in its place, unless it can't wait."""
        self.unwritten.append(line)
        if self.flushLog():
            return True
        if not canWait:
            self.unwritten.pop()
        return False

    def flushLog(self, waits=()) -> bool:
        """Never raises for a disk problem, for the same reason as saveQueue."""
        if not self.unwritten:
            return True
        try:
            whenFree(self.appendLines, waits)
        except OSError as err:
            if not self.isLogBehind:
                print(f"[plinkathon] could not write to results.jsonl ({err.strerror}). Trying again every second.")
            self.isLogBehind = True
            return False
        self.unwritten, self.isLogBehind = [], False
        return True

    def appendLines(self) -> None:
        self.logPath.parent.mkdir(parents=True, exist_ok=True)
        with self.logPath.open("ab+") as fh:
            if fh.tell():
                fh.seek(-1, os.SEEK_END)
                if fh.read(1) != b"\n":  # a power cut or a full disk left half a line: end it, or the next one would be lost with it
                    fh.write(b"\n")
            fh.write(b"".join(json.dumps(line).encode() + b"\n" for line in self.unwritten))

    def loadLog(self) -> None:
        if not self.logPath.exists():
            return
        sends: dict[str, dict] = {}  # dropId -> output name -> record; an early output is sent before the landing
        try:
            for line in readLines(self.logPath):
                dropId, kind = line.get("dropId"), line.get("kind")
                records = sends.setdefault(dropId, {})
                if kind == "landed" and dropId not in self.byId:  # a full disk can leave a line there twice
                    for name in line.get("outputs", []):
                        records.setdefault(name, cutOffRecord(line["ts"]))  # until its own lines say more
                    entry = {**{k: v for k, v in line.items() if k not in ("kind", "outputs")}, "deliveries": records}
                    self.recent.appendleft(entry)
                    self.byId[dropId] = entry
                    self.countStats(entry)
                elif kind == "sending":
                    records[line["target"]] = cutOffRecord(line["at"])  # until its delivery line says more
                elif kind == "delivery":
                    record = {k: line.get(k) for k in ("ok", "status", "error", "attempts", "ms", "at", "mayHaveApplied")}
                    if line.get("skipped"):
                        record["skipped"] = True
                    records[line["target"]] = record
        except Exception as err:
            print(f"[plinkathon] results.jsonl partly unreadable ({err})")
            self.isLogUnread = True
        self.earlySends = {dropId: records for dropId, records in sends.items() if dropId not in self.byId}

    def forgetOldResults(self) -> None:
        if self.isQueueUnread:
            return  # it may hold balls that landed long ago, and only byId can tell
        live = {e["dropId"] for e in self.recent}
        self.byId = {k: v for k, v in self.byId.items() if k in live}

    def countStats(self, entry: dict) -> None:
        s = self.stats
        s["drops"] += 1
        if entry.get("type") != "custom":
            s["subs"] += entry.get("count") or 0
        s["baseMs"] += entry.get("baseMs") or 0
        s["resultMs"] += entry.get("resultMs") or 0
        s["jackpots"] += 1 if entry.get("jackpot") else 0
        if not s["best"] or (entry.get("resultMs") or 0) > s["best"]["resultMs"]:
            s["best"] = {"user": entry.get("user"), "label": entry.get("label"), "resultMs": entry.get("resultMs") or 0}

    def ensureThemes(self) -> None:
        if not self.themesDir.exists() and packagedThemes.exists():
            shutil.copytree(packagedThemes, self.themesDir)

    def listThemes(self) -> list[str]:
        if not self.themesDir.exists():
            return []
        return sorted(p.name for p in self.themesDir.glob("*.css") if p.is_file())
