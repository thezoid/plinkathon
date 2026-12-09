# SPDX-License-Identifier: AGPL-3.0-or-later
"""Plinko math. The server picks the slot, the overlay just animates the path.

That keeps results fair and identical across every overlay (and still works
with no overlay open at all).
"""

from __future__ import annotations

import random

from .config import PlinkoSlot

systemRng = random.SystemRandom()


def pickSlot(slots: list[PlinkoSlot], rng: random.Random = systemRng) -> int:
    weights = [max(0.0, s.weight) for s in slots]
    if sum(weights) <= 0:
        weights = [1.0] * len(slots)
    return rng.choices(range(len(slots)), weights=weights, k=1)[0]


def buildPath(rows: int, slotIndex: int, rng: random.Random = systemRng) -> list[int]:
    """Left/right bounce per peg row (0 left, 1 right). Number of rights == slot index."""
    path = [1] * slotIndex + [0] * (rows - slotIndex)
    rng.shuffle(path)
    return path


def applySlot(slot: PlinkoSlot, baseMs: int) -> int:
    if slot.mode == "add":
        result = baseMs + int(slot.value * 1000)
    else:
        result = int(baseMs * slot.value)
    return max(0, result)


def odds(slots: list[PlinkoSlot]) -> list[float]:
    weights = [max(0.0, s.weight) for s in slots]
    total = sum(weights) or 1.0
    return [w / total for w in weights]


def expectedMs(slots: list[PlinkoSlot], baseMs: int) -> float:
    return sum(p * applySlot(s, baseMs) for p, s in zip(odds(slots), slots))


def rollDrop(slots: list[PlinkoSlot], baseMs: int, rng: random.Random = systemRng) -> dict:
    index = pickSlot(slots, rng)
    slot = slots[index]
    return {
        "slotIndex": index,
        "path": buildPath(len(slots) - 1, index, rng),
        "slotCount": len(slots),
        "label": slot.label,
        "color": slot.color,
        "mode": slot.mode,
        "slotValue": slot.value,
        "baseMs": baseMs,
        "resultMs": applySlot(slot, baseMs),
    }


def passThrough(baseMs: int) -> dict:
    """Used when the board is off: the event goes out at its base value."""
    return {
        "slotIndex": None,
        "path": None,
        "slotCount": 0,
        "label": "1x",
        "color": "#9B8AC4",
        "mode": "multiply",
        "slotValue": 1,
        "baseMs": baseMs,
        "resultMs": baseMs,
    }
