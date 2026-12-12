# SH✡MER security audit, 12 Dec 2026

Asked by Dave Markovich on 12 Dec 2026. Defence only: no deploys, no pushes to main, no writes to live data, no accounts made, no spend.
All attack tests ran on the local database emulator with this repo's rules. Live checks were unauthenticated reads of our own endpoints only.
Fixes sit on branch `security-audit-1212`. It is not merged and not deployed. **NEEDS YOUR EYES** before any of it goes live.

## What I checked live (read only)

- 15 database paths without sign-in (root, sos, presence, registry, tokens, palerts, aeds, invites, pairs, events, theft, tombstones, founders, analytics, nature-waitlist): every one refused (401).
- Public feed `/dashfeed` (public by design): 159 rows. No account ids, names or extra fields. Live dots are rounded to 2 decimals (about 1 km), daily markers to 1 decimal (about 10 km). Nothing past its expiry.
- Site headers (www.shomer-app.co.il behind Cloudflare): no HSTS, no anti-framing header, no CSP header.
- Workers: `shomer-sos-push` is not deployed (404). `shomer-otp` is deployed (200), but the app no longer uses it.
- Supabase (Command): table list, policies and built-in security advisors, read only. No migrations.

## Findings

| # | Sev | What | Evidence | Fix | Status |
|---|-----|------|----------|-----|--------|
| 1 | High | SMS/voice endpoints are open to anyone. `/sendOTP` and `/sendInvite` take any phone number with no sign-in and CORS `*`. The 4-tries and 8-second limits exist only in the app, so a script skips them. Risks: SMS-pumping bills, and texts that carry an attacker's link and name from our sender. | shomer.html:18161-18170, 18266-18270, 11196-11203. The Twilio function code is not in the repo, so its server-side checks are unconfirmed. | In the Twilio function: limit sends per IP and per number, accept only links that start with `https://www.shomer-app.co.il/i/`, turn on Verify Fraud Guard, allow only the countries we serve. | Open. Needs a look at the Twilio function. |
| 2 | High | The privacy retention job was never deployed, and it only covered person alerts, AEDs and rate stamps. `sos/<uid>` keeps a person's last precise SOS location for good. Positions, events, pings and old invites (inviter phone and name) were never cleaned. The feed's 2 / 90-day expiry depended on users opening the app. | functions/index.js:78-87, functions/retention.js | Retention now also covers the feed, SOS, positions, events, pings and expired invites, with a unit test. | Fixed in code on the branch. Deploying needs your OK. |
| 3 | High | Community AEDs: any anonymous account could write a text `lat`, a 1 MB name or extra fields. Every user downloads the whole AED list, so one script could bloat the app for everyone and run up costs. `lat` also lands in an `onclick`. Leaflet stops it today, but that is luck, not a guarantee. | database.rules.json `aeds` (main), shomer.html:17088-17096, 17230 | Rules: lat/lng must be numbers in range, name/desc capped at 100 characters, ts sane, unknown fields refused. | Fixed (rules + 9 emulator tests). |
| 4 | Med | The phone number is not checked on the server. Sign-in is anonymous and the registry is first-come, so anyone can claim a number's hash. A failed write also tells an attacker the number is already registered. The app already treats the stamp as unproven and asks before linking. | database.rules.json `registry`, shomer.html:15312-15322 | Verify the code on the server, put the phone hash in a custom claim, and have the rules check `auth.token`. | Open (design change). |
| 5 | Med | Unlimited anonymous accounts can store unchecked data under their own paths (pairs, theft, tokens, events, invite `name`, waitlist email, moderation flags). That is a cost and quota risk. App Check is not on. | database.rules.json | Turn on Firebase App Check (free: Play Integrity + reCAPTCHA). Add size limits path by path, each with a test. | Open. |
| 6 | Med | `/dashfeed` can be read without sign-in, so anyone can scrape it without limit. The data itself meets the policy, but download costs are exposed. The rules also allowed daily markers at about 1 km. | database.rules.json `dashfeed` | Daily markers are now forced to about 10 km. Watch download usage. | Partly fixed. |
| 7 | Med | No security headers. GitHub Pages cannot set them, and Cloudflare adds none. Someone could put the SOS screen inside a hidden frame on another site. | `curl -I` of shomer.html | Cloudflare free Transform Rule: `Strict-Transport-Security`, `X-Frame-Options: SAMEORIGIN`, `Content-Security-Policy: frame-ancestors 'self'`. Header only, no CSP meta in the app (guard rule 1). | Open (live config). |
| 8 | Med | Android `allowBackup="true"` while the native prefs hold the Firebase refresh token, uid and SOS key. A phone backup carries a working sign-in. | AndroidManifest.xml:5, BeatTask.java:64 | `dataExtractionRules` that exclude `shomer_native`. Needs a build and a device test. | Open. |
| 9 | Med | Command shares its Supabase project with J8NIX and the kids' apps, and its page lets anyone sign up. Today's policies are scoped (J8 tables need membership, kids' tables need the parent's uid), but one broad "authenticated" policy later would expose them. The Command login guards nothing (it shows only public feed + static data), and territory comes from metadata the user writes. Leaked-password protection is off. `site_stats` / `ab_results` run for anonymous visitors. | shomer-command/index.html:1169-1219, 1312-1315; Supabase advisors | Give Command its own project or turn off public sign-up. Turn on leaked-password protection. Revoke anonymous access to the stats functions. | Open. |
| 10 | Med | Supply chain. The Firebase SDK loads from gstatic without SRI into a WebView that can reach native features (contacts, location, sign-in handover). Android CI runs `npm install` with no lockfile. The repo lockfile pins `@capacitor/android` 6.2.1, which has a critical advisory (GHSA-rvm3-566m-v7fv, fixed in 6.2.2). | shomer.html:24-25, 6469; .github/workflows/android-build.yml:62; native/shomer-android/package-lock.json | Commit a lockfile under `native/`, switch to `npm ci`, use Capacitor 6.2.2 or later, add SRI. | Open. |
| 11 | Low | The stand-down channel `sd_<uid>` could be read by any signed-in user who knew the uid. It shows the guardian's name and when an SOS happened. | database.rules.json `invites` .read | Readable now only by the owner or the sender. | Fixed (rules + tests). |
| 12 | Low | Push queue `title` / `body` / `tag` had no size limits (a paired user could push 100 KB). | database.rules.json `alarms` | Capped at 200 / 1000 / 64 characters. | Fixed (rules + tests). |
| 13 | Low | Leftover workers. `shomer-otp` is unused but still relays to Twilio. `sos-push-worker.js` reads the database with no sign-in and would push to anyone within 5 km. | worker/sos-push-worker.js:40-55 | Delete the `shomer-otp` worker. Keep sos-push undeployed (guard warns). | Open. |
| 14 | Low | Invite tokens use `Math.random`. | shomer.html:11400, 13156 | `crypto.getRandomValues`. | Open. |
| 15 | Low | Functions dependencies: 8 moderate advisories (firebase-admin → uuid). | npm audit (functions) | Move to firebase-admin 13. | Open. |
| 16 | Low | The Firebase API keys in the repo are public by design, but they have no restrictions set. | shomer.html:45, native/android-config/google-services.json:19 | In Google Cloud: limit the web key to our domain and the Android key to the app. | Open. |
| 17 | Info | XSS. Remote text (person alerts, invite names, AEDs, member popups, toasts) goes through `ESC()` or `textContent`, and `tools/e2e_xss_guard.py` covers it. I found no open sink. | shomer.html:3254 | None needed. | OK |
| 18 | Info | Secrets. No private keys, service keys or tokens in the code or the 892-commit history. Signing passwords come from CI environment variables. | git grep + history scan | Guard rule 11 now blocks new ones. | OK |

