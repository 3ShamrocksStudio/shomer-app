/* Unit tests for SH✡MER v461 "power + shake": one press of the power button (screen on), then a hard
   shake within 5 s (PowerShake.java + ShakeReveal.java, compiled with javac and run on a plain JVM, so
   the code tested is the code that ships).
   Run:  node tests/power-shake.test.js   (exit 0 = all pass, needs a JDK)
   © 2026 3Shamrocks Studio (Dave Markovich). All rights reserved. */
'use strict';
const fs = require('fs'), path = require('path'), os = require('os'), cp = require('child_process');
const ROOT = path.join(__dirname, '..');
const J = 'native/shomer-android/android/app/src/main/java/il/co/shomerapp/';
const G = 9.81;
let seed = 11; const rnd = () => { seed = (seed * 1103515245 + 12345) & 0x7fffffff; return seed / 0x7fffffff - 0.5; };
/* events: ['p', t, on] power press (on = screen turned on), ['s', t, x, y, z] sample, ['t', t] timer poll */
function samples(fn, t0, t1, hz) { const out = [], dt = 1000 / (hz || 50); for (let t = t0; t < t1; t += dt) { const [x, y, z] = fn(t); out.push(['s', Math.round(t), x + rnd() * 0.4, y + rnd() * 0.4, z + rnd() * 0.4]); } return out; }
const still = () => [0, 0, G];
const shake = (t0, t1, A = 3.5, f = 3) => t => (t >= t0 && t < t1) ? [A * G * Math.sin(2 * Math.PI * f * (t - t0) / 1000), 0, G] : [0, 0, G];
const vshake = (t0, t1, A, f) => t => (t >= t0 && t < t1) ? [0, 0, G + A * G * Math.sin(2 * Math.PI * f * (t - t0) / 1000)] : [0, 0, G];
/* a hard jerk: out and back by hand in 350 ms (accel +, -, +), then a 600 ms pause */
const jerks = (t0, k, A) => t => { const T = 350, P = 950; const i = Math.floor((t - t0) / P), ph = (t - t0) - i * P;
  return (t >= t0 && i < k && ph < T) ? [A * G * Math.cos(2 * Math.PI * ph / T), 0, G] : [0, 0, G]; };
/* free fall for 400 ms, a 6 g landing spike, two small bounces, then still */
const drop = t0 => t => { const d = t - t0; if (d < 0) return [0, 0, G]; if (d < 400) return [0, 0, 0.05 * G];
  if (d < 440) return [0.5 * G, 0, 6 * G]; if (d < 520) return [0, 0, 0.2 * G]; if (d < 550) return [0, 0, 2.5 * G]; return [0, 0, G]; };
/* a push: the phone moved 10..20 cm and stopped (accel +, then -) */
const push = (t0, A) => t => { const T = 300, d = t - t0; return (d >= 0 && d < T) ? [A * G * Math.sin(2 * Math.PI * d / T), 0, G] : [0, 0, G]; };
const clip = (fn, r) => t => fn(t).map(v => Math.max(-r, Math.min(r, v)));
const gait = (f, S) => t => { const p = 1000 / f, ph = t % p, d = Math.min(ph, p - ph); return [0.8 * Math.sin(Math.PI * f * t / 1000), 0, G + S * G * Math.exp(-((d / 30) ** 2))]; };
const polls = (t0, t1) => { const o = []; for (let t = t0; t <= t1; t += 250) o.push(['t', t]); return o; };
const merge = (...a) => [].concat(...a).sort((p, q) => p[1] - q[1]);

