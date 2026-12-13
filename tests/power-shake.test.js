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
  { name: 'gentle shake 2 g after a press: nothing', ev: merge([['p', 0, 1]], samples(shake(500, 3000, 2.0), 0, 5000), polls(0, 6000)), fires: 0 },
];

const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'pwrshake-'));
fs.writeFileSync(path.join(dir, 'Run.java'), `package il.co.shomerapp;
import java.io.*;
public class Run { public static void main(String[] a) throws Exception {
  BufferedReader r = new BufferedReader(new InputStreamReader(System.in)); String l; StringBuilder out = new StringBuilder();
  PowerShake ps = null; StringBuilder at = new StringBuilder();
  while ((l = r.readLine()) != null) {
    String[] p = l.split(" "); int res = 0; long t = p.length > 1 ? Long.parseLong(p[1]) : 0;
    switch (p[0]) {
      case "N": ps = new PowerShake(); at.setLength(0); break;
      case "p": res = ps.press(t, p[2].equals("1")); break;
      case "s": res = ps.sample(t, Double.parseDouble(p[2]), Double.parseDouble(p[3]), Double.parseDouble(p[4])); break;
      case "t": res = ps.poll(t); break;
      case "E": out.append(at.length() == 0 ? "-" : at.toString()).append('\\n'); break;
    }
    if (res == PowerShake.FIRE) { if (at.length() > 0) at.append(','); at.append(t); }
  }
  System.out.print(out);
} }`);
cp.execFileSync('javac', ['-d', dir, path.join(ROOT, J, 'ShakeReveal.java'), path.join(ROOT, J, 'PowerShake.java'), path.join(dir, 'Run.java')], { stdio: ['ignore', 'ignore', 'inherit'] });
let input = '';
for (const c of cases) input += 'N\n' + c.ev.map(e => e.join(' ')).join('\n') + '\nE\n';
const out = cp.execFileSync('java', ['-cp', dir, 'il.co.shomerapp.Run'], { input, maxBuffer: 1 << 26 }).toString().trim().split('\n');
let fail = 0;
console.log('Power + shake (one press that turns the screen on, then a hard shake within 5 s; no multi-press)');
cases.forEach((c, i) => {
  const at = out[i] === '-' ? [] : out[i].split(',').map(Number);
  let ok = at.length === c.fires;
  if (ok && c.fires && c.minAt !== undefined) ok = at[0] >= c.minAt && at[0] <= c.maxAt;
  if (!ok) fail++;
  console.log(`${ok ? 'PASS' : 'FAIL'}  ${c.name}  -> SOS ${at.length}${at.length ? ' at ' + at.join(',') + ' ms' : ''}`);
});
console.log(`${cases.length - fail}/${cases.length} passed`);
process.exit(fail ? 1 : 0);
