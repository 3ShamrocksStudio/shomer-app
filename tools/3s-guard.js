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
  const hook = path.join(ROOT, '.git', 'hooks', 'pre-push');
  fs.writeFileSync(hook, '#!/bin/sh\nnode tools/3s-guard.js || { echo "3S Guard blocked the push."; exit 1; }\n');
  fs.chmodSync(hook, 0o755);
  console.log('3S Guard pre-push hook installed.');
  process.exit(0);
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
for (const f of ['sw.js', 'firebase-messaging-sw.js', 'native-bridge.js', 'ev-dedupe.js', 'danger-zones.js'])
  if (fs.existsSync(path.join(ROOT, f)) && !sh('node --check ' + f + ' && echo ok').includes('ok')) fail('scripts-parse', f + ' does not parse');

// 3. 10 Dec 2026: the menu opened on the wrong side; keep the anchoring fix.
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

// 6. Web layer never ahead of native: features for a newer app must be gated on what the app reports.
if (/var PLAY_LIVE_VER=(\d+)/.test(app) && !/VOL_SAFE_MIN=\d+/.test(app)) fail('native-gate', 'volume SOS lost its native version gate');

// 7. IP rule: every HTML page carries the copyright meta.
for (const f of fs.readdirSync(ROOT).filter(f => f.endsWith('.html')))
  if (!/<meta[^>]+name=["']copyright["']/i.test(read(f))) fail('copyright', f + ' has no copyright meta');

// 8. Unit tests (the Firebase emulator test needs an emulator, skipped).
for (const t of fs.readdirSync(path.join(ROOT, 'tests')).filter(f => f.endsWith('.test.js') && !f.includes('emulator')))
  if (!sh('node tests/' + t + ' >/dev/null 2>&1 && echo ok').includes('ok')) fail('tests', t + ' fails');

warns.forEach(w => console.log('WARN  ' + w));
fails.forEach(f => console.log('FAIL  ' + f));
console.log(fails.length ? '3S Guard: BLOCKED (' + fails.length + ')' : '3S Guard: PASS' + (warns.length ? ' with ' + warns.length + ' warning(s)' : ''));
process.exit(fails.length ? 1 : 0);
