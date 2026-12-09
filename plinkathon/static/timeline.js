// SPDX-License-Identifier: AGPL-3.0-or-later
// The "What happens when a sub comes in" box on the Animations tab: a bar for a normal event, a second
// bar for a big moment when big moments are on, and the buttons that play them in the preview. A
// classic script loaded after keyframefield.js and before dashboard.js. It calls el, postToPreview
// and ui from dashboard.js at call time, so it shares that global scope and must not reuse its
// top-level names.

const timelineColors = { entrance: "#3DDC97", pause: "#9B8AC4", fall: "#5BC0EB", stay: "#F2C14E", exit: "#FF5D8F" };

function playBigEntrance() {
  postToPreview({ type: "plinkathon:replayEntrance", sequence: "big" });
}

// The segments of one row as [name, ms, color], longer than 0 ms only. name is "normal" or "big".
function timelineSegments(animation, board, name, incomingText = ui.draft.text.incomingText) {
  const isBig = name === "big";
  const enterMs = isBig ? animation.bigEnterDurationMs : animation.enterDurationMs;
  const pauseMs = isBig ? animation.bigBeatMs : animation.beatMs;
  const pauseName = isBig ? (incomingText ? "Pause and banner" : "Longer pause") : "Pause";
  return [
    [isBig ? "Big entrance" : "Entrance", animation.autoHide ? enterMs + animation.staggerMs : 0, timelineColors.entrance],
    [pauseName, animation.autoHide ? pauseMs : 0, timelineColors.pause],
    ["Ball falls", board.dropDurationMs, timelineColors.fall],
    ["Stays", animation.autoHide ? animation.holdAfterMs : 0, timelineColors.stay],
    ["Exit", animation.autoHide ? animation.exitDurationMs + animation.staggerMs : 0, timelineColors.exit],
  ].filter(([, ms]) => ms > 0);
}

// One row: an optional label, the bar (hidden from screen readers, the legend says the same) and the legend.
function timelineRow({ label, segments, notes, isFirst }) {
  const bar = el("div", { class: "timeline", "aria-hidden": "true", id: isFirst ? "timeline" : undefined }, segments.map(([name, ms, color]) => el("span", { style: `flex:${ms};background:${color}`, title: name, text: name })));
  const legend = el("div", { class: "timelineLegend", id: isFirst ? "timelineLegend" : undefined }, [...segments.map(([name, ms]) => el("span", { text: `${name} ${(ms / 1000).toFixed(2)} s` })), ...notes.map((text) => el("span", { text }))]);
  return el("div", { class: "timelineRow" }, [label ? el("span", { class: "timelineRowLabel", text: label }) : null, bar, legend]);
}

// Hide the label of any segment too short to hold its text, so a clipped word never reads as a defect.
// The legend under the bar repeats every name, so nothing is lost.
function fitTimelineLabels(host) {
  const spans = [...host.querySelectorAll(".timeline span")];
  spans.forEach((span) => span.classList.remove("tight"));
  spans.forEach((span) => span.classList.toggle("tight", span.scrollWidth > span.clientWidth));
}

let timelineWatched = null;
let timelineObserver = null;

function watchTimelineWidth(host) {
  if (timelineWatched === host || typeof ResizeObserver === "undefined") return;
  timelineObserver?.disconnect();
  timelineObserver = new ResizeObserver(() => fitTimelineLabels(host));
  timelineObserver.observe(host);
  timelineWatched = host;
}

function timelineAlreadyShown(animation, incomingText) {
  const withBanner = incomingText ? " with the banner" : "";
  return `Already on screen: the big ball waits ${(animation.bigBeatMs / 1000).toFixed(2)} s${withBanner}, and balls behind it wait too.`;
}

function updateTimeline() {
  const host = $("timelineRows");
  if (!host || !ui.draft) return;
  const { animation, board, text } = ui.draft;
  const alwaysOn = animation.autoHide ? [] : ["Always on screen, so there is no entrance or exit."];
  const hasBig = animation.bigEventAt > 0;
  const rows = [timelineRow({ label: hasBig ? "Normal event" : "", segments: timelineSegments(animation, board, "normal", text.incomingText), notes: alwaysOn, isFirst: true })];
  if (hasBig) {
    rows.push(timelineRow({ label: `Big moment (${animation.bigEventAt} or more subs)`, segments: timelineSegments(animation, board, "big", text.incomingText), notes: [timelineAlreadyShown(animation, text.incomingText)], isFirst: false }));
  }
  host.replaceChildren(...rows);
  fitTimelineLabels(host);
  watchTimelineWidth(host);
}

function timelineBox() {
  return el("div", { class: "extraBox", style: "margin:0 0 20px" }, [
    el("h3", { text: "What happens when a sub comes in" }),
    el("div", { id: "timelineRows" }),
    el("div", { class: "buttonRow" }, [
      el("button", { type: "button", class: "small", text: "Play entrance", onclick: () => postToPreview({ type: "plinkathon:replayEntrance" }) }),
      el("button", { type: "button", class: "small", text: "Play exit", onclick: () => postToPreview({ type: "plinkathon:replayExit" }) }),
      el("button", { type: "button", class: "small", text: "Play big entrance", onclick: playBigEntrance }),
    ]),
  ]);
}
