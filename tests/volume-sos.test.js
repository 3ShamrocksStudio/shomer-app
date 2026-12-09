/* Unit test for SH✡MER volume-key SOS (v450, v453: 5 OR MORE presses, lockout after a fire): "Press any volume button 5 times fast."
   Compiles the native counter (VolumeSeq.java, no Android classes) with javac and replays press
   timelines through it.  Run:  node tests/volume-sos.test.js   (exit 0 = all pass, needs a JDK)
   © 2026 3Shamrocks Studio (Dave Markovich). All rights reserved. */
'use strict';
const fs = require('fs'), path = require('path'), os = require('os'), cp = require('child_process');
const ROOT = path.join(__dirname, '..');
const SRC = path.join(ROOT, 'native/shomer-android/android/app/src/main/java/il/co/shomerapp/VolumeSeq.java');

/* Each event: [ms, key, repeat]. key U/D is informational: the counter must treat both the same. */
const evenly = (gap, keys) => keys.split('').map((k, i) => [i * gap, k, false]);
const held = (t0, ms) => { const e = []; for (let t = t0 + 500; t < t0 + ms; t += 50) e.push([t, 'U', true]); return e; };
const heldBg = (t0, ms) => { const e = []; for (let t = t0 + 500; t < t0 + ms; t += 50) e.push([t, 'U', false]); return e; };
const cases = [
  /* v457 rule: 6+ presses inside 5 s with at least 2 UP and 2 DOWN ("press both volume buttons, again and again") */
  { name: 'FALSE POSITIVE: 20 presses DOWN only (turning a video down)',          ev: evenly(150, 'D'.repeat(20)), fire: false },
  { name: 'FALSE POSITIVE: 20 presses UP only',                                    ev: evenly(150, 'U'.repeat(20)), fire: false },
  { name: 'FALSE POSITIVE: 10 UP then 1 DOWN (overshoot back)',                    ev: evenly(200, 'UUUUUUUUUUD'), fire: false },
  { name: 'FALSE POSITIVE: 8 DOWN, 1 UP, 3 DOWN (two corrections apart, slow)',    ev: [...evenly(300, 'DDDDDDDD'), [3600,'U',false], ...evenly(300,'DDD').map(e=>[e[0]+6000,e[1],false])], fire: false },
  { name: 'FALSE POSITIVE: 5 presses, mixed (one short of 6)',                     ev: evenly(150, 'UDUDU'), fire: false },
  { name: 'FALSE POSITIVE: 6 presses but only 1 UP',                               ev: evenly(150, 'DDDDDU'), fire: false },
  { name: 'alternating U/D, 6 presses 150 ms apart',                               ev: evenly(150, 'UDUDUD'), fire: true },
  { name: 'both-side mashing 100 ms (UUDDUUDD)',                                   ev: evenly(100, 'UUDDUUDD'), fire: true },
  { name: '6 presses spread over 4.9 s, 3 UP / 3 DOWN',                            ev: [0,980,1960,2940,3920,4900].map((t,i)=>[t,i%2?'D':'U',false]), fire: true },
  { name: '6 presses spread over 5.2 s (outside the window)',                      ev: [0,1040,2080,3120,4160,5200].map((t,i)=>[t,i%2?'D':'U',false]), fire: false },
  { name: '4 DOWN then 2 UP fast (exactly 2 of one side)',                         ev: evenly(150, 'DDDDUU'), fire: true },
  { name: 'key bounce 10 ms after each press never resets',                        ev: [0,150,300,450,600,750].flatMap((t,i) => [[t,i%2?'D':'U',false],[t+10,i%2?'D':'U',false]]), fire: true },
  { name: 'presses faster than 60 ms are bounce (6 within 300 ms)',                ev: evenly(50, 'UDUDUD'), fire: false },
  { name: 'long press in the middle (repeats ignored, no reset)',
    ev: [[0,'U',false],[300,'D',false],[600,'U',false], ...held(600, 1000), [1700,'D',false],[2000,'U',false],[2300,'D',false]].sort((a,b)=>a[0]-b[0]), fire: true },
  { name: 'only long presses',                                                     ev: [[0,'U',false], ...held(0, 4000)], fire: false },
  { name: 'background long press (50 ms auto-repeat, no flag) is not a pattern',  ev: [[0,'U',false], ...heldBg(0, 3000)], fire: false },
  { name: 'volume down x8 slowly, then a real both-side burst 10 s later',         ev: [...evenly(400,'DDDDDDDD'), ...evenly(130,'UDUDUDUD').map(e=>[e[0]+10000,e[1],false])], fire: true, fires: 1 },
  /* panic: one SOS no matter how long they keep mashing */
  { name: '30 presses both sides, 100 ms: one SOS',                                ev: evenly(100, 'UD'.repeat(15)), fire: true, fires: 1 },
  { name: '15 presses UUDD..., 150 ms: one SOS',                                   ev: evenly(150, 'UUDDUUDDUUDDUUD'), fire: true, fires: 1 },
  { name: 'pattern, then the same pattern 20 s later: two SOS',                    ev: [...evenly(120,'UDUDUD'), ...evenly(120,'DUDUDU').map(e=>[e[0]+20000,e[1],false])], fire: true, fires: 2 },
  { name: 'pattern, then 4 more 20 s later: still one',                            ev: [...evenly(120,'UDUDUDUDUD'), ...evenly(150,'UDUD').map(e=>[e[0]+21000,e[1],false])], fire: true, fires: 1 },
  { name: 'mixed pressing every 1 s for 15 s: one SOS',                            ev: evenly(1000, 'UD'.repeat(8)), fire: true, fires: 1 },
  { name: 'uneven both-side mashing 70..250 ms',                                   ev: [0,90,250,320,500,570,800,880].map((t,i)=>[t,'UDDUUDUD'[i],false]), fire: true, fires: 1 },
];

