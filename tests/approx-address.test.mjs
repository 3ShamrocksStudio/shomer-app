// JSDOM_DIR=… node tests/approx-address.test.mjs [older dashboard.html]
// A rounded point must never become a street and a house number, anywhere on the board.
import assert from 'node:assert/strict'; import { board, tick } from './board-dom.mjs';
const now = Date.now(), user = { email: 'a@b', app_metadata: { approved: true }, user_metadata: { org: 'מועצה', territory: 'מודיעין-מכבים-רעות' } };
const feed = { sf_a: { type: 'sos', lat: 31.9, lng: 35.01, ts: now - 6e4, status: 'active' }, e_b: { type: 'fire', lat: 31.91, lng: 35.02, ts: now - 9e5, status: 'active' } };
const geo = () => ({ address: { road: 'נחלת בנימין', house_number: '17', neighbourhood: 'מרכז', city: 'מודיעין-מכבים-רעות' } }), STREET = /נחלת בנימין|\b17\b(?!:)|מרכז ·/;
const html = process.argv[2] || 'dashboard.html', copied = [];
const b = await board({ html, user, answer: () => feed, geo }); assert.deepEqual(b.errors, []);
b.w.navigator.clipboard = { writeText: async (t) => { copied.push(t); } };
const strip = b.text('#ls-addr-txt'); assert(!STREET.test(strip) && /משוער/.test(strip) && /מודיעין/.test(strip), strip); console.log('ok the alarm strip:', strip);
for (const id of ['sf_a', 'e_b']) { b.w.eval(`openResponse('${id}')`); await tick(150); const t = b.text('#resp-addr'); assert(!STREET.test(t) && /זו לא כתובת/.test(t), t); assert(!/35\.0[12]\d/.test(b.text('#resp').slice(0, 400))); }
console.log('ok the event window, SOS and report:', b.text('#resp-addr'));
b.w.eval("openResponse('sf_a')"); await tick(150);
assert.equal(b.w.eval("_approxC.getRadius()"), 750); assert.equal(b.w.eval('MAP.getZoom()') <= 14, true); console.log('ok the map draws the whole area');
b.w.eval("respShareLoc(31.9,35.01,'sf_a')"); await tick(50); const share = b.text('.shr-loc'); assert(!STREET.test(share) && /31\.90, 35\.01/.test(share) && /משוער/.test(share), share); b.w.eval('closeShare()'); console.log('ok the share window:', share);
[...b.w.document.querySelectorAll('#resp .fl-b2')].find((x) => /העתקת/.test(x.textContent)).click(); await tick(); assert(/משוער/.test(copied[0]) && !STREET.test(copied[0])); console.log('ok what is copied says it is approximate');
assert(b.log.filter((u) => /reverse/.test(u)).every((u) => /zoom=14/.test(u) && /lat=\d+\.\d\d&lon=\d+\.\d\d&/.test(u))); console.log('ok the address service is asked for a town, never for a street');
b.w.eval('closeResponse(true)'); await tick(500); assert.equal(b.w.eval('window._approxC'), null); assert.equal(b.w.document.getElementById('resp'), null); assert.deepEqual(b.errors, []); b.w.close(); console.log('ok closing clears the map, no errors');
const d = await board({ html, user, answer: () => feed, geo: null }); assert(/משוער/.test(d.text('#ls-addr-txt'))); d.w.eval("openResponse('sf_a')"); await tick(150); assert(/אזור משוער/.test(d.text('#resp-addr'))); d.w.close(); console.log('ok address service down: still says approximate');
process.exit(0);
