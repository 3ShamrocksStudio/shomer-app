/* SH✡MER privacy retention (functions/retention.js) against an in-memory fake database.
   No network, no Firebase. Run: node tests/retention.test.js   (exit 0 = pass)
   (c) 2026 3Shamrocks Studio (Dave Markovich). All rights reserved. */
'use strict';
const assert = require('assert');
const {runRetention} = require('../functions/retention');
const DAY = 864e5, NOW = 1797000000000;
const data = {
  palerts: {pa_old: {status: 'resolved', resolvedTs: NOW - 91 * DAY}, pa_open: {status: 'active', ts: NOW - 200 * DAY}},
  aeds: {a1: {lat: 1, lng: 1, by: 'u1'}, a2: {lat: 1, lng: 1}},
  rl: {u1: {sos: NOW - 100 * DAY}, u2: {sos: NOW - DAY}},
  dashfeed: {
    hb_live: {type: 'presence', ts: NOW - DAY, status: 'v2'},
    hb_stale: {type: 'presence', ts: NOW - 3 * DAY, status: 'v2'},
    hb_mark: {type: 'presence', ts: NOW - 30 * DAY, status: 'd1:abc:2026-11-12'},
    hb_markold: {type: 'presence', ts: NOW - 91 * DAY, status: 'd1:abc:2026-09-01'},
    sf_old: {type: 'unknown', ts: NOW - 91 * DAY, status: 'resolved'},
    sf_new: {type: 'unknown', ts: NOW - 10 * DAY, status: 'resolved'},
    e_named: {type: 'med', ts: NOW - DAY, by: 'someone'}
  },
  sos: {u1: {uid: 'u1', ts: NOW - 120 * DAY, resolved: true, resolvedTs: NOW - 119 * DAY}, u2: {uid: 'u2', ts: NOW - DAY, resolved: false}},
  presence: {u1: {ts: NOW - 95 * DAY}, u2: {ts: NOW}},
  events: {e1: {by: 'u1', ts: NOW - 91 * DAY}, e2: {by: 'u2', ts: NOW - DAY}},
  ping: {u1: {u2: {ts: NOW - 91 * DAY}, u3: {ts: NOW}}},
  invites: {
    gold: {fromUid: 'u1', ts: NOW - 91 * DAY}, gnew: {fromUid: 'u1', ts: NOW},
    inbox_aa: {fromUid: 'u1', ts: NOW - 100 * DAY}, sd_u1: {fromUid: 'u2', ts: NOW - 100 * DAY},
    sos_u1_ab: {fromUid: 'u1', ts: NOW - 100 * DAY}, salt_u1_u2: {fromUid: 'u1', ts: NOW - 100 * DAY}
  }
};
let applied = null;
const db = {
  ref(p) {
    return {
      get: async () => ({val: () => (p ? data[p] : data)}),
      update: async (u) => { applied = u; }
    };
  }
};
(async () => {
  const out = await runRetention(db, NOW);
  const del = Object.keys(applied).filter((k) => applied[k] === null).sort();
  const want = ['dashfeed/e_named', 'dashfeed/hb_markold', 'dashfeed/hb_stale', 'dashfeed/sf_old', 'dashown/pa_old',
    'events/e1', 'invites/gold', 'invites/inbox_aa', 'invites/sd_u1', 'palerts/pa_old', 'ping/u1/u2',
    'presence/u1', 'rl/u1', 'sos/u1', 'aeds/a1/by'].sort();
  assert.deepStrictEqual(del, want, 'deleted set\n got  ' + del.join(',') + '\n want ' + want.join(','));
  assert.strictEqual(applied['dashown/aed_a1'], 'u1');
  for (const keep of ['dashfeed/hb_live', 'dashfeed/hb_mark', 'dashfeed/sf_new', 'palerts/pa_open', 'sos/u2', 'invites/sos_u1_ab', 'invites/salt_u1_u2', 'invites/gnew'])
    assert.ok(!(keep in applied), keep + ' must be kept');
  assert.strictEqual(out.feedDeleted, 4);
  console.log('retention: PASS', JSON.stringify(out));
})().catch((e) => { console.error('retention: FAIL', e.message); process.exit(1); });
