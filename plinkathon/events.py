# SPDX-License-Identifier: AGPL-3.0-or-later
"""Event intake: normalize inbound events, merge gift batches, dedupe.

Pure logic with an explicit clock so it is easy to test. The engine calls
receive() for each inbound event and flushDue() on a short interval.
"""

from __future__ import annotations

import uuid
from collections import OrderedDict
from typing import Literal

from pydantic import AliasChoices, BaseModel, Field, field_validator, model_validator

from .config import EventSettings, crossSourceWindowSeconds


class InboundEvent(BaseModel):
    """What other tools POST to /api/events. Common field names from other tools are accepted."""

    type: Literal["sub", "resub", "gift", "custom"] = "sub"
    user: str = Field("anonymous", validation_alias=AliasChoices("user", "username", "userName", "name", "gifter"))
    tier: str = "1"
    count: int = Field(1, ge=1, le=10000, validation_alias=AliasChoices("count", "gifts", "amount", "quantity"))
    seconds: float | None = Field(None, description="custom events only: base seconds to add")
    fromBomb: bool = Field(False, validation_alias=AliasChoices("fromBomb", "fromGiftBomb", "isBomb"))
    message: str | None = None
    source: str = "api"
    id: str | None = Field(None, description="optional dedupe key from the sending system")

    model_config = {"populate_by_name": True}

    @property
    def isTierless(self) -> bool:
        """A Kick event that did not send a tier. Kick has no tiers, so it is priced by its own base time."""
        return isKickSource(self.source) and "tier" not in self.model_fields_set

    @model_validator(mode="before")
    @classmethod
    def dropBlankTier(cls, data):
        """A tier sent as null, empty or only spaces counts as not sent. Other sources read that as tier 1 already."""
        if not isinstance(data, dict) or "tier" not in data:
            return data
        value = data["tier"]
        if value is not None and str(value).strip():
            return data
        return {key: item for key, item in data.items() if key != "tier"}

    @field_validator("tier", mode="before")
    @classmethod
    def normalizeTier(cls, value) -> str:
        return normalizeTier(value)

    @field_validator("type", mode="before")
    @classmethod
    def normalizeType(cls, value) -> str:
        text = str(value or "sub").strip().lower().replace("_", "").replace("-", "").replace(" ", "")
        aliases = {
            "subscription": "sub",
            "subscribe": "sub",
            "resubscription": "resub",
            "giftsub": "gift",
            "giftbomb": "gift",
            "communitygift": "gift",
            "subgift": "gift",
            "tip": "custom",
            "donation": "custom",
            "bits": "custom",
            "cheer": "custom",
        }
        return aliases.get(text, text)

    @field_validator("fromBomb", mode="before")
    @classmethod
    def looseBool(cls, value) -> bool:
        if isinstance(value, str):
            return value.strip().lower() in ("1", "true", "yes", "on")
        return bool(value)


def isKickSource(source: str) -> bool:
    return source.strip().lower() == "kick"


def encodable(text: str) -> str:
    """Drops what UTF-8 cannot hold (a lone surrogate), so the name is safe for the log, /api/results, /ws and every output."""
    return text.encode("utf-8", "ignore").decode("utf-8")


def normalizeTier(value) -> str:
    text = str(value if value is not None else "1").strip().lower()
    text = text.replace("tier", "").replace(" ", "")
    if text in ("prime", "twitchprime", "p"):
        return "prime"
    mapping = {"1000": "1", "2000": "2", "3000": "3", "": "1"}
    text = mapping.get(text, text)
    return text if text in ("1", "2", "3") else "1"


def tierMultiplier(tier: str, cfg: EventSettings) -> float:
    return {
        "1": cfg.tier1Multiplier,
        "2": cfg.tier2Multiplier,
        "3": cfg.tier3Multiplier,
        "prime": cfg.primeMultiplier,
    }.get(tier, cfg.tier1Multiplier)


def baseMsFor(unit: dict, cfg: EventSettings) -> int:
    if unit["type"] == "custom":
        return int((unit.get("seconds") or 0) * cfg.globalMultiplier * 1000)
    if unit.get("tierless"):
        return int(cfg.kickSecondsPerSub * unit["count"] * cfg.globalMultiplier * 1000)
    return int(cfg.secondsPerSub * tierMultiplier(unit["tier"], cfg) * unit["count"] * cfg.globalMultiplier * 1000)


def batchKey(unit: dict) -> tuple[str, str, str]:
    """Who is gifting, at which price, in which lane. A tierless Kick unit keeps its own price (none), and Kick shares nothing with other sources."""
    isKick = isKickSource(unit["source"])
    tier = "none" if unit.get("tierless") else unit["tier"]
    return (unit["user"].lower(), tier, "kick" if isKick else "")


