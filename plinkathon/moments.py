# SPDX-License-Identifier: AGPL-3.0-or-later
"""Pure helpers for big moments and ghost balls. The engine calls them and keeps the state."""

from __future__ import annotations

import random

from .config import PlinkoSlot
from .plinko import buildPath, pickSlot, systemRng

ghostLandMarginMs = 700  # with auto-hide on, a ghost must land this long before the widget wants to hide


def isBigUnit(unit: dict, threshold: int) -> bool:
    """A sub event at or above the threshold. A threshold of 0 is off; custom events (bits, tips) never count."""
    return threshold > 0 and unit["type"] != "custom" and unit["count"] >= threshold


def firstBigDrop(queue: list[dict]) -> dict | None:
    """The first queued drop marked big. A queue.json written before big moments has no key, so it reads as normal."""
    for drop in queue:
        if drop["state"] == "queued" and drop.get("big"):
            return drop
    return None


def nextQueued(queue: list[dict]) -> dict | None:
    """The drop the launcher would send next."""
    for drop in queue:
        if drop["state"] == "queued":
            return drop
    return None


def momentMessage(drop: dict, durationMs: int) -> dict:
    """The public moment message: the same fields the drop message already shows, nothing about deliveries."""
    fields = {k: drop.get(k) for k in ("dropId", "user", "type", "tier")}
    fields["count"] = drop.get("unitCount", drop["count"])
    return {"type": "moment", "kind": "incoming", "durationMs": durationMs, "drop": fields}


def attractMessage(slots: list[PlinkoSlot], durationMs: int, rng: random.Random = systemRng) -> dict:
    """A ghost ball's path. The server picks it, with the slot weights, so the overlay never rolls anything (invariant 1)."""
    index = pickSlot(slots, rng)
    return {"type": "attract", "path": buildPath(len(slots) - 1, index, rng), "slotIndex": index, "slotCount": len(slots), "durationMs": durationMs}


def ghostFitsBeforeHide(engine, now: int) -> bool:
    """With auto-hide on, a ghost is sent only when it lands before the widget wants to leave. It never extends the stay."""
    anim = engine.settings.animation
    if not anim.autoHide:
        return True
    staysUntil = max(engine.lastActivityMs + anim.holdAfterMs, engine.peekUntil)
    return now + engine.settings.board.dropDurationMs + ghostLandMarginMs <= staysUntil


def ghostDue(engine, now: int) -> bool:
    """True when an idle, shown widget with ghost balls on has waited ghostEveryMs since its last landing, launch or ghost."""
    anim = engine.settings.animation
    if not anim.ghostBalls or anim.reduceMotion or not engine.settings.board.enabled:
        return False
    if engine.presence != "shown" or engine.queue or engine.inFlight:
        return False
    lastBusyMs = max(engine.lastActivityMs, engine.lastLaunchMs, engine.lastGhostLandsMs)
    return now >= lastBusyMs + anim.ghostEveryMs and ghostFitsBeforeHide(engine, now)
