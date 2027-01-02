// JSDOM_DIR=… PGLITE_DIR=… node tests/shared-screen.test.mjs   Several real boards (dashboard.html) on the real server rules, one place never seeing another.
// © 2026 3Shamrocks Studio (Dave Markovich). All rights reserved.
import assert from 'node:assert/strict'; import { board, tick } from './board-dom.mjs'; import { boardDb } from './board-db.mjs';
const D = await boardDb(); let n = 0; const ok = async (t, f) => { try { await f(); n++; console.log('ok', t); } catch (e) { process.exitCode = 1; console.log('FAIL', t, '\n', e.stack.split('\n').slice(0, 9).join('\n')); } };
const feeds = {}, SOS = (o) => ({ type: 'sos', lat: 32.44, lng: 35.05, ts: Date.now(), status: 'active', ...o });
async function desk(place, { acct, store } = {}) { const meta = { approved: true, command: { id: place, name: 'הכפר ' + place, lat: 32.44, lng: 35.05 } }; acct = acct || await D.user(meta); feeds[place] = feeds[place] || {};
  const b = await board({ user: { email: 'x@t.test', app_metadata: meta, user_metadata: { org: 'x', territory: 'x' } }, store, geo: () => ({ address: { village: 'הכפר' } }), answer: () => (feeds[place].__down ? null : { rows: JSON.parse(JSON.stringify(feeds[place])), days: {}, ev: {}, on: 0 }),
    rpc: async (fn, body, auth, w) => { w.__n = (w.__n || 0) + 1; const put = fn === 'command_board_put'; if (w.__putfail && put) return { message: w.__putfail }; if (w.__loseput && put) { w.__loseput = 0; await D.put(acct, body.p_id, body.p); throw new TypeError('lost'); } if (w.__delay) await tick(w.__delay); if (w.__lose) { w.__lose--; await D[fn === 'command_board_get' ? 'get' : 'put'](acct, ...(fn === 'command_board_get' ? [body.p_since] : [body.p_id, body.p])).catch(() => 0); throw new TypeError('lost'); } try { return fn === 'command_board_get' ? await D.get(acct, body.p_since) : await D.put(acct, body.p_id, body.p); } catch (e) { return { message: e.message }; } } });
  b.acct = acct; b.E = (s) => b.w.eval(s); b.$ = (s) => b.w.document.querySelector(s); b.go = async () => { b.E('_shGo(0)'); for (let i = 0; i < 60; i++) { await tick(15); if (!b.E('_sh.busy') && !b.w.__off && !b.E('_shDirty().length')) break; } await tick(20); };
  b.poll = async () => { b.E('loadLive(_curCityObj)'); await tick(100); }; b.call = (k, w, x = {}) => { b.$('#call-btn').click(); b.$(`#ph-k [data-v="${k}"]`).click(); b.$('#ph-w').value = w; if (x.cn) b.$('#ph-cn').value = x.cn; if (x.cb) b.$('#ph-cb').value = x.cb; b.E(`_phPick(${x.lat || 32.44321},${x.lng || 35.05123})`); b.E('phSave(false)'); return b.E('_boardLoad().calls.slice(-1)[0].id'); };
  await b.go(); await b.poll(); return b; }
