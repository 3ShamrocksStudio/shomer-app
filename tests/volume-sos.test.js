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
  { name: '5 presses, 50 ms apart (faster than a finger: key bounce, ignored)', ev: evenly(50, 'UUUUU'), fire: false },
  { name: '5 presses, 100 ms apart (panic mashing)',                             ev: evenly(100, 'UUUUU'), fire: true },
  { name: '5 presses, 400 ms apart',                                              ev: evenly(400, 'DDDDD'), fire: true },
  { name: '5 presses, 900 ms apart (3.6 s total)',                                ev: evenly(900, 'UUUUU'), fire: true },
  { name: '5 presses, 1300 ms apart (5.2 s total: outside the 5 s window)',       ev: evenly(1300, 'UUUUU'), fire: false },
  { name: 'mixed up/down, 120 ms apart',                                          ev: evenly(120, 'UDUDU'), fire: true },
  { name: 'mixed up/down, uneven 70..800 ms',                                     ev: [[0,'U'],[70,'D'],[800,'D'],[1000,'U'],[1600,'D']].map(e => [e[0], e[1], false]), fire: true },
  { name: 'mashing with 10 ms bounce after each press (bounce never resets)',     ev: [0,150,300,450,600].flatMap(t => [[t,'U',false],[t+10,'U',false]]), fire: true },
  { name: 'long press in the middle (repeat events ignored, no reset)',
    ev: [[0,'U',false],[300,'D',false],[600,'U',false], ...held(600, 1000), [1700,'D',false],[2000,'U',false]].sort((a,b)=>a[0]-b[0]), fire: true },
  { name: 'long press in background (50 ms auto-repeat, no repeat flag) is not 5 presses',
    ev: [[0,'U',false], ...heldBg(0, 3000)], fire: false },
  { name: '4 presses then a pause',                                               ev: evenly(200, 'UUDD'), fire: false },
  { name: '4 presses, 6 s pause, 1 press (window rolled past)',                   ev: [...evenly(200,'UUDD'), [6600,'U',false]], fire: false },
  { name: '2 stray presses, 7 s later 5 fast (rolling window still fires)',      ev: [[0,'U',false],[300,'U',false], ...evenly(150,'DDDDD').map(e => [e[0]+7000, e[1], false])], fire: true },
  { name: 'only long presses',                                                    ev: [[0,'U',false], ...held(0, 4000)], fire: false },
  /* v453: real panic timelines. fires = how many SOS starts (must be exactly 1: extra presses never re-arm). */
  { name: '6 presses, 80 ms apart',                                               ev: evenly(80, 'UUUUUU'), fire: true, fires: 1 },
  { name: '7 presses, 100 ms apart',                                              ev: evenly(100, 'DDDDDDD'), fire: true, fires: 1 },
  { name: '10 presses, 120 ms apart (one SOS, not two)',                          ev: evenly(120, 'UUUUUUUUUU'), fire: true, fires: 1 },
  { name: '15 presses, 150 ms apart, up/down mixed',                              ev: evenly(150, 'UDUDUDUDUDUDUDU'), fire: true, fires: 1 },
  { name: 'jittered mashing 80..150 ms, 8 presses',                               ev: [0,95,180,330,420,560,640,790].map((t,i)=>[t,i%3?'U':'D',false]), fire: true, fires: 1 },
  { name: 'mashing with 20 ms bounce on every press, 9 presses',                  ev: [0,130,260,390,520,650,780,910,1040].flatMap(t => [[t,'U',false],[t+20,'U',false]]), fire: true, fires: 1 },
  { name: '10 presses, then 4 more 20 s later (lockout over, 4 < 5: still one)',  ev: [...evenly(120,'UUUUUUUUUU'), ...evenly(150,'DDDD').map(e=>[e[0]+21000,e[1],false])], fire: true, fires: 1 },
  { name: '5 fast, then 5 fast again 20 s later (two separate SOS)',              ev: [...evenly(120,'UUUUU'), ...evenly(120,'DDDDD').map(e=>[e[0]+20000,e[1],false])], fire: true, fires: 2 },
  { name: '5 presses each 1 s apart, then keeps pressing every 1 s for 10 s',     ev: evenly(1000, 'UUUUUUUUUUUUUUU'), fire: true, fires: 1 },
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
    String[] p = l.split(" "); long t = Long.parseLong(p[0]); int n = s.press(t, p[1].equals("1"));
    if (n > max) max = n; if (n >= VolumeSeq.PRESSES) { fires++; s.fired(t); }   // as VolumeSos does
  }
  System.out.print(out);
} }`);
cp.execFileSync('javac', ['-d', dir, SRC, path.join(dir, 'Run.java')]);
const input = cases.map(c => ['BEGIN', ...c.ev.map(e => e[0] + ' ' + (e[2] ? 1 : 0)), 'END'].join('\n')).join('\n') + '\n';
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
