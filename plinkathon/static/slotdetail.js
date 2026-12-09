// SPDX-License-Identifier: AGPL-3.0-or-later
// The per-slot effects row of the slot table: a toggle in each slot's row and, under an open row, a
// detail row with the slot's landing sound. It is a classic script
// loaded after soundfield.js and before dashboard.js, and it calls el, fieldShell, markDirty and ui
// from dashboard.js and soundControl and soundLevelOf from soundfield.js at call time, so it shares
// that global scope and must not reuse their top-level names. Field titles and the confetti option
// labels are read from the PlinkoSlot schema, so the copy is defined once, in config.py.

const slotEffectsText = {
  show: "Show effects",
  hide: "Hide effects",
  hint: "These apply when a ball lands in this slot, including balls already waiting. A landing sound set here also replaces the jackpot sound for this slot. Reduce motion turns all confetti off.",
};
const slotTableColumns = 7;

const slotPropOf = (key) => ui.schema.$defs.PlinkoSlot.properties[key];

// "Show effects" or "Hide effects" for slot i (0-based). onToggle runs on click.
function slotToggleButton(i, isOpen, onToggle) {
  const verb = isOpen ? slotEffectsText.hide : slotEffectsText.show;
  return el("button", {
    type: "button", class: "small ghost", text: verb, onclick: onToggle,
    "aria-expanded": String(isOpen), "aria-controls": `slotDetail-${i}`, "aria-label": `${verb} for slot ${i + 1}`,
  });
}

// The landing sound: the Look tab's control with the slot wording, so a slot with no file says so.
function slotLandField(slot, i) {
  const inputId = `slot-${i}-landSound`;
  const control = soundControl({
    value: slot.landSound ?? "", inputId, isSlot: true,
    playLabel: `Play slot ${i + 1} landing sound`,
    levelOf: () => soundLevelOf("landVolume"),
    onChange: (text) => { slot.landSound = text; markDirty(); },
  });
  return fieldShell(inputId, slotPropOf("landSound"), control);
}

// The detail row under slot i: three fields, then the hint across the whole box.
function slotDetailRow(slot, i) {
  const box = el("div", { class: "slotDetailBox" }, [
    slotLandField(slot, i),
  ]);
  return el("tr", { class: "slotDetail", id: `slotDetail-${i}` }, el("td", { colspan: String(slotTableColumns) }, box));
}
