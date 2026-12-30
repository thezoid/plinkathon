// SPDX-License-Identifier: AGPL-3.0-or-later
// Plinkathon dashboard. The settings form is generated from the server's settings
// schema (GET /api/settings/schema), so a Field added in config.py appears here
// with no JS changes. Widget hints in the schema pick special inputs.

const $ = (id) => document.getElementById(id);

const sectionOrder = ["board", "events", "twitch", "overlay", "animation", "text", "outputs", "obs", "access"];
const fieldExtras = {
  "obs.lastDropTextSource": { list: "obsInputs" },
  "obs.dropMediaSource": { list: "obsInputs" },
  "obs.jackpotMediaSource": { list: "obsInputs" },
};
const rangeFields = { "overlay.soundVolume": { min: 0, max: 100, step: 1 }, "overlay.tickVolume": { min: 0, max: 100, step: 1 }, "overlay.landVolume": { min: 0, max: 100, step: 1 }, "overlay.jackpotVolume": { min: 0, max: 100, step: 1 }, "overlay.pegScale": { min: 0.4, max: 2.5, step: 0.05 }, "overlay.ballScale": { min: 0.4, max: 2.5, step: 0.05 }, "overlay.rowSpacing": { min: 0.5, max: 1.6, step: 0.05 } };

const slotPresets = {
  classic: { name: "Classic 9 (default)", slots: [["5x", 5, 1, "#FF5D8F"], ["2x", 2, 8, "#F2C14E"], ["1.5x", 1.5, 28, "#3DDC97"], ["1x", 1, 56, "#5BC0EB"], ["0.5x", 0.5, 70, "#9B8AC4"], ["1x", 1, 56, "#5BC0EB"], ["1.5x", 1.5, 28, "#3DDC97"], ["2x", 2, 8, "#F2C14E"], ["5x", 5, 1, "#FF5D8F"]] },
  even: { name: "Even odds 7", slots: [["3x", 3, 1, "#FF5D8F"], ["0.5x", 0.5, 1, "#9B8AC4"], ["1.5x", 1.5, 1, "#3DDC97"], ["1x", 1, 1, "#5BC0EB"], ["1.5x", 1.5, 1, "#3DDC97"], ["0.5x", 0.5, 1, "#9B8AC4"], ["3x", 3, 1, "#FF5D8F"]] },
  bonus: { name: "Flat bonuses 5", slots: [["+5m", 300, 1, "#FF5D8F", "add"], ["+1m", 60, 3, "#3DDC97", "add"], ["+0", 0, 4, "#5BC0EB", "add"], ["+1m", 60, 3, "#3DDC97", "add"], ["+5m", 300, 1, "#FF5D8F", "add"]] },
  spicy: { name: "Spicy 11", slots: [["10x", 10, 1, "#FF5D8F"], ["3x", 3, 10, "#F2C14E"], ["1.5x", 1.5, 45, "#3DDC97"], ["1x", 1, 120, "#5BC0EB"], ["0.5x", 0.5, 210, "#9B8AC4"], ["0x", 0, 252, "#45386E"], ["0.5x", 0.5, 210, "#9B8AC4"], ["1x", 1, 120, "#5BC0EB"], ["1.5x", 1.5, 45, "#3DDC97"], ["3x", 3, 10, "#F2C14E"], ["10x", 10, 1, "#FF5D8F"]] },
};

const themePresets = [
  { name: "Pachinko plum", file: "", colors: { textColor: "#FFF4E0", accentColor: "#FF5D8F", pegColor: "#F2C14E", boardColor: "#2A1E47", bucketTextColor: "#1E1433", ballColor: "#FFF4E0", tier2BallColor: "#5BC0EB", tier3BallColor: "#F2C14E", giftBallColor: "#FF5D8F" } },
  { name: "Neon", file: "neon.css", colors: { textColor: "#EAFBFF", accentColor: "#FF2BD6", pegColor: "#35F0FF", boardColor: "transparent", bucketTextColor: "#07121A", ballColor: "#FFFFFF", tier2BallColor: "#7CFFB2", tier3BallColor: "#FFE45C", giftBallColor: "#FF2BD6" } },
  { name: "Daylight", file: "daylight.css", colors: { textColor: "#2B2340", accentColor: "#E8476F", pegColor: "#7B6FA6", boardColor: "#FBF7FF", bucketTextColor: "#FFFFFF", ballColor: "#2B2340", tier2BallColor: "#2E8BC0", tier3BallColor: "#D39A12", giftBallColor: "#E8476F" } },
  { name: "Midnight mono", file: "", colors: { textColor: "#E8E8F0", accentColor: "#FFFFFF", pegColor: "#9AA0B5", boardColor: "#101218", bucketTextColor: "#101218", ballColor: "#FFFFFF", tier2BallColor: "#C9D1E6", tier3BallColor: "#FFE08A", giftBallColor: "#FFFFFF" } },
];

const ui = { schema: null, saved: null, draft: null, activeTab: "board", results: [], status: null, stats: null, variables: [], themes: [] };

// helpers

function storageGet(key) { try { return localStorage.getItem(key); } catch { return null; } }
function storageSet(key, value) { try { localStorage.setItem(key, value); } catch { /* private mode */ } }
const clone = (v) => JSON.parse(JSON.stringify(v));
const pad = (v) => String(v).padStart(2, "0");

function debounce(fn, ms) {
  let timer;
  return (...args) => { clearTimeout(timer); timer = setTimeout(() => fn(...args), ms); };
}

function toast(message, isError = false, ms = isError ? 5500 : 2400) {
  const box = $("toast");
  box.textContent = message;
  box.classList.toggle("error", isError);
  box.classList.add("show");
  clearTimeout(toast.timer);
  toast.timer = setTimeout(hideToast, ms);
}

// A toast covers whatever sits under the top right corner, so a click on it puts it away at once.
function hideToast() {
  clearTimeout(toast.timer);
  $("toast").classList.remove("show");
}
$("toast").addEventListener("click", hideToast);

function el(tag, attrs = {}, children = []) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(attrs)) {
    if (key === "class") node.className = value;
    else if (key === "text") node.textContent = value;
    else if (key.startsWith("on") && typeof value === "function") node.addEventListener(key.slice(2), value);
    else if (value !== undefined && value !== null && value !== false) node.setAttribute(key, value === true ? "" : value);
  }
  for (const child of [].concat(children)) if (child !== null && child !== undefined && child !== false) node.append(child);
  return node;
}

function formatClock(ms) {
  const total = Math.round(Math.abs(ms) / 1000);
  const h = Math.floor(total / 3600);
  const m = Math.floor((total % 3600) / 60);
  const s = total % 60;
  return h ? `${h}:${pad(m)}:${pad(s)}` : `${m}:${pad(s)}`;
}

const formatDelta = (ms) => `${ms < 0 ? "−" : "+"}${formatClock(ms)}`;

