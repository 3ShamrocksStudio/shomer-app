"""What an SOS says about itself: only what really happened, on the screen for ages 65+ (Simple mode) and on the regular one, in the phone's own
notification and in the spoken line. Nobody linked, no signal, sent, someone on the way, someone who takes it back, practice, silent, app opened again.
Usage: python3 tools/ft/truth.py he|en|ar   (c) 2026 3Shamrocks Studio (Dave Markovich)."""
import asyncio, sys, time, traceback
from ft_lib import *
L=sys.argv[1]; ONLY=sys.argv[2:]
T=lambda he,en,ar:{'he':he,'en':en,'ar':ar}[L]
COME=re.compile(T(r'(?<!אף אחד לא )בדרך אל|עזרה בדרך|שומרים בדרך',r'help is (coming|on)|SHOMERs? on the way|stay where you are',r'المساعدة في الطريق|(حارس واحد|حُرّاس) في الطريق|\d في الطريق'),re.I)
CALLING=re.compile(T('קוראים לעזרה|שולחים עזרה|שלחנו עזרה','calling for help|sending help','نطلب المساعدة|سنرسل المساعدة'),re.I)
SENT=re.compile(T('(?<!לא )נשלחה התרעה ל|נשלח לשומרים|הגיע לשומרים|נשלח לשומרים|SOS נשלח|רואים אותו|רואים התרעה|מיקומך שותף','alert sent to|SOS sent|sent to your|can see it|still see the alert|location shared|reached your SHOMERs|alert delivered','أُرسل التنبيه إلى|أُرسل إلى حُرّاس|يرونه|يرون التنبيه|تمت مشاركة موقعك'),re.I)
NONE=T('לא נשלחה התרעה לאף שומר','No SHOMER was alerted','لم يُنبَّه أي حارس'); WAIT=T('עוד לא נשלח','not been sent yet','لم يُرسَل'); PRAC=T('אף אחד לא קיבל','nobody was notified','لم يُبلَّغ أحد')
card=lambda who:"!!document.getElementById('in-sos-%s')"%uid(who)
SPY="""(function(){ window.__toasts=[]; var o=toast; toast=function(t,c,a){ __toasts.push([String(t),c||'']); return o(t,c,a); }; window.toast=toast;
 window.__spoken=[]; var h=helpSay; helpSay=function(a,b,c){ __spoken.push(currentLang==='he'?a:currentLang==='ar'?c:b); }; window.helpSay=helpSay;
 window.__nat=[]; window.__up={}; _ln={schedule:function(o){ o.notifications.forEach(function(n){ __nat.push([n.id,n.title,n.body,n.channelId]); __up[n.id]=n.title+' | '+n.body; }); return Promise.resolve(); },cancel:function(o){ o.notifications.forEach(function(n){ delete __up[n.id]; }); return Promise.resolve(); }}; })()"""
async def one(b,a='Ann',o=('Ben',),simple=True,size=(390,844),members=None,**k):
    db('','DELETE'); s=st(L,**linked(a,list(o))); s['sos']={'countdown':5}
    if simple: s['simple']={"on":True,"src":"age","hour":20,"okDay":"","missDay":"","since":"2000-01-01"}; s['user']['ageBand']='75p'
    if members is not None: s['circleMembers']=members
    A=await phone(b,L,me=a,state=s,size=size,**k); B=[]
    for n in o: B.append(await phone(b,L,me=n,state=st(L,**linked(n,[a])),geo=('ok',31.905,35.012,0)))
    for p in [A]+B: await ready(p); await p.evaluate(SPY)
    return A,B
async def press(A,simple=True): return await tap(A,'#smp-sos' if simple else '#sos-btn')
async def active(A,t=15): return await until(A,"sosPhase==='active'",t)
async def off(A,v): await A.context.set_offline(v)
VIS="""()=>{ var tx=function(e){ return e&&e.offsetHeight?e.innerText.replace(/\\s+/g,' ').trim():''; }, q=function(s){ return tx(document.querySelector(s)); };
 var u=Array.from(document.querySelectorAll('.ucard.t-sos')).map(function(c){ return c.textContent.replace(/\\s+/g,' ').trim(); }).join(' ');
 return {strobe:q('#sos-strobe .strobe-panel'),button:q('#smp-sos'),line:q('#smp-live'),call:q('#smp-call'),strip:(sosPhase==='active'&&document.getElementById('sos-strip').classList.contains('on'))?document.getElementById('sos-strip').querySelector('.ss-main').textContent.replace(/\\s+/g,' ').trim():'',bar:q('#callpol-bar'),restore:q('#sos-restore-bar'),help:q('#help-bar'),card:u,notif:Object.keys(__up).map(function(k){return __up[k];}).join(' || '),toasts:Array.from(document.querySelectorAll('#toasts .toast .t-tx')).map(function(t){return t.textContent;}).join(' || '),phase:sosPhase}; }"""
