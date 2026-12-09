/* v455 unit tests: a panicked user keeps pressing (Dave, 9 Dec 2026). Runs the native counter
   (VolumeSeq.java) on a JVM. Ops: P t [r] = key-down at t ms (r=1 long-press repeat), B t = the SOS
   was broadcast at t (countdown over), U = Cancel. Run: node tests/volume-escalation.test.js
   © 2026 3Shamrocks Studio (Dave Markovich). All rights reserved. */
'use strict';
const fs = require('fs'), path = require('path'), os = require('os'), cp = require('child_process');
const SRC = path.join(__dirname, '..', 'native/shomer-android/android/app/src/main/java/il/co/shomerapp/VolumeSeq.java');
const P = (from, gap, k) => Array.from({ length: k }, (_, i) => ['P', from + i * gap]);
const cases = [
  { name: '30 rapid presses (100 ms): one SOS, escalated once, nothing reset', ops: P(0, 100, 30), fires: 1, esc: 1, resets: 0 },
  { name: '5 presses then stop: one SOS, no escalation', ops: P(0, 150, 5), fires: 1, esc: 0 },
  { name: '5 presses, 4 more during the countdown: no escalation', ops: [...P(0, 150, 5), ...P(2000, 300, 4)], fires: 1, esc: 0 },
  { name: '5 presses, 5 more during the countdown: escalate (broadcast now)', ops: [...P(0, 150, 5), ...P(2000, 300, 5)], fires: 1, esc: 1 },
  { name: '12 slow presses 900 ms apart: the first 5 fire, 5 of the rest escalate', ops: P(0, 900, 12), fires: 1, esc: 1 },
  { name: '6 presses 1.2 s apart: presses 2..6 fall inside 5 s and fire', ops: P(0, 1200, 6), fires: 1, esc: 0 },
  { name: 'broadcast at 10 s, 5 presses at 12 s: nothing new (15 s quiet)', ops: [...P(0, 150, 5), ['B', 10000], ...P(12000, 150, 5)], fires: 1, esc: 0 },
  { name: 'broadcast at 10 s, 5 presses at 26 s: may start a new SOS', ops: [...P(0, 150, 5), ['B', 10000], ...P(26000, 150, 5)], fires: 2, esc: 0 },
  { name: 'escalated at ~1.3 s, 5 presses at 10 s: nothing (no second SOS)', ops: [...P(0, 130, 10), ...P(10000, 150, 5)], fires: 1, esc: 1 },
  { name: 'escalated, then 5 presses at 20 s (15 s later): may start a new SOS', ops: [...P(0, 130, 10), ...P(20000, 150, 5)], fires: 2, esc: 1 },
  { name: 'after a broadcast, more mashing cannot escalate again', ops: [...P(0, 150, 5), ['B', 3000], ...P(3500, 120, 20)], fires: 1, esc: 0 },
  { name: 'Cancel, then 5 presses: a new SOS at once', ops: [...P(0, 150, 5), ['U'], ...P(3000, 150, 5)], fires: 2, esc: 0 },
  { name: 'long press during the countdown: no escalation', ops: [...P(0, 150, 5), ['P', 2000], ...Array.from({ length: 40 }, (_, i) => ['P', 2500 + i * 50, 1])], fires: 1, esc: 0 },
];
const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'volesc-'));
fs.writeFileSync(path.join(dir, 'Run.java'), `package il.co.shomerapp;
import java.io.*;
public class Run { public static void main(String[] a) throws Exception {
  BufferedReader r = new BufferedReader(new InputStreamReader(System.in)); String l; VolumeSeq s = null; int f = 0, e = 0, resets = 0, last = 0;
  StringBuilder out = new StringBuilder();
  while ((l = r.readLine()) != null) {
    String[] p = l.split(" ");
    if (p[0].equals("BEGIN")) { s = new VolumeSeq(); f = 0; e = 0; resets = 0; last = 0; continue; }
    if (p[0].equals("END")) { out.append(f).append(' ').append(e).append(' ').append(resets).append('\\n'); continue; }
    if (p[0].equals("U")) { s.unlock(); continue; }
    if (p[0].equals("B")) { s.broadcast(Long.parseLong(p[1])); continue; }
    long t = Long.parseLong(p[1]); int n = s.press(t, p.length > 2 && p[2].equals("1"));
    if (n == VolumeSeq.ESCALATE) { e++; continue; }
    if (n >= VolumeSeq.PRESSES) { f++; s.fired(t); }
    else if (f > 0 && n > 0 && n < last) resets++;
    if (n > 0) last = n;
  }
  System.out.print(out);
} }`);
cp.execFileSync('javac', ['-d', dir, SRC, path.join(dir, 'Run.java')], { stdio: ['ignore', 'ignore', 'inherit'] });
const input = cases.map(c => ['BEGIN', ...c.ops.map(o => o.join(' ')), 'END'].join('\n')).join('\n') + '\n';
const out = cp.execFileSync('java', ['-cp', dir, 'il.co.shomerapp.Run'], { input, stdio: ['pipe', 'pipe', 'ignore'] }).toString().trim().split('\n');
let fail = 0;
cases.forEach((c, i) => {
  const [f, e, rs] = out[i].split(' ').map(Number);
  const ok = f === c.fires && e === c.esc && (c.resets === undefined || rs === c.resets);
  if (!ok) fail++;
  console.log(`${ok ? 'PASS' : 'FAIL'}  ${c.name}  -> SOS ${f}, escalations ${e}`);
});
console.log(`${cases.length - fail}/${cases.length} passed`);
process.exit(fail ? 1 : 0);
