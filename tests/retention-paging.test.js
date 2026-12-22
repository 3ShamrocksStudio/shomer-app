/* readPaged (functions/retention.js) against a fake that behaves like an RTDB ordered query:
   orderByChild('ts') + startAt(ts, key) + limitToFirst(n), results in query order via forEach.
   Run: node tests/retention-paging.test.js   (exit 0 = pass)
   (c) 2026 3Shamrocks Studio (Dave Markovich). All rights reserved. */
'use strict';
const assert = require('assert');
const {readPaged} = require('../functions/retention');
const rows = {};
for (let i = 0; i < 1234; i++) rows['hb_' + (1e6 - i)] = {ts: 1000 + Math.floor(i / 7), type: 'presence'};   // shared ts values
rows.noTs = {type: 'unknown'};
let reads = 0;
function order(a, b) {   // Firebase order: missing ts first, then by ts, then by key
  const ta = rows[a].ts, tb = rows[b].ts;
  if (ta === undefined && tb !== undefined) return -1;
  if (tb === undefined && ta !== undefined) return 1;
  if (ta !== tb) return ta < tb ? -1 : 1;
  return a < b ? -1 : a > b ? 1 : 0;
}
const db = {ref: () => ({
  orderByChild() {
    let st = null;
    const q = {
      startAt(ts, key) { st = {ts, key}; return q; },
      limitToFirst(n) { return {get: async () => {
        reads++;
        let ks = Object.keys(rows).sort(order);
        if (st) ks = ks.filter((k) => { const t = rows[k].ts; return t === undefined ? false : (t > st.ts || (t === st.ts && k >= st.key)); });
        ks = ks.slice(0, n);
        return {forEach: (f) => ks.forEach((k) => f({key: k, val: () => rows[k]})), val: () => { const o = {}; ks.slice().reverse().forEach((k) => { o[k] = rows[k]; }); return o; }};
      }}; }
    };
    return q;
  },
  get: async () => ({val: () => rows})
})};
(async () => {
  const out = await readPaged(db.ref('dashfeed'), 100);
  assert.strictEqual(Object.keys(out).length, Object.keys(rows).length, 'every row read once');
  assert.ok(reads >= 13 && reads <= 15, 'paged reads: ' + reads);
  console.log('retention paging: PASS', Object.keys(out).length, 'rows in', reads, 'reads');
})().catch((e) => { console.error('retention paging: FAIL', e.message); process.exit(1); });
