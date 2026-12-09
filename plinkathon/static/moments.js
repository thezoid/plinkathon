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
