// JSDOM_DIR=/path/with/node_modules node --no-warnings tests/exact-place.test.mjs
// The exact place, end to end: the app's own SOS code and council-share.js on a simulated phone, the real database.rules.json
// (run by a small evaluator below, not by Google's emulator), the real server file and the real board.
import assert from 'node:assert/strict'; import fs from 'node:fs'; import os from 'node:os'; import path from 'node:path'; import vm from 'node:vm';
import { stripTypeScriptTypes } from 'node:module'; import { pathToFileURL } from 'node:url';
import { board, tick } from './board-dom.mjs';
const clone = (x) => x === undefined ? null : JSON.parse(JSON.stringify(x)), near = (a, b, m) => Math.hypot((a.lat - b.lat) * 111320, (a.lng - b.lng) * 94500) <= m;

/* ── database with the real rules ── */
const RULES = JSON.parse(fs.readFileSync('database.rules.json', 'utf8')).rules;   // exactly as they ship. Who may read the list stands in one closed place, feedreader, set once by us at go-live
const ID = (db) => Object.keys(db.t.councilsos || {})[0];
String.prototype.matches = function (r) { return r.test(this); }; String.prototype.beginsWith = function (s) { return this.startsWith(s); }; String.prototype.contains = function (s) { return this.includes(s); };
const at = (t, p) => p.reduce((o, k) => (o && typeof o === 'object' && k in o ? o[k] : null), t);
const snap = (t, p) => ({ val: () => at(t, p), child: (k) => snap(t, p.concat(String(k).split('/'))), parent: () => snap(t, p.slice(0, -1)), exists: () => at(t, p) != null, isNumber: () => typeof at(t, p) === 'number', isString: () => typeof at(t, p) === 'string', isBoolean: () => typeof at(t, p) === 'boolean', hasChildren: (a) => { const v = at(t, p); return !!v && typeof v === 'object' && (a || [0]).every((k) => !a || v[k] != null); }, hasChild: (k) => at(t, p.concat(k)) != null });
const run = (e, env) => { if (typeof e === 'boolean') return e; try { return !!Function('auth', 'root', 'data', 'newData', 'now', ...Object.keys(env.v), 'return (' + e + ')')(env.auth, env.root, env.data, env.newData, env.now, ...Object.values(env.v)); } catch { return false; } };
const step = (node, k, v) => { if (!node) return [null, v]; if (node[k] && !k.startsWith('.')) return [node[k], v]; const w = Object.keys(node).find((x) => x[0] === '$'); return w ? [node[w], { ...v, [w]: k }] : [null, v]; };
export class DB {
  constructor() { this.t = { feedreader: 'READER1' }; this.skew = 0; this.log = []; } now() { return Date.now() + this.skew; }
  read(uid, p) { let n = RULES, v = {}, ok = false; const seg = p.split('/').filter(Boolean); const env = (i) => ({ auth: uid ? { uid } : null, root: snap(this.t, []), data: snap(this.t, seg.slice(0, i)), now: this.now(), v }); if (n['.read'] !== undefined) ok = run(n['.read'], env(0)); seg.forEach((k, i) => { [n, v] = step(n, k, v); if (n && n['.read'] !== undefined && run(n['.read'], env(i + 1))) ok = true; }); return ok ? clone(at(this.t, seg)) : undefined; }
  write(uid, list) { const now = this.now(), next = clone(this.t), sv = (x) => x && typeof x === 'object' ? (x['.sv'] ? now : Object.fromEntries(Object.entries(x).map(([k, y]) => [k, sv(y)]).filter(([, y]) => y != null))) : x;
    for (const [p, val] of list) { const seg = p.split('/').filter(Boolean), last = seg.pop(); let o = next; for (const k of seg) o = o[k] && typeof o[k] === 'object' ? o[k] : (o[k] = {}); const x = sv(val); if (x == null) delete o[last]; else o[last] = x; }
    const old = this.t; for (const [p] of list) { const seg = p.split('/').filter(Boolean); let n = RULES, v = {}, ok = false; const env = (i, vv) => ({ auth: uid ? { uid } : null, root: snap(old, []), data: snap(old, seg.slice(0, i)), newData: snap(next, seg.slice(0, i)), now, v: vv });
      const chk = [[RULES, {}, 0]]; seg.forEach((k, i) => { [n, v] = step(n, k, v); if (n) { chk.push([n, v, i + 1]); if (n['.write'] !== undefined && run(n['.write'], env(i + 1, v))) ok = true; } }); if (!ok) return this.no(uid, p, 'write');
      for (const [r, vv, i] of chk) if (r['.validate'] !== undefined && at(next, seg.slice(0, i)) != null && !run(r['.validate'], env(i, vv))) return this.no(uid, p, 'validate');
      const deep = (r, vv, q) => { const x = at(next, q); if (x == null || typeof x !== 'object') return true; return Object.keys(x).every((k) => { const [c, v2] = step(r, k, vv); if (!c) return true; const e = { auth: { uid }, root: snap(old, []), data: snap(old, q.concat(k)), newData: snap(next, q.concat(k)), now, v: v2 }; return (c['.validate'] === undefined || run(c['.validate'], e)) && deep(c, v2, q.concat(k)); }); };
      if (n && !deep(n, v, seg)) return this.no(uid, p, 'validate'); }
    this.t = next; this.log.push([uid, list.map(([p]) => p).join()]); return true; }
  no(uid, p, why) { this.log.push([uid, 'REFUSED ' + why + ' ' + p]); return false; }
}