async def says(A): return await A.evaluate(VIS)
def allof(v): return ' ## '.join(str(x) for k,x in v.items() if k!='phase')
HIT="""(s)=>{ var e=document.querySelector(s); if(!e||!e.offsetWidth) return 'missing'; var r=e.getBoundingClientRect(); if(r.top<0||r.bottom>innerHeight||r.left<0||r.right>innerWidth) return 'off the screen '+[Math.round(r.left),Math.round(r.top),Math.round(r.right),Math.round(r.bottom)]; var t=document.elementFromPoint(r.left+r.width/2,r.top+r.height/2); return t&&(t===e||e.contains(t))?'ok':'covered by '+(t?(t.id||t.className||t.tagName):'nothing'); }"""
FREE="""(s)=>{ var e=document.querySelector(s); if(!e||!e.offsetHeight) return 'missing'; var g=document.createRange(); g.selectNodeContents(e); var rs=Array.from(g.getClientRects()).filter(function(r){return r.width>2}); for(var i=0;i<rs.length;i++){ var r=rs[i]; if(r.left<0||r.right>innerWidth+1||r.top<0||r.bottom>innerHeight) return 'off the screen'; for(var k=1;k<4;k++){ var t=document.elementFromPoint(r.left+r.width*k/4,r.top+r.height/2); if(!(t&&(t===e||e.contains(t)||t.contains(e)))) return 'covered by '+(t?(t.id||t.className||t.tagName):'nothing'); } } return 'ok'; }"""
FS="(s)=>{var e=document.querySelector(s);return e?parseFloat(getComputedStyle(e).fontSize):0}"
async def shot(A,n): await A.screenshot(path=f'{OUT}/{L}-truth-{n}.png')
async def end(A,sel):
    r=await tap(A,sel); return r
async def close(*ps):
    for p in ps: await p.context.close()
async def quiet(A):
    """nothing of the last SOS is left saying anything"""
    return await until(A,"sosPhase!=='active'&&Object.keys(__up).every(function(k){return +k!==2000911&&__up[k].indexOf('SOS')<0})&&!(document.getElementById('smp-live')||{offsetHeight:0}).offsetHeight",6)

async def nobody(b,n,members,size):
    A,_=await one(b,o=(),members=members,size=size); r=await press(A); ck(f'{n}: a real tap on the big button starts the countdown',r=='ok' and await until(A,"sosPhase==='countdown'",3),r); await A.wait_for_timeout(700)
    cd=await A.evaluate("document.getElementById('sos-cd').innerText.replace(/\\s+/g,' ')"); sp=' '.join(await A.evaluate('__spoken')); await shot(A,n.replace(' ','-')+'-countdown')
    ck(f'{n}: the countdown does not say it goes to SHOMERs',not re.search(T('שידור לשומרים','Broadcasting to your SHOMERs','البث إلى حُرّاسك'),cd),cd); ck(f'{n}: the spoken countdown does not promise help',sp and not CALLING.search(sp) and not re.search(T('לשומרים','SHOMER','حُرّاس'),sp),sp)
    await active(A); await A.wait_for_timeout(2700); v=await says(A); await shot(A,n.replace(' ','-')+'-full'); a=allof(v)
    ck(f'{n}: nowhere does it say help is coming or being called',not COME.search(a) and not CALLING.search(a),v); ck(f'{n}: nowhere does it say something was sent',not SENT.search(a),v)
    ck(f'{n}: the full screen says nobody was alerted, call 101 or 100 now',NONE in v['strobe'] and '101' in v['strobe'] and '100' in v['strobe'],v['strobe']); ck(f'{n}: the notification says the same',NONE in v['notif'] and '101' in v['notif'],v['notif'])
    ck(f'{n}: the words are large and free to read',await A.evaluate(FS,'#strobe-sub')>=22 and await A.evaluate(FS,'#strobe-do')>=20 and await A.evaluate(FREE,'#strobe-sub')=='ok' and await A.evaluate(FREE,'#strobe-do')=='ok',[await A.evaluate(FREE,'#strobe-sub'),await A.evaluate(FREE,'#strobe-do')])
    h=[await A.evaluate(HIT,x) for x in ('.strobe-stop','#callpol-amb','#callpol-go')]; ck(f'{n}: Stop, 101 and 100 can all be tapped',h==['ok']*3,h)
    r=await tap(A,'#strobe-min'); await A.wait_for_timeout(500); await tap(A,'#callpol-bar .nudge-x'); await A.wait_for_timeout(7200); v=await says(A); await shot(A,n.replace(' ','-')+'-home')
    ck(f'{n}, main screen: the line says nobody was alerted, call 101 or 100 now',r=='ok' and NONE in v['line'] and '101' in v['line'] and '100' in v['line'],[r,v]); ck(f'{n}, main screen: no false promise',not COME.search(allof(v)) and not SENT.search(allof(v)),v)
    ck(f'{n}, main screen: the call button dials an ambulance','101' in v['call'],v['call']); h=[await A.evaluate(HIT,'#smp-sos'),await A.evaluate(FREE,'#smp-live-b'),await A.evaluate(FREE,'#smp-live-s'),await A.evaluate(FS,'#smp-live-b'),await A.evaluate(FS,'#smp-live-s')]; ck(f'{n}, main screen: the button and the line are free, and large',h[:3]==['ok']*3 and h[3]>=24 and h[4]>=20,h)
    await A.reload(wait_until='domcontentloaded'); await until(A,"!!document.getElementById('sos-restore-bar')",25); await A.evaluate(SPY); await A.wait_for_timeout(2500); v=await says(A); await shot(A,n.replace(' ','-')+'-again'); ck(f'{n}, app opened again: still says nobody was alerted, no false promise',NONE in v['restore'] and not COME.search(allof(v)) and not SENT.search(allof(v)),v)
    r=await tap(A,'#sosr-cancel'); ck(f'{n}: Stop ends it and nothing is left behind',r=='ok' and await quiet(A),[r,await says(A)]); ck(f'{n}: no page errors',not A.errs,A.errs[:3]); await close(A)
