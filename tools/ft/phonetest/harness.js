/* The test app for real phones (not the app people use): the finished next version, whole and unchanged, in an app of its own beside the real one. This is all that
   is added: who is phone 1 and who is phone 2, two made-up people, a link between just the two of them, and an end date. No real phone number (000000000…), no sign-in, nobody else is
   alerted. (c) 2027 3Shamrocks Studio (Dave Markovich). All rights reserved. */
(function(){
  var UNTIL=__UNTIL__, KEY='__KEY__', L=window.localStorage, g=function(k){ try{ return L.getItem(k)||''; }catch(e){ return ''; } }, role=g('pt_role'), n=+g('pt_round')||0, tok=KEY+(n?String(n):'');
  var css='position:fixed;inset:0;z-index:2147483647;background:#0A1628;color:#fff;font:600 17px/1.5 system-ui,sans-serif;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:14px;padding:24px;text-align:center;direction:ltr';
  if(Date.now()>UNTIL){ document.write('<body style="'+css+'"><div>This test is over.<br>You can delete this app.</div></body>'); document.close(); try{ window.stop(); }catch(e){} return; }
  function seed(r){
    var me='Test '+r, rnd=function(){ var a=new Uint8Array(12); crypto.getRandomValues(a); return Array.prototype.map.call(a,function(x){ return ('0'+x.toString(16)).slice(-2); }).join(''); };
    L.clear(); L.setItem('pt_round',String(n)); L.setItem('pt_role',r); L.setItem('shomerTourDone','1'); if(r==='1') L.setItem('shomerCouncilAsk','shilat');
    L.setItem('shomer_state_v1',JSON.stringify({onboarded:true,lang:'__LANG__',user:{name:me,inviteName:me,phone:'000000000'+r,ageBand:'18_39'},ageAsked:true,consent:{share:true,tos:true,ts:Date.now(),ver:'2026-07-10-draft'},SHOMER:{myName:me,myCode:'',pairs:[]},circles:[{id:'c1',name:'Test',type:'family'}],circleMembers:[],sosSalt:rnd(),partnerSalts:{},security:{phoneVerified:true},sos:{countdown:10},_lastVerSeen:'__VER__'}));
    location.reload();
  }
  function pick(){
    var d=document.createElement('div'); d.id='pt-pick'; d.style.cssText=css;
    d.innerHTML='<div style="font-size:26px;font-weight:800">SH\u2721MER TEST</div><div>Which phone is this?</div>'; 
    [['1','Phone 1: I press SOS'],['2','Phone 2: it has to ring']].forEach(function(x){ var b=document.createElement('button'); b.id='pt-'+x[0]; b.textContent=x[1]; b.style.cssText='width:100%;max-width:320px;padding:18px;border:0;border-radius:14px;background:#E0A828;color:#0A1628;font:800 18px system-ui'; b.onclick=function(){ seed(x[0]); }; d.appendChild(b); });
    document.body.appendChild(d);
  }
  function line(t){ var e=document.getElementById('pt-line'); if(!e){ e=document.createElement('div'); e.id='pt-line'; e.style.cssText='position:fixed;left:50%;bottom:2px;transform:translateX(-50%);z-index:2147483000;background:#E0A828;color:#0A1628;font:800 11px system-ui;padding:2px 10px;border-radius:9px;direction:ltr;pointer-events:none;white-space:nowrap'; document.body.appendChild(e); } if(e.textContent!==t) e.textContent=t; }
  function linked(){ try{ return gdState().pairs.some(function(p){ return p.linked&&!p.awaitConfirm; }); }catch(e){ return false; } }
  var asked=false;
  function link(){
    if(linked()) return line('TEST PHONE '+role+': ready');
    line('TEST PHONE '+role+': '+(role==='1'?'waiting for phone 2':'looking for phone 1')); if(!(window.FB&&FB.ready||typeof FB!=='undefined'&&FB.ready&&FB._authReady)) return;
    if(role==='1'){
      if(asked||gdState().pairs.some(function(p){ return p.token===tok; })) return; asked=true;
      var real=invTok, first=true, rnd=Math.random; invTok=function(){ if(first){ first=false; return tok; } return real(); };
      Math.random=function(){ return 0.5; }; var sent; try{ sent=shareInvite({name:'',phone:'',batch:true,prep:true}); }finally{ Math.random=rnd; }   /* the 4-digit code both phones know: 5500 */
      sent.then(function(r){ invTok=real; if(r) r.commit(); else asked=false; },function(){ invTok=real; asked=false; });
    } else {
      if(document.getElementById('gd-accept').getAttribute('aria-hidden')==='false'||gdState().pairs.length) return;
      fbRestGet('invites/'+tok).then(function(s){ var v=s&&s.val?s.val():null; if(!v||v.acceptedBy||linked()||gdState().pairs.length||document.getElementById('gd-accept').getAttribute('aria-hidden')==='false') return;
        L.setItem('shomer_pending_invite',JSON.stringify({tok:tok,nm:'Test 1',code:'5500',gb:'',ts:Date.now()})); gdCheckInviteParam(); }).catch(function(){});
    }
  }
  document.addEventListener('DOMContentLoaded',function(){ if(!role) return pick(); try{ drillSuppressed=function(){ return true; }; }catch(e){} setInterval(function(){ try{ link(); }catch(e){} },3000); });
})();
