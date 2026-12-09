// SPDX-License-Identifier: AGPL-3.0-or-later
// What "Resend failed" would send and the warning shown before it, plus how a skipped delivery reads.
// A classic script loaded after presets.js and before dashboard.js. It shares dashboard.js's global
// scope, so it must not reuse that file's top-level names (such as resend). Every value is built as
// text, never as HTML.

// A delivery that was tried and did not work. A skipped record is ok, so it is never failed.
function isFailedRecord(record) {
  return Boolean(record) && !record.ok && !record.skipped;
}

// Mirrors Engine.resend with no target name: every saved target (on or off) whose record failed.
// "caution" is those where Safe to resend is off and the failed try may have reached the timer (a timeout waiting
// for an answer, a dropped connection, a 5xx), so a resend could add the time twice. A refused connection or a 4xx
// cannot have, so it resends without asking. A record saved before mayHaveApplied existed is treated as maybe.
function resendTargets(entry, savedTargets) {
  const targets = savedTargets.filter((target) => isFailedRecord(entry.deliveries[target.name]));
  const caution = targets.filter((target) => !target.resendSafe && entry.deliveries[target.name].mayHaveApplied !== false);
  return { targets, caution };
}

function joinNames(names) {
  if (names.length < 2) return names.join("");
  return `${names.slice(0, -1).join(", ")} and ${names[names.length - 1]}`;
}

function resendTitle(targets) {
  if (targets.length >= 3) return `Resend to ${targets.length} outputs?`;
  return `Resend to ${joinNames(targets.map((target) => target.name))}?`;
}

function resendText(caution, entry) {
  const head = `${joinNames(caution.map((target) => target.name))} may already have added this time, even though the send looked like it failed. Resending could add it twice, so check your timer first.`;
  const lines = caution.map((target) => `${target.name}, last try: ${entry.deliveries[target.name].error || "failed"}`);
  return [head, ...lines].join("\n");
}

const skippedCopy = {
  badge: "Not sent: this result was 0 seconds and Skip results of 0 seconds is on.",
  test: "Skipped: the test result was 0 seconds and Skip results of 0 seconds is on. Set a base time above 0 to test.",
};