async def t_nobody(b): await nobody(b,'nobody linked',[],(390,844))
async def t_name_only(b): await nobody(b,'only a name in the list',[{"id":"m9","cid":"c1","name":"Dana","rel":"","shareTo":True,"seeThem":True}],(360,640))
async def t_sent(b):
    A,(B,C)=await one(b,o=('Ben','Cat')); await press(A); await A.wait_for_timeout(500); sp=' '.join(await A.evaluate('__spoken')); ck('two linked: the spoken countdown says what will happen',sp and not CALLING.search(sp),sp); await active(A); await A.wait_for_timeout(300); v=await says(A); ck('two linked, first moment: no "on the way", no "help is coming"',not COME.search(allof(v)) and not CALLING.search(allof(v)),v)
    ok=await until(A,"SS.sosLive&&SS.sosLive.got",20); await A.wait_for_timeout(2600); v=await says(A); await shot(A,'sent-full'); two=T('2 שומרים','2 SHOMERs','حارسين'); ck('two linked: says it was sent to 2, on the full screen and in the notification',ok and two in v['strobe'] and two in v['notif'],v); ck('two linked, nobody answered: nothing says someone is coming',not COME.search(allof(v)),v)
    ck('two linked, nobody answered: 101 or 100 is on the screen','101' in v['strobe'] and '100' in v['strobe'],v['strobe']); h=[await A.evaluate(HIT,x) for x in ('.strobe-stop','#callpol-amb','#callpol-go')]+[await A.evaluate(FREE,'#strobe-sub'),await A.evaluate(FREE,'#strobe-do')]; ck('two linked: the words are free, Stop and the call buttons take a tap',h==['ok']*5,h)
    await tap(A,'#strobe-min'); await A.wait_for_timeout(300); await tap(A,'#callpol-bar .nudge-x'); await A.wait_for_timeout(7000); v=await says(A); await shot(A,'sent-home'); ck('two linked, main screen: sent to 2, nobody on the way yet',two in v['line'] and not COME.search(v['line']+v['button']),v); ck('two linked, main screen: the call button calls a SHOMER',not re.search('101',v['call']),v['call'])
    await until(B,card('Ann'),20); await tap(B,'#sos-tko .tk-b'); await B.wait_for_timeout(700); v=await says(A); ck('a SHOMER only looked at it: still nobody on the way',not COME.search(allof(v)),v)
    r=await tap(B,'#in-sos-%s .go'%uid('Ann')); got=await until(A,"Object.keys(SOSBUS.responders).length===1",25); await A.wait_for_timeout(1300); v=await says(A); await shot(A,'coming-home'); one_=T('שומר אחד בדרך','1 SHOMER on the way','حارس واحد في الطريق'); ck('a SHOMER tapped "I am coming": now, and only now, it says so, with the name',r=='ok' and got and one_ in v['line'] and 'Ben' in v['line'] and one_ in v['notif'],[r,v]); ck('the red strip says it in the same language',one_ in v['strip'],v['strip'])
    r=await tap(B,'#in-sos-%s .stand'%uid('Ann')); gone=await until(A,"Object.keys(SOSBUS.responders).length===0",25); await A.wait_for_timeout(1300); v=await says(A); await shot(A,'took-back-home'); ck('they took it back: nothing still says someone is on the way',r=='ok' and gone and not COME.search(v['line']+' '+v['strip']+' '+v['notif']+' '+v['help']+' '+v['card']) and two in v['line'],[r,v])
    ids=set(x[0] for x in await A.evaluate('__nat') if 'SOS' in x[1] or 'SOS' in x[2]); ck('one notification that changes, not a pile of them',len(ids)==1,await A.evaluate('__nat')); r=await tap(A,'#smp-sos'); ck('the big button ends it, and nothing is left behind',r=='ok' and await quiet(A),[r,await says(A)]); ck('two linked: no page errors',not A.errs+B.errs,A.errs[:3]+B.errs[:3]); await close(A,B,C)
