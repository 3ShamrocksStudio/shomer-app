/* Unit tests for the place of a live SOS behind the lock: the rules of SosTrackService (SosPlaceRule.java) on a plain JVM, and the page's side
   (native-bridge.js) against a made-up phone part that is slow, refuses, or answers late.
   Run:  node tests/sos-place.test.js   (exit 0 = all pass, needs a JDK)
   (c) 2027 3Shamrocks Studio (Dave Markovich). All rights reserved. */
'use strict';
const fs = require('fs'), path = require('path'), os = require('os'), cp = require('child_process'), vm = require('vm');
const ROOT = path.join(__dirname, '..'), J = 'native/shomer-android/android/app/src/main/java/il/co/shomerapp/';
let bad = 0; const ck = (n, ok, x) => { if (!ok) bad++; console.log((ok ? 'PASS ' : 'FAIL ') + n + (ok || x === undefined ? '' : '  ' + JSON.stringify(x))); };

/* ── 1. the rules, compiled from the code that ships ── */
const d = fs.mkdtempSync(path.join(os.tmpdir(), 'sp-'));
const C = [
  ['better(-1,-1,5,-1)', true, 'the first place counts'], ['better(1000,10,900,5)', false, 'an older place never replaces a newer one'],
  ['better(1000,10,5000,900)', false, 'a weak place right after a good one is ignored'], ['better(1000,10,21500,900)', true, 'after 20 seconds the weak one counts: never stuck on an old spot'],
  ['better(1000,10,5000,45)', true, 'almost as good counts'], ['better(1000,10,5000,-1)', false, 'without an accuracy right after a good one: ignored'], ['better(1000,-1,2000,-1)', true, 'two without an accuracy: the newer one'],
  ['due(1000000,5000,0,true,0,5,0)', false, "the page's own alert goes first"], ['due(1000000,12000,0,true,0,5,0)', true, 'then the first place'],
  ['due(1000000,60000,995000,true,500,5,5)', false, 'not more often than every 10 seconds'], ['due(1000000,60000,990000,true,20,5,5)', true, 'moved 20 m: after 10 seconds'],
  ['due(1000000,60000,980000,true,5,5,5)', false, 'hardly moved: not yet'], ['due(1000000,60000,940000,true,0,5,5)', true, 'standing still, freshly measured: every minute'],
  ['due(1000000,60000,985000,true,0,8,40)', true, 'a much better place goes out at once'], ['due(1000000,60000,900000,false,0,5,5)', false, 'no new place: not every minute'],
  ['due(1000000,60000,760000,false,0,5,5)', true, 'no new place: every 4 minutes, with its own time'], ['due(1000000,60000,2000000,true,0,5,5)', true, 'the clock was set back: goes on'],
  ['verdict("s1",100,"s1",200,false)', 1, 'my SOS, live'], ['verdict("s1",100,"s1",200,true)', -1, 'my SOS was stopped'], ['verdict("s1",100000,"s0",50000,true)', 0, 'the one before, closed: mine is not written yet'],
  ['verdict("s1",100000,"s0",50000,false)', 0, 'the one before, never closed: mine is not written yet'], ['verdict("s1",100000,"s2",170000,false)', -2, 'a newer SOS has taken over'], ['verdict("s1",100000,"s2",170000,true)', 0, 'a newer one that is over says nothing about mine']];
fs.writeFileSync(d + '/T.java', 'package il.co.shomerapp; public class T { public static void main(String[] a) throws Exception { java.util.Locale.setDefault(new java.util.Locale("ar","EG"));\n' + C.map(c => `System.out.println(SosPlaceRule.${c[0].replace(/\((-?\d+),(-?\d+),(-?\d+),(-?\d+)\)/, '($1L,$2f,$3L,$4f)').replace(/^due\((\d+),(\d+),(\d+),(\w+),(\d+),(\d+),(\d+)\)/, 'due($1L,$2L,$3L,$4,$5f,$6f,$7f)').replace(/^verdict\("(\w+)",(\d+),"(\w+)",(\d+),/, 'verdict("$1",$2L,"$3",$4L,')});`).join('\n')
  + '\nSystem.setOut(new java.io.PrintStream(System.out,true,"UTF-8")); System.out.println(SosPlaceRule.pack("דני | כהן-לוי הארוך",31.9000049,-35.0123456,"abcdefgh",7)); System.out.println(SosPlaceRule.pack(null,-89.123456,-179.123456,"abcdefgh",999999)); } }');
