# SPDX-License-Identifier: AGPL-3.0-or-later
"""Event intake: normalize inbound events, merge gift batches, dedupe.

Pure logic with an explicit clock so it is easy to test. The engine calls
receive() for each inbound event and flushDue() on a short interval.
"""

from __future__ import annotations

import uuid
from collections import OrderedDict
from typing import Literal

from pydantic import AliasChoices, BaseModel, Field, field_validator

from .config import EventSettings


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
    return int(cfg.secondsPerSub * tierMultiplier(unit["tier"], cfg) * unit["count"] * cfg.globalMultiplier * 1000)


def splitMs(totalMs: int, parts: int) -> list[int]:
    share, extra = divmod(totalMs, parts)
    return [share + (1 if i < extra else 0) for i in range(parts)]


class EventIntake:
    def __init__(self, dedupeSize: int = 1000):
        self.seenIds: OrderedDict[str, None] = OrderedDict()
        self.dedupeSize = dedupeSize
        self.openBatches: dict[tuple[str, str], dict] = {}
        self.bombBudget: dict[tuple[str, str], dict] = {}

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
            "source": encodable(event.source),
        }
        key = (unit["user"].lower(), unit["tier"])

        if event.type != "gift":
            return "accepted", [unit]

        if event.count > 1:
            # A bomb or community gift. Later per-recipient events from this gifter get eaten.
            if cfg.suppressBombChildren:
                budget = self.bombBudget.get(key)
                remaining = (budget["remaining"] if budget and budget["expiresAt"] > now else 0) + event.count
                self.bombBudget[key] = {"remaining": remaining, "expiresAt": now + cfg.bombSuppressSeconds * 1000}
            return "accepted", [unit]

        if cfg.suppressBombChildren:
            budget = self.bombBudget.get(key)
            if budget and budget["expiresAt"] > now and budget["remaining"] > 0:
                budget["remaining"] -= 1
                return "suppressed", []

        if cfg.giftBatchWindowMs <= 0:
            return "accepted", [unit]

        batch = self.openBatches.get(key)
        if batch:
            batch["unit"]["count"] += 1
            batch["flushAt"] = now + cfg.giftBatchWindowMs
        else:
            self.openBatches[key] = {"unit": unit, "flushAt": now + cfg.giftBatchWindowMs}
        return "batched", []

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