function humanDuration(seconds) {
  const total = Math.round(seconds);
  const h = Math.floor(total / 3600);
  const m = Math.floor((total % 3600) / 60);
  const s = total % 60;
  const parts = [];
  if (h) parts.push(`${h} h`);
  if (m) parts.push(`${m} min`);
  if (s || !parts.length) parts.push(`${s} s`);
  return parts.join(" ");
}

// accepts 60, 1:00, 1:30:00, 90s, 2m, 1h30m
function parseDuration(text) {
  const value = String(text).trim().toLowerCase();
  if (!value) return NaN;
  if (/^\d+(\.\d+)?$/.test(value)) return Number(value);
  if (/^\d+(:\d{1,2}){1,2}$/.test(value)) return value.split(":").map(Number).reduce((acc, part) => acc * 60 + part, 0);
  const match = value.match(/^(?:(\d+(?:\.\d+)?)h)?\s*(?:(\d+(?:\.\d+)?)m(?:in)?)?\s*(?:(\d+(?:\.\d+)?)s)?$/);
  if (match && (match[1] || match[2] || match[3])) return Number(match[1] || 0) * 3600 + Number(match[2] || 0) * 60 + Number(match[3] || 0);
  return NaN;
}

async function copyText(text) {
  try {
    await navigator.clipboard.writeText(text);
    toast("Copied");
  } catch {
    toast("The browser blocked copying. Select the text and copy it by hand.", true);
  }
}

function randomToken() {
  const bytes = new Uint8Array(24);
  crypto.getRandomValues(bytes);
  return btoa(String.fromCharCode(...bytes)).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
}

// API

class ApiError extends Error {
  constructor(status, detail) {
    super(typeof detail === "string" ? detail : `Request failed (${status})`);
    this.status = status;
    this.detail = detail;
  }
}

async function apiFetch(path, options = {}) {
  const headers = { "Content-Type": "application/json", ...(options.headers || {}) };
  const token = storageGet("plinkathonToken");
  if (token) headers.Authorization = `Bearer ${token}`;
  const resp = await fetch(path, { ...options, headers });
  if (resp.status === 401) {
    await askForToken();
    return apiFetch(path, options);
  }
  const body = await resp.json().catch(() => ({}));
  if (!resp.ok) throw new ApiError(resp.status, body.detail);
  return body;
}

function askForToken() {
  return new Promise((resolve) => {
    const dialog = $("tokenDialog");
    dialog.addEventListener("close", () => { storageSet("plinkathonToken", $("tokenInput").value.trim()); resolve(); }, { once: true });
    if (dialog.open) return; // another request asked first, and someone may be typing
    $("tokenInput").value = storageGet("plinkathonToken") || "";
    dialog.showModal();
  });
}

function confirmAction(title, text, okLabel = "Confirm", cancelLabel = "Cancel") {
  return new Promise((resolve) => {
    const dialog = $("confirmDialog");
    $("confirmTitle").textContent = title;
    $("confirmText").textContent = text;
    $("confirmOk").textContent = okLabel;
    $("confirmCancel").textContent = cancelLabel;
    dialog.addEventListener("close", () => resolve(dialog.returnValue === "ok"), { once: true });
    dialog.returnValue = "";  // Escape leaves returnValue as it was, so a stale "ok" would count as confirmed
    dialog.showModal();
  });
}

function formatErrors(detail) {
  if (!Array.isArray(detail)) return String(detail || "Could not save");
  return detail.map((d) => `${(d.loc || []).filter((x) => x !== "body").join(" > ")}: ${d.msg}`).join("\n");
}

// status, stats, results

function setStatus(status) {
  ui.status = status;
  const obs = status.obs || "disabled";
  const obsPill = $("obsPill");
  obsPill.classList.toggle("good", obs === "connected");
  obsPill.classList.toggle("bad", obs.startsWith("error"));
  obsPill.querySelector(".pillText").textContent = obsPillText(obs, status.obsVersion);
  obsPill.title = obs;
  twitchSetPill(status.twitch);
  twitchStatusChanged(status.twitch);

  const overlayPill = $("overlayPill");
  overlayPill.classList.toggle("good", status.overlays > 0);
  overlayPill.querySelector(".pillText").textContent = status.overlays ? `${status.overlays} overlay${status.overlays > 1 ? "s" : ""} open` : "No overlay open";

  const outputsPill = $("outputsPill");
  const failing = status.failingOutputs || [];
  outputsPill.classList.toggle("good", status.outputs > 0 && failing.length === 0);
  outputsPill.classList.toggle("bad", failing.length > 0);
  outputsPill.querySelector(".pillText").textContent = failing.length
    ? `${failing.join(", ")} failing`
    : status.outputs ? `${status.outputs} output${status.outputs > 1 ? "s" : ""} on` : "No outputs yet";

  const waiting = status.queued + status.inFlight;
  $("queuePill").hidden = waiting === 0;
  $("queuePill").textContent = `${waiting} ball${waiting === 1 ? "" : "s"} in play`;
  const line = $("obsStatusLine");
  if (line) line.textContent = `Status: ${obs}`;
  refreshObsProblems();
}

function obsPillText(obs, version) {
  if (obs === "connected") return `OBS connected${version ? ` (${version})` : ""}`;
  if (obs === "disabled") return "OBS off";
  if (obs === "connecting") return "Connecting to OBS";
  return obs.includes("password") ? "Check the OBS password" : "OBS not reachable";
}

// Sources OBS doesn't have. The status only says how many there are, because their names need the token.
async function refreshObsProblems() {
  if (!ui.saved) return; // the settings load asks for the token first
  const turn = refreshObsProblems.turn = (refreshObsProblems.turn || 0) + 1;
  const { problems } = ui.status?.obsProblems ? await apiFetch("/api/obs/problems").catch((err) => ({ problems: [`Couldn't read the OBS problems: ${err.message}`] })) : { problems: [] };
  if (turn !== refreshObsProblems.turn) return; // a newer status is already being shown
  $("obsProblems")?.replaceChildren(...problems.map((text) => el("li", { text })));
}

function renderStats(stats) {
  if (!stats) return;
  ui.stats = stats;
  const bonus = stats.resultMs - stats.baseMs;
  const items = [
    ["Drops", String(stats.drops)],
    ["Subs", String(stats.subs)],
    ["Time sent", formatClock(stats.resultMs)],
    ["Board bonus", formatDelta(bonus)],
    ["Jackpots", String(stats.jackpots)],
    ["Best drop", stats.best ? formatClock(stats.best.resultMs) : "none", stats.best ? `${stats.best.user}, ${stats.best.label}` : ""],
  ];
  $("stats").replaceChildren(...items.map(([label, value, sub]) => el("div", {}, [el("dt", { text: label }), el("dd", {}, [value, sub ? el("small", { text: sub }) : null])])));
}

