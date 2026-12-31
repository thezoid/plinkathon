# API Coverage: Streamer.bot Kick triggers

> Full coverage by default. Opt-outs are explicit, reasoned decisions. Scope is the surface a widget needs to turn Kick subs, resubs and gifts into balls (KICK-01 to KICK-03, 07-CONTEXT.md), read from Streamer.bot's documentation source on 2026-12-20 (07-RESEARCH.md Q1). Nothing here was run in Streamer.bot.

| capability | decision | reason |
|---|---|---|
| Kick Subscription trigger | INTEGRATE | |
| Kick Resubscription trigger | INTEGRATE | |
| Kick Gift Subscription trigger | INTEGRATE | |
| Kick Mass Gift Subscription trigger | INTEGRATE | |
| variable user (all four) | INTEGRATE | |
| variable count (Mass Gift, since 1.0.5) | INTEGRATE | |
| variable recipient.N.userName (Mass Gift) | INTEGRATE | |
| variable isAnonymous (listed for the WebSocket events only) | INTEGRATE | |
| variables userName, userId, userType, userGroups, isSubscribed, isModerator, userPreviousActive | OPT-OUT | not needed: the ball shows the display name and nothing here depends on the account |
| variables recipient.userName, userLogin, userId, profilePicture, platform (Gift, and the rest on Mass Gift) | OPT-OUT | not needed: a gift counts for the gifter, and viewer data nobody uses stays out |
| variables duration, monthsSubscribed, expiresAt, subscribedAt | OPT-OUT | not needed: a sub is worth the same base whatever its length |
| variables badgeCount, badge | OPT-OUT | not needed: chat badge data |
| variables broadcastUser, broadcastUsername, broadcastUserId, broadcastUserProfileImage | OPT-OUT | not needed: one channel, the streamer's own |
| variables runningActionId, triggerId as a dedupe id | OPT-OUT | not usable: one is new on every run and the other never changes |
| Mass Gift trigger Range parameter | OPT-OUT | not needed: every gift size counts |
| action import string | OPT-OUT | blocked: the Kick trigger type numbers are undocumented, so only a real export can supply one, queued for the owner |
| other Kick triggers (Kicks tipping, follows, chat) | OPT-OUT | deferred in 07-CONTEXT.md, not sub intake |
