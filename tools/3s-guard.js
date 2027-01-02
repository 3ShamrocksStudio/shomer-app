#!/usr/bin/env node
/* 3S Guard: deterministic checks every agent (and person) runs before pushing SH✡MER.
   Each rule comes from a real incident. No AI, no network, nothing leaves the machine.
   Run:  node tools/3s-guard.js        (exit 1 = blocked)
   Hook: node tools/3s-guard.js --install   (adds a git pre-push hook in this clone)
   (c) 2026 3Shamrocks Studio (Dave Markovich). All rights reserved. */
'use strict';
const fs = require('fs'), path = require('path'), cp = require('child_process');
const ROOT = path.resolve(__dirname, '..');
const sh = c => { try { return cp.execSync(c, { cwd: ROOT, stdio: ['ignore', 'pipe', 'ignore'] }).toString(); } catch (e) { return ''; } };
const read = f => fs.readFileSync(path.join(ROOT, f), 'utf8');

if (process.argv.includes('--install')) {
  const hook = path.resolve(ROOT, sh('git rev-parse --git-path hooks').trim() || '.git/hooks', 'pre-push');
  fs.writeFileSync(hook, '#!/bin/sh\nnode tools/3s-guard.js || { echo "3S Guard blocked the push."; exit 1; }\n');
  fs.chmodSync(hook, 0o755);
  console.log('3S Guard pre-push hook installed.');
  process.exit(0);
}

// 15. 31 Dec 2026: a phone said "connected" to someone who had nobody in the list. The link checks (tools/ft/link.py, workflow "Release gate", with every other release test)
//   must have passed for exactly this app file and these rules before it can be pushed to main.
const linkPrint = () => { const h = f => require('crypto').createHash('sha256').update(fs.readFileSync(path.join(ROOT, f))).digest('hex'); return { app: h('shomer.html'), rules: h('database.rules.json') }; };
if (process.argv.includes('--link-stamp')) {
  if (!process.env.GITHUB_ACTIONS) { console.error('Only the "Release gate" workflow may stamp, after its checks passed.'); process.exit(1); }
  const v = (read('shomer.html').match(/var APP_VER='(v\d+)'/) || [])[1];
  fs.writeFileSync(path.join(ROOT, 'tools/ft/link-pass.json'), JSON.stringify(Object.assign({ version: v, run: process.argv[process.argv.indexOf('--link-stamp') + 1] || '' }, linkPrint()), null, 1) + '\n');
  console.log('Link checks stamped for ' + v); process.exit(0);
}

const fails = [], warns = [];
const fail = (rule, why) => fails.push(rule + ': ' + why);
const warn = (rule, why) => warns.push(rule + ': ' + why);

const app = read('shomer.html');

