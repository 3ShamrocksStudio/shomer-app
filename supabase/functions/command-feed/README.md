# command-feed: the server door for the Command board

© 2026 3Shamrocks Studio (Dave Markovich). All rights reserved.

The network list is closed to everyone. This function is the only way a board can read it. A signed-in, approved account gets the calls and reports of its own area (18 km) and today's devices there; everything else comes as counts per day. No names, phones or account ids.

The area sits in `app_metadata.command` (`name`, `lat`, `lng`, optional `km` up to 18, `until`), which an account can't change by itself.

**No service key.** The function makes itself one ordinary Firebase sign-in on its first start and keeps it in `command_reader.sql`'s table. The database rules let the one id written in `feedreader` (by us, once, at go-live; no app user can read or write it) read `dashfeed` and the exact places of residents who agreed, and nothing more.
**Deploy** with the gateway's own token check off: the function checks every sign-in itself.
**Answers:** 200; 401 not signed in; 403 `not_approved`, `no_area`, `bad_area`, `ended`; 503 `no_reader`; 502 list unreachable, or the reader's id isn't in `feedreader` yet.
**Clean-up of expired rows:** off until the setting `COMMAND_CLEAN` is `on`.

**Tests:** `node tests/command-feed.test.mjs`, `node --no-warnings tests/command-feed-server.test.mjs`, `node tests/command-feed-board.test.mjs [older dashboard.html]`, `JSDOM_DIR=... node tests/command-feed-screen.test.mjs`, and with the database emulator on port 9000 `node --no-warnings tests/command-feed.emulator.test.mjs`.
