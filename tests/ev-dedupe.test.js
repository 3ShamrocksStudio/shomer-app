/* v461 event-alert dedupe (Dave, 10 Dec: the same Kfar Ruth update kept popping up).
   Run: node tests/ev-dedupe.test.js
   © 2026 3Shamrocks Studio (Dave Markovich). All rights reserved. */
const fs = require('fs');
const path = require('path');
const ED = require('../ev-dedupe.js');
let fail = 0;
function check(name, got, want) { const ok = got === want; if (!ok) fail++; console.log(ok ? 'PASS' : 'FAIL', name, '->', got, ok ? '' : '(want ' + want + ')'); }

/* a disk that survives "app restarts" (a new instance reads what the old one wrote) */
function disk() { const m = {}; return { get: k => (k in m ? m[k] : null), set: (k, v) => { m[k] = v; } }; }
const T0 = Date.parse('2026-12-10T12:00:00Z');
const seedRow = { type: 'medical', status: 'seed', at: T0 - 18 * 864e5, ts: T0, lat: 31.89, lng: 34.98,
  area: { he: 'אזור כפר רות וכפר שמואל', en: 'Kfar Rut and Kfar Shmuel area' },
  sum: { he: 'כלבה נגועה בכלבת', en: 'A dog was found to have rabies' } };
/* the same event as the database returns it: keys sorted, new ts, votes added */
const dbRow = { area: { en: 'Kfar Rut and Kfar Shmuel area', he: 'אזור כפר רות וכפר שמואל' }, at: seedRow.at, confirms: { u1: { ts: T0 + 5, w: 1 } },
  lat: 31.89, lng: 34.98, status: 'seed', sum: { en: 'A dog was found to have rabies', he: 'כלבה נגועה בכלבת' }, ts: T0 + 99999, type: 'medical' };

/* 1. same event shown, app reopened (and refreshed from the DB) -> 0 popups */
{
  const d = disk(); let pops = 0;
  if (ED.create(d).decide('rabies-1122', seedRow, T0).show) pops++;
  check('first sight pops once', pops, 1);
  pops = 0;
  for (let i = 1; i <= 10; i++) {                          /* 10 reopens, alternating seed / DB copies */
    const D = ED.create(d);
    if (D.decide('rabies-1122', i % 2 ? dbRow : seedRow, T0 + i * 60000).show) pops++;
  }
  check('same event on reopen / refresh / key order / ts / votes', pops, 0);
  check('hash ignores key order and timestamps', ED.hash(seedRow), ED.hash(dbRow));
}
/* 2. a real change -> exactly 1 popup, with the stable tag, then quiet again */
{
  const d = disk(); ED.create(d).decide('rabies-1122', seedRow, T0);
  const changed = Object.assign({}, dbRow, { status: 'resolved' });
  let pops = 0, r = null;
  for (let i = 1; i <= 4; i++) { r = ED.create(d).decide('rabies-1122', changed, T0 + i * 60000); if (r.show) { pops++; check('update is marked as update', r.upd, true); check('stable tag', r.tag, 'evnear_rabies-1122'); } }
  check('real change (resolved) pops once', pops, 1);
  const desc = Object.assign({}, changed, { sum: { he: 'עדכון', en: 'Update' } });
  check('description change pops', ED.create(d).decide('rabies-1122', desc, T0 + 9e5).show, true);
}
/* 3. dismissed / opened -> 0 popups (also after restart) */
{
  const d = disk(); let pops = 0;
  ED.create(d).ack('rabies-1122', seedRow, T0);            /* user opened the card / swiped it away */
  for (let i = 0; i < 5; i++) if (ED.create(d).decide('rabies-1122', i % 2 ? seedRow : dbRow, T0 + i * 1000).show) pops++;
  check('dismissed event', pops, 0);
}
/* 4. more than 3 updates in 30 min -> one collapsed notification, then quiet */
{
  const d = disk(), D0 = ED.create(d); D0.decide('x', { type: 'fire', sum: 'v0' }, T0);
  const shown = [];
  for (let i = 1; i <= 8; i++) { const r = ED.create(d).decide('x', { type: 'fire', sum: 'v' + i }, T0 + i * 60000); if (r.show) shown.push(r.collapsed ? 'C' : 'U'); }
  check('burst: 3 updates then one collapsed', shown.join(''), 'UUUC');
  const later = ED.create(d).decide('x', { type: 'fire', sum: 'late' }, T0 + 2 * 3600000);
  check('after the window, a real change notifies again', later.show && !later.collapsed, true);
}
/* 5. storage that throws -> memory fallback, no crash, still no repeats */
{
  const bad = { get() { throw new Error('blocked'); }, set() { throw new Error('blocked'); } };
  const D = ED.create(bad);
  check('blocked storage: first', D.decide('y', seedRow, T0).show, true);
  check('blocked storage: repeat', D.decide('y', dbRow, T0 + 1).show, false);
}

