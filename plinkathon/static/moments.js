// SPDX-License-Identifier: AGPL-3.0-or-later
// Pure helpers for big moments: which entrance a sequence plays, the incoming banner text, custom
// keyframes, and later ghost balls and the jackpot zoom. A classic script loaded after landing.js and
// before overlay.js. Nothing here touches the page: overlay.js asks, then plays and draws. Names must not
// clash with sound.js, landing.js or overlay.js (isGhost, for one, is the ?ghost URL option there).

// The entrance a sequence plays, as { effect, durationMs, easing, beatMs }. "big" reads the big* fields and
// falls back to the entrance fields one by one, so a config from a server older than big moments still plays.
function sequenceOf(animation, name) {
  const isBig = name === "big";
  const pick = (bigKey, key) => (isBig && animation[bigKey] !== undefined ? animation[bigKey] : animation[key]);
  return {
    effect: pick("bigEnterEffect", "enterEffect"),
    durationMs: pick("bigEnterDurationMs", "enterDurationMs"),
    easing: pick("bigEnterEasing", "enterEasing"),
    beatMs: pick("bigBeatMs", "beatMs"),
  };
}

// The banner text: {user}, {count} and {tier} filled in one pass as plain text, so a name that holds
// "{count}" or "$&" stays as typed. No HTML escaping: the caller sets textContent, and escaping first
// would show a user named a&b as a&amp;b.
function fillIncoming(template, drop) {
  const values = { user: drop?.user || "someone", count: drop?.count ?? "", tier: drop?.tier ?? "" };
  return String(template ?? "").replace(/\{(user|count|tier)\}/g, (_, key) => String(values[key]));
}

// Custom keyframes. The server checks the text on save; this is the overlay's own guard, because the preview
// sends settings the server never saw. Only these frame keys play, and a value that could load a resource
// (url( or image-set, or a backslash that could spell them) is refused, so the overlay stays local.
const customFrameKeys = ["opacity", "transform", "filter", "clipPath", "offset", "easing"];
const customBlocked = /url\(|image-set|\\/i;
const hasOwn = (object, key) => Object.prototype.hasOwnProperty.call(object, key);

function customFrame(frame, easingTable) {
  if (!frame || typeof frame !== "object" || Array.isArray(frame)) throw new Error("a frame is not an object");
  const out = {};
  for (const key of customFrameKeys.filter((k) => hasOwn(frame, k))) {
    const value = frame[key];
    if (customBlocked.test(JSON.stringify(value))) throw new Error("a value could load a resource");
    // The server accepts an easing name with spaces around it, so look the name up trimmed (the browser refuses " smooth ").
    const easing = key === "easing" && typeof value === "string" ? value.trim() : value;
    out[key] = key === "easing" && hasOwn(easingTable, easing) ? easingTable[easing] : easing;
  }
  return out;
}

// The frames to play, or an Error with a short reason. App easing names (bounce) become their CSS easing.
function customKeyframes(text, easingTable) {
  let list;
  try {
    list = JSON.parse(text);
  } catch (err) {
    throw new Error("not valid JSON");
  }
  if (!Array.isArray(list) || list.length < 2 || list.length > 12) throw new Error("needs a list of 2 to 12 frames");
  return list.map((frame) => customFrame(frame, easingTable));
}

// How long the server waits for an entrance, so the preview waits the same: Reduce motion shortens the
// length to 300 ms and drops the stagger; the pause (beatMs) is part of the wait either way.
function entranceMs(animation, name) {
  const seq = sequenceOf(animation, name);
  if (animation.reduceMotion) return Math.min(seq.durationMs, 300) + seq.beatMs;
  return seq.durationMs + animation.staggerMs + seq.beatMs;
}

// The banner "Play big entrance" shows in the preview: a gift of the threshold size (10 when big moments are off).
function sampleIncomingDrop(animation) {
  return { user: "test_viewer", type: "gift", tier: "1", count: animation.bigEventAt > 0 ? animation.bigEventAt : 10 };
}