function flashStats() {
  const panel = document.querySelector(".statsPanel");
  panel.classList.add("chase");
  clearTimeout(flashStats.timer);
  flashStats.timer = setTimeout(() => panel.classList.remove("chase"), 1400);
}

function describe(entry) {
  if (entry.type === "gift") return entry.count > 1 ? `gifted ${entry.count}` : "gifted a sub";
  if (entry.type === "resub") return "resubbed";
  if (entry.type === "custom") return "custom event";
  if (entry.tier === "prime") return "Prime sub";
  return entry.tier && entry.tier !== "1" ? `tier ${entry.tier} sub` : "subbed";
}

async function loadResults() {
  try {
    ui.results = await apiFetch("/api/results?limit=60");
    renderResults();
  } catch (err) {
    toast(err.message, true);
  }
}

const refreshResults = debounce(loadResults, 350);

function renderResults() {
  const enabledTargets = (ui.saved?.outputs.targets || []).filter((t) => t.enabled);
  const list = $("activity");
  list.replaceChildren(...ui.results.map((entry) => {
    const when = new Date(entry.ts).toLocaleTimeString([], { hour: "numeric", minute: "2-digit" });
    const who = el("span", { class: "who" }, [`${entry.user || "someone"} `, el("span", { text: describe(entry) })]);
    const chip = el("span", { class: "chip", text: entry.label, style: `background:${entry.color || "#5BC0EB"}` });
    const delta = el("span", { class: "delta", text: formatDelta(entry.resultMs), title: `Base ${formatClock(entry.baseMs)}` });
    const badges = [];
    const fresh = Date.now() - entry.ts < 12000;
    for (const target of enabledTargets) {
      const record = entry.deliveries[target.name];
      if (record?.skipped) badges.push(el("span", { class: "badge skipped", text: `${target.name} skipped`, title: skippedCopy.badge }));
      else if (record) badges.push(el("span", { class: `badge ${record.ok ? "ok" : "failed"}`, text: target.name, title: record.ok ? `HTTP ${record.status} in ${record.ms} ms` : record.error || "failed" }));
      else if (fresh) badges.push(el("span", { class: "badge", text: `${target.name} sending` }));
    }
    for (const [name, record] of Object.entries(entry.deliveries)) {
      if (enabledTargets.some((t) => t.name === name)) continue;
      if (record.skipped) badges.push(el("span", { class: "badge skipped", text: `${name} skipped`, title: skippedCopy.badge }));
      else badges.push(el("span", { class: `badge ${record.ok ? "ok" : "failed"}`, text: name }));
    }
    if (entry.instant) badges.push(el("span", { class: "badge tag", text: entry.slotIndex === null ? "board off" : "no animation (queue full)", title: "Rolled without a ball on screen" }));
    if (entry.jackpot) badges.push(el("span", { class: "badge tag", text: "jackpot" }));
    if (Object.values(entry.deliveries).some(isFailedRecord)) {
      badges.push(el("button", { type: "button", class: "small", text: "Resend failed", onclick: () => resend(entry) }));
    }
    return el("li", {}, [el("span", { class: "when", text: when }), who, chip, delta, badges.length ? el("div", { class: "deliveries" }, badges) : null]);
  }));
  $("activityEmpty").hidden = ui.results.length > 0;
}

// Asks first when a resend could add the time twice. The set comes from the saved settings, as the server's does.
async function resend(entry) {
  const { targets, caution } = resendTargets(entry, ui.saved?.outputs.targets || []);
  if (caution.length && !(await confirmAction(resendTitle(targets), resendText(caution, entry), "Resend result", "Don't resend"))) return;
  try {
    const { resending } = await apiFetch(`/api/results/${entry.dropId}/resend`, { method: "POST" });
    toast(resending.length ? `Resending to ${resending.join(", ")}` : "Nothing to resend");
  } catch (err) {
    toast(err.message, true);
  }
}

// websocket

const failureToasts = {};

function connect() {
  const ws = new WebSocket(`${location.protocol === "https:" ? "wss" : "ws"}://${location.host}/ws?role=dashboard`);
  ws.onmessage = (event) => {
    const msg = JSON.parse(event.data);
    if (msg.type === "hello") {
      setStatus(msg.status);
      renderStats(msg.stats);
    } else if (msg.type === "status") {
      setStatus(msg.status);
    } else if (msg.type === "landed") {
      renderStats(msg.stats);
      flashStats();
      refreshResults();
    } else if (msg.type === "delivery") {
      refreshResults();
      if (!msg.ok && !msg.skipped && Date.now() - (failureToasts[msg.target] || 0) > 60000) {
        failureToasts[msg.target] = Date.now();
        toast(`${msg.target} didn't accept a result. It's marked in Recent results, where you can resend.`, true);
      }
    }
  };
  ws.onclose = () => setTimeout(connect, 2000);
  ws.onerror = () => ws.close();
}

// preview

function previewView(settings) {
  return {
    overlay: settings.overlay, text: settings.text,
    animation: {
      ...settings.animation,
      customEnterKeyframes: keyframePreviewText("customEnterKeyframes", settings.animation.customEnterKeyframes),
      customExitKeyframes: keyframePreviewText("customExitKeyframes", settings.animation.customExitKeyframes),
    },
    slots: settings.board.slots, dropDurationMs: settings.board.dropDurationMs, jackpotAt: settings.board.jackpotAt,
  };
}

function postToPreview(message) {
  $("preview").contentWindow?.postMessage(message, location.origin);
}

const pushPreview = debounce(() => {
  if (ui.draft) postToPreview({ type: "plinkathon:previewConfig", config: previewView(ui.draft) });
}, 120);

function fitPreview() {
  const wrap = $("previewWrap");
  const scale = wrap.clientWidth / 640;
  $("preview").style.transform = `scale(${scale})`;
  wrap.style.height = `${Math.min(900 * scale, window.innerHeight * 0.7)}px`;
}

function renderLinks() {
  const base = `${location.origin}/overlay`;
  const links = [["Board and list", base], ["Board only", `${base}?only=board`], ["List only", `${base}?only=feed`], ["Demo loop", `${base}?demo&bg`]];
  $("linkList").replaceChildren(...links.map(([label, url]) => el("div", { class: "linkItem" }, [
    el("span", { text: label }),
    el("input", { value: url, readonly: true, "aria-label": `${label} link`, onfocus: (e) => e.target.select() }),
    el("button", { class: "small", type: "button", text: "Copy", onclick: () => copyText(url) }),
  ])));
}

// settings: dirty tracking

function sectionDirty(section) {
  return JSON.stringify(ui.draft[section]) !== JSON.stringify(ui.saved[section]);
}

function markDirty() {
  if (!ui.draft) return;
  const anyDirty = sectionOrder.some(sectionDirty);
  $("saveBar").hidden = !anyDirty;
  $("previewNote").hidden = !anyDirty;
  sectionOrder.forEach((s) => $(`tab-${s}`)?.classList.toggle("dirty", sectionDirty(s)));
  pushPreview();
  updateEv();
  updateTimeline();
  refreshKeyframeLines();
  updateTwitchCard();
}

