"""How old is the place? The sender's phone is locked: the SOS is re-sent and stays alive, but no new place comes in (the Google Play app has no location in the
background). The SHOMER must see the time the place was MEASURED, never the time of the re-send. The clock of the simulated phones is moved ahead and the app's
own 4-minute re-send does the rest; nothing inside the app is touched.   Usage: python3 tools/ft/placetime.py he|en|ar   (c) 2027 3Shamrocks Studio (Dave Markovich). All rights reserved."""
import asyncio, sys, time, traceback
from ft_lib import *
L=sys.argv[1]; ONLY=sys.argv[2:]
card=lambda w:"!!document.getElementById('in-sos-%s')"%uid(w)
LINE="(function(){var c=document.getElementById('in-sos-%s'),e=c&&c.querySelector('.in-sos-pt'); if(!e||!e.offsetHeight) return null; var r=e.getBoundingClientRect(),t=document.elementFromPoint(r.left+r.width/2,r.top+r.height/2); return {t:e.textContent,stale:e.classList.contains('stale'),seen:!!t&&(t===e||e.contains(t)),cut:e.scrollWidth>e.clientWidth+1};})()"
KNOWN={'he':'מיקום אחרון ידוע','en':'Last-known location','ar':'آخر موقع معروف'}[L]; NOW={'he':'לפני רגע','en':'just now','ar':'الآن'}[L]
def ago(t):
    """minutes in the line"""
    if not t: return None
    t=t['t']
    if KNOWN not in t: return None
    if NOW in t: return 0
    m=re.search(r'(\d+)',t); return int(m.group(1)) if m else 1 if 'دقيقة' in t else 2 if 'دقيقتين' in t else None
async def shift(s,*ps):
    for p in ps: await p.evaluate("(s)=>{ if(!window.__now0) window.__now0=Date.now.bind(Date); window.__add=s*1000; Date.now=function(){ return window.__now0()+window.__add; }; }",s)
def rec(w): return db('sos/'+uid(w)) or {}
def bus(w): return [v for k,v in (db('invites') or {}).items() if k.startswith('sos_'+uid(w)[:20])]
async def pair(b,a='Ann',o=('Ben',),salts=True,url=None,ourl=None,size=(390,844),**k):
    db('','DELETE'); s=st(L,**linked(a,list(o),salts)); s['sos']={'countdown':5}; A=await phone(b,L,me=a,state=s,url=url,**k); B=[]
    for n in o: B.append(await phone(b,L,me=n,state=st(L,**linked(n,[a],salts)),geo=('ok',31.905,35.012,0),url=ourl,size=size))
    for p in [A]+B: await ready(p)
    return A,B
async def start(A,*B):
    r=await tap(A,'#sos-btn'); on=await until(A,"sosPhase==='active'",15); got=[await until(x,card(A.me),25) for x in B]
    for x in B:
        for _ in range(2): await tap(x,'#sos-tko .tk-b'); await x.wait_for_timeout(700)
    return r=='ok' and on and all(got)
async def close(*ps):
    for p in ps: await p.context.close()

async def t_locked(b):
    A,(B,C)=await pair(b,o=('Ben','Cat')); ck('locked: the SOS reaches both SHOMERs',await start(A,B,C)); me=LINE%uid('Ann')
    l=await B.evaluate(me); ck('a fresh place: the card says it is from now, and nothing is marked',ago(l)==0 and l['seen'] and not l['stale'] and not l['cut'],l); await B.screenshot(path=f'{OUT}/{L}-place-fresh.png')
    await A.evaluate("window.__al=0"); await B.evaluate("window.__al=0; (function(){var o=playAlarm; playAlarm=window.playAlarm=function(){ __al++; return o.apply(this,arguments); }})()")
    was=rec('Ann'); await A.evaluate("__geo.mode='never'"); await shift(540,A,B,C)   # locked for 9 minutes: no new place, the app goes on
    again=False
    for _ in range(40):
        again=rec('Ann').get('ts',0)-was.get('ts',0)>500000
        if again: break
        await A.wait_for_timeout(1000)
    now=rec('Ann'); ck('locked: the SOS is still re-sent with a new time, so it stays alive',again and now.get('resolved') is False,[was.get('ts'),now.get('ts')]); ck('locked: and with the same old place',again and (now.get('lat'),now.get('lng'))==(was.get('lat'),was.get('lng')))
    await B.wait_for_timeout(1500); l=await B.evaluate(me); m=ago(l); ck('locked: the card says the place is 9 minutes old, clearly marked',m is not None and 8<=m<=10 and l['stale'] and l['seen'] and not l['cut'],l); await B.screenshot(path=f'{OUT}/{L}-place-locked.png')
    l=await C.evaluate(me); m=ago(l); ck('locked: the second SHOMER sees the same',m is not None and 8<=m<=10 and l['stale'],l)
    ck('locked: it is still a live SOS on the card, not an "older SOS"',await B.evaluate("!document.getElementById('in-sos-%s').classList.contains('old')"%uid('Ann'))); ck('locked: the re-send does not sound the alarm again',await B.evaluate('__al')==0)
    await shift(1020,A,B,C); await B.wait_for_timeout(11500); l=await B.evaluate(me); m=ago(l); ck('locked: the age goes on counting by itself on the open card',m is not None and 16<=m<=18 and l['stale'],l)
    r=await tap(B,'#in-sos-%s .go'%uid('Ann')); await B.wait_for_timeout(900); l=await B.evaluate(me); ck('locked: after "I am coming" the small card still says how old the place is',r=='ok' and ago(l) is not None and l['seen'],[r,l]); await B.screenshot(path=f'{OUT}/{L}-place-locked-coming.png')
    await C.evaluate("(function(){var k=Object.keys(fbLiveSos)[0]; document.querySelectorAll('.in-sos').forEach(function(e){e.style.visibility='hidden'}); openLiveSosDetail(k);})()"); await C.wait_for_timeout(600); t=await C.evaluate("(document.querySelector('.ev-pt')||{}).textContent||''"); ck('locked: the details behind the map pin say it too',re.search(r'1[678]',t),t); await C.screenshot(path=f'{OUT}/{L}-place-details.png')
    await A.evaluate("__geo.mode='ok'"); ok=await until(B,"(function(){var x=%s; return !!x&&!x.stale})()"%me,20); l=await B.evaluate(me); ck('unlocked on the same spot: within 20 seconds the line says now again, nobody waits for the next re-send',ok and ago(l)==0,l)
    await A.evaluate("__geo.lat=31.9036"); ok=await until(B,"(SOSBUS.lastV['%s']||{}).lat===31.9036"%uid('Ann'),40); await B.wait_for_timeout(800); l=await B.evaluate(me); ck('and moved: the new place arrives and the line says now again',ok and ago(l)==0 and not l['stale'],[ok,l])
    ck('locked: no page errors',not A.errs+B.errs+C.errs,A.errs+B.errs+C.errs); await close(A,B,C)
