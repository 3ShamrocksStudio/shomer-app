/* SH✡MER - DANGER ZONES (v452) - © 2026 3Shamrocks Studio (Dave Markovich). All rights reserved.

   When the user's own GPS position enters an OFFICIAL no-entry zone, the app beeps once, buzzes once
   and shows a calm card: call police, take me out of here, SOS. Optionally (OFF by default, Settings)
   the user's linked My SHOMER contacts get a push and see the user's live position until the user
   leaves the zone or 2 hours pass.

   ZONES: zones/danger-zones.json. ONLY official, public, verifiable designations, each with its own
   source, licence and date. New zones are data, not code: add an entry with id, active, name, warn,
   police, source and a GeoJSON (Multi)Polygon geometry, and it works with no code change.

   PRIVACY (data & privacy policy, 28 Oct): nothing is written anywhere unless the user switched
   "Tell my SHOMER contacts" on. Then the position goes ONLY into presence/<uid>.dz, which the rules
   let only the user's own linked SHOMERs read (the same place they already read the user's position
   from). It is never written to dashfeed, events, palerts or any Command/dashboard path. It stops on
   exit or after 2 hours. The test mode sends nothing at all.

   Runs on every GPS fix of the app's own location watch, i.e. while the app is open. No new
   permission: no background location was added. */