cp.execFileSync('javac', ['-encoding', 'UTF-8', '-d', d, path.join(ROOT, J, 'SosPlaceRule.java'), d + '/T.java']);
const out = cp.execFileSync('java', ['-cp', d, 'il.co.shomerapp.T'], { encoding: 'utf8' }).trim().split('\n');
C.forEach((c, i) => ck('rule: ' + c[2], out[i] === String(c[1]), [c[0], out[i]]));
ck('the record: 12 letters of the name, 4 decimals, plain digits on an Arabic phone', out[C.length] === '1|דני   כהן-לו|31.9000|-35.0123|abcdefgh|7', out[C.length]);
ck('the record: never longer than 60 characters', out[C.length + 1].length <= 60 && out[C.length + 1] === '1||-89.1235|-179.1235|abcdefgh|999999', out[C.length + 1]);

/* ── 2. the page's side ── */
const wait = ms => new Promise(r => setTimeout(r, ms));
function page(o = {}) {
  const log = [], N = { on: false, sid: null, ended: {}, place: null, sent: 0 };
  const P = { calls: log,
    sosTrackStart: async s => { log.push(['start', s.sid, !!s.council]); await wait(o.startMs || 1); if (o.refuse || N.ended[s.sid]) return { on: false }; N.on = true; N.sid = s.sid; N.s = s; return { on: true }; },
    sosTrackStop: async s => { log.push(['stop', s && s.sid]); if (s && s.sid) N.ended[s.sid] = 1; if (N.sid) N.ended[N.sid] = 1; N.on = false; N.sid = null; await wait(o.stopMs || 1); return { late: !!o.late }; },
    sosTrackState: async () => { if (o.stateHang) await wait(1e6); return Object.assign({ on: N.on, sid: N.sid, sent: N.sent }, N.place || {}); }, sosTrackQuiet: async () => { log.push(['quiet']); }, addListener: (n, f) => { N.nudge = f; return Promise.resolve(); } };
  const bg = []; const iv = [];
  const S = { console, setTimeout, clearTimeout, setInterval: (f, ms) => { iv.push([f, ms]); return iv.length; }, clearInterval() {}, document: { hidden: false, addEventListener() {} }, addEventListener() {}, navigator: {}, currentLang: 'he', sosPhase: 'idle', curSosId: null, SS: { user: { name: 'דנה' } }, SOSBUS: {},
    FB: { _authReady: true, uid: 'u123456789012345678901', authUser: { refreshToken: 'rt' } }, SHOMER_FB: { apiKey: 'k', databaseURL: 'db' }, isReviewAccount: () => !!o.review, invName: () => '', sosSalt: () => 'salt', sosChan: (u, s) => 'sos_' + u.slice(0, 20) + '_' + s, cut: (s, n) => String(s).slice(0, n), uidTag: u => u.slice(0, 8),
    userLat: 1, userLng: 1, pt: 1000, posAt: () => S.pt, posFix: t => { S.pt = t; }, moveUserDot() {}, sosRealLive: () => !!(S.SS.sosLive && S.sosPhase === 'active'), sosStopAdd: x => log.push(['take back', x.ids[0]]), sosStopFlush() {}, sosReassert: () => log.push(['say again']), sosMaybeResendPos: () => log.push(['page sends']), councilNative: () => o.council ? { k: 'x' } : null,
    Capacitor: { isNativePlatform: () => true, PluginHeaders: [{ name: 'ShomerNative', methods: o.old ? [{ name: 'beat' }] : ['sosTrackStart', 'sosTrackStop', 'sosTrackState', 'sosTrackQuiet'].map(name => ({ name })) }], Plugins: { ShomerNative: P, BackgroundGeolocation: { addWatcher: async () => { bg.push(1); return 'w'; }, removeWatcher: async () => { bg.push(0); } } } } };
  S.window = S; vm.createContext(S); vm.runInContext(fs.readFileSync(path.join(ROOT, 'native-bridge.js'), 'utf8'), S);
  S.N = N; S.log = log; S.bg = bg; S.tick = async (n = 1, ms) => { for (let i = 0; i < n; i++) { iv.filter(x => !ms || x[1] === ms).forEach(x => x[0]()); await wait(12); } };
  S.sos = id => { S.sosPhase = 'active'; S.nativeSosTrackStart(); S.curSosId = id; S.SS.sosLive = { id, ts: Date.now() }; }; S.stop = () => { delete S.SS.sosLive; S.sosPhase = 'idle'; S.nativeSosTrackStop(); };
  return S;
}
(async () => {
  let s = page(); await s.tick(3); ck('no SOS: the phone part is never called', s.log.length === 0, s.log);
  s.sos('s1700000000001'); await wait(20); ck('an SOS starts it, with the start time from its own name', s.N.on && s.N.s.t0 === 1700000000001 && s.N.s.chan === 'sos_u1234567890123456789_salt' && s.N.s.name === 'דנה', s.N.s);
  ck('the older location plugin is not used beside it', s.bg.length === 0); await s.tick(4, 4000); ck('nothing changed: not handed over again', s.log.filter(x => x[0] === 'start').length === 1, s.log);
  s.SS.sosLive.ts = Date.now() + 5; await s.tick(1, 4000); ck('a re-send of the SOS does not move its start', s.N.s.t0 === 1700000000001);
  s.N.place = { lat: 31.5, lng: 35.5, acc: 9, t: 5000 }; await s.nativeSosLatest(); ck('a newer place comes into the page', s.userLat === 31.5 && s.pt === 5000, [s.userLat, s.pt]); s.N.place = { lat: 30, lng: 30, t: 4000 }; await s.nativeSosLatest(); ck('an older one does not', s.userLat === 31.5);
  ck('a late answer of the browser does not push the pin back', s.nativeSosOlder(3000) && !s.nativeSosOlder(5000) && !s.nativeSosOlder(undefined)); s.N.place = { lat: 32, lng: 35, t: 6000 }; s.N.sent = Date.now(); s.N.nudge(); await wait(20); ck('a nudge brings the place; the phone part sends, the page does not', s.userLat === 32 && !s.log.some(x => x[0] === 'page sends'));
  s.stop(); await wait(20); ck('Stop ends it', !s.N.on && s.log.some(x => x[0] === 'stop' && x[1] === 's1700000000001'), s.log); const n = s.log.length; await s.tick(5); ck('and it stays ended', !s.N.on && s.log.length === n, s.log.slice(n)); ck('after the end the browser places count as before', !s.nativeSosOlder(1));
  s = page({ startMs: 40 }); s.sos('s1700000000002'); await wait(5); s.stop(); await wait(120); await s.tick(3); ck('stopped while it was still starting: it does not stay on', !s.N.on, s.log);
  for (const k of [1, 15, 39, 41, 60]) { s = page({ startMs: 40, stopMs: 30 }); s.sos('s17000000000' + (10 + k)); await wait(k); s.stop(); await wait(150); await s.tick(2); ck(`stopped ${k} ms after the start: off`, !s.N.on, s.log); }
  s = page({ late: true }); s.sos('s1700000000003'); await wait(20); s.stop(); await wait(20); ck('a place that landed after Stop is taken back', s.log.some(x => x[0] === 'take back' && x[1] === 's1700000000003'), s.log);
  s = page({ late: true }); s.sos('s1700000000004'); await wait(20); s.stop(); s.sos('s1700000000005'); await wait(30); await s.tick(2); ck('a new SOS right after Stop: the new one is followed and said again, not taken back', s.N.on && s.N.sid === 's1700000000005' && !s.log.some(x => x[0] === 'take back') && s.log.some(x => x[0] === 'say again'), s.log);
  s = page({ refuse: true }); s.sos('s1700000000006'); await wait(20); s.document.hidden = true; await s.tick(5, 4000); let c = s.log.filter(x => x[0] === 'start').length; ck('refused behind the lock: not asked again and again', c === 1, s.log); s.document.hidden = false; await s.tick(1, 4000); ck('asked again once SHOMER is on the screen', s.log.filter(x => x[0] === 'start').length === c + 1);
  s = page({ review: true }); s.sosPhase = 'active'; s._sosPractice = true; s.curSosId = 's1700000000007'; await s.tick(4, 4000); ck('a practice, and the review account: nothing starts, and a countdown of the phone is told once that it was a practice', !s.log.some(x => x[0] === 'start') && s.log.filter(x => x[0] === 'stop').length === 1, s.log);
  s = page(); s.sos('s1700000000008'); await wait(20); s._sosPractice = true; await s.tick(3, 4000); ck('a practice while a real SOS waits behind it: the real one is still followed', s.N.on && s.N.sid === 's1700000000008', s.log);
  s = page(); s.N.on = true; s.N.sid = 's1600000000000'; await s.tick(1, 10000); ck('after a reload: not stopped at the first look', s.N.on); await s.tick(2, 10000); ck('after a reload without that SOS: stopped', !s.N.on, s.log);
  s = page(); s.N.on = true; s.N.sid = null; await s.tick(4, 10000); ck('a countdown that has just ended and is not handed over yet is left alone', s.N.on, s.log);
  s = page({ council: true }); s.sos('s1700000000009'); await wait(20); ck('with consent: the key of the council goes along', s.N.s.council); s.councilNative = () => null; s.nativeSosSync(); await wait(20); ck('consent taken back in the middle: at once without it', s.N.on && !s.N.s.council, s.log); await s.nativeSosQuiet(); ck('and the point is deleted only after the last write has landed', s.log[s.log.length - 1][0] === 'quiet');
  s = page({ stateHang: true }); s.sos('s1700000000011'); await wait(20); const t = Date.now(); await s.nativeSosLatest(); ck('a phone part that does not answer holds nothing up for more than 1.5 seconds', Date.now() - t < 1700, Date.now() - t);
  s = page(); s.SOSBUS.hbOff = true; s.sos('s1700000000012'); await s.tick(2, 4000); ck('an old SOS that was reopened waits for "I still need help"', !s.N.on); s.SOSBUS.hbOff = false; await s.tick(1, 4000); ck('then it is followed', s.N.on);
  s = page(); s.SOSBUS.hbOff = true; s.N.on = true; s.N.sid = 's1700000000014'; s.sos('s1700000000014'); await wait(20); s.stop(); await wait(20); ck('an old SOS that the phone part still follows: Stop ends it at once, also without "I still need help"', !s.N.on && s.log.some(x => x[0] === 'stop' && x[1] === 's1700000000014'), s.log);
  s = page(); s.sos('s1700000000015'); await wait(20); s.pt = Date.now() + 36e5; ck("the phone's clock was set back: the pin is not frozen", !s.nativeSosOlder(Date.now())); s.N.place = { lat: 33, lng: 35, t: Date.now() }; await s.nativeSosLatest(); ck('and the newest place of the phone part comes in', s.userLat === 33);
  s = page(); s.sos('s1700000000016'); await wait(20); s.N.place = { lat: 32, lng: 35, t: 9000 }; s.N.sent = Date.now(); s.FB._sosNeedsLoc = true; s.N.nudge(); await wait(20); ck('an SOS that began without a place: with the first place the page writes its record', s.log.some(x => x[0] === 'page sends'), s.log);
  s = page(); s.SS.sosLive = { id: 's1700000000017', ts: 1 }; await s.tick(2, 4000); ck('an old SOS after a restart, before the page has looked at it: nothing starts', !s.N.on && !s.log.some(x => x[0] === 'start'), s.log); s.SOSBUS.hbOff = true; s.sosPhase = 'active'; s.curSosId = 's1700000000017'; s.nativeSosTrackStart(); await wait(20); await s.tick(2, 4000); ck('and it still waits for "I still need help"', !s.N.on, s.log);
  s = page(); s.FB._authReady = false; s.sos('s1700000000018'); await wait(20); ck('no connection to sign in yet: only the name of the SOS goes along, so the phone part waits', s.log.some(x => x[0] === 'start' && x[1] === 's1700000000018') && !s.N.s.uid, s.N.s); s.FB._authReady = true; await s.tick(1, 4000); ck('then it is handed over', s.N.s.uid && s.N.sid === 's1700000000018', s.N.s);
  s = page({ old: true }); s.sos('s1700000000013'); await wait(20); ck('an older app: the plugin as before, and none of this', s.bg.length === 1 && s.log.length === 0 && !s.nativeSosLatest && !s.nativeSosTracking, [s.bg, s.log]);
  console.log(bad ? bad + ' FAILED' : 'ALL OK'); process.exit(bad ? 1 : 0);
})();