async def t_still(b):
    """standing still with the app open: the phone gives no new place by itself. The app asks just before the re-send, so "still here" is not shown as old"""
    A,(B,)=await pair(b); ck('standing still: the SOS arrives',await start(A,B)); await A.evaluate("__geo.delay=1"); was=rec('Ann').get('ts',0); await shift(212,A,B); await A.wait_for_timeout(16500); await shift(245,A,B)
    for _ in range(25):
        if rec('Ann').get('ts',0)-was>230000: break
        await A.wait_for_timeout(1000)
    r=rec('Ann'); await B.wait_for_timeout(1500); l=await B.evaluate(LINE%uid('Ann')); ck('standing still: the re-sent place was measured again, less than a minute and a half before',r.get('ts',0)-was>230000 and 0<=r.get('la',-1)<=90 and ago(l) in (0,1,2) and not l['stale'],[r.get('la'),l]); await close(A,B)
async def t_record_only(b):
    """a SHOMER who doesn't have the fast path yet gets everything from the SOS record: the same age, and the newest place instead of the first"""
    A,(B,)=await pair(b,salts=False); await A.evaluate("busWrite=window.busWrite=async function(){ return true; }"); ck('record only: the SOS arrives',await start(A,B)); await A.evaluate("__geo.lat=31.9050"); await A.wait_for_timeout(19000); await A.evaluate("__geo.lat=31.9058"); await A.wait_for_timeout(4000); await shift(250,A,B)   # still walking: a new place just before the 4 minutes are over
   
    ok=await until(B,"(SOSBUS.lastV['%s']||{}).lat===31.9058"%uid('Ann'),30); ck('record only: the card follows to the newest place',ok,await B.evaluate("JSON.stringify(SOSBUS.lastV['%s'])"%uid('Ann'))); await A.evaluate("__geo.mode='never'"); await shift(700,A,B); await B.wait_for_timeout(19000); l=await B.evaluate(LINE%uid('Ann')); m=ago(l); ck('record only: an old place is marked with its age',m is not None and 6<=m<=8 and l['stale'],l); await close(A,B)
async def t_no_place(b):
    A,(B,)=await pair(b,geo=('never',31.9,35.01,0)); ck('no location at all: the SOS still arrives',await start(A,B)); l=await B.evaluate(LINE%uid('Ann')); ck('no location at all: no time is made up',l is None,l); await A.evaluate("__geo.mode='ok'; try{ if(geoWatchId!==null) navigator.geolocation.clearWatch(geoWatchId); geoWatchId=null; startGeoWatch(); }catch(e){}")
    ok=await until(B,"(function(){var x=%s; return !!x})()"%(LINE%uid('Ann')),40); l=await B.evaluate(LINE%uid('Ann')); ck('no location at all: once it is found, the line says now',ok and ago(l)==0,l); await close(A,B)