// 1. 10 Dec 2026: a CSP meta in the app blanked the Android app (it loads the live site).
if (/<meta[^>]+http-equiv=["']?Content-Security-Policy/i.test(app)) fail('no-app-csp', 'shomer.html has a CSP meta tag (blank screen in the Android app)');

// 2. Every inline script must parse.
const re = /<script(?![^>]*\bsrc=)[^>]*>([\s\S]*?)<\/script>/gi; let m, i = 0;
while ((m = re.exec(app))) { i++; if (/type=["']?(application\/(ld\+)?json|text\/template)/i.test(m[0].slice(0, 80))) continue;
  try { new Function(m[1]); } catch (e) { fail('scripts-parse', 'shomer.html inline script #' + i + ': ' + e.message); } }
for (const f of ['sw.js', 'firebase-messaging-sw.js', 'native-bridge.js', 'ev-dedupe.js', 'danger-zones.js', 'council-share.js'])
  if (fs.existsSync(path.join(ROOT, f)) && !sh('node --check ' + f + ' && echo ok').includes('ok')) fail('scripts-parse', f + ' does not parse');

// 3. 10 Dec 2026: the menu opened on the wrong side; keep the anchoring fix.
/* 13 Dec 2026 (Dave): dashboard map pins must be the app's own pins; shomer-pins.js is generated from shomer.html */
if (fs.existsSync(path.join(ROOT, 'tools/sync-pins.js')) && !sh('node tools/sync-pins.js --check >/dev/null 2>&1 && echo ok').includes('ok')) fail('pins-sync', 'shomer-pins.js is out of date with the app: run node tools/sync-pins.js');
// Accessibility (IS 5568 / WCAG AA, Dave 14 Dec 2026): users must be able to zoom, and the a11y layer must stay. See ACCESSIBILITY.md.
if (/<meta[^>]+name=["']viewport["'][^>]*(user-scalable\s*=\s*no|maximum-scale\s*=\s*1(?![.0-9]*[1-9]))/i.test(app)) fail('a11y-zoom', 'shomer.html viewport blocks zoom (user-scalable=no or maximum-scale=1)');
if (!app.includes('ACCESSIBILITY LAYER (14 Dec 2026)')) fail('a11y-layer', 'shomer.html lost its accessibility layer');
if (!app.includes('innerWidth-r.right')) fail('menu-anchor', 'toggleDD lost its anchoring under the menu button');

// 4. Web changes must refresh the service-worker cache, or users keep the old app.
const base = sh('git merge-base HEAD origin/main').trim();
if (base) {
  const changed = sh('git diff --name-only ' + base + ' HEAD').split('\n');
  if (changed.includes('shomer.html') && !changed.includes('sw.js')) fail('sw-cache', 'shomer.html changed but sw.js CACHE_NAME did not');
  // 5. No long dashes in added user-facing text (house rule).
  const added = sh('git diff -U0 ' + base + ' HEAD -- shomer.html index.html privacy.html terms.html').split('\n').filter(l => l.startsWith('+') && !l.startsWith('+++'));
  if (added.some(l => /[–—]/.test(l.replace(/\/\*[\s\S]*?\*\/|\/\/.*$/g, '')))) warn('no-long-dash', 'added lines contain a long dash');
}

// 15. The link checks passed for exactly this version (see the top). --draft: work in progress on a branch, not a release.
if (base && !process.argv.includes('--draft') && sh('git diff --name-only ' + base + ' HEAD').split('\n').some(f => f === 'shomer.html' || f === 'database.rules.json')) {
  let P = {}; try { P = JSON.parse(read('tools/ft/link-pass.json')); } catch (e) {}
  // going back in an emergency: the app file is a version that was already live, only its number is new
  const seen = {};   // only the last state of each version was live, not the steps on the way to it
  const bare = t => t.replace(/var APP_VER='v\d+'/, ''), cur = bare(app);
  const back = !sh('git diff --name-only origin/main HEAD -- database.rules.json').trim() && sh("git log -n 80 --format=%H origin/main -- shomer.html").split('\n').filter(Boolean).some(c => { try { const t = cp.execSync('git show ' + c + ':shomer.html', { cwd: ROOT, maxBuffer: 1 << 26 }).toString(), v = (t.match(/var APP_VER='(v\d+)'/) || [])[1]; if (seen[v]) return false; seen[v] = 1; return bare(t) === cur; } catch (e) { return false; } });
  const N = linkPrint(); if (back) warn('link-checks', 'going back to a version that was live before'); else if (P.app !== N.app || P.rules !== N.rules) fail('link-checks', 'the two-phone link checks have not passed for this app file: push it to release/<version> and wait for "Release gate"');
}
// 6. Web layer never ahead of native: features for a newer app must be gated on what the app reports.
if (/var PLAY_LIVE_VER=(\d+)/.test(app) && !/VOL_SAFE_MIN=\d+/.test(app)) fail('native-gate', 'volume SOS lost its native version gate');

// 7. IP rule: every HTML page carries the copyright meta.
for (const f of fs.readdirSync(ROOT).filter(f => f.endsWith('.html')))
  if (!/<meta[^>]+name=["']copyright["']/i.test(read(f))) fail('copyright', f + ' has no copyright meta');

// 8. Unit tests (the Firebase emulator test needs an emulator, skipped).
for (const t of fs.readdirSync(path.join(ROOT, 'tests')).filter(f => f.endsWith('.test.js') && !f.includes('emulator')))
  if (!sh('node tests/' + t + ' >/dev/null 2>&1 && echo ok').includes('ok')) fail('tests', t + ' fails');

// 9-13. audit 1212 (security). Static checks only, nothing leaves the machine.
const rulesTxt = read('database.rules.json');
let rules = null; try { rules = JSON.parse(rulesTxt).rules; } catch (e) { fail('rules-parse', 'database.rules.json is not valid JSON'); }
if (rules) {
  // 9. Nothing is world-writable, and only the sanitised public feed is world-readable.
  (function walk(n, p) { if (!n || typeof n !== 'object') return;
    for (const k of Object.keys(n)) { const v = n[k], q = p + '/' + k;
      if (k === '.write' && (v === true || v === 'true')) fail('rules-open', q + ' is writable by anyone');
      if (k === '.read' && (v === true || v === 'true') && q !== '/dashfeed/.read') fail('rules-open', q + ' is readable by anyone');
      if (typeof v === 'object') walk(v, q); } })(rules, '');
  // 10. Data every user is shown must be typed (AED lat/lng went into an onclick), and daily markers stay ~10 km.
  const ae = rules.aeds && rules.aeds.$id || {};
  if (!(ae.lat && /isNumber/.test(ae.lat['.validate'])) || !(ae.lng && /isNumber/.test(ae.lng['.validate'])) || !ae.$other) fail('rules-aed-typed', 'aeds lat/lng must be validated numbers and unknown fields refused');
  const df = rules.dashfeed && rules.dashfeed.$id || {};
  if (!/beginsWith\('d1:'\)\) \|\| \(\(newData\.child\('lat'\)/.test(df['.validate'] || '')) fail('rules-d1-coarse', 'dashfeed lost the ~10 km check on daily markers');
  const al = rules.alarms && rules.alarms.$id || {};
  if (!al.title || !al.body) fail('rules-push-size', 'alarms title/body lost their size limits');
}
// 11. No private keys or server secrets in tracked files (Firebase web config and Supabase publishable keys are public by design).
const secretRe = /-----BEGIN [A-Z ]*PRIVATE KEY-----|"private_key"\s*:|sb_secret_[A-Za-z0-9_-]{10,}|service_role"?\s*[:=]\s*"?eyJ|sk_live_[0-9a-zA-Z]{10,}|xox[bp]-[0-9A-Za-z-]{10,}|ghp_[A-Za-z0-9]{30,}/;
for (const f of sh('git ls-files').split('\n').filter(f => f && /\.(js|json|html|md|toml|yml|yaml|txt|env|sh|py|xml|gradle)$/i.test(f) && !/3s-guard\.js$/.test(f))) {
  let t = ''; try { t = read(f); } catch (e) { continue; }
  if (secretRe.test(t)) fail('no-secrets', f + ' looks like it contains a private key or server secret');
}
// 12. The retention job must cover every path the privacy policy limits to 2 / 90 days.
const ret = fs.existsSync(path.join(ROOT, 'functions/retention.js')) ? read('functions/retention.js') : '';
for (const p of ['palerts', 'dashfeed', 'sos', 'presence', 'events', 'ping', 'invites', 'rl'])
  if (!new RegExp("ref\\('" + p + "'\\)").test(ret)) fail('retention-coverage', 'functions/retention.js no longer cleans ' + p);
// 13. A server that reads the database without a credential only works under open rules.
if (fs.existsSync(path.join(ROOT, 'worker/sos-push-worker.js')) && /fetch\(DB \+ path \+ '\.json'\)/.test(read('worker/sos-push-worker.js')))
  warn('worker-unauth-db', 'worker/sos-push-worker.js reads the database without auth and pushes to anyone within 5 km; keep it undeployed or rewrite');

// 14. Android 15 foreground-service types (incident 17 Dec 2026).
//   Play Console flagged AlarmForegroundService: a BOOT_COMPLETED receiver may not launch
//   dataSync / camera / mediaPlayback / phoneCall / mediaProjection / microphone, and SHOMER
//   restarts from boot. Two ways this regresses: a blocked type comes back, or the manifest
//   type and the constant passed to startForeground drift apart (which throws at runtime).
(function () {
  const BLOCKED = ['dataSync', 'camera', 'mediaPlayback', 'phoneCall', 'mediaProjection', 'microphone'];
  const MANIFESTS = ['native/android-config/AndroidManifest-additions.xml',
                     'native/shomer-android/android/app/src/main/AndroidManifest.xml'];
  const CONST = { specialUse: 'FOREGROUND_SERVICE_TYPE_SPECIAL_USE', location: 'FOREGROUND_SERVICE_TYPE_LOCATION',
                  mediaPlayback: 'FOREGROUND_SERVICE_TYPE_MEDIA_PLAYBACK' };
  for (const m of MANIFESTS) {
    if (!fs.existsSync(path.join(ROOT, m))) continue;
    const txt = read(m);
    const re = /<service\b[^>]*android:name="\.?([A-Za-z.]*?([A-Za-z]+))"[\s\S]*?android:foregroundServiceType="([a-zA-Z]+)"/g;
    let s;
    while ((s = re.exec(txt))) {
      const cls = s[2], type = s[3];
      // Only SHOMER's own services; the geolocation plugin's service is the library's business.
      if (!/^(AlarmForegroundService|ShakeService)$/.test(cls)) continue;
      if (BLOCKED.includes(type))
        fail('fgs-boot-blocked', m + ': ' + cls + ' declares "' + type + '", which a BOOT_COMPLETED receiver may not launch on Android 15');
      const java = 'native/shomer-android/android/app/src/main/java/il/co/shomerapp/' + cls + '.java';
      if (!fs.existsSync(path.join(ROOT, java))) continue;
      const want = CONST[type];
      if (want && !new RegExp('ServiceInfo\\.' + want).test(read(java)))
        fail('fgs-type-drift', java + ' does not pass ServiceInfo.' + want + ' to startForeground, but ' + m + ' declares "' + type + '" (startForeground throws when they differ)');
      if (type === 'specialUse' && !new RegExp('PROPERTY_SPECIAL_USE_FGS_SUBTYPE[\\s\\S]{0,400}?' + cls).test(txt)
          && !new RegExp(cls + '[\\s\\S]{0,400}?PROPERTY_SPECIAL_USE_FGS_SUBTYPE').test(txt))
        fail('fgs-specialuse-subtype', m + ': ' + cls + ' is specialUse with no PROPERTY_SPECIAL_USE_FGS_SUBTYPE; Play rejects that');
    }
  }
})();

warns.forEach(w => console.log('WARN  ' + w));
fails.forEach(f => console.log('FAIL  ' + f));
console.log(fails.length ? '3S Guard: BLOCKED (' + fails.length + ')' : '3S Guard: PASS' + (warns.length ? ' with ' + warns.length + ' warning(s)' : ''));
process.exit(fails.length ? 1 : 0);
