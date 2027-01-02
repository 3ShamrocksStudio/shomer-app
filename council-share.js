/* SH✡MER - EXACT PLACE FOR MY COUNCIL (30 Dec 2026) - © 2026 3Shamrocks Studio (Dave Markovich). All rights reserved.

   During a live SOS, and only if the resident agreed to ONE council or village by name, the phone sends its exact
   GPS point, the accuracy in metres and the time to councilsos/<the anonymous SOS key>. No app user can read that
   path; only our server's own reader can, and it gives the point only to that council's signed-in board (supabase/functions/command-feed).
   With it go the floor and apartment the resident saved for the home or work near that point, and a floor guess from the air pressure,
   each marked for what it is. Never sent: name, phone, account id. Never outside an SOS. Deleted when the SOS ends, or within a day if the phone died.
   The public feed keeps its rounded point for everyone.

   With an empty councils.json nothing is shown, asked or sent. */
(function(){
'use strict';
var URL_LIST='councils.json', EVERY=5000, KEEP=30000, MOVE=10, CONSENT_V=1;   /* a change in what the resident is told = a new number, and everyone is asked again */
var C={list:[],loaded:false,fix:null,sent:null,busy:false,del:{},wait:{}}; window.COUNCIL=C;
function L(){ try{ return currentLang; }catch(e){ return 'he'; } }
function T(he,ar,en){ var l=L(); return l==='he'?he:l==='ar'?ar:en; }
function esc(s){ return String(s==null?'':s).replace(/[&<>"']/g,function(c){ return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]; }); }
function byId(id){ for(var i=0;i<C.list.length;i++) if(C.list[i].id===id) return C.list[i]; return null; }
function nm(c){ var n=(c&&c.name)||{}; return n[L()]||n.he||n.en||''; }
function consent(){ try{ var s=SS.settings&&SS.settings.council; return s&&s.v===CONSENT_V&&/^[a-z0-9-]{2,40}$/.test(s.id||'')?s:null; }catch(e){ return null; } }
function save(){ try{ saveStore(); }catch(e){} }
function isOn(){ var s=consent(); return !!(s&&byId(s.id)); }
window.councilOn=isOn;

/* ── the exact point ── */
/* the key of THIS SOS on the council list. It belongs to the live SOS itself, so a point can never land under an earlier one */
function key(){ try{ var S=SS.sosLive; return S&&S.id&&S.id===curSosId&&/^sf_[0-9a-f]{16}$/.test(S.fk||'')?S.fk:null; }catch(e){ return null; } }
function live(){ try{ return sosPhase==='active'&&!window._sosPractice&&!(typeof isReviewAccount==='function'&&isReviewAccount())&&!!FB._authReady&&!!key(); }catch(e){ return false; } }
function mono(){ try{ return performance.now(); }catch(e){ return Date.now(); } }
function dist(a,b){ var r=Math.PI/180,x=(b.lng-a.lng)*r*Math.cos((a.lat+b.lat)/2*r),y=(b.lat-a.lat)*r; return Math.sqrt(x*x+y*y)*6371000; }
/* every GPS fix of the app comes here with its own accuracy and time. It stays on the phone unless there is a live SOS and consent */
window.councilFix=function(lat,lng,acc,ts){
  if(typeof lat!=='number'||typeof lng!=='number'||!isFinite(lat)||!isFinite(lng)) return;
  var now=Date.now(), n={lat:lat,lng:lng,acc:(typeof acc==='number'&&isFinite(acc)&&acc>0)?acc:null,ts:(typeof ts==='number'&&ts>0&&ts<=now+60000)?Math.min(ts,now):now,m:mono()}, o=C.fix;   /* 0 = the phone doesn't know how good it is (Android) */
  if(o&&n.m-o.m<20000&&(n.ts<o.ts||(o.acc!=null&&(n.acc==null||n.acc>Math.max(50,o.acc*3))))) return;   /* an older fix, or a much weaker one right after a good one, never moves the pin. For 20 seconds at most, by a clock nobody can set: a phone whose clock jumps must not freeze a person on an old spot */
  C.fix=n;
  push();
};
/* FLOOR. fs = what the resident saved for the home or work near this point (fk says which), as he wrote it. fe = a guess from the
   air pressure: floors above or below the street (0 = street level), fr = give or take. The two are never mixed: a saved floor says
   where he lives or works, not where he is standing now. Neither = nothing is sent and the board says "unknown" */
function floor(){ var o={}; try{ var a=C.fix&&C.fix.acc, s=(a==null||a<=150)?sosFloorSavedAt(C.fix.lat,C.fix.lng):null; if(s){ o.fs=s.s; o.fk=s.k; } var e=window._sosFloorE; if(e&&mono()-e.m<180000){ o.fe=e.n; o.fr=e.r; } }catch(x){} return o; }
function push(){
  var s=consent(), f=C.fix, now=Date.now(), k=key(), F=floor(), fl=JSON.stringify(F); if(!s||!byId(s.id)||!f||!live()||C.busy||C.gone||C.del[k]||(C.no&&now<C.no)) return;
  try{ if(!SS.sosLive.fkOk&&!(SS.sosLive.fkStep>1)) return; }catch(e){ return; }   /* the SOS row itself always goes first */
  if(document.hidden&&LOCK()&&!s.lock) return;   /* who agreed to "while the app is open" only: not from behind the lock */
  try{ if(SOSBUS&&SOSBUS.hbOff) return; }catch(e){}   /* an SOS older than 30 minutes that was reopened waits for "I still need help", like everything else */
  var p=C.sent; if(p&&(p.k!==k||p.c!==s.id||p.at>now)) p=null;
  if(p){ if(now-p.at<EVERY) return;
    var moved=dist(p,f)>=MOVE, better=f.acc!=null&&(p.acc==null||f.acc<p.acc*0.7); if(!moved&&!better&&p.fl===fl&&now-p.at<KEEP) return; }
  var row={c:s.id,lat:Math.round(f.lat*1e6)/1e6,lng:Math.round(f.lng*1e6)/1e6,age:Math.min(86400,Math.max(0,Math.round((now-f.ts)/1000))),type:/^[a-z_]{1,24}$/.test(String(curSosType||''))?String(curSosType):'sos',t0:(SS.sosLive&&SS.sosLive.fkTs)||(p&&p.t0)||now,ts:FB_SV};   /* the same start time as the council row: one SOS, one alarm */
  Object.keys(F).forEach(function(x){ row[x]=F[x]; });
  if(f.acc!=null) row.acc=Math.min(100000,Math.max(1,Math.round(f.acc)));
  C.busy=true; var K=keys(); if(!K[k]){ K[k]=now; save(); }   /* written down before it is sent: whatever happens next, this phone knows what it has to delete */
  C.out=fbRestWrite('PUT','councilsos/'+k,row).then(function(){ C.busy=false; C.fail=0; C.sent={k:k,c:s.id,at:now,lat:f.lat,lng:f.lng,acc:f.acc,t0:row.t0,fl:fl}; tick(); },
    function(){ C.busy=false; C.fail=(C.fail||0)+1; C.no=Date.now()+Math.min(30000,2000*C.fail); });   /* not accepted yet (the SOS row is still on its way, or no network): tried again */
}
/* what still has to be deleted: {key of the SOS: when}. SOS over, consent withdrawn, another council chosen, another SOS started:
   the point goes, and it is asked for again until it is really gone. After a day our server has deleted it. */
function keys(){ try{ return SS.councilKeys||(SS.councilKeys={}); }catch(e){ return {}; } }
function end(but){ var K=keys(), now=Date.now(), Q=window.nativeSosQuiet; try{ if(!FB._authReady) return; }catch(e){ return; }
  Object.keys(K).forEach(function(k){ if(k===but||C.del[k]||(C.wait[k]&&now<C.wait[k].t)) return;
    if(now-K[k]>9e7){ delete K[k]; if(!C.gone) save(); return; }
    C.del[k]=1; if(C.sent&&C.sent.k===k) C.sent=null;
    Promise.resolve(Q&&Q()).then(function(){ return fbRestWrite('DELETE','councilsos/'+k); }).then(function(){ delete C.del[k]; delete C.wait[k]; delete keys()[k]; if(!C.gone) save(); },   /* after a reset or a deleted account nothing is written back */
      function(){ delete C.del[k]; var w=C.wait[k]||(C.wait[k]={n:0}); w.t=Date.now()+Math.min(60000,2000*Math.pow(2,w.n++)); }); }); }
window.councilEnd=function(){ C.wait={}; tick(); };
/* for the phone part, which goes on behind the lock. Only for who agreed to exactly that (s.lock): a yes from before said "while the app is open", and so it stays for them: the same consent, the same key, and the key is written down here first, so it is deleted like the others */
window.councilNative=function(){ var s=consent(), k=key(); if(C.gone||!s||!s.lock||!byId(s.id)||!live()||!SS.sosLive.fkOk||(SOSBUS&&SOSBUS.hbOff)) return null; var K=keys(); if(!K[k]){ K[k]=Date.now(); save(); }
  var o={k:k,c:s.id,type:/^[a-z_]{1,24}$/.test(String(curSosType||''))?String(curSosType):'sos',t0:SS.sosLive.fkTs||K[k]}, F=floor(); if(F.fs&&C.fix){ o.fs=F.fs; o.fk=F.fk; o.lat=+C.fix.lat.toFixed(4); o.lng=+C.fix.lng.toFixed(4); } return o; };
/* a person who stands still gives no new fix by himself: ask the phone again, so the board can tell "still here" from "no signal" */
function refresh(){ var f=C.fix, now=Date.now(); if((f&&now-f.ts<20000)||(C.asked&&now-C.asked<15000)||!navigator.geolocation) return; C.asked=now;
  navigator.geolocation.getCurrentPosition(function(p){ councilFix(p.coords.latitude,p.coords.longitude,p.coords.accuracy,p.timestamp); },function(){},{enableHighAccuracy:true,maximumAge:5000,timeout:14000}); }
function tick(){ try{
  if(typeof _emergencyBusy==='function'&&_emergencyBusy()&&document.getElementById('council-ask')) close();   /* a question never stands in front of an SOS */
  if(C.busy) return; var s=consent(), k=null;
  if(!C.gone&&(isOn()||(s&&!C.loaded))) k=(SS.sosLive&&SS.sosLive.fk)||null;   /* a live SOS keeps its point: also while the app restores it after a restart, and while the council list hasn't loaded yet */
  if(k&&C.sent&&C.sent.k===k&&C.sent.c!==s.id) k=null;   /* another council was chosen: the first one's point goes before anything else is sent */
  end(k); if(k&&live()&&!Object.keys(C.del).length){ refresh(); push(); } }catch(e){} }
window.councilTick=tick;

/* ── the choice ── */
function LOCK(){ return typeof window.nativeSosTracking==='function'; }   /* this Android app goes on behind the lock (native-bridge.js) */
function text(c){ var n=nm(c); return {
  h:T('שיתוף המיקום המדויק עם '+n,'مشاركة الموقع الدقيق مع '+n,'Share your exact place with '+n),
  b:LOCK()?T('אם תפעילו SOS באזור של '+n+', צוות הביטחון של '+n+' יראה בלוח שלו את המיקום המדויק שלכם, ועדכונים גם כשהטלפון נעול, עד סוף ה-SOS.',
      'إذا شغّلتم SOS في منطقة '+n+'، سيرى فريق الأمن في '+n+' موقعكم الدقيق على لوحته، مع تحديثات حتى عندما يكون الهاتف مقفلًا، حتى انتهاء SOS.',
      'If you start an SOS in the area of '+n+', its security team sees on its board your exact place, and updates also when the phone is locked, until the SOS ends.')
   :T('אם תפעילו SOS באזור של '+n+', צוות הביטחון של '+n+' יראה בלוח שלו את המיקום המדויק שלכם בזמן ההפעלה, ועדכונים כל עוד האפליקציה פתוחה על המסך, עד סוף ה-SOS. כשהטלפון ננעל, העדכון יכול להיפסק.',
      'إذا شغّلتم SOS في منطقة '+n+'، سيرى فريق الأمن في '+n+' موقعكم الدقيق على لوحته، حتى انتهاء SOS.',
      'If you start an SOS in the area of '+n+', its security team sees on its board your exact place when it starts, and updates while the app is open on the screen, until the SOS ends. When the phone locks, updates can stop.'),
  l:[T('גם הקומה והדירה ששמרתם לבית או לעבודה, אם אתם לידם, והערכת קומה אם הטלפון יודע לתת. הכתובת והדירה יכולות להראות מי אתם.','وكذلك الطابق والشقة اللذان حفظتموهما للبيت أو العمل إن كنتم بقربه، وتقدير للطابق إن استطاع الهاتف تقديره. قد يكشف العنوان والشقة مَن أنتم.','Also the floor and apartment you saved for home or work, if you are near it, and a floor estimate if the phone can give one. The address and apartment can show who you are.'),
     T('בלי שם ובלי מספר טלפון. מחוץ ל-SOS הצוות לא מקבל מיקום מדויק.','بلا اسم وبلا رقم هاتف. في غير وقت SOS لا يتلقى الفريق موقعًا دقيقًا.','No name and no phone number. Outside an SOS the team gets no exact place.'),
     T('בסוף ה-SOS אנחנו מוחקים את המיקום. אם הטלפון נכבה או נשאר בלי קליטה, הוא נמחק תוך 24 שעות.','عند انتهاء SOS نحذف الموقع. إذا انطفأ الهاتف أو بقي بلا شبكة، يُحذف خلال 24 ساعة.','When the SOS ends we delete the place. If the phone dies or stays offline, it is deleted within 24 hours.'),
     T('הצוות יכול לרשום את המיקום ביומן האירוע שלו, ולפתוח אותו באפליקציית ניווט.','يمكن للفريق تدوين الموقع في سجل الحدث لديه، وفتحه في تطبيق ملاحة.','The team may write the place in its own incident log and open it in a navigation app.'),
     T('אפשר לבטל את ההסכמה בכל רגע: הגדרות, חשבון ופרטיות.','يمكنكم إلغاء هذه الموافقة في أي لحظة: الإعدادات، الحساب والخصوصية.','You can take this back any time: Settings, Account & privacy.'),
     T('הלוח לא תמיד פתוח. בסכנה מתקשרים ל-100, 101 או 102.','اللوحة ليست مفتوحة دائمًا. عند الخطر اتصلوا بـ100 أو 101 أو 102.','The board isn\'t always open. In danger, call 100, 101 or 102.')],
  y:T('מסכימים לשתף','أوافق على المشاركة','Agree to share'), n:T('לא עכשיו','ليس الآن','Not now') }; }
function close(){ var e=document.getElementById('council-ask'); if(e){ e.remove(); try{ shHistDrop(); }catch(_){} } }
function ask(c){ if(!c||document.getElementById('council-ask')) return; var t=text(c), el=document.createElement('div');
  el.id='council-ask'; el.className='ga-pick'; el.setAttribute('role','dialog'); el.setAttribute('aria-labelledby','council-h'); el.setAttribute('aria-describedby','council-b'); el.style.bottom='calc(136px + env(safe-area-inset-bottom,0px))';   /* the SOS button under it stays in sight and works */
  el.innerHTML='<div class="ga-card" style="max-height:calc(100vh - 168px);overflow:auto"><div class="ga-hd"><b id="council-h" tabindex="-1" style="outline:none">'+esc(t.h)+'</b><button type="button" class="ga-x" data-a="no" aria-label="'+esc(t.n)+'">✕</button></div>'
   +'<div class="ga-st" id="council-b" style="font-size:15px;line-height:1.55">'+esc(t.b)+'</div><ul style="margin:10px 0 4px;padding-inline-start:20px;font-size:14px;line-height:1.7;color:var(--tx1)">'+t.l.map(function(x){ return '<li>'+esc(x)+'</li>'; }).join('')+'</ul>'
   +'<button type="button" class="ga-btn ga-check" data-a="yes" style="justify-content:center;text-align:center"><span><b>'+esc(t.y)+'</b></span></button><button type="button" class="ga-stop" data-a="no">'+esc(t.n)+'</button></div>';
  document.body.appendChild(el); try{ shHistPush(); }catch(e){} var born=mono(); try{ el.querySelector('#council-h').focus({preventScroll:true}); }catch(e){}
  el.querySelectorAll('[data-a]').forEach(function(b){ b.onclick=function(){ var y=b.getAttribute('data-a')==='yes'; if(mono()-born<1000) return;   /* it opened under the finger: that tap was meant for something else */ close(); if(y) set(c.id); paint(); }; }); }
window.councilAsk=function(id){ ask(byId(id)); };
window.councilBack=function(popped){ var e=document.getElementById('council-ask'); if(!e) return false; if(popped) e.remove(); else close(); return true; };   /* the phone's Back button = not now */
function set(id){ SS.settings=SS.settings||{}; if(id) SS.settings.council={id:id,v:CONSENT_V,ts:Date.now()}, LOCK()&&(SS.settings.council.lock=1); else delete SS.settings.council; save(); try{ if(window.nativeSosSync) nativeSosSync(); }catch(e){} tick(); paint();
  try{ toast(id?T('✓ צוות הביטחון של '+nm(byId(id))+' יראה את המיקום המדויק שלכם, והקומה והדירה אם שמרתם, רק בזמן SOS','✓ سيرى فريق الأمن في '+nm(byId(id))+' موقعكم الدقيق، والطابق والشقة إن حفظتموهما، أثناء SOS فقط','✓ The security team of '+nm(byId(id))+' will see your exact place, and your floor and apartment if you saved them, only during an SOS'):T('השיתוף עם המועצה כבוי','المشاركة مع المجلس متوقفة','Sharing with the council is off'),id?'grn':''); }catch(e){}
  try{ var h=smpPlace('home'); if(id&&!(h&&isFinite(h.lat)&&(h.floor||h.apt))) setTimeout(function(){ if(!busy()) toast(T('גרים בבניין? שמרו קומה ודירה, כדי שידעו לאן לעלות. לחצו כאן.','تسكنون في عمارة؟ احفظوا الطابق والشقة ليعرفوا إلى أين يصعدون. اضغطوا هنا.','Live in a building? Save your floor and apartment, so they know where to go up. Tap here.'),'',function(){ try{ simpleOpenPlaces(); }catch(e){} }); },4500); }catch(e){} }
window.councilSet=set;
/* the account is being deleted or the app reset: the SOS is closed on the council list first (then our server may delete the point too), and the point goes after any write that is still on its way */
window.councilForget=function(){ C.gone=true; var K=Object.keys(keys()), a=null; try{ a=SS.sosLive&&SS.sosLive.fk; if(SS.settings) delete SS.settings.council; }catch(e){} if(a&&K.indexOf(a)<0) K.push(a); C.wait={};
  K.forEach(function(k){ try{ fbRestWrite('PATCH','dashfeed/'+k,{status:'resolved'}).catch(function(){}); }catch(e){} }); end(null);
  if(C.busy&&C.out) C.out.then(function(){ C.del={}; K.forEach(function(k){ keys()[k]=keys()[k]||Date.now(); }); end(null); }); };
/* the choice is shown only to people it is for: they agreed, they came with the council's link, or they are inside its area. A test entry: link only */
function seen(id){ try{ var o=JSON.parse(localStorage.getItem('shomerCouncilSeen')||'{}'); if(id){ o[id]=1; localStorage.setItem('shomerCouncilSeen',JSON.stringify(o)); } return o; }catch(e){ return {}; } }
function mine(c){ var s=consent(), f=C.fix; if((s&&s.id===c.id)||seen()[c.id]) return true; return !c.test&&!!f&&typeof c.lat==='number'&&typeof c.lng==='number'&&dist(f,c)<=(c.km>0?c.km:10)*1000; }
function paint(){ var show=C.list.filter(mine), host=document.getElementById('council-row'), g=document.getElementById('p-showname-nm'); g=g&&g.closest('.set-grp'); if(!g) return;
  if(!show.length){ if(host) host.remove(); return; }
  if(!host){ host=document.createElement('div'); host.id='council-row'; g.appendChild(host); }
  var s=consent();
  host.innerHTML=show.map(function(c){ var on=!!(s&&s.id===c.id); return '<div class="set-row"><div class="sr-l"><div><div class="sr-nm">'+esc(T('מיקום מדויק ל'+nm(c)+' בזמן SOS','مشاركة موقعكم الدقيق مع '+nm(c)+' أثناء SOS','Exact place for '+nm(c)+' during an SOS'))+'</div><div class="sr-sb">'+esc(T('כבוי כברירת מחדל. כולל קומה ודירה אם שמרתם. בלי שם ובלי טלפון, ורק עד סוף ה-SOS.','متوقف ما لم توافقوا. يشمل الطابق والشقة إن حفظتموهما. بلا اسم وبلا رقم هاتف، وحتى انتهاء SOS فقط.','Off by default. Includes the floor and apartment if you saved them. No name, no phone, and only until the SOS ends.'))+'</div></div></div><div class="tog'+(on?' on':'')+'" role="switch" tabindex="0" aria-checked="'+on+'" data-c="'+esc(c.id)+'"></div></div>'; }).join('');
  host.querySelectorAll('.tog').forEach(function(t){ var f=function(){ var id=t.getAttribute('data-c'), s2=consent(); if(s2&&s2.id===id) set(null); else ask(byId(id)); }; t.onclick=f; t.onkeydown=function(e){ if(e.key==='Enter'||e.key===' '){ e.preventDefault(); f(); } }; }); }
window.councilPaint=paint;
function busy(){ try{ if(!(SS&&SS.onboarded)) return true; }catch(e){ return true; } try{ if(typeof popupTypingOrSetup==='function'&&popupTypingOrSetup()) return true; }catch(e){} try{ if(typeof _emergencyBusy==='function'&&_emergencyBusy()) return true; }catch(e){} try{ if(typeof popupBusy==='function'&&popupBusy()) return true; }catch(e){} return false; }
function fromLink(){ var id=null; try{ id=localStorage.getItem('shomerCouncilAsk'); }catch(e){} var c=id&&byId(id); if(!c) return; if((consent()||{}).id===id){ try{ localStorage.removeItem('shomerCouncilAsk'); }catch(e){} return; } seen(id); paint();
  if(C.asking) return; C.asking=true;   /* a new user signs up first; the question waits */
  var n=0; (function w(){ if(busy()||document.querySelector('.ga-pick')){ setTimeout(w,n++<400?3000:30000); return; } try{ localStorage.removeItem('shomerCouncilAsk'); }catch(e){} C.asking=false; ask(c); })(); }
function load(){ return fetch(URL_LIST,{cache:'no-cache'}).then(function(r){ if(!r.ok) throw new Error('list'); return r.json(); }).then(function(j){ if(!j||!Array.isArray(j.councils)) throw new Error('list'); C.at=Date.now();
  C.list=j.councils.filter(function(c){ return c&&/^[a-z0-9-]{2,40}$/.test(c.id||'')&&c.name&&(c.name.he||c.name.en); }); C.loaded=true; try{ localStorage.setItem('shomerCouncils',JSON.stringify(C.list)); }catch(e){} paint(); fromLink(); })
  .catch(function(){ paint(); }); }   /* the last list this phone got stays; asked again every minute */
window.councilLoad=load;
try{ C.list=JSON.parse(localStorage.getItem('shomerCouncils')||'[]')||[]; }catch(e){}   /* known before the first tick: a restart in the middle of an SOS must not take the point down */
try{ var _q=new URLSearchParams(location.search), _c=_q.get('council'); if(_c){ if(/^[a-z0-9-]{2,40}$/.test(_c)) localStorage.setItem('shomerCouncilAsk',_c); _q.delete('council'); history.replaceState(history.state,'',location.pathname+(String(_q)?'?'+_q:'')+location.hash); } }catch(e){}   /* which council someone came for stays on the phone, out of the address and the statistics */
setTimeout(load,1500); setInterval(tick,2500); setInterval(function(){ if(!C.loaded||Date.now()-(C.at||0)>36e5) load(); else paint(); },60000);
})();
