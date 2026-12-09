/* Unit tests for SH✡MER v454 lock-screen SOS: the shake-to-reveal detector (ShakeReveal.java) and the
   5-second countdown / cancel logic (SosCountdown.java). Both are compiled with javac and run on a
   plain JVM, so the code tested is the code that ships.
   Run:  node tests/lock-sos.test.js   (exit 0 = all pass, needs a JDK)
   © 2026 3Shamrocks Studio (Dave Markovich). All rights reserved. */
'use strict';
const fs = require('fs'), path = require('path'), os = require('os'), cp = require('child_process');
const ROOT = path.join(__dirname, '..');
const J = 'native/shomer-android/android/app/src/main/java/il/co/shomerapp/';
const G = 9.81;

/* ── traces: [ms, x, y, z] in m/s², gravity on z ── */
let seed = 7; const rnd = () => { seed = (seed * 1103515245 + 12345) & 0x7fffffff; return seed / 0x7fffffff - 0.5; };
function render(fn, seconds, hz) {
  const out = [], dt = 1000 / (hz || 50);
  for (let t = 0; t < seconds * 1000; t += dt) { const [x, y, z] = fn(t); out.push([Math.round(t), x + rnd() * 0.4, y + rnd() * 0.4, z + rnd() * 0.4]); }
  return out;
}
const still = t => [0, 0, G];
/* hand shake: back-and-forth along x at f Hz with peak acceleration A g, between t0 and t1 */
const shake = (f, A, t0, t1) => t => (t >= t0 && t < t1) ? [A * G * Math.sin(2 * Math.PI * f * (t - t0) / 1000), 0, G] : [0, 0, G];
/* foot strikes at f Hz with peak S g on z (gaussian pulses ~30 ms wide) + light sway */
const gait = (f, S, t0 = 0, t1 = 1e9) => t => {
  if (t < t0 || t >= t1) return [0, 0, G];
  const p = 1000 / f, ph = ((t - t0) % p), d = Math.min(ph, p - ph);
  return [0.8 * Math.sin(2 * Math.PI * f / 2 * t / 1000), 0, G + S * G * Math.exp(-((d / 30) ** 2))];
};
/* drop: still, 350 ms free fall, then impact with three bounces (3.5..6 g) 120 ms apart */
const drop = t => {
  if (t < 1000) return [0, 0, G];
  if (t < 1350) return [0, 0, 0.3];
  const k = [1350, 1470, 1590, 1710].findIndex(b => Math.abs(t - b) < 25);
  return k >= 0 ? [0, 0, (6 - k) * G] : [0, 0, G];
};
const seq = (...parts) => t => { for (const [a, b, fn] of parts) if (t >= a && t < b) return fn(t); return [0, 0, G]; };

const cases = [
  { name: 'phone lying still, 20 s', tr: render(still, 20), min: 0, max: 0 },
  { name: 'deliberate shake 3 Hz, 3.5 g, 1.5 s', tr: render(shake(3, 3.5, 1000, 2500), 5), min: 1, max: 1 },
  { name: 'deliberate shake 4 Hz, 3.0 g, 1.2 s', tr: render(shake(4, 3.0, 1000, 2200), 5), min: 1, max: 1 },
  { name: 'deliberate shake at 100 Hz sampling', tr: render(shake(3, 3.5, 1000, 2500), 5, 100), min: 1, max: 1 },
  { name: 'deliberate shake at 25 Hz sampling', tr: render(shake(3, 3.5, 1000, 2500), 5, 25), min: 1, max: 1 },
  { name: 'gentle shake 3 Hz, 2.0 g (below 2.7 g)', tr: render(shake(3, 2.0, 1000, 4000), 6), min: 0, max: 0 },
  { name: 'one jerk only (2 peaks over 2.7 g)', tr: render(shake(3, 3.5, 1000, 1000 + 333), 4), min: 0, max: 0 },
  { name: 'slow sway 1 Hz, 3.5 g (peaks 500 ms apart)', tr: render(shake(1, 3.5, 1000, 5000), 7), min: 0, max: 0 },
  { name: 'shaking for 5 s: once per 2 s at most', tr: render(shake(3, 3.5, 1000, 6000), 8), min: 1, max: 3 },
  { name: 'walking 1.8 Hz, 1.6 g strikes, 60 s', tr: render(gait(1.8, 0.6), 60), min: 0, max: 0 },
  { name: 'fast walking 2.2 Hz, 2.0 g, 60 s', tr: render(gait(2.2, 1.0), 60), min: 0, max: 0 },
  { name: 'running 2.8 Hz, 3.2 g strikes, 60 s', tr: render(gait(2.8, 2.2), 60), min: 0, max: 0 },
  { name: 'running 3.0 Hz, 4.0 g strikes, 60 s', tr: render(gait(3.0, 3.0), 60), min: 0, max: 0 },
  { name: 'sprint 3.6 Hz, 4.5 g strikes, 30 s', tr: render(gait(3.6, 3.5), 30), min: 0, max: 0 },
  { name: 'drop on the floor with bounces', tr: render(drop, 4), min: 0, max: 0 },
  { name: 'running, then a shake while still running (ignored)', tr: render(seq([0, 8000, gait(2.8, 2.2)], [8000, 9500, t => { const a = gait(2.8, 2.2)(t), b = shake(3, 3.5, 8000, 9500)(t); return [a[0] + b[0], 0, a[2]]; }]), 10), min: 0, max: 0 },
  { name: 'walking, stop, 3 s later a deliberate shake', tr: render(seq([0, 10000, gait(1.9, 0.8)], [13000, 14500, shake(3, 3.5, 13000, 14500)]), 16), min: 1, max: 1 },
];