/* ── a phone: the app's own functions cut out of shomer.html, and council-share.js as it is ── */
const APP = fs.readFileSync('shomer.html', 'utf8'), cut = (n) => { const m = APP.match(new RegExp('^function ' + n + '\\(.*(?:\\n(?!\\}).*)*(?:\\n\\})?', 'm')); assert(m, n); const one = m[0].split('\n')[0]; try { new vm.Script(one); return one; } catch { return m[0]; } };
const CODE = 'var _posAt=null;\n'+['_myPos','posFix','posAt','posAge','fbRlMode', 'fbRlForget', 'fbRlPoint', 'fbSosWrite', 'fbDashKey', 'fbDevTag', 'fbDashInit', 'fbDashSos', 'fbPublishSOS', 'fbResolveSOS', 'fbRestWrite', 'sosEnded', 'sosRealLive','sosStopAdd','sosStopMine','resolveSOS','resolveAs','sosZombieClose'].map(cut).join('\n')+'\n'+APP.slice(APP.indexOf('function sosStopSave('),APP.indexOf('function sosStopFlush('));
const LIST = { v: 1, councils: [{ id: 'kfar-test', name: { he: 'כפר הבדיקה', en: 'Test Village' } }, { id: 'other', name: { he: 'יישוב אחר' } }] };
function phone(db, uid, { consent = 'kfar-test', list = LIST, practice = false, review = false } = {}) {
  let off = false; const store = {}, timers = [];
  const S = { console, Promise, JSON, Math, Date, Array, Object, String, Number, RegExp, Uint8Array, Error, isFinite, isNaN, URLSearchParams, crypto: globalThis.crypto, setTimeout: (f, ms) => { const t = setTimeout(f, Math.min(ms, 60)); timers.push(t); return t; }, clearTimeout, setInterval: () => 0, location: { search: '' }, navigator: {}, document: { getElementById: () => null, querySelector: () => null }, localStorage: { getItem: (k) => store[k] ?? null, setItem: (k, v) => { store[k] = v; }, removeItem: (k) => { delete store[k]; } },
    currentLang: 'he', SS: { onboarded: true, settings: consent ? { council: { id: consent, v: 1, ts: 1 } } : {} }, saveStore() {}, SOSBUS: {}, sosStopFlush() { const q = S.SS.sosStop; if (!q) return; Promise.all((q.fks || []).map((k) => S.fbRestWrite('PATCH', 'dashfeed/' + k, { status: 'resolved' }))).then(() => { delete S.SS.sosStop; }, () => {}); }, toast() {}, fbLog() {}, renderFbStatus() {}, sosFloorValue: () => '', fbTriggerPush() {}, isReviewAccount: () => review, curSosId: null, curSosType: null, sosPhase: 'idle', userLat: null, userLng: null, _sosPractice: practice,
    fetch: async () => { if (off) throw new Error('net'); return { ok: true, json: async () => clone(list) }; },
    fbRestFetch: async (p, o = {}) => { if (off) throw new Error('net'); const m = o.method || 'GET', b = o.body === undefined ? null : JSON.parse(o.body); if (m === 'GET') { const v = db.read(uid, p); return v === undefined ? { ok: false, status: 401, json: async () => null, text: async () => '' } : { ok: true, status: 200, json: async () => v }; }
      const cur = at(db.t, p.split('/').filter(Boolean)); const w = m === 'PATCH' ? Object.entries(b).map(([k, v]) => [(p ? p + '/' : '') + k, v]) : [[p, m === 'DELETE' ? null : b]]; void cur; const ok = db.write(uid, w); return { ok, status: ok ? 200 : 401, json: async () => null, text: async () => 'Permission denied' }; } };
  S.window = S; S.FB = { uid, ready: true, _authReady: true, db: { ref: (p) => ({ update: (u) => S.fbRestFetch(p, { method: 'PATCH', body: JSON.stringify(u) }).catch(() => {}) }) } };
  vm.createContext(S); vm.runInContext("var FB_SV={'.sv':'timestamp'};\n" + CODE + '\n' + fs.readFileSync('council-share.js', 'utf8'), S);
  return { S, off: (v) => { off = v; }, gps: (lat, lng, acc, ageS = 0) => { S.userLat = lat; S.userLng = lng; S.councilFix(lat, lng, acc, Date.now() - ageS * 1000); }, load: () => S.councilLoad(),
    async sos(type = 'violence') { S.curSosId = 's' + Math.random().toString(36).slice(2, 9); S.curSosType = type; S.sosPhase = 'active'; if (!S._sosPractice) { S.SS.sosLive = { id: S.curSosId, ts: Date.now(), v: 1 }; S.fbPublishSOS(); } await tick(120); S.councilTick(); await tick(30); }, async end() { const id = S.curSosId; S.sosPhase = 'idle'; delete S.SS.sosLive; S.fbResolveSOS(id, true); S.curSosId = null; S.councilEnd(); await tick(60); S.councilTick(); await tick(30); }, async beat() { S.COUNCIL.wait = {}; S.COUNCIL.no = 0; S.councilTick(); await tick(20); }, stop: () => timers.forEach(clearTimeout) };
}
const exact = (db) => Object.values(db.t.councilsos || {}), P0 = { lat: 31.912345, lng: 35.012345 };
const say = (t) => console.log('ok', t);


export {phone,exact,ID,P0,LIST,cut,CODE,clone,APP};
