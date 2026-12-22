/* Unit tests for SH✡MER v474: the web pre-alarm (in-app shake, automatic guard) sounds like the lock-screen countdown:
   the voice once, then one soft pair of notes every second second at one level, vibration every second, and Cancel stops
   the voice. Simple mode keeps its own spoken line; without the recording the beeps start at once.
   The functions tested are cut from shomer.html as shipped and run with a fake clock and a fake audio context.
   Run:  node tests/web-prealarm.test.js   (exit 0 = all pass)
   © 2026 3Shamrocks Studio (Dave Markovich). All rights reserved. */
'use strict';
const fs = require('fs'), path = require('path'), vm = require('vm');
const ROOT = path.join(__dirname, '..');
const html = fs.readFileSync(path.join(ROOT, 'shomer.html'), 'utf8');
const a = html.indexOf('var _sosPreStep=0'), b = html.indexOf('/* A web app in the background or behind the lock screen', a);
if (a < 0 || b < 0) throw new Error('pre-alarm sound block not found');
const block = html.slice(a, b);

async function run(o) {
  const log = [], vib = []; let now = 0;
  const say = (k, v) => log.push([now / 1000, k, v]);
  class Ctx {
    constructor() { this.state = 'running'; this.destination = {}; }
    get currentTime() { return now / 1000; }
    createGain() { return { gain: { value: 1, setValueAtTime() {}, exponentialRampToValueAtTime(v) { if (v > 0.01) say('gain', v); } }, connect() {} }; }
    createOscillator() { return { frequency: { value: 0 }, connect() {}, start() { say('note', this.frequency.value); }, stop() {} }; }
    createBufferSource() { return { connect() {}, start() { say('voice', this.buffer.file); }, stop() { say('voicestop'); } }; }
    decodeAudioData(buf, ok, bad) { if (o.badFile) bad(new Error('x')); else ok({ duration: 1.4, file: buf.file }); }
  }
  const win = { AudioContext: Ctx, _sosPre: true };
  const ctx = {
    window: win, audioCtx: new Ctx(), currentLang: o.lang || 'en', simpleOn: () => !!o.simple, navigator: { vibrate: v => vib.push(v) },
    Date: { now: () => now + 1e6 }, Promise,
    fetch: f => o.offline ? Promise.reject(new Error('offline')) : Promise.resolve({ ok: true, arrayBuffer: () => Promise.resolve({ file: f, slice() { return this; } }) }),
  };
  vm.createContext(ctx); vm.runInContext(block, ctx);
  if (!o.cold) { ctx.sosPreVoiceLoad(); await new Promise(r => setTimeout(r, 5)); }
  for (let i = 0; i < 10; i++) {
    now = i * 1000;
    if (o.cancelAt === i) { win._sosPre = false; ctx.sosPreVoiceStop(); break; }
    ctx.sosPreBuzz();
  }
  return { log, vib };
}
const times = (r, k) => r.log.filter(x => x[1] === k).map(x => x[0]);
let fail = 0;
function check(name, ok, info) { if (!ok) fail++; console.log(`${ok ? 'PASS' : 'FAIL'}  ${name}  -> ${info}`); }
(async () => {
  for (const l of ['he', 'en', 'ar']) {
    const r = await run({ lang: l }), v = r.log.filter(x => x[1] === 'voice'), n = times(r, 'note');
    check(`${l}: voice once at the start, in ${l}`, v.length === 1 && v[0][0] === 0 && v[0][2] === `sound/cd_${l}.mp3`, JSON.stringify(v));
    check(`${l}: then beeps at 2, 4, 6, 8 s`, JSON.stringify(n) === '[2,2,4,4,6,6,8,8]', JSON.stringify(n));
    check(`${l}: never louder, vibration every second`, new Set(r.log.filter(x => x[1] === 'gain').map(x => x[2])).size === 1 && r.vib.length === 10, `${r.vib.length} buzzes`);
    check(`${l}: the file is in the app and in the offline list`, fs.existsSync(path.join(ROOT, `sound/cd_${l}.mp3`)) && fs.readFileSync(path.join(ROOT, 'sw.js'), 'utf8').includes(`'sound/cd_${l}.mp3'`), 'yes');
  }
  let r = await run({ lang: 'ru' }); check('another language: English voice', r.log.some(x => x[2] === 'sound/cd_en.mp3'), 'ru');
  r = await run({ simple: true }); check('Simple mode: no recording over its own spoken line', !times(r, 'voice').length && times(r, 'note').length === 10, JSON.stringify(times(r, 'note')));
  r = await run({ offline: true }); check('recording missing: beeps from the first second', !times(r, 'voice').length && times(r, 'note')[0] === 0, JSON.stringify(times(r, 'note')));
  r = await run({ cold: true }); check('recording not loaded yet: beeps from the first second', times(r, 'note')[0] === 0, JSON.stringify(times(r, 'note')));
  r = await run({ badFile: true }); check('recording damaged: beeps go on', times(r, 'note').length >= 8, JSON.stringify(times(r, 'note')));
  r = await run({ cancelAt: 1 }); check('Cancel stops the voice and every sound', times(r, 'voicestop').length === 1 && !times(r, 'note').length, JSON.stringify(r.log));
  check('Cancel and the end both stop the voice', /function sosPreHide\(\)\{\s*sosPreVoiceStop\(\);/.test(html), 'sosPreHide');
  console.log(`${fail ? 'FAIL' : 'ALL PASS'}`); process.exit(fail ? 1 : 0);
})();
