// SPDX-License-Identifier: AGPL-3.0-or-later
// Sound files for Plinkathon: fetch, check, decode and play WAV and Ogg files from data/sounds.
// Shared by the overlay and the dashboard ("Play sound"), so it holds no feel constants: gaps and
// voice caps belong to the caller (`tuning` in overlay.js). Failures go to console.warn only, never
// to the page, and a file that cannot be used simply never becomes ready, so the caller plays its
// built-in sound instead.

const soundFiles = {
  // Longest clip that is decoded. Matches maxClipSeconds in plinkathon/sounds.py, and
  // tests/test_sounds.py keeps the two equal.
  maxClipSeconds: 15,
  restAfterMs: 20000, // the audio device sleeps this long after the last sound started, so longer than any clip
  restTimer: 0,
  wakeLimitMs: 1000, // a device that has not woken after this long is blocked: the browser waits for a click
  wakeAskedAt: null, // when the wake that has no answer yet was asked for
  ctx: null,
  entries: new Map(), // file name -> { status: "loading" | "ok" | "failed", buffer, etag, reason }
  inFlight: new Map(), // file name -> the promise of the fetch running now
  voices: 0, // file sounds playing at this moment

  // The one AudioContext of the page, asleep, or null when Web Audio is missing. Making the first one after
  // OBS starts holds up the whole page, from half a second to several, so the overlay does it on load:
  // made at the first peg, the first ball of the stream stops in mid-air.
  open() {
    if (!this.ctx) {
      const Ctor = window.AudioContext || window.webkitAudioContext;
      if (!Ctor) return null;
      this.ctx = new Ctor();
      this.ctx.suspend();
    }
    return this.ctx;
  },

  // The same context, awake for the next sound. Awake and silent it costs about 2% of a core in OBS, so it
  // goes back to sleep. Waking takes up to 150 ms and holds nothing up. Null while the browser blocks audio:
  // everything started on a sleeping device waits, and would play all at once on the first click.
  audio() {
    const ac = this.open();
    if (!ac) return null;
    ac.resume();
    clearTimeout(this.restTimer);
    this.restTimer = setTimeout(() => {
      if (ac.state === "running") this.wakeAskedAt = null; // a device that never woke is still blocked at the next ball
      ac.suspend();
    }, this.restAfterMs);
    if (ac.state === "running") this.wakeAskedAt = null;
    else this.wakeAskedAt ??= performance.now();
    const isBlocked = this.wakeAskedAt !== null && performance.now() - this.wakeAskedAt > this.wakeLimitMs;
    return isBlocked ? null : ac;
  },

  isReady(name) {
    return this.entries.get(name)?.status === "ok";
  },

  // Fetch and decode one file. One fetch per name at a time; the promise never rejects.
  load(name) {
    if (this.inFlight.has(name)) return this.inFlight.get(name);
    if (!this.entries.has(name)) this.entries.set(name, { status: "loading", buffer: null, etag: "", reason: "" });
    const run = this.fetchAndDecode(name)
      .catch(() => this.fail(name, "fetch"))
      .then(() => this.entries.get(name))
      .finally(() => this.inFlight.delete(name));
    this.inFlight.set(name, run);
    return run;
  },

  async fetchAndDecode(name) {
    const entry = this.entries.get(name);
    const response = await fetch(`/sounds/${encodeURIComponent(name)}`, { cache: "no-cache" });
    if (!response.ok) return this.fail(name, "fetch");
    const etag = response.headers.get("ETag") || "";
    if (entry.status === "ok" && etag && etag === entry.etag) {
      // Starlette answers a matching If-None-Match with a full 200, so the skip is ours.
      if (response.body) response.body.cancel().catch(() => {});
      return;
    }
    const ac = this.open();
    if (!ac) return this.fail(name, "decode");
    const bytes = await response.arrayBuffer(); // decodeAudioData detaches it: never reused
    let buffer;
    try {
      buffer = await ac.decodeAudioData(bytes);
    } catch (err) {
      return this.fail(name, "decode");
    }
    if (!buffer || buffer.length === 0) return this.fail(name, "decode"); // a truncated file can decode to nothing
    if (buffer.duration > this.maxClipSeconds) return this.fail(name, "tooLong");
    Object.assign(entry, { status: "ok", buffer, etag, reason: "" });
  },

  fail(name, reason) {
    const entry = this.entries.get(name);
    const repeated = entry.status === "failed" && entry.reason === reason;
    Object.assign(entry, { status: "failed", buffer: null, etag: "", reason });
    if (!repeated) console.warn(`plinkathon: sound ${name} could not be loaded (${this.reasonText(reason)}), playing the built-in sound`);
  },

  reasonText(reason) {
    if (reason === "tooLong") return `longer than ${this.maxClipSeconds} seconds`;
    if (reason === "decode") return "not a readable WAV or Ogg file";
    return "not found";
  },

  // Start a loaded file at this level (1 is full). Returns the source, or null when the file is not
  // ready or `maxVoices` files are already playing.
  play(name, level, maxVoices) {
    if (!this.isReady(name) || this.voices >= maxVoices) return null;
    const ac = this.audio();
    if (!ac) return null;
    const source = ac.createBufferSource();
    const amp = ac.createGain();
    amp.gain.value = level;
    source.buffer = this.entries.get(name).buffer;
    source.connect(amp);
    amp.connect(ac.destination);
    source.onended = () => { this.voices -= 1; };
    source.start();
    this.voices += 1;
    return source;
  },

  // Load every distinct non-empty name. A failed name is tried again, so a fixed file plays
  // after the next save. Never throws.
  preload(names) {
    new Set(names).forEach((name) => {
      if (name) this.load(name);
    });
  },
};
