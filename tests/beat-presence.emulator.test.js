/* SH✡MER native heartbeat (BeatTask.java) against the live database rules, on the local emulator.
   Replays BeatTask's exact REST sequence: midnight key change (pointer rl/<uid>/hb, dashown, delete old
   row) and the presence PUT every beat. Never touches the real database.
   Run:  java -jar ~/.cache/firebase/emulators/firebase-database-emulator-*.jar --port 9000 &
         node tests/beat-presence.emulator.test.js
   © 2026 3Shamrocks Studio (Dave Markovich). All rights reserved. */
const fs = require('fs'), path = require('path');
const EMU = process.env.EMU || 'http://127.0.0.1:9000';
const NS = 'shomer-beat-' + Date.now();
const RULES = fs.readFileSync(path.join(__dirname, '..', 'database.rules.json'), 'utf8');
const b64 = (o) => Buffer.from(JSON.stringify(o)).toString('base64url');
const tok = (uid) => b64({alg: 'none', typ: 'JWT'}) + '.' + b64({sub: uid, user_id: uid, iat: 1, exp: 9999999999, aud: NS, iss: 'x', firebase: {sign_in_provider: 'anonymous'}}) + '.';
async function rest(method, p, uid, body) {
  const u = EMU + '/' + p + '.json?ns=' + NS + (uid && uid !== 'owner' ? '&auth=' + tok(uid) : '');
  const opt = {method, headers: {}};
  if (uid === 'owner') opt.headers.Authorization = 'Bearer owner';
  if (body !== undefined) { opt.body = typeof body === 'string' ? body : JSON.stringify(body); opt.headers['Content-Type'] = 'application/json'; }
  const r = await fetch(u, opt); return {code: r.status, body: await r.text()};
}
const row = (dk) => ({type: 'presence', lat: 31.9, lng: 35.0, ts: Date.now(), status: 'v2:0123456789ab'});
/* BeatTask.beatOnce, midnight branch then the PUT (same order, same bodies) */
async function beat(st, uid, newDay) {
  if (newDay) {
    const nk = 'hb_' + Math.random().toString(16).slice(2, 18).padEnd(16, '0');
    const ptr = (await rest('PUT', 'rl/' + uid + '/hb', uid, '{"id":' + JSON.stringify(nk) + ',"t":{".sv":"timestamp"}}')).code / 100 | 0;
    const g = await rest('GET', 'rl/' + uid, uid);
    const newRules = ptr === 2 || (g.code === 200 && g.body !== 'null');
    if (!newRules || ptr === 2) {
      if (((await rest('PUT', 'dashown/' + nk, uid, JSON.stringify(uid))).code / 100 | 0) !== 2) return {moved: false, put: 0};
      if (st.key) { await rest('DELETE', 'dashfeed/' + st.key, uid); await rest('DELETE', 'dashown/' + st.key, uid); }
      st.key = nk; st.moved = true;
    } else st.moved = false;
  }
  return {moved: st.moved, put: (await rest('PUT', 'dashfeed/' + st.key, uid, row())).code};
}
let fail = 0;
const check = (name, ok, info) => { if (!ok) fail++; console.log((ok ? 'PASS ' : 'FAIL ') + name + '  ' + JSON.stringify(info)); };
(async () => {
  const r = await rest('PUT', '.settings/rules', 'owner', RULES);
  if (r.code !== 200) { console.log('rules load failed', r); process.exit(1); }
  const st = {};
  let a = await beat(st, 'u1', true);
  check('first day: pointer moved, presence row written', a.moved && a.put === 200, a);
  a = await beat(st, 'u1', false);
  check('next beat (same day): presence row written again', a.put === 200, a);
  const old = st.key;
  a = await beat(st, 'u1', true);
  check('new day within the hour: pointer refused, keeps the current row and still writes it', !a.moved && st.key === old && a.put === 200, a);
  await rest('PUT', 'rl/u1/hb/t', 'owner', Date.now() - 3700000);   // an hour later
  a = await beat(st, 'u1', true);
  const gone = await rest('GET', 'dashfeed/' + old, 'owner');
  check('new day an hour later: new row written, old row deleted', a.moved && st.key !== old && a.put === 200 && gone.body === 'null', a);
  const atk = await rest('PUT', 'dashfeed/' + st.key, 'atk', row());
  check('another account cannot write this row', atk.code !== 200, atk.code);
  console.log(fail ? fail + ' failed' : 'all passed');
  process.exit(fail ? 1 : 0);
})();
