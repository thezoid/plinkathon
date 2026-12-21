// SPDX-License-Identifier: AGPL-3.0-or-later
// The Twitch tab's connection card and the top bar pill (06-UI-SPEC). A classic script loaded after
// twitchcopy.js and before dashboard.js. It calls el, $, apiFetch, toast, copyText, formatClock,
// confirmAction and ui from dashboard.js at call time, so it shares that global scope and must not
// reuse its top-level names: everything here starts with twitch. Every node is built with el() from
// text or attributes, never as markup. The user code and the approval link live only in
// ui.twitch.login (page memory): never in the URL, the title, browser storage or a data attribute.

const twitchStatusRoute = "/api/sources/twitch";
const twitchDots = { connected: "ok", needsLogin: "problem", error: "problem", checkFailed: "problem" };
const twitchButtonKinds = { checkFailed: "check", waiting: "cancel", connecting: "cancel", connected: "disconnect", error: "disconnect" };

function twitchState() {
  if (!ui.twitch) {
    ui.twitch = { view: null, login: null, busy: "", expired: false, declined: false, dismissedGap: null, lastActionAt: 0, timer: null, poll: null, checking: false, checkFailed: false, lastWord: undefined, refocus: "", sig: "" };
  }
  return ui.twitch;
}

// Which of the eleven states the card is in. view is the last status answer (null before the first), local is ui.twitch.
function twitchStateKey(view, local) {
  if (!view) return local.checkFailed ? "checkFailed" : "checking";
  if (!view.configured) return "notSetUp";
  const word = view.status;
  if (word === "connected" || word === "needsLogin" || word === "error") return word;
  if (local.expired) return "expired";
  if (word === "connecting") return local.login ? "waiting" : "connecting";
  return local.declined ? "declined" : "off";
}

const twitchClientIdUnsaved = () => Boolean(ui.draft && ui.saved && ui.draft.twitch.clientId !== ui.saved.twitch.clientId);

// What decides whether the card needs drawing again. A poll that changes nothing must not redraw (it would drop a text selection).
function twitchSignature(key, local) {
  const gap = twitchGapShown(local.view?.gap, local);
  return [key, local.busy, twitchClientIdUnsaved(), local.login ? local.login.expiresAt : 0, gap ? `${gap.start}|${gap.end}` : "", typeof ui.sourceUrl].join("#");
}

// The guide link is drawn only for an https source (the phase 5 docs link rule); otherwise the plain words.
function twitchGuideLink() {
  const base = typeof ui.sourceUrl === "string" ? ui.sourceUrl.replace(/\/+$/, "") : "";
  const words = twitchCopy.body.notSetUp[1];
  if (!base.startsWith("https://")) return words;
  return el("a", { href: `${base}/blob/main/docs/guide/twitch.md`, target: "_blank", rel: "noopener", text: words });
}

function twitchBody(key) {
  if (key === "checking") return null;
  if (key === "notSetUp") {
    const [before, , after] = twitchCopy.body.notSetUp;
    return el("p", { id: "twitchBody" }, [before, twitchGuideLink(), after]);
  }
  return el("p", { id: "twitchBody", text: twitchCopy.body[key] });
}

function twitchButtons(key, local) {
  const kind = twitchButtonKinds[key];
  const copy = twitchCopy.button;
  if (kind === "check") return [el("button", { type: "button", id: "twitchCheckBtn", text: copy.checkAgain, onclick: twitchCheckAgain })];
  if (kind === "cancel") return [el("button", { type: "button", id: "twitchCancelBtn", text: copy.cancel, disabled: Boolean(local.busy), onclick: twitchCancel })];
  if (kind === "disconnect") return [el("button", { type: "button", class: "ghost", id: "twitchDisconnectBtn", text: copy.disconnect, disabled: Boolean(local.busy), onclick: twitchDisconnect })];
  const blocked = key === "checking" || key === "notSetUp" || Boolean(local.busy) || twitchClientIdUnsaved();
  return [el("button", {
    type: "button", class: "primary", id: "twitchConnectBtn", disabled: blocked, onclick: twitchConnect,
    "aria-describedby": key === "notSetUp" ? "twitchBody" : undefined,
    text: local.busy === "connect" ? copy.starting : copy.connect,
  })];
}

function twitchCodeBox(login) {
  const copy = twitchCopy.code;
  const hasHttps = login.verificationUri.startsWith("https://");
  return el("div", { class: "twitchCode", id: "twitchCodeBox", tabindex: "-1", "aria-label": copy.label }, [
    el("p", { class: "hint", text: copy.yourCode }),
    el("p", { class: "twitchCodeValue", text: login.userCode }),
    el("button", { type: "button", class: "small", id: "twitchCopyBtn", text: twitchCopy.button.copy, onclick: () => copyText(login.userCode) }),
    hasHttps ? el("a", { href: login.verificationUri, target: "_blank", rel: "noopener", text: copy.openLink }) : null,
    el("p", { class: "hint" }, el("code", { text: login.verificationUri })),
    el("p", { class: "hint", text: copy.ifAsked }),
    el("p", { class: "hint", id: "twitchExpiry", role: "timer", text: copy.expires(formatClock(login.expiresAt - Date.now())) }),
  ]);
}