async def t_offline(b):
    A,(B,)=await one(b,size=(360,640)); await off(A,True); await A.wait_for_timeout(400); await press(A); await active(A); await A.wait_for_timeout(500); v=await says(A); ck('no signal, first moment: nothing says it was sent or that help is coming',not SENT.search(v['strobe']+v['line']+v['notif']+v['card']+v['strip']) and not COME.search(allof(v)),v)
    await A.wait_for_timeout(5500); v=await says(A); await shot(A,'offline-full'); ck('no signal: the full screen and the notification say it was not sent, call 101 or 100 now',all(WAIT in v[k] and '101' in v[k] and '100' in v[k] for k in ('strobe','notif')),v); ck('no signal: nothing claims more',not SENT.search(allof(v)) and not COME.search(allof(v)) and not CALLING.search(allof(v)),v)
    h=[await A.evaluate(HIT,x) for x in ('.strobe-stop','#callpol-amb','#callpol-go')]+[await A.evaluate(FREE,'#strobe-sub'),await A.evaluate(FREE,'#strobe-do')]; ck('no signal, small phone: the words are free, Stop and the call buttons take a tap',h==['ok']*5,h)
    await tap(A,'#strobe-min'); await A.wait_for_timeout(300); await tap(A,'#callpol-bar .nudge-x'); await A.wait_for_timeout(7000); v=await says(A); await shot(A,'offline-home'); ck('no signal, main screen: not sent yet, call 101 or 100 now, and the call button dials an ambulance',WAIT in v['line'] and '101' in v['line'] and '100' in v['line'] and '101' in v['call'],v); h=await A.evaluate(FREE,'#smp-live-s'); ck('no signal, main screen, small phone: the line can be read',h=='ok',h)
    await off(A,False); await until(B,card('Ann'),45); await A.wait_for_timeout(2500); v=await says(A); await shot(A,'back-home'); one_=T('לשומר אחד','1 SHOMER','حارس واحد'); ck('signal back: now it says it was sent to 1, everywhere',one_ in v['line'] and one_ in v['notif'] and WAIT not in v['line']+v['notif']+v['strip'],v); ck('signal back: still nobody on the way',not COME.search(allof(v)),v)
    await tap(A,'#smp-sos'); ck('no signal: ends clean',await quiet(A)); ck('no signal: no page errors',not A.errs,A.errs[:3]); await close(A,B)
async def t_practice(b):
    A,(B,)=await one(b); await A.evaluate('practiceSOS()'); await A.wait_for_timeout(600); cd=await A.evaluate("document.getElementById('sos-cd').innerText"); ck('practice: the countdown says nothing will be sent',re.search(T('שום דבר לא יישלח','nothing will be sent','لن يُرسل شيء'),cd) and not re.search(T('שידור לשומרים','Broadcasting','البث إلى'),cd),cd); sp=' '.join(await A.evaluate('__spoken')); await active(A); await A.wait_for_timeout(1500); v=await says(A); await shot(A,'practice-full'); ck('practice: says nobody was notified, on the full screen and in the notification',PRAC in v['strobe'] and PRAC in v['notif'],v); ck('practice: no promise, spoken or written',not COME.search(allof(v)) and not CALLING.search(allof(v)+sp) and not SENT.search(allof(v)),[sp,v]); await tap(A,'#strobe-min'); await A.wait_for_timeout(1200); v=await says(A); ck('practice, main screen: the same',PRAC in v['line'],v); await tap(A,'#smp-sos'); ck('practice: ends clean',await quiet(A),await says(A)); await close(A,B)
