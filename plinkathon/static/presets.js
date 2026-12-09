// SPDX-License-Identifier: AGPL-3.0-or-later
// The dashboard's output preset note and toast, built from the presets the settings schema carries on
// the targets property (presets.py is the single source). A classic script loaded after timeline.js and
// before dashboard.js. It calls el from dashboard.js at call time, so it shares that global scope and
// must not reuse its top-level names. Every value reaches the page as text or an attribute, never as HTML.

// The sentence under the select. Dates are shown exactly as stored, never parsed, so a date-only
// value cannot shift a day in a timezone west of UTC.
function presetCheckSentence(check) {
  const { product, version, checkedOn } = check;
  if (check.how === "replayed on this PC") return `Replayed against ${product} ${version} on this PC on ${checkedOn}.`;
  if (check.how === "documentation only") return `Checked against the ${product} documentation on ${checkedOn} (${version}). Not replayed on this PC.`;
  return `Checked against the ${product} ${version} documentation and source code on ${checkedOn}. Not replayed on this PC.`;
}

function presetShortCheck(check) {
  if (check.how === "replayed on this PC") return `replayed on this PC on ${check.checkedOn}`;
  if (check.how === "documentation only") return `checked against its documentation on ${check.checkedOn}`;
  return `checked against its documentation and source on ${check.checkedOn}`;
}

// Fills the note under the select: the check sentence, the help lines and, for an https source only,
// a docs link. Hidden when the preset has nothing to say, or when there is no preset (an objectList without presets).
function fillPresetNote(note, preset) {
  const check = preset?.check;
  const lines = [];
  if (check) lines.push(el("span", { text: presetCheckSentence(check) }));
  for (const help of preset?.help || []) lines.push(el("span", { text: help }));
  if (check && typeof check.sourceUrl === "string" && check.sourceUrl.startsWith("https://")) {
    lines.push(el("a", { href: check.sourceUrl, target: "_blank", rel: "noopener", text: `Open the ${check.product} docs` }));
  }
  note.replaceChildren(...lines);
  note.hidden = lines.length === 0;
}

function presetAddedToast(preset) {
  if (!preset?.check) return "";
  return `${preset.check.product} added, ${presetShortCheck(preset.check)}. Send test adds real time to your timer.`;
}
