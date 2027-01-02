/* SH✡MER database rules - security tests against the local Realtime Database emulator.
   Never touches the real database.
   Run:  java -jar ~/.cache/firebase/emulators/firebase-database-emulator-*.jar --port 9000 &
         node tests/rules.emulator.test.js            (EMU=http://127.0.0.1:9000 by default)
   Exit code 0 = all pass. */
const fs = require('fs');
const path = require('path');
const EMU = process.env.EMU || 'http://127.0.0.1:9000';
const NS = 'shomer-rules-' + Date.now();
const RULES = fs.readFileSync(path.join(__dirname, '..', 'database.rules.json'), 'utf8');

const b64 = (o) => Buffer.from(JSON.stringify(o)).toString('base64url');
const tok = (uid) => b64({alg: 'none', typ: 'JWT'}) + '.' + b64({sub: uid, user_id: uid, iat: 1, exp: 9999999999, aud: NS, iss: 'x', firebase: {sign_in_provider: 'anonymous'}}) + '.';
async function req(method, p, uid, body) {
  const u = EMU + '/' + p.split('/').map(encodeURIComponent).join('/') + '.json?ns=' + NS + (uid && uid !== 'owner' ? '&auth=' + tok(uid) : '');
  const opt = {method, headers: {}};
  if (uid === 'owner') opt.headers.Authorization = 'Bearer owner';
  if (body !== undefined) { opt.body = JSON.stringify(body); opt.headers['Content-Type'] = 'application/json'; }
  const r = await fetch(u, opt);
  const t = await r.text();
  return {ok: r.ok, status: r.status, body: t};
}
let pass = 0, fail = 0;
async function expect(name, want, p) {
  const r = await p;
  const got = r.ok ? 'ALLOW' : 'DENY';
  if (got === want) { pass++; console.log('PASS', want.padEnd(5), name); }
  else { fail++; console.log('FAIL', 'want ' + want + ' got ' + got, name, r.body.slice(0, 120)); }
}
const SV = {'.sv': 'timestamp'};
const JPEG = 'data:image/jpeg;base64,/9j/4AAQSkZJRgABAQAAAQABAAD/2wBDAAEBAQ==';
const now = Date.now();
const alert = (o) => Object.assign({kind: 'missing', subjName: 'Dana', desc: 'red coat', lastSeen: 'park', lat: 31.9, lng: 34.8, locTs: now, byName: '', ts: now, status: 'active'}, o || {});
function pa(n) { return 'pa_' + String(n).padStart(16, '0'); }
async function createAlert(uid, id, rec, subj) {
  await req('PUT', 'dashown/' + id, uid, uid);
  const up = {};
  up['palerts/' + id] = rec;
  up['palast/' + uid] = {id, ts: SV};
  if (subj) up['pasubj/' + id] = subj;
  return req('PATCH', '', uid, up);
}

/* audit 1210: app-format writes now carry a server rate stamp / current-row pointer in rl/<uid>, in the same write */
async function sosNew(uid, rec) { const up = {}; up['sos/' + uid] = rec; up['rl/' + uid + '/sos'] = SV; return req('PATCH', '', uid, up); }
async function feedRow(uid, id, row, kind) { await req('PUT', 'rl/' + uid + '/' + (kind || 'hb'), uid, {id, t: SV}); await req('PUT', 'dashown/' + id, uid, uid); return req('PUT', 'dashfeed/' + id, uid, row); }
async function evNew(uid, id, ev, slot) { const up = {}; up['events/' + id] = Object.assign({rs: slot || 's0'}, ev); up['rl/' + uid + '/ev/' + (slot || 's0')] = SV; return req('PATCH', '', uid, up); }
async function alarmNew(uid, id, a, slot) { const up = {}; up['alarms/' + id] = Object.assign({rs: slot || 's0'}, a); up['rl/' + uid + '/al/' + (slot || 's0')] = SV; return req('PATCH', '', uid, up); }

