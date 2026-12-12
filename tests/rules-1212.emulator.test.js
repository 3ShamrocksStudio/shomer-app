/* SH✡MER security audit 1212: attack tests for the rule tightenings on branch security-audit-1212.
   Runs ONLY against the local Realtime Database emulator with the repo's database.rules.json.
   Run:  java -jar ~/.cache/firebase/emulators/firebase-database-emulator-*.jar --port 9000 &
         node tests/rules-1212.emulator.test.js
   (c) 2026 3Shamrocks Studio (Dave Markovich). All rights reserved. */
const fs = require('fs');
const path = require('path');
const EMU = process.env.EMU || 'http://127.0.0.1:9000';
const NS = 'shomer-1212-' + Date.now();
const RULES = fs.readFileSync(path.join(__dirname, '..', 'database.rules.json'), 'utf8');
const b64 = (o) => Buffer.from(JSON.stringify(o)).toString('base64url');
const tok = (uid) => b64({alg: 'none', typ: 'JWT'}) + '.' + b64({sub: uid, user_id: uid, iat: 1, exp: 9999999999, aud: NS, iss: 'x', firebase: {sign_in_provider: 'anonymous'}}) + '.';
async function req(method, p, uid, body) {
  const u = EMU + '/' + p.split('/').map(encodeURIComponent).join('/') + '.json?ns=' + NS + (uid && uid !== 'owner' ? '&auth=' + tok(uid) : '');
  const opt = {method, headers: {}};
  if (uid === 'owner') opt.headers.Authorization = 'Bearer owner';
  if (body !== undefined) { opt.body = JSON.stringify(body); opt.headers['Content-Type'] = 'application/json'; }
  const r = await fetch(u, opt);
  return {ok: r.ok, status: r.status, body: await r.text()};
}
let pass = 0, fail = 0;
async function expect(name, want, p) {
  const r = await p; const got = r.ok ? 'ALLOW' : 'DENY';
  if (got === want) { pass++; console.log('PASS', want.padEnd(5), name); }
  else { fail++; console.log('FAIL', 'want ' + want + ' got ' + got, name, r.body.slice(0, 120)); }
}
const SV = {'.sv': 'timestamp'};
const now = Date.now();
async function aed(uid, id, rec) { await req('PUT', 'dashown/aed_' + id, uid, uid); return req('PUT', 'aeds/' + id, uid, rec); }
async function d1(uid, id, row) { await req('PUT', 'rl/' + uid + '/d1', uid, {id, t: SV}); await req('PUT', 'dashown/' + id, uid, uid); return req('PUT', 'dashfeed/' + id, uid, row); }
async function alarm(uid, id, a, slot) { const up = {}; up['alarms/' + id] = Object.assign({rs: slot}, a); up['rl/' + uid + '/al/' + slot] = SV; return req('PATCH', '', uid, up); }

