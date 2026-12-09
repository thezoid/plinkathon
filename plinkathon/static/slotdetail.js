// SPDX-License-Identifier: AGPL-3.0-or-later
// The per-slot effects row of the slot table: a toggle in each slot's row and, under an open row, a
// detail row with the slot's landing sound, confetti choice and number color. It is a classic script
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
const slotConfettiDefault = "auto";

const slotPropOf = (key) => ui.schema.$defs.PlinkoSlot.properties[key];
const slotIsHex = (value) => /^#[0-9a-f]{6}$/i.test(value);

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

// Confetti: auto, on or off. A draft with no value (an imported older file) shows auto.
function slotConfettiField(slot, i) {
  const prop = slotPropOf("confetti");
  const names = prop.enumLabels || {};
  const id = `slot-${i}-confetti`;
  const select = el("select", { id, onchange: (e) => { slot.confetti = e.target.value; markDirty(); } }, prop.enum.map((option) => el("option", { value: option, text: names[option] || option })));
  select.value = prop.enum.includes(slot.confetti) ? slot.confetti : slotConfettiDefault;
  return fieldShell(id, prop, select);
}

// Number color: picker, hex text and "Use slot color". An empty value means the slot's own color; the
// picker then shows that color as it is when the row is drawn. "Use slot color" is off while empty.
function slotColorField(slot, i) {
  const prop = slotPropOf("floaterColor");
  const id = `slot-${i}-floaterColor`;
  const own = String(slot.floaterColor ?? "");
  const slotColorNow = () => (slotIsHex(slot.color) ? slot.color : "#000000");
  const picker = el("input", { type: "color", "aria-label": `Slot ${i + 1} number color picker`, value: slotIsHex(own) ? own : slotColorNow() });
  const text = el("input", { id, value: own, placeholder: "Slot color", autocomplete: "off", spellcheck: "false", size: 8 });
  const clear = el("button", { type: "button", class: "small", text: "Use slot color" });
  const setValue = (value) => { slot.floaterColor = value; clear.disabled = !value; markDirty(); };
  clear.disabled = !own;
  picker.addEventListener("input", () => { text.value = picker.value.toUpperCase(); setValue(text.value); });
  text.addEventListener("input", () => { if (slotIsHex(text.value.trim())) picker.value = text.value.trim(); setValue(text.value.trim()); });
  clear.addEventListener("click", () => { text.value = ""; picker.value = slotColorNow(); setValue(""); });
  return fieldShell(id, prop, el("div", { class: "inline" }, [picker, text, clear]));
}

// The detail row under slot i: three fields, then the hint across the whole box.
function slotDetailRow(slot, i) {
  const box = el("div", { class: "slotDetailBox" }, [
    slotLandField(slot, i),
    slotConfettiField(slot, i),
    slotColorField(slot, i),
    el("p", { class: "hint", text: slotEffectsText.hint }),
  ]);
  return el("tr", { class: "slotDetail", id: `slotDetail-${i}` }, el("td", { colspan: String(slotTableColumns) }, box));
}
