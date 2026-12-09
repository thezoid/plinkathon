// SPDX-License-Identifier: AGPL-3.0-or-later
// The dashboard control for sound file fields: a text input fed by the files in data/sounds, and a
// status line that says what will play. Used by the Look tab (and the slot table later). It is a
// classic script loaded before dashboard.js and calls el, fieldShell, apiFetch and ui from there
// at call time, so it shares dashboard.js's global scope and must not reuse its top-level names.

const soundListRefreshMs = 2000;
const soundVolumeKeys = { tickSound: "tickVolume", landSound: "landVolume", jackpotSound: "jackpotVolume" };

// The listing of data/sounds the server last gave (GET /api/sounds).
const soundList = { files: [], isTruncated: false, limits: null, hasLoaded: false, hasFailed: false, fetchedAt: 0 };

const soundCopy = {
  builtIn: "Built-in sound",
  slotBuiltIn: "Uses the landing sound from the Look tab",
  found: "Found in data/sounds",
  notFound: "Not found in data/sounds, the built-in sound plays",
};

// Fetch the listing at most every soundListRefreshMs unless forced. Never throws: a failed
// request only marks the list as failed, and the typed values stay.
async function loadSoundList(force = false) {
  if (!force && Date.now() - soundList.fetchedAt < soundListRefreshMs) return;
  soundList.fetchedAt = Date.now();
  try {
    const body = await apiFetch("/api/sounds");
    Object.assign(soundList, { files: body.files, isTruncated: body.isTruncated, limits: body.limits, hasLoaded: true, hasFailed: false });
  } catch {
    soundList.hasFailed = true;
  }
  fillSoundDatalist();
  document.querySelectorAll(".soundStatus").forEach((line) => line.soundRefresh?.());
}

function fillSoundDatalist() {
  const usable = soundList.files.filter((file) => file.status === "ok");
  $("soundFiles").replaceChildren(...usable.map((file) => el("option", { value: file.name })));
}

// What to tell the streamer about a typed name: { tone: "ok" | "neutral" | "problem", text, isInvalid }.
// Blank until the first listing has come back.
function soundStatusFor(name, isSlot = false) {
  const typed = name.trim();
  if (!soundList.hasLoaded) return { tone: "neutral", text: "", isInvalid: false };
  if (!typed) return { tone: "neutral", text: isSlot ? soundCopy.slotBuiltIn : soundCopy.builtIn, isInvalid: false };
  const listed = soundList.files.some((file) => file.name.toLowerCase() === typed.toLowerCase());
  return listed ? { tone: "ok", text: soundCopy.found, isInvalid: false } : { tone: "neutral", text: soundCopy.notFound, isInvalid: false };
}

function showSoundStatus(line, input, { tone, text, isInvalid }) {
  const dot = line.querySelector(".statusDot");
  dot.className = `statusDot ${tone}`;
  dot.hidden = !text;
  line.querySelector(".soundStatusText").textContent = text;
  input.setAttribute("aria-invalid", String(isInvalid));
}

// One sound file field: the input and its status line. onChange gets the typed text.
function soundControl({ value, onChange, inputId, isSlot = false }) {
  const line = el("p", { class: "soundStatus", "aria-live": "polite" }, [el("span", { class: "statusDot neutral", hidden: true }), el("span", { class: "soundStatusText" })]);
  const input = el("input", { id: inputId, value: value ?? "", list: "soundFiles", autocomplete: "off", spellcheck: "false", onfocus: () => loadSoundList() });
  const refresh = () => showSoundStatus(line, input, soundStatusFor(input.value, isSlot));
  input.addEventListener("input", () => { onChange(input.value); refresh(); });
  line.soundRefresh = refresh;
  refresh();
  return el("div", { class: "soundControl" }, [el("div", { class: "inline" }, [input]), line]);
}

// A Look tab sound field: label, control, then the schema description.
function renderSoundField(prop, binding, { id, path }) {
  const control = soundControl({ value: binding.get(), onChange: binding.set, inputId: id });
  return fieldShell(id, prop, control);
}
