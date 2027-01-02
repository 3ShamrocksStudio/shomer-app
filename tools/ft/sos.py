"""SOS end to end on simulated phones: start, cancel, stop, receive, several at once, and bad conditions. Usage: python3 tools/ft/sos.py he|en|ar   (c) 2026 3Shamrocks Studio (Dave Markovich)."""
import asyncio, sys, time, traceback
from ft_lib import *
L=sys.argv[1]; PART=int(os.environ.get('FT_PART') or 0); ONLY=sys.argv[2:]
T=lambda he,en,ar:{'he':he,'en':en,'ar':ar}[L]
card=lambda who:"!!document.getElementById('in-sos-%s')"%uid(who)
async def pair(b,a='Ann',o=('Ben',),salts=True,geo=('ok',31.90,35.01,0),**k):
    db('','DELETE'); s=st(L,**linked(a,list(o),salts)); s['sos']={'countdown':5}; A=await phone(b,L,me=a,state=s,geo=geo,**k); B=[]
    for n in o: B.append(await phone(b,L,me=n,state=st(L,**linked(n,[a],salts)),geo=('ok',31.905,35.012,0)))
    for p in [A]+B: await ready(p); await p.evaluate(CATCH)
    return A,B
async def press(A): return await tap(A,'#sos-btn')
async def active(A,t=15): return await until(A,"sosPhase==='active'",t)
async def stop(A):
    v=await A.evaluate("(function(){var s=document.getElementById('sos-strobe');return (s&&s.offsetHeight)?'.strobe-stop':'#ss-cancel';})()"); return v+': '+await tap(A,v)
async def close(*ps):
    for p in ps: await p.context.close()
def rec(who): return db('sos/'+uid(who))
def bus(who): return [k for k,v in (db('invites') or {}).items() if k.startswith('sos_'+uid(who)[:20]) and str((v or {}).get('name','')).startswith('1|')]

async def t_normal(b):
    A,(B,C)=await pair(b,o=('Ben','Cat')); r=await press(A); ck('normal: a real tap on SOS starts the countdown',r=='ok' and await until(A,"sosPhase==='countdown'",3),r)
    await A.wait_for_timeout(900); ck('normal: nothing has left the phone during the countdown',not rec('Ann') and not bus('Ann') and not db('ping'))
    await A.screenshot(path=f'{OUT}/{L}-sos-countdown.png'); ck('normal: SOS goes active',await active(A)); t0=time.time()
    got=[await until(x,card('Ann'),20) for x in (B,C)]; ck('normal: both SHOMERs get the card',all(got),[got,round(time.time()-t0,1)])
    await A.wait_for_timeout(1500); await A.screenshot(path=f'{OUT}/{L}-sos-active.png'); await B.screenshot(path=f'{OUT}/{L}-sos-received.png')
    ping=db('ping') or {}; ck('normal: the locked-phone alarm is sent to both',all(((ping.get(uid(x)) or {}).get(uid('Ann')) or {}).get('level')=='alarm' for x in ('Ben','Cat')),list(ping))
    r=await tap(B,'#sos-tko .tk-b'); ck('normal: "I see it" on the full red screen takes a real tap',r=='ok',r); await B.wait_for_timeout(700)
    r=await tap(B,'#in-sos-%s .go'%uid('Ann')); ck('normal: "I am coming" takes a real tap',r=='ok',r)
    h=await until(A,"/1|SHOMER|שומר|حارس/.test((document.getElementById('ss-s')||{}).textContent||'')&&!/ממתין|Waiting|بانتظار/.test(document.getElementById('ss-s').textContent)",25); ck('normal: the sender is told help is coming',h,await A.evaluate("document.getElementById('ss-s').textContent"))
    r=await stop(A); ck('normal: Stop takes a real tap',r.endswith('ok'),r); ck('normal: the SOS ends on the sender',await until(A,"sosPhase==='idle'",5))
    ck('normal: the card goes away for both',all([await until(x,'!'+card('Ann'),15) for x in (B,C)])); ck('normal: they are told it was a false alarm',await until(B,"__toasts.some(function(t){return /false alarm|אזעקת שווא|إنذار كاذب/.test(t[0]);})",8),await B.evaluate('__toasts'))
    ck('normal: no page errors',not A.errs+B.errs+C.errs,A.errs+B.errs+C.errs); await close(A,B,C)
async def t_cancel(b):
    A,(B,)=await pair(b); await press(A); await until(A,"sosPhase==='countdown'",3); await A.wait_for_timeout(1500); r=await tap(A,'#sos-cd-cancel'); ck('cancel: a real tap on Cancel is taken',r=='ok',r); ck('cancel: back to idle',await until(A,"sosPhase==='idle'",3))
    await A.wait_for_timeout(9000); ck('cancel: nothing was ever sent',not rec('Ann') and not bus('Ann') and not db('ping') and not [k for k in (db('dashfeed') or {}) if not k.startswith('hb_')],[rec('Ann'),bus('Ann'),db('ping')]); ck('cancel: the other phone shows nothing',not await B.evaluate(card('Ann')))
    ck('cancel: the siren is off',await A.evaluate("!_alarmLoopTimer&&!_alarmVibeTimer"))
    await press(A); await until(A,"sosPhase==='countdown'",3); await A.wait_for_timeout(300); r=await press(A); await A.wait_for_timeout(300); z=await A.evaluate('sosPhase'); ck('cancel: a second tap during the countdown does not send the SOS at once',z!='active',[r,z]); await close(A,B)
async def t_stop_gps(b):
    A,(B,)=await pair(b,geo=('ok',31.90,35.01,6000)); await A.evaluate("userLat=null;userLng=null; __geo.delay=6000;"); await press(A); await active(A); await A.wait_for_timeout(900); r=await stop(A)
    ck('stop while the phone is still looking for its place: Stop is taken',r.endswith('ok') and await until(A,"sosPhase==='idle'",4),r); await A.wait_for_timeout(9000)
    ck('stop while the phone is still looking for its place: NO alert goes out afterwards',not bus('Ann') and not await B.evaluate(card('Ann')),{'still active on the server':bus('Ann'),'card on the SHOMER phone':await B.evaluate(card('Ann')),'sender phase':await A.evaluate('sosPhase'),'sender was told':(await A.evaluate('__toasts'))[-3:]}); await B.screenshot(path=f'{OUT}/{L}-false-sos-after-stop.png'); await close(A,B)