(async () => {
  const set = await req('PUT', '.settings/rules', 'owner', JSON.parse(RULES));
  if (!set.ok) { console.log('could not load rules:', set.body); process.exit(2); }
  await req('PUT', 'pairs/victim', 'owner', {guard: {name: 'G', ts: now}});

  console.log('-- community AEDs (shown to every user)');
  await expect('app format (lat,lng,name,ts) still allowed', 'ALLOW', aed('a1', 'my_1', {lat: 31.9, lng: 34.8, name: 'Lobby by the lift', ts: now}));
  await expect('app format with desc still allowed', 'ALLOW', aed('a2', 'aed-c1', {lat: 31.9, lng: 34.8, desc: 'x'.repeat(80), ts: now}));
  await expect('80-char name (app limit) still allowed', 'ALLOW', aed('a3', 'my_2', {lat: 31.9, lng: 34.8, name: 'n'.repeat(80), ts: now}));
  await expect('lat as a string (onclick injection) rejected', 'DENY', aed('atk', 'x1', {lat: "1);alert(document.domain);//", lng: 34.8, ts: now}));
  await expect('lat out of range rejected', 'DENY', aed('atk', 'x2', {lat: 999, lng: 34.8, ts: now}));
  await expect('1 MB name (storage abuse) rejected', 'DENY', aed('atk', 'x3', {lat: 31.9, lng: 34.8, name: 'x'.repeat(100000), ts: now}));
  await expect('unknown extra field rejected', 'DENY', aed('atk', 'x4', {lat: 31.9, lng: 34.8, ts: now, html: '<script>'}));
  await expect('far-future ts rejected', 'DENY', aed('atk', 'x5', {lat: 31.9, lng: 34.8, ts: now + 864e5 * 365}));
  await expect('editing someone else\'s AED still rejected', 'DENY', req('PUT', 'aeds/my_1', 'atk', {lat: 1, lng: 1, ts: now}));

  console.log('-- daily markers in the public feed must stay at ~10 km');
  await expect('daily marker at 1 decimal (app format) allowed', 'ALLOW', d1('d1', 'hb_00000000000000d1', {type: 'presence', lat: 31.9, lng: 34.8, ts: now, status: 'd1:0123456789ab:2026-12-12'}));
  await expect('daily marker at whole degrees allowed', 'ALLOW', d1('d2', 'hb_00000000000000d2', {type: 'presence', lat: 32, lng: 35, ts: now, status: 'd1:0123456789ab:2026-12-12'}));
  await expect('daily marker at 2 decimals (~1 km) rejected', 'DENY', d1('d3', 'hb_00000000000000d3', {type: 'presence', lat: 31.91, lng: 34.82, ts: now, status: 'd1:0123456789ab:2026-12-12'}));
  await expect('live session row at 2 decimals still allowed', 'ALLOW', (async () => { await req('PUT', 'rl/d4/hb', 'd4', {id: 'hb_00000000000000d4', t: SV}); await req('PUT', 'dashown/hb_00000000000000d4', 'd4', 'd4'); return req('PUT', 'dashfeed/hb_00000000000000d4', 'd4', {type: 'presence', lat: 31.91, lng: 34.82, ts: now, status: 'v2:0123456789ab'}); })());

  console.log('-- push queue text size');
  await expect('normal check-in push allowed', 'ALLOW', alarm('al1', 'al_0000000000000001', {fromUid: 'al1', toUid: 'al1', ts: now, tag: 'checkin-miss', title: 'SHOMER - missed check-in', body: 'Dana didn\'t confirm they\'re OK'}, 's0'));
  await expect('arrival push with a long place label allowed', 'ALLOW', alarm('al2', 'al_0000000000000002', {fromUid: 'al2', toUid: 'al2', ts: now, tag: 'geo-g1765000000000', title: 'SHOMER - Arrival', body: 'Dana arrived at ' + 'x'.repeat(300)}, 's0'));
  await expect('100 KB push body rejected', 'DENY', alarm('al3', 'al_0000000000000003', {fromUid: 'al3', toUid: 'al3', ts: now, title: 'x', body: 'x'.repeat(100000)}, 's0'));
  await expect('non-string title rejected', 'DENY', alarm('al4', 'al_0000000000000004', {fromUid: 'al4', toUid: 'al4', ts: now, title: {a: 1}, body: 'x'}, 's0'));
  await expect('push to a stranger still rejected', 'DENY', alarm('atk', 'al_0000000000000005', {fromUid: 'atk', toUid: 'victim', ts: now, title: 'x', body: 'x'}, 's0'));
  await expect('push from a paired SHOMER still allowed', 'ALLOW', alarm('guard', 'al_0000000000000006', {fromUid: 'guard', toUid: 'victim', ts: now, tag: 'sos', title: 'SOS from G', body: 'open the app'}, 's0'));

  console.log('-- stand-down channel (sd_<uid>)');
  await expect('paired SHOMER can send a stand-down request', 'ALLOW', req('PUT', 'invites/sd_victim', 'guard', {fromUid: 'guard', ts: now, name: 'G'}));
  await expect('owner can read their own stand-down channel', 'ALLOW', req('GET', 'invites/sd_victim', 'victim'));
  await expect('sender can read what they sent', 'ALLOW', req('GET', 'invites/sd_victim', 'guard'));
  await expect('stranger who knows the uid cannot read it (SOS timing + guardian name)', 'DENY', req('GET', 'invites/sd_victim', 'atk'));
  await expect('stranger cannot write it', 'DENY', req('PUT', 'invites/sd_victim', 'atk', {fromUid: 'atk', ts: now, name: 'x'}));
  await expect('owner ack still allowed', 'ALLOW', req('PUT', 'invites/sd_victim', 'victim', {fromUid: 'victim', ts: now, name: 'done'}));
  await expect('ordinary invite link still readable by token holder', 'ALLOW', (async () => { await req('PUT', 'invites/gabc123def4', 'inv', {fromUid: 'inv', ts: now, name: 'Dana'}); return req('GET', 'invites/gabc123def4', 'friend'); })());

  console.log('\n' + pass + ' passed, ' + fail + ' failed');
  process.exit(fail ? 1 : 0);
})();