def splitMs(totalMs: int, parts: int) -> list[int]:
    share, extra = divmod(totalMs, parts)
    return [share + (1 if i < extra else 0) for i in range(parts)]


class CrossSourceLedger:
    """Native Twitch against any other source: one real event reported by both counts once.

    The first report leaves credit under its side ("twitch" or "other"); a report from the opposite side
    within the window uses that credit up, one to one and oldest first. Two reports from the same side
    never match each other, so streamers without native Twitch see no change. Bounded by age and by
    maxEntries viewers.
    """

    def __init__(self, windowMs: int = crossSourceWindowSeconds * 1000, maxEntries: int = 5000):
        self.windowMs = windowMs
        self.maxEntries = maxEntries
        self.entries: OrderedDict[tuple, list[dict]] = OrderedDict()

    @staticmethod
    def sideOf(unit: dict) -> str:
        return "twitch" if unit.get("source") == "twitch" else "other"

    @staticmethod
    def keyFor(unit: dict) -> tuple | None:
        """None means never match: anonymous viewers (two anonymous gifts may be different people) and custom events.

        Kick never matches either. The ledger pairs native Twitch with a bot reporting the same Twitch sub,
        and a Kick viewer who shares a name with a Twitch viewer is a different person.
        """
        user = unit["user"].lower()
        if unit["type"] == "custom" or user == "anonymous" or isKickSource(unit.get("source", "")):
            return None
        tier = "1" if unit["tier"] == "prime" else unit["tier"]
        return (user, tier, "gift" if unit["type"] == "gift" else "paid")

    def consume(self, key: tuple, side: str, count: int, now: int) -> int:
        """Uses up credit left by the other side. Returns the part of count nobody reported yet."""
        entries = [e for e in self.entries.get(key, []) if e["expiresAt"] > now and e["remaining"] > 0]
        for entry in entries:
            if entry["side"] != side and count > 0:
                taken = min(count, entry["remaining"])
                entry["remaining"] -= taken
                count -= taken
        self.store(key, [e for e in entries if e["remaining"] > 0])
        return count

    def credit(self, key: tuple, side: str, count: int, now: int) -> None:
        entry = {"side": side, "remaining": count, "expiresAt": now + self.windowMs}
        self.store(key, self.entries.get(key, []) + [entry])

    def store(self, key: tuple, entries: list[dict]) -> None:
        if not entries:
            self.entries.pop(key, None)
            return
        self.entries[key] = entries
        self.entries.move_to_end(key)
        while len(self.entries) > self.maxEntries:
            self.entries.popitem(last=False)

    def shiftTimes(self, shiftMs: int) -> None:
        for entry in (e for entries in self.entries.values() for e in entries):
            entry["expiresAt"] += shiftMs

    def prune(self, now: int) -> None:
        for key in list(self.entries):
            self.store(key, [e for e in self.entries[key] if e["expiresAt"] > now])