async def t_versions(b):
    """two phones that are not updated together, both ways"""
    A,(B,)=await pair(b,url=U+'shomer-old.html'); ck('the sender has the version of today: the SOS arrives, and no age is made up',await start(A,B) and await B.evaluate(LINE%uid('Ann')) is None); await close(A,B)
    A,(B,)=await pair(b,ourl=U+'shomer-old.html'); ck('the SHOMER has the version of today: the SOS arrives',await start(A,B)); await A.evaluate("__geo.lat=31.9042"); ok=await until(B,"(SOSBUS.lastV['%s']||{}).lat===31.9042"%uid('Ann'),40); ck('the SHOMER has the version of today: the place still follows',ok); r=await A.evaluate("(function(){var s=document.getElementById('sos-strobe');return (s&&s.offsetHeight)?'.strobe-stop':'#ss-cancel';})()"); await tap(A,r); ck('the SHOMER has the version of today: Stop ends it',await until(B,'!'+card('Ann'),20)); await close(A,B)
async def t_sizes(b):
    """small phones, and two SOS at once: the line is in view and no button is pushed away"""
    for w,h in ((320,568),(360,640),(740,360)):
        A,(B,)=await pair(b,size=(w,h)); ok=await start(A,B); await shift(660,B); await B.wait_for_timeout(10500); l=await B.evaluate(LINE%uid('Ann')); r=[await B.evaluate("(s)=>{var e=document.querySelector(s),r=e.getBoundingClientRect(),t=document.elementFromPoint(r.left+r.width/2,r.top+r.height/2); return !!t&&(t===e||e.contains(t))&&r.bottom<=innerHeight}",'#in-sos-%s %s'%(uid('Ann'),s)) for s in ('.go','.map','.call')]
        ck(f'{w}x{h}: the age is in view, and the three buttons are free',ok and l and l['seen'] and l['stale'] and not l['cut'] and all(r),[l,r])
        d=await B.evaluate("(s)=>{var e=document.querySelector(s),r=e.getBoundingClientRect(); return e.textContent&&r.height>0&&r.bottom<=innerHeight}",'#in-sos-%s .in-sos-dist'%uid('Ann')); ck(f'{w}x{h}: the way to them is still in view under the buttons',d); await B.screenshot(path=f'{OUT}/{L}-place-{w}.png'); await close(A,B)
    B=None; db('','DELETE'); s=st(L,**linked('Ben',['Ann','Dan'])); B=await phone(b,L,me='Ben',state=s,size=(360,740)); await ready(B)
    await B.evaluate("([a,d])=>{ onPartnerSOS(a,{active:true,name:'Ann',lat:31.9,lng:35.01,ts:Date.now(),la:5},'bus'); onPartnerSOS(d,{active:true,name:'Dan',lat:31.91,lng:35.02,ts:Date.now(),la:720},'bus'); }",[uid('Ann'),uid('Dan')]); await B.wait_for_timeout(900)
    for _ in range(3): await tap(B,'#sos-tko .tk-b'); await B.wait_for_timeout(500)
    a,d=[await B.evaluate(LINE%uid(x)) for x in ('Ann','Dan')]; ck('two SOS at once: each card has its own age',ago(a)==0 and not a['stale'] and ago(d)==12 and d['stale'] and a['seen'] and d['seen'],[a,d]); await B.screenshot(path=f'{OUT}/{L}-place-two.png'); await close(B)
async def t_words(b):
    """no text promises a place that goes on updating with the phone locked, except for the app from our website, which can"""
    p=await phone(b,L,me='Ann',state=st(L)); await ready(p); q=await p.evaluate("(async()=>{ var s=await (await fetch('council-share.js')).text(); return s; })()"); ck('the question about the exact place: no promise of every few seconds',not re.search('every few seconds|כל כמה שניות|كل بضع ثوان',q)); ck('and it says that a locked phone can stop it (Hebrew, English)','When the phone locks, updates can stop.' in q and 'כשהטלפון ננעל, העדכון יכול להיפסק.' in q)
    t=open(ROOT+'/privacy.html',encoding='utf8').read(); P=[x for x in re.findall(r'<p>.*?</p>',t) if 'SOS' in x and re.search('with the screen off|כשהמסך כבוי|والشاشة مطفأة',x)]   # the other place with these words is the anonymous 10 km point, and that one is true for both apps
    ck('the privacy page: this is said only about the app from our website',len(P)==3 and all(re.search('from our website|מהאתר שלנו|من موقعنا',x) for x in P),len(P)); ck('the privacy page says what the Google Play app does (Hebrew, English)','In the Google Play app, updates can stop when the phone locks.' in t and 'באפליקציה מ-Google Play העדכון יכול להיפסק כשהטלפון ננעל.' in t); await close(p)
async def go():
    start_server()
    async with async_playwright() as pw:
        b=await pw.chromium.launch(args=['--no-sandbox','--disable-gpu','--autoplay-policy=no-user-gesture-required'])
        for n,f in [(n,f) for n,f in list(globals().items()) if n.startswith('t_') and (not ONLY or n[2:] in ONLY)]:
            try: await f(b)
            except Exception: ck(n+' ran to its end',False,traceback.format_exc()[-500:])
        await b.close()
asyncio.run(go()); done('THE AGE OF THE PLACE')
