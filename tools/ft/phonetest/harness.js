/* The test app for real phones (not the app people use): the finished next version, whole and unchanged, in an app of its own beside the real one. This is all that
   is added: who is phone 1 and who is phone 2, two made-up people, a link between just the two of them, and an end date. No real phone number (000000000…), no sign-in, nobody else is
   alerted. (c) 2027 3Shamrocks Studio (Dave Markovich). All rights reserved. */
(function(){
  var UNTIL=__UNTIL__, KEY='__KEY__', L=window.localStorage, g=function(k){ try{ return L.getItem(k)||''; }catch(e){ return ''; } }, role=g('pt_role'), n=+g('pt_round')||0;
  var css='position:fixed;inset:0;z-index:2147483647;background:#0A1628;color:#fff;font:600 17px/1.5 system-ui,sans-serif;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:14px;padding:24px;text-align:center;direction:ltr';
  if(Date.now()>UNTIL||g('pt_over')){ document.write('<body style="'+css+'"><div>This test is over.<br>You can delete this app.</div></body>'); document.close(); try{ window.stop(); }catch(e){} return; }
  function seed(r){
    var me='Test '+r, rnd=function(){ var a=new Uint8Array(12); crypto.getRandomValues(a); return Array.prototype.map.call(a,function(x){ return ('0'+x.toString(16)).slice(-2); }).join(''); };
    L.clear(); L.setItem('pt_round',String(n)); L.setItem('pt_role',r); L.setItem('shomerTourDone','1'); if(r==='1') L.setItem('shomerCouncilAsk','shilat');
    L.setItem('shomer_state_v1',JSON.stringify({onboarded:true,lang:'__LANG__',user:{name:me,inviteName:me,phone:'000000000'+r,ageBand:'18_39'},ageAsked:true,consent:{share:true,tos:true,ts:Date.now(),ver:'2026-07-10-draft'},SHOMER:{myName:me,myCode:'',pairs:[]},circles:[{id:'c1',name:'Test',type:'family'}],circleMembers:[],sosSalt:rnd(),partnerSalts:{},security:{phoneVerified:true},sos:{countdown:10},volPractice:{passes:3,v:453,lock:1,a11y:1,ls:1,fsi:1},_lastVerSeen:'__VER__'}));
    location.reload();
  }
  function pick(){
    var d=document.createElement('div'); d.id='pt-pick'; d.style.cssText=css;
    d.innerHTML='<div style="font-size:26px;font-weight:800">SH\u2721MER TEST</div><div>Which phone is this?</div>'; 
    [['1','Phone 1: I press SOS'],['2','Phone 2: it has to ring']].forEach(function(x){ var b=document.createElement('button'); b.id='pt-'+x[0]; b.textContent=x[1]; b.style.cssText='width:100%;max-width:320px;padding:18px;border:0;border-radius:14px;background:#E0A828;color:#0A1628;font:800 18px system-ui'; b.onclick=function(){ seed(x[0]); }; d.appendChild(b); });
    document.body.appendChild(d);
  }
  var armed=0, t0=Date.now(), KEYS={};   /* the yellow line: how it stands; two taps on it end the test and erase it */
  function line(t){ var e=document.getElementById('pt-line'); if(!e){ e=document.createElement('button'); e.id='pt-line'; e.style.cssText='position:fixed;left:50%;bottom:2px;transform:translateX(-50%);z-index:2147483000;background:#E0A828;color:#0A1628;font:800 12px system-ui;padding:5px 14px;border:0;border-radius:11px;direction:ltr;white-space:nowrap'; e.onclick=function(){ if(Date.now()-armed<6000) return finish(); armed=Date.now(); e.textContent='Tap again to finish and erase'; setTimeout(function(){ link(); },6200); }; document.body.appendChild(e); } if(Date.now()-armed>6000&&e.textContent!==t) e.textContent=t; }
  function keep(){ try{ [FB._sosFeedKey,FB._hb&&FB._hb.id,FB._rl&&FB._rl.hb&&FB._rl.hb.id,FB._rl&&FB._rl.d1&&FB._rl.d1.id,FB._rl&&FB._rl.sf&&FB._rl.sf.id].forEach(function(k){ if(k&&!KEYS[k]){ KEYS[k]=1; var a=(g('pt_keys')||'').split(',').filter(Boolean); if(a.indexOf(k)<0){ a.push(k); L.setItem('pt_keys',a.join(',')); } } }); }catch(e){} }
  function finish(){   /* everything this phone wrote goes, with the app's own "delete my account" */
    var e=document.getElementById('pt-line'); e.disabled=true; e.textContent='Erasing...'; keep(); var q=[];
    if(typeof sosPhase!=='undefined'&&sosPhase==='active') try{ sosImOk(); }catch(x){}
    (g('pt_keys')||'').split(',').filter(Boolean).forEach(function(k){ q.push(fbRestWrite('DELETE','dashfeed/'+k).catch(function(){}).then(function(){ return fbRestWrite('DELETE','dashown/'+k).catch(function(){}); })); });
    if(role==='1') gdState().pairs.forEach(function(p){ if(p.token) q.push(fbRestWrite('DELETE','invites/'+p.token).catch(function(){})); });
    try{ var U=FB.uid, sh=function(x){ return String(x||'').slice(0,16); }; q.push(fbRestWrite('DELETE','invites/'+sosChan(U,sosSalt())).catch(function(){})); gdState().pairs.forEach(function(p){ if(p.partnerUid){ q.push(fbRestWrite('DELETE','invites/salt_'+sh(U)+'_'+sh(p.partnerUid)).catch(function(){})); q.push(fbRestWrite('DELETE','ping/'+p.partnerUid+'/'+U).catch(function(){})); } }); gdState().pairs.length=0; saveStore(); }catch(x){}   /* nothing left to heal a link that is being erased */
    Promise.race([Promise.all(q),new Promise(function(r){ setTimeout(r,8000); })]).then(function(){ L.setItem('pt_over','1'); window.confirm=function(){ return true; }; deleteAccount(); });
  }
  function linked(){ try{ return gdState().pairs.some(function(p){ return p.linked&&!p.awaitConfirm; }); }catch(e){ return false; } }
  var asked=false, tries=0, MAX=6, T=function(k){ return KEY+(k?String(k):''); }, rec=function(k){ return fbRestGet('invites/'+T(k)).then(function(s){ return s&&s.val?s.val():null; }); };
  function up(){ try{ return FB.ready&&FB._authReady; }catch(e){ return false; } }
  function link(){
    var P='TEST PHONE '+role+': '; keep();
    if(linked()) return line(P+'ready');
    if(!up()) return line(P+(Date.now()-t0>25000?'no connection, check the internet':'starting'));
    if(tries>=MAX) return line(P+'delete this app on both phones and install again');
    line(P+(role==='1'?'waiting for phone 2':'looking for phone 1')); if(asked) return;
    if(role==='1'){
      if(gdState().pairs.some(function(p){ return p.token===T(n); })) return; asked=true;
      rec(n).then(function(v){
        if(v&&v.fromUid!==FB.uid){ n++; tries++; L.setItem('pt_round',String(n)); asked=false; return; }   /* used by an earlier try: the next one, nothing is written over */
        var real=invTok, many=INV_BATCH, rnd=Math.random, back=function(){ invTok=real; INV_BATCH=many; }; invTok=function(){ return T(n); }; INV_BATCH=1; Math.random=function(){ return 0.5; }; var sent;
        try{ sent=shareInvite({name:'',phone:'',batch:true,prep:true}); }finally{ Math.random=rnd; }   /* one invite, and the 4-digit code both phones know: 5500 */
        return sent.then(function(r){ back(); if(r) r.commit(); else tries++; setTimeout(function(){ asked=false; },r?0:20000); },function(){ back(); tries++; setTimeout(function(){ asked=false; },20000); });
      }).catch(function(){ setTimeout(function(){ asked=false; },5000); });
    } else {
      var open=function(){ return document.getElementById('gd-accept').getAttribute('aria-hidden')==='false'||gdState().pairs.length>0; };
      if(open()) return; asked=true;
      (function last(k,v){ return rec(k).then(function(w){ return w&&k<MAX?last(k+1,w):{k:w?k:k-1,v:w||v}; }); })(0,null).then(function(o){ asked=false; if(!o.v||o.v.acceptedBy||linked()||open()) return;   /* the newest try of phone 1 */
        L.setItem('shomer_pending_invite',JSON.stringify({tok:T(o.k),nm:'Test 1',code:'5500',gb:'',ts:Date.now()})); gdCheckInviteParam(); }).catch(function(){ asked=false; });
    }
  }
  document.addEventListener('DOMContentLoaded',function(){ if(!role) return pick(); try{ drillSuppressed=function(){ return true; }; }catch(e){} setInterval(function(){ try{ link(); }catch(e){} },3000); });
})();
