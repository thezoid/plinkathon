// SPDX-License-Identifier: AGPL-3.0-or-later
// What happens when a ball lands in a slot, chosen from the config the overlay holds at that moment.
// Every function here only answers a question and has no side effects: overlay.js asks, then plays,
// draws and throws. Slot effects are looked up by slot index at landing time and are never part of
// the roll, the drop message or queue.json, so an edit reaches balls that are already waiting.

// The slot a drop landed in. A pass-through result has no slot index, and a board that shrank while
// balls waited can leave an index past the end: both get an empty slot, so today's defaults apply.
function slotFor(config, drop) {
  const slots = config.slots || [];
  const index = drop.slotIndex;
  return Number.isInteger(index) && index >= 0 && index < slots.length ? slots[index] : {};
}

// Which sound a landing plays, as an ordered list to try. The slot's own file wins when it has one;
// the last entry is the global choice for this kind of landing, and its file name may be empty,
// which means the synthesized note at that volume. A file that cannot play is skipped by the caller.
function landingSound(config, drop, slot) {
  const o = config.overlay;
  const isJackpot = Boolean(drop.jackpot);
  const globalChoice = isJackpot
    ? { fileName: o.jackpotSound || "", volumePercent: o.jackpotVolume }
    : { fileName: o.landSound || "", volumePercent: o.landVolume };
  const choices = slot.landSound ? [{ fileName: slot.landSound, volumePercent: o.landVolume }, globalChoice] : [globalChoice];
  return { kind: isJackpot ? "jackpot" : "land", choices };
}