async def t_offline_start(b):
    A,(B,)=await pair(b); await A.context.set_offline(True); await A.wait_for_timeout(500); await press(A); ck('no connection: the SOS still starts',await active(A)); await A.wait_for_timeout(5000)
    t=await A.evaluate("({t:document.getElementById('ss-t').textContent,s:document.getElementById('ss-s').textContent,toasts:__toasts.map(function(x){return x[0];})})"); await A.screenshot(path=f'{OUT}/{L}-sos-offline.png')
    ck('no connection: the phone says the alert has NOT gone out',any(re.search('not sent yet|טרם נשלחה|لم يُرسل|لم تُرسل',x) for x in t['toasts']),t['toasts']); ck('no connection: the red strip does not claim the location was shared',not re.search('location shared|מיקומך שותף|تمت مشاركة موقعك',t['t']),t)
    await A.context.set_offline(False); t0=time.time(); got=await until(B,card('Ann'),45); ck('connection back: the SHOMER gets the SOS',got,round(time.time()-t0,1)); await A.wait_for_timeout(1500)
    ck('connection back: the locked-phone alarm goes out too',await until(A,"1",1) and ((db('ping/%s/%s'%(uid('Ben'),uid('Ann'))) or {}).get('level')=='alarm'),db('ping')); ck('connection back: the full SOS record (with place) is there',(rec('Ann') or {}).get('resolved') is False,rec('Ann'))
    await stop(A); ck('and Stop ends it',await until(B,'!'+card('Ann'),15)); await close(A,B)
async def t_offline_cancelled(b):
    A,(B,)=await pair(b); await A.context.set_offline(True); await press(A); await active(A); await A.wait_for_timeout(1200); await stop(A); await until(A,"sosPhase==='idle'",4); await A.wait_for_timeout(3000); q=await A.evaluate("sosQueueRead().length"); await A.context.set_offline(False); await A.wait_for_timeout(16000)
    ck('SOS started and stopped with no connection: nothing is sent when it comes back',not bus('Ann') and not await B.evaluate(card('Ann')) and (rec('Ann') or {}).get('resolved') is not False,{'waiting in the queue after Stop':q,'active':bus('Ann'),'card':await B.evaluate(card('Ann'))}); await close(A,B)
async def t_stop_offline(b):
    A,(B,)=await pair(b); await press(A); await active(A); await until(B,card('Ann'),20); await A.context.set_offline(True); await A.wait_for_timeout(800); await stop(A); await until(A,"sosPhase==='idle'",4); await A.wait_for_timeout(2500); t=await A.evaluate("__toasts.map(function(x){return x[0];}).slice(-3)"); await A.screenshot(path=f'{OUT}/{L}-stop-offline.png')
    ck('Stop with no connection: the phone does not claim the SHOMERs were told',not any(re.search('Your SHOMERs got|השומרים שלך קיבלו|تلقّى حُرّاسك',x) for x in t),t)
    await A.context.set_offline(False); ok=await until(B,'!'+card('Ann'),40); ck('Stop with no connection: once it is back, the alert ends for the SHOMERs',ok,{'server':(rec('Ann') or {}).get('resolved'),'bus active':bus('Ann')}); ck('Stop with no connection: the ringing alarm is stood down too',(db('ping/%s/%s'%(uid('Ben'),uid('Ann'))) or {}).get('level')=='stop',db('ping'))
    await A.reload(wait_until='domcontentloaded'); await ready(A); await A.wait_for_timeout(2500); ck('Stop with no connection: the SOS does not come back on the next start',await A.evaluate("sosPhase")=='idle',await A.evaluate("sosPhase")); await close(A,B)
async def t_drop_mid(b):
    A,(B,)=await pair(b); await press(A); await active(A); await until(B,card('Ann'),20); await B.context.set_offline(True); await B.wait_for_timeout(6000); ck('the SHOMER loses the connection: the open SOS stays on their screen',await B.evaluate(card('Ann'))); await stop(A); await A.wait_for_timeout(1500); await B.context.set_offline(False)
    ck('the SHOMER is back: the ended SOS goes away',await until(B,'!'+card('Ann'),60)); await close(A,B)
async def t_reload(b):
    A,(B,)=await pair(b); await press(A); await active(A); await until(B,card('Ann'),20); await A.wait_for_timeout(1500); await A.reload(wait_until='domcontentloaded'); ok=await until(A,"!!document.getElementById('sos-restore-bar')&&sosPhase==='active'",25); ck('app closed and opened during an SOS: it is still there, with a stop',ok); await A.wait_for_timeout(800); await A.screenshot(path=f'{OUT}/{L}-sos-restored.png')
    r=await tap(A,'#sosr-cancel'); ck('app reopened: the stop button takes a tap',r=='ok',r); ck('app reopened: the SHOMER sees it end',await until(B,'!'+card('Ann'),15)); await close(A,B)
async def t_late_open(b):
    A,(B,)=await pair(b); await close(B); await press(A); await active(A); await A.wait_for_timeout(2000); B=await phone(b,L,me='Ben',state=st(L,**linked('Ben',['Ann'])),geo=('ok',31.905,35.012,0)); ck('SHOMER opens the app after the SOS started: the card is there',await until(B,card('Ann'),25)); await close(A,B)
async def t_twice(b):
    A,(B,)=await pair(b); await press(A); await active(A); await until(B,card('Ann'),20); await stop(A); await until(B,'!'+card('Ann'),15); await A.wait_for_timeout(600); r=await press(A); ck('a second SOS right after a stop: it starts',await active(A),r); ck('a second SOS right after a stop: the SHOMER gets it again',await until(B,card('Ann'),30)); ck('a second SOS within a minute: the full record follows',await until(A,"1",1) is not None and await wait_rec(A),rec('Ann')); await stop(A); await close(A,B)