/* countdown: length = the user's cancel window (5..15 s, default 10), then broadcast at once.
   [op, ms] scripts; expect = fired count and final state */
const cd = [
  { name: 'default 10 s: runs to 0, fires once', s: 10, ops: [['start', 0], ...[1000, 5000, 9000, 9999].map(t => ['tick', t]), ['tick', 10000], ['tick', 11000], ['tick', 12000]], fires: 1, state: 3 },
  { name: 'default 10 s: no fire at 5 s (old length)', s: 10, ops: [['start', 0], ['tick', 5000], ['tick', 7000]], fires: 0, state: 1 },
  { name: 'left() counts 10..1', s: 10, ops: [['start', 0], ['left', 0], ['left', 1], ['left', 1001], ['left', 5500], ['left', 9999], ['left', 10000]], fires: 0, state: 1, lefts: '10,10,9,5,1,0' },
  { name: 'cancel window 5 s: fires at 5 s', s: 5, ops: [['start', 0], ['tick', 4999], ['tick', 5000]], fires: 1, state: 3 },
  { name: 'cancel window 7 s: fires at 7 s', s: 7, ops: [['start', 0], ['tick', 6999], ['tick', 7000]], fires: 1, state: 3 },
  { name: 'out of range 3 s is clamped to 5 s', s: 3, ops: [['start', 0], ['tick', 3000], ['tick', 5000]], fires: 1, state: 3 },
  { name: 'out of range 30 s is clamped to 15 s', s: 30, ops: [['start', 0], ['tick', 14999], ['tick', 15000]], fires: 1, state: 3 },
  { name: 'cancel at 4.9 s (of 10): never fires', s: 10, ops: [['start', 0], ['tick', 1000], ['cancel', 4900], ['tick', 10000], ['tick', 20000]], fires: 0, state: 2, cancels: 1 },
  { name: 'cancel at 9.99 s (of 10): never fires', s: 10, ops: [['start', 0], ['cancel', 9990], ['tick', 10000]], fires: 0, state: 2, cancels: 1 },
  { name: 'cancel at 4.9 s (of 5): never fires', s: 5, ops: [['start', 0], ['cancel', 4900], ['tick', 5000]], fires: 0, state: 2, cancels: 1 },
  { name: 'cancel right away: never fires', s: 10, ops: [['start', 0], ['cancel', 0], ['tick', 10000]], fires: 0, state: 2, cancels: 1 },
  { name: 'cancel after it fired: no effect', s: 10, ops: [['start', 0], ['tick', 10000], ['cancel', 10100], ['tick', 11000]], fires: 1, state: 3, cancels: 0 },
  { name: 'late tick (phone busy): fires once', s: 10, ops: [['start', 0], ['tick', 13000], ['tick', 14000]], fires: 1, state: 3 },
  { name: 'second start ignored (button tapped twice)', s: 10, ops: [['start', 0], ['start', 3000], ['tick', 10000]], fires: 1, state: 3, starts: 1 },
  { name: 'never started: no fire', s: 10, ops: [['tick', 20000]], fires: 0, state: 0 },
  { name: 'escalation at 3 s (still pressing): fires once, now', s: 10, ops: [['start', 0], ['tick', 1000], ['now', 3000], ['tick', 10000], ['now', 11000]], fires: 1, state: 3 },
  { name: 'escalation after Cancel: nothing', s: 10, ops: [['start', 0], ['cancel', 2000], ['now', 3000], ['tick', 10000]], fires: 0, state: 2, cancels: 1 },
];

