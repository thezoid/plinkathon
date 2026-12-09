// SPDX-License-Identifier: AGPL-3.0-or-later
// The dashboard control for keyframe fields: a text area with a check line that asks the server as
// you type, and the gate that keeps unchecked text out of the preview. A classic script loaded after
// slotdetail.js and before dashboard.js. It calls el, fieldShell, apiFetch, pushPreview and ui from
// dashboard.js at call time, so it shares that global scope and must not reuse its top-level names.

const keyframeCheckDelayMs = 400;
const keyframeKinds = { customEnterKeyframes: "enter", customExitKeyframes: "exit" };
const keyframeTitles = { enter: "Entrance keyframes", exit: "Exit keyframes" };

// The effect selects that read each keyframe field, in the order the check line names them.
const keyframeReaders = {
  customEnterKeyframes: [
    { effect: "enterEffect", usedBy: "Press Play entrance", empty: "Entrance is set to Custom keyframes, so add keyframes here or pick another entrance." },
    { effect: "bigEnterEffect", usedBy: "Press Play big entrance", empty: "Big entrance is set to Custom keyframes, so add keyframes here or pick another big entrance." },
  ],
  customExitKeyframes: [
    { effect: "exitEffect", usedBy: "Press Play exit", empty: "Exit is set to Custom keyframes, so add keyframes here or pick another exit." },
  ],
};

const keyframeCopy = {
  unusedEnter: "Looks good. Set Entrance or Big entrance to Custom keyframes to use it.",
  unusedExit: "Looks good. Set Exit to Custom keyframes to use it.",
  failed: "Couldn't check these keyframes, so the preview plays a fade. Check that Plinkathon is running; it checks again as you type.",
  tooLarge: (kind) => `${keyframeTitles[kind]} are over 4 KB. Use fewer frames or shorter values.`,
};

// Per field: passed is the last text a check passed (the saved text to begin with), result is the
// last answer { text, isOk, message, isFailure }, timer and counter drive the debounce, and
// binding, area and line belong to the field now on the page.
const keyframeChecks = Object.fromEntries(Object.keys(keyframeKinds).map((field) => [field, { passed: "", result: null, timer: null, counter: 0, binding: null, area: null, line: null }]));

// Blank text is empty to the server (Python's str.strip), so it is empty here too: JavaScript's
// whitespace set differs by a few characters, so the class names them (a byte order mark is not
// blank to Python; the control characters 0x1C to 0x1F and 0x85 are).
const isBlankKeyframeText = (text) => /^(?:(?!\uFEFF)[\s\x1c-\x1f\x85])*$/.test(text);

// The server validated the saved text when it was saved, so it plays in the preview with no check.
function seedKeyframeChecks(saved) {
  for (const field of Object.keys(keyframeKinds)) keyframeChecks[field].passed = saved.animation[field] || "";
}

// The only way keyframe text reaches the preview page: text a check passed, else nothing.
function keyframePreviewText(field, text) {
  return !isBlankKeyframeText(text) && text === keyframeChecks[field].passed ? text : "";
}

function keyframeCustomReader(field, animation) {
  return keyframeReaders[field].find((reader) => animation[reader.effect] === "custom");
}

function keyframeUsedLine(field, animation) {
  const reader = keyframeCustomReader(field, animation);
  if (reader) return `Looks good. ${reader.usedBy} to see it.`;
  return field === "customEnterKeyframes" ? keyframeCopy.unusedEnter : keyframeCopy.unusedExit;
}

// What the line should say about this text, or null while a check for it is still on its way
// (the line then keeps its previous state, with no spinner).
function keyframeLineState(field, text, animation) {
  const check = keyframeChecks[field];
  if (isBlankKeyframeText(text)) {
    const reader = keyframeCustomReader(field, animation);
    return reader ? { tone: "problem", text: reader.empty, isInvalid: true } : { tone: "neutral", text: "", isInvalid: false };
  }
  if (text === check.passed) return { tone: "ok", text: keyframeUsedLine(field, animation), isInvalid: false };
  const result = check.result;
  if (!result || result.text !== text) return null;
  if (result.isFailure) return { tone: "neutral", text: keyframeCopy.failed, isInvalid: false };
  return { tone: "problem", text: result.message, isInvalid: true };
}

function paintKeyframeLine(field) {
  const check = keyframeChecks[field];
  const state = keyframeLineState(field, check.binding.get(), ui.draft.animation);
  if (!state) return;
  const dot = check.line.querySelector(".statusDot");
  dot.className = `statusDot ${state.tone}`;
  dot.hidden = !state.text;
  check.line.querySelector(".keyframeStatusText").textContent = state.text;
  check.line.hidden = !state.text;
  if (state.isInvalid) check.area.setAttribute("aria-invalid", "true");
  else check.area.removeAttribute("aria-invalid");
}

// Recompute both lines from the draft and the stored answers, with no request. Called when any
// setting changes, so changing an effect select updates the "used by" and empty rules.
function refreshKeyframeLines() {
  if (!ui.draft) return;
  for (const [field, check] of Object.entries(keyframeChecks)) if (check.line?.isConnected) paintKeyframeLine(field);
}

async function runKeyframeCheck(field, text) {
  const check = keyframeChecks[field];
  const ticket = ++check.counter;
  let result;
  try {
    const body = await apiFetch("/api/keyframes/check", { method: "POST", body: JSON.stringify({ kind: keyframeKinds[field], text }) });
    result = { text, isOk: body.ok, message: body.message };
  } catch (err) {
    // 422 is the route's own size cap; any other error means the check could not run.
    result = err.status === 422 ? { text, isOk: false, message: keyframeCopy.tooLarge(keyframeKinds[field]) } : { text, isFailure: true };
  }
  if (ticket !== check.counter || check.binding.get() !== text) return;
  check.result = result;
  if (result.isOk) check.passed = text;
  paintKeyframeLine(field);
  if (result.isOk) pushPreview();
}

// Answers still on their way belong to older text, so bump the counter; then wait for a pause in typing.
function scheduleKeyframeCheck(field) {
  const check = keyframeChecks[field];
  clearTimeout(check.timer);
  check.counter += 1;
  const text = check.binding.get();
  const isKnown = check.result?.text === text && !check.result.isFailure;
  if (isBlankKeyframeText(text) || text === check.passed || isKnown) return;
  check.timer = setTimeout(() => runKeyframeCheck(field, text), keyframeCheckDelayMs);
}

// A keyframe text area (the textarea widget with check="keyframes") and its check line.
function renderKeyframeField(prop, binding, { id, path }) {
  const field = path.split(".").pop();
  const area = el("textarea", { id, spellcheck: "false", rows: prop.rows || 6, placeholder: prop.placeholder });
  area.value = binding.get();
  const line = el("div", { class: "keyframeStatus", "aria-live": "polite", hidden: true }, [el("span", { class: "statusDot neutral", hidden: true }), el("span", { class: "keyframeStatusText" })]);
  Object.assign(keyframeChecks[field], { binding, area, line });
  area.addEventListener("input", () => { binding.set(area.value); scheduleKeyframeCheck(field); });
  paintKeyframeLine(field);
  scheduleKeyframeCheck(field);
  return fieldShell(id, prop, el("div", {}, [area, line]), "wide");
}