const cases = [
  { name: 'press (screen on), shake at 0.5..2 s: SOS once, not before 2 s', ev: merge([['p', 0, 1]], samples(shake(500, 2000), 0, 5000), polls(0, 6000)), fires: 1, minAt: 2000, maxAt: 2300 },
  { name: 'press, shake at 2.5..4 s: SOS right after the shake', ev: merge([['p', 0, 1]], samples(shake(2500, 4000), 0, 5000), polls(0, 6000)), fires: 1, minAt: 2600, maxAt: 4000 },
  { name: 'press, shake starts at 6.5 s (window over): nothing', ev: merge([['p', 0, 1]], samples(shake(6500, 8000), 0, 8500), polls(0, 9000)), fires: 0 },
  { name: 'shake alone (no press): nothing', ev: merge(samples(shake(500, 2000), 0, 5000), polls(0, 6000)), fires: 0 },
  { name: 'press alone (phone still): nothing', ev: merge([['p', 0, 1]], samples(still, 0, 6000), polls(0, 7000)), fires: 0 },
  { name: 'press, then walking 1.8 Hz: nothing', ev: merge([['p', 0, 1]], samples(gait(1.8, 0.6), 0, 6000), polls(0, 7000)), fires: 0 },
  { name: 'press, then running 3 Hz, 4 g strikes: nothing', ev: merge([['p', 0, 1]], samples(gait(3.0, 3.0), 0, 6000), polls(0, 7000)), fires: 0 },
  { name: 'press that turned the screen OFF, then shake: nothing', ev: merge([['p', 0, 0]], samples(shake(500, 2000), 0, 5000), polls(0, 6000)), fires: 0 },
  { name: '3 quick presses (on, off, on) + shake: nothing (Samsung SOS)', ev: merge([['p', 0, 1], ['p', 400, 0], ['p', 800, 1]], samples(shake(1200, 2700), 0, 6000), polls(0, 7000)), fires: 0 },
  { name: '5 quick presses + shake: nothing (Android Emergency SOS)', ev: merge([0, 300, 600, 900, 1200].map((t, i) => ['p', t, i % 2 ? 0 : 1]), samples(shake(1500, 3000), 0, 6000), polls(0, 7000)), fires: 0 },
  { name: 'press, shake done at 1.5 s, second press at 1.8 s: nothing', ev: merge([['p', 0, 1], ['p', 1800, 0]], samples(shake(300, 1500), 0, 5000), polls(0, 6000)), fires: 0 },
  { name: 'v466: wake, lock, wake again 1.5 s later + shake: SOS (a retry, not a burst)', ev: merge([['p', 0, 1], ['p', 700, 0], ['p', 1500, 1]], samples(shake(2000, 3500), 0, 7000), polls(0, 8000)), fires: 1 },
  { name: 'lock, then 1 press after 0.9 s + shake: SOS (v465)', ev: merge([['p', 0, 0], ['p', 900, 1]], samples(shake(1400, 2900), 0, 7000), polls(0, 8000)), fires: 1, minAt: 2900, maxAt: 3300 },
  { name: 'v466: lock, then wake 0.3 s later + shake: SOS (the lock press never blocks)', ev: merge([['p', 0, 0], ['p', 300, 1]], samples(shake(800, 2300), 0, 7000), polls(0, 8000)), fires: 1 },
  { name: '3 quick presses from screen on (off, on, off) + shake: nothing', ev: merge([['p', 0, 0], ['p', 400, 1], ['p', 800, 0]], samples(shake(1200, 2700), 0, 6000), polls(0, 7000)), fires: 0 },
  { name: 'v466: lock, wake, lock, wake 1.7 s apart + shake: SOS', ev: merge([['p', 0, 0], ['p', 900, 1], ['p', 1300, 0], ['p', 2600, 1]], samples(shake(3000, 4500), 0, 8000), polls(0, 9000)), fires: 1 },
  { name: 'v466: 2 wake presses 0.8 s apart + shake: nothing (burst)', ev: merge([['p', 0, 1], ['p', 400, 0], ['p', 800, 1]], samples(shake(1200, 2700), 0, 7000), polls(0, 8000)), fires: 0 },
  { name: 'v466: one press reported twice (display + broadcast) + shake: SOS once', ev: merge([['p', 0, 1], ['p', 60, 1]], samples(shake(500, 2000), 0, 7000), polls(0, 8000)), fires: 1 },
  { name: 'v466: firm 2.6 g shake at 2.5 Hz after a press: SOS', ev: merge([['p', 0, 1]], samples(shake(500, 3000, 2.6, 2.5), 0, 7000), polls(0, 8000)), fires: 1 },
  { name: 'press 3 s after the last one, then shake: SOS', ev: merge([['p', 0, 0], ['p', 3000, 1]], samples(shake(3500, 5000), 0, 8000), polls(0, 9000)), fires: 1 },
  { name: 'long shaking after a press: one SOS only', ev: merge([['p', 0, 1]], samples(shake(300, 4800), 0, 5000), polls(0, 6000)), fires: 1 },
  { name: 'v467: shake 1.3 g, just under the 1.5 g rule: nothing', ev: merge([['p', 0, 1]], samples(shake(500, 3000, 1.3), 0, 5000), polls(0, 6000)), fires: 0 },
  { name: 'v467: wrist shake, 3.6 g side to side with a 3 g sideways pull: SOS', ev: merge([['p', 0, 1]], samples(t => (t >= 500 && t < 4000) ? [3.6 * G * Math.sin(2 * Math.PI * 3 * (t - 500) / 1000), 3.0 * G * Math.abs(Math.cos(2 * Math.PI * 3 * (t - 500) / 1000)), G] : [0, 0, G], 0, 6000), polls(0, 7000)), fires: 1 },
  { name: 'v467: gentle shake 1.1 g after a press: nothing', ev: merge([['p', 0, 1]], samples(shake(500, 3000, 1.1), 0, 5000), polls(0, 6000)), fires: 0 },
  { name: 'v467: phone moved calmly 0.8 g at 1 Hz after a press: nothing', ev: merge([['p', 0, 1]], samples(shake(300, 5000, 0.8, 1), 0, 6000), polls(0, 7000)), fires: 0 },
  { name: 'v467: firm slow shake 2.2 g at 1.6 Hz (missed by v466): SOS', ev: merge([['p', 0, 1]], samples(shake(500, 3500, 2.2, 1.6), 0, 7000), polls(0, 8000)), fires: 1 },
  { name: 'v467: hard shake up and down 2 g at 2 Hz: SOS', ev: merge([['p', 0, 1]], samples(vshake(500, 3000, 2.0, 2), 0, 7000), polls(0, 8000)), fires: 1 },
  { name: '270: three separate jerks with a rest after each (looks the same as lively hands): the one-tap button, no countdown', ev: merge([['p', 0, 1]], samples(jerks(500, 3, 2.5), 0, 7000), polls(0, 8000)), fires: 0, short: 1 },
  { name: 'v467: one hard push (move the phone and stop): nothing', ev: merge([['p', 0, 1]], samples(push(500, 3.0), 0, 6000), polls(0, 7000)), fires: 0 },
  { name: 'v467: two hard pushes 1 s apart: nothing', ev: merge([['p', 0, 1]], samples(t => t < 1500 ? push(500, 2.5)(t) : push(1500, 2.5)(t), 0, 6000), polls(0, 7000)), fires: 0 },
  { name: 'v467: running in a pocket 2.8 Hz, 5 g strikes: nothing', ev: merge([['p', 0, 1]], samples(gait(2.8, 4.0), 0, 6500), polls(0, 7000)), fires: 0 },
  { name: 'v467: phone dropped on the floor after a press: nothing', ev: merge([['p', 0, 1]], samples(drop(1000), 0, 6000), polls(0, 7000)), fires: 0 },
  { name: 'v467: sensor that reads only 2 g, firm shake: SOS', range: 2 * G, ev: merge([['p', 0, 1]], samples(clip(shake(500, 3500, 3.0, 2), 2 * G), 0, 7000), polls(0, 8000)), fires: 1 },
  /* 270: a shake opens the countdown only when the hand goes on shaking */
  { name: '270: two quick shakes, then stop: no SOS, the one-tap button instead', ev: merge([['p', 0, 1]], samples(shake(500, 1170, 2.6, 3), 0, 6000), polls(0, 11000)), fires: 0, short: 1 },
  { name: '270: three hard shakes, back and forth, then stop: SOS', ev: merge([['p', 0, 1]], samples(shake(500, 1500, 2.6, 3), 0, 6000), polls(0, 11000)), fires: 1 },
  { name: '270: shake, stop, shake again 1.5 s later: SOS', ev: merge([['p', 0, 1]], samples(t => t < 2500 ? shake(500, 1170, 2.6, 3)(t) : shake(3000, 4200, 2.6, 3)(t), 0, 7000), polls(0, 11000)), fires: 1 },
  { name: '270: two shakes, stop, shake again 5 s later without a new press: SOS', ev: merge([['p', 0, 1]], samples(t => t < 4000 ? shake(500, 1170, 2.6, 3)(t) : shake(6500, 8500, 2.6, 3)(t), 0, 12000), polls(0, 18000)), fires: 1, short: 1 },
  { name: '270: two shakes twice, never going on: no SOS, then it stops listening', ev: merge([['p', 0, 1]], samples(t => t < 4000 ? shake(500, 1170, 2.6, 3)(t) : t < 15000 ? shake(6500, 7170, 2.6, 3)(t) : shake(18000, 21000, 2.6, 3)(t), 0, 22000), polls(0, 23000)), fires: 0, short: 2 },
  { name: '270: short shake, the screen times out, a new press and a shake: SOS', ev: merge([['p', 0, 1], ['p', 5000, 0], ['p', 8000, 1]], samples(t => t < 4000 ? shake(500, 1170, 2.6, 3)(t) : shake(8500, 11000, 2.6, 3)(t), 0, 13000), polls(0, 20000)), fires: 1 },
  { name: '270: the screen times out in the middle of the shake: SOS', ev: merge([['p', 0, 1], ['p', 5000, 0]], samples(shake(3800, 6500, 2.6, 2.5), 0, 8000), polls(0, 11000)), fires: 1 },
  { name: '270: the screen times out before any shake, then a shake: nothing', ev: merge([['p', 0, 1], ['p', 4000, 0]], samples(shake(4500, 7000, 2.6, 2.5), 0, 8000), polls(0, 11000)), fires: 0 },
  { name: '270: shake starts late in the window and goes on past it: SOS', ev: merge([['p', 0, 1]], samples(shake(4500, 8000, 2.6, 2.5), 0, 9000), polls(0, 11000)), fires: 1 },
];

