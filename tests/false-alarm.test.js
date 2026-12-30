/* Power + shake must not start an SOS when nobody asked for one, and must still start one on every real try.
   Runs the shipping Java classes on a plain JVM: (1) which screen-on is a press (WakeRule), (2) movement models
   (FalseAlarmSim.java: made-up physics, so it compares rules, it does not predict real life).
   Run: node tests/false-alarm.test.js [traces per case]   (c) 2026 3Shamrocks Studio (Dave Markovich). All rights reserved. */
'use strict';
const fs=require('fs'),path=require('path'),os=require('os'),cp=require('child_process'),R=path.join(__dirname,'..'),J=path.join(R,'native/shomer-android/android/app/src/main/java/il/co/shomerapp');
const N=+process.argv[2]||200,dir=fs.mkdtempSync(path.join(os.tmpdir(),'falsealarm-'));let bad=0;const ck=(n,ok,x)=>{console.log((ok?'PASS  ':'FAIL  ')+n+(x===undefined?'':'  '+x));if(!ok)bad++;};
/* d1/d0 display on/off while awake, D1/D0 the same with the phone really waking / asleep, B1/B0 broadcast, n/f proximity near/far. + = window opens */
const W=[['locked phone, one press','D0 B0 D1+ B1'],['broadcast before the display report','D0 B0 B1+ D1'],['call: near, dark, arm comes down','d0 n f d1'],['call: power pressed with the phone still near','d0 n d1+'],
['call: near, far, near again, power pressed','d0 n f n d1+'],['call: no proximity answer','d0 d1+'],['call: sensor only ever said far','d0 f d1+'],['call over, then lock and wake','d0 n f d1 D0 B0 D1+ B1'],['two calls in a row','d0 n f d1 d0 n f d1'],
['phone fell asleep at the ear, then a press','d0 n B0 f D1+ B1'],['lock + wake at once, reports late, near seen','d0 n f d1 B1+'],['brightness changes only','d1 d1 d1'],['screen times out, then a press','D0 B0 D1+'],['dark in a call never closes an open window','D0 D1+ d0 n d1+']];
fs.writeFileSync(path.join(dir,'W.java'),`package il.co.shomerapp; public class W { public static void main(String[] a){ for(String l:a){ WakeRule w=new WakeRule(); w.start(true); StringBuilder o=new StringBuilder(); for(String e:l.split(" ")){ int r=0; switch(e){case "d1":r=w.display(true,true);break;case "d0":r=w.display(false,true);break;case "D1":r=w.display(true,true);break;case "D0":r=w.display(false,false);break;case "B1":r=w.broadcast(true);break;case "B0":r=w.broadcast(false);break;case "n":w.proximity(true);break;case "f":w.proximity(false);} o.append(e).append(r==WakeRule.PRESS_ON?"+":"").append(" "); } System.out.println(o.toString().trim()); } } }`);
cp.execFileSync('javac',['-d',dir,...['WakeRule','ShakeReveal','StrokeShake','KeepShaking','PowerShake'].map(f=>path.join(J,f+'.java')),path.join(__dirname,'FalseAlarmSim.java'),path.join(dir,'W.java')],{stdio:['ignore','ignore','pipe']});
const run=(c,a)=>cp.execFileSync('java',['-cp',dir,'il.co.shomerapp.'+c,...a.map(String)],{stdio:['ignore','pipe','ignore']}).toString().trim().split('\n');
run('W',W.map(w=>w[1].replace(/\+/g,''))).forEach((o,i)=>ck('screen: '+W[i][0],o===W[i][1],o));
const p=a=>run('FalseAlarmSim',a).map(l=>l.split('|')),now=p(['now',N,7]),old=p(['before',N,7]);
now.forEach((x,i)=>{const [k,n,f]=x,b=+old[i][2];if(k==='sos')ck('real SOS: '+n,+f>=b&&(/weak/.test(n)||+f>=.96*N),f+' of '+N);else ck('no SOS: '+n,/^call|in use|walking|running|moved|pocket/.test(n)?+f===0:+f<=.01*N,f+' of '+N);});
process.exit(bad?1:0);