(function(){
'use strict';
var DZ_URL='zones/danger-zones.json';
var DZ_BEEP_MS=10*60000;          /* beep + buzz at most once per 10 minutes per zone */
var DZ_SHARE_MS=2*3600000;        /* contacts see the live position for at most 2 hours */
var DZ_PEER_FRESH=10*60000;       /* a contact's zone record older than this (no heartbeat) = stale */
var DZ={zones:[],loaded:false,cur:null,lastSafe:null,share:null,peerSeen:{},peerOpen:null,pend:null,test:false};
window.DZ=DZ;

function L(){ try{ return currentLang; }catch(e){ return 'he'; } }
function T(he,ar,en){ var l=L(); return l==='he'?he:l==='ar'?ar:en; }
function TX(o){ if(!o) return ''; var l=L(); return o[l]||o.en||o.he||''; }
function S(){ try{ SS.dz=SS.dz||{}; return SS.dz; }catch(e){ return {}; } }
function setOn(){ try{ return !!(SS.settings&&SS.settings.dzTell); }catch(e){ return false; } }
function esc(s){ try{ return ESC(s); }catch(e){ return String(s==null?'':s).replace(/[&<>"']/g,''); } }
function save(){ try{ saveStore(); }catch(e){} }

/* ── data ── */
function prep(z){
  var g=z&&z.geometry; if(!g||!g.coordinates) return null;
  var polys=g.type==='Polygon'?[g.coordinates]:g.type==='MultiPolygon'?g.coordinates:null; if(!polys) return null;
  z._p=polys.map(function(rings){ var b=[180,90,-180,-90];
    rings[0].forEach(function(c){ if(c[0]<b[0])b[0]=c[0]; if(c[1]<b[1])b[1]=c[1]; if(c[0]>b[2])b[2]=c[0]; if(c[1]>b[3])b[3]=c[1]; });
    return {r:rings,b:b}; });
  if(!z.bbox){ var B=[180,90,-180,-90]; z._p.forEach(function(p){ B[0]=Math.min(B[0],p.b[0]); B[1]=Math.min(B[1],p.b[1]); B[2]=Math.max(B[2],p.b[2]); B[3]=Math.max(B[3],p.b[3]); }); z.bbox=B; }
  return z;
}
function dzLoad(){
  try{
    fetch(DZ_URL,{cache:'no-cache'}).then(function(r){ if(!r.ok) throw 0; return r.json(); }).then(function(j){
      var zs=((j&&j.zones)||[]).filter(function(z){ return z&&z.active!==false&&z.id&&z.source&&z.source.url; }).map(prep).filter(Boolean);
      DZ.zones=zs; DZ.loaded=true;
      try{ if(userLat!=null) dzCheck(); }catch(e){}
    }).catch(function(){ setTimeout(dzLoad,60000); });
  }catch(e){}
}

/* ── geometry (lng,lat order as in GeoJSON) ── */
function inRing(x,y,ring){ var ins=false; for(var i=0,j=ring.length-1;i<ring.length;j=i++){ var xi=ring[i][0],yi=ring[i][1],xj=ring[j][0],yj=ring[j][1];
  if(((yi>y)!==(yj>y)) && (x<(xj-xi)*(y-yi)/(yj-yi)+xi)) ins=!ins; } return ins; }
function inPoly(x,y,p){ if(x<p.b[0]||x>p.b[2]||y<p.b[1]||y>p.b[3]) return false; if(!inRing(x,y,p.r[0])) return false;
  for(var h=1;h<p.r.length;h++){ if(inRing(x,y,p.r[h])) return false; } return true; }
/* nearest point on the polygon's edge, in metres (local flat projection - fine at these sizes) */
function edgeInfo(lat,lng,p){
  var kx=111320*Math.cos(lat*Math.PI/180), ky=110574, best=Infinity, bx=0, by=0;
  p.r.forEach(function(ring){ for(var i=0;i<ring.length-1;i++){
    var ax=(ring[i][0]-lng)*kx, ay=(ring[i][1]-lat)*ky, cx=(ring[i+1][0]-lng)*kx, cy=(ring[i+1][1]-lat)*ky;
    var dx=cx-ax, dy=cy-ay, L2=dx*dx+dy*dy, t=L2?Math.max(0,Math.min(1,-(ax*dx+ay*dy)/L2)):0;
    var px=ax+t*dx, py=ay+t*dy, d=px*px+py*py; if(d<best){ best=d; bx=px; by=py; } } });
  var dist=Math.sqrt(best);
  /* a point 120 m beyond the edge, straight out from where we stand */
  var f=dist>0?(dist+120)/dist:1;
  return {d:dist, out:[lat+(by*f)/ky, lng+(bx*f)/kx]};
}
function dzLocate(lat,lng){
  for(var i=0;i<DZ.zones.length;i++){ var z=DZ.zones[i], b=z.bbox;
    if(lng<b[0]||lng>b[2]||lat<b[1]||lat>b[3]) continue;
    for(var k=0;k<z._p.length;k++){ if(inPoly(lng,lat,z._p[k])) return {z:z,p:z._p[k]}; } }
  return null;
}
window.dzLocate=dzLocate;

/* ── the user's own position: called on every fix of the app's location watch ── */
function dzCheck(acc){
  if(!DZ.loaded||!DZ.zones.length) return;
  var lat, lng; try{ lat=userLat; lng=userLng; }catch(e){ return; }
  if(lat==null||lng==null||!isFinite(lat)||!isFinite(lng)) return;
  var hit=dzLocate(lat,lng), now=Date.now();
  if(!hit){
    /* leaving: only once clearly outside, so a fix wobbling across the line does not flap */
    if(DZ.cur&&DZ.cur.p&&edgeInfo(lat,lng,DZ.cur.p).d<Math.max(25,Math.min(+acc||50,150))) return;
    DZ.lastSafe={lat:lat,lng:lng,ts:now};
    if(DZ.cur) dzExit();
    return;
  }
  if(DZ.cur&&DZ.cur.id===hit.z.id){ DZ.cur.lat=lat; DZ.cur.lng=lng; return; }
  /* entering: only once we are clearly inside (GPS jitter on a road along the line must not fire) */
  var margin=Math.max(25,Math.min(+acc||50,150));
  if(edgeInfo(lat,lng,hit.p).d<margin) return;
  dzEnter(hit,lat,lng);
}
window.dzCheck=dzCheck;

function dzEnter(hit,lat,lng){
  var z=hit.z, now=Date.now();
  DZ.cur={id:z.id,z:z,p:hit.p,since:now,lat:lat,lng:lng};
  var st=S(); st.lastBeep=st.lastBeep||{};
  var loud=(now-(st.lastBeep[z.id]||0))>DZ_BEEP_MS;
  if(loud){ st.lastBeep[z.id]=now; save(); }
  /* contacts first (opt-in only) - they must not wait for the card */
  if(setOn()&&loud) dzShareStart(z);
  else if(setOn()&&!DZ.share) dzShareStart(z,true);   /* re-entry inside 10 min: keep sharing, no second push */
  /* a system notification only when the app is in the background (on screen, the card is enough) */
  if(loud&&document.visibilityState==='hidden'){ try{ if(SS&&SS.onboarded) pushNotify('SH✡MER', TX(z.warn), 'dz-'+z.id); }catch(e){} }
  dzShowWhenClear(loud);
}
function dzExit(){
  var was=DZ.cur; DZ.cur=null; DZ.pend=null;
  var c=document.getElementById('dz-card'); if(c&&!DZ.test) dzCloseCard();
  if(DZ.share) dzShareStop(true, was&&was.z);
}
/* never over onboarding, never while the user is typing, never over a live SOS */
function dzBlocked(){
  try{ if(typeof popupTypingOrSetup==='function'&&popupTypingOrSetup()) return true; }catch(e){}
  try{ if(!(SS&&SS.onboarded)) return true; }catch(e){}
  try{ if(typeof _emergencyBusy==='function'&&_emergencyBusy()) return true; }catch(e){}
  return false;
}
function dzShowWhenClear(loud){
  DZ.pend={loud:loud,tries:0};
  (function tick(){
    if(!DZ.pend||!DZ.cur) return;
    if(dzBlocked()){ if(++DZ.pend.tries<200) setTimeout(tick,3000); return; }
    var l=DZ.pend.loud; DZ.pend=null;
    if(l) dzAlertSound();
    dzOpenCard(DZ.cur.z,false);
  })();
}

/* one short two-tone beep + one buzz. Plays even with "live event sounds" off: this is a safety warning. */
function dzAlertSound(){
  try{ if(navigator.vibrate) navigator.vibrate([260,120,260]); }catch(e){}
  try{
    var C=window.AudioContext||window.webkitAudioContext; if(!C) return;
    var ctx=DZ._ctx&&DZ._ctx.state!=='closed'?DZ._ctx:(DZ._ctx=new C()); if(ctx.state==='suspended') ctx.resume();
    var t0=ctx.currentTime, m=ctx.createGain(); m.connect(ctx.destination); m.gain.value=.22;
    [[988,0],[740,.24],[988,.48]].forEach(function(n){ var o=ctx.createOscillator(), g=ctx.createGain(); o.type='square'; o.frequency.value=n[0];
      g.gain.setValueAtTime(.0001,t0+n[1]); g.gain.exponentialRampToValueAtTime(.9,t0+n[1]+.015); g.gain.exponentialRampToValueAtTime(.0001,t0+n[1]+.2);
      o.connect(g); g.connect(m); o.start(t0+n[1]); o.stop(t0+n[1]+.22); });
  }catch(e){}
}

/* ── the card the user sees ── */
function dzCloseCard(){ var e=document.getElementById('dz-card'); if(e){ e.remove(); try{ shHistDrop(); }catch(_){} } if(DZ.test){ DZ.test=false; } }
window.dzCloseCard=dzCloseCard;
function ico(k){ var P={
  phone:'<path d="M5 4h4l2 5-2.5 1.5a11 11 0 0 0 5 5L15 13l5 2v4a2 2 0 0 1-2 2A16 16 0 0 1 3 6a2 2 0 0 1 2-2" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round"/>',
  out:'<path d="M14 4h5v16h-5M10 8l-4 4 4 4M6 12h10" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>',
  sos:'<path d="M7 18v-6a5 5 0 0 1 10 0v6" fill="none" stroke="currentColor" stroke-width="2"/><path d="M5 18h14v3H5zM12 3v2M4.2 6.2l1.4 1.4M19.8 6.2l-1.4 1.4" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>',
  pin:'<path d="M12 21s7-6.2 7-11a7 7 0 1 0-14 0c0 4.8 7 11 7 11Z" fill="none" stroke="currentColor" stroke-width="2"/><circle cx="12" cy="10" r="2.6" fill="currentColor"/>'};
  return '<svg viewBox="0 0 24 24" width="24" height="24" aria-hidden="true">'+P[k]+'</svg>'; }
function dzOpenCard(z,test){
  dzCloseCard(); DZ.test=!!test;
  var pol=z.police||'100';
  var d=document.createElement('div'); d.id='dz-card'; d.className='ga-pick'; d.style.zIndex='99999';   /* above the update card (99998), below every SOS layer (100000+) */ d.setAttribute('role','alertdialog'); d.setAttribute('aria-modal','true');
  d.innerHTML='<div class="ga-card" style="border-color:#D98A00">'
   +'<div class="ga-hd"><b>'+esc(TX(z.warn))+'</b><button type="button" class="ga-x" aria-label="close">✕</button></div>'
   +(test?'<div class="ga-st" style="color:#E0A828;font-weight:800">'+T('בדיקה בלבד - שום דבר לא נשלח ואף אחד לא מקבל התראה.','تجربة فقط - لا يُرسل شيء ولا يتلقى أحد تنبيهًا.','Test only - nothing is sent and nobody is alerted.')+'</div>'
        :(setOn()?'<div class="ga-st">'+T('השומרים שלך עודכנו ורואים את מיקומך עד שתצאו מהשטח (עד שעתיים).','تم إبلاغ حُرّاسك ويرون موقعك حتى تخرجوا من المنطقة (حتى ساعتين).','Your SHOMERs were told and see your location until you leave (up to 2 hours).')+'</div>':''))
   +'<button type="button" class="ga-btn ga-check" data-a="police"><span class="ga-bi">'+ico('phone')+'</span><span><b>'+T('התקשרו למשטרה ('+pol+')','اتصلوا بالشرطة ('+pol+')','Call police ('+pol+')')+'</b></span></button>'
   +'<button type="button" class="ga-btn ga-alert" data-a="out"><span class="ga-bi">'+ico('out')+'</span><span><b>'+T('הוציאו אותי מכאן','أخرجوني من هنا','Get me out of here')+'</b><small>'+T('ניווט חזרה לנקודה הבטוחה האחרונה','ملاحة إلى آخر نقطة آمنة','Directions back to the last safe point')+'</small></span></button>'
   +'<button type="button" class="ga-btn ga-alarm" data-a="sos"><span class="ga-bi">'+ico('sos')+'</span><span><b>SOS</b></span></button>'
   +'</div>';
  document.body.appendChild(d); try{ shHistPush(); }catch(e){}
  d.querySelector('.ga-x').onclick=dzCloseCard;
  d.querySelectorAll('.ga-btn').forEach(function(b){ b.onclick=function(){ dzAction(b.getAttribute('data-a'),z,pol); }; });
}
function dzAction(a,z,pol){
  var test=DZ.test;
  if(a==='police'){
    if(test){ try{ toast(T('בבדיקה לא מחייגים. בהתראה אמיתית: חיוג ל-'+pol,'في التجربة لا يتم الاتصال. في تنبيه حقيقي: اتصال بـ'+pol,'Test: no call. In a real alert this dials '+pol),'amb'); }catch(e){} return; }
    try{ callNum(pol); }catch(e){ location.href='tel:'+pol; } return;
  }
  if(a==='out'){
    var t=dzExitTarget();
    if(!t){ try{ toast(T('אין מיקום עדיין - נסו שוב בעוד רגע','لا يوجد موقع بعد - حاولوا بعد لحظة','No location yet - try again in a moment'),'amb'); }catch(e){} return; }
    if(test){ try{ toast(T('בבדיקה לא נפתח ניווט. בהתראה אמיתית: ניווט אל '+t.lat.toFixed(4)+', '+t.lng.toFixed(4),'في التجربة لا تُفتح الملاحة. في تنبيه حقيقي: ملاحة إلى '+t.lat.toFixed(4)+', '+t.lng.toFixed(4),'Test: no directions opened. In a real alert: directions to '+t.lat.toFixed(4)+', '+t.lng.toFixed(4)),'amb'); }catch(e){} return; }
    try{ window.open('https://www.google.com/maps/dir/?api=1&destination='+t.lat.toFixed(5)+','+t.lng.toFixed(5)+'&travelmode=driving','_blank','noopener'); }catch(e){}
    return;
  }
  if(a==='sos'){
    if(test){ try{ toast(T('בבדיקה לא מופעל SOS. בהתראה אמיתית: SOS רגיל עם ספירת ביטול.','في التجربة لا يُفعَّل SOS. في تنبيه حقيقي: SOS عادي مع عدّ تنازلي للإلغاء.','Test: no SOS. In a real alert: a normal SOS with its cancel countdown.'),'amb'); }catch(e){} return; }
    dzCloseCard(); try{ triggerSOS(); }catch(e){}
  }
}
/* last point we saw outside every zone (recent and not far), else the nearest way out of this polygon */
function dzExitTarget(){
  var lat, lng; try{ lat=userLat; lng=userLng; }catch(e){}
  var s=DZ.lastSafe, now=Date.now();
  if(s&&(now-s.ts)<6*3600000&&(lat==null||(typeof distMeters==='function'?distMeters(lat,lng,s.lat,s.lng):0)<40000)) return {lat:s.lat,lng:s.lng};
  if(lat==null) return null;
  var h=dzLocate(lat,lng); if(!h) return s?{lat:s.lat,lng:s.lng}:null;
  var e=edgeInfo(lat,lng,h.p); return {lat:e.out[0],lng:e.out[1]};
}
window.dzExitTarget=dzExitTarget;

/* ── telling the user's own My SHOMER contacts (opt-in) ── */
function linkedPairs(){ try{ return (gdState().pairs||[]).filter(function(p){ return p&&p.partnerUid&&p.linked&&!p.pending; }); }catch(e){ return []; } }
function myName(){ try{ return ((SS.user&&SS.user.name)||'').slice(0,40); }catch(e){ return ''; } }
function canSend(){ try{ if(typeof isReviewAccount==='function'&&isReviewAccount()) return false; return !!(FB&&FB.ready&&FB.uid); }catch(e){ return false; } }
function dzShareStart(z,quiet){
  var now=Date.now();
  DZ.share={z:z.id,since:now,until:now+DZ_SHARE_MS};
  dzRepublish();
  if(quiet||!canSend()) return;
  var nm=myName()||T('שומר/ת שלך','حارسك','Your SHOMER');
  linkedPairs().forEach(function(p){
    try{ (window.fbAlarmSend||function(r){ return fbRestWrite('POST','alarms',r); })({fromUid:FB.uid,toUid:p.partnerUid,ts:now,tag:'dz',
      title:'SH✡MER - '+nm,
      body:T(nm+' נכנס/ה ל'+(z.name&&z.name.he||'')+'. פתחו לראות איפה ואיך לעזור.', nm+' دخل/ت '+(z.name&&z.name.ar||'')+'. افتحوا لتروا أين وكيف تساعدون.', nm+' entered '+(z.name&&z.name.en||'')+'. Open to see where and how to help.')}).catch(function(){}); }catch(e){}
  });
}
function dzShareStop(left,z){
  var had=DZ.share; DZ.share=null; dzRepublish();
  if(!had||!left||!canSend()||!z) return;
  var nm=myName()||T('שומר/ת שלך','حارسك','Your SHOMER');
  linkedPairs().forEach(function(p){
    try{ (window.fbAlarmSend||function(r){ return fbRestWrite('POST','alarms',r); })({fromUid:FB.uid,toUid:p.partnerUid,ts:Date.now(),tag:'dz',
      title:'SH✡MER - '+nm,
      body:T(nm+' יצא/ה מ'+(z.name&&z.name.he||'')+'. שיתוף המיקום הופסק.', nm+' خرج/ت من '+(z.name&&z.name.ar||'')+'. توقفت مشاركة الموقع.', nm+' left '+(z.name&&z.name.en||'')+'. Location sharing stopped.')}).catch(function(){}); }catch(e){}
  });
}
function dzRepublish(){ try{ FB._presAt=0; FB._presKey=null; fbPublishPresence(); }catch(e){} }
/* read by fbPublishPresence: the zone record that rides on presence/<uid> (readable only by linked SHOMERs) */
function dzPresence(){
  var s=DZ.share; if(!s) return null;
  if(!setOn()||Date.now()>s.until){ DZ.share=null; return null; }
  var lat, lng; try{ lat=userLat; lng=userLng; }catch(e){}
  if(lat==null||lng==null) return {z:s.z,since:s.since,until:s.until,ts:Date.now()};
  return {z:s.z,since:s.since,until:s.until,ts:Date.now(),lat:Math.round(lat*10000)/10000,lng:Math.round(lng*10000)/10000};
}
window.dzPresence=dzPresence;
/* the 2-hour cap holds even if no GPS fix arrives */
setInterval(function(){ try{ if(DZ.share&&(Date.now()>DZ.share.until||!setOn())){ DZ.share=null; dzRepublish(); } }catch(e){} },60000);

/* ── Settings ── */
function dzToggleTell(el){
  try{ SS.settings=SS.settings||{}; SS.settings.dzTell=!SS.settings.dzTell; save(); }catch(e){}
  dzReflect();
  if(!setOn()&&DZ.share){ DZ.share=null; dzRepublish(); }
  if(setOn()&&DZ.cur&&!DZ.share) dzShareStart(DZ.cur.z);
  try{ toast(setOn()?T('✓ אם תיכנסו לאזור מסוכן, השומרים שלך יקבלו התראה','✓ إذا دخلتم منطقة خطرة سيتلقى حُرّاسكم تنبيهًا','✓ If you enter a danger zone, your SHOMERs will be alerted')
                    :T('כבוי - אף אחד לא יקבל התראה על אזור מסוכן','مُطفأ - لن يتلقى أحد تنبيهًا عن منطقة خطرة','Off - nobody is alerted about danger zones'),setOn()?'grn':''); }catch(e){}
}
window.dzToggleTell=dzToggleTell;
function dzReflect(){ var t=document.getElementById('dz-tell-tog'); if(t){ t.classList.toggle('on',setOn()); t.setAttribute('aria-checked',setOn()?'true':'false'); } }
window.dzReflect=dzReflect;
/* simulate entering the first zone: same card, same beep and buzz - nothing sent, nothing shared */
function dzTest(){
  var z=DZ.zones[0]||{id:'test',police:'100',name:{he:'שטח A',en:'Area A',ar:'المنطقة (أ)'},warn:{he:'שימו לב: נכנסתם לשטח A. הכניסה לישראלים אסורה ומסוכנת.',en:'Heads up: you have entered Area A. Entry is forbidden to Israelis and dangerous.',ar:'انتبهوا: دخلتم المنطقة (أ). الدخول ممنوع على الإسرائيليين وخطير.'}};
  try{ cl('sh-set'); }catch(e){}
  setTimeout(function(){ dzAlertSound(); dzOpenCard(z,true); },250);
}
window.dzTest=dzTest;

/* ── the contact's side: a linked SHOMER of mine entered a zone ── */
function zoneById(id){ for(var i=0;i<DZ.zones.length;i++){ if(DZ.zones[i].id===id) return DZ.zones[i]; } return null; }
function memberOf(uid){ try{ return (SS.circleMembers||[]).find(function(m){ return m&&m.partnerUid===uid; })||null; }catch(e){ return null; } }
function pairOf(uid){ try{ return (gdState().pairs||[]).find(function(p){ return p&&p.partnerUid===uid; })||null; }catch(e){ return null; } }
function dzPeerCheck(all){
  if(!all) return; var now=Date.now();
  Object.keys(all).forEach(function(uid){
    var v=all[uid], d=v&&v.dz, p=pairOf(uid);
    if(!p||!p.linked||p.pending) return;
    var live=!!(d&&d.until>now&&(now-(d.ts||0))<DZ_PEER_FRESH);
    if(live){
      var key=uid+':'+d.since;
      if(!DZ.peerSeen[key]){ DZ.peerSeen[key]=1; dzPeerOpen(uid,d,true); }
      else if(DZ.peerOpen&&DZ.peerOpen.uid===uid) dzPeerOpen(uid,d,false);
    } else if(DZ.peerOpen&&DZ.peerOpen.uid===uid){
      var st=document.querySelector('#dz-peer .ga-st'); if(st) st.textContent=T('יצא/ה מהשטח או ששיתוף המיקום הסתיים.','خرج/ت من المنطقة أو انتهت مشاركة الموقع.','Left the zone, or location sharing ended.');
      DZ.peerOpen.ended=true;
    }
  });
}
window.dzPeerCheck=dzPeerCheck;
function dzPeerClose(){ var e=document.getElementById('dz-peer'); if(e){ e.remove(); try{ shHistDrop(); }catch(_){} } DZ.peerOpen=null; }
window.dzPeerClose=dzPeerClose;
function dzPeerOpen(uid,d,fresh){
  var p=pairOf(uid), m=memberOf(uid), z=zoneById(d.z);
  var nm=(m&&m.name)||(p&&p.name)||T('השומר/ת שלך','حارسك','Your SHOMER');
  var zn=z?TX(z.name):T('אזור מסוכן','منطقة خطرة','a danger zone');
  var pol=(z&&z.police)||'100';
  var hasPos=d.lat!=null&&d.lng!=null;
  var where=hasPos?(d.lat.toFixed(4)+', '+d.lng.toFixed(4)):T('מיקום לא ידוע כרגע','الموقع غير معروف حاليًا','location not known right now');
  DZ.peerOpen={uid:uid,d:d};
  var ex=document.getElementById('dz-peer');
  if(ex&&!fresh){ var w=ex.querySelector('.dz-where'); if(w) w.textContent=where; return; }
  if(dzBlocked()&&fresh){ setTimeout(function(){ try{ if(DZ.peerOpen&&DZ.peerOpen.uid===uid) dzPeerOpen(uid,DZ.peerOpen.d,true); }catch(e){} },4000); return; }
  if(ex) dzPeerClose(); DZ.peerOpen={uid:uid,d:d};
  if(fresh) dzAlertSound();
  var ph=m&&m.phoneCanon?String(m.phoneCanon).replace(/\D/g,''):'';
  var el=document.createElement('div'); el.id='dz-peer'; el.className='ga-pick'; el.style.zIndex='99999'; el.setAttribute('role','alertdialog'); el.setAttribute('aria-modal','true');
  el.innerHTML='<div class="ga-card" style="border-color:#D98A00">'
   +'<div class="ga-hd"><b>'+esc(T(nm+' נכנס/ה ל'+zn,nm+' دخل/ت '+zn,nm+' entered '+zn))+'</b><button type="button" class="ga-x" aria-label="close">✕</button></div>'
   +'<div class="ga-st">'+T('מיקום חי, רק בשבילך, עד היציאה מהשטח (עד שעתיים):','موقع مباشر، لك فقط، حتى الخروج من المنطقة (حتى ساعتين):','Live location, only for you, until they leave (up to 2 hours):')+' <b class="dz-where" dir="ltr">'+esc(where)+'</b></div>'
   +(ph?'<button type="button" class="ga-btn ga-check" data-a="call"><span class="ga-bi">'+ico('phone')+'</span><span><b>'+esc(T('התקשרו ל'+nm,'اتصلوا بـ'+nm,'Call '+nm))+'</b></span></button>':'')
   +'<button type="button" class="ga-btn ga-alert" data-a="police"><span class="ga-bi">'+ico('phone')+'</span><span><b>'+T('התקשרו למשטרה ('+pol+')','اتصلوا بالشرطة ('+pol+')','Call police ('+pol+')')+'</b><small>'+T('עם מה להגיד ואיפה הוא/היא','مع ما تقولونه وأين هو/هي','With what to say and where they are')+'</small></span></button>'
   +'<button type="button" class="ga-btn ga-alarm" data-a="sos"><span class="ga-bi">'+ico('sos')+'</span><span><b>'+T('הפעילו אזעקת SOS אצלו/ה','شغّلوا إنذار SOS عنده/ها','Sound an SOS alarm on their phone')+'</b><small>'+T('אזעקה מלאה בטלפון שלו/ה עד קוד ביטול','إنذار كامل على هاتفه/ها حتى رمز الإلغاء','Full alarm on their phone until their cancel code')+'</small></span></button>'
   +(hasPos?'<button type="button" class="ga-stop" data-a="map">'+T('הצג/י במפה','اعرض على الخريطة','Show on the map')+'</button>':'')
   +'</div>';
  document.body.appendChild(el); try{ shHistPush(); }catch(e){}
  el.querySelector('.ga-x').onclick=dzPeerClose;
  el.querySelectorAll('[data-a]').forEach(function(b){ b.onclick=function(){
    var a=b.getAttribute('data-a'), cur=(DZ.peerOpen&&DZ.peerOpen.d)||d;
    if(a==='call'){ try{ callNum('+'+ph); }catch(e){} }
    else if(a==='police'){ dzPoliceScript(nm,zn,cur,pol,ph); }
    else if(a==='sos'){ if(m){ try{ gaSend(m,'alarm'); }catch(e){} } else { try{ toast(T('זמין רק לשומר/ת מקושר/ת','متاح فقط لحارس مرتبط','Only for a linked SHOMER'),'amb'); }catch(e){} } }
    else if(a==='map'){ try{ if(MAP&&cur.lat!=null){ dzPeerClose(); MAP.setView([cur.lat,cur.lng],16,{animate:true}); } }catch(e){} }
  }; });
}
/* one tap to the police, with the words to say on screen */
function dzPoliceScript(nm,zn,d,pol,ph){
  var hasPos=d&&d.lat!=null&&d.lng!=null;
  var pos=hasPos?(d.lat.toFixed(5)+', '+d.lng.toFixed(5)):T('לא ידוע כרגע','غير معروف حاليًا','not known right now');
  var txt=T('שלום. '+nm+', איש/אשת קשר שלי, נכנס/ה ל'+zn+'. המיקום האחרון שלו/ה: '+pos+'.'+(ph?' הטלפון שלו/ה: +'+ph+'.':'')+' אני מבקש/ת עזרה.',
            'مرحبًا. '+nm+'، من جهات اتصالي، دخل/ت '+zn+'. آخر موقع: '+pos+'.'+(ph?' هاتفه/ها: +'+ph+'.':'')+' أطلب المساعدة.',
            'Hello. '+nm+', a contact of mine, has entered '+zn+'. Their last location: '+pos+'.'+(ph?' Their phone: +'+ph+'.':'')+' I am asking for help.');
  var card=document.querySelector('#dz-peer .ga-card'); if(!card){ try{ callNum(pol); }catch(e){} return; }
  var old=card.querySelector('.dz-script'); if(old) old.remove();
  var box=document.createElement('div'); box.className='dz-script'; box.style.cssText='margin-top:10px;padding:12px;border-radius:12px;border:1.5px solid var(--b2);color:var(--tx0);font-size:14px;line-height:1.5';
  box.innerHTML='<div style="font-weight:800;margin-bottom:6px">'+T('מה להגיד:','ماذا تقولون:','What to say:')+'</div><div class="dz-txt"></div>'
   +'<button type="button" class="ga-btn ga-alert" style="margin-top:10px"><span class="ga-bi">'+ico('phone')+'</span><span><b>'+T('חייגו '+pol,'اتصلوا '+pol,'Dial '+pol)+'</b></span></button>';
  box.querySelector('.dz-txt').textContent=txt;
  box.querySelector('button').onclick=function(){ try{ callNum(pol); }catch(e){ location.href='tel:'+pol; } };
  card.appendChild(box);
}

try{ dzLoad(); }catch(e){}
try{ if(document.readyState==='loading') document.addEventListener('DOMContentLoaded',dzReflect); else dzReflect(); }catch(e){}
})();