// settings: rendering

function resolveDef(prop) {
  const ref = prop.$ref || prop.allOf?.[0]?.$ref || prop.items?.$ref;
  return ref ? ui.schema.$defs[ref.split("/").pop()] : prop;
}

function renderSettings() {
  const tabs = $("tabs");
  const panels = $("tabPanels");
  tabs.replaceChildren();
  panels.replaceChildren();
  sectionOrder.forEach((section) => {
    const def = resolveDef(ui.schema.properties[section]);
    const selected = section === ui.activeTab;
    tabs.append(el("button", {
      type: "button", role: "tab", id: `tab-${section}`, "aria-selected": String(selected), "aria-controls": `panel-${section}`,
      tabindex: selected ? "0" : "-1", text: def.title || section,
      onclick: () => selectTab(section),
      onkeydown: (e) => {
        const i = sectionOrder.indexOf(section);
        const next = { ArrowRight: i + 1, ArrowLeft: i - 1, Home: 0, End: sectionOrder.length - 1 }[e.key];
        if (next === undefined) return;
        e.preventDefault();
        selectTab(sectionOrder[(next + sectionOrder.length) % sectionOrder.length], true);
      },
    }));
    const panel = el("div", { role: "tabpanel", id: `panel-${section}`, "aria-labelledby": `tab-${section}`, hidden: !selected });
    if (def.description) panel.append(el("p", { class: "tabIntro", text: def.description }));
    const before = sectionExtrasBefore(section);
    if (before) panel.append(before);
    const grid = el("div", { class: "fieldGrid" });
    for (const [key, prop] of Object.entries(def.properties)) {
      grid.append(renderField(prop, bind(ui.draft[section], key), { id: `f-${section}-${key}`, path: `${section}.${key}` }));
    }
    panel.append(grid);
    const after = sectionExtrasAfter(section);
    if (after) panel.append(after);
    panels.append(panel);
  });
  markDirty();
}

function selectTab(section, focus = false) {
  ui.activeTab = section;
  sectionOrder.forEach((s) => {
    const tab = $(`tab-${s}`);
    tab.setAttribute("aria-selected", String(s === section));
    tab.tabIndex = s === section ? 0 : -1;
    $(`panel-${s}`).hidden = s !== section;
  });
  if (focus) $(`tab-${section}`).focus();
}

function bind(obj, key) {
  return { get: () => obj[key], set: (value) => { obj[key] = value; markDirty(); } };
}

function fieldShell(id, prop, control, extraClass = "") {
  const wrap = el("div", { class: `field ${extraClass}` }, [el("label", { for: id, text: prop.title })]);
  wrap.append(control);
  if (prop.description) wrap.append(el("p", { class: "hint", text: prop.description }));
  return wrap;
}