async def t_silent(b):
    A,(B,)=await one(b); b0=(await says(A))['button']; await A.evaluate("silentSOS('duress')"); await active(A); await A.wait_for_timeout(3500); v=await says(A); await shot(A,'silent'); ck('silent SOS: it goes out',await until(B,card('Ann'),20)); ck('silent SOS: the 65+ screen shows nothing of it',v['button']==b0 and not v['line'] and not v['strobe'] and 'SOS' not in v['notif'] and not v['bar'],[b0,v]); ck('silent SOS: not even a ring round the button',not await A.evaluate("document.getElementById('smp-sos').classList.contains('act')")); r=await tap(A,'#smp-sos'); await A.wait_for_timeout(1800); v=await says(A); await shot(A,'silent-loud'); ck('silent SOS made loud: says it was sent to 1, nobody on the way',T('לשומר אחד','1 SHOMER','حارس واحد') in v['strobe'] and not COME.search(allof(v)),[r,v]); await close(A,B)
async def t_regular(b):
    A,_=await one(b,o=(),members=[],simple=False); await press(A,False); await A.wait_for_timeout(600); cd=await A.evaluate("document.getElementById('sos-cd').innerText"); ck('regular screen, nobody linked: the countdown does not say it goes to SHOMERs',not re.search(T('שידור לשומרים','Broadcasting to your SHOMERs','البث إلى حُرّاسك'),cd),cd); await active(A); await A.wait_for_timeout(2700); v=await says(A); await shot(A,'regular-none'); a=allof(v)
    ck('regular screen, nobody linked: full screen, strip, card and notification all say nobody was alerted',all(NONE in v[k] for k in ('strobe','strip','card','notif')),v); ck('regular screen, nobody linked: no false promise',not COME.search(a) and not CALLING.search(a) and not SENT.search(a),v); h=[await A.evaluate(HIT,x) for x in ('.strobe-stop','#callpol-go')]; ck('regular screen: Stop and Call take a tap',h==['ok']*2,h); await tap(A,'.strobe-stop'); ck('regular screen: ends clean',await quiet(A)); await close(A)
    A,(B,)=await one(b,simple=False); await off(A,True); await A.wait_for_timeout(400); await press(A,False); await active(A); await A.wait_for_timeout(5500); v=await says(A); await shot(A,'regular-offline'); ck('regular screen, no signal: says not sent, everywhere',all(re.search(T('עוד לא נשלח','not (been )?sent yet','لم يُرسَل'),v[k]) for k in ('strobe','strip','card','notif')),v); ck('regular screen, no signal: nothing claims more',not SENT.search(v['strobe']+v['strip']+v['card']+v['notif']) and not COME.search(allof(v)),v)
    await off(A,False); await until(B,card('Ann'),45); await A.wait_for_timeout(2500); v=await says(A); await shot(A,'regular-sent'); one_=T('לשומר אחד','1 SHOMER','حارس واحد'); ck('regular screen, signal back: sent to 1, nobody on the way yet',one_ in v['strobe'] and one_ in v['notif'] and one_ in v['card'] and not COME.search(allof(v)),v)
    await tap(B,'#sos-tko .tk-b'); await B.wait_for_timeout(700); await tap(B,'#in-sos-%s .go'%uid('Ann')); got=await until(A,"Object.keys(SOSBUS.responders).length===1",25); await A.wait_for_timeout(1300); v=await says(A); await shot(A,'regular-coming'); one_=T('שומר אחד בדרך','1 SHOMER on the way','حارس واحد في الطريق'); ck('regular screen: on the way only after the tap, strip and full screen',got and one_ in v['strip'] and one_ in v['strobe'],v)
    await tap(B,'#in-sos-%s .stand'%uid('Ann')); await until(A,"Object.keys(SOSBUS.responders).length===0",25); await A.wait_for_timeout(1300); v=await says(A); ck('regular screen: taken back, the strip stops saying it',not COME.search(v['strip']+v['strobe']+v['notif']+v['card']),v); await tap(A,'.strobe-stop'); ck('regular screen: ends clean, second',await quiet(A)); ck('regular screen: no page errors',not A.errs+B.errs,A.errs[:3]+B.errs[:3]); await close(A,B)
