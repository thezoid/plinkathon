// SPDX-License-Identifier: AGPL-3.0-or-later
// The one home of every Twitch string on the dashboard (06-UI-SPEC copywriting contract). A classic script
// loaded before twitchcard.js and dashboard.js, so it shares dashboard.js's global scope and must not reuse
// its top-level names (everything here starts with twitch). No Twitch response text is ever shown: the
// card picks a row of this table from a state word or a fixed failure code.

const twitchCopy = {
  heading: "Twitch connection",
  status: {
    checking: "Checking Twitch",
    checkFailed: "Couldn't check Twitch",
    notSetUp: "Not set up",
    off: "Not connected",
    waiting: "Waiting for you to approve it on Twitch",
    connecting: "Connecting to Twitch",
    connected: "Connected",
    needsLogin: "Needs login",
    error: "Can't reach Twitch",
    expired: "The code expired",
    declined: "Login not finished",
  },
  body: {
    // Three parts so the middle one can be a link to the setup guide.
    notSetUp: [
      "Twitch needs a Client ID from your own Twitch app before it can connect. Follow the ",
      "Twitch setup guide",
      " to register one (about five minutes), paste the Client ID below and save. Or send subs in from Streamer.bot (see API access).",
    ],
    checkFailed: "The dashboard couldn't read the Twitch status. Make sure Plinkathon is still running, then press Check again.",
    off: "Connect your Twitch account to drop a ball for every sub, resub and gift, with no bot. Plinkathon only asks to see your subscriptions, and never stores a password.",
    waiting: "Open the Twitch approval page, sign in as the channel owner, and approve Plinkathon.",
    connecting: "This usually takes a few seconds. If it lasts more than a minute, press Cancel login and connect again.",
    expired: "The code is only valid for a short time. Press Connect Twitch to get a new one.",
    declined: "The login was declined or stopped before it finished. Press Connect Twitch to try again.",
    connected: "Subs, resubs and gifts on your channel now drop balls.",
    needsLogin: "Twitch no longer accepts the saved login, so new subs are not reaching the board. This also happens after you change the Client ID. Connect again to carry on.",
    error: "Plinkathon can't reach Twitch right now and keeps trying by itself. If this lasts, check your internet connection, or press Disconnect Twitch and connect again.",
  },
  button: {
    connect: "Connect Twitch",
    starting: "Starting login",
    disconnect: "Disconnect Twitch",
    cancel: "Cancel login",
    copy: "Copy code",
    checkAgain: "Check again",
    hideGap: "Hide gap note",
  },
  toast: {
    connect: {
      notConfigured: "Twitch isn't set up. Paste your Twitch app's Client ID under Client ID and save, then press Connect Twitch.",
      clientRejected: "Twitch didn't accept the Client ID. Check it matches your app in the Twitch developer console, and that the app is set to Public.",
      unreachable: "Couldn't reach Twitch. Check your internet connection, then press Connect Twitch again.",
    },
    otherConnect: "Couldn't start the Twitch login. Wait a moment and press Connect Twitch again.",
    disconnectFailed: "Couldn't disconnect Twitch. Press Disconnect Twitch again, or delete tokens.json in the data folder.",
    disconnected: "Twitch disconnected. The saved login is deleted from this PC.",
    // Not in the UI-SPEC table (Tier 2): a cancel that failed.
    cancelFailed: "Couldn't cancel the Twitch login. Press Cancel login again, or wait for the code to expire.",
  },
  dialog: {
    title: "Disconnect Twitch?",
    text: "Subs, resubs and gifts will stop dropping balls until you connect again. Plinkathon deletes the Twitch login it saved on this PC.",
    confirm: "Disconnect Twitch",
    keep: "Keep connected",
  },
  code: {
    label: "Twitch login code",
    yourCode: "Your code",
    openLink: "Open the Twitch approval page",
    ifAsked: "If Twitch asks for a code, enter the one above.",
    expires: (clock) => `Expires in ${clock}`,
  },
  gapNote: (start, end) => `Twitch dropped from ${start} to ${end}. Subs in that time may be missing, because Twitch doesn't send them again. Check your Twitch activity feed and add any that are missing with Try it.`,
  notes: [
    "Prime subs reach Plinkathon from Twitch as tier 1 subs, so they use the Tier 1 multiplier. The Prime multiplier does not apply to Twitch subs that Plinkathon receives directly. Prime subs sent from Streamer.bot still use it.",
    "Twitch sends no event when a sub renews on its own. Only resubs a viewer shares in chat drop a ball, so the count can differ from a bot that reports every renewal.",
  ],
  unsavedHint: "Save your changes first, so Connect Twitch uses the new Client ID.",
};

// The top bar pill follows the public status word only. "Not set up" is not a word, so it reads as off.
const twitchPillTexts = {
  off: "Twitch off",
  connecting: "Connecting to Twitch",
  connected: "Twitch connected",
  needsLogin: "Twitch needs login",
  error: "Twitch not reachable",
};