function renderField(prop, binding, { id, path }) {
  const value = binding.get();
  const widget = prop.widget;
  const extras = fieldExtras[path] || {};

  if (widget === "slots") return renderSlotEditor(prop);
  if (widget === "objectList") return renderObjectList(prop, binding, path);
  if (widget === "soundFile") return renderSoundField(prop, binding, { id, path });

  if (prop.type === "boolean") {
    const input = el("input", { type: "checkbox", role: "switch", id, onchange: (e) => binding.set(e.target.checked) });
    input.checked = Boolean(value);
    const wrap = el("div", { class: "field switchField" }, [el("label", { for: id, text: prop.title }), el("span", { class: "switch" }, [input, el("span")])]);
    if (prop.description) wrap.append(el("p", { class: "hint", text: prop.description }));
    return wrap;
  }

  if (prop.enum) {
    const names = prop.enumLabels || {};
    const select = el("select", { id, onchange: (e) => binding.set(e.target.value) }, prop.enum.map((opt) => el("option", { value: opt, text: names[opt] || opt })));
    select.value = value;
    return fieldShell(id, prop, select);
  }

  if (widget === "duration") {
    const readout = el("span", { class: "durationReadout", text: humanDuration(value) });
    const input = el("input", {
      id, value: String(value), autocomplete: "off",
      oninput: (e) => {
        const seconds = parseDuration(e.target.value);
        const ok = Number.isFinite(seconds) && seconds >= 0;
        e.target.setAttribute("aria-invalid", String(!ok));
        readout.textContent = ok ? humanDuration(seconds) : "Try 60, 1:30, 90s or 2m";
        if (ok) binding.set(prop.type === "integer" ? Math.round(seconds) : seconds);
      },
    });
    return fieldShell(id, prop, el("div", { class: "field" }, [input, readout]));
  }

  if (widget === "color") {
    const text = el("input", { id, value, autocomplete: "off", spellcheck: "false" });
    const picker = el("input", { type: "color", "aria-label": `${prop.title} picker`, value: /^#[0-9a-f]{6}$/i.test(value) ? value : "#000000" });
    picker.addEventListener("input", () => { text.value = picker.value.toUpperCase(); binding.set(text.value); });
    text.addEventListener("input", () => { if (/^#[0-9a-f]{6}$/i.test(text.value)) picker.value = text.value; binding.set(text.value.trim()); });
    return fieldShell(id, prop, el("div", { class: "inline" }, [picker, text]));
  }

  if (widget === "secret") {
    const input = el("input", { id, type: "password", value, autocomplete: "off", spellcheck: "false", oninput: (e) => binding.set(e.target.value) });
    const reveal = el("button", { type: "button", class: "small", text: "Show", onclick: () => { const hidden = input.type === "password"; input.type = hidden ? "text" : "password"; reveal.textContent = hidden ? "Hide" : "Show"; } });
    const buttons = [reveal, el("button", { type: "button", class: "small", text: "Copy", onclick: () => copyText(input.value) })];
    if (!path.startsWith("obs.")) buttons.push(el("button", { type: "button", class: "small", text: "New", onclick: () => { input.value = randomToken(); binding.set(input.value); toast("New value made. Save to apply it."); } }));
    return fieldShell(id, prop, el("div", { class: "inline" }, [input, ...buttons]), "secretField");
  }

  if (widget === "template") {
    const area = el("textarea", { id, spellcheck: "false", rows: 6 });
    area.value = value;
    area.addEventListener("input", () => {
      binding.set(area.value);
      area.setAttribute("aria-invalid", String(!templateLooksValid(area.value)));
    });
    const chips = el("div", { class: "chips", "aria-label": "Insert a variable" }, ui.variables.map((v) => el("button", {
      type: "button", text: `{${v.name}}`, title: v.description,
      onclick: () => { area.setRangeText(`{${v.name}}`, area.selectionStart, area.selectionEnd, "end"); area.focus(); area.dispatchEvent(new Event("input")); },
    })));
    return fieldShell(id, prop, el("div", { class: "field" }, [area, chips]), "wide");
  }

  if (widget === "textarea" && prop.check === "keyframes") return renderKeyframeField(prop, binding, { id, path });

  if (widget === "textarea") {
    const area = el("textarea", { id, spellcheck: "false", rows: prop.rows || 5, placeholder: prop.placeholder });
    area.value = value;
    area.addEventListener("input", () => binding.set(area.value));
    return fieldShell(id, prop, area, prop.rows && prop.rows < 4 ? "" : "wide");
  }

  if (rangeFields[path]) {
    const r = rangeFields[path];
    const number = el("input", { type: "number", value, min: r.min, max: r.max, step: r.step, "aria-label": `${prop.title} value` });
    const range = el("input", { type: "range", id, value, min: r.min, max: r.max, step: r.step });
    range.addEventListener("input", () => { number.value = range.value; binding.set(Number(range.value)); });
    number.addEventListener("input", () => { if (number.checkValidity() && number.value !== "") { range.value = number.value; binding.set(Number(number.value)); } });
    return fieldShell(id, prop, el("div", { class: "rangeRow" }, [range, number]));
  }

  if (prop.type === "integer" || prop.type === "number") {
    const input = el("input", {
      id, type: "number", value, step: prop.type === "integer" ? 1 : "any",
      min: prop.minimum ?? prop.exclusiveMinimum, max: prop.maximum ?? prop.exclusiveMaximum,
      oninput: (e) => {
        const ok = e.target.value !== "" && e.target.checkValidity();
        e.target.setAttribute("aria-invalid", String(!ok));
        if (ok) binding.set(Number(e.target.value));
      },
    });
    return fieldShell(id, prop, input);
  }

  const list = widget === "themeFile" ? "themeFiles" : extras.list;
  const input = el("input", { id, value: value ?? "", autocomplete: "off", spellcheck: "false", list, placeholder: prop.placeholder, oninput: (e) => binding.set(e.target.value) });
  return fieldShell(id, prop, input, path.endsWith(".url") ? "wide" : "");
}

function templateLooksValid(text) {
  if (!/^\s*[{[]/.test(text)) return true;
  const sample = text.replace(/\{([a-zA-Z][a-zA-Z0-9]*)\}/g, (m, name) => (name === "json" ? "{}" : ui.variables.some((v) => v.name === name) ? "0" : m));
  try { JSON.parse(sample); return true; } catch { return false; }
}

// slot editor

function slotOdds(slots) {
  const weights = slots.map((s) => Math.max(0, Number(s.weight) || 0));
  const total = weights.reduce((a, b) => a + b, 0) || 1;
  return weights.map((w) => w / total);
}

function applySlot(slot, baseMs) {
  const value = Number(slot.value) || 0;
  return Math.max(0, slot.mode === "add" ? baseMs + value * 1000 : baseMs * value);
}

function renderSlotEditor(prop) {
  const wrap = el("div", { class: "field wide" }, [el("span", { class: "fieldLabel", text: prop.title })]);
  if (prop.description) wrap.append(el("p", { class: "hint", text: prop.description }));
  const tbody = el("tbody");
  const table = el("table", { class: "slotTable" }, [
    el("thead", {}, el("tr", {}, ["Label", "Mode", "Value", "Weight", "Chance", "Color", ""].map((h) => el("th", { text: h })))),
    tbody,
  ]);
  const oddsBar = el("div", { class: "oddsBar", "aria-hidden": "true" });
  const openEffects = new Set();

  const refreshOdds = () => {
    const slots = ui.draft.board.slots;
    const odds = slotOdds(slots);
    tbody.querySelectorAll("[data-odds]").forEach((cell) => {
      const p = odds[Number(cell.dataset.odds)];
      cell.textContent = `${(p * 100).toFixed(p < 0.01 ? 2 : 1)}%`;
    });
    oddsBar.replaceChildren(...slots.map((s, i) => el("span", { style: `flex:${odds[i] || 0.0001};background:${s.color}`, title: `${s.label}: ${(odds[i] * 100).toFixed(1)}%` })));
  };

  const redraw = () => {
    const slots = ui.draft.board.slots;
    tbody.replaceChildren(...slots.flatMap((slot, i) => {
      const update = (field, cast = (v) => v) => (e) => { slot[field] = cast(e.target.value); markDirty(); refreshOdds(); };
      const mode = el("select", { "aria-label": `Slot ${i + 1} mode`, onchange: update("mode") }, [el("option", { value: "multiply", text: "multiply" }), el("option", { value: "add", text: "add seconds" })]);
      mode.value = slot.mode;
      const colorText = el("input", { value: slot.color, "aria-label": `Slot ${i + 1} color`, size: 8 });
      const picker = el("input", { type: "color", value: /^#[0-9a-f]{6}$/i.test(slot.color) ? slot.color : "#5BC0EB", "aria-label": `Slot ${i + 1} color picker` });
      picker.addEventListener("input", () => { slot.color = picker.value.toUpperCase(); colorText.value = slot.color; markDirty(); refreshOdds(); });
      colorText.addEventListener("input", () => { slot.color = colorText.value.trim(); if (/^#[0-9a-f]{6}$/i.test(slot.color)) picker.value = slot.color; markDirty(); refreshOdds(); });
      const toggle = slotToggleButton(i, openEffects.has(i), () => {
        if (openEffects.has(i)) openEffects.delete(i);
        else openEffects.add(i);
        redraw();
        tbody.querySelector(`[aria-controls="slotDetail-${i}"]`)?.focus();
      });
      const remove = el("button", { type: "button", class: "small ghost dangerText", text: "Remove", "aria-label": `Remove slot ${i + 1}`, disabled: slots.length <= 2, onclick: () => { slots.splice(i, 1); openEffects.clear(); markDirty(); redraw(); } });
      const row = el("tr", {}, [
        el("td", {}, el("input", { class: "labelInput", value: slot.label, maxlength: 12, "aria-label": `Slot ${i + 1} label`, oninput: update("label") })),
        el("td", {}, mode),
        el("td", {}, el("input", { type: "number", step: "any", value: slot.value, "aria-label": `Slot ${i + 1} value`, oninput: update("value", Number) })),
        el("td", {}, el("input", { type: "number", step: "any", min: 0, value: slot.weight, "aria-label": `Slot ${i + 1} weight`, oninput: update("weight", Number) })),
        el("td", { class: "odds", "data-odds": i }),
        el("td", {}, el("div", { class: "swatchCell" }, [picker, colorText])),
        el("td", {}, el("div", { class: "slotActions" }, [toggle, remove])),
      ]);
      return openEffects.has(i) ? [row, slotDetailRow(slot, i)] : [row];
    }));
    refreshOdds();
  };

  const presetSelect = el("select", { "aria-label": "Load a slot preset" }, [el("option", { value: "", text: "Load a preset" }), ...Object.entries(slotPresets).map(([k, p]) => el("option", { value: k, text: p.name }))]);
  presetSelect.addEventListener("change", () => {
    const preset = slotPresets[presetSelect.value];
    if (!preset) return;
    ui.draft.board.slots = preset.slots.map(([label, value, weight, color, mode]) => ({ label, value, weight, color, mode: mode || "multiply", landSound: "", confetti: "auto", floaterColor: "" }));
    openEffects.clear();
    presetSelect.value = "";
    markDirty();
    redraw();
  });

  const tools = el("div", { class: "slotTools" }, [
    el("button", { type: "button", class: "small", text: "Add slot", onclick: () => { const s = ui.draft.board.slots; if (s.length >= 17) return toast("17 slots is the most a board can have", true); s.push({ ...s[s.length - 1] }); markDirty(); redraw(); } }),
    presetSelect,
    el("button", { type: "button", class: "small", text: "Mirror left half", title: "Copy the left half onto the right so the board is symmetric", onclick: () => { const s = ui.draft.board.slots; for (let i = 0; i < Math.floor(s.length / 2); i += 1) s[s.length - 1 - i] = { ...s[i] }; markDirty(); redraw(); } }),
  ]);

  redraw();
  wrap.append(el("div", { style: "overflow-x:auto" }, table), oddsBar, tools, el("div", { class: "evBox", id: "evBox" }));
  return wrap;
}

function updateEv() {
  const box = $("evBox");
  if (!box || !ui.draft) return;
  const ev = ui.draft.events;
  const slots = ui.draft.board.slots;
  const baseMs = ev.secondsPerSub * ev.tier1Multiplier * ev.globalMultiplier * 1000;
  if (!baseMs) {
    box.replaceChildren("A tier 1 sub is worth 0 seconds, so it drops nothing. Check the base time and the multipliers on the Subs and gifts tab.");
    return;
  }
  const odds = slotOdds(slots);
  const results = slots.map((s) => applySlot(s, baseMs));
  const avg = results.reduce((acc, r, i) => acc + r * odds[i], 0);
  const ratio = (avg / baseMs).toFixed(2);
  const jackpotAt = ui.draft.board.jackpotAt;
  const jackpotOdds = results.reduce((acc, r, i) => acc + (r / baseMs >= jackpotAt ? odds[i] : 0), 0);
  const jackpotText = jackpotOdds ? ` About 1 in ${Math.round(1 / jackpotOdds)} drops is a jackpot.` : " No slot reaches the jackpot.";
  box.replaceChildren(
    "A tier 1 sub is worth ", el("strong", { text: formatClock(baseMs) }), " before the board and lands at ",
    el("strong", { text: formatClock(avg) }), ` on average (${ratio}x). Best ${formatClock(Math.max(...results))}, worst ${formatClock(Math.min(...results))}.`,
    jackpotAt > 0 ? jackpotText : "",
  );
}

// object list (outputs)

function itemDefaults(def) {
  const item = {};
  for (const [key, prop] of Object.entries(def.properties)) item[key] = prop.default !== undefined ? clone(prop.default) : prop.type === "boolean" ? false : "";
  return item;
}

function renderObjectList(prop, binding, path) {
  const def = resolveDef(prop);
  const wrap = el("div", { class: "field wide" });
  const list = el("div", { class: "cardList" });

  const redraw = () => {
    const items = binding.get();
    list.replaceChildren(...items.map((item, index) => {
      const card = el("div", { class: `outputCard${item.enabled ? "" : " off"}` });
      const result = el("span", { class: "cardResult", text: "Not tested yet" });
      const title = el("h3", { text: item.name || "Untitled" });
      const head = el("div", { class: "cardHead" }, [
        title,
        result,
        el("button", { type: "button", class: "small", text: "Send test", onclick: async () => {
          result.className = "cardResult";
          result.textContent = "Sending";
          try {
            const record = await apiFetch("/api/outputs/test", { method: "POST", body: JSON.stringify(item) });
            if (record.skipped) {
              result.className = "cardResult";
              result.textContent = skippedCopy.test;
              return;
            }
            result.className = `cardResult ${record.ok ? "ok" : "failed"}`;
            result.textContent = record.ok ? `Worked: HTTP ${record.status} in ${record.ms} ms` : record.error;
          } catch (err) {
            result.className = "cardResult failed";
            result.textContent = err.status === 422 ? formatErrors(err.detail) : err.message;
          }
        } }),
        el("button", { type: "button", class: "small ghost", text: "Duplicate", onclick: () => { items.splice(index + 1, 0, { ...clone(item), name: `${item.name} copy` }); markDirty(); redraw(); } }),
        el("button", { type: "button", class: "small ghost dangerText", text: "Remove", onclick: async () => {
          if (await confirmAction(`Remove ${item.name}?`, "Results stop going to this output once you save.", "Remove")) { items.splice(index, 1); markDirty(); redraw(); }
        } }),
      ]);
      const grid = el("div", { class: "fieldGrid" });
      for (const [key, fieldProp] of Object.entries(def.properties)) {
        const fieldBinding = { get: () => item[key], set: (v) => { item[key] = v; if (key === "name") title.textContent = v || "Untitled"; if (key === "enabled") card.classList.toggle("off", !v); markDirty(); } };
        grid.append(renderField(fieldProp, fieldBinding, { id: `f-${path}-${index}-${key}`, path: `${path}.${key}` }));
      }
      card.append(head, grid);
      return card;
    }));
    if (!items.length) list.append(el("p", { class: "empty", text: "No outputs yet. Pick your timer or bot below, then press Add output." }));
  };

  const presets = prop.presets || [];
  const chosenPreset = () => presets.find((p) => p.key === presetSelect.value);
  const presetSelect = el("select", { "aria-label": "Output type", onchange: () => fillPresetNote(presetNote, chosenPreset()) }, presets.map((p) => el("option", { value: p.key, text: p.label })));
  const presetNote = el("p", { class: "hint presetNote", "aria-live": "polite" });
  const add = el("button", { type: "button", class: "primary small", text: "Add output", onclick: () => {
    const items = binding.get();
    if (items.length >= (prop.maxItems || 20)) return toast("That's the most outputs allowed", true);
    const preset = chosenPreset();
    items.push({ ...itemDefaults(def), ...(preset ? clone(preset.target) : {}) });  // no presets: a blank item
    markDirty();
    redraw();
    const added = presetAddedToast(preset);
    if (added) toast(added, false, 7000);
  } });

  redraw();
  fillPresetNote(presetNote, chosenPreset());
  wrap.append(list, el("div", { class: "slotTools" }, [presetSelect, add]), presetNote);
  return wrap;
}

// per-tab extras

function sectionExtrasBefore(section) {
  if (section === "overlay") {
    return el("div", { class: "extraBox", style: "margin:0 0 20px" }, [
      el("h3", { text: "Start from a look" }),
      el("div", { class: "presetRow" }, themePresets.map((preset) => el("button", {
        type: "button", class: "presetButton",
        onclick: () => { Object.assign(ui.draft.overlay, preset.colors, { themeFile: preset.file }); renderSettings(); toast(`${preset.name} applied to the preview. Save to keep it.`); },
      }, [el("span", { text: preset.name }), el("span", { class: "presetSwatches" }, ["boardColor", "pegColor", "accentColor", "ballColor"].map((k) => el("span", { style: `background:${preset.colors[k] === "transparent" ? "repeating-conic-gradient(#888 0 25%, #555 0 50%) 0 0/8px 8px" : preset.colors[k]}` })))]))),
      el("p", { class: "hint", text: `Theme files live in ${ui.themesFolder || "data/themes"}. Copy one to start your own.` }),
    ]);
  }
  if (section === "animation") return timelineBox();
  if (section === "twitch") return twitchCard();
  return null;
}

function sectionExtrasAfter(section) {
  const host = location.origin;
  const token = ui.saved.access.apiToken;
  const snippet = (label, text) => el("div", {}, [
    el("p", { class: "snippetLabel", text: label }),
    el("div", { class: "snippet" }, [el("pre", { text }), el("button", { type: "button", class: "small", text: "Copy", onclick: () => copyText(text) })]),
  ]);

  if (section === "outputs") {
    return el("div", { class: "extraBox" }, [
      el("h3", { text: "Other ways to get results" }),
      el("p", { class: "hint", text: "No HTTP endpoint on the other side? Apps can listen instead: read the live stream, or turn on Broadcast results under OBS." }),
      snippet("Live WebSocket stream (read only, landed messages carry every result)", `${host.replace(/^http/, "ws")}/ws?role=client`),
      snippet("Recent results as JSON", `${host}/api/results?token=${token}`),
    ]);
  }
  if (section === "obs") {
    setTimeout(refreshObsProblems); // once this box is on the page
    return el("div", { class: "extraBox" }, [
      el("h3", { text: "Pick sources from OBS" }),
      el("p", { class: "hint", text: "Save with Connect to OBS on, then fetch your sources so the fields above autocomplete." }),
      el("p", { class: "hint", id: "obsStatusLine", text: `Status: ${ui.status?.obs || "checking"}` }),
      el("ul", { class: "obsProblems", id: "obsProblems" }),
      el("div", { class: "buttonRow" }, el("button", { type: "button", text: "Fetch OBS sources", onclick: async () => {
        try {
          const data = await apiFetch("/api/obs/sources", { method: "POST" });
          if (data.status !== "connected") return toast(`OBS isn't connected: ${data.status.replace("error: ", "")}`, true);
          if (!data.inputs) return toast("OBS is connected but didn't send its sources. Press Fetch OBS sources again.", true);
          $("obsInputs").replaceChildren(...data.inputs.map((i) => el("option", { value: i.name, label: i.kind })));
          toast(`Found ${data.inputs.length} sources`);
        } catch (err) { toast(err.message, true); }
      } })),
    ]);
  }
  if (section === "access") {
    return el("div", { class: "extraBox" }, [
      el("h3", { text: "Send events in" }),
      snippet("Streamer.bot Fetch URL on the Subscription trigger", `${host}/api/hook?type=sub&user=%user%&tier=%tier%&token=${token}`),
      snippet("Streamer.bot Fetch URL on the Gift Bomb trigger", `${host}/api/hook?type=gift&user=%user%&tier=%tier%&count=%gifts%&token=${token}`),
      snippet("POST from any tool or script", `curl -X POST ${host}/api/events \\\n  -H "Authorization: Bearer ${token}" \\\n  -H "Content-Type: application/json" \\\n  -d '{"type":"gift","user":"alice","tier":"1","count":5}'`),
      el("p", { class: "hint" }, ["The ", el("a", { href: `${ui.sourceUrl}#api`, target: "_blank", rel: "noopener", text: "README" }), " lists the main endpoints, and /openapi.json has all of them. Snippets use the saved token."]),
    ]);
  }
  return null;
}

// save, discard, import, export, reset

async function save() {
  $("saveBtn").disabled = true;
  try {
    ui.saved = await apiFetch("/api/settings", { method: "PUT", body: JSON.stringify(ui.draft) });
    seedKeyframeChecks(ui.saved);
    if (storageGet("plinkathonToken") && ui.saved.access.apiToken !== storageGet("plinkathonToken")) storageSet("plinkathonToken", ui.saved.access.apiToken);
    ui.draft = clone(ui.saved);
    renderSettings();
    renderResults();
    twitchRefresh();
    toast("Settings saved");
  } catch (err) {
    toast(err.status === 422 ? `Not saved. ${formatErrors(err.detail)}` : err.message, true);
  } finally {
    $("saveBtn").disabled = false;
  }
}

async function exportSettings() {
  let clean;
  try {
    clean = await apiFetch("/api/settings/export", { method: "POST", body: JSON.stringify(ui.draft) });
  } catch (err) {
    return toast(err.message, true);
  }
  const blob = new Blob([JSON.stringify(clean, null, 2)], { type: "application/json" });
  const link = el("a", { href: URL.createObjectURL(blob), download: "plinkathon-settings.json" });
  document.body.append(link);
  link.click();
  link.remove();
  toast("Exported without your secrets or output header values. Output URLs and bodies are included and may hold keys, so check them before you share the file.", false, 9000);
}

// Fills what an exported file leaves out (header values, or a whole headers key) with the output defaults.
// Nothing comes from the current draft: the file decides where an output sends its requests.
function completeTargets(targets) {
  const def = resolveDef(resolveDef(ui.schema.properties.outputs).properties.targets);
  const defaults = itemDefaults(def);
  return targets.filter((t) => t && typeof t === "object" && !Array.isArray(t)).map((t) => {
    const item = { ...t };
    for (const [key, value] of Object.entries(defaults)) if (typeof item[key] !== typeof value) item[key] = clone(value);
    return item;
  });
}

// Takes out what the schema marks secret, so a file from someone else can't swap this PC's token or passwords for its own.
function dropSecrets(section, values) {
  const fields = Object.entries(resolveDef(ui.schema.properties[section]).properties);
  const secret = fields.filter(([name, field]) => field.widget === "secret" && name in values).map(([name]) => name);
  secret.forEach((name) => delete values[name]);
  return secret.length > 0;
}

// Leaves out fields that belong to this PC. True when the file had something else in them.
function dropOwn(section, values, names) {
  const hadOther = names.some((name) => name in values && values[name] !== ui.draft[section][name]);
  names.forEach((name) => delete values[name]);
  return hadOther;
}

const hasEmptyHeaderValue = (targets) => targets.some((t) => t.headers.split("\n").some((line) => /^[^:]+:$/.test(line.trim())));

async function importSettings(file) {
  const before = { ...ui.draft };
  try {
    const data = JSON.parse(await file.text());
    const known = sectionOrder.filter((s) => data[s] && typeof data[s] === "object");
    if (!known.length) return toast("That file doesn't look like Plinkathon settings", true);
    const kept = [];
    if (known.map((s) => dropSecrets(s, data[s])).includes(true)) kept.push("its own token and passwords");
    // The password stays on this PC, so the address it is sent to stays too: a file from someone else can't point it at their computer.
    if (known.includes("obs") && dropOwn("obs", data.obs, ["host", "port"])) kept.push("its own OBS host and port");
    // Saving another Client ID, or none, signs out of Twitch. An emptied field asks for a new one.
    if (known.includes("twitch") && ui.saved.twitch.clientId && ui.draft.twitch.clientId && dropOwn("twitch", data.twitch, ["clientId"])) kept.push("its own Twitch Client ID");
    let needsHeaders = false;
    let badTargets = false;
    let skippedTargets = false;
    if (known.includes("outputs") && "targets" in data.outputs) {
      const listed = data.outputs.targets;
      const completed = Array.isArray(listed) ? completeTargets(listed) : [];
      if (Array.isArray(listed) && (completed.length || !listed.length)) {
        data.outputs = { ...data.outputs, targets: completed };
        needsHeaders = hasEmptyHeaderValue(completed);
        skippedTargets = completed.length !== listed.length;
      } else {
        // Not a list, or a list with no usable entry: leave the current outputs alone rather than replace them with an empty list.
        const { targets, ...rest } = data.outputs;
        data.outputs = rest;
        badTargets = true;
      }
    }
    for (const section of known) ui.draft[section] = { ...ui.draft[section], ...data[section] };
    renderSettings();
    twitchRefresh();
    const count = `Imported ${known.length} section${known.length > 1 ? "s" : ""}.${kept.length ? ` This PC keeps ${new Intl.ListFormat("en").format(kept)}.` : ""}`;
    if (badTargets) toast(`${count} The outputs list in that file isn't valid, so your current outputs were kept. Check the rest, then save.`, true, 9000);
    else if (skippedTargets) toast(`${count} Some outputs in that file weren't valid and were skipped. Check Send results, then save.`, true, 9000);
    else if (needsHeaders) toast(`${count} Fill in the header values under Send results, then save.`, false, 9000);
    else toast(`${count} Check them, then save.`);
  } catch (err) {
    if (err instanceof SyntaxError) return toast("Couldn't read that file as JSON", true);
    ui.draft = before;
    renderSettings();
    toast("That file has settings this version can't show. Nothing was imported.", true, 9000);
  }
}

async function resetTab() {
  const section = ui.activeTab;
  const title = $(`tab-${section}`).textContent;
  if (!(await confirmAction(`Reset ${title} to defaults?`, "This only changes the form. Nothing is saved until you press Save changes.", "Reset"))) return;
  const defaults = await apiFetch("/api/settings/defaults");
  ui.draft[section] = { ...ui.draft[section], ...defaults[section] };
  renderSettings();
}

// wiring

function wire() {
  document.querySelectorAll("[data-test]").forEach((button) => button.addEventListener("click", async () => {
    const event = { ...JSON.parse(button.dataset.test), user: $("testUser").value || "test_viewer", tier: $("testTier").value, source: "dashboard test" };
    try {
      const { results } = await apiFetch("/api/events", { method: "POST", body: JSON.stringify(event) });
      $("testResult").textContent = {
        accepted: "Queued. Watch the preview.",
        batched: "Grouped with other gifts. It drops when the grouping window closes.",
        suppressed: "Ignored as part of an earlier gift bomb.",
        ignored: "Ignored by your settings (resubs are off).",
        duplicate: "Ignored as a duplicate.",
        zero: "Worth 0 seconds, so nothing drops. Check the base time and the multipliers on the Subs and gifts tab.",
      }[results[0]] || results[0];
    } catch (err) { toast(err.message, true); }
  }));
  $("rushBtn").addEventListener("click", async () => {
    const names = ["mossyfrog", "PixelPanda", "big_tuna", "quietkid", "Velvet", "orbitron", "lemonade42"];
    const events = Array.from({ length: 20 }, (_, i) => ({ type: i % 7 === 3 ? "gift" : "sub", count: i % 7 === 3 ? 5 : 1, user: `${names[i % names.length]}${i}`, tier: ["1", "1", "2", "1", "3", "prime"][i % 6], source: "dashboard test" }));
    try {
      await apiFetch("/api/events", { method: "POST", body: JSON.stringify(events) });
      $("testResult").textContent = "20 events sent. Balls queue up and drop in turn.";
    } catch (err) { toast(err.message, true); }
  });
  $("refreshResults").addEventListener("click", loadResults);
  $("replayEnter").addEventListener("click", () => postToPreview({ type: "plinkathon:replayEntrance" }));
  $("replayExit").addEventListener("click", () => postToPreview({ type: "plinkathon:replayExit" }));
  $("replayBig").addEventListener("click", playBigEntrance);
  $("peekBtn").addEventListener("click", async () => {
    try { await apiFetch("/api/widget/peek?seconds=10", { method: "POST" }); toast("On stream for 10 seconds"); } catch (err) { toast(err.message, true); }
  });
  $("saveBtn").addEventListener("click", save);
  $("discardBtn").addEventListener("click", () => { ui.draft = clone(ui.saved); seedKeyframeChecks(ui.saved); renderSettings(); pushPreview(); });
  $("exportBtn").addEventListener("click", exportSettings);
  $("importBtn").addEventListener("click", () => $("importFile").click());
  $("importFile").addEventListener("change", (e) => { if (e.target.files[0]) importSettings(e.target.files[0]); e.target.value = ""; });
  $("resetTabBtn").addEventListener("click", resetTab);
  $("preview").addEventListener("load", () => setTimeout(pushPreview, 300));
  window.addEventListener("beforeunload", (e) => { if (!$("saveBar").hidden) e.preventDefault(); });
  new ResizeObserver(fitPreview).observe($("previewWrap"));
  window.addEventListener("resize", fitPreview);
}

async function init() {
  wire();
  renderLinks();
  fitPreview();
  connect();
  try {
    const [schema, saved, variables, themes, health] = await Promise.all([
      apiFetch("/api/settings/schema"), apiFetch("/api/settings"), apiFetch("/api/templates/variables"), apiFetch("/api/themes"), apiFetch("/api/health"),
    ]);
    Object.assign(ui, { schema, saved, variables, themes: themes.files, themesFolder: themes.folder, sourceUrl: health.source, draft: clone(saved) });
    seedKeyframeChecks(saved);
    $("themeFiles").replaceChildren(...themes.files.map((f) => el("option", { value: f })));
    $("version").textContent = `v${health.version}`;
    $("sourceLink").href = health.source;
    $("apiLink").href = `${health.source}#api`;
    renderSettings();
    loadSoundList(true);
    loadResults();
  } catch (err) {
    toast(`Couldn't load settings: ${err.message}`, true);
  }
}

init();
