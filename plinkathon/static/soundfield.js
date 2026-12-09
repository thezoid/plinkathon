// SPDX-License-Identifier: AGPL-3.0-or-later
// The dashboard control for sound file fields: a text input fed by the files in data/sounds, a
// "Play sound" button and a status line that says what will play. Used by the Look tab (and the
// slot table later). It is a classic script loaded after sound.js and before dashboard.js, and it
// calls el, fieldShell, apiFetch, toast and ui from dashboard.js at call time, so it shares that
// global scope and must not reuse its top-level names.

const soundListRefreshMs = 2000;
const soundNameMax = 64;
const soundVolumeKeys = { tickSound: "tickVolume", landSound: "landVolume", jackpotSound: "jackpotVolume" };
const soundPlayLabels = { tickSound: "Play tick sound", landSound: "Play landing sound", jackpotSound: "Play jackpot sound" };
const soundDeviceNames = new Set(["CON", "PRN", "AUX", "NUL", ...Array.from({ length: 9 }, (_, i) => `COM${i + 1}`), ...Array.from({ length: 9 }, (_, i) => `LPT${i + 1}`)]);

// The listing of data/sounds the server last gave (GET /api/sounds). The limits in the copy come
// from it, so changing a limit on the server changes what the dashboard says.
const soundList = { files: [], isTruncated: false, limits: null, hasLoaded: false, hasFailed: false, fetchedAt: 0 };

const soundCopy = {
  builtIn: "Built-in sound",
  slotBuiltIn: "Uses the landing sound from the Look tab",
  emptyFolder: "No files in data/sounds yet. Copy .wav or .ogg files there, then click this field again to see them.",
  found: "Found in data/sounds",
  notFound: "Not found in data/sounds, the built-in sound plays",
  notAudio: "Not a WAV or Ogg Vorbis or Opus file, so the built-in sound plays. Export it again as .wav or .ogg.",
  badName: "Windows or Plinkathon can't use this file name, so the built-in sound plays. Rename the file, for example to tick.wav.",
  rule: "Use a plain file name ending in .wav or .ogg, like tick.wav",
  reserved: "Windows reserves that name, so rename the file, like tick.wav",
  long: `Keep the file name to ${soundNameMax} characters or fewer`,
  listFailed: "Couldn't list data/sounds, so file checks are paused. Click the field again to retry.",
  playHint: "Pick a file to play it",
};

const soundTooBig = (limits) => `Over ${Math.round((limits.maxBytes / 1048576) * 10) / 10} MB, so the built-in sound plays. Use a shorter clip or a smaller file.`;
const soundTooLong = (seconds) => `Longer than ${seconds} seconds, so the built-in sound plays. Trim it and try again.`;
const soundCutOff = (limits) => `Only the first ${limits.maxFiles} files in data/sounds are listed. Remove some to see the rest.`;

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

// A mirror of fileNameProblem in plinkathon/filenames.py for .wav and .ogg: null, "rule", "reserved"
// or "long". The server decides; this only drives the hint and the invalid border.
function soundNameProblem(name) {
  if (!name) return null;
  if (name.length > soundNameMax) return "long";
  if (!/^[A-Za-z0-9][A-Za-z0-9 _.-]*$/.test(name) || !/\.(wav|ogg)$/i.test(name)) return "rule";
  return soundDeviceNames.has(name.split(".")[0].replace(/ +$/, "").toUpperCase()) ? "reserved" : null;
}

// The status of a name the listing knows about. A listed bad name is marked invalid because the
// fix is to rename the file.
function soundFileStatus(file) {
  const limits = soundList.limits;
  const byStatus = {
    ok: { tone: "ok", text: soundCopy.found },
    tooBig: { tone: "problem", text: soundTooBig(limits) },
    notAudio: { tone: "problem", text: soundCopy.notAudio },
    tooLong: { tone: "problem", text: soundTooLong(limits.maxSeconds) },
    badName: { tone: "problem", text: soundCopy.badName },
  };
  const status = byStatus[file.status] || byStatus.notAudio;
  return { ...status, isInvalid: file.status === "badName" };
}

function soundEmptyText(isSlot) {
  const base = isSlot ? soundCopy.slotBuiltIn : soundCopy.builtIn;
  const isFolderEmpty = soundList.hasLoaded && !soundList.hasFailed && soundList.files.length === 0;
  return isFolderEmpty ? `${base}. ${soundCopy.emptyFolder}` : base;
}

