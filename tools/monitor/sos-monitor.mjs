/* SOS MONITOR (draft, not switched on). Once an hour, with no AI: does an SOS still get from one phone to another?
   Two accounts that belong to the monitor and to nobody else play the sender and the SHOMER. The sender writes an SOS and an alarm exactly the way the
   app does, the SHOMER must see both within 20 seconds, the sender stops it, the SHOMER must see the stop, and everything is removed again.
   Nobody else can see it: these records are readable only by the sender and the people paired with the sender, and the run refuses to start unless the
   two accounts are paired with each other and with no one else. It never writes to the public map, the council feed, events or analytics.
   Two failures in a row = SOS is down: status.json says so (the app can show its notice) and the watcher is told, which writes to two people.
   A run that never comes is noticed by the watcher, not by this file: a monitor can't report its own absence.
   (c) 2027 3Shamrocks Studio (Dave Markovich). All rights reserved. */
import fs from 'node:fs';
const E = process.env, DB = E.MON_DB, STATUS = E.MON_STATUS || 'status.json', WAIT = +(E.MON_WAIT || 20000), LIMIT = +(E.MON_LIMIT || 12000);
const sleep = ms => new Promise(r => setTimeout(r, ms));
const say = (...a) => console.log(new Date().toISOString().slice(11, 19), ...a);
async function http(url, o = {}) { const r = await fetch(url, { ...o, signal: AbortSignal.timeout(LIMIT) }); const t = await r.text(); if (!r.ok) throw new Error('HTTP ' + r.status + (/denied/i.test(t) ? ' (refused by the rules)' : '')); return t; }
/* an account = the refresh token of an anonymous sign-in, kept as a secret. On a test copy MON_A and MON_B hold ready-made tokens */
async function account(name) { if (E['MON_' + name + '_TOKEN']) return { uid: E['MON_' + name + '_UID'], token: E['MON_' + name + '_TOKEN'] };
  const j = JSON.parse(await http('https://securetoken.googleapis.com/v1/token?key=' + E.MON_KEY, { method: 'POST', headers: { 'Content-Type': 'application/x-www-form-urlencoded' }, body: 'grant_type=refresh_token&refresh_token=' + encodeURIComponent(E['MON_' + name + '_REFRESH']) })); return { uid: j.user_id, token: j.id_token }; }
