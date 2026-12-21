// SPDX-License-Identifier: AGPL-3.0-or-later
// Plinkathon overlay. The server decides every result and when the widget is on
// screen; this file only animates. Plain JS, no build step: edit and refresh.
//
// Map:  config + theming  ->  geometry  ->  balls (path animation)  ->  effects
//       (pegs, buckets, floaters, confetti, banner, sound)  ->  feed  ->  presence
//       (entrance and exit)  ->  messages from /ws  ->  demo + preview hooks.

const params = new URLSearchParams(location.search);
const isDemo = params.has("demo");
const isPreview = params.has("preview");
const isGhost = params.has("ghost");
const onlyPart = params.get("only");
if (params.has("bg")) document.body.classList.add("withBackdrop");

const els = {
  widget: document.getElementById("widget"),
  boardBlock: document.getElementById("boardBlock"),
  canvas: document.getElementById("board"),
  banner: document.getElementById("banner"),
  incoming: document.getElementById("incoming"),
  feed: document.getElementById("feedBlock"),
  settingsVars: document.getElementById("settingsVars"),
  themeLink: document.getElementById("themeLink"),
  customCss: document.getElementById("customCss"),
};
const ctx = els.canvas.getContext("2d");

// Fine tuning for forks. Everything a streamer is likely to change lives in the
// dashboard; these are the remaining feel knobs, all in one place.
const tuning = {
  floaterMs: 1600, // how long the number out of the slot stays
  settleMs: 650, // ball bounce and fade inside the slot
  pegGlowMs: 450,
  pegWobbleMs: 600,
  bucketPulseMs: 700,
  flashMs: 500,
  confettiMs: 2300,
  maxConfetti: 600, // confetti pieces on screen at once, so a flood of jackpots cannot swamp the stream PC
  hop: 0.9, // bounce height off each peg, in rows
  trailLength: 8,
  nameTagMaxChars: 16,
  tickThrottleMs: 28, // minimum gap between peg tick sounds
  landGapMs: 70, // minimum gap between landing sounds, so a flood of instant results is one sound
  jackpotGapMs: 400, // minimum gap between jackpot sounds
  maxFileVoices: 6, // sound files playing at once; past this a sound stays quiet
  boardCornerRadius: 28,
  incomingMinMs: 1200, // the incoming banner stays at least this long, even when the pause is shorter
  ghostAlpha: 0.45, // how faint a ghost ball and its trail are
  zoomScale: 1.25, // jackpot zoom: how far the board scales toward the winning slot
  zoomMs: 1200, // jackpot zoom: in, hold and back out
};

const state = {
  config: null,
  palette: {},
  geometry: null,
  balls: [],
  floaters: [],
  confetti: [],
  pegs: new Map(),
  buckets: new Map(),
  flashAt: 0,
  lastCelebrateAt: -Infinity, // when flash, shake and banner last ran, for the jackpot gap
  zoom: null, // the jackpot zoom's animation, so a second jackpot does not restart it
  feed: [],
  presence: "hidden",
  animateUntil: 0,
  dirty: true,
  framePending: false, // a frame is already waiting, so there is never a second one
  replayTimers: [], // the preview's replay timers, so a second replay cancels the first
  replayFrame: 0,
};

// helpers

const scratch = document.createElement("canvas").getContext("2d");

function toRgba(color, alpha = 1) {
  scratch.fillStyle = "#000";
  scratch.fillStyle = color || "transparent";
  const norm = scratch.fillStyle;
  if (norm.startsWith("#")) {
    const n = parseInt(norm.slice(1), 16);
    return `rgba(${(n >> 16) & 255}, ${(n >> 8) & 255}, ${n & 255}, ${alpha})`;
  }
  const parts = norm.match(/[\d.]+/g) || [0, 0, 0, 0];
  const a = parts[3] === undefined ? 1 : Number(parts[3]);
  return `rgba(${parts[0]}, ${parts[1]}, ${parts[2]}, ${a * alpha})`;
}

const isTransparent = (color) => /rgba\([^)]*,\s*0\)$/.test(toRgba(color));

function formatClock(ms) {
  const total = Math.round(Math.abs(ms) / 1000);
  const h = Math.floor(total / 3600);
  const m = Math.floor((total % 3600) / 60);
  const s = total % 60;
  const pad = (v) => String(v).padStart(2, "0");
  return h ? `${h}:${pad(m)}:${pad(s)}` : `${m}:${pad(s)}`;
}

const formatDelta = (ms) => `${ms < 0 ? "−" : "+"}${formatClock(ms)}`;

