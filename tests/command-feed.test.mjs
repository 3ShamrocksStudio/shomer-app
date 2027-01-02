// node tests/command-feed.test.mjs
import assert from 'node:assert/strict';
import { areaOf, expired, forArea, km } from '../supabase/functions/command-feed/filter.mjs';
const now = Date.parse('2026-12-30T10:00:00Z'), MIN = 6e4, DAY = 864e5, C = { lat: 32, lng: 35 };
const user = (command, extra = {}) => ({ app_metadata: { approved: true, command, ...extra }, user_metadata: {} });
let n = 0; const t = (name, f) => { f(); n++; console.log('ok', name); };
const up = (d) => C.lat + d / 111.195; // d km north

t('signed up but not approved: refused', () => assert.equal(areaOf({ app_metadata: {} }, now).error, 'not_approved'));
t('approved but no area: refused', () => assert.equal(areaOf(user(undefined), now).error, 'no_area'));
t('an area or "all" the account wrote on itself is ignored', () => assert.equal(areaOf({ app_metadata: { approved: true }, user_metadata: { all: true, command: { all: true, ...C } } }, now).error, 'no_area'));
t('approved:"true" as text is not approval', () => assert.equal(areaOf({ app_metadata: { approved: 'true', command: C } }, now).error, 'not_approved'));
t('pilot over: refused', () => assert.equal(areaOf(user({ ...C, until: '2026-12-29' }), now).error, 'ended'));
t('unreadable end date: refused, not open for ever', () => assert.equal(areaOf(user({ ...C, until: 'soon' }), now).error, 'ended'));
t('broken coordinates: refused', () => { for (const c of [{}, { lat: 32 }, { lat: null, lng: 35 }, { lat: '32', lng: 35 }, { lat: NaN, lng: 35 }, { lat: 200, lng: 35 }]) assert.equal(areaOf(user(c), now).error, 'bad_area'); });
t('radius never above 18 km', () => { assert.equal(areaOf(user({ ...C, km: 500 }), now).km, 18); assert.equal(areaOf(user({ ...C, km: 5 }), now).km, 5); assert.equal(areaOf(user({ ...C, km: -1 }), now).km, 18); });

const area = areaOf(user(C), now);
const feed = {
  sf_in: { type: 'sos', lat: up(17.9), lng: 35, ts: now - MIN, status: 'active' },
  sf_out: { type: 'sos', lat: up(18.9), lng: 35, ts: now - MIN, status: 'active' },
  e_far: { type: 'violence', lat: 31.25, lng: 34.79, ts: now - 2 * DAY, status: 'resolved' },
  hb_in: { type: 'presence', lat: 32, lng: 35, ts: now - MIN, status: 'v2:aaaaaaaaaaaa' },
  hb_out: { type: 'presence', lat: 31.2, lng: 34.8, ts: now - MIN, status: 'v2:bbbbbbbbbbbb' },
  hb_out2: { type: 'presence', lat: 31.2, lng: 34.8, ts: now - 60 * MIN, status: 'd1:bbbbbbbbbbbb:2026-12-30' },
  hb_both: { type: 'presence', lat: 31.2, lng: 34.8, ts: now - 90 * MIN, status: 'd1:aaaaaaaaaaaa:2026-12-30' },
  hb_old: { type: 'presence', lat: 32, lng: 35, ts: now - MIN, status: 'online' },
  e_ancient: { type: 'sos', lat: 32, lng: 35, ts: now - 95 * DAY, status: 'active' },
  named: { type: 'sos', lat: 32, lng: 35, ts: now, status: 'active', by: 'uid123', founder: 1 },
  bad: null, bad2: { type: 'sos' },
};
const a = forArea(feed, area, now), text = JSON.stringify(a);
t('SOS at 17.9 km is there, at 18.9 km is not', () => { assert(a.rows.sf_in); assert(!a.rows.sf_out); assert(km(32, 35, up(17.9), 35) < 18); });
t('nothing of a far event but its day', () => { assert.deepEqual(a.ev, { '2026-12-30': [0, 1], '2026-12-28': [0, 1] }); assert(!/violence|31\.25|34\.79|sf_out|e_far/.test(text)); });
t('far devices: only how many, never a tag or a place', () => { assert(!/bbbb|31\.2|34\.8|hb_out/.test(text)); assert.deepEqual(a.days['2026-12-30'], [0, 1, 1]); assert.equal(a.on, 1); });
t('past days inside the area are counts too, today stays on the map', () => { const p = (d, s) => ({ type: 'presence', lat: 32, lng: 35, ts: now - d * DAY, status: s }); const x = forArea({ a: p(3, 'd1:aaaaaa:2026-12-27'), b: p(3, 'v2:aaaaaa'), c: p(3, 'v2:cccccc'), d: p(0, 'v2:dddddd') }, area, now); assert.deepEqual(Object.keys(x.rows), ['d']); assert.deepEqual(x.days['2026-12-27'], [2, 0, 0]); });
t('account ids never pass, even from an old row', () => assert(!/uid123|founder/.test(text)));
t('old, broken and unverified rows are dropped', () => { for (const k of ['hb_old', 'e_ancient', 'bad', 'bad2']) assert(!a.rows[k]); });
t('empty feed is an empty answer, not a failure', () => assert.deepEqual(forArea(null, area, now).rows, {}));
t('owner account sees all', () => assert(forArea(feed, areaOf(user({ all: true }), now), now).rows.sf_out));
t('clean-up: only what the privacy policy says', () => { const p = (ts, status) => ({ type: 'presence', lat: 32, lng: 35, ts, status });
  assert.deepEqual(expired({ live: p(now - MIN, 'v2:aa'), day: p(now - 30 * DAY, 'd1:aa:2026-11-30'), sess: p(now - 3 * DAY, 'v2:aa'), old: feed.e_ancient, by: feed.named, ok: feed.e_far }, now), ['sess', 'old', 'by']); });
console.log(n + ' passed');
