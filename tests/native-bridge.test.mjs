// node tests/native-bridge.test.mjs   What Android shows while the location runs during an SOS: never who got it, and nothing about a silent SOS.
// © 2026 3Shamrocks Studio (Dave Markovich). All rights reserved.
import assert from 'node:assert/strict'; import fs from 'node:fs'; import vm from 'node:vm';
for (const lang of ['he', 'en', 'ar']) for (const silent of [false, true]) {
  let opt = null, cb = null, toasts = 0, fixes = [], times = [];
  const S = { console, setInterval() { return 1; }, clearInterval() {}, setTimeout, navigator: {}, document: { addEventListener() {}, readyState: 'complete' }, addEventListener() {}, currentLang: lang, sosPhase: 'active', isReviewAccount: () => false, userLat: 0, userLng: 0, _sosSilent: silent, toast() { toasts++; }, sosMaybeResendPos() {}, floorFix: (...a) => fixes.push(a), posFix: (t) => times.push(t),
    Capacitor: { isNativePlatform: () => true, getPlatform: () => 'android', Plugins: { BackgroundGeolocation: { addWatcher(o, f) { opt = o; cb = f; return Promise.resolve('w'); }, removeWatcher() { return Promise.resolve(); } } }, registerPlugin() { return S.Capacitor.Plugins.BackgroundGeolocation; } } };
  S.window = S; vm.createContext(S); vm.runInContext(fs.readFileSync('native-bridge.js', 'utf8'), S);
  S.nativeSosTrackStart(); assert(opt, 'the location starts'); const t = opt.backgroundTitle + ' ' + opt.backgroundMessage;
  assert(!/SHOMERs|שומרים|حُرّاس/.test(t), t); assert.equal(/SOS/.test(t), !silent, t); cb(null, { code: 'NOT_AUTHORIZED' }); assert.equal(toasts, silent ? 0 : 1); cb({ latitude: 31.9, longitude: 35, accuracy: 9, time: 5 }); assert.deepEqual(fixes, [[31.9, 35, 9, 5]]); assert.deepEqual(times, [5], 'the time the place was measured goes with it'); console.log('ok', lang, silent ? 'silent' : 'loud', '|', t);
}
console.log('ALL OK');
