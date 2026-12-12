# SH✡MER scale plan: surviving a viral Play launch
Prepared 12 Dec 2026. Local review and emulator test only: nothing deployed, no live data touched, no spend.

## Where it breaks first
Assumptions for the money and load numbers: 30% of monthly users open the app on a given day, half of those
are Android phones with the background service on, 10 minutes on screen per day, prices from the official pages below.

| # | Risk (plain words) | 10k users | 100k users | 1M users |
|---|---|---|---|---|
| 1 | **Public feed is downloaded whole.** Every phone downloads the entire public map feed once a day to tidy it, and the council dashboard downloads it every 12 s. The feed keeps one row per active user per day for 90 days, so the bill grows with users *squared*. | ~34 MB per read, ~$3,000/month; one open dashboard tab ~$10/hour | Reads pass the 256 MB per-read limit at ~25k daily users: tidy-up and **council dashboard stop working** | Broken |
| 2 | **Android background beat.** Every phone with the service on makes 2 HTTPS calls a minute, 24/7, opening a fresh secure connection each time (~3.5 KB handshake each). | ~25 writes/s; ~$0.40 per phone, ~$600/month | ~250 writes/s normal, 1,000+ in an emergency surge (the documented soft limit) | ~2,500 writes/s all day: throttled |
| 3 | **SMS sign-up cost.** Each sign-up code is a paid Twilio check ($0.05 + $0.2575 Israel SMS). Invite texts are $0.2575 each. If the prepaid balance runs out, **nobody new can register**. Bots can also pump the open SMS endpoint. | ~$3,100 per 10k sign-ups | ~$31,000 | ~$310,000 |
| 4 | **Missing/abducted person alerts polled whole.** Each on-screen phone downloads all alerts, photos included (up to 60 KB each), every 20 s. Closed alerts stay in the list for 90 days. | 10 photo alerts ~0.4 MB per poll (30 measured: 1.2 MB): ~$1,000/month | ~$10,000/month | ~$100,000/month |
| 5 | **Connections.** 200k simultaneous connections per database; the app holds up to 3 live streams while open. | Fine | Fine | A national emergency where most users open at once can hit the cap: new connections refused, SOS writes included |
| 6 | **Website host.** GitHub Pages has a 100 GB/month soft limit. The 18 MB APK is served from it, and each release re-downloads the 588 KB app page. | Fine | ~5,500 APK downloads use the whole month | Over |
| 7 | **Retention job** (not deployed) reads whole trees in one go. | Fine | Fails on the feed (256 MB read, 256 MB memory) | Fails |
| 8 | **SOS function cap** (maxInstances 10). 10 x 80 concurrent = 800 runs at once, about 2,500+ SOS/s. | Fine | Fine | Fine for throughput; first SOS after idle waits for a cold start (1-3 s) |

Not a risk: push sending (FCM is free, 600k messages/minute per project, SOS goes to paired guardians only);
Cloud Functions calls (well inside 2M free a month); storage (~3 GB at 1M users, ~$16/month).
The Cloudflare SOS worker and OTP proxy are no longer called by the app (dead code, no load).

**Cost per 1,000 monthly users today:** about $60 (background beat) + $20 to $300 (public feed, rising with size)
+ up to $100 (10 photo alerts) per month, plus ~$310 per 1,000 new sign-ups (Twilio).
**After fixes 1 to 5 below:** roughly $5 to $10 per 1,000 users per month, plus Twilio.

## Load test (Firebase emulator, this container: 2 CPUs, 8 GB)
Real app traffic replayed with the repo's rules: presence write + public feed row per beat, live streams on
partner positions, new SOS as the app sends it (with its rate stamp). SOS fan-out ran in the Functions emulator
with push sending stubbed (no real FCM).

| Test | Result |
|---|---|
| 500 writes/s, 500 live streams | All OK, p95 68 ms |
| 1,000 writes/s | All OK, p95 93 ms, 0 errors |
| 1,500 writes/s | Reached 1,396/s, p95 834 ms (queueing starts) |
| 2,000 to 4,000 writes/s | Latency 4 to 58 s, connections refused, emulator ran out of memory and died |
| 500 people press SOS at the same moment (under 600 writes/s of presence) | 500/500 saved, p95 709 ms; **500/500 fan-outs completed in 4.0 s** |
| Same person presses SOS twice within 60 s | Second one refused (abuse limit works as designed) |
| Feed with 200k rows | Full download 24.5 MB (123 bytes per row); with the new index, a "last 150 s" query is a small slice |
| Query without the index | Refused ("Index not defined"): the index must go live before any app change uses it |