async def wait_rec(A):
    for _ in range(50):
        if (rec('Ann') or {}).get('resolved') is False: return True
        await A.wait_for_timeout(1500)
    return False
async def t_three(b):
    db('','DELETE'); names=['Ben','Cat','Dan']; A=await phone(b,L,me='Ann',state=st(L,**linked('Ann',names))); S=[]
    for n in names: s=st(L,**linked(n,['Ann'])); s['sos']={'countdown':5}; S.append(await phone(b,L,me=n,state=s,geo=('ok',31.90+0.01*len(S),35.02,0)))
    for p in [A]+S: await ready(p)
    for p in S: await press(p)
    for p in S: await active(p)
    got={n:bool(await until(A,card(n),20)) for n in names}; ck('three SOS at once: all three cards arrive',all(got.values()),got); await A.wait_for_timeout(1500); r=await tap(A,'#sos-tko .tk-b'); ck('three SOS at once: the full red screen can be answered',r=='ok',r); await A.wait_for_timeout(900); await A.screenshot(path=f'{OUT}/{L}-three-sos.png')
    g=await A.evaluate("""()=>Array.from(document.querySelectorAll('.in-sos')).map(function(d){ var r=d.getBoundingClientRect(); var hit=function(s){ var e=d.querySelector(s); if(!e) return 'none'; var q=e.getBoundingClientRect(); var t=document.elementFromPoint(q.left+q.width/2,q.top+q.height/2); return t&&(t===e||e.contains(t))?'ok':'covered'; }; return {who:d.querySelector('.in-sos-n').textContent,top:Math.round(r.top),h:Math.round(r.height),name:hit('.in-sos-n'),go:hit('.go'),call:hit('.call')}; })"""); ck('three SOS at once: each one can be seen and answered',len(g)==3 and all(x['go']=='ok' and x['name']=='ok' for x in g),g)
    n=await A.evaluate("document.body.innerText.match(/\\b3\\b/)?1:0"); note('three SOS at once: is the number 3 shown anywhere',n)
    top=[x for x in g if x['go']=='ok']; 
    if top:
        w=top[0]['who']; r=await tap(A,'#in-sos-%s .in-x'%uid(w)); left=await A.evaluate("Array.from(document.querySelectorAll('.in-sos')).map(function(d){return d.querySelector('.in-sos-n').textContent;})"); ck('three SOS at once: closing one leaves the other two',r=='ok' and len(left)==2,[r,left])
    await stop(S[0]); await A.wait_for_timeout(4000); note('after one ends',await A.evaluate("Array.from(document.querySelectorAll('.in-sos')).map(function(d){return d.querySelector('.in-sos-n').textContent;})")); ck('three SOS at once: no page errors',not A.errs,A.errs); await close(A,*S)
async def t_noloc(b):
    A,(B,)=await pair(b,geo=('deny',0,0,0)); await press(A); await active(A); ck('location refused: the SOS still reaches the SHOMER',await until(B,card('Ann'),20)); await B.wait_for_timeout(800); ck('location refused: the card says the place is not known yet',await B.evaluate("/pending|ממתין|الانتظار/.test((document.querySelector('.in-sos-dist')||{}).textContent||'')"),await B.evaluate("(document.querySelector('.in-sos-dist')||{}).textContent")); t=await A.evaluate("document.getElementById('ss-t').textContent"); ck('location refused: the sender is not told the place was shared',not re.search('location shared|מיקומך שותף|تمت مشاركة موقعك',t),t); await B.screenshot(path=f'{OUT}/{L}-sos-noloc-received.png'); await close(A,B)
    A,(B,)=await pair(b,salts=False,geo=('deny',0,0,0)); await press(A); await active(A); await A.wait_for_timeout(9000); ck('location refused, link without its first exchange: the SOS still reaches the SHOMER on screen',await B.evaluate("%s||!!document.getElementById('ga-ov')"%card('Ann')),{'card':await B.evaluate(card('Ann')),'alarm screen':await B.evaluate("!!document.getElementById('ga-ov')"),'ping':db('ping')}); await close(A,B)
async def t_expired(b):
    A,(B,)=await pair(b); A.block=r'v1/token'; await A.evaluate("FB.idToken=%s; FB.idTokenExp=Date.now()-1000"%json.dumps(tok(uid('Ann'),-100))); await press(A); await active(A); await A.wait_for_timeout(8000); t=await A.evaluate("__toasts.map(function(x){return x[0];})"); got=await B.evaluate(card('Ann'))
    ck('sign-in ran out and cannot be renewed: either it arrives, or the phone says it did not',got or any(re.search('not sent yet|טרם נשלחה|لم يُرسل|لم تُرسل',x) for x in t),{'arrived':got,'told':t}); A.block=None; ck('sign-in renewed: the SOS arrives',await until(B,card('Ann'),40)); await close(A,B)
async def t_pin(b):
    A,(B,)=await pair(b); await A.evaluate("SS.security.pin='1234';saveStore()"); await press(A); await active(A); await until(B,card('Ann'),20); r=await stop(A); ck('cancel code: Stop asks for the code',r.endswith('ok') and await until(A,"document.getElementById('sos-pin').classList.contains('on')",4),r); ck('cancel code: the siren stops at once, before the code',await A.evaluate("!_alarmLoopTimer")); await A.wait_for_timeout(400); await A.screenshot(path=f'{OUT}/{L}-pin.png')
    ck('cancel code: the SHOMER still sees the SOS until the code is right',await B.evaluate(card('Ann')))
    for k in range(3):
        for d in '9999': await A.evaluate("pinDigit('%s')"%d)
        await A.evaluate("try{pinSubmit()}catch(e){}"); await A.wait_for_timeout(400)
    ck('cancel code: three wrong codes do not close the SOS',await A.evaluate("sosPhase")=='active'); await A.evaluate("if(!document.getElementById('sos-pin').classList.contains('on')) sosImOk()"); await A.wait_for_timeout(1500); await A.evaluate("_pinBuf='';reflectPinDots()")
    for d in '1234': await A.evaluate("pinDigit('%s')"%d)
    await A.evaluate("try{pinSubmit()}catch(e){}"); ck('cancel code: the right one closes it',await until(A,"sosPhase==='idle'",5),await A.evaluate("document.getElementById('sos-pin').innerText.slice(0,200)")); ck('cancel code: the SHOMER sees it end',await until(B,'!'+card('Ann'),15)); await close(A,B)