/* 6. the real path: events-preview.js pingNear, seed copy then DB copy, across a restart */
{
  const src = fs.readFileSync(path.join(__dirname, '..', 'events-preview.js'), 'utf8');
  const store = {};
  const notes = [];
  function boot() {
    const g = {};
    g.window = g; g.EvDedupe = ED;
    g.localStorage = { getItem: k => (k in store ? store[k] : null), setItem: (k, v) => { store[k] = String(v); }, removeItem: k => { delete store[k]; } };
    g.document = { hidden: false, getElementById: () => null, createElement: () => ({ style: {} }), head: { appendChild() {} }, body: { appendChild() {}, classList: { add() {}, remove() {} } }, addEventListener() {} };
    g.MAP = { on() {}, removeLayer() {}, getZoom: () => 12 };
    g.L = { divIcon: () => ({}), marker: () => ({ addTo() { return this; }, on() {}, setIcon() {}, setLatLng() {} }), DomEvent: { stopPropagation() {} } };
    g.fetch = () => Promise.resolve({ ok: false });
    g.FB = { uid: null }; g.currentLang = 'he'; g.SS = { settings: { radius: 5 } };
    g._myPos = () => ({ lat: 31.898, lng: 35.01 });        /* Modi'in, ~3 km away */
    g.distMeters = (a, b, c, d) => Math.hypot((a - c) * 111000, (b - d) * 94000);
    g.pushNotifyQuiet = (t, b, tag, more) => notes.push(tag);
    g.Date = Date;
    const fn = new Function('window', 'localStorage', 'document', 'MAP', 'fetch', 'FB', 'currentLang', 'SS', '_myPos', 'distMeters', 'pushNotifyQuiet', 'setInterval', 'setTimeout', 'EvDedupe',
      src + '\n;return window.EVP;');
    const EVP = fn(g, g.localStorage, g.document, g.MAP, g.fetch, g.FB, g.currentLang, g.SS, g._myPos, g.distMeters, g.pushNotifyQuiet, () => 0, () => 0, ED);
    return EVP;
  }
  const now = Date.now();
  const s1 = Object.assign({}, seedRow, { sid: 'rabies-1122', at: now - 2 * 864e5, pub: now - 2 * 864e5 });
  const s2 = Object.assign({}, dbRow, { sid: 'rabies-1122', at: s1.at, pub: s1.pub });
  let EVP = boot();
  EVP.items = { k1: s1 }; EVP.order = ['k1']; EVP.pingNear();
  check('pingNear: new event pings once', notes.length, 1);
  EVP.items = { k1: s2 }; EVP.pingNear(); EVP.items = { k1: s1 }; EVP.pingNear();
  EVP = boot(); EVP.items = { k1: s2 }; EVP.order = ['k1']; EVP.pingNear();   /* app restart */
  check('pingNear: refresh / reorder / restart -> no repeat', notes.length, 1);
  EVP.items = { k1: Object.assign({}, s2, { status: 'resolved' }) }; EVP.pingNear(); EVP.pingNear();
  check('pingNear: resolve -> exactly one more', notes.length, 2);
  check('pingNear: stable tag', notes[1], 'evnear_rabies-1122');
  EVP.items = { k2: Object.assign({}, s1, { sid: 'n2', sum: 'other' }) }; EVP.order = ['k2']; EVP.seen('k2'); EVP.pingNear();
  check('pingNear: opened / dismissed event -> 0', notes.length, 2);
}

console.log(fail ? 'FAILED ' + fail : 'ALL PASS');
if (fail) process.exitCode = 1;
