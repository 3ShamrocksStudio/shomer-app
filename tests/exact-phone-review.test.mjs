// JSDOM_DIR=… node --no-warnings tests/exact-phone-review.test.mjs   Faults found on the phone side on 1 Jan 2027, kept as tests.
import assert from 'node:assert/strict'; import {DB,phone,exact,ID,P0} from './exact-phone.mjs'; const tick=(ms)=>new Promise(r=>setTimeout(r,ms));
for (const drop of [0,1]) { const db=new DB(), p=phone(db,'u1'); await p.load(); p.gps(P0.lat,P0.lng,6); const S=p.S; await S.fbDashInit(); console.log('mode',S.FB._hb.mode);
 S.fbRlForget(); // what fbPublishSOS does after a refused/failed SOS write
 const f=S.fbRestFetch; let n=drop; S.fbRestFetch=async(a,o={})=>{ if(/^rl\/u1$/.test(a)&&(o.method||'GET')==='GET'&&n-->0) throw new Error('net'); return f(a,o); };
 await p.sos(); await tick(1500); // retries are squeezed to 60 ms here: ~20 tries
 assert.equal(Object.keys(db.t.dashfeed||{}).filter((k)=>/^sf_/.test(k)).length,1); assert.equal(exact(db).length,1); console.log('ok a lost answer never leaves an SOS off the list: dropped GETs',drop,'| SOS rows on the council list:',Object.entries(db.t.dashfeed||{}).filter(([k])=>/^sf_/.test(k)).length,'exact',exact(db).length,'fkStep',S.SS.sosLive.fkStep,'fkOk',S.SS.sosLive.fkOk,'| refusals',db.log.filter(l=>/REFUSED.*dashfeed/.test(l[1])).length); p.stop(); }

{
// real "Stop - I'm OK" path; setInterval is a no-op = the web layer is frozen / nothing ticks after Stop
const db=new DB(), p=phone(db,'u1'); await p.load(); p.gps(P0.lat,P0.lng,6); await p.sos(); const k=ID(db);
console.log('live point:',exact(db).length, 'row', db.t.dashfeed[k].status);
const S=p.S; const nop=()=>{}; 
Object.assign(S,{sosClearBroadcast:nop,fbStopPairedSosAlarm:nop,fbAlertPairedSafe:nop,sosGraceClear:nop,stopSosAlarm:nop,stopMaxAttention:nop,releaseWake:nop,fbClearResponderMarkers:nop,sosPaintResponders:nop,sosPaintMyHelp:nop,sosStopSay(){S.sosStopFlush();},removeSOSPin:nop,removeSOSCard:nop,arTr:x=>x,renderSosHistory:nop,updateProfileStats:nop,refreshSosSafetyUI:nop,clearInterval:nop,sosTimer:0,sosFallbackTimer:null,sosActive:true,fbRespStreams:{},sosChan:()=>'c',sosSalt:()=>'s',trnMistake:nop});
S.SS.sosHistory=[];S.SS.sos={trust:{}};S.document.body={classList:{remove:nop}};
const el={classList:{remove:nop,add:nop},setAttribute:nop}; S.document.getElementById=(i)=>/^council|^p-show/.test(i)?null:el;
S.SOSBUS.responders={};
S.resolveSOS(true,{safe:true}); await tick(300);
console.log('after Stop, 300 ms, no timer ran: phase',S.sosPhase,'sosLive',S.SS.sosLive,'row',db.t.dashfeed[k].status,'| exact points still there:',exact(db).length);
assert.equal(exact(db).length,0); console.log('ok Stop deletes the exact place at the tap itself, with no timer'); S.councilTick(); await tick(40); console.log('after one councilTick:',exact(db).length); 

}
{
// v493: the SOS record says how old the place is, and the rules take it
const db=new DB(), p=phone(db,'u1'); await p.load(); p.gps(P0.lat,P0.lng,6); p.S.posFix(Date.now()-420000); await p.sos(); const r=db.t.sos.u1;
assert(r.la>=420&&r.la<=425,'the age of the place: '+r.la); assert(Math.abs(Date.now()-r.ts)<5000); console.log('ok a place measured 7 minutes ago goes out with its age:',r.la,'seconds'); p.stop();
}
console.log('all good'); process.exit(0);