async def t_practice(b):
    A,(B,)=await pair(b); await A.evaluate("practiceSOS()"); ck('practice: it runs',await active(A)); await A.wait_for_timeout(5000); ck('practice: nothing leaves the phone',not rec('Ann') and not bus('Ann') and not db('ping'),[rec('Ann'),bus('Ann'),db('ping')]); await A.screenshot(path=f'{OUT}/{L}-practice.png'); await stop(A); ck('practice: it ends',await until(A,"sosPhase==='idle'",5)); await A.wait_for_timeout(500); await press(A); await active(A); ck('a real SOS after a practice is really sent',await until(B,card('Ann'),20)); await close(A,B)
async def t_auto(b):
    for tr in ('shake','dms'):
        A,(B,)=await pair(b); await A.evaluate("dmsActive=true; triggerSOS('%s')"%tr); ck(f'{tr}: ten seconds to cancel, on the whole screen',await until(A,"window._sosPre===true&&"+seen('sos-pre-cancel'),3)); await A.wait_for_timeout(900); await A.screenshot(path=f'{OUT}/{L}-pre-{tr}.png'); r=await tap(A,'#sos-pre-cancel'); ck(f'{tr}: Cancel takes a tap and nothing is sent',r=='ok' and await until(A,"sosPhase==='idle'",3) and not bus('Ann'),r); await A.wait_for_timeout(500)
        await A.evaluate("dmsActive=true; triggerSOS('%s')"%tr); await until(A,"window._sosPre===true",3); r=await tap(A,'#sos-pre-now'); ck(f'{tr}: "Send now" sends at once',r=='ok' and await until(B,card('Ann'),20),r); await close(A,B)
async def t_checkin(b):
    A,(B,)=await pair(b); await A.evaluate("SS.checkin={enabled:true,SHOMERs:['mBen'],freqMin:30,windowSec:3,due:0,awaiting:false}; checkinPrompt()"); await A.wait_for_timeout(700); await A.screenshot(path=f'{OUT}/{L}-checkin-ask.png'); ok=await until(A,"document.getElementById('checkin-miss').classList.contains('on')",10); await A.wait_for_timeout(4000); said=await A.evaluate("document.getElementById('ci-miss-sub').textContent"); await A.screenshot(path=f'{OUT}/{L}-checkin-missed.png')
    sees=await B.evaluate("({t:__toasts.map(function(x){return x[0];}),ov:!!document.querySelector('#ga-ov,.in-sos,.as-card,#assist-card,[id^=assist]'),body:document.body.innerText.indexOf('Ann')>=0})"); al=db('alarms') or {}; ck('missed check-in: the SHOMER whose app is open sees something',sees['ov'] or len(sees['t'])>0,{'other phone':sees,'left on the server for a push service':len(al),'ping':db('ping'),'the phone told its owner':said}); await close(A,B)
async def t_guardcheck(b):
    A,(B,)=await pair(b); await A.evaluate("gaOpen('mBen')"); await A.wait_for_timeout(400); r=await tap(A,'.ga-check'); ck('"All good?": asked with a tap',r=='ok',r); ck('"All good?": the other phone asks',await until(B,"!!document.querySelector('.ga-ok')",15)); await B.wait_for_timeout(300); await B.screenshot(path=f'{OUT}/{L}-allgood.png'); r=await tap(B,'.ga-ok'); ck('"All good?": the answer comes back',r=='ok' and await until(A,"__toasts.some(function(t){return /all good|הכל טוב|كل شيء بخير/i.test(t[0])&&/✓ Ben/.test(t[0]);})",15),[r,await A.evaluate('__toasts')]); await close(A,B)
# ---- round 2: a connection that comes and goes, one alarm per SOS, check-in and the daily "I'm OK"
WATCH="""(function(){ window.__rings=[]; var g=gaShow; gaShow=function(f,v){ __rings.push([v.level,v.id,v.why||'']); return g(f,v); }; window.__tko=0; var e=document.getElementById('sos-tko'),on=false; new MutationObserver(function(){ var n=e.classList.contains('on'); if(n&&!on) __tko++; on=n; }).observe(e,{attributes:true}); })()"""
async def slots(A,B,secs,who='Ann',to='Ben'):
    """every alarm id that ever stood in the SHOMER's inbox (what a locked Android phone reads once a minute)"""
    ids=[]; t=time.time()
    while time.time()-t<secs:
        v=db('ping/%s/%s'%(uid(to),uid(who)))
        if v and [v.get('level'),v.get('id')] not in ids: ids.append([v.get('level'),v.get('id')])
        await A.wait_for_timeout(400)
    return ids
