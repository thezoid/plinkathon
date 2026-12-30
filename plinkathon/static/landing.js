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

// Whether this landing throws confetti. Reduce motion always wins; a slot set to Always or Never
// beats the global toggle; Auto (or an old config with no field) keeps the jackpot rule.
function wantsConfetti(config, drop, slot) {
  const a = config.animation;
  if (a.reduceMotion) return false;
  if (slot.confetti === "on") return true;
  if (slot.confetti === "off") return false;
  return Boolean(drop.jackpot) && Boolean(a.confetti);
}

const colorProbe = document.createElement("canvas").getContext("2d");

// A canvas silently ignores a fillStyle it cannot parse and keeps the previous one. Try the value
// after each of two different colors: a real color ends up the same both times (so #000 passes),
// a value the canvas refuses leaves each sentinel standing.
function isColor(value) {
  if (typeof value !== "string" || !value.trim()) return false;
  const results = ["#000000", "#ffffff"].map((sentinel) => {
    colorProbe.fillStyle = sentinel;
    colorProbe.fillStyle = value;
    return colorProbe.fillStyle;
  });
  return results[0] === results[1];
}

// The floating number takes the slot's number color when the canvas accepts it, else the slot color.
function floaterColorFor(slot, drop) {
  return isColor(slot.floaterColor) ? slot.floaterColor : drop.color;
}
