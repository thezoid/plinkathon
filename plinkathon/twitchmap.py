# SPDX-License-Identifier: AGPL-3.0-or-later
"""Twitch notifications to InboundEvents. Pure: no clock, no network, never raises.

A changed or malformed payload maps to None, so a hostile or surprising frame can never
reach the engine as an exception (invariant 6, applied to sources). A gift's count is
its `total`; the gifter's months or running gift total is never read.
"""

from __future__ import annotations

from collections import OrderedDict
from typing import Callable

from .config import Settings, TwitchSettings, sameUserWindowSeconds
from .events import InboundEvent, normalizeTier

maxGiftCount = 10000  # the InboundEvent limit


def mapSub(event: dict, messageId: str) -> InboundEvent | None:
    if event["is_gift"]:
        return None  # the recipient of a gift: the gift event carried the count
    return InboundEvent(type="sub", user=event["user_name"], tier=event["tier"], source="twitch", id=f"twitch:{messageId}")


def mapGift(event: dict, messageId: str) -> InboundEvent:
    total = min(int(event["total"]), maxGiftCount)
    anonymous = bool(event["is_anonymous"]) or not event.get("user_name")
    return InboundEvent(
        type="gift",
        user="anonymous" if anonymous else event["user_name"],
        tier=event["tier"],
        count=total,
        fromBomb=total > 1,
        source="twitch",
        id=f"twitch:{messageId}",
    )


def mapResub(event: dict, messageId: str) -> InboundEvent:
    text = event["message"]["text"] or None
    return InboundEvent(type="resub", user=event["user_name"], tier=event["tier"], message=text, source="twitch", id=f"twitch:{messageId}")


mappers = {
    "channel.subscribe": mapSub,
    "channel.subscription.gift": mapGift,
    "channel.subscription.message": mapResub,
}


def mapNotification(subscriptionType: str, event: dict, messageId: str) -> InboundEvent | None:
    mapper = mappers.get(subscriptionType)
    if mapper is None:
        return None
    try:
        return mapper(event, messageId)
    except (KeyError, TypeError, ValueError, AttributeError):
        return None


tierRanks = {"1": 1, "2": 2, "3": 3, "prime": 1}


def tierNumber(tier: str) -> int:
    return tierRanks[normalizeTier(tier)]


class SubMemory:
    """What Twitch last told us about each viewer, so one real sub reported twice counts once.

    Keyed by Twitch user_id (names change). A record is a kind (paid, giftRecipient or message), the
    highest tier seen and the time. Records older than the window are forgotten, and at most maxEntries
    are kept, so a long stream cannot grow it without bound.
    """

    def __init__(self, windowMs: int = sameUserWindowSeconds * 1000, maxEntries: int = 5000):
        self.windowMs = windowMs
        self.maxEntries = maxEntries
        self.records: OrderedDict[str, dict] = OrderedDict()

    def prune(self, now: int) -> None:
        while self.records and now - next(iter(self.records.values()))["at"] >= self.windowMs:
            self.records.popitem(last=False)
        while len(self.records) > self.maxEntries:
            self.records.popitem(last=False)

    def priorFor(self, userId: str, now: int) -> dict | None:
        record = self.records.get(userId)
        return record if record is not None and now - record["at"] < self.windowMs else None

    def admit(self, kind: str, userId: str, tier: str, now: int, switches: TwitchSettings, countsMessages: bool) -> bool:
        """True when this event should drop a ball. Records the viewer either way."""
        if kind == "message" and not countsMessages:
            return False  # the subscribe half still counts the returning subscriber once
        self.prune(now)
        rank = tierNumber(tier)
        prior = self.priorFor(userId, now)
        emit = self.decide(kind, rank, prior, switches)
        self.remember(kind, userId, rank, now, prior)
        return emit

    def decide(self, kind: str, rank: int, prior: dict | None, switches: TwitchSettings) -> bool:
        if kind == "giftRecipient":
            return False  # the gift event already carried the count
        if prior is None:
            return True
        if kind == "message":
            return False  # the second half of one real sub, or a repeat: counted already
        return self.paidAgain(rank, prior, switches)

    @staticmethod
    def paidAgain(rank: int, prior: dict, switches: TwitchSettings) -> bool:
        """A paid subscribe for a viewer seen inside the window: an extra ball only when the streamer opted in."""
        if rank < prior["tier"]:
            return False
        isUpgrade = rank > prior["tier"] and switches.extraBallOnTierUpgrade
        if prior["kind"] == "message":
            return isUpgrade  # same tier is the other half of one resub
        if prior["kind"] == "giftRecipient":
            return isUpgrade or switches.extraBallOnPaidSwitch
        return isUpgrade if rank > prior["tier"] else switches.extraBallOnPaidSwitch

    def remember(self, kind: str, userId: str, rank: int, now: int, prior: dict | None) -> None:
        if prior is not None:
            rank = max(rank, prior["tier"])
            if kind == "message":
                kind = prior["kind"]  # a chat message never turns a paid or gifted record into a message
        self.records[userId] = {"kind": kind, "tier": rank, "at": now}
        self.records.move_to_end(userId)
        while len(self.records) > self.maxEntries:
            self.records.popitem(last=False)


def memoryKind(subscriptionType: str, event: dict) -> str | None:
    if subscriptionType == "channel.subscribe":
        return "giftRecipient" if event.get("is_gift") is True else "paid"
    if subscriptionType == "channel.subscription.message":
        return "message"
    return None


class TwitchMapper:
    """Turns a notification into at most one event, remembering each viewer so one real sub counts once."""

    def __init__(self, getSettings: Callable[[], Settings]):
        self.getSettings = getSettings
        self.memory = SubMemory()

    def interpret(self, subscriptionType: str, event: dict, messageId: str, now: int) -> InboundEvent | None:
        mapped = mapNotification(subscriptionType, event, messageId)
        kind = memoryKind(subscriptionType, event) if isinstance(event, dict) else None
        userId = event.get("user_id") if kind else None
        if not isinstance(userId, str) or not userId:
            return mapped  # gifts and anything without a stable viewer id skip the memory
        if mapped is None and kind != "giftRecipient":
            return None
        settings = self.getSettings()
        tier = mapped.tier if mapped else event.get("tier")
        admitted = self.memory.admit(kind, userId, tier, now, settings.twitch, settings.events.resubsCount)
        return mapped if admitted else None