# ---- the floor the SHOMERs see (saved, unsaved, below ground, no barometer, moving during the SOS, after Stop)
def rec(who='Ann'): return db('sos/'+uid(who)) or {}
FL="(function(){var c=document.querySelector('#in-sos-%s .in-sos-fl'),k=document.querySelector('#sos-tko .tk-fl'),o=document.getElementById('sos-tko');return {card:c&&!c.hidden?c.textContent:'',full:(o&&o.classList.contains('on')&&k&&!k.hidden)?k.textContent:null};})()"%uid('Ann')
SAVED=T('שמור מראש','saved earlier','محفوظ مسبقًا'); UNK=T('הקומה לא ידועה','Floor not known','الطابق غير معروف'); EST=T('הערכה','Estimate','تقدير'); BELOW=T('2 קומות מתחת לרחוב','2 floors below the street','2 تحت مستوى الشارع'); F3=T('בערך קומה 3','about floor 3','الطابق ~3')
NATIVE="""(function(){ window._nativeCdFail=true; window.__hpa=null; Capacitor.Plugins.ShomerNative.pressure=function(){ return Promise.resolve(__hpa==null?{ok:false,reason:'none'}:{ok:true,hPa:__hpa,n:5}); }; })()"""
HPA=lambda m:1013.25*(1-m/44330)**5.2558
async def fl(B,want,t=20):
    for _ in range(t*2):
        v=await B.evaluate(FL)
        if v['card'] and all(w in v['card'] for w in want) and (v['full'] is None or all(w in v['full'] for w in want)): return v
        await B.wait_for_timeout(500)
    return None
async def t_floor_saved(b):
    A,(B,)=await one(b,simple=False); await A.evaluate("SS.places={home:{lat:31.90,lng:35.01,floor:'-1',apt:'12'}}; saveStore()"); await press(A,False); await active(A); await until(B,card('Ann'),20); v=await fl(B,['-1','12',SAVED]); await shot(B,'floor-saved'); ck('floor saved at home: the SHOMER sees floor -1, apartment 12, and that it was saved earlier',v,await B.evaluate(FL))
    ck('floor saved: it fits on the card and the full screen',v and await B.evaluate("(function(){return Array.from(document.querySelectorAll('.in-sos-fl,.tk-fl')).every(function(e){var r=e.getBoundingClientRect();return !e.offsetHeight||(r.left>=0&&r.right<=innerWidth&&e.scrollWidth<=e.clientWidth+1);});})()"))
    await A.evaluate("__geo.lat=31.92"); await A.wait_for_timeout(4500); await A.evaluate("sosFloorPush()"); v=await fl(B,[UNK]); ck('walked away from home during the SOS: the saved floor goes, and it says the floor is not known',v and not rec().get('floor'),[await B.evaluate(FL),rec().get('floor')])
    await A.evaluate("__geo.lat=31.90"); await A.wait_for_timeout(4500); await A.evaluate("sosFloorPush()"); ck('back home: the saved floor is back',await fl(B,['-1','12',SAVED]),await B.evaluate(FL)); await tap(A,'.strobe-stop'); await until(A,"sosPhase==='idle'",6); await A.wait_for_timeout(2500); r=rec(); ck('after Stop: floor and apartment are gone from the record',r.get('resolved') is True and not r.get('floor') and not r.get('floorE'),r); ck('floor saved: no page errors',not A.errs+B.errs,A.errs[:3]+B.errs[:3]); await close(A,B)
async def t_floor_unsaved(b):
    A,(B,)=await one(b); await press(A); await active(A); await until(B,card('Ann'),20); v=await fl(B,[UNK]); await shot(B,'floor-unknown'); ck('nothing saved, no barometer: says the floor is not known, asks to ask',v,await B.evaluate(FL)); await off(A,True); await A.wait_for_timeout(600); await tap(A,'.strobe-stop'); await close(A,B)
async def t_floor_baro(b):
    A,(B,)=await one(b,simple=False,plugin=True); await A.evaluate(NATIVE); await A.evaluate("__hpa=%f; SS.floorRef={p:1013.25,ts:Date.now()-60000,lat:31.90,lng:35.01}; saveStore()"%HPA(9.3)); await press(A,False); await active(A); await until(B,card('Ann'),20); ck('a street reading from the old version is not trusted: floor not known',await fl(B,[UNK]),await B.evaluate(FL))
    await A.evaluate("SS.floorRef={p:1013.25,ts:Date.now()-60000,lat:31.90,lng:35.01,w:1}; __hpa=%f"%HPA(-6.2)); t0=time.time(); v=await fl(B,[EST,BELOW],60); await shot(B,'floor-below'); ck('below the ground, measured by the phone by itself during the SOS: 2 floors below the street, marked as an estimate',v,[round(time.time()-t0),await B.evaluate(FL),await A.evaluate("[_floorFix,_sosFloorE]")])
    await A.evaluate("__hpa=%f; sosFloorRead()"%HPA(9.3)); ck('went up during the SOS: about floor 3',await fl(B,[EST,F3]),await B.evaluate(FL)); await A.evaluate("SS.places={home:{lat:31.90,lng:35.01,floor:'5',apt:'9'}}; __hpa=%f; sosFloorPush(); sosFloorRead()"%HPA(-6.2)); v=await fl(B,['5','9',SAVED,BELOW]); await shot(B,'floor-both'); ck('saved floor 5, but the phone measures the shelter: both are shown',v,await B.evaluate(FL))
    await A.evaluate("delete SS.places; __hpa=null; sosFloorPush(); sosFloorPushE()"); await A.wait_for_timeout(800); await A.evaluate("if(_sosFloorE) _sosFloorE.m-=200000; sosFloorPush(); sosFloorPushE()"); ck('the sensor stops answering, nothing saved: after 3 minutes it is not known again',await fl(B,[UNK]) and not rec().get('floor'),[await B.evaluate(FL),rec()]); await A.evaluate("SS.places={home:{lat:31.90,lng:35.01,floor:'5',apt:'9'}}; sosFloorPush()"); await fl(B,['5','9'])
    await off(A,True); await A.wait_for_timeout(500); await tap(A,'.strobe-stop'); await until(A,"sosPhase==='idle'",6); await off(A,False); ok=False
    for _ in range(60):
        r=rec()
        if r.get('resolved') is True and not r.get('floor') and not r.get('floorE'): ok=True; break
        await A.wait_for_timeout(700)
    ck('Stop with no signal: once it is back, floor and apartment are gone from the record',ok,rec()); ck('floor, barometer: no page errors',not A.errs+B.errs,A.errs[:3]+B.errs[:3]); await close(A,B)
