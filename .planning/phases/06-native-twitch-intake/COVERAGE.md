# API Coverage: Twitch (OAuth device flow, Helix EventSub, EventSub WebSocket)

> Full coverage by default. Opt-outs are explicit, reasoned decisions. Scope is the surface a widget needs to turn subs, resubs and gifts into balls (TWI-01 to TWI-06, 06-CONTEXT.md). Plinkathon is a widget, not a bot or a Twitch client, so everything outside sub intake is out of scope by the project rules in CLAUDE.md.

| capability | decision | reason |
|---|---|---|
| oauth device code start (POST id.twitch.tv/oauth2/device) | INTEGRATE | |
| oauth device code poll (device_code grant on oauth2/token) | INTEGRATE | |
| oauth token refresh (grant_type refresh_token, public client) | INTEGRATE | |
| oauth token validate (GET id.twitch.tv/oauth2/validate, at start and hourly) | INTEGRATE | |
| oauth token revoke (POST id.twitch.tv/oauth2/revoke, best effort on Disconnect) | INTEGRATE | |
| oauth scope channel:read:subscriptions | INTEGRATE | |
| eventsub websocket connect and session_welcome | INTEGRATE | |
| eventsub websocket session_keepalive watchdog | INTEGRATE | |
| eventsub websocket session_reconnect hand-off | INTEGRATE | |
| eventsub websocket revocation message | INTEGRATE | |
| eventsub websocket close codes 4000 to 4007 | INTEGRATE | |
| helix create eventsub subscription (POST helix/eventsub/subscriptions) | INTEGRATE | |
| eventsub channel.subscribe v1 | INTEGRATE | |
| eventsub channel.subscription.gift v1 | INTEGRATE | |
| eventsub channel.subscription.message v1 | INTEGRATE | |
| eventsub channel.chat.notification (sub, resub, gift notices in chat) | OPT-OUT | not needed yet: the three channel.* types cover subs, resubs and gifts; chat notices need a chat scope and would be a fourth duplicate path; tracked in the phase 6 backlog |
| helix list eventsub subscriptions (GET helix/eventsub/subscriptions) | OPT-OUT | not needed: a WebSocket session's subscriptions end with the session, and 409 on create is treated as success |
| helix delete eventsub subscription (DELETE helix/eventsub/subscriptions) | OPT-OUT | not needed: closing the socket removes WebSocket subscriptions |
| eventsub webhook transport | OPT-OUT | explicitly out of scope: needs a public HTTPS endpoint, and Plinkathon runs on the streamer's PC with no public exposure |
| eventsub conduit transport | OPT-OUT | explicitly out of scope: built for multi-shard apps, one streamer needs one socket |
| oauth authorization code and implicit flows | OPT-OUT | explicitly out of scope: owner decision for a Public client with the device code flow and no redirect handling or client secret |
| oauth client credentials (app access token) | OPT-OUT | explicitly out of scope: sub events need a user token, and a public client has no secret |
| eventsub other event types (follows, cheers, raids, channel points) | OPT-OUT | explicitly out of scope: phase 6 is sub intake only; other events are not on the roadmap |
| helix subscriptions list and check user subscription (GET helix/subscriptions) | OPT-OUT | not needed: intake is event driven; a poll of the sub list would double count against EventSub |
| twitch chat (IRC or chat send) | OPT-OUT | explicitly out of scope: the client never sends anything to Twitch, and a bot is what this phase removes |