function escapeHtml(text) {
  return String(text ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
}

const anim = () => state.config.animation;
const motionOk = () => !anim().reduceMotion;
const easeOutBack = (t) => 1 + 2.7 * Math.pow(t - 1, 3) + 1.7 * Math.pow(t - 1, 2);
const keepAnimating = (ms) => {
  state.animateUntil = Math.max(state.animateUntil, performance.now() + ms);
  requestDraw();
};

// config and theming

function cssVarBlock(o) {
  const vars = {
    "--text": o.textColor, "--accent": o.accentColor, "--peg": o.pegColor, "--board": o.boardColor,
    "--bucketText": o.bucketTextColor, "--ball": o.ballColor, "--ballTier2": o.tier2BallColor,
    "--ballTier3": o.tier3BallColor, "--ballGift": o.giftBallColor, "--displayFont": o.displayFont,
    "--bodyFont": o.bodyFont, "--boardWidth": `${o.boardWidth}px`, "--feedBackground": toRgba(o.boardColor, 0.9),
  };
  return `:root {\n${Object.entries(vars).map(([k, v]) => `  ${k}: ${v};`).join("\n")}\n}`;
}

function readPalette() {
  const css = getComputedStyle(document.documentElement);
  const v = (name) => css.getPropertyValue(name).trim();
  state.palette = {
    text: v("--text"), accent: v("--accent"), peg: v("--peg"), board: v("--board"), bucketText: v("--bucketText"),
    ball: v("--ball"), tier2: v("--ballTier2"), tier3: v("--ballTier3"), gift: v("--ballGift"),
    displayFont: v("--displayFont"), bodyFont: v("--bodyFont"),
    nameTagBg: v("--nameTagBackground"), nameTagText: v("--nameTagText"), shadow: v("--shadow"),
  };
  redraw();
  loadFonts();
}

function applyConfig(config) {
  const previousTheme = state.config?.overlay.themeFile;
  state.config = config;
  if (sound.on()) {
    soundFiles.open();
    soundFiles.preload(referencedSounds(config));
  }
  const o = config.overlay;
  els.settingsVars.textContent = cssVarBlock(o);
  els.customCss.textContent = o.customCss || "";
  if (o.themeFile !== previousTheme) {
    if (o.themeFile) {
      els.themeLink.onload = readPalette;
      els.themeLink.href = `/themes/${encodeURIComponent(o.themeFile)}`;
      els.themeLink.disabled = false;
    } else {
      els.themeLink.disabled = true;
      els.themeLink.removeAttribute("href");
    }
  }
  const showFeed = o.feedPosition !== "hidden" && onlyPart !== "board";
  els.widget.dataset.feed = onlyPart ? "below" : o.feedPosition;
  els.boardBlock.hidden = onlyPart === "feed";
  els.feed.hidden = !showFeed;
  readPalette();
  layoutBoard();
  renderFeed(false);
}

// geometry: slot i center = cx + (2i - rows) * slotW / 2, peg (row r, j) = cx + (2j - r) * slotW / 2

function layoutBoard() {
  const o = state.config.overlay;
  const slots = state.config.slots;
  const n = slots.length;
  const rows = n - 1;
  const width = o.boardWidth;
  const slotW = width / n;
  const rowGap = slotW * o.rowSpacing;
  const pegR = Math.max(2.5, slotW * 0.085 * o.pegScale);
  const ballR = Math.max(5, Math.min(slotW * 0.17 * o.ballScale, slotW * 0.42));
  const topY = ballR * 3 + 16 + (o.showBallNames ? 18 : 0);
  const bucketTop = topY + (rows - 1) * rowGap + rowGap * 0.9;
  const bucketH = Math.max(36, Math.min(72, slotW * 0.66));
  const height = Math.ceil(bucketTop + bucketH + 12);
  const dpr = window.devicePixelRatio || 1;
  els.canvas.width = Math.round(width * dpr);
  els.canvas.height = Math.round(height * dpr);
  els.canvas.style.width = `${width}px`;
  els.canvas.style.height = `${height}px`;
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  state.geometry = { n, rows, width, height, slotW, rowGap, pegR, ballR, topY, bucketTop, bucketH, cx: width / 2 };
  state.balls = state.balls.filter((b) => b.rows === rows);
  redraw();
}

const pegX = (g, row, j) => g.cx + ((2 * j - row) * g.slotW) / 2;
const pegY = (g, row) => g.topY + row * g.rowGap;
const slotX = (g, i) => g.cx + ((2 * i - g.rows) * g.slotW) / 2;

// sound: synthesized with Web Audio, so there are no files to ship or license. A file chosen in the
// settings plays instead when it is ready (static/sound.js); anything else plays the synthesized note.

const sound = {
  lastAt: {}, // when each kind of sound last played, for its minimum gap
  on() {
    const o = state.config?.overlay;
    return o && o.soundEnabled && o.soundVolume > 0 && !params.has("mute") && (!isPreview || params.has("sound"));
  },
  audio() {
    return soundFiles.audio();
  },
  // The one place that combines the master volume with one sound's own volume (both in percent).
  level(volumePercent) {
    return (state.config.overlay.soundVolume / 100) * ((volumePercent ?? 100) / 100);
  },
  gapFor(kind) {
    if (kind === "tick") return tuning.tickThrottleMs;
    return kind === "jackpot" ? tuning.jackpotGapMs : tuning.landGapMs;
  },
  // Every sound goes through here: on, gap, level, then the file or the synthesized note.
  playKind(kind, fileName, volumePercent, synth) {
    if (!this.on()) return;
    const now = performance.now();
    if (now - (this.lastAt[kind] ?? -Infinity) < this.gapFor(kind)) return;
    this.lastAt[kind] = now;
    const level = this.level(volumePercent);
    if (!(level > 0)) return; // a ramp to 0 throws, and a throw here would end the render loop
    if (fileName && soundFiles.isReady(fileName)) {
      soundFiles.play(fileName, level, tuning.maxFileVoices); // a full voice cap stays quiet
      return;
    }
    synth(level);
  },
  note(freq, { at = 0, length = 0.12, type = "triangle", gain = 0.2 } = {}, level = 1) {
    const ac = this.audio();
    if (!ac) return;
    const t = ac.currentTime + at;
    const osc = ac.createOscillator();
    const amp = ac.createGain();
    osc.type = type;
    osc.frequency.setValueAtTime(freq, t);
    amp.gain.setValueAtTime(0.0001, t);
    amp.gain.exponentialRampToValueAtTime(gain * level, t + 0.008);
    amp.gain.exponentialRampToValueAtTime(0.0001, t + length);
    osc.connect(amp).connect(ac.destination);
    osc.start(t);
    osc.stop(t + length + 0.02);
  },
  // Ticks always use the global tick sound, never a slot's.
  tick(row) {
    const o = state.config.overlay;
    this.playKind("tick", o.tickSound, o.tickVolume, (level) => this.note(1100 + row * 55 + Math.random() * 90, { length: 0.05, gain: 0.07 }, level));
  },
  chime(ratio, level) {
    const scale = [523.25, 587.33, 659.25, 783.99, 880, 1046.5];
    const step = Math.max(0, Math.min(scale.length - 2, Math.round(Math.log2(Math.max(ratio, 0.25)) * 2 + 2)));
    this.note(scale[step], { length: 0.22, type: "sine", gain: 0.22 }, level);
    this.note(scale[step + 1], { at: 0.07, length: 0.3, type: "sine", gain: 0.18 }, level);
  },
  fanfare(level) {
    [523.25, 659.25, 783.99, 1046.5, 1318.5, 1568].forEach((f, i) => this.note(f, { at: i * 0.075, length: 0.35, type: "square", gain: 0.08 }, level));
    this.note(2093, { at: 0.48, length: 0.9, type: "sine", gain: 0.16 }, level);
  },
};

// One landing, animated or instant. landingSound lists the files to try (the slot's own first, then
// the global choice); the first one that is ready plays, otherwise the last choice, which falls to
// the synthesized note when its file cannot play.
function playLanding(drop, slot) {
  const { kind, choices } = landingSound(state.config, drop, slot);
  const pick = choices.find((c) => c.fileName && soundFiles.isReady(c.fileName)) || choices[choices.length - 1];
  const ratio = drop.baseMs ? drop.resultMs / drop.baseMs : 1;
  const synth = kind === "jackpot" ? (level) => sound.fanfare(level) : (level) => sound.chime(ratio, level);
  sound.playKind(kind, pick.fileName, pick.volumePercent, synth);
}

// Every sound file the settings name, so they are fetched and decoded before the first ball lands.
function referencedSounds(config) {
  const o = config.overlay;
  return [o.tickSound, o.landSound, o.jackpotSound, ...config.slots.map((slot) => slot.landSound)].filter(Boolean);
}

// balls

function ballColor(drop) {
  const p = state.palette;
  if (drop.type === "gift") return p.gift;
  if (drop.tier === "3") return p.tier3;
  if (drop.tier === "2") return p.tier2;
  return p.ball;
}

function spawnBall(drop) {
  const g = state.geometry;
  if (!g || els.boardBlock.hidden || !drop.path || drop.path.length !== g.rows) return false;
  if (!drop.ghost && sound.on()) sound.audio(); // awake before the first peg
  const o = state.config.overlay;
  const grow = o.growBatchBalls && drop.count > 1 ? 1 + Math.min(0.6, Math.log10(drop.count) * 0.38) : 1;
  const radius = Math.min(g.ballR * grow, g.slotW * 0.44);
  const wobble = () => (Math.random() - 0.5) * g.slotW * 0.12;
  const startY = anim().ballEntry === "pop" ? g.topY - g.rowGap * 0.95 : -radius * 2;
  const points = [{ x: g.cx + wobble(), y: startY }];
  let rights = 0;
  for (let row = 0; row < g.rows; row += 1) {
    const dir = drop.path[row] ? 1 : -1;
    points.push({ x: pegX(g, row, rights) + wobble(), y: pegY(g, row) - g.pegR - radius, peg: `${row}:${rights}`, row, dir });
    rights += drop.path[row];
  }
  points.push({ x: slotX(g, drop.slotIndex), y: g.bucketTop + g.bucketH * 0.42 });
  const weights = points.slice(1).map((_, i) => (i === 0 ? 1.3 : i === points.length - 2 ? 1.25 : 1));
  state.balls.push({
    drop, rows: g.rows, points, weights, radius,
    weightSum: weights.reduce((a, b) => a + b, 0),
    color: ballColor(drop),
    start: performance.now(),
    duration: drop.durationMs || state.config.dropDurationMs,
    lastSegment: -1, segmentStart: performance.now(),
    trail: [], landedAt: null,
  });
  keepAnimating(drop.durationMs + (drop.ghost ? tuning.settleMs + 100 : 2500));
  return true;
}

function ballPosition(ball, now) {
  const g = state.geometry;
  const progress = Math.min(1, (now - ball.start) / ball.duration);
  let cursor = progress * ball.weightSum;
  let seg = 0;
  while (seg < ball.weights.length - 1 && cursor > ball.weights[seg]) {
    cursor -= ball.weights[seg];
    seg += 1;
  }
  const t = Math.min(1, cursor / ball.weights[seg]);
  const a = ball.points[seg];
  const b = ball.points[seg + 1];
  if (seg !== ball.lastSegment) {
    ball.lastSegment = seg;
    ball.segmentStart = now;
    if (a.peg) {
      state.pegs.set(a.peg, { at: now, dir: a.dir });
      if (!ball.drop.ghost) sound.tick(a.row);
    }
  }
  const fall = b.y - a.y;
  let y;
  let scale = 1;
  if (seg === 0) {
    if (anim().ballEntry === "pop") {
      scale = easeOutBack(Math.min(1, t * 1.6));
      y = a.y + fall * t * t;
    } else {
      y = a.y + fall * t * t;
    }
  } else {
    const hop = g.rowGap * tuning.hop;
    y = a.y - hop * t + (fall + hop) * t * t;
  }
  const eased = 0.6 * t + 0.4 * (1 - (1 - t) * (1 - t));
  let squash = 0;
  if (seg > 0 && anim().ballSquash && motionOk()) squash = Math.max(0, 1 - t / 0.2) * 0.2;
  return { x: a.x + (b.x - a.x) * eased, y, done: progress >= 1, scale, squash };
}

function landBall(ball, now) {
  const drop = ball.drop;
  ball.landedAt = now;
  if (drop.ghost) return; // a ghost settles into its slot and fades: no pulse, floater, sound or result
  state.buckets.set(drop.slotIndex, now);
  landingEffects(drop, now, true);
  keepAnimating(2600);
}

// Everything a landing does, animated or instant. The slot's choices are read from the current
// config here, at landing time, so an edit reaches balls that were queued before it. Instant
// results have no floater (withFloater is false), as before.
function landingEffects(drop, now, withFloater) {
  const g = state.geometry;
  const slot = slotFor(state.config, drop);
  if (withFloater && anim().floaterStyle !== "none") {
    const shows = state.config.overlay.floaterShows;
    const text = shows === "label" ? drop.label : shows === "bonus" ? formatDelta(drop.resultMs - drop.baseMs) : formatDelta(drop.resultMs);
    state.floaters.push({ text, color: floaterColorFor(slot, drop), x: slotX(g, drop.slotIndex), y: g.bucketTop - 6, start: now, style: motionOk() ? anim().floaterStyle : "rise" });
  }
  if (drop.jackpot) celebrate(drop, now);
  if (wantsConfetti(state.config, drop, slot)) throwConfetti(drop, now);
  playLanding(drop, slot);
}

// confetti: at most confettiAmount pieces per landing, and never more than tuning.maxConfetti on screen

function throwConfetti(drop, now) {
  const g = state.geometry;
  const count = Math.min(anim().confettiAmount, tuning.maxConfetti - state.confetti.length);
  const colors = [drop.color, state.palette.accent, state.palette.peg, state.palette.ball];
  for (let i = 0; i < count; i += 1) {
    const angle = -Math.PI / 2 + (Math.random() - 0.5) * 1.9;
    const speed = 4 + Math.random() * 7;
    state.confetti.push({
      x: slotX(g, drop.slotIndex), y: g.bucketTop, vx: Math.cos(angle) * speed, vy: Math.sin(angle) * speed,
      spin: Math.random() * Math.PI, vs: (Math.random() - 0.5) * 0.4, w: 5 + Math.random() * 5, h: 8 + Math.random() * 6,
      color: colors[i % colors.length], born: now,
    });
  }
  keepAnimating(tuning.confettiMs + 300);
}

// Zoom the canvas toward a slot and back. The canvas sits inside .boardView, which clips to the board's own box,
// and the animation runs on the canvas: boardBlock already carries the presence animation and the shake (two
// transform animations on one element override each other), and a transformed clip box would scale with it.
function zoomTo(slotIndex) {
  const g = state.geometry;
  if (!g) return;
  // A second jackpot inside the zoom would restart it at full size and move its origin, so the running one finishes first.
  if (state.zoom && (state.zoom.playState === "running" || state.zoom.playState === "pending")) return;
  els.canvas.style.transformOrigin = `${slotX(g, slotIndex)}px ${g.bucketTop + g.bucketH / 2}px`;
  const full = `scale(${tuning.zoomScale})`;
  state.zoom = els.canvas.animate(
    [{ transform: "scale(1)" }, { transform: full, offset: 0.25 }, { transform: full, offset: 0.65 }, { transform: "scale(1)" }],
    { duration: tuning.zoomMs, easing: "ease-in-out" },
  );
}

// jackpot: flash, shake, zoom and banner. A raid of instant jackpots would restart them hundreds of times,
// so one celebration per jackpotGapMs is enough.

function celebrate(drop, now) {
  if (now - state.lastCelebrateAt < tuning.jackpotGapMs) return;
  state.lastCelebrateAt = now;
  const a = anim();
  if (a.jackpotFlash && motionOk()) state.flashAt = now;
  if (a.jackpotShake && motionOk()) {
    els.boardBlock.animate(
      [0, 1, 2, 3, 4, 5, 6, 7].map((i) => ({ transform: `translate(${(i % 2 ? 1 : -1) * (7 - i)}px, ${(i % 3 - 1) * (6 - i * 0.7)}px)` })).concat({ transform: "none" }),
      { duration: 520, easing: "ease-out" },
    );
  }
  if (a.jackpotZoom && motionOk()) zoomTo(drop.slotIndex);
  els.banner.textContent = state.config.text.jackpotText;
  els.banner.classList.remove("show");
  void els.banner.offsetWidth;
  els.banner.classList.add("show");
  keepAnimating(2600);
}

// drawing

function roundRect(x, y, w, h, r) {
  ctx.beginPath();
  ctx.moveTo(x + r, y);
  ctx.arcTo(x + w, y, x + w, y + h, r);
  ctx.arcTo(x + w, y + h, x, y + h, r);
  ctx.arcTo(x, y + h, x, y, r);
  ctx.arcTo(x, y, x + w, y, r);
  ctx.closePath();
}

function fitFont(text, maxWidth, startSize, family) {
  let size = startSize;
  do {
    ctx.font = `${size}px ${family}`;
    if (ctx.measureText(text).width <= maxWidth) break;
    size -= 1;
  } while (size > 8);
  return size;
}

function drawBoard(now) {
  const g = state.geometry;
  const p = state.palette;
  const a = anim();
  ctx.clearRect(0, 0, g.width, g.height);

  if (!isTransparent(p.board)) {
    roundRect(0, 0, g.width, g.height, Math.min(tuning.boardCornerRadius, g.slotW * 0.4));
    ctx.fillStyle = toRgba(p.board, 0.92);
    ctx.fill();
    const sheen = ctx.createLinearGradient(0, 0, 0, g.height);
    sheen.addColorStop(0, "rgba(255,255,255,0.07)");
    sheen.addColorStop(1, "rgba(0,0,0,0.2)");
    ctx.fillStyle = sheen;
    ctx.fill();
  }

  const flash = state.flashAt ? Math.max(0, 1 - (now - state.flashAt) / tuning.flashMs) : 0;
  if (flash > 0) {
    roundRect(0, 0, g.width, g.height, Math.min(tuning.boardCornerRadius, g.slotW * 0.4));
    ctx.fillStyle = toRgba(p.accent, 0.35 * flash);
    ctx.fill();
  }

  // pegs
  for (let row = 0; row < g.rows; row += 1) {
    for (let j = -1; j <= row + 1; j += 1) {
      let x = pegX(g, row, j);
      if (x < g.pegR + 4 || x > g.width - g.pegR - 4) continue;
      const y = pegY(g, row);
      const hit = state.pegs.get(`${row}:${j}`);
      const age = hit ? now - hit.at : Infinity;
      const glow = Math.max(0, 1 - age / tuning.pegGlowMs);
      if (hit && a.pegWobble && motionOk() && age < tuning.pegWobbleMs) x += -hit.dir * g.pegR * 0.55 * Math.exp(-age / 110) * Math.cos(age / 16);
      if (glow > 0) {
        ctx.beginPath();
        ctx.arc(x, y, g.pegR * (1.6 + glow * 1.8), 0, Math.PI * 2);
        ctx.fillStyle = toRgba(p.accent, 0.45 * glow);
        ctx.fill();
      }
      const brass = ctx.createRadialGradient(x - g.pegR * 0.35, y - g.pegR * 0.4, g.pegR * 0.15, x, y, g.pegR);
      brass.addColorStop(0, "rgba(255,255,255,0.95)");
      brass.addColorStop(0.45, glow > 0.3 ? p.accent : p.peg);
      brass.addColorStop(1, "rgba(0,0,0,0.55)");
      ctx.beginPath();
      ctx.arc(x, y, g.pegR, 0, Math.PI * 2);
      ctx.fillStyle = brass;
      ctx.fill();
    }
  }

  // slots
  state.config.slots.forEach((slot, i) => {
    const pulseAt = state.buckets.get(i);
    const pulse = a.bucketPulse && pulseAt ? Math.max(0, 1 - (now - pulseAt) / tuning.bucketPulseMs) : 0;
    const w = g.slotW - 6;
    const x = slotX(g, i) - w / 2;
    const y = g.bucketTop - pulse * 6;
    roundRect(x, y, w, g.bucketH, Math.min(12, w * 0.22));
    ctx.fillStyle = slot.color;
    ctx.globalAlpha = 0.84 + pulse * 0.16;
    ctx.fill();
    ctx.globalAlpha = 1;
    ctx.fillStyle = "rgba(0,0,0,0.18)";
    ctx.fillRect(x + 3, y + g.bucketH - 7, w - 6, 3);
    if (pulse > 0) {
      ctx.lineWidth = 3;
      ctx.strokeStyle = toRgba(p.text, pulse);
      ctx.stroke();
    }
    const size = fitFont(slot.label, w - 8, Math.min(24, g.bucketH * 0.42), p.displayFont);
    ctx.font = `${size}px ${p.displayFont}`;
    ctx.fillStyle = p.bucketText;
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillText(slot.label, x + w / 2, y + g.bucketH / 2 + 1);
  });

  // balls
  for (const ball of state.balls) {
    let pos;
    if (ball.landedAt) {
      const settle = (now - ball.landedAt) / tuning.settleMs;
      const last = ball.points[ball.points.length - 1];
      const bounce = motionOk() ? Math.abs(Math.sin(settle * Math.PI * 2.2)) * (1 - settle) * g.bucketH * 0.25 : 0;
      pos = { x: last.x, y: last.y - bounce, alpha: Math.max(0, 1 - settle), scale: 1, squash: 0 };
    } else {
      pos = ballPosition(ball, now);
      if (pos.done) landBall(ball, now);
      pos.alpha = 1;
    }
    if (ball.drop.ghost) pos.alpha *= tuning.ghostAlpha;
    const r = ball.radius * pos.scale;
    if (a.ballTrail && motionOk()) {
      ball.trail.push({ x: pos.x, y: pos.y });
      if (ball.trail.length > tuning.trailLength) ball.trail.shift();
      ball.trail.forEach((pt, idx) => {
        ctx.beginPath();
        ctx.arc(pt.x, pt.y, r * (0.3 + idx * 0.07), 0, Math.PI * 2);
        ctx.fillStyle = toRgba(ball.color, 0.055 * idx * pos.alpha);
        ctx.fill();
      });
    }
    ctx.save();
    ctx.globalAlpha = pos.alpha;
    ctx.translate(pos.x, pos.y);
    ctx.scale(1 + pos.squash, 1 - pos.squash);
    ctx.shadowColor = "rgba(0,0,0,0.45)";
    ctx.shadowBlur = 8;
    ctx.shadowOffsetY = 3;
    const shine = ctx.createRadialGradient(-r * 0.35, -r * 0.4, r * 0.1, 0, 0, r);
    shine.addColorStop(0, "#FFFFFF");
    shine.addColorStop(0.5, ball.color);
    shine.addColorStop(1, toRgba(ball.color, 0.75));
    ctx.beginPath();
    ctx.arc(0, 0, r, 0, Math.PI * 2);
    ctx.fillStyle = shine;
    ctx.fill();
    ctx.shadowColor = "transparent";
    if (ball.drop.count > 1 && r > 8) {
      ctx.font = `700 ${Math.round(r * 0.72)}px ${p.bodyFont}`;
      ctx.fillStyle = p.shadow;
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillText(state.config.text.ballCountText.replace("{count}", ball.drop.count), 0, 1);
    }
    ctx.restore();

    if (state.config.overlay.showBallNames && ball.drop.user && pos.alpha > 0.05) {
      const max = tuning.nameTagMaxChars;
      const name = ball.drop.user.length > max ? `${ball.drop.user.slice(0, max - 1)}…` : ball.drop.user;
      ctx.font = `700 12px ${p.bodyFont}`;
      const tw = ctx.measureText(name).width + 12;
      const tx = Math.max(2, Math.min(g.width - tw - 2, pos.x - tw / 2));
      const ty = pos.y - r - 22;
      ctx.globalAlpha = pos.alpha * 0.95;
      roundRect(tx, ty, tw, 17, 8);
      ctx.fillStyle = p.nameTagBg;
      ctx.fill();
      ctx.fillStyle = p.nameTagText;
      ctx.textAlign = "left";
      ctx.textBaseline = "middle";
      ctx.fillText(name, tx + 6, ty + 9);
      ctx.globalAlpha = 1;
    }
  }
  state.balls = state.balls.filter((b) => !b.landedAt || now - b.landedAt < tuning.settleMs);

  // floaters
  for (const f of state.floaters) {
    const age = (now - f.start) / tuning.floaterMs;
    let size = Math.min(34, g.slotW * 0.55);
    let y = f.y - age * g.rowGap * 2.2;
    if (f.style === "pop") {
      size *= age < 0.2 ? easeOutBack(age / 0.2) : 1;
      y = f.y - g.rowGap * 0.9;
    }
    ctx.font = `${Math.max(1, size)}px ${p.displayFont}`;
    ctx.textAlign = "center";
    ctx.textBaseline = "alphabetic";
    ctx.globalAlpha = Math.max(0, 1 - age * age);
    ctx.lineWidth = 6;
    ctx.strokeStyle = p.shadow;
    ctx.strokeText(f.text, f.x, y);
    ctx.fillStyle = f.color;
    ctx.fillText(f.text, f.x, y);
    ctx.globalAlpha = 1;
  }
  state.floaters = state.floaters.filter((f) => now - f.start < tuning.floaterMs);

  // confetti
  for (const c of state.confetti) {
    c.vy += 0.28;
    c.vx *= 0.99;
    c.x += c.vx;
    c.y += c.vy;
    c.spin += c.vs;
    ctx.save();
    ctx.globalAlpha = Math.max(0, 1 - (now - c.born) / tuning.confettiMs);
    ctx.translate(c.x, c.y);
    ctx.rotate(c.spin);
    ctx.fillStyle = c.color;
    ctx.fillRect(-c.w / 2, -c.h / 2, c.w, c.h * Math.abs(Math.cos(c.spin * 1.7)));
    ctx.restore();
  }
  state.confetti = state.confetti.filter((c) => now - c.born < tuning.confettiMs && c.y < g.height + 40);
}

// feed

function describe(entry) {
  const t = state.config.text;
  let template = t.subText;
  if (entry.type === "gift") template = entry.count > 1 ? t.giftManyText : t.giftOneText;
  else if (entry.type === "resub") template = t.resubText;
  else if (entry.type === "custom") template = t.customText;
  else if (entry.tier === "prime") template = t.primeText;
  else if (entry.tier === "2" || entry.tier === "3") template = t.tierText;
  return escapeHtml(template)
    .replace(/\{user\}/g, `<span class="feedUser">${escapeHtml(entry.user || "someone")}</span>`)
    .replace(/\{count\}/g, escapeHtml(entry.count))
    .replace(/\{tier\}/g, escapeHtml(entry.tier));
}

function renderFeed(animateFirst) {
  if (!state.config) return;
  const effect = motionOk() ? anim().feedAnimation : "fade";
  const items = state.feed.slice(0, state.config.overlay.feedLength);
  els.feed.innerHTML = items
    .map((e, i) => {
      const cls = ["feedItem", e.jackpot ? "jackpot" : "", i === 0 && animateFirst && effect !== "none" ? `feedIn-${effect}` : ""].join(" ");
      return `<li class="${cls}"><span class="feedChip" style="background:${escapeHtml(e.color || "#5BC0EB")}">${escapeHtml(e.label)}</span><span class="feedText">${describe(e)}</span><span class="feedResult">${formatDelta(e.resultMs)}</span></li>`;
    })
    .join("");
}

function addToFeed(entry) {
  state.feed.unshift(entry);
  state.feed = state.feed.slice(0, 12);
  renderFeed(true);
}

// incoming banner: shown on a moment message, during a big entrance's pause. Plain text only.

function showIncoming(drop, durationMs) {
  if (!state.config || els.boardBlock.hidden) return;
  const text = fillIncoming(state.config.text.incomingText, drop);
  if (!text) return;
  els.incoming.textContent = text;
  els.incoming.style.setProperty("--incomingMs", `${Math.max(durationMs || 0, tuning.incomingMinMs)}ms`);
  els.incoming.classList.toggle("reduced", !motionOk());
  els.incoming.classList.remove("show");
  void els.incoming.offsetWidth;
  els.incoming.classList.add("show");
}

// presence: the widget's entrance and exit. The server decides when; this decides how.

const easings = {
  smooth: "cubic-bezier(.22, .8, .26, 1)",
  snappy: "cubic-bezier(.6, 0, .1, 1)",
  bounce: "cubic-bezier(.34, 1.56, .64, 1)",
  gentle: "ease-in-out",
  linear: "linear",
};

function frames(effect, el) {
  const d = anim().slideDistance;
  const rect = el.getBoundingClientRect();
  const off = {
    slideLeft: d || rect.right + 20,
    slideRight: d || window.innerWidth - rect.left + 20,
    slideUp: d || window.innerHeight - rect.top + 20,
    slideDown: d || rect.bottom + 20,
  };
  const fade = d ? 0 : 1; // sliding from fully off screen doesn't need a fade
  switch (effect) {
    case "fade": return [{ opacity: 0 }, { opacity: 1 }];
    case "pop": return [{ opacity: 0, transform: "scale(0.5)" }, { opacity: 1, transform: "scale(1)" }];
    case "zoom": return [{ opacity: 0, transform: "scale(1.4)" }, { opacity: 1, transform: "scale(1)" }];
    case "slideLeft": return [{ opacity: fade, transform: `translateX(${-off.slideLeft}px)` }, { opacity: 1, transform: "translateX(0)" }];
    case "slideRight": return [{ opacity: fade, transform: `translateX(${off.slideRight}px)` }, { opacity: 1, transform: "translateX(0)" }];
    case "slideUp": return [{ opacity: fade, transform: `translateY(${off.slideUp}px)` }, { opacity: 1, transform: "translateY(0)" }];
    case "slideDown":
    case "drop": return [{ opacity: fade, transform: `translateY(${-off.slideDown}px)` }, { opacity: 1, transform: "translateY(0)" }];
    case "flip": return [{ opacity: 0, transform: "perspective(900px) rotateX(-85deg)" }, { opacity: 1, transform: "perspective(900px) rotateX(0deg)" }];
    default: return [{ opacity: 1 }, { opacity: 1 }];
  }
}

function parts() {
  return [els.boardBlock, els.feed].filter((el) => !el.hidden);
}

function settle(el, visible) {
  el.getAnimations().forEach((a) => a.cancel());
  el.classList.toggle("offstage", !visible && !isGhost);
  el.classList.toggle("ghost", !visible && isGhost);
}

// How one entrance or exit plays: the effect, length, easing and stagger. Reduce motion forces a short fade
// and never reads custom keyframes. A custom effect with empty text plays a fade, with no warning.
function presenceSpec(entering, name) {
  const a = anim();
  const reduce = !motionOk();
  const seq = sequenceOf(a, name);
  const effect = reduce ? "fade" : entering ? seq.effect : a.exitEffect;
  const length = entering ? seq.durationMs : a.exitDurationMs;
  const easing = easings[entering ? seq.easing : a.exitEasing] || easings.smooth;
  const spec = { effect, duration: Math.min(length, reduce ? 300 : 99999), easing, stagger: reduce ? 0 : a.staggerMs, customFrames: null, warned: false };
  if (effect === "custom") readCustom(spec, (entering ? a.customEnterKeyframes : a.customExitKeyframes) || "");
  return spec;
}

// Builds the authored frames once per play, so the board and the feed share one result and one warning.
function readCustom(spec, text) {
  if (!text) {
    spec.effect = "fade";
    return;
  }
  try {
    spec.customFrames = customKeyframes(text, easings);
  } catch (err) {
    warnCustom(spec, err);
    spec.effect = "fade";
  }
}

function warnCustom(spec, err) {
  if (spec.warned) return;
  spec.warned = true;
  console.warn(`plinkathon: custom keyframes could not play (${err.message}), playing a fade`);
}

function runKeyframes(el, keyframes, options, entering) {
  el.animate(keyframes, options).onfinish = () => settle(el, entering);
}

// Custom keyframes play as written, with no blend from where the part is now, so an interrupted entrance
// restarts from its first frame. Any failure plays a fade, and if that fails too the part settles at once:
// every path ends in settle, so the board is never left offstage while the server counts it shown.
function playCustom(el, entering, spec, options) {
  try {
    runKeyframes(el, spec.customFrames, options, entering);
  } catch (err) {
    warnCustom(spec, err);
    const [hidden, shown] = frames("fade", el);
    try {
      runKeyframes(el, entering ? [hidden, shown] : [shown, hidden], options, entering);
    } catch (fadeErr) {
      settle(el, entering);
    }
  }
}

function playPart(el, index, entering, spec) {
  const from = getComputedStyle(el);
  const current = { opacity: from.opacity, transform: from.transform === "none" ? "none" : from.transform };
  const midway = el.getAnimations().some((x) => x.playState === "running");
  el.getAnimations().forEach((x) => x.cancel());
  el.classList.remove("offstage", "ghost");
  if (spec.duration === 0 || spec.effect === "none") return settle(el, entering);
  const options = { duration: spec.duration, delay: index * spec.stagger, easing: spec.easing, fill: "both" };
  if (spec.effect === "custom") return playCustom(el, entering, spec, options);
  const [hidden, shown] = frames(spec.effect, el);
  runKeyframes(el, entering ? [midway ? current : hidden, shown] : [current, hidden], options, entering);
}

function playPresence(entering, name = "normal") {
  const spec = presenceSpec(entering, name);
  parts().forEach((el, index) => playPart(el, index, entering, spec));
}

// A ghost ball in the air when the widget starts to leave is removed, so none is left floating over a closing board.
function dropGhosts() {
  state.balls = state.balls.filter((b) => !b.drop.ghost);
  redraw();
}

// A ghost ball: the server sent its path, the overlay only draws it, and only while the widget is on screen.
function attract(msg) {
  const visible = state.presence === "shown" || state.presence === "entering";
  if (document.hidden || els.boardBlock.hidden || !visible) return;
  spawnBall({ ghost: true, path: msg.path, slotIndex: msg.slotIndex, slotCount: msg.slotCount, durationMs: msg.durationMs });
}

function setPresence(next, animate, name = "normal") {
  const visible = next === "shown" || next === "entering";
  const wasVisible = state.presence === "shown" || state.presence === "entering";
  state.presence = next;
  if (next === "exiting") dropGhosts();
  if (!animate) return parts().forEach((el) => settle(el, visible));
  if (visible !== wasVisible || next === "entering") playPresence(visible, name);
}

// messages

function handle(msg) {
  if (msg.type === "hello") {
    if (isOutdated(msg.version)) return location.reload();
    applyConfig(msg.config);
    state.feed = (msg.recent || []).slice(0, 12);
    renderFeed(false);
    setPresence(msg.presence, false);
  } else if (msg.type === "config") {
    applyConfig(msg.config);
  } else if (msg.type === "widget") {
    if (msg.state === "enter") setPresence("entering", true, msg.sequence === "big" ? "big" : "normal");
    else if (msg.state === "exit") setPresence("exiting", true);
    else if (msg.state === "shown" && state.presence !== "shown" && state.presence !== "entering") setPresence("shown", true);
  } else if (msg.type === "moment") {
    if (msg.kind === "incoming") showIncoming(msg.drop, msg.durationMs);
  } else if (msg.type === "attract") {
    attract(msg);
  } else if (msg.type === "drop") {
    spawnBall(msg.drop);
  } else if (msg.type === "landed") {
    const entry = msg.entry;
    if (entry.instant) landingEffects(entry, performance.now(), false);
    addToFeed(entry);
  }
}

// An upgrade restarts the server while this page stays open in OBS, still running the old script. The first hello says
// which version the page came with, a later one with another version means reload. The preview leaves that to the dashboard.
let pageVersion = null;

function isOutdated(version) {
  if (isPreview || !version) return false;
  pageVersion = pageVersion || version;
  return version !== pageVersion;
}

function connect() {
  const role = isPreview ? "preview" : "overlay";
  const ws = new WebSocket(`${location.protocol === "https:" ? "wss" : "ws"}://${location.host}/ws?role=${role}`);
  ws.onmessage = (event) => handle(JSON.parse(event.data));
  ws.onclose = () => setTimeout(connect, 2000);
  ws.onerror = () => ws.close();
}

// dashboard preview: show unsaved settings live, and replay the entrance on request

// Plays an entrance the way the server would wait for it: the entrance, the stagger and the pause pass
// before the preview counts as shown, and a big entrance shows a sample banner when its pause starts.
function cancelReplay() {
  state.replayTimers.forEach(clearTimeout);
  cancelAnimationFrame(state.replayFrame);
}

function replayEntrance(sequence) {
  const name = sequence === "big" ? "big" : "normal";
  const total = entranceMs(anim(), name);
  const beatMs = sequenceOf(anim(), name).beatMs;
  cancelReplay();
  els.incoming.classList.remove("show");
  setPresence("hidden", false);
  state.replayFrame = requestAnimationFrame(() => setPresence("entering", true, name));
  state.replayTimers = [setTimeout(() => state.presence === "entering" && (state.presence = "shown"), total)];
  if (name === "big") state.replayTimers.push(setTimeout(() => showIncoming(sampleIncomingDrop(anim()), beatMs), total - beatMs));
}

if (isPreview) {
  window.addEventListener("message", (event) => {
    if (event.origin !== location.origin || !event.data) return;
    if (event.data.type === "plinkathon:previewConfig") applyConfig(event.data.config);
    if (event.data.type === "plinkathon:replayEntrance") replayEntrance(event.data.sequence);
    if (event.data.type === "plinkathon:replayExit") {
      cancelReplay();
      setPresence("exiting", true);
    }
  });
}

// demo: loads your real look from the server, then fakes drops locally. Nothing is sent anywhere.

async function startDemo() {
  const hello = await (await fetch("/api/public")).json();
  handle({ ...hello, presence: "shown", recent: [] });
  const names = ["mossyfrog", "PixelPanda", "big_tuna", "quietkid", "Velvet", "orbitron", "lemonade42", "Sir_Plinks"];
  const types = [["sub", "1"], ["sub", "2"], ["gift", "1"], ["resub", "1"], ["sub", "3"], ["sub", "prime"]];
  setInterval(() => {
    const slots = state.config.slots;
    const weights = slots.map((s) => Math.max(0, s.weight));
    let roll = Math.random() * weights.reduce((x, y) => x + y, 0);
    let slotIndex = 0;
    while (roll > weights[slotIndex]) roll -= weights[slotIndex++];
    const path = Array(slots.length - 1).fill(0).fill(1, 0, slotIndex).sort(() => Math.random() - 0.5);
    const [type, tier] = types[Math.floor(Math.random() * types.length)];
    const count = type === "gift" ? [1, 5, 10, 25][Math.floor(Math.random() * 4)] : 1;
    const slot = slots[slotIndex];
    const baseMs = 60_000 * count;
    const resultMs = Math.max(0, slot.mode === "add" ? baseMs + slot.value * 1000 : baseMs * slot.value);
    const drop = {
      dropId: Math.random().toString(36).slice(2), user: names[Math.floor(Math.random() * names.length)], type, tier, count,
      path, slotIndex, label: slot.label, color: slot.color, baseMs, resultMs, durationMs: state.config.dropDurationMs,
      jackpot: state.config.jackpotAt > 0 && resultMs / baseMs >= state.config.jackpotAt,
    };
    spawnBall(drop);
    setTimeout(() => addToFeed(drop), drop.durationMs);
  }, 1900);
}

// render loop: it runs only while something moves and stops when nothing does, so an idle widget
// schedules no frames and costs almost nothing in OBS. Anything that changes what the canvas shows calls
// redraw() (a one-off change) or keepAnimating() (motion that lasts a while); both ask for a frame.

function requestDraw() {
  if (state.framePending) return;
  state.framePending = true;
  requestAnimationFrame(frame);
}

function redraw() {
  state.dirty = true;
  requestDraw();
}

function frame(now) {
  state.framePending = false; // first, so a keepAnimating called while drawing (a landing) asks for the next frame
  if (!state.config || !state.geometry || els.boardBlock.hidden) return; // whatever fixes this calls redraw()
  if (state.dirty || now < state.animateUntil) {
    drawBoard(now);
    state.dirty = false;
  }
  if (now < state.animateUntil) requestDraw();
}

// Canvas text doesn't wait for web fonts, so load them up front and redraw once they arrive.
function loadFonts() {
  if (!document.fonts || !state.palette.displayFont) return;
  Promise.all([document.fonts.load(`24px ${state.palette.displayFont}`), document.fonts.load(`700 12px ${state.palette.bodyFont}`)])
    .catch(() => {})
    .then(redraw);
}
document.fonts?.ready.then(redraw);
window.addEventListener("resize", redraw);
requestDraw();
if (isDemo) startDemo();
else connect();