const SEED=+process.argv[2]||1, OPS=+process.argv[3]||160, SKIP=new Set((process.argv[4]||'').split(',').filter(Boolean)), VERB=process.env.V, NOSHIFT=process.env.NOSHIFT;
let s=SEED*2654435761>>>0; const R=()=>{ s|=0; s=s+0x6D2B79F5|0; let t=Math.imul(s^s>>>15,1|s); t=t+Math.imul(t^t>>>7,61|t)^t; return ((t^t>>>14)>>>0)/4294967296; }, ri=(k)=>Math.floor(R()*k), pick=(a)=>a[ri(a.length)];
const P='st'+SEED, T=[[],[],[]], errs=[], desks=[]; let op=0;
const hook=(b,i)=>{ b.w.document.querySelectorAll('.fl-toast').forEach(e=>T[i].push([op,e.textContent])); b.w.__t=(t)=>T[i].push([op,String(t).replace(/<[^>]*>/g,'')]); b.E('window.__ft=_flToast; _flToast=function(h,m){ __t(h); return __ft(h,m); }'); b.w.console.error=(e)=>errs.push('console '+i+' '+(e&&e.stack||e)); };
for(let i=0;i<3;i++){ desks[i]=await desk(P); hook(desks[i],i); }
feeds[P].s1=SOS({ts:Date.now()-5e4}); feeds[P].s2=SOS({ts:Date.now()-4e4,lat:32.45}); for(const d of desks) await d.poll();
const evs=['s1','s2'], dead=new Set(), W={}, lines=[]; const log=(...a)=>{ if(VERB) console.log(op,...a); };
const note=(k,i,v)=>{ (W[k]=W[k]||[]).push({op,i,v}); };
const has=(d,id)=>id[0]==='s'||d.E(`!!_phGet("${id}")`);
const kinds=['fire','med','hazard','other','order'], keys=['act','hand','nat','near','prio','deb'];
const F={
 async call(i,d){ const w='קריאה '+op; const id=d.call(pick(kinds),w,{lat:32.43+R()/50,lng:35.04+R()/50}); evs.push(id); note('call|'+id,i,w); log(i,'call',id); },
 async step(i,d,id){ const k=pick(keys), v='צ'+op; d.E(`_flPut("${id}","${k}",{v:"${v}"})`); note('step|'+id+'|'+k,i,v); log(i,'step',id,k,v); },
 async multi(i,d,id){ const v=pick([['none'],['weapon'],['fire'],['life','weapon']]).filter(z=>d.E(`FL_DANGER.some(function(q){return q[0]==="${z}"})`)); if(!v.length) return; d.E(`_flPut("${id}","danger",{v:${JSON.stringify(v)}})`); note('step|'+id+'|danger',i,JSON.stringify(v)); log(i,'danger',id,v); },
 async upd(i,d,id){ const t='עדכון '+op; d.E(`(function(){var F=_flGet("${id}"),a=(((F.v.upd||{}).v)||[]).slice(-19); a.push({ts:Date.now(),t:"${t}"}); _flPut("${id}","upd",{v:a}); })()`); lines.push({k:'upd',id,i,op,t}); log(i,'upd',id); },
 async line(i,d,id){ const t='שורה '+op; if(!d.E(`!!_liveEvents["${id}"]`)) return; d.E(`respLog("${id}","${t}")`); lines.push({k:'resp',id,i,op,t}); log(i,'line',id); },
 async status(i,d,id){ const st=pick(['open','inprog','handled','closed']), n='הערה '+op; d.E(`(function(){var b=_boardLoad(),p=b.reviews["${id}"]||{}; b.reviews["${id}"]={status:'${st}',note:'${n}',out:'${st==='closed'?'טופל במקום':''}',at:_evT(),log:(p.log||[]).slice(-49).concat([{ts:_evT(),st:'${st}',note:'${n}'}]),resp:p.resp||[],d:p.d||{}}; _boardSave(b); boardRefresh();})()`); note('rev|'+id,i,st+'/'+n); log(i,'status',id,st); },
 async fwd(i,d,id){ const st=pick(['inprog','handled']), b4=d.E(`(_boardLoad().reviews["${id}"]||{}).status||'open'`), n='ק '+op; d.E(`_flStatus("${id}","${st}","${n}")`); if(({open:0,inprog:1,handled:2,closed:3})[b4]<({inprog:1,handled:2})[st]) note('rev|'+id,i,st+'/'+n); log(i,'fwd',id,b4,st); },
 async who(i,d,id){ const w='מטפל '+op; d.E(`(function(){var b=_boardLoad(),r=b.reviews["${id}"]||(b.reviews["${id}"]={}); r.d=r.d||{}; r.d.who="${w}"; _boardSave(b);})()`); note('who|'+id,i,w); log(i,'who',id); },
 async correct(i,d,id){ if(id[0]==='s') return; const st=d.E(`(_boardLoad().reviews["${id}"]||{}).status`); if(st==='closed') return; const w='תוקן '+op; d.E(`phOpen("${id}")`); if(!d.$('#ph-w')) return; d.$('#ph-w').value=w; if(R()<.5) d.E(`_phPick(${32.43+R()/50},${35.04+R()/50})`); d.E('phSave(false)'); if(d.$('#ph-w')){ d.E('_phShut()'); return; } note('call|'+id,i,w); log(i,'correct',id); },
 async team(i,d,id){ const r='r'+op; d.E(`(function(){var x=_flGet("${id}").v.team, v=((x&&x.v)||[]).slice(-19); v.push({u:"L${ri(3)}",n:"רון",id:"${r}",ts:Date.now(),s:_shMe(),st:"sent",lg:"sent"}); var n={v:v}; if(x&&x.na) n.na=x.na; _flPut("${id}","team",n);})()`); lines.push({k:'team',id,i,op,t:r}); log(i,'team',id,r); },
 async teamst(i,d,id){ const v=JSON.parse(d.E(`JSON.stringify(((_flGet("${id}").v.team||{}).v||[]).filter(function(r){return r.s===_shMe()}))`)); if(!v.length) return; const r=pick(v), st=pick(['go','no','ok']); d.E(`_flTeamRec("${id}","${r.id}",{st:"${st}",lg:"${st}"})`); note('tst|'+id+'|'+r.id,i,st); log(i,'teamst',id,r.id,st); },
 async teamna(i,d,id){ d.E(`(function(){var x=_flGet("${id}").v.team, n={na:"אין צורך ${op}"}; if(x&&Array.isArray(x.v)) n.v=x.v; _flPut("${id}","team",n);})()`); log(i,'teamna',id); },
 async del(i,d,id){ if(id[0]==='s'||R()<.4) return; d.E(`phDelete("${id}")`); const b=d.$('#ask-ok'); if(b) b.click(); if(!has(d,id)){ dead.add(id); log(i,'del',id); } },
 async off(i,d){ d.w.__off=d.w.__off?0:1; log(i,d.w.__off?'offline':'online'); if(!d.w.__off&&R()<.6) await d.go(); },
 async lose(i,d){ d.w.__lose=1+ri(3); log(i,'lose',d.w.__lose); d.E('_shGo(0)'); await tick(40); },
 async losep(i,d){ d.w.__loseput=1; log(i,'loseput'); d.E('_shGo(0)'); await tick(40); },
 async reload(i,d){ if(d.w.__lk) return; const store={...d.w.localStorage}, off=d.w.__off; d.w.__off=1; d.E('_sh.on=false'); d.w.close(); const n=await desk(P,{acct:d.acct,store}); hook(n,i); desks[i]=n; await n.poll(); log(i,'reload',off?'(was off)':''); },
 async clock(i,d){ if(NOSHIFT||d.w.__off) return; const m=pick([0,0,-15,7,40,-90]); d.E(`window.__D=window.__D||Date.now; Date.now=function(){return __D.call(Date)+${m*6e4};}`); d.w.__lose=0; d.w.__loseput=0; await d.go(); log(i,'clock',m); },
 async go(i,d){ if(!d.w.__off) await d.go(); else d.E('_shGo(0)'); log(i,'go'); },
 async kick(i,d){ d.E('_shGo(0)'); await tick(ri(12)); log(i,'kick'); },
 async slow(i,d){ d.w.__delay=pick([0,0,8,25,60]); log(i,'delay',d.w.__delay); },
 async poll(i,d){ d.E('loadLive(_curCityObj)'); await tick(5); },
 async open(i,d,id){ if(d.E(`!!_liveEvents["${id}"]`)) d.E(`openResponse("${id}")`); log(i,'open',id); },
 async shut(i,d){ d.E('closeResponse(true)'); },
};
const wt={call:7,step:18,multi:4,upd:7,line:10,status:9,fwd:5,who:4,correct:6,team:5,teamst:4,teamna:2,del:3,off:9,lose:5,losep:6,reload:3,clock:3,go:22,kick:10,slow:4,poll:3,open:4,shut:2}, bag=Object.entries(wt).flatMap(([k,n])=>Array(n).fill(k));
if(process.env.NO) for(const k of process.env.NO.split(',')) for(let i=bag.length-1;i>=0;i--) if(bag[i]===k) bag[i]='kick';
const bad=[];
for(op=1;op<=OPS;op++){ const i=ri(3), k=pick(bag), d=desks[i], alive=evs.filter(e=>has(d,e)), id=pick(alive.slice(-(+process.env.HOT||6))); const s0=s; if(SKIP.has(String(op))) { continue; } try{ await F[k](i,d,id); }catch(e){ bad.push('op '+op+' '+k+' threw '+e.stack.split('\n').slice(0,3).join(' ')); } }
op=OPS+1; for(const d of desks){ d.w.__off=0; d.w.__delay=0; d.w.__lose=0; d.w.__loseput=0; d.E('_sh.err={}'); }
for(let r=0;r<4;r++){ await D.db.exec(`update public.command_board_place set n=0,fn=0 where place='${P}'`); for(const d of desks) await d.go(); }
const sv=await D.get(desks[0].acct), rows=Object.fromEntries(sv.rows.map(r=>[r.id,r]));
const canon=(d)=>JSON.parse(d.E(`JSON.stringify((function(){var B=_boardLoad(),o={}; _shIds(B).forEach(function(id){ var L=_shL(B,id); if(L){ o[id]=JSON.parse(_shC([L.call,L.rev,L.flow,L.resp,L.hist])); } }); return o; })())`));
const hs=(o)=>{ for(const k in o) o[k][4].sort((a,b)=>a.ts-b.ts||(a.note<b.note?-1:1)); return o; }; const C=desks.map(canon).map(hs), srv=hs(JSON.parse(desks[0].E(`(function(){ var R=JSON.parse(${JSON.stringify(JSON.stringify(sv.rows))}), o={}; R.forEach(function(r){ var x=_shR(r); o[r.id]=JSON.parse(_shC([x.call,x.rev,x.flow,x.resp,x.hist])); }); return JSON.stringify(o); })()`)));
desks.forEach((d,i)=>{ const n=d.E('_shDirty().length'); if(n) bad.push('desk '+i+' still dirty '+d.E('_shDirty().join()')+' err '+d.E('JSON.stringify(_sh.err)')+' no='+d.E('_sh.no'));
 for(const id of new Set([...Object.keys(C[i]),...Object.keys(srv)])){ const a=C[i][id], b=srv[id]; if(JSON.stringify(a)!==JSON.stringify(b)){ const nm=['call','rev','flow','resp','hist']; bad.push(`desk ${i} differs from server on ${id}: `+(!a?'missing here':!b?'missing on server':nm.filter((_,q)=>JSON.stringify(a[q])!==JSON.stringify(b[q])).map((z)=>z+' '+JSON.stringify(a[nm.indexOf(z)]).slice(0,300)+' <> '+JSON.stringify(b[nm.indexOf(z)]).slice(0,300)).join('; '))); } } });