Count: 3 high, 7 medium, 6 low, 2 info. Fixed on the branch: #2 (code), #3, #6 (partly), #11, #12.

## What is on branch `security-audit-1212`

- `database.rules.json`: AED typing and size limits, push-queue size limits, about 10 km daily markers, private stand-down channel.
- `tests/rules-1212.emulator.test.js`: 26 attack tests, all pass. Against main's rules, 9 of them get through, which proves the gaps were real. The existing 131 rule tests still pass.
- `functions/retention.js` + `tests/retention.test.js`: retention for every time-limited path.
- `tools/3s-guard.js`: new rules 9-13 (no open paths, typed public data, coarse markers, push size limits, no secrets, retention coverage, warning for an unauthenticated worker). Tested: main's rules are blocked on 3 counts.

## Ongoing protection

Weekly, free:
- `node tools/3s-guard.js` and both emulator suites in GitHub Actions on every push and once a week (Actions minutes are free for this repo size).
- A scheduled read-only probe: the 15 private paths must return 401, and the feed must have no ids, no extra fields, nothing finer than 2 / 1 decimals, and nothing expired. Alert on any change.
- Firebase console: budget alert at $1, and the daily Realtime Database usage graph (downloads, storage, connections) with an email alert on spikes.
- Twilio: usage trigger emails (for example more than 50 verifications a day) and Verify Fraud Guard reports.
- Supabase security advisors weekly. Dependabot alerts on the GitHub repo.
- `npm audit` in `functions/` and `native/` monthly.

What would cost money (only with your OK):
- Firebase Blaze is already needed to run the retention job. Expect cents a month at today's size.
- reCAPTCHA Enterprise past its free tier, or Cloudflare paid WAF / bot rules for the Twilio endpoints.
- An outside penetration test before municipal pilots (often asked for in council procurement).

© 2026 3Shamrocks Studio (Dave Markovich). All rights reserved.