async def t_floor_old(b):
    db('','DELETE'); L0=linked('Ann',['Ben']); db('sos/'+uid('Ann'),'PUT',{'uid':uid('Ann'),'id':'sOLD','lat':31.9,'lng':35.0,'ts':int(time.time()*1000)-3600000,'resolved':True,'resolvedTs':1,'type':'unknown','typeState':'self','floor':'f:3|a:12'}); A=await phone(b,L,me='Ann',state=st(L,**L0)); await ready(A); ok=False
    for _ in range(30):
        if not rec().get('floor'): ok=True; break
        await A.wait_for_timeout(500)
    ck('an SOS that ended before the update still held the apartment: it is removed at the first start',ok and rec().get('id')=='sOLD',rec()); await close(A)
# ---- found by a separate review
async def t_old_answer(b):
    A,(B,)=await one(b); await press(A); await active(A); await until(B,card('Ann'),20); await tap(B,'#sos-tko .tk-b'); await B.wait_for_timeout(600); await tap(B,'#in-sos-%s .go'%uid('Ann')); await until(A,"Object.keys(SOSBUS.responders).length===1",25); await tap(A,'.strobe-stop'); await until(A,"sosPhase==='idle'",6); await until(B,'!'+card('Ann'),20); await B.wait_for_timeout(2500); k='invites/rp_'+uid('Ben'); v=db(k) or {}; ck('the SOS ended: the SHOMER phone takes back "I am coming" by itself',not str(v.get('name','')).startswith('1|'),v)
    n=await B.evaluate("packSOS(true,'Ben',31.905,35.012,'%s')"%uid('Ann')); db(k,'PUT',{'fromUid':uid('Ben'),'ts':int(time.time()*1000)-600000,'name':n}); await A.reload(wait_until='domcontentloaded'); await ready(A); await A.evaluate(SPY); r=await press(A); await active(A); await A.wait_for_timeout(6000); v=await says(A); await shot(A,'old-answer'); ck('an old "I am coming" from an earlier SOS, app opened again: the new SOS does not say someone is on the way',r=='ok' and not COME.search(allof(v)) and T('לשומר אחד','1 SHOMER','حارس واحد') in v['strobe'],[r,v]); sp=' '.join(await A.evaluate('__spoken')); ck('and the voice does not say it',not COME.search(sp),sp)
    await tap(B,'#sos-tko .tk-b'); await B.wait_for_timeout(600); await tap(B,'#in-sos-%s .go'%uid('Ann')); ck('a new "I am coming" does count',await until(A,"Object.keys(SOSBUS.responders).length===1",25)); await tap(A,'.strobe-stop'); await close(A,B)
async def t_unlinked(b):
    A,(B,)=await one(b,size=(360,640)); await close(B); db('pairs/%s/%s'%(uid('Ben'),uid('Ann')),'DELETE'); db('pairs/%s/%s'%(uid('Ann'),uid('Ben')),'DELETE'); await A.wait_for_timeout(4000); await press(A); await active(A); ok=False
    for _ in range(50):
        v=await says(A)
        if NONE in v['strobe'] and NONE in v['notif'] and NONE in v['strip']: ok=True; break
        await A.wait_for_timeout(600)
    await shot(A,'unlinked'); ck('the only SHOMER removed them: says nobody was alerted, call 101 or 100',ok,[v,await A.evaluate("[FB._pairedUids,(SS.sosGa||{}).no,gdState().pairs.length]"),db('pairs')]); await tap(A,'.strobe-stop'); await close(A)
