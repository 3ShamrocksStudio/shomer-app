/* SH✡MER v479: rule tests for the invite totals (analytics/loop) and their rate stamps (rl/<uid>/lp).
   Runs ONLY against the local Realtime Database emulator with the repo's database.rules.json.
   Run:  java -jar firebase-database-emulator-*.jar --port 9000 &   node tests/rules-loop.emulator.test.js
   (c) 2026 3Shamrocks Studio (Dave Markovich). All rights reserved. */
const fs = require('fs');
const path = require('path');
const EMU = process.env.EMU || 'http://127.0.0.1:9000';
const NS = 'shomer-loop-' + Date.now();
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

const D = '2026-12-30', INC = {'.sv': {increment: 1}};
const add = (uid, m, o = {}) => { const up = {}; up['analytics/loop/' + (o.day || D) + '/' + m] = o.val === undefined ? INC : o.val; if (!o.nostamp) up['rl/' + (o.as || uid) + '/lp/' + (o.key || (m.startsWith('src_') ? 'src' : m))] = SV; return req('PATCH', '', uid, up); };
(async () => {
  await fetch(EMU + '/.settings/rules.json?ns=' + NS, {method: 'PUT', headers: {Authorization: 'Bearer owner'}, body: RULES}).then(async r => { if (!r.ok) throw new Error(await r.text()); });
  await req('PUT', 'founders/boss', 'owner', true);
  console.log('-- a real count');
  await expect('new sign-up counted once', 'ALLOW', add('a', 'new'));
  await expect('its source counted once', 'ALLOW', add('a', 'src_whatsapp'));
  await expect('an invite sent', 'ALLOW', add('a', 'sent'));
  await expect('the same day adds up from another person', 'ALLOW', add('b', 'new'));
  await expect('first SHOMER within 24 h', 'ALLOW', add('b', 'had24'));
  await expect('approved, confirmed, Play', 'ALLOW', (async () => { await add('b', 'joined'); await add('b', 'linked'); return add('b', 'play'); })());
  const v = JSON.parse((await req('GET', 'analytics/loop/' + D, 'boss')).body);
  await expect('the founder reads the totals: new 2, sent 1', 'ALLOW', Promise.resolve({ok: v.new === 2 && v.sent === 1 && v.src_whatsapp === 1 && v.had24 === 1, body: JSON.stringify(v)}));
  await expect('only numbers are kept, no account id', 'ALLOW', Promise.resolve({ok: Object.values(v).every(x => typeof x === 'number'), body: JSON.stringify(v)}));
  console.log('-- what must be refused');
  await expect('the same person counted as new twice', 'DENY', add('a', 'new'));
  await expect('a second source for the same person', 'DENY', add('a', 'src_facebook'));
  await expect('invites counted faster than one in 20 s', 'DENY', add('a', 'sent'));
  await expect('jumping the total by 100', 'DENY', add('c', 'new', {val: 102}));
  await expect('setting it back', 'DENY', add('c', 'new', {val: 1}));
  await expect('deleting a total', 'DENY', req('DELETE', 'analytics/loop/' + D + '/new', 'c'));
  await expect('a count with no stamp', 'DENY', add('c', 'new', {nostamp: true}));
  await expect('a stamp on someone else', 'DENY', add('c', 'new', {as: 'd'}));
  await expect('the wrong stamp', 'DENY', add('c', 'new', {key: 'sent'}));
  await expect('an unknown kind', 'DENY', add('c', 'hello'));
  await expect('an unknown source', 'DENY', add('c', 'src_dana'));
  await expect('a day that is not a day', 'DENY', add('c', 'new', {day: 'dana'}));
  await expect('text instead of a number', 'DENY', add('c', 'new', {val: 'Dana'}));
  await expect('an ordinary user reading the totals', 'DENY', req('GET', 'analytics/loop', 'a'));
  await expect('signed out', 'DENY', req('PUT', 'analytics/loop/' + D + '/new', null, 3));
  await expect('reading another person\'s stamps', 'DENY', req('GET', 'rl/a', 'b'));
  console.log('-- an SOS is never held up by the counts');
  await expect('SOS right after counting', 'ALLOW', (async () => { const up = {}; up['sos/a'] = {uid: 'a', id: 'x1', lat: 31.9, lng: 34.8, ts: now}; up['rl/a/sos'] = SV; return req('PATCH', '', 'a', up); })());
  console.log('\n' + pass + ' passed, ' + fail + ' failed');
  process.exit(fail ? 1 : 0);
})();