const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'pwrshake-'));
fs.writeFileSync(path.join(dir, 'Run.java'), `package il.co.shomerapp;
import java.io.*;
public class Run { public static void main(String[] a) throws Exception {
  BufferedReader r = new BufferedReader(new InputStreamReader(System.in)); String l; StringBuilder out = new StringBuilder();
  PowerShake ps = null; int shorts = 0; StringBuilder at = new StringBuilder();
  while ((l = r.readLine()) != null) {
    String[] p = l.split(" "); int res = 0; long t = p.length > 1 && !p[0].equals("N") ? Long.parseLong(p[1]) : 0;
    switch (p[0]) {
      case "N": ps = new PowerShake(); if (p.length > 1) ps.setStroke(1.5, Double.parseDouble(p[1])); at.setLength(0); shorts = 0; break;
      case "p": res = ps.press(t, p[2].equals("1")); break;
      case "s": res = ps.sample(t, Double.parseDouble(p[2]), Double.parseDouble(p[3]), Double.parseDouble(p[4])); break;
      case "t": res = ps.poll(t); break;
      case "E": out.append(at.length() == 0 ? "-" : at.toString()).append(" ").append(shorts).append('\\n'); break;
    }
    if (res == PowerShake.SHORT) shorts++;
    if (res == PowerShake.FIRE) { if (at.length() > 0) at.append(','); at.append(t); }
  }
  System.out.print(out);
} }`);
cp.execFileSync('javac', ['-d', dir, path.join(ROOT, J, 'ShakeReveal.java'), path.join(ROOT, J, 'StrokeShake.java'), path.join(ROOT, J, 'KeepShaking.java'), path.join(ROOT, J, 'PowerShake.java'), path.join(dir, 'Run.java')], { stdio: ['ignore', 'ignore', 'inherit'] });
let input = '';
for (const c of cases) input += 'N' + (c.range ? ' ' + c.range : '') + '\n' + c.ev.map(e => e.join(' ')).join('\n') + '\nE\n';
const out = cp.execFileSync('java', ['-cp', dir, 'il.co.shomerapp.Run'], { input, maxBuffer: 1 << 26 }).toString().trim().split('\n');
let fail = 0;
console.log('Power + shake (one press that turns the screen on, then a hard shake within 5 s; no multi-press)');
cases.forEach((c, i) => {
  const [o, sh] = out[i].split(' '), at = o === '-' ? [] : o.split(',').map(Number);
  let ok = at.length === c.fires && (c.short === undefined || +sh === c.short);
  if (ok && c.fires && c.minAt !== undefined) ok = at[0] >= c.minAt && at[0] <= c.maxAt;
  if (!ok) fail++;
  console.log(`${ok ? 'PASS' : 'FAIL'}  ${c.name}  -> SOS ${at.length}${at.length ? ' at ' + at.join(',') + ' ms' : ''}`);
});
console.log(`${cases.length - fail}/${cases.length} passed`);
process.exit(fail ? 1 : 0);
