/* © 2026 3Shamrocks Studio (Dave Markovich). All rights reserved.
   SH✡MER Command map = the app map (Dave, 15 Dec 2026: "app map and command center map must be
   identical in appearance and visual language").
   - events: the app's own teardrop pins (shomer-pins.js, generated from shomer.html)
   - crime statistics: the app's statistics areas (statsColor / statsRadius in shomer.html),
     one soft circle per city, colour = most common offence family, size = amount. Not incidents.
   - devices: the app's anonymous-SHOMER mark (hollow gold ring, .pres-mk in shomer.html)
   - base map: the app's tile tint (.tiles-base in shomer.html)
   - legend: built like the app's map legend, one section per family, each key drawn exactly
     like its mark on the map. Text + glyph on every key, so colour is never the only cue.
   Loaded after the page script; it replaces renderLegend and adds _cmdStats/_cmdPin. */
(function(){
'use strict';
if(window._cmdMapV) return; window._cmdMapV=1;
var GOLD='#E0A828', GOLD_DIM='#8A7A4E';
/* the app legend's own words (shomer.html #map-legend, l1-l7) */
var EV_LBL={sos:'SOS חי',sex:'עבירת מין',viol:'תקיפה',stalk:'מעקב',theft:'גנבה',drug:'סמים',med:'רפואי',abduct:'חטיפה',missing:'אדם נעדר','new':'דיווח אחר'}; /* same words as the app legend (shomer-pins LBL.he) */
var EV_ORDER=['sos','sex','viol','stalk','theft','drug','med','abduct','missing','new']; /* app legend order */
/* statsColor() in shomer.html, same families and colours */
var ST_FAM=[{k:'body',c:'#E5484D',l:'נגד גוף'},{k:'prop',c:'#2962FF',l:'רכוש'},{k:'order',c:'#A05CC8',l:'סדר ציבורי'},{k:'other',c:'#7E8CA0',l:'אחר'}];
function famOf(cat){ cat=String(cat||''); if(/גוף|מין/.test(cat))return ST_FAM[0]; if(/רכוש|מרמה/.test(cat))return ST_FAM[1]; if(/סדר/.test(cat))return ST_FAM[2]; return ST_FAM[3]; }
function topCat(cats){ var top='',v=-1; Object.keys(cats||{}).forEach(function(k){ if(+cats[k]>v){v=+cats[k];top=k;} }); return top; }
function esc(s){ return String(s==null?'':s).replace(/[&<>"]/g,function(c){return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c];}); }
function nodash(s){ return String(s||'').replace(/\s*[–—]\s*/g,' · '); } /* same separator as the app legend */

/* ---------- styles: app marks + app legend look ---------- */
var css=''
 +'.sp-pin{background:none!important;border:0!important;cursor:pointer}'
 +'.sp-pin.sp-sos svg{animation:cmSpPulse 1.2s ease-in-out infinite;transform-origin:50% 96%}'
 +'@keyframes cmSpPulse{0%,100%{transform:scale(1)}50%{transform:scale(1.08)}}'
 +'.sp-pin.sp-dim{opacity:.62}.sp-pin.sp-dim svg{transform:scale(.78);transform-origin:50% 96%}.sp-pin.sp-dim:hover{opacity:1}'
 +'.sp-news{width:32px;height:32px;margin:2px;border-radius:50%;background:var(--c);border:2px solid #0A1628;box-shadow:0 2px 8px rgba(0,0,0,.5);display:flex;align-items:center;justify-content:center;color:#fff;cursor:pointer}'
 +'.sp-news.sp-mem{background:#0A1628;border-color:#E0A828;box-shadow:0 0 0 4px rgba(224,168,40,.25),0 2px 8px rgba(0,0,0,.5)}'
 /* devices = the app's anonymous SHOMER: hollow gold ring, soft gold pulse when live, dim gold when not */
 +'.pres-dot{width:15px!important;height:15px!important;margin:1px!important;padding:0!important;border-radius:50%!important;background:transparent!important;border:2.5px solid '+GOLD+'!important;box-sizing:content-box!important;box-shadow:0 0 0 1px rgba(10,22,40,.85),0 0 8px rgba(224,168,40,.3)!important;opacity:1!important;animation:none!important}'
 +'.pres-dot.recent,.pres-dot.day{border-color:'+GOLD_DIM+'!important;box-shadow:0 0 0 1px rgba(10,22,40,.85)!important;animation:none!important}'
 +'.pres-dot.n{width:auto!important;min-width:15px!important;height:15px!important;padding:0 2px!important;border-radius:10px!important;background:rgba(10,22,40,.85)!important;color:'+GOLD+'!important;font:800 10px/15px Heebo,Inter,system-ui,sans-serif!important;text-align:center}'
 +'.pres-dot.n.recent,.pres-dot.n.day{color:#C9B98A!important}'
 +'.pres-grp{background:rgba(10,22,40,.9)!important;border:2.5px solid '+GOLD+'!important;color:'+GOLD+'!important;box-shadow:0 0 8px rgba(224,168,40,.3)!important}'
 +'.pres-grp.stale{border-color:'+GOLD_DIM+'!important;color:#C9B98A!important;box-shadow:none!important}'
 +'@media (prefers-reduced-motion:reduce){.sp-pin.sp-sos svg,.pres-dot{animation:none!important}}'
 +'.c-map .base-tiles{filter:brightness(.85) sepia(.75) hue-rotate(192deg) saturate(2) brightness(.4) contrast(.9)!important}.c-map .label-tiles{filter:none!important}'
 /* legend: the app's legend card (navy surface, gold hairline, gold section heads, round glyph discs) */
 +'.legend.cm-lg{display:flex!important;flex-wrap:wrap;align-items:stretch;gap:0!important;padding:0!important;background:rgba(6,15,30,.6);border-top:1px solid rgba(201,168,76,.3)!important;color:#E8EDF6;font-size:11px}'
 +'.cm-lg .cl-sec{display:flex;flex-direction:column;gap:4px;padding:6px 12px 7px;border-inline-start:1px solid rgba(255,255,255,.08);min-width:0}'
 +'.cm-lg .cl-sec:first-child{border-inline-start:0}'
 +'.cm-lg .cl-h{font-size:10px;font-weight:900;color:#E9C45A;letter-spacing:.02em;line-height:1.2;white-space:nowrap}'
 +'.cm-lg .cl-row{display:flex;flex-wrap:wrap;gap:4px 12px}'
 +'.cm-lg .cl-i{display:inline-flex;align-items:center;gap:6px;font-weight:600;line-height:1.3;white-space:nowrap;color:#E8EDF6}'
 +'.cm-lg .cl-n{color:#AEB9CC;font-weight:700;font-size:10px}'
 +'.cm-lg .cl-note{font-size:9.5px;color:#AEB9CC;line-height:1.3}'
 +'.cm-lg .ldc{width:16px;height:16px;border-radius:50%;display:inline-flex;align-items:center;justify-content:center;flex:0 0 16px;color:#fff;border:1.2px solid rgba(255,255,255,.85);box-sizing:border-box}'
 +'.cm-lg .ldc svg{width:10px;height:10px;display:block}'
 +'.cm-lg .sk{width:9px;height:9px;border-radius:50%;flex:0 0 9px;box-shadow:0 0 0 1.5px rgba(255,255,255,.65)}'
 +'.cm-lg .sa{width:14px;height:14px;border-radius:50%;flex:0 0 14px;box-sizing:border-box;border:1.5px solid}' /* a small copy of the map's soft statistics area */
 +'.cm-lg .pr{width:10px;height:10px;border-radius:50%;flex:0 0 10px;box-sizing:content-box;border:2.5px solid '+GOLD+';box-shadow:0 0 0 1px rgba(10,22,40,.85),0 0 6px rgba(224,168,40,.35)}'
 +'.cm-lg .pr.dim{border-color:'+GOLD_DIM+';box-shadow:0 0 0 1px rgba(10,22,40,.85)}'
 +'.cm-lg .bd{width:18px;height:0;border-top:2px dashed #fff;flex:0 0 18px;opacity:.9}'
 +'.cm-lg .st{width:16px;height:16px;flex:0 0 16px;display:inline-flex}'
 +'.cm-z14 .leaflet-cmStats-pane path{pointer-events:none!important}'
 +'#spread-btn.on{background:'+GOLD+'!important;color:#0A1628!important;border-color:'+GOLD+'!important}'
 +'.pres-dot.day,.cm-lg .pr.day{border-style:dashed!important}'
 +'.cm-lg .pp{width:14px;height:18px;flex:0 0 14px;display:inline-flex;opacity:.62}.cm-lg .pp svg{width:100%;height:100%;transform:scale(.78);transform-origin:50% 96%}'
 +'.cm-lg .cl-empty{color:#AEB9CC;font-weight:600}';
try{ var st=document.createElement('style'); st.id='cmd-map-css'; st.textContent=css; document.head.appendChild(st); }catch(e){}

/* devices and the demo scatter use the app's gold, not a separate green */
try{ window.PRES_G=GOLD; }catch(e){}

/* ---------- events: the app's pins ---------- */
var POL2APP={'עבירות כלפי הרכוש':'theft','עבירות נגד גוף':'viol','עבירות כלפי המוסר':'sex','עבירות סדר ציבורי':'stalk'};
var APP2POL={theft:'עבירות כלפי הרכוש',viol:'עבירות נגד גוף',sex:'עבירות כלפי המוסר',stalk:'עבירות סדר ציבורי',violence:'עבירות נגד גוף',suspicious:'עבירות סדר ציבורי'};
function appType(e){ var P=window.SHOMER_PINS, ty=String(e.type||''), k=String(e.k||'');
 if(ty==='sos'||/^sf_/.test(String(e.id||''))) return 'sos';
 if(ty==='abduct'||k==='abduct') return 'abduct'; if(ty==='missing'||k==='missing') return 'missing';
 if(P&&P.TYPES[ty]&&ty!=='new') return ty; if(POL2APP[e.t]) return POL2APP[e.t]; return 'new'; }
/* same as _liveMeta in dashboard.html (13 Dec): pages that still have the old one get this */
function liveMeta(e){ var P=window.SHOMER_PINS, cs=(typeof catShort==='function')?catShort:function(x){return x||'';};
 var at=appType(e), ty=String(e.type||'');
 if(at==='sos'){ var sub=(ty&&ty!=='sos'&&ty!=='unknown'&&P.TYPES[ty])?ty:null;
   return {i:P.icon(sub?P.TYPES[sub].icon:'sos',17),t:e.nm||('קריאת SOS'+(sub?', '+P.label(sub):'')),c:'#FF1A40',sos:true,at:'sos',sub:sub,pol:sub?(APP2POL[sub]||null):null}; }
 return {i:P.icon(P.TYPES[at].icon,17),t:e.nm||(at==='new'?(cs(e.t||e.type)||'דיווח'):P.label(at)),c:P.color(at),at:at,pol:APP2POL[at]||null}; }
if(window.SHOMER_PINS && typeof window._pinIcon!=='function'){ window._liveMeta=liveMeta; }
window._cmdPin=function(m,dim){ var P=window.SHOMER_PINS; if(!P||!window.L) return null;
 if(!m.at){ m.at=m.sos?'sos':'new'; }
 return L.divIcon({className:'sp-pin'+(m.sos?' sp-sos':'')+(dim?' sp-dim':''),html:String(m.sos?P.sosPin(m.sub):P.eventPin(m.at)).replace('<svg','<svg aria-hidden="true" focusable="false"'),iconSize:[40,50],iconAnchor:[20,48],popupAnchor:[0,-46],tooltipAnchor:[0,-44]}); };

/* screen readers: every map pin says what it is (its title), not just "marker" */
try{ if(window.L&&L.Marker&&!L.Marker._cmAria){ L.Marker._cmAria=1; L.Marker.addInitHook(function(){ this.on('add',function(){ var el=this._icon, t=this.options&&this.options.title; if(el&&t){ el.setAttribute('aria-label',t); var sv=el.querySelector('svg'); if(sv){ sv.setAttribute('aria-hidden','true'); sv.setAttribute('focusable','false'); } } }); }); } }catch(e){}

/* ---------- crime statistics: the app's areas ---------- */
var _stCircles=[];
/* at street level a city area covers the whole map: let clicks and hovers reach the map and pins */
function stHit(){ try{ MAP.getContainer().classList.toggle('cm-z14',MAP.getZoom()>13); }catch(e){} }
window._cmdStats=function(cur){
 try{ if(!window.L||typeof MAP==='undefined'||!MAP||typeof cityLayer==='undefined'||!cityLayer||typeof DATA==='undefined'||!DATA) return;
  if(!MAP.getPane('cmStats')){ MAP.createPane('cmStats'); MAP.getPane('cmStats').style.zIndex=340; }
  var cities=(DATA._sorted||[]).filter(function(x){ return x&&x.cats&&x.total>0&&isFinite(+x.lat)&&isFinite(+x.lng); });
  if(cur&&cur.cats&&cur.total>0&&cities.indexOf(cur)<0) cities.push(cur);
  var max=Math.max.apply(null,cities.map(function(x){return +x.total||0;}).concat([1]));
  if(typeof _lgClear==='function') _lgClear('cat');
  _stCircles=[]; if(!MAP._cmStHit){ MAP._cmStHit=1; MAP.on('zoomend',stHit); }
  cities.forEach(function(ct){
   var tc=topCat(ct.cats), f=famOf(tc), r=900+Math.sqrt(ct.total)/Math.sqrt(max)*5200, isCur=(ct===cur);
   var circ=L.circle([+ct.lat,+ct.lng],{radius:r,color:f.c,weight:isCur?1.4:1,opacity:isCur?.6:.35,fillColor:f.c,fillOpacity:.10,interactive:true,pane:'cmStats'});
   var per=String(DATA.period||'2025').replace(/\s*[–—]\s*/g,'-'), rows=Object.keys(ct.cats).sort(function(x,y){return ct.cats[y]-ct.cats[x];}).map(function(k){
     return '<div style="display:flex;justify-content:space-between;gap:10px;font-size:11.5px;padding:2px 0"><span style="color:#8c9bbd">'+esc(k)+'</span><b>'+(+ct.cats[k]).toLocaleString()+'</b></div>'; }).join('');
   /* the app's own statistics popup (statsRender in shomer.html) */
   circ.bindPopup('<div style="font-family:inherit;min-width:210px" dir="rtl"><div style="font-weight:900;font-size:15px">'+esc(ct.city)+'</div>'
     +'<div style="font-size:11px;color:#8c9bbd;margin-bottom:6px">עבירות שנרשמו · '+esc(per)+'</div>'
     +'<div style="font-size:24px;font-weight:900;color:'+f.c+';margin-bottom:6px">'+(+ct.total).toLocaleString()+'</div>'+rows
     +'<div style="margin-top:8px;padding-top:7px;border-top:1px solid rgba(255,255,255,.1);font-size:10px;color:#8c9bbd;line-height:1.5">מקור: משטרת ישראל · data.gov.il<br>נתונים סטטיסטיים, אינם אירועים חיים</div></div>',{maxWidth:260});
   /* the map opens the donut drill-down: clicking the current city's area opens its main offence */
   /* no _pol: a donut slice must never empty the map of areas */
   circ.on('click',function(){ try{ if(typeof focusCat==='function'&&ct===cur) focusCat(tc); }catch(_f){} });
   circ.addTo(cityLayer); _stCircles.push(circ);
   try{ if(circ._path){ circ._path.setAttribute('role','img'); circ._path.setAttribute('aria-label',ct.city+': '+(+ct.total).toLocaleString()+' עבירות שנרשמו, בעיקר '+f.l); } }catch(_a){}
   if(typeof _lgAdd==='function') _lgAdd('cat',f.c,f.k);
  });
  stHit();
 }catch(e){ try{ console.warn('cmd stats',e); window._cmdStats=null; /* next draw uses the page's own statistics, once, outside this call */ setTimeout(function(){ try{ if(typeof render==='function'&&DATA&&DATA._idx!=null) render(DATA._idx); }catch(_r){} },0); }catch(_r){} }
};

/* ---------- legend ---------- */
function disc(color,glyph){ return '<span class="ldc" style="background:'+color+'" aria-hidden="true">'+glyph+'</span>'; }
function svg(g){ return '<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false">'+g+'</svg>'; }
var STAR='<svg class="st" viewBox="0 0 48 48" aria-hidden="true"><path d="M24 7 32 21 16 21Z M24 41 16 27 32 27Z" fill="none" stroke="#E7B434" stroke-width="3.4" stroke-linejoin="round"/></svg>';
function item(mark,label,n){ return '<span class="cl-i" role="listitem">'+mark+'<span>'+esc(label)+(n>1?' <span class="cl-n">('+n+')</span>':'')+'</span></span>'; }
function sec(title,items,note){ if(!items.length) return '';
 return '<div class="cl-sec" role="group" aria-label="'+esc(title)+'"><span class="cl-h" aria-hidden="true">'+esc(title)+'</span><div class="cl-row" role="list">'+items.join('')+'</div>'+(note?'<span class="cl-note">'+esc(note)+'</span>':'')+'</div>'; }
function vis(g){ try{ return (typeof _lgVis==='function')?_lgVis(g):true; }catch(e){ return true; } }
function LG(g){ try{ return (typeof _LG!=='undefined'&&_LG[g])||{}; }catch(e){ return {}; } }

window.renderLegend=function(){
 var el=document.getElementById('legend'); if(!el) return;
 var P=window.SHOMER_PINS, out=[];
 el.classList.add('cm-lg'); el.setAttribute('role','region'); el.setAttribute('aria-label','מקרא מפה');
 /* 1. events now on the map, counted by type, drawn as the app draws them */
 var cnt={}, past=0, demo=!!(window._lastLive&&window._lastLive.opts&&window._lastLive.opts.demo);
 try{ var lay=(typeof liveLayer!=='undefined')?liveLayer:null;
  if(lay&&MAP&&MAP.hasLayer(lay)&&lay._byId){
   Object.keys(lay._byId).forEach(function(id){ var r=(typeof _liveEvents!=='undefined')&&_liveEvents[id]; if(!r) return; var m=r.m||{};
     var mk=lay._byId[id], cls=(mk&&mk.options&&mk.options.icon&&mk.options.icon.options&&mk.options.icon.options.className)||'';
     if(/sp-dim/.test(cls)){ past++; return; }
     var at=m.sos?'sos':(m.at||(r.e?appType(r.e):'new')); cnt[at]=(cnt[at]||0)+1; }); } }catch(e){}
 var ev=[];
 if(P) EV_ORDER.forEach(function(t){ if(!cnt[t]) return; var o=t==='sos'?{color:'#FF1A40',icon:'sos'}:(P.TYPES[t]||P.TYPES['new']);
   ev.push(item(disc(o.color,svg(P.glyph(o.icon))),EV_LBL[t],cnt[t])); });
 if(past&&P) ev.push(item('<span class="pp" aria-hidden="true">'+String(P.eventPin('new')).replace('<svg','<svg aria-hidden="true" focusable="false"')+'</span>','אירועי עבר (30 יום): סיכה דהויה בצבע הסוג',past));
 if(vis('live')||ev.length) out.push(ev.length?sec('אירועים במפה'+(demo?' (הדגמה)':''),ev):'<div class="cl-sec" role="group" aria-label="אירועים במפה'+(demo?' (הדגמה)':'')+'"><span class="cl-h" aria-hidden="true">אירועים במפה'+(demo?' (הדגמה)':'')+'</span><span class="cl-empty">'+((!demo&&typeof _feedLive==='function'&&!_feedLive())?'אין חיבור לנתונים חיים':'אין אירוע פתוח במפה')+'</span></div>');
 /* 2. published news (events-preview-dash.js), the app's round news pins */
 if(P&&vis('news')){ var nw=[], rev={}; Object.keys(P.NEWS_LBL.he).forEach(function(k){ rev[P.NEWS_LBL.he[k]]=k; });
   Object.keys(LG('news')).forEach(function(lb){ var k=rev[lb]||'other', o=P.NEWS[k]||P.NEWS.other; nw.push(item(disc(o.color,svg(P.glyph(o.icon))),lb)); });
   out.push(sec('מפרסומים בתקשורת',nw,'לא נכלל בסטטיסטיקה')); }
 /* 3. devices, the app's anonymous SHOMER ring */
 if(vis('pres')||vis('spread')){ var pr=[], seen={};
   function add(k,mark,lb){ if(seen[k])return; seen[k]=1; pr.push(item(mark,lb)); }
   if(vis('pres')) Object.keys(LG('pres')).forEach(function(lb){
     if(/מייסד/.test(lb)) add('f',STAR,'מייסד');
     else if(/פעילים היום/.test(lb)) add('d','<span class="pr dim day" aria-hidden="true"></span>','פעילים היום (אזור של כ-10 ק״מ)');
     else if(/לא מחוברים|נראה ב-30/.test(lb)) add('r','<span class="pr dim" aria-hidden="true"></span>','מכשיר, נראה ב-30 הדק׳ האחרונות');
     else add('o','<span class="pr" aria-hidden="true"></span>','מכשיר מחובר עכשיו'); });
   if(vis('spread')&&Object.keys(LG('spread')).length) add('s','<span class="pr" aria-hidden="true"></span>','פיזור הדגמה, לא אמיתי');
   out.push(sec('מכשירי SH✡MER',pr,pr.length?'מיקום משוער (~1 ק״מ), ללא פרטים מזהים. מספר = כמה מכשירים באזור':'')); }
 /* 4. crime statistics, exactly the app's key (its three families always shown, as in the app) */
 if(vis('cat')&&Object.keys(LG('cat')).length){ var used={}; Object.keys(LG('cat')).forEach(function(k){ used[k]=1; });
   var sk=ST_FAM.filter(function(f){ return f.k!=='other'||used.other; }).map(function(f){ return item('<span class="sa" style="background:'+f.c+'26;border-color:'+f.c+'" aria-hidden="true"></span>',f.l); });
   var yr=(String((typeof DATA!=='undefined'&&DATA&&DATA.period)||'').match(/\d{4}(?!.*\d{4})/)||['2025'])[0];
   out.push(sec('נתוני פשיעה · משטרת ישראל '+yr,sk,'הצבע = סוג העבירה הנפוץ ביותר באזור. הגודל = כמות. מקור: data.gov.il · סטטיסטיקה, לא אירועים חיים')); }
 /* 5. jurisdiction line */
 if(vis('bound')){ var bd=Object.keys(LG('bound')).map(function(lb){ return item('<span class="bd" aria-hidden="true"></span>',nodash(lb)); }); out.push(sec('גבול',bd)); }
 el.innerHTML=out.join('');
};

/* first paint: if the page already drew before this file loaded, redraw stats and legend now */
function boot(){ try{ if(typeof DATA!=='undefined'&&DATA&&DATA._idx!=null&&typeof render==='function') render(DATA._idx); else renderLegend(); }catch(e){} }
if(document.readyState==='loading') document.addEventListener('DOMContentLoaded',function(){ setTimeout(boot,0); }); else setTimeout(boot,0);
})();