The emulator is not the real service, but the shape matches the documented 1,000 writes/s soft limit:
fine below it, queues just above it, falls over well past it. SOS fan-out held up at every level tested.

## Smallest changes, in order
| # | Change | Tag |
|---|---|---|
| 1 | Add database indexes: feed by time, alerts by status. **Done on branch `scale-prep`**, all 131 rule tests pass, 3S Guard PASS. Needs the next rules publish. | safe, no cost |
| 2 | App tidy-up asks only for expired rows (time index, max 60), or drop it and let the retention job do it with the same query. | safe, no cost |
| 3 | Council dashboard: "online now" from a last-150-s query; daily counts from one-day slices; refresh every 60 s instead of 12 s. | changes UI: needs Dave |
| 4 | Alerts: fetch open ones only (status index); photo moved to its own record, loaded on tap; poll every 60 s when no alert is near. | safe, no cost |
| 5 | Android beat: every 5 min instead of 1, keep the connection open between calls; guardian alerts already arrive by push. Dashboard "online" window moves to 10 min. | changes UI: needs Dave |
| 6 | Google Cloud budget alert at **$25/month** (emails at 50%, 90%, 100%). Alerts warn, they do not cap. | safe, no cost (one console step with Dave's login) |
| 7 | Twilio: spend alert, SMS only to Israel and US, Fraud Guard on, decide on auto top-up so sign-ups never stop. | costs money: needs Dave |
| 8 | SOS function: own cap of 100 instances (costs only under real load); optionally 1 always-warm instance to remove the cold start (small fixed monthly fee; get the exact quote first). | costs money: needs Dave |
| 9 | Retention job: use the time index and delete in batches instead of reading whole trees. | safe, no cost |
| 10 | Serve the APK from Google Play / GitHub Releases, not the website; move the site to a free host with no bandwidth cap (e.g. Cloudflare Pages) once traffic passes ~50 GB/month. | safe, no cost (DNS step needs Dave) |
| 11 | Delete the unused Cloudflare SOS worker and OTP proxy. | safe, no cost |
| 12 | Before 1M users: split live positions and the public feed into a second database instance, and replace raw feed reads with per-area counters. | costs money: needs Dave |

## Before going outside Israel and the US
| Need | Why |
|---|---|
| iPhone app | Web push on iPhone works only after "Add to Home Screen"; locked-phone SOS needs a native iOS build and App Store review. |
| Languages | Hebrew, Arabic, English today. Each new country needs its language, right-to-left checks and local emergency numbers. |
| Play countries | Keep the Play release limited to Israel and US until the items above are ready; widen country by country. |
| Event data per country | Danger zones, crime stats and event feeds are Israeli sources today; each country needs its own lawful, real data or the map shows nothing. |
| Payment | Councils pay by invoice today; abroad needs local currency, tax/VAT handling and a store-compliant subscription path. |
| Privacy law | GDPR (EU/UK) and US state laws: data region, consent text and a local representative where required. |
| SMS | Twilio prices differ per country; turn on each country deliberately with Fraud Guard. |

## Later option, not a now action: white-label licence
Once SH✡MER Command has its first paying councils, the same system could be licensed under the buyer's own brand:
councils, private security companies and community organisations (neighbourhood watches, campuses, religious
communities) would run their own Command dashboard and a branded app on a separate database each, paying a yearly
licence per area or per protected population. Each licensee getting its own database also solves the
per-database limits above. All IP stays with 3Shamrocks Studio. Flagged for later only, after the launch is stable.

## Sources
Firebase RTDB limits: firebase.google.com/docs/database/usage/limits (200k connections, 1,000 writes/s soft, 256 MB per read).
Firebase pricing: firebase.google.com/pricing (RTDB $1/GB download after 360 MB/day, $5/GB stored; Functions 2M calls free).
RTDB billing: firebase.google.com/docs/database/usage/billing (TLS handshake ~3.5 KB counts as download).
Functions concurrency: firebase.google.com/docs/functions/manage-functions (default 80 per instance).
FCM quotas: firebase.google.com/docs/cloud-messaging/throttling-and-quotas (600k/min per project).
Cloudflare Workers limits: developers.cloudflare.com/workers/platform/limits (free: 100k requests/day).
GitHub Pages limits: docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits (100 GB/month soft).
Twilio: twilio.com/en-us/user-authentication-identity/pricing/verify ($0.05), twilio.com/en-us/sms/pricing/il ($0.2575).

© 2026 3Shamrocks Studio (Dave Markovich). All rights reserved.
