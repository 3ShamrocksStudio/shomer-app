/* Unit tests for SH✡MER v459: every in-app SOS button press on app 459+ opens the native countdown
   screen and starts NO web countdown; when that screen runs out ('button') the SOS goes out at once.
   Older apps, practice and the review account keep the web countdown.
   The functions tested are cut from shomer.html as shipped and run with stubs.
   Run:  node tests/native-countdown.test.js   (exit 0 = all pass)
   © 2026 3Shamrocks Studio (Dave Markovich). All rights reserved. */
'use strict';
const fs = require('fs'), path = require('path'), vm = require('vm');
const html = fs.readFileSync(path.join(__dirname, '..', 'shomer.html'), 'utf8');

function cut(name) {
  const i = html.indexOf('function ' + name + '(');
  if (i < 0) throw new Error('missing ' + name);
  let d = 0, j = html.indexOf('{', i);
  for (let k = j; k < html.length; k++) {
    if (html[k] === '{') d++;
    else if (html[k] === '}' && --d === 0) return html.slice(i, k + 1);
  }
  throw new Error('unbalanced ' + name);
}
const nsos = html.slice(html.indexOf('window.__shomerNativeSOS=function'), html.indexOf('window.__shomerNativeSendNow'));

function run(o) {
  const log = [];
  const ctx = {
    window: { _volNativeVer: o.ver, _sosPractice: !!o.practice, _nativeCdFail: 0 },
    document: { body: { classList: { add() {}, remove() {}, contains() { return false; } } }, getElementById() { return null; } },
    sosPhase: 'idle', sosActive: false, dmsActive: false, curSosTrigger: 'manual', NATIVE_CD_MIN: 459,
    shomerNativePlugin: () => o.plugin === false ? null : { openSosCountdown() { log.push('native'); return o.reject ? Promise.reject(new Error('x')) : Promise.resolve(); } },
    isReviewAccount: () => !!o.review,
    popupClearLow() {}, shakeTestClose() {}, sosFloorPrepare() {}, ageAskIsOpen: () => false, ageAskHide() {},
    startSosAlarm() { log.push('siren'); }, activateSOS() { log.push('broadcast'); },
    sosIsAuto: t => t === 'shake' || t === 'dms' || t === 'volume', sosPreStart() { log.push('webpre'); },
    sosGraceStart() {}, startCountdown() { log.push('webcd'); },
    volSosFired: () => 'ok', lockSosFired: () => 'ok', shakeFired: () => 'ok', triggerSOS() {},
  };
  ctx.window.shomerNativePlugin = ctx.shomerNativePlugin;
  vm.createContext(ctx);
  vm.runInContext(cut('sosNativeCdOK') + '\n' + cut('beginSOS') + '\n' + nsos.replace('window.__shomerNativeSOS=', 'var nativeSOS=') + '\nthis.nativeSOS=nativeSOS;', ctx);
  return { ctx, log };
}

const cases = [
  ['app 459, SOS button: native screen, no web countdown, nothing sent', { ver: 459 }, c => c.ctx.beginSOS('manual'), ['native'], 'idle'],
  ['app 460, SOS button: native screen', { ver: 460 }, c => c.ctx.beginSOS('manual'), ['native'], 'idle'],
  ['app 458 (play-safe 200, Dave now): web countdown as before', { ver: 458 }, c => c.ctx.beginSOS('manual'), ['webcd'], 'countdown'],
  ['web only (no app): web countdown', { ver: 0, plugin: false }, c => c.ctx.beginSOS('manual'), ['webcd'], 'countdown'],
  ['practice SOS on 459: web practice flow (never sends)', { ver: 459, practice: true }, c => c.ctx.beginSOS('manual'), ['webcd'], 'countdown'],
  ['review account on 459: web flow', { ver: 459, review: true }, c => c.ctx.beginSOS('manual'), ['webcd'], 'countdown'],
  ['native screen ran out (button): siren and broadcast at once, no second window', { ver: 459 }, c => c.ctx.nativeSOS('button'), ['siren', 'broadcast'], 'countdown'],
  ['native screen ran out while an SOS is already active: nothing new', { ver: 459 }, c => { c.ctx.sosPhase = 'active'; return c.ctx.nativeSOS('button'); }, [], 'active'],
  ['volume (native countdown ran out, lock path): siren and broadcast at once', { ver: 459 }, c => c.ctx.beginSOS('lock'), ['siren', 'broadcast'], 'countdown'],
];

let fail = 0;
(async () => {
  for (const [name, o, act, want, phase] of cases) {
    const c = run(o);
    act(c);
    await new Promise(r => setTimeout(r, 5));
    const ok = JSON.stringify(c.log) === JSON.stringify(want) && c.ctx.sosPhase === phase;
    if (!ok) fail++;
    console.log(`${ok ? 'PASS' : 'FAIL'}  ${name}  -> ${c.log.join(',') || 'none'}, phase ${c.ctx.sosPhase}`);
  }
  /* the native call fails: fall back to the web countdown once, never lose the SOS */
  const c = run({ ver: 459, reject: true });
  c.ctx.beginSOS('manual');
  await new Promise(r => setTimeout(r, 20));
  const ok = JSON.stringify(c.log) === JSON.stringify(['native', 'webcd']) && c.ctx.sosPhase === 'countdown';
  if (!ok) fail++;
  console.log(`${ok ? 'PASS' : 'FAIL'}  native open fails: web countdown instead  -> ${c.log.join(',')}, phase ${c.ctx.sosPhase}`);
  const total = cases.length + 1;
  console.log(`${total - fail}/${total} passed`);
  process.exit(fail ? 1 : 0);
})();