class EventIntake:
    def __init__(self, dedupeSize: int = 1000):
        self.seenIds: OrderedDict[str, None] = OrderedDict()
        self.dedupeSize = dedupeSize
        self.openBatches: dict[tuple[str, str, str], dict] = {}
        self.bombBudget: dict[tuple[str, str, str], dict] = {}
        self.ledger = CrossSourceLedger()

    def isDuplicate(self, eventId: str | None) -> bool:
        if not eventId:
            return False
        if eventId in self.seenIds:
            return True
        self.seenIds[eventId] = None
        while len(self.seenIds) > self.dedupeSize:
            self.seenIds.popitem(last=False)
        return False

    def receive(self, event: InboundEvent, cfg: EventSettings, now: int) -> tuple[str, list[dict]]:
        """Returns (status, ready units). status is accepted, batched, duplicate, ignored or suppressed."""
        if self.isDuplicate(event.id):
            return "duplicate", []
        if event.type == "resub" and not cfg.resubsCount:
            return "ignored", []

        unit = {
            "unitId": uuid.uuid4().hex[:12],
            "eventId": event.id,
            "type": event.type,
            "user": encodable(event.user).strip() or "anonymous",
            "tier": event.tier,
            "count": event.count,
            "seconds": event.seconds,
            "message": event.message,
            "source": "kick" if isKickSource(event.source) else encodable(event.source),
            "tierless": event.isTierless,
        }
        key = batchKey(unit)
        if event.type == "gift":
            early = self.absorbEarlyRecipients(unit, key, cfg)
            self.recordBombBudget(unit, key, cfg, now, early)

        ledgerKey, side = self.ledger.keyFor(unit), self.ledger.sideOf(unit)
        if ledgerKey is not None:
            unit["count"] = self.ledger.consume(ledgerKey, side, unit["count"], now)
            if unit["count"] == 0:
                return "duplicate", []
        counted = unit["count"]
        status, ready = self.route(unit, event.count > 1, key, cfg, now)
        if ledgerKey is not None and status in ("accepted", "batched"):
            self.ledger.credit(ledgerKey, side, counted, now)
        return status, ready

    def absorbEarlyRecipients(self, unit: dict, key: tuple[str, str, str], cfg: EventSettings) -> int:
        """Kick only: recipient gifts that arrived before their mass gift sit in an open batch and belong to it.

        Takes up to the mass gift's size out of that batch and returns how many it took. The mass gift stays one unit.
        """
        batch = self.openBatches.get(key)
        isMassGift = unit["type"] == "gift" and unit["count"] > 1 and isKickSource(unit["source"])
        if not (isMassGift and cfg.suppressBombChildren and batch):
            return 0
        taken = min(batch["unit"]["count"], unit["count"])
        batch["unit"]["count"] -= taken
        if batch["unit"]["count"] == 0:
            del self.openBatches[key]
        return taken

    def recordBombBudget(self, unit: dict, key: tuple[str, str, str], cfg: EventSettings, now: int, early: int = 0) -> None:
        """A bomb or community gift from a bot or script: its later per-recipient events get eaten.

        Native Twitch sends no per-recipient gift events, so only other sources add budget. It is
        recorded in full even when Twitch already reported the bomb, because the bot's own
        per-recipient events still follow.
        """
        if unit["count"] <= 1 or not cfg.suppressBombChildren or unit["source"] == "twitch":
            return
        budget = self.bombBudget.get(key)
        remaining = (budget["remaining"] if budget and budget["expiresAt"] > now else 0) + unit["count"] - early
        self.bombBudget[key] = {"remaining": remaining, "expiresAt": now + cfg.bombSuppressSeconds * 1000}

    def route(self, unit: dict, isBomb: bool, key: tuple[str, str, str], cfg: EventSettings, now: int) -> tuple[str, list[dict]]:
        """Decides what happens to a counted unit: straight through, eaten by a bomb, or batched."""
        if unit["type"] != "gift" or isBomb:
            return "accepted", [unit]
        if self.eatenByBomb(unit, key, cfg, now):
            return "suppressed", []
        if cfg.giftBatchWindowMs <= 0:
            return "accepted", [unit]
        self.addToBatch(unit, key, cfg, now)
        return "batched", []

    def eatenByBomb(self, unit: dict, key: tuple[str, str, str], cfg: EventSettings, now: int) -> bool:
        if not cfg.suppressBombChildren or unit["source"] == "twitch":
            return False
        budget = self.bombBudget.get(key)
        if not (budget and budget["expiresAt"] > now and budget["remaining"] > 0):
            return False
        budget["remaining"] -= 1
        return True

    def addToBatch(self, unit: dict, key: tuple[str, str, str], cfg: EventSettings, now: int) -> None:
        batch = self.openBatches.get(key)
        if batch:
            batch["unit"]["count"] += 1
            batch["flushAt"] = now + cfg.giftBatchWindowMs
        else:
            self.openBatches[key] = {"unit": unit, "flushAt": now + cfg.giftBatchWindowMs}

    def shiftTimes(self, shiftMs: int) -> None:
        """The clock was set by this much: a waiting batch or budget keeps the time it had left."""
        for batch in self.openBatches.values():
            batch["flushAt"] += shiftMs
        for budget in self.bombBudget.values():
            budget["expiresAt"] += shiftMs
        self.ledger.shiftTimes(shiftMs)

    def flushDue(self, now: int, force: bool = False) -> list[dict]:
        ready = []
        for key in list(self.openBatches):
            batch = self.openBatches[key]
            if force or batch["flushAt"] <= now:
                ready.append(batch["unit"])
                del self.openBatches[key]
        for key in list(self.bombBudget):
            if self.bombBudget[key]["expiresAt"] <= now:
                del self.bombBudget[key]
        self.ledger.prune(now)
        return ready


def planDrops(unit: dict, cfg: EventSettings, plinkoEnabled: bool) -> tuple[bool, list[int]]:
    """Returns (useBoard, list of base ms per ball). useBoard False means add directly."""
    baseMs = baseMsFor(unit, cfg)
    if baseMs <= 0:
        return False, []
    if not plinkoEnabled or (unit["type"] == "custom" and not cfg.customEventsDrop):
        return False, [baseMs]
    if unit["count"] > 1 and not cfg.groupGiftBatches:
        balls = min(unit["count"], cfg.maxBallsPerBatch)
        return True, splitMs(baseMs, balls)
    return True, [baseMs]