async def t_flap(b):
    A,(B,)=await pair(b); await B.evaluate(WATCH); await A.context.set_offline(True); await press(A); await active(A); await A.wait_for_timeout(2500); ids=[]
    for k in range(4): await A.context.set_offline(False); ids+=await slots(A,B,2.2); await A.context.set_offline(True); await A.wait_for_timeout(1500)
    await A.context.set_offline(False); ok=await until(B,card('Ann'),40); ck('signal comes and goes at the start: the SHOMER gets the SOS',ok); ids+=await slots(A,B,16); alarm={x[1] for x in ids if x[0]=='alarm'}
    ck('signal comes and goes: a locked phone is told once, with one alarm',len(alarm)==1,ids); r=await B.evaluate('({rings:__rings,tko:__tko})'); ck('signal comes and goes: the open phone is alarmed once',r['tko']==1 and len({x[1] for x in r['rings']})<=1,r)
    ck('signal comes and goes: the full record is there',(rec('Ann') or {}).get('resolved') is False,rec('Ann'))
    for k in range(2): await A.context.set_offline(True); await A.wait_for_timeout(1500); await A.context.set_offline(False); await A.wait_for_timeout(2500)
    n=await B.evaluate('__tko'); ck('later drops during the SOS do not alarm anyone again',n==1 and len({x[1] for x in await slots(A,B,3) if x[0]=='alarm'}|alarm)==1,n)
    await A.context.set_offline(True); await stop(A); await until(A,"sosPhase==='idle'",4); await A.wait_for_timeout(1500); await A.context.set_offline(False); await A.wait_for_timeout(300); await A.context.set_offline(True); await A.wait_for_timeout(1500); await A.context.set_offline(False)
    ck('stopped while the signal comes and goes: it ends for the SHOMER',await until(B,'!'+card('Ann'),45)); await A.wait_for_timeout(14000); v=db('ping/%s/%s'%(uid('Ben'),uid('Ann'))) or {}; ck('stopped while the signal comes and goes: the locked-phone alarm is stood down and stays down',v.get('level')=='stop' and not bus('Ann') and (rec('Ann') or {}).get('resolved') is True,[v,bus('Ann'),rec('Ann')])
    ck('signal comes and goes: no page errors',not A.errs and not B.errs,[A.errs[:3],B.errs[:3]]); await close(A,B)
async def t_stop_then_new(b):
    A,(B,)=await pair(b); await B.evaluate(WATCH); await press(A); await active(A); await until(B,card('Ann'),20); await A.context.set_offline(True); await stop(A); await until(A,"sosPhase==='idle'",4); await A.wait_for_timeout(1200); await press(A); ck('stopped offline, then a new SOS: it starts',await active(A)); await A.wait_for_timeout(1500); await A.context.set_offline(False); await A.wait_for_timeout(22000)
    v=db('ping/%s/%s'%(uid('Ben'),uid('Ann'))) or {}; ck('stopped offline, then a new SOS: the old stop does not end the new one',await B.evaluate(card('Ann')) and bus('Ann') and v.get('level')=='alarm',[bus('Ann'),v,await B.evaluate(card('Ann'))]); await stop(A); ck('and its own stop ends it',await until(B,'!'+card('Ann'),20)); await close(A,B)
async def t_stop_restart(b):
    A,(B,)=await pair(b); await press(A); await active(A); await until(B,card('Ann'),20); await A.wait_for_timeout(1500); await A.context.set_offline(True); await stop(A); await until(A,"sosPhase==='idle'",4); await A.wait_for_timeout(800); await A.context.set_offline(False); await A.reload(wait_until='domcontentloaded'); ck('stopped offline, app closed at once and opened later: it ends for the SHOMER',await until(B,'!'+card('Ann'),45)); await A.wait_for_timeout(5000); ck('stopped offline, app reopened: no SOS comes back',await A.evaluate('sosPhase')=='idle',await A.evaluate('sosPhase')); await close(A,B)
async def t_locked(b):
    A,(B,)=await pair(b); await close(B); await press(A); await active(A); ids=await slots(A,None,5); ck('locked phone: one alarm is waiting for it',[x[0] for x in ids]==['alarm'],ids); await stop(A); ids=await slots(A,None,5); ck('locked phone: Stop stands it down',ids and ids[-1][0]=='stop',ids); await close(A)
async def t_checkin2(b):
    CI="SS.checkin={enabled:true,SHOMERs:['mBen'],freqMin:30,windowSec:3,due:0,awaiting:false}; checkinPrompt()"
    A,(B,)=await pair(b); await B.evaluate(WATCH); await A.evaluate(CI); await until(A,"document.getElementById('checkin-miss').classList.contains('on')",10); ck('missed check-in: the SHOMER is alerted',await until(B,"!!document.getElementById('ga-ov')",15)); t=await B.evaluate("(document.getElementById('ga-ov')||{}).innerText||''"); note('missed check-in, what the SHOMER reads',t); await B.wait_for_timeout(300); await B.screenshot(path=f'{OUT}/{L}-checkin-received.png'); await A.screenshot(path=f'{OUT}/{L}-checkin-missed2.png')
    said=await A.evaluate("document.getElementById('ci-miss-sub').textContent"); note('missed check-in, what the person reads',said); ids=await slots(A,B,14); ck('missed check-in: one alert, not several',len({x[1] for x in ids if x[0]=='alert'})<=1 and await B.evaluate("__rings.length")<=1,[ids,await B.evaluate('__rings')])
    r=await tap(A,'#ci-miss-ok'); ck('missed check-in: "I am OK" takes a tap and the alert ends for the SHOMER',r=='ok' and await until(B,"!document.getElementById('ga-ov')",15),r); await close(A,B)
    A,(B,)=await pair(b); await B.evaluate(WATCH); await A.context.set_offline(True); await A.evaluate(CI); await until(A,"document.getElementById('checkin-miss').classList.contains('on')",10); await A.wait_for_timeout(3000); said=await A.evaluate("document.getElementById('ci-miss-sub').textContent"); ck('missed check-in with no connection: the screen does not say they were alerted',not re.search('were alerted|was sent|קיבלו|נשלחה|أُرسل',said),said); await A.screenshot(path=f'{OUT}/{L}-checkin-offline.png')
    await A.context.set_offline(False); ck('missed check-in, connection back: the SHOMER is alerted',await until(B,"!!document.getElementById('ga-ov')",30)); await A.wait_for_timeout(14000); ck('missed check-in, connection back: once',await B.evaluate("__rings.length")==1,await B.evaluate('__rings')); r=await tap(B,'#ga-ov .ga-ok'); ck('missed check-in: the SHOMER answers and the person sees it',r=='ok' and await until(A,"__toasts.some(function(t){return /Ben/.test(t[0]);})",15),[r,await A.evaluate('__toasts')]); await close(A,B)
