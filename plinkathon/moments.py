# SPDX-License-Identifier: AGPL-3.0-or-later
"""Pure helpers for big moments (and later ghost balls). The engine calls them and keeps the state."""

from __future__ import annotations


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