const db = async (who, method, path, body) => { const t = await http(DB + '/' + path + '.json?auth=' + encodeURIComponent(who.token), { method, body: body === undefined ? undefined : JSON.stringify(body) }); return t ? JSON.parse(t) : null; };
const until = async (what, f, ms = WAIT) => { const t0 = Date.now(); let last = ''; for (;;) { try { if (await f()) return Date.now() - t0; last = ''; } catch (e) { last = ' (' + e.message + ')'; } if (Date.now() - t0 > ms) throw new Error(what + ' did not arrive within ' + ms / 1000 + ' s' + last); await sleep(700); } };
async function run() {
  const steps = []; let A, B, id = 'mon' + Date.now(), wrote = false; const step = async (n, f) => { const t = Date.now(); try { const r = await f(); steps.push([n, 'ok', Date.now() - t]); return r; } catch (e) { steps.push([n, e.message, Date.now() - t]); throw Object.assign(e, { step: n }); } };
  try {
    if (E.MON_SITE) await step('the site answers', async () => { const v = JSON.parse(await http(E.MON_SITE + 'version.json?c=' + id)).v, p = await http(E.MON_SITE + 'shomer.html?c=' + id); if (!p.includes("APP_VER='" + v + "'")) throw new Error('the page is not the version it says (' + v + ')'); });
    await step('both accounts can sign in', async () => { A = await account('A'); B = await account('B'); if (!A.uid || !B.uid || A.uid === B.uid) throw new Error('the two accounts are not set up'); });
    /* the safety catch: nobody else may be connected to these two */
    await step('nobody else is connected', async () => { const a = Object.keys(await db(A, 'GET', 'pairs/' + A.uid) || {}), b = Object.keys(await db(B, 'GET', 'pairs/' + B.uid) || {}); if (a.join() !== B.uid || b.join() !== A.uid) { const e = new Error('the two monitor accounts are not connected to each other alone. Nothing was sent'); e.setup = true; throw e; } });
    wrote = true;
    await step('an SOS goes out', () => db(A, 'PATCH', '', { ['sos/' + A.uid]: { uid: A.uid, id, lat: 0, lng: 0, type: 'unknown', typeState: 'self', ts: Date.now(), resolved: false }, ['rl/' + A.uid + '/sos']: { '.sv': 'timestamp' } }));
    await step('the SHOMER sees it', () => until('the SOS', async () => { const r = await db(B, 'GET', 'sos/' + A.uid); return r && r.id === id && r.resolved === false; }));
    await step('the alarm goes out', () => db(A, 'PUT', 'ping/' + B.uid + '/' + A.uid, { ts: Date.now(), level: 'alarm', id }));
    await step('the SHOMER gets the alarm', () => until('the alarm', async () => { const r = await db(B, 'GET', 'ping/' + B.uid + '/' + A.uid); return r && r.id === id && r.level === 'alarm'; }));
    await step('the SOS is stopped', () => db(A, 'PATCH', '', { ['sos/' + A.uid + '/resolved']: true, ['sos/' + A.uid + '/resolvedTs']: Date.now(), ['ping/' + B.uid + '/' + A.uid]: { ts: Date.now(), level: 'stop', id } }));
    await step('the SHOMER sees the stop', () => until('the stop', async () => { const r = await db(B, 'GET', 'sos/' + A.uid), g = await db(B, 'GET', 'ping/' + B.uid + '/' + A.uid); return r && r.resolved === true && g && g.level === 'stop'; }));
    return { ok: true, steps };
  } catch (e) { return { ok: false, why: (e.step || 'start') + ': ' + e.message, setup: !!e.setup, steps }; }
  finally { if (wrote) for (const p of ['sos/' + A.uid, 'ping/' + B.uid + '/' + A.uid]) await db(A, 'DELETE', p).catch(() => say('could not clean up', p.split('/')[0])); }
}
const tell = async (what, text) => { const u = E.MON_WATCH; if (!u) { say('WATCHER (not set up):', what, text); return; } await http(u + (what === 'down' ? '/fail' : what === 'alive' ? '' : '/' + what), { method: 'POST', body: text }).catch(e => say('the watcher did not answer: ' + e.message)); };
const before = (() => { try { return JSON.parse(fs.readFileSync(STATUS, 'utf8')); } catch (e) { return { fails: 0, down: false }; } })();
const r = await run(), now = Date.now(), fails = r.ok ? 0 : (before.fails || 0) + 1, down = r.ok ? false : fails >= 2;
r.steps.forEach(s => say(s[1] === 'ok' ? 'ok  ' : 'FAIL', s[0], s[1] === 'ok' ? s[2] + ' ms' : s[1]));
fs.writeFileSync(STATUS, JSON.stringify({ down, since: down ? (before.down ? before.since : now) : 0, fails, last: now, ok: r.ok }) + '\n');   // no reason and no account in it: the file is public
if (r.ok) { await tell('alive', before.down ? 'SOS works again.' : 'SOS works.'); say(before.down ? 'SOS WORKS AGAIN' : 'SOS WORKS'); }
else if (down) { await tell('down', 'SOS IS DOWN. Two checks in a row failed. ' + r.why); say('SOS IS DOWN: ' + r.why); }
else { await tell('alive', 'One check failed, the next one decides. ' + r.why); say('ONE CHECK FAILED, the next one decides: ' + r.why); }   // it did run, so the watcher must not report a missed run
process.exitCode = down ? 1 : 0;