const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'locksos-'));
fs.writeFileSync(path.join(dir, 'Run.java'), `package il.co.shomerapp;
import java.io.*;
public class Run { public static void main(String[] a) throws Exception {
  BufferedReader r = new BufferedReader(new InputStreamReader(System.in)); String l; StringBuilder out = new StringBuilder();
  ShakeReveal d = null; SosCountdown c = null; int fires = 0, cancels = 0, starts = 0; StringBuilder lefts = new StringBuilder();
  while ((l = r.readLine()) != null) {
    String[] p = l.split(" ");
    switch (p[0]) {
      case "S": d = new ShakeReveal(); fires = 0; break;
      case "s": if (d.push(Long.parseLong(p[1]), Double.parseDouble(p[2]), Double.parseDouble(p[3]), Double.parseDouble(p[4]))) fires++; break;
      case "SE": out.append(fires).append('\\n'); break;
      case "C": c = new SosCountdown(Integer.parseInt(p[1])); fires = 0; cancels = 0; starts = 0; lefts.setLength(0); break;
      case "start": if (c.start(Long.parseLong(p[1]))) starts++; break;
      case "tick": if (c.tick(Long.parseLong(p[1]))) fires++; break;
      case "cancel": if (c.cancel()) cancels++; break;
      case "now": if (c.fireNow()) fires++; break;
      case "left": if (lefts.length() > 0) lefts.append(','); lefts.append(c.left(Long.parseLong(p[1]))); break;
      case "CE": out.append(fires).append(' ').append(c.state()).append(' ').append(cancels).append(' ').append(starts).append(' ').append(lefts.length() == 0 ? "-" : lefts.toString()).append('\\n'); break;
    }
  }
  System.out.print(out);
} }`);
cp.execFileSync('javac', ['-d', dir, path.join(ROOT, J, 'ShakeReveal.java'), path.join(ROOT, J, 'SosCountdown.java'), path.join(dir, 'Run.java')], { stdio: ['ignore', 'ignore', 'inherit'] });
let input = '';
for (const c of cases) input += 'S\n' + c.tr.map(s => 's ' + s.join(' ')).join('\n') + '\nSE\n';
for (const c of cd) input += 'C ' + c.s + '\n' + c.ops.map(o => o.join(' ')).join('\n') + '\nCE\n';
const out = cp.execFileSync('java', ['-cp', dir, 'il.co.shomerapp.Run'], { input, maxBuffer: 1 << 26, stdio: ['pipe', 'pipe', 'ignore'] }).toString().trim().split('\n');
let fail = 0, k = 0;
console.log('Shake to reveal (3 peaks > 2.7 g inside 1.5 s, 60..260 ms apart; gait and drops rejected)');
for (const c of cases) {
  const n = +out[k++], ok = n >= c.min && n <= c.max;
  if (!ok) fail++;
  console.log(`${ok ? 'PASS' : 'FAIL'}  ${c.name}  -> ${n} detection(s), expected ${c.min === c.max ? c.min : c.min + '..' + c.max}`);
}
console.log('Countdown = cancel window / cancel');
for (const c of cd) {
  const [f, st, can, sta, lf] = out[k++].split(' ');
  let ok = +f === c.fires && +st === c.state;
  if (c.cancels !== undefined) ok = ok && +can === c.cancels;
  if (c.starts !== undefined) ok = ok && +sta === c.starts;
  if (c.lefts !== undefined) ok = ok && lf === c.lefts;
  if (!ok) fail++;
  console.log(`${ok ? 'PASS' : 'FAIL'}  ${c.name}  -> fired ${f}, state ${st}${c.lefts ? ', left ' + lf : ''}`);
}
const total = cases.length + cd.length;
console.log(`${total - fail}/${total} passed`);
process.exit(fail ? 1 : 0);