function soundBaseStatus(typed, isSlot) {
  if (!typed) return { tone: "neutral", text: soundEmptyText(isSlot), isInvalid: false };
  if (soundList.hasFailed) return { tone: "problem", text: soundCopy.listFailed, isInvalid: false };
  const file = soundList.files.find((entry) => entry.name.toLowerCase() === typed.toLowerCase());
  if (file) return soundFileStatus(file);
  const problem = soundNameProblem(typed);
  if (problem) return { tone: "problem", text: soundCopy[problem], isInvalid: true };
  return { tone: "neutral", text: soundCopy.notFound, isInvalid: false };
}

// What to tell the streamer about a typed name: { tone: "ok" | "neutral" | "problem", text, isInvalid }.
// Precedence: empty, failed listing, a name in the listing, a name that breaks the rule, not found.
// Blank until the first listing has come back; a cut-off listing adds its note to every status.
function soundStatusFor(name, isSlot = false) {
  if (!soundList.hasLoaded && !soundList.hasFailed) return { tone: "neutral", text: "", isInvalid: false };
  const status = soundBaseStatus(name.trim(), isSlot);
  const isCutOff = soundList.isTruncated && !soundList.hasFailed && soundList.limits;
  return isCutOff ? { ...status, text: `${status.text} ${soundCutOff(soundList.limits)}` } : status;
}

function showSoundStatus(line, input, { tone, text, isInvalid }) {
  const dot = line.querySelector(".statusDot");
  dot.className = `statusDot ${tone}`;
  dot.hidden = !text;
  line.querySelector(".soundStatusText").textContent = text;
  input.setAttribute("aria-invalid", String(isInvalid));
}

// The level an audition plays at: the unsaved master volume times this sound's volume (0 to 1),
// the same product as sound.level in overlay.js.
function soundLevelOf(volumeKey) {
  const look = ui.draft.overlay;
  return (look.soundVolume * (look[volumeKey] ?? 100)) / 10000;
}

function soundPlayFailure(name, reason) {
  if (reason === "tooLong") return `${name} is longer than ${soundFiles.maxClipSeconds} seconds, so the board plays the built-in sound. Trim it and try again.`;
  if (reason === "decode") return `Couldn't play ${name}. It isn't a readable WAV or Ogg file. Export it again, or pick another file.`;
  return `Couldn't play ${name}. Check that it is still in data/sounds and Plinkathon is running, then try again.`;
}

// Load and play one file; returns the playing source (so the next click can stop it) or null.
async function auditionSound(name, levelOf, previous) {
  const entry = await soundFiles.load(name);
  if (previous) {
    try { previous.stop(); } catch { /* it had already ended */ }
  }
  if (entry.status === "ok") return soundFiles.play(name, levelOf(), Infinity);
  toast(soundPlayFailure(name, entry.reason), true);
  loadSoundList(true);
  return null;
}

// "Play sound": plays the typed file at the level levelOf() gives, even with sound effects off.
// Disabled while the name is empty; syncName() re-checks that after the name changes.
function playButton(getName, levelOf, playLabel) {
  let lastSource = null;
  const button = el("button", { type: "button", class: "small", text: "Play sound", "aria-label": playLabel });
  button.syncName = () => {
    const isEmpty = !getName().trim();
    button.disabled = isEmpty;
    if (isEmpty) button.setAttribute("title", soundCopy.playHint);
    else button.removeAttribute("title");
  };
  button.addEventListener("click", async () => { lastSource = await auditionSound(getName().trim(), levelOf, lastSource); });
  button.syncName();
  return button;
}

// One sound file field: the input, "Play sound" and the status line. onChange gets the typed text.
function soundControl({ value, onChange, inputId, playLabel, levelOf, isSlot = false }) {
  const line = el("p", { class: "soundStatus", "aria-live": "polite" }, [el("span", { class: "statusDot neutral", hidden: true }), el("span", { class: "soundStatusText" })]);
  const input = el("input", { id: inputId, value: value ?? "", list: "soundFiles", autocomplete: "off", spellcheck: "false", onfocus: () => loadSoundList() });
  const play = playButton(() => input.value, levelOf, playLabel);
  const refresh = () => { play.syncName(); showSoundStatus(line, input, soundStatusFor(input.value, isSlot)); };
  input.addEventListener("input", () => { onChange(input.value); refresh(); });
  line.soundRefresh = refresh;
  refresh();
  return el("div", { class: "soundControl" }, [el("div", { class: "inline" }, [input, play]), line]);
}

// A Look tab sound field: label, control, then the schema description.
function renderSoundField(prop, binding, { id, path }) {
  const key = path.split(".").pop();
  const control = soundControl({ value: binding.get(), onChange: binding.set, inputId: id, playLabel: soundPlayLabels[key], levelOf: () => soundLevelOf(soundVolumeKeys[key]) });
  return fieldShell(id, prop, control);
}