async def t_daily(b):
    A,(B,)=await pair(b); await A.evaluate("Date.prototype.getHours=function(){return 12}; simpleSet(true); SS.simple.hour=10; SS.simple.since='2020-01-01'; SS.simple.okDay=''; SS.simple.missDay=''; saveStore(); simpleTick()"); ok=await until(B,"__toasts.some(function(t){return /Ann/.test(t[0]);})",15); t=await B.evaluate('__toasts'); ck('Simple mode, no "I am OK" today: the SHOMER is told',ok,t); note('daily, what the SHOMER reads',t); await B.screenshot(path=f'{OUT}/{L}-daily-received.png')
    await A.wait_for_timeout(1500); n=len(t); await A.evaluate("simpleTick()"); await A.wait_for_timeout(3000); ck('Simple mode: told once a day',len([x for x in await B.evaluate('__toasts') if 'Ann' in x[0]])==1,await B.evaluate('__toasts')); await A.evaluate("simpleOkTap()"); ck('Simple mode: a late "I am OK" reaches the SHOMER',await until(B,"__toasts.filter(function(t){return /Ann/.test(t[0]);}).length>1",15),await B.evaluate('__toasts')); ck('Simple mode daily: no page errors',not A.errs and not B.errs,[A.errs[:2],B.errs[:2]]); await close(A,B)
def ping(to='Ben',frm='Ann'): return db('ping/%s/%s'%(uid(to),uid(frm))) or {}
async def ended(A,t=40):
    for _ in range(t*2):
        r=rec('Ann') or {}
        if ping().get('level')=='stop' and not bus('Ann') and r.get('resolved') is not False: return True
        await A.wait_for_timeout(500)
    return False
async def alarmed(A,t=20,not_id=None,lv='alarm'):
    for _ in range(t*2):
        v=ping()
        if v.get('level')==lv and v.get('id')!=not_id: return v
        await A.wait_for_timeout(500)
    return {}
async def off(A,v): await A.context.set_offline(v)
async def idle(A): return await until(A,"sosPhase==='idle'",5)
async def t_two_offline(b):
    A,(B,)=await pair(b); await press(A); await active(A); await until(B,card('Ann'),20); a=await alarmed(A); await until(A,"!!(SS.sosLive&&SS.sosLive.id)",3); await wait_rec(A); await off(A,True); await stop(A); await idle(A); await A.wait_for_timeout(1200); await press(A); ck('two SOS with no signal: the second one starts',await active(A)); await A.wait_for_timeout(3500); await stop(A); await idle(A); await A.wait_for_timeout(800); await off(A,False)
    ck('two SOS stopped with no signal: everything ends once it is back',await ended(A),[ping(),bus('Ann'),rec('Ann')]); v=ping(); ck('two SOS stopped with no signal: the phone that rang gets the stop of the alarm it heard',bool(a) and v.get('id')==a.get('id'),[a,v]); ck('two SOS stopped with no signal: the SHOMER sees it end',await until(B,'!'+card('Ann'),20)); await A.reload(wait_until='domcontentloaded'); await A.wait_for_timeout(6000); ck('two SOS stopped with no signal: nothing comes back at the next start',await A.evaluate('sosPhase')=='idle'); ck('two SOS: no page errors',not A.errs,A.errs[:3]); await close(A,B)
async def t_practice_pending(b):
    A,(B,)=await pair(b); await press(A); await active(A); await until(B,card('Ann'),20); await alarmed(A); await off(A,True); await stop(A); await idle(A); await A.wait_for_timeout(900); await A.evaluate("window._sosPractice=true; beginSOS('manual')"); p=await active(A,20); await A.wait_for_timeout(700); await off(A,False); ok=await ended(A,30); ck('a practice right after a stop with no signal: the stop still arrives',p and ok,[p,ping(),bus('Ann'),rec('Ann')]); ck('the practice itself sent nothing',not bus('Ann') and ping().get('level')!='alarm'); await close(A,B)
CI2="SS.checkin={enabled:true,SHOMERs:['mBen'],freqMin:30,windowSec:3,due:0,awaiting:false}; checkinPrompt()"
MISS="document.getElementById('checkin-miss').classList.contains('on')"
async def t_ci_sos(b):
    A,(B,)=await pair(b); await B.evaluate(WATCH); await off(A,True); await A.evaluate(CI2); await until(A,MISS,10); await A.evaluate('guardianActivateForUser()'); await active(A); await A.wait_for_timeout(2500); await off(A,False); v=await alarmed(A,30); await A.wait_for_timeout(14000); w=ping(); ck('missed check-in, then SOS, with no signal: the SHOMER gets the SOS alarm, not the check-in',v and w.get('level')=='alarm' and w.get('id')==v.get('id'),[v,w]); await stop(A); ck('and its Stop ends it',await ended(A,30),[ping(),bus('Ann')]); await close(A,B)
    A,(B,)=await pair(b); await close(B); await A.evaluate(CI2); await until(A,MISS,10); c=await alarmed(A,15,lv='alert'); await off(A,True); await A.evaluate('guardianActivateForUser()'); await active(A); await A.wait_for_timeout(1500); await stop(A); await idle(A); await off(A,False); ck('check-in alert arrived, SOS never did, all stopped: the alert that is ringing is stopped',c and await ended(A,40) and ping().get('id')==c.get('id'),[c,ping()]); await close(A)
    A,(B,)=await pair(b); await press(A); await active(A); v=await alarmed(A); await A.evaluate(CI2); await A.wait_for_timeout(7000); w=ping(); ck('a check-in time during an SOS does not replace the SOS alarm',w.get('id')==v.get('id') and w.get('level')=='alarm' and not await A.evaluate(MISS),[v,w]); await stop(A); await ended(A,20); await close(A,B)