const told=(i,o)=>T[i].some(([p,t])=>p>=o&&/במסך אחר|בשני מסכים|לא נמחקה/.test(t))||T.some(a=>a.some(([p,t])=>p>=o&&/בשני מסכים/.test(t)));
for(const [k,a] of Object.entries(W)){ const [t,id,x]=k.split('|'), r=rows[id], l=a[a.length-1]; if(!r){ if(!dead.has(id)) bad.push('event vanished '+id); continue; } let v;
 if(t==='call') v=r.call.w; if(t==='rev') v=r.rev.status+'/'+r.rev.note; if(t==='who') v=r.rev.who; if(t==='step') v=x==='danger'?JSON.stringify((r.flow[x]||{}).v):(r.flow[x]||{}).v; if(t==='tst') v=((r.flow.team||{}).v||[]).filter(z=>z.id===x).map(z=>z.st)[0];
 if(v!==l.v&&!(x==='nat')&&!(t==='rev'&&/^open/.test(l.v)&&/^inprog/.test(v))) (told(l.i,l.op)?(process.env.M?bad:[]):bad).push(`LOST ${told(l.i,l.op)?'(told) ':'SILENT '}${k}: last by desk ${l.i} op ${l.op} = ${l.v}, server has ${v}; history ${JSON.stringify(a.slice(-4))}`); }