async def t_no_invented_type(b):
    A,(B,)=await one(b,simple=False); await press(A,False); await active(A); await A.wait_for_timeout(17000); v=await A.evaluate("({type:curSosType,t:__toasts.map(function(x){return x[0]}),f:document.getElementById('strobe-sub').textContent})"); ck('17 seconds into an SOS nobody classified: the type stays unknown, on the phone and for the SHOMERs',v['type']=='unknown' and rec().get('type')=='unknown' and not any(re.search(T('סיווג/ה','classified','صنّف'),x) for x in v['t']),[v,rec()]); await tap(A,'.strobe-stop'); await close(A,B)
async def t_never_sent(b):
    A,(B,)=await one(b,size=(360,640)); await off(A,True); await A.wait_for_timeout(300); await press(A); await active(A); await A.wait_for_timeout(3500); await A.evaluate("SS.sosLive.ts-=40*60000; saveStore(); localStorage.setItem(SOS_Q_KEY,JSON.stringify(sosQueueRead().map(function(x){x.queuedAt-=40*60000;return x;})))"); A.block='127.0.0.1:9000'; await off(A,False); await A.reload(wait_until='domcontentloaded'); A.block=None; got=await until(A,"!!document.getElementById('sos-restore-bar')",30); await A.evaluate(SPY); await A.wait_for_timeout(3000); v=await says(A); await shot(A,'never-sent'); sent=bus_active()
    ck('an SOS that never left the phone, opened again after 40 minutes: says it was not sent, and asks',got and T('לא נשלח','not sent','لم يُرسَل') in v['restore'] and T('לא נשלח','was not sent','لم يُرسَل') in v['line'] and not re.search(T('הוא נשלח','It was sent','أُرسل قبل'),v['restore']) and not SENT.search(v['line']+v['restore']),[got,sent,v]); r=await tap(A,'#sosr-keep'); ck('"I still need help" sends it now',r=='ok' and await until(B,card('Ann'),30),r); await A.wait_for_timeout(2000); v=await says(A); ck('and then it says sent to 1',T('לשומר אחד','1 SHOMER','حارس واحد') in v['line'],v); await tap(A,'#smp-sos'); await close(A,B)
def bus_active(): return [k for k,v in (db('invites') or {}).items() if k.startswith('sos_') and str((v or {}).get('name','')).startswith('1|')]
async def t_no_place(b):
    A,(B,)=await one(b,size=(360,640),geo=('deny',0,0,0)); await press(A); await active(A); await until(A,"SS.sosLive&&SS.sosLive.got",25); await A.wait_for_timeout(2700); v=await says(A); await shot(A,'no-place-full'); w=T('המיקום שלך עוד לא ידוע','Your location is not known yet','موقعكم غير معروف بعد'); ck('sent without a location: says so, and to call and say where',w in v['strobe'] and w in v['notif'],v); h=[await A.evaluate(HIT,x) for x in ('.strobe-stop','#callpol-amb','#callpol-go')]+[await A.evaluate(FREE,'#strobe-sub'),await A.evaluate(FREE,'#strobe-do')]; ck('sent without a location, small phone: the words are free, Stop and the call buttons take a tap',h==['ok']*5,h); await tap(A,'#strobe-min'); await A.wait_for_timeout(300); await tap(A,'#callpol-bar .nudge-x'); await A.wait_for_timeout(600); h=[await A.evaluate(HIT,'#smp-sos'),await A.evaluate(FREE,'#smp-live-s')]; await shot(A,'no-place-home'); ck('sent without a location, main screen, small phone: the button and the words are free',h==['ok']*2,h); await tap(A,'#smp-sos'); await close(A,B)
TESTS=[(k[2:],v) for k,v in list(globals().items()) if k.startswith('t_')]
async def m():
    start_server()
    async with async_playwright() as pw:
        b=await pw.chromium.launch(args=['--no-sandbox','--disable-gpu','--autoplay-policy=no-user-gesture-required'])
        for n,f in TESTS:
            if ONLY and n not in ONLY: continue
            t0=time.time()
            try: await asyncio.wait_for(f(b),240)
            except Exception as e: ck(n+': the test itself ran to the end',False,(str(e) or type(e).__name__)[:300]); traceback.print_exc(limit=2)
            for c in list(b.contexts): await c.close()
            print(f'-- {n} {time.time()-t0:.0f}s',flush=True)
        await b.close()
    done('TRUTH '+L)
asyncio.run(m())
