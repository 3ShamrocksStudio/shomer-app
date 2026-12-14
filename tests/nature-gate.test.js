/* © 2026 3Shamrocks Studio (Dave Markovich). All rights reserved.
   SH✡MER Nature layer in the app (branch nature-app-1214): everything new sits behind ONE switch,
   natureOn() = founder's own verified phone, or a staging preview build. For every other user the
   app must behave exactly as before. Run: node --test tests/nature-gate.test.js */
'use strict';
const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const app = fs.readFileSync(path.join(__dirname, '..', 'shomer.html'), 'utf8');

function body(name) {
  const i = app.indexOf('function ' + name + '(');
  assert.ok(i >= 0, name + ' exists');
  const j = app.indexOf('{', i);
  return app.slice(j + 1, j + 400);
}
function lineWith(snippet) {
  const ls = app.split('\n').filter(l => l.includes(snippet));
  assert.equal(ls.length, 1, 'exactly one line has: ' + snippet);
  return ls[0];
}

test('natureOn: founder with a verified phone, or a preview build, nobody else', () => {
  const src = app.match(/function natureOn\(\)\{[^\n]*\}/)[0];
  const run = (ctx) => vm.runInNewContext(src + ';natureOn()', ctx);
  const ver = {security: {phoneVerified: true}};
  assert.equal(run({window: {}, SS: ver, isFounder: () => false}), false, 'ordinary user');
  assert.equal(run({window: {}, SS: ver, isFounder: () => true}), true, 'founder, verified');
  assert.equal(run({window: {}, SS: {security: {}}, isFounder: () => true}), false, 'founder number, not verified');
  assert.equal(run({window: {}, SS: {}, isFounder: () => true}), false, 'no security record');
  assert.equal(run({window: {SHOMER_PREVIEW: true}, SS: {}, isFounder: () => false}), true, 'preview build');
  assert.equal(run({window: {SHOMER_PREVIEW: 'true'}, SS: ver, isFounder: () => false}), false, 'only the boolean true opens preview');
  assert.equal(run({window: {}, SS: ver, isFounder: () => { throw new Error('x'); }}), false, 'errors fail closed');
});

test('every Nature entry point checks the gate first', () => {
  for (const f of ['openNatureReport', 'openMyNatureReports', 'sosApplyLayerNotice'])
    assert.match(body(f), /^\s*if\(!natureOn\(\)\) return;/, f);
  assert.match(body('natRoutingLoad'), /!natureOn\(\)/, 'routing file is fetched only behind the gate');
});

test('no static load of layer-routing.js: no extra request for other users', () => {
  assert.doesNotMatch(app, /<script[^>]+src=["']?layer-routing/);
});

test('every new write and option in the shared SOS / report code is gated', () => {
  for (const s of [
    "_rec.layer=curSosLayer",                    // sos/<uid> record
    "_su.layer=curSosLayer",                     // sos/<uid> type update
    "'dashfeed/'+FB._sosFeedKey,{type:",         // dashboard SOS row re-mark
    "w.innerHTML+=natSosTypeButtons()",          // SOS type bar options
    "curSosLayer=sosRoute(t).layer",             // SOS re-route
    "sosApplyLayerNotice(puid,r.layer,r.type)",  // receiver card notice
    "id=\"rep-nat-open\"",                       // quiet link in the report sheet
    "if(!natureOn()) scheduleSosFallback()",     // simulated responder stays for everyone else
    "var _nat=!!(opts&&opts.origin==='nature'&&natureOn())" // report path
  ]) assert.match(lineWith(s), /natureOn\(\)/, s);
  assert.equal((app.match(/if\(s\.layer==='nature'&&natureOn\(\)\) label=/g) || []).length, 2, 'receiver labels');
});

test('the person SOS type list is unchanged', () => {
  assert.ok(app.includes("const SOS_TYPES=[['viol','fist'],['med','medcross'],['sex','hand'],['stalk','eye'],['theft','unlock'],['new','clipboard']];"));
});

test('Nature types use the app pin system: a TYPES entry and an existing glyph each', () => {
  const tb = app.match(/const TYPES=\{([\s\S]*?)\n\};/)[1];
  const nat = app.match(/EVT\.NATURE=\{([\s\S]*?)\n\};/)[1].match(/^\s*(\w+):/gm).map(x => x.trim().slice(0, -1));
  for (const k of nat.concat(['animal', 'envhaz', 'wildfire'])) {
    const m = tb.match(new RegExp('^\\s*' + k + ':\\{[^\\n]*?color:\'(#[0-9A-F]{6})\'[^\\n]*?icon:\'(\\w+)\'', 'm'));
    assert.ok(m, k + ' in TYPES');
    assert.ok(app.includes('<symbol id="i-' + m[2] + '"'), k + ' glyph i-' + m[2]);
  }
});

test('the receiver notice never silences my own SOS siren', () => {
  const i = app.indexOf('function sosApplyLayerNotice(');
  const b = app.slice(i, app.indexOf('\nfunction ', i + 10));
  assert.match(b, /!\(typeof sosActive!=='undefined'&&sosActive\)&&typeof stopAlarm==='function'\) stopAlarm\(\)/);
});