const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'volsos-'));
fs.writeFileSync(path.join(dir, 'Run.java'), `package il.co.shomerapp;
import java.io.*;
public class Run { public static void main(String[] a) throws Exception {
  BufferedReader r = new BufferedReader(new InputStreamReader(System.in)); String l; VolumeSeq s = null;
  StringBuilder out = new StringBuilder(); int max = 0; int fires = 0;
  while ((l = r.readLine()) != null) {
    if (l.equals("BEGIN")) { s = new VolumeSeq(); max = 0; fires = 0; continue; }
    if (l.equals("END")) { out.append(fires > 0 ? "FIRE" : "NOFIRE").append(' ').append(max).append(' ').append(fires).append('\\n'); continue; }
    String[] p = l.split(" "); long t = Long.parseLong(p[0]); int n = s.press(t, p[1].equals("1"), p[2].equals("U"));
    if (n > max) max = n; if (n >= VolumeSeq.PRESSES) { fires++; s.fired(t); }   // as VolumeSos does
  }
  System.out.print(out);
} }`);
cp.execFileSync('javac', ['-d', dir, SRC, path.join(dir, 'Run.java')]);
const input = cases.map(c => ['BEGIN', ...c.ev.map(e => e[0] + ' ' + (e[2] ? 1 : 0) + ' ' + e[1]), 'END'].join('\n')).join('\n') + '\n';
const out = cp.execFileSync('java', ['-cp', dir, 'il.co.shomerapp.Run'], { input }).toString().trim().split('\n');
let fail = 0;
cases.forEach((c, i) => {
  const [res, max, fires] = out[i].split(' ');
  const ok = (res === 'FIRE') === c.fire && (c.fires === undefined || +fires === c.fires);
  if (!ok) fail++;
  console.log(`${ok ? 'PASS' : 'FAIL'}  ${c.name}  -> ${res} x${fires} (max count ${max})`);
});
fs.rmSync(dir, { recursive: true, force: true });
console.log(`${cases.length - fail}/${cases.length} passed`);
process.exit(fail ? 1 : 0);