// The gap object from the status answer, or null when there is none or the user hid this one (page load only).
function twitchGapShown(gap, local) {
  if (!gap || typeof gap.start !== "string" || typeof gap.end !== "string") return null;
  return gap.end === local.dismissedGap ? null : gap;
}

const twitchClockTime = (iso) => new Date(iso).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });

function twitchGapNote(gap, local) {
  const shown = twitchGapShown(gap, local);
  if (!shown || Number.isNaN(new Date(shown.start).getTime()) || Number.isNaN(new Date(shown.end).getTime())) return null;
  return el("div", { class: "twitchGap" }, [
    el("div", { class: "twitchGapLine" }, [
      el("span", { class: "statusDot", "aria-hidden": "true" }),
      el("p", { class: "hint", text: twitchCopy.gapNote(twitchClockTime(shown.start), twitchClockTime(shown.end)) }),
    ]),
    el("button", { type: "button", class: "small ghost", id: "twitchHideGapBtn", text: twitchCopy.button.hideGap, onclick: () => { local.dismissedGap = shown.end; updateTwitchCard(); } }),
  ]);
}

const twitchNotes = () => el("div", { class: "twitchNotes" }, twitchCopy.notes.map((text) => el("p", { class: "hint", text })));

function twitchCard() {
  const local = twitchState();
  if (!local.view && !local.checkFailed) twitchRefresh();
  const key = twitchStateKey(local.view, local);
  local.sig = twitchSignature(key, local);
  const hasConnect = twitchButtonKinds[key] === undefined;
  return el("div", { class: "extraBox twitchCard", id: "twitchCard" }, [
    el("h3", { id: "twitchHeading", tabindex: "-1", text: twitchCopy.heading }),
    el("div", { class: "twitchStatus", role: "status" }, [el("span", { class: `statusDot ${twitchDots[key] || ""}`, "aria-hidden": "true" }), el("span", { text: twitchCopy.status[key] })]),
    twitchBody(key),
    el("div", { class: "buttonRow" }, twitchButtons(key, local)),
    hasConnect && twitchClientIdUnsaved() ? el("p", { class: "hint", text: twitchCopy.unsavedHint }) : null,
    key === "waiting" ? twitchCodeBox(local.login) : null,
    twitchGapNote(local.view?.gap, local),
    twitchNotes(),
  ]);
}

// Draws the card again when something it shows changed. The status line node is kept so a screen reader
// announces the new words, and focus is put back (or sent to the heading when its element is gone).
function updateTwitchCard() {
  const old = $("twitchCard");
  if (!old) return;
  const local = twitchState();
  if (twitchSignature(twitchStateKey(local.view, local), local) === local.sig) return;
  const focusId = old.contains(document.activeElement) ? document.activeElement.id || "twitchHeading" : "";
  const fresh = twitchCard();
  const live = old.querySelector(".twitchStatus");
  const next = fresh.querySelector(".twitchStatus");
  live.replaceChildren(...next.childNodes);
  next.replaceWith(live);
  old.replaceWith(fresh);
  if (focusId) ($(focusId) || $("twitchHeading")).focus();
}

// Pill in the top bar. Follows the public status word only; a missing or unknown word reads as off.
function twitchSetPill(word) {
  const pill = $("twitchPill");
  if (!pill) return;
  pill.classList.toggle("good", word === "connected");
  pill.classList.toggle("bad", word === "needsLogin" || word === "error");
  pill.querySelector(".pillText").textContent = Object.hasOwn(twitchPillTexts, word) ? twitchPillTexts[word] : twitchPillTexts.off;
  pill.title = word || "off";
}

function twitchStatusChanged(word) {
  const local = twitchState();
  if (word === local.lastWord) return;
  local.lastWord = word;
  twitchRefresh();
}

function twitchEndLogin(local) {
  local.login = null;
  clearInterval(local.timer);
  local.timer = null;
}

function twitchSyncPoll(word) {
  const local = twitchState();
  if (word === "connecting" && !local.poll) local.poll = setInterval(twitchRefresh, 2000);
  if (word !== "connecting" && local.poll) { clearInterval(local.poll); local.poll = null; }
}

// Takes a status answer into the card's memory. A code on screen that no longer matches status connecting is over:
// back to off is a login that was declined or stopped, anything else just ends it.
function twitchApply(answer) {
  const local = twitchState();
  const before = local.view?.status;
  local.view = answer;
  if (answer.status !== "connecting" && local.login) {
    local.declined = answer.status === "off" && before === "connecting";
    twitchEndLogin(local);
  }
  if (answer.status === "connected") { local.declined = false; local.expired = false; }
  twitchSyncPoll(answer.status);
}