async def t_ci_late(b):
    A,(B,)=await pair(b); await B.evaluate(WATCH); await A.evaluate(CI2); await until(A,MISS,10); await until(B,"!!document.getElementById('ga-ov')",15); await A.wait_for_timeout(800); await off(A,True); await A.evaluate(CATCH); await tap(A,'#ci-miss-ok'); await A.wait_for_timeout(5500); t=[x[0] for x in await A.evaluate('__toasts')]; ck('"I am OK" with no signal: does not say the alert was stopped',t and not any(re.search('was stopped|נעצרה|توقّف التنبيه',x) for x in t),t); await A.wait_for_timeout(500); await off(A,False); ck('"I am OK" with no signal: the alert ends for the SHOMER once it is back',await until(B,"!document.getElementById('ga-ov')",35) and ping().get('level')=='stop',ping()); await close(A,B)
async def t_ci_restart(b):
    A,(B,)=await pair(b); await B.evaluate(WATCH); await off(A,True); await A.evaluate(CI2); await until(A,MISS,10); await A.wait_for_timeout(1000); await off(A,False); await A.reload(wait_until='domcontentloaded'); ck('missed check-in, app closed and opened again: the SHOMER is told',await until(B,"!!document.getElementById('ga-ov')",35),ping()); ck('and "I am OK" is still on the screen',await until(A,MISS,12)); r=await tap(A,'#ci-miss-ok'); ck('and it ends the alert',r=='ok' and await until(B,"!document.getElementById('ga-ov')",20),r); await close(A,B)
async def t_hang(b):
    A,(B,)=await pair(b); A.hang='/(invites|ping|sos|dashfeed|dashown)/'; await press(A); await active(A); await A.wait_for_timeout(7000); s_=await A.evaluate("document.getElementById('ss-t').textContent"); ck('connected but nothing gets through: the screen says it was not sent yet',re.search('not sent|עוד לא נשלח|لم يُرسَل',s_),s_); await A.wait_for_timeout(1500); A.hang=None; ck('connected but nothing gets through, then it does: the SOS arrives',await until(B,card('Ann'),45)); ck('and the locked-phone alarm too',bool(await alarmed(A,30)),ping()); A.hang='/(invites|ping|sos|dashfeed|dashown)/'; await stop(A); await idle(A); await A.wait_for_timeout(2500); A.hang=None; ck('Stop on a network that hangs still arrives',await ended(A,45),[ping(),bus('Ann'),rec('Ann')]); await close(A,B)
async def t_slow_stop(b):
    A,(B,)=await pair(b); await press(A); await active(A); await until(B,card('Ann'),20); a=await alarmed(A); await off(A,True); await stop(A); await idle(A); await A.wait_for_timeout(1000); await off(A,False); await A.wait_for_timeout(60); await press(A); await active(A); v=await alarmed(A,40,not_id=a.get('id')); await A.wait_for_timeout(20000)
    for _ in range(100):   # the database takes one new SOS record per minute from a person; the app asks again until it is in
        if (rec('Ann') or {}).get('resolved') is False: break
        await A.wait_for_timeout(700)
    w=ping(); ck('an old stop on its way while a new SOS starts: the new SOS stays on everywhere',v and w.get('id')==v.get('id') and w.get('level')=='alarm' and bus('Ann') and (rec('Ann') or {}).get('resolved') is False,[a,v,w,bus('Ann'),rec('Ann')]); await stop(A); ck('and its own stop ends it all',await ended(A,30),[ping(),bus('Ann'),rec('Ann')]); await close(A,B)
async def t_silent_restart(b):
    A,(B,)=await pair(b); await close(B); await off(A,True); await A.evaluate("silentSOS('duress')"); ck('silent SOS with no signal starts',await active(A)); await A.wait_for_timeout(1500); await off(A,False); await A.reload(wait_until='domcontentloaded'); v=await alarmed(A,40); ck('silent SOS, app closed and opened again: it goes out, locked phones too',bool(v) and bool(bus('Ann')),[v,bus('Ann')]); ck('and nothing shows on the phone',not await A.evaluate("document.getElementById('sos-strip').classList.contains('on')||!!document.getElementById('sos-restore-bar')")); await close(A)
async def t_wiped_slot(b):
    A,(B,)=await pair(b); await close(B); await press(A); await active(A); v=await alarmed(A); await A.evaluate("gaWrite('%s',{name:'Ann',ts:Date.now(),level:'ok',id:'x1',re:'q1'})"%uid('Ben')); await A.wait_for_timeout(9000); w=ping(); ck('an answer sent during an SOS does not wipe the alarm of a locked phone',w.get('id')==v.get('id') and w.get('level')=='alarm',[v,w]); await stop(A); ck('and Stop ends it',await ended(A,20)); await close(A)
async def t_five_cards(b):
    N=['Ben','Cat','Dan','Eve','Fay']; db('','DELETE'); A=await phone(b,L,me='Ann',state=st(L,**linked('Ann',N)),size=(360,640)); await ready(A)
    for i,n in enumerate(N): await A.evaluate("showIncomingSOS('%s','%s',{lat:31.9%d,lng:35.01,ts:Date.now()})"%(uid(n),n,i+1))
    await A.wait_for_timeout(900); bad=[]
    for n in N:
        for x in ('.call','.go'):
            r=await tap(A,'#in-sos-%s %s'%(uid(n),x)) if x=='.go' else await A.evaluate("""(q)=>{var e=document.querySelector(q);e.scrollIntoView({block:'center'});var r=e.getBoundingClientRect(),t=document.elementFromPoint(r.left+r.width/2,r.top+r.height/2);return t&&(t===e||e.contains(t))?'ok':'covered'}""",'#in-sos-%s %s'%(uid(n),x))
            if r!='ok': bad.append([n,x,r])
    await A.wait_for_timeout(500); ck('five SOS at once on a small phone: every one can be answered',not bad,bad); o=await A.evaluate("(function(){var L=Array.from(document.querySelectorAll('.in-sos')).map(function(e){return e.getBoundingClientRect()});for(var i=1;i<L.length;i++)if(L[i].top<L[i-1].bottom-1)return 'overlap '+i;return 'ok'})()"); ck('five SOS at once: no card lies on another, also after answering',o=='ok',o); await A.screenshot(path=f'{OUT}/{L}-five-sos.png'); await A.evaluate("document.querySelectorAll('.in-sos').forEach(function(e,i){if(i)e.remove()})"); await A.wait_for_timeout(400); ck('back to one: the normal card',await A.evaluate("document.querySelectorAll('.in-sos').length===1&&!document.getElementById('in-sos-stack')&&!document.querySelector('.in-sos').classList.contains('many')")); await close(A)
