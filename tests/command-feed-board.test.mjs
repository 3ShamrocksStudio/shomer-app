// node tests/command-feed-board.test.mjs [old-dashboard.html]
// Runs the board's own loadLive() on one made-up feed. With an older dashboard.html it also compares every figure.
import assert from 'node:assert/strict'; import fs from 'node:fs'; import vm from 'node:vm';
import { areaOf, forArea } from '../supabase/functions/command-feed/filter.mjs';
const now = Date.now(), MIN = 6e4, DAY = 864e5, C = { city: 'מזור', lat: 32.05, lng: 34.93 }, feed = {};
let s = 7; const rnd = () => (s = (s * 16807) % 2147483647) / 2147483647, il = (t) => new Intl.DateTimeFormat('en-CA', { timeZone: 'Asia/Jerusalem' }).format(new Date(t));
const place = (d) => { const a = rnd() * 6.283; return { lat: +(C.lat + Math.cos(a) * d / 111).toFixed(2), lng: +(C.lng + Math.sin(a) * d / 94).toFixed(2) }; };
for (let i = 0; i < 400; i++) { const tag = (0x100000000000 + Math.floor(rnd() * 60)).toString(16), t = now - rnd() * 88 * DAY;
  feed['hb_d' + i] = { type: 'presence', ...place(rnd() * 60), ts: t, status: 'd1:' + tag + ':' + il(t) };
  if (i < 60) feed['hb_v' + i] = { type: 'presence', ...place(rnd() * 60), ts: now - rnd() * 40 * MIN, status: 'v2:' + tag };
  if (i < 120) feed['e_' + i] = { type: ['sos', 'fire', 'suspicious'][i % 3], ...place(rnd() * 50), ts: i < 20 ? now - rnd() * 20 * 60 * MIN : t, status: i % 2 ? 'active' : 'resolved' }; }
const account = { app_metadata: { approved: true, command: { lat: C.lat, lng: C.lng } } };

async function run(file, opt = {}) {
  const src = fs.readFileSync(file, 'utf8'), cut = (a, b) => { const i = src.indexOf(a); assert(i > 0, a); return src.slice(i, src.indexOf(b, i)); };
  const calls = [], out = {}, copy = (x) => JSON.parse(JSON.stringify(x));
  const w = { console, Date, Intl, Object, JSON, Math, Promise, String, isNaN, AbortController, setTimeout,  clearTimeout, setInterval: () => 1, SB_URL: 'https://sb', SB_KEY: 'k', CLIENT: { demo: false }, DATA: {}, _focus: null, _liveTimer: null, _liveInitDone: false, _curCityObj: null,
    renderPresenceLayer: (p, _, d) => { out.pins = p.length; out.dayPins = (d || []).length; }, renderLive: (c, ev) => { out.ev = ev.map((e) => e.id).sort(); }, updateLiveBanner() {}, buildAnalysis() {}, _trRefreshNet() {}, demoLive() {},
    sb: { auth: { getSession: async () => ({ data: { session: opt.signedOut ? null : { access_token: 'T' } } }) } },
    fetch: async (u, o) => { calls.push([u, o]); if (opt.no) return { ok: false, status: 403, json: async () => ({ error: opt.no }) }; if (opt.down) return { ok: false, status: 502 };
      if (u.includes('/functions/v1/command-feed')) { const r = forArea(copy(feed), areaOf(account), now); return { ok: true, json: async () => copy(r) }; }
      const at = +(u.match(/startAt=(\d+)/) || [0, 0])[1]; return { ok: true, json: async () => copy(Object.fromEntries(Object.entries(feed).filter(([, e]) => e.ts >= at))) }; } };
  w.window = w; w._srvSkew = 0; w._xLast = {}; w._xGone = {}; w._xWas = {}; w._xEver = {}; w._xOut = 0; w._xOff = (e) => e; vm.createContext(w);
  vm.runInContext(cut('function haversine(', '\n') + '\n' + cut('function _isPresRow(', 'function loadLive(') + cut('function loadLive(', '/* ===================== CONSOLE RENDER'), w);
  w.loadLive(C); for (let i = 0; i < 40; i++) await new Promise((r) => setImmediate(r));
  out.stats = { ...w._liveStats }; delete out.stats.at; out.review = (w._revReal || []).map((e) => e.id).sort();
  const g = {}; ((w._net || {}).pres || []).forEach((p) => { const k = p.day + '|' + p.t; (g[k] ||= new Set()).add(p.dev); });
  out.trend = Object.fromEntries(Object.entries(g).map(([k, v]) => [k, v.size]).sort()); out.rows = [w._net.pres.length, w._net.ev.length, w._net.ok]; out.calls = calls; out.no = w._feedNo; return out;
}
const neu = await run('dashboard.html');
assert(neu.ev.length > 0 && neu.review.length > 0 && neu.stats.outTerr24 >= 0); console.log('ok the board fills:', neu.ev.length, 'open,', neu.review.length, 'to review,', JSON.stringify(neu.stats));
assert.equal(neu.calls.length, 1); assert(!neu.calls[0][0].includes('firebase')); assert.equal(neu.calls[0][1].headers.Authorization, 'Bearer T'); console.log('ok one call, to our own server, signed');
const down = await run('dashboard.html', { down: true }); assert.equal(down.rows[2], false); assert.equal(down.stats.onlineNow, undefined); console.log('ok server down shows "-", not 0');
const off = await run('dashboard.html', { signedOut: true }); assert.equal(off.calls.length, 0); assert.equal(off.rows[2], false); console.log('ok signed out asks for nothing');
for (const e of ['no_area', 'ended']) { const x = await run('dashboard.html', { no: e }); assert.equal(x.no, e); assert.equal(x.rows[2], false); assert.equal(x.ev.length, 0); } console.log('ok an account with no area, or past its time, is told so and gets no rows');
if (process.argv[2]) { const old = await run(process.argv[2]);
  neu.rows = neu.rows.slice(1); old.rows = old.rows.slice(1);
  for (const k of ['stats', 'ev', 'review', 'trend', 'rows']) assert.deepEqual(JSON.parse(JSON.stringify(neu[k])), JSON.parse(JSON.stringify(old[k])), k);
  console.log('ok every figure, list and daily trend equals the older board; map pins', old.pins, 'before,', neu.pins, 'now (only this area)'); }