(async () => {
  const set = await req('PUT', '.settings/rules', 'owner', JSON.parse(RULES));
  if (!set.ok) { console.log('could not load rules:', set.body); process.exit(2); }
  // seed: subj shares with guard (pairs/<subj>/<guard>)
  await req('PUT', 'pairs/subj', 'owner', {guard: {name: 'G', ts: now}});
  await req('PUT', 'palerts/pa_legacy1', 'owner', {kind: 'missing', ts: now, status: 'active', subjUid: 'subj', subjName: 'L'});
  await req('PUT', 'palerts/pa_legacy2', 'owner', {kind: 'missing', ts: now, status: 'active', subjUid: 'subj', subjName: 'L2'});
  await req('PUT', 'dashfeed/e_legacyRowWithUid', 'owner', {type: 'suspicious', lat: 31.9, lng: 34.8, ts: now - 864e5 * 20, status: 'active', by: 'someUid'});

  console.log('-- invite inbox sender name');
  const ih = 'a'.repeat(64);
  await expect('inbox: name with HTML (<=60) is stored as text; the app escapes it', 'ALLOW', req('PUT', 'invites/inbox_' + ih, 'atk', {fromUid: 'atk', type: 'invite', fromName: '<img src=x onerror=alert(1)>', ts: now, seen: false}));
  await expect('inbox: 61-char name rejected', 'DENY', req('PUT', 'invites/inbox_' + 'b'.repeat(64), 'atk', {fromUid: 'atk', type: 'invite', fromName: 'x'.repeat(61), ts: now, seen: false}));
  await expect('inbox: non-string name rejected', 'DENY', req('PUT', 'invites/inbox_' + 'c'.repeat(64), 'atk', {fromUid: 'atk', type: 'invite', fromName: {a: 1}, ts: now, seen: false}));

  console.log('-- person alerts: create + rate limit');
  await expect('old-style plain PUT (no rate stamp) rejected', 'DENY', (async () => { await req('PUT', 'dashown/' + pa(1), 'atk', 'atk'); return req('PUT', 'palerts/' + pa(1), 'atk', alert()); })());
  await expect('genuine alert (atomic write + stamp + private subject) allowed', 'ALLOW', createAlert('rep', pa(2), alert({subjPhoto: JPEG}), 'subj'));
  await expect('second alert by same account within 5 min rejected', 'DENY', createAlert('rep', pa(3), alert(), 'subj'));
  await expect('alert carrying subjUid (account id) rejected', 'DENY', createAlert('u1', pa(4), alert({subjUid: 'subj'})));
  await expect('alert carrying by (account id) rejected', 'DENY', createAlert('u2', pa(5), alert({by: 'u2'})));
  await expect('photo javascript: URL rejected', 'DENY', createAlert('u3', pa(6), alert({subjPhoto: 'javascript:alert(1)'})));
  await expect('photo attribute break-out rejected', 'DENY', createAlert('u4', pa(7), alert({subjPhoto: 'x" onerror="alert(1)'})));
  await expect('photo https tracking URL rejected', 'DENY', createAlert('u5', pa(8), alert({subjPhoto: 'https://evil.example/p.gif'})));
  await expect('photo data:text/html rejected', 'DENY', createAlert('u6', pa(9), alert({subjPhoto: 'data:text/html;base64,PHNjcmlwdD4='})));
  await expect('kind outside abduct/missing rejected', 'DENY', createAlert('u7', pa(10), alert({kind: '<b>x</b>'})));
  await expect('unknown extra field rejected', 'DENY', createAlert('u8', pa(11), alert({html: '<script>'})));
  await expect('61-char subject name rejected', 'DENY', createAlert('u9', pa(12), alert({subjName: 'x'.repeat(61)})));
  await expect('id not in app format rejected', 'DENY', createAlert('u10', 'pa_evil', alert()));
  await expect('alert on an id owned by someone else rejected', 'DENY', (async () => { const up = {}; up['palerts/' + pa(13)] = alert(); up['palast/atk2'] = {id: pa(13), ts: SV}; await req('PUT', 'dashown/' + pa(13), 'u11', 'u11'); return req('PATCH', '', 'atk2', up); })());

  console.log('-- person alerts: who can change / read');
  await expect('stranger cannot close someone else\'s alert', 'DENY', req('PUT', 'palerts/' + pa(2) + '/status', 'atk', 'resolved'));
  await expect('stranger cannot delete someone else\'s alert', 'DENY', req('DELETE', 'palerts/' + pa(2), 'atk'));
  await expect('stranger cannot read the private subject id', 'DENY', req('GET', 'pasubj/' + pa(2), 'atk'));
  await expect('subject can read it', 'ALLOW', req('GET', 'pasubj/' + pa(2), 'subj'));
  await expect('subject\'s SHOMER can read it', 'ALLOW', req('GET', 'pasubj/' + pa(2), 'guard'));
  await expect('reporter can read it', 'ALLOW', req('GET', 'pasubj/' + pa(2), 'rep'));
  await expect('stranger cannot overwrite the private subject id', 'DENY', req('PUT', 'pasubj/' + pa(2), 'atk', 'atk'));
  await expect('subject\'s SHOMER can close the alert', 'ALLOW', req('PUT', 'palerts/' + pa(2) + '/status', 'guard', 'resolved'));
  await expect('subject can set resolvedTs', 'ALLOW', req('PUT', 'palerts/' + pa(2) + '/resolvedTs', 'subj', now));
  await expect('status outside active/resolved rejected', 'DENY', req('PUT', 'palerts/' + pa(2) + '/status', 'rep', '<img>'));
  await expect('the whole alert list, closed ones included, cannot be read', 'DENY', req('GET', 'palerts', 'atk'));
  await expect('the council list cannot be read from outside', 'DENY', req('GET', 'dashfeed', null));
  await expect('nor by a signed-in app', 'DENY', req('GET', 'dashfeed', 'atk'));
  await expect('anyone signed in can still read OPEN alerts, as the app asks (feature)', 'ALLOW', fetch(EMU + '/palerts.json?ns=' + NS + '&auth=' + tok('atk') + '&orderBy="status"&equalTo="active"').then(async (r) => ({ok: r.ok, status: r.status, body: await r.text()})));
  await expect('nobody can read the rate stamps', 'DENY', req('GET', 'palast/rep', 'rep'));

  console.log('-- legacy alerts that still carry subjUid');
  await expect('legacy subject can still close (before migration)', 'ALLOW', req('PUT', 'palerts/pa_legacy2/status', 'subj', 'resolved'));
  await expect('copy with WRONG id into private node rejected', 'DENY', req('PUT', 'pasubj/pa_legacy1', 'atk', 'atk'));
  await expect('copy legacy subjUid into private node allowed', 'ALLOW', req('PUT', 'pasubj/pa_legacy1', 'atk', 'subj'));
  await expect('remove subjUid from public alert allowed', 'ALLOW', req('DELETE', 'palerts/pa_legacy1/subjUid', 'atk'));
  await expect('putting a subjUid back rejected', 'DENY', req('PUT', 'palerts/pa_legacy1/subjUid', 'atk', 'x'));
  await expect('after migration the subject can still close', 'ALLOW', req('PUT', 'palerts/pa_legacy1/status', 'subj', 'resolved'));

  console.log('-- public dashboard feed');
  await expect('any signed-in app can delete a legacy row that names an account', 'ALLOW', req('DELETE', 'dashfeed/e_legacyRowWithUid', 'atk'));
  await expect('ordinary rows cannot be deleted by strangers', 'DENY', (async () => { await feedRow('u20', 'hb_00000000000000aa', {type: 'presence', lat: 31.9, lng: 34.8, ts: now, status: 'v2:0123456789ab'}); return req('DELETE', 'dashfeed/hb_00000000000000aa', 'atk'); })());
  await expect('heartbeat row (app format) still allowed', 'ALLOW', req('PUT', 'dashfeed/hb_00000000000000aa', 'u20', {type: 'presence', lat: 31.9, lng: 34.8, ts: now, status: 'v2:0123456789ab'}));
  await expect('daily marker row still allowed', 'ALLOW', feedRow('u21', 'hb_00000000000000bb', {type: 'presence', lat: 31.9, lng: 34.8, ts: now, status: 'd1:0123456789ab:2026-11-18'}, 'd1'));
  await expect('row with by (account id) rejected', 'DENY', req('PUT', 'dashfeed/hb_00000000000000aa', 'u20', {type: 'presence', lat: 31.9, lng: 34.8, ts: now, status: 'v2', by: 'u20'}));
  await expect('event row (app format) still allowed', 'ALLOW', (async () => { await evNew('u22', 'e_00000000000000cc', {by: 'u22', ts: now, type: 'med'}); return req('PUT', 'dashfeed/e_00000000000000cc', 'u22', {type: 'med', lat: 31.9, lng: 34.8, ts: now, status: 'active'}); })());
  await expect('HTML in type rejected', 'DENY', req('PUT', 'dashfeed/e_00000000000000cc', 'u22', {type: '<img src=x onerror=alert(1)>', lat: 31.9, lng: 34.8, ts: now, status: 'active'}));
  await expect('HTML in status rejected', 'DENY', req('PUT', 'dashfeed/e_00000000000000cc', 'u22', {type: 'med', lat: 31.9, lng: 34.8, ts: now, status: '"><svg onload=alert(1)>'}));
  await expect('quote in row id rejected', 'DENY', (async () => { await req('PUT', "events/e_x'y", 'u23', {by: 'u23', ts: now, type: 'med'}); return req('PUT', "dashfeed/e_x'y", 'u23', {type: 'med', lat: 31.9, lng: 34.8, ts: now, status: 'active'}); })());
  await expect('SOS resolve status update still allowed', 'ALLOW', req('PATCH', 'dashfeed/e_00000000000000cc', 'u22', {status: 'resolved'}));

  console.log('-- SOS');
  await expect('normal SOS still allowed', 'ALLOW', sosNew('s1', {uid: 's1', id: 'sos_1', lat: 31.9, lng: 34.8, type: 'unknown', typeState: 'self', ts: now, resolved: false}));
  await expect('SOS type update still allowed', 'ALLOW', req('PATCH', 'sos/s1', 's1', {type: 'viol', typeState: 'self'}));
  await expect('SOS resolve still allowed', 'ALLOW', req('PATCH', 'sos/s1', 's1', {resolved: true, resolvedTs: now, safe: true}));
  await expect('SOS free-text / HTML type rejected', 'DENY', req('PATCH', 'sos/s1', 's1', {type: 'Call me <a href=x>'}));
  await expect('SOS for another account rejected', 'DENY', req('PUT', 'sos/s1', 'atk', {uid: 'atk', lat: 1, lng: 1, ts: now}));
  /* theft alert map record (v349 client): sos/<ownUid>, type theft, no name */
  await expect('theft map record (client v349 shape) allowed', 'ALLOW', sosNew('th1', {uid: 'th1', id: 'theft1', lat: 31.9, lng: 34.8, type: 'theft', typeState: 'self', ts: now, resolved: false}));
  await expect('old theft write (sos/<theftId> + name) still refused', 'DENY', req('PUT', 'sos/theft1', 's1', {uid: 's1', lat: 31.9, lng: 34.8, type: 'theft', typeState: 'self', ts: now, resolved: false, name: 'x'}));
  await expect('theft photo under own theft/<uid> allowed', 'ALLOW', req('PUT', 'theft/s1/theft1', 's1', {ts: now, lat: 31.9, lng: 34.8, photo: 'data:image/jpeg;base64,AA', name: 'x'}));
  await expect('theft photo of another account not readable', 'DENY', req('GET', 'theft/s1', 'atk'));

  console.log('-- SOS floor (v355): only on sos/<uid>, readable only by paired SHOMERs');
  const sosRec = (o) => Object.assign({uid: 'subj', id: 'sos_f1', lat: 31.9, lng: 34.8, type: 'unknown', typeState: 'self', ts: now, resolved: false}, o || {});
  await expect('SOS with saved-place floor + apartment allowed', 'ALLOW', sosNew('subj', sosRec({floor: 'f:3|a:12'})));
  await expect('SOS with Hebrew floor text allowed', 'ALLOW', req('PATCH', 'sos/subj', 'subj', {floor: 'f:קרקע|a:4א'}));
  await expect('SOS barometer estimate added after send allowed', 'ALLOW', req('PATCH', 'sos/subj', 'subj', {floor: '~3'}));
  await expect('paired SHOMER can read the floor', 'ALLOW', req('GET', 'sos/subj/floor', 'guard'));
  await expect('stranger cannot read the floor', 'DENY', req('GET', 'sos/subj/floor', 'atk'));
  await expect('stranger cannot read the SOS', 'DENY', req('GET', 'sos/subj', 'atk'));
  await expect('floor over 20 chars rejected', 'DENY', req('PATCH', 'sos/subj', 'subj', {floor: 'f:123456|a:123456789'}));
  await expect('floor with HTML rejected', 'DENY', req('PATCH', 'sos/subj', 'subj', {floor: 'f:<b>|a:1'}));
  await expect('floor free text (wrong format) rejected', 'DENY', req('PATCH', 'sos/subj', 'subj', {floor: 'call me'}));
  await expect('floor as a number rejected', 'DENY', req('PATCH', 'sos/subj', 'subj', {floor: 3}));
  await expect('floor estimate of 3 digits rejected', 'DENY', req('PATCH', 'sos/subj', 'subj', {floor: '~123'}));
  await expect('someone else cannot write my floor', 'DENY', req('PATCH', 'sos/subj', 'guard', {floor: '~2'}));
  await expect('floor cannot go into the public feed', 'DENY', (async () => { await evNew('u24', 'e_00000000000000fl', {by: 'u24', ts: now, type: 'med'}); return req('PUT', 'dashfeed/e_00000000000000fl', 'u24', {type: 'med', lat: 31.9, lng: 34.8, ts: now, status: 'active', floor: '~3'}); })());
  await expect('age cannot go into the public feed', 'DENY', req('PUT', 'dashfeed/hb_00000000000000aa', 'u20', {type: 'presence', lat: 31.9, lng: 34.8, ts: now, status: 'v2', age: '75p'}));

  console.log('-- private profile (v355): age range, owner only');
  await expect('owner can save an age range', 'ALLOW', req('PUT', 'profile/subj', 'subj', {age: '75p', ts: now}));
  await expect('owner can read it', 'ALLOW', req('GET', 'profile/subj', 'subj'));
  await expect('paired SHOMER cannot read it', 'DENY', req('GET', 'profile/subj', 'guard'));
  await expect('stranger cannot read it', 'DENY', req('GET', 'profile/subj', 'atk'));
  await expect('nobody can list all profiles', 'DENY', req('GET', 'profile', 'atk'));
  await expect('signed-out read denied', 'DENY', req('GET', 'profile/subj', null));
  await expect('someone else cannot write my profile', 'DENY', req('PUT', 'profile/subj', 'atk', {age: '18_39', ts: now}));
  await expect('age outside the 4 ranges rejected', 'DENY', req('PUT', 'profile/subj', 'subj', {age: '42', ts: now}));
  await expect('HTML age rejected', 'DENY', req('PUT', 'profile/subj', 'subj', {age: '<b>', ts: now}));
  await expect('extra field (e.g. name) rejected', 'DENY', req('PUT', 'profile/subj', 'subj', {age: '40_64', ts: now, name: 'x'}));
  await expect('missing ts rejected', 'DENY', req('PUT', 'profile/subj', 'subj', {age: '40_64'}));
  await expect('owner can change the range', 'ALLOW', req('PUT', 'profile/subj', 'subj', {age: '65_74', ts: now}));
  await expect('owner can delete it ("prefer not to say")', 'ALLOW', req('DELETE', 'profile/subj', 'subj'));

  console.log('-- audit 1210: public feed timestamps');
  await req('PUT', 'rl/atk/hb', 'atk', {id: 'hb_audit0000000001', t: SV}); await req('PUT', 'dashown/hb_audit0000000001', 'atk', 'atk');
  await expect('feed row dated 10 years ahead rejected (would never expire, always "online")', 'DENY', req('PUT', 'dashfeed/hb_audit0000000001', 'atk', {type: 'presence', lat: 32.08, lng: 34.78, ts: now + 315360000000, status: 'v2'}));
  await expect('feed row with a phone clock 5 min fast still allowed', 'ALLOW', req('PUT', 'dashfeed/hb_audit0000000001', 'atk', {type: 'presence', lat: 32.08, lng: 34.78, ts: now + 300000, status: 'v2'}));

  console.log('-- audit 1210: push links in the alarm queue');
  await req('PUT', 'pairs/vic/atk', 'owner', {name: 'A', ts: now});
  await expect('alarm push with an outside link rejected (phishing)', 'DENY', req('PUT', 'alarms/au1', 'atk', {fromUid: 'atk', toUid: 'vic', ts: now, title: 'x', body: 'y', url: 'https://evil.example/login'}));
  await expect('alarm push with a look-alike host rejected', 'DENY', req('PUT', 'alarms/au2', 'atk', {fromUid: 'atk', toUid: 'vic', ts: now, title: 'x', body: 'y', url: 'https://www.shomer-app.co.il.evil.example/'}));
  await expect('update alarm to own APK link (app format) allowed', 'ALLOW', alarmNew('atk', 'atk_upd_1', {fromUid: 'atk', toUid: 'atk', ts: now, tag: 'update', title: 't', body: 'b', url: 'https://www.shomer-app.co.il/SHOMER.apk?v=v459'}, 's0'));
  await expect('alarm without a link (app format) allowed', 'ALLOW', alarmNew('atk', 'au3', {fromUid: 'atk', toUid: 'vic', ts: now, tag: 'ga-alert', title: 'x', body: 'y'}, 's1'));

  console.log('-- audit 1210: nature waitlist');
  await expect('new waitlist entry allowed', 'ALLOW', req('PUT', 'nature-waitlist/w1', 'vic', {email: 'v@example.com', ts: now}));
  await expect('someone else cannot overwrite a waitlist entry', 'DENY', req('PUT', 'nature-waitlist/w1', 'atk', {email: 'x@example.com', ts: now}));
  await expect('someone else cannot delete a waitlist entry', 'DENY', req('DELETE', 'nature-waitlist/w1', 'atk'));
  await expect('nobody can read the waitlist', 'DENY', req('GET', 'nature-waitlist', 'atk'));

  console.log('-- audit 1210: abuse limits (server time, per account)');
  const sr = (uid, id, o) => Object.assign({uid, id, lat: 32.08, lng: 34.78, type: 'unknown', typeState: 'self', ts: now, resolved: false}, o || {});
  await expect('first SOS (app format, stamped) allowed', 'ALLOW', sosNew('rx', sr('rx', 'sos_a')));
  await expect('second NEW SOS within 60 s rejected', 'DENY', sosNew('rx', sr('rx', 'sos_b')));
  await expect('new SOS without the stamp rejected', 'DENY', req('PUT', 'sos/rx', 'rx', sr('rx', 'sos_c')));
  await expect('same SOS: position / type updates still allowed', 'ALLOW', req('PATCH', 'sos/rx', 'rx', {lat: 32.081, lng: 34.781, ts: now + 1000, type: 'viol'}));
  await expect('same SOS: resolve still allowed', 'ALLOW', req('PATCH', 'sos/rx', 'rx', {resolved: true, resolvedTs: now}));
  await expect('re-opening a resolved SOS within 60 s rejected (would re-push)', 'DENY', req('PATCH', 'sos/rx', 'rx', {resolved: false}));
  await expect('SOS with no id rejected (fan-out would treat each ts as new)', 'DENY', sosNew('rx2', {uid: 'rx2', lat: 1, lng: 1, ts: now}));
  await expect('SOS resolved as a number rejected', 'DENY', sosNew('rx3', sr('rx3', 'sos_n', {resolved: 0})));
  await expect('SOS rate stamp cannot be faked with a client time', 'DENY', (async () => { const up = {}; up['sos/rx4'] = sr('rx4', 'sos_f'); up['rl/rx4/sos'] = now - 120000; return req('PATCH', '', 'rx4', up); })());
  await expect('SOS rate stamp cannot be deleted (reset)', 'DENY', req('DELETE', 'rl/rx/sos', 'rx'));
  await expect('SOS rate stamp of another account not writable', 'DENY', req('PUT', 'rl/rx/sos', 'atk', SV));
  await expect('owner can read own stamps (app checks the rules version)', 'ALLOW', req('GET', 'rl/rx', 'rx'));
  await expect('stranger cannot read stamps', 'DENY', req('GET', 'rl/rx', 'atk'));
  await expect('signed-out cannot read stamps', 'DENY', req('GET', 'rl/rx', null));
  await req('PUT', 'rl/rold/sos', 'owner', now - 61000);
  await expect('new SOS after the 60 s cooldown allowed', 'ALLOW', sosNew('rold', sr('rold', 'sos_late')));

  let okR = 0; for (let i = 0; i < 10; i++) { const r = await evNew('rr', 'e_rate0000000' + String(i).padStart(3, '0'), {by: 'rr', ts: now, type: 'med'}, 's' + i); if (r.ok) okR++; }
  await expect('10 reports in an hour allowed (' + okR + '/10)', okR === 10 ? 'ALLOW' : 'DENY', Promise.resolve({ok: true, body: ''}));
  await expect('11th report in the same hour rejected (slot reuse)', 'DENY', evNew('rr', 'e_rate0000000010', {by: 'rr', ts: now, type: 'med'}, 's0'));
  await expect('report with an invented slot rejected', 'DENY', evNew('rr', 'e_rate0000000011', {by: 'rr', ts: now, type: 'med'}, 's10'));
  await expect('report without a slot rejected', 'DENY', req('PUT', 'events/e_rate0000000012', 'rr', {by: 'rr', ts: now, type: 'med'}));
  await expect('confirming someone\'s report still allowed', 'ALLOW', req('PUT', 'events/e_rate0000000001/confirms/u30', 'u30', {ts: now}));

  await req('PUT', 'pairs/g1/ra', 'owner', {name: 'A', ts: now});
  let okA = 0; for (let i = 0; i < 20; i++) { const r = await alarmNew('ra', 'ar' + i, {fromUid: 'ra', toUid: 'g1', ts: now, tag: 'sos', title: 't', body: 'b'}, 's' + i); if (r.ok) okA++; }
  await expect('20 pushes in 10 min allowed (' + okA + '/20)', okA === 20 ? 'ALLOW' : 'DENY', Promise.resolve({ok: true, body: ''}));
  await expect('21st push in 10 min rejected', 'DENY', alarmNew('ra', 'ar20', {fromUid: 'ra', toUid: 'g1', ts: now, tag: 'sos', title: 't', body: 'b'}, 's3'));
  await expect('push without a slot rejected', 'DENY', req('PUT', 'alarms/ar21', 'ra', {fromUid: 'ra', toUid: 'g1', ts: now, title: 't', body: 'b'}));

  await expect('presence write with server stamp allowed', 'ALLOW', req('PUT', 'presence/rp', 'rp', {lat: 32.08, lng: 34.78, ts: now, st: SV}));
  await expect('second presence write within 1 s rejected', 'DENY', req('PUT', 'presence/rp', 'rp', {lat: 32.08, lng: 34.78, ts: now, st: SV}));
  await expect('presence write without server stamp rejected', 'DENY', req('PUT', 'presence/rp2', 'rp2', {lat: 32.08, lng: 34.78, ts: now}));
  await expect('presence delete (going offline) allowed', 'ALLOW', req('DELETE', 'presence/rp', 'rp'));

  const hbr = {type: 'presence', lat: 32.08, lng: 34.78, ts: now, status: 'v2:0123456789ab'};
  await expect('session row (pointer + owner) allowed', 'ALLOW', feedRow('rh', 'hb_rh00000000000001', hbr));
  await expect('same row can be refreshed (overwrite)', 'ALLOW', req('PUT', 'dashfeed/hb_rh00000000000001', 'rh', Object.assign({}, hbr, {ts: now + 1000})));
  await expect('pointer cannot move to a 2nd row within the hour', 'DENY', req('PUT', 'rl/rh/hb', 'rh', {id: 'hb_rh00000000000002', t: SV}));
  await expect('2nd "online user" row from the same account rejected', 'DENY', (async () => { await req('PUT', 'dashown/hb_rh00000000000002', 'rh', 'rh'); return req('PUT', 'dashfeed/hb_rh00000000000002', 'rh', hbr); })());
  let okH = 0; for (let i = 3; i < 23; i++) { const id = 'hb_rh000000000000' + String(i).padStart(2, '0'); const r = await feedRow('rh', id, hbr); if (r.ok) okH++; }
  await expect('flood: 20 extra presence rows from one account all rejected (' + okH + '/20 got in)', okH === 0 ? 'DENY' : 'ALLOW', Promise.resolve({ok: okH > 0, body: ''}));
  await expect('daily marker slot cannot carry a live (non-d1) row', 'DENY', feedRow('rd', 'hb_rd00000000000001', hbr, 'd1'));
  await expect('own current row can still be deleted', 'ALLOW', req('DELETE', 'dashfeed/hb_rh00000000000001', 'rh'));

  const sfr = {type: 'sos', lat: 32.08, lng: 34.78, ts: now, status: 'active'};
  await expect('SOS marker for own live SOS allowed', 'ALLOW', feedRow('rold', 'sf_rold000000000001', sfr, 'sf'));
  await expect('2nd SOS marker within 60 s rejected', 'DENY', feedRow('rold', 'sf_rold000000000002', sfr, 'sf'));
  await expect('SOS marker resolve still allowed', 'ALLOW', req('PATCH', 'dashfeed/sf_rold000000000001', 'rold', {status: 'resolved'}));
  await sosNew('rq', sr('rq', 'sos_q')); await feedRow('rq', 'sf_rq00000000000001', sfr, 'sf'); await req('PUT', 'rl/rq/sf/t', 'owner', now - 61000); await feedRow('rq', 'sf_rq00000000000002', sfr, 'sf');
  await expect('older SOS marker (no longer current) can still be resolved', 'ALLOW', req('PATCH', 'dashfeed/sf_rq00000000000001', 'rq', {status: 'resolved'}));
  await expect('older SOS marker cannot be moved or re-activated', 'DENY', req('PATCH', 'dashfeed/sf_rq00000000000001', 'rq', {status: 'active', lat: 31.5}));
  await expect('unknown stamp kinds rejected', 'DENY', req('PUT', 'rl/rx/zz', 'rx', SV));

  console.log(`\n${pass} passed, ${fail} failed`);
  process.exit(fail ? 1 : 0);
})().catch((e) => { console.error(e); process.exit(2); });