def rows(): return {k:v for k,v in (db('dashfeed') or {}).items() if k.startswith('sf_')}
async def t_council_row(b):
    A,(B,)=await pair(b); A.block='/dashfeed/sf_'; await press(A); await active(A); await A.wait_for_timeout(6000); r0=rows(); A.block=None; ok=False
    for _ in range(50):
        r=rows()
        if any(v.get('status')=='active' for v in r.values()): ok=True; break
        await A.wait_for_timeout(500)
    ck('the council row is lost at first: it is sent again while the SOS is on',ok and not r0,[r0,rows()]); await off(A,True); await A.wait_for_timeout(1500); await off(A,False); await A.wait_for_timeout(4000); ck('one council row per SOS',len(rows())==1,rows()); await A.reload(wait_until='domcontentloaded'); await until(A,"sosPhase==='active'",15); await A.wait_for_timeout(5000); ck('one council row, also after the app was opened again',len(rows())==1,rows())
    A.block='/dashfeed/sf_'; r=await tap(A,'#sosr-cancel'); await idle(A); await A.wait_for_timeout(1500); A.block=None; ok=False
    for _ in range(50):
        if all(v.get('status')=='resolved' for v in rows().values()): ok=True; break
        await A.wait_for_timeout(500)
    ck('Stop is lost at first for the council: it is closed a moment later',r=='ok' and ok,[r,rows()]); await close(A,B)
async def t_end_question(b):
    A,(B,)=await pair(b); await press(A); await active(A); await until(B,card('Ann'),20); await A.wait_for_timeout(1000); await A.evaluate("resolveSOS(true)"); await A.wait_for_timeout(1200); q=await A.evaluate("document.getElementById('sos-resolve').classList.contains('on')"); await A.evaluate("beginSOS('shake')"); await active(A); await A.wait_for_timeout(3000); h=await A.evaluate("document.getElementById('sos-resolve').classList.contains('on')"); await A.evaluate("resolveAs('accidental')"); await A.wait_for_timeout(3000); ck('"How did it end?" about the last SOS never closes a new one',q and not h and await A.evaluate('sosPhase')=='active' and bus('Ann'),[q,h,await A.evaluate('sosPhase'),bus('Ann')]); await stop(A); await close(A,B)
async def t_old_record(b):
    A,(B,)=await pair(b); old=int(time.time()*1000)-7*3600000; db('sos/'+uid('Ann'),'PUT',{'uid':uid('Ann'),'id':'sOLD','lat':31.9,'lng':35.0,'ts':old,'resolved':False,'type':'unknown','typeState':'self'}); await off(A,True); await press(A); await active(A); await A.wait_for_timeout(1200); await off(A,False); await A.reload(wait_until='domcontentloaded'); ok=await until(A,"sosPhase==='active'",20); v=await alarmed(A,40); await A.wait_for_timeout(8000); ck('an SOS from 7 hours ago on the server does not close a new one after a restart',ok and v and bool(bus('Ann')) and await A.evaluate("sosPhase==='active'") and await until(B,card('Ann'),15),[ok,v,bus('Ann'),await A.evaluate('sosPhase'),rec('Ann')]); await A.evaluate("sosImOk()"); ck('and Stop ends it',await ended(A,30),[ping(),bus('Ann'),rec('Ann')]); await close(A,B)
async def t_practice_waiting(b):
    A,(B,)=await pair(b); A.block='signUp|/v1/token|:9000/'; await press(A); await active(A); await A.wait_for_timeout(1500); await A.reload(wait_until='domcontentloaded'); await until(A,"typeof beginSOS==='function'&&typeof SS!=='undefined'&&!!SS",15); await A.wait_for_timeout(1500); ph=await A.evaluate('sosPhase')
    if ph=='idle': await A.evaluate("window._sosPractice=true; beginSOS('manual')"); await active(A,20); await A.wait_for_timeout(500); await A.evaluate("resolveSOS(true)"); await idle(A)
    A.block=None; ok=await until(A,"sosPhase==='active'&&!window._sosPractice",70); ck('a practice while a real SOS waits for a connection: the real one comes back and goes out',ok and bool(await alarmed(A,40)) and bool(bus('Ann')) and await until(B,card('Ann'),20),[ph,ok,ping(),bus('Ann')]); await A.evaluate("sosImOk()"); ck('and Stop ends the real one',await ended(A,30),[ping(),bus('Ann')]); await close(A,B)
TESTS=[(k[2:],v) for k,v in list(globals().items()) if k.startswith('t_')]
async def m():
    start_server()
    async with async_playwright() as pw:
        b=await pw.chromium.launch(args=['--no-sandbox','--disable-gpu','--autoplay-policy=no-user-gesture-required'])
        for n,f in TESTS:
            if PART and (([x for x,_ in TESTS].index(n)>=[x for x,_ in TESTS].index('flap'))+1)!=PART: continue
            if ONLY and n not in ONLY: continue   # names on the command line run only those
            t0=time.time()
            try: await asyncio.wait_for(f(b),240)
            except Exception as e: ck(n+': the test itself ran to the end',False,(str(e) or type(e).__name__)[:300]); traceback.print_exc(limit=2)
            for c in list(b.contexts): await c.close()
            print(f'-- {n} {time.time()-t0:.0f}s',flush=True)
        await b.close()
    done('SOS '+L)
asyncio.run(m())