for(const l of lines){ const r=rows[l.id]; if(!r) continue; const ok=l.k==='resp'?r.resp.some(z=>z.endsWith(l.t)):l.k==='upd'?((r.flow.upd||{}).v||[]).some(z=>z.t===l.t):((r.flow.team||{}).v||[]).some(z=>z.id===l.t); if(!ok&&!T[l.i].some(([p,t])=>p>=l.op&&/לא נמחקה/.test(t))&&!((l.k==='upd'||l.k==='team')&&((r.flow[l.k]||{}).v||[]).length>=20)) bad.push(`LOST LINE ${l.k} ${l.id} desk ${l.i} op ${l.op} ${l.t}`); if(l.k==='resp'&&r.resp.filter(z=>z.endsWith(l.t)).length>1) bad.push('DOUBLED '+l.t); }
const v0=sv.ver; for(let q=0;q<4;q++) for(const d of desks) await d.go(); await tick(300); const v1=(await D.get(desks[0].acct)).ver; if(v1!==v0) bad.push('writes when idle '+v0+'>'+v1);
for(const d of desks) if(d.errors.length) bad.push('script error '+d.errors[0]); if(errs.length) bad.push(errs[0].slice(0,400));
console.log('seed',SEED,'ops',OPS,'events',evs.length,'ver',v0,'toasts',T.map(a=>a.length).join('/'),bad.length?'FAIL '+bad.length:'OK'); for(const b of bad.slice(0,+process.env.N||6)) console.log('   ',b);
process.exit(bad.length?1:0);