async function twitchRefresh() {
  const local = twitchState();
  if (!local.view && local.checking) return;
  const startedAt = performance.now();
  if (!local.view) local.checking = true;
  try {
    const answer = await apiFetch(`${twitchStatusRoute}/status`);
    if (startedAt < local.lastActionAt || typeof answer?.status !== "string") return;  // late: the user acted since it left
    twitchApply(answer);
    updateTwitchCard();
  } catch {
    if (!local.view) {  // with an answer on screen the next poll or socket change tries again
      local.checkFailed = true;
      updateTwitchCard();
    }
  } finally {
    local.checking = false;
  }
}

// Drawing the card without an answer sends the request, so clearing the flag is all it takes.
function twitchCheckAgain() {
  twitchState().checkFailed = false;
  updateTwitchCard();
}

// busy is "" or the action in flight (connect, signOut). The button that was focused keeps focus when the request ends.
function twitchSetBusy(local, busy) {
  if (busy) local.refocus = $("twitchCard")?.contains(document.activeElement) ? document.activeElement.id : "";
  local.busy = busy;
  updateTwitchCard();
  if (!busy && document.activeElement === document.body && local.refocus) $(local.refocus)?.focus();
}

function twitchStartLogin(local, answer) {
  const isWhole = typeof answer?.userCode === "string" && typeof answer.verificationUri === "string" && typeof answer.expiresIn === "number" && answer.expiresIn > 0;
  if (!isWhole) throw new Error("The connect answer was incomplete");
  clearInterval(local.timer);
  local.login = { userCode: answer.userCode, verificationUri: answer.verificationUri, expiresAt: Date.now() + answer.expiresIn * 1000 };
  local.expired = false;
  local.declined = false;
  local.view = { ...local.view, status: "connecting" };  // the server is waiting for approval from here on
  local.timer = setInterval(twitchTick, 1000);
  twitchSyncPoll("connecting");
}

// Once a second: count down, and at 0 take the box away and say the code expired.
function twitchTick() {
  const local = twitchState();
  if (!local.login) return twitchEndLogin(local);
  const left = local.login.expiresAt - Date.now();
  if (left > 0) {
    const line = $("twitchExpiry");
    if (line) line.textContent = twitchCopy.code.expires(formatClock(left));
    return;
  }
  twitchEndLogin(local);
  local.expired = true;
  updateTwitchCard();
}

function twitchConnectToast(err) {
  const code = err?.detail?.code;
  const known = twitchCopy.toast.connect;
  return typeof code === "string" && Object.hasOwn(known, code) ? known[code] : twitchCopy.toast.otherConnect;
}

async function twitchConnect() {
  const local = twitchState();
  if (local.busy) return;
  local.lastActionAt = performance.now();
  twitchSetBusy(local, "connect");
  try {
    twitchStartLogin(local, await apiFetch(`${twitchStatusRoute}/connect`, { method: "POST" }));
  } catch (err) {
    toast(twitchConnectToast(err), true);
  }
  local.lastActionAt = performance.now();
  twitchSetBusy(local, "");
  $("twitchCodeBox")?.focus();
}

// Cancel login and Disconnect are the same request. announce is false for a cancel, which has nothing saved to delete.
async function twitchSignOut(local, failToast, announce) {
  local.lastActionAt = performance.now();
  twitchSetBusy(local, "signOut");
  try {
    const answer = await apiFetch(`${twitchStatusRoute}/disconnect`, { method: "POST" });
    local.lastActionAt = performance.now();
    local.expired = false;
    local.declined = false;
    twitchEndLogin(local);
    twitchApply(typeof answer?.status === "string" ? answer : { ...local.view, status: "off" });
    if (announce) toast(twitchCopy.toast.disconnected);
  } catch {
    toast(failToast, true);
  }
  twitchSetBusy(local, "");
}

const twitchCancel = () => (twitchState().busy ? undefined : twitchSignOut(twitchState(), twitchCopy.toast.cancelFailed, false));

async function twitchConfirmDisconnect() {
  const dialog = $("confirmDialog");
  const copy = twitchCopy.dialog;
  dialog.classList.add("twitchDialog");  // bigger buttons for this dialog only
  try {
    return await confirmAction(copy.title, copy.text, copy.confirm, copy.keep);
  } finally {
    dialog.classList.remove("twitchDialog");
  }
}

// Connected asks first (a slip stops intake mid-stream). In the Can't reach state nothing flows, so it acts at once.
async function twitchDisconnect() {
  const local = twitchState();
  if (local.busy) return;
  const isLive = twitchStateKey(local.view, local) === "connected";
  if (isLive && !(await twitchConfirmDisconnect())) return;
  await twitchSignOut(local, twitchCopy.toast.disconnectFailed, true);
}
