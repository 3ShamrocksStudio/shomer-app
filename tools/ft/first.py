"""First use, the way a new person does it: sign-up with wrong and missing details, a wrong code, location and notifications refused, the age question,
an SOS with no SHOMERs yet, reports, first aid and the fake call with no connection, a new version while the app is open, the session ending.
Usage: python3 tools/ft/first.py he|en|ar android|iphone   (c) 2026 3Shamrocks Studio (Dave Markovich)."""
import asyncio, sys, time, traceback
from ft_lib import *
L,DEV=sys.argv[1],(sys.argv+['android'])[2]; ONLY=sys.argv[3:]; UA=ANDROID if DEV=='android' else IPHONE; SIZE=(360,740) if DEV=='android' else (390,844)
HEB='/[\\u0590-\\u05FF]/'
async def new(b,**k):
    db('','DELETE'); p=await phone(b,L,ua=UA,size=SIZE,**k); await until(p,"typeof obStep0==='function'&&typeof FB!=='undefined'",15); await p.evaluate("setLang('%s')"%L); await p.evaluate(CATCH); await p.wait_for_timeout(1200); return p
async def shot(p,n): await p.screenshot(path=f'{OUT}/first-{L}-{DEV}-{n}.png')
async def said(p): return await p.evaluate("__toasts.map(function(x){return x[0];}).slice(-3)")
def mine(t): return not (L!='he' and any('\u0590'<=c<='\u05ff' for c in t)) and not (L=='ar' and re.search('[A-Za-z]{4,}',re.sub('SH.?MER|SOS|WhatsApp|SMS','',t)))
async def signup(p,num='500000011'):
    await p.fill('#ob-name','Dana'); await p.fill('#ob-phone',num); return await tap(p,'#ob-submit-btn')
async def t_numbers(b):
    p=await new(b); ck('a new person sees the sign-up',await p.evaluate(seen('ob-submit-btn'))); await shot(p,'start')
    for n,num in (('empty',''),('letters','abcdef'),('too short','05012')):
        k=len(await p.evaluate('__toasts')); await p.fill('#ob-name','Dana'); await p.fill('#ob-phone',num); r=await tap(p,'#ob-submit-btn'); await p.wait_for_timeout(700); t=(await p.evaluate('__toasts'))[k:]; ck(f'phone number {n}: stays, and says why',r=='ok' and t and not await p.evaluate("!!document.getElementById('ob-code-inp')"),[r,t]); 
        for x in t: ck(f'phone number {n}: the message is in the right language',mine(x[0]),x[0])
    ck('sign-up: no page errors',not p.errs,p.errs); await p.context.close()
async def t_code(b):
    p=await new(b); r=await signup(p); ck('a good number leads to the code screen',r=='ok' and await until(p,"!!document.getElementById('ob-code-inp')",12),[r,await said(p)]); await p.wait_for_timeout(1500); await shot(p,'code')
    st_=await p.evaluate("document.getElementById('ob-sms-panel').innerText"); ck('code screen: one language only',mine(st_),st_[:300])
    E="(document.getElementById('ob-verify-err')||{textContent:''}).textContent"
    for n,c in (('empty',''),('short','123'),('wrong','000000')):
        await p.fill('#ob-code-inp',c); r=await tap(p,'#ob-verify-twilio-btn'); await p.wait_for_timeout(1500); e=await p.evaluate(E); k=await said(p); ck(f'{n} code: does not go on, and says why',r=='ok' and (e or k) and await p.evaluate(seen('ob-code-inp')),[r,e,k]); ck(f'{n} code: message in the right language',mine(e),e)
    await shot(p,'code-wrong'); p.block='verifyOTP|sendOTP'; await p.fill('#ob-code-inp','123456'); await tap(p,'#ob-verify-twilio-btn'); await p.wait_for_timeout(3000); e=await p.evaluate(E); ck('code with no connection: says so, in the right language, and can be tried again',e and mine(e) and await p.evaluate("!document.getElementById('ob-verify-twilio-btn').disabled"),e); p.block=None
    await p.fill('#ob-code-inp','123456'); await tap(p,'#ob-verify-twilio-btn'); ck('the right code goes on to the next step',await until(p,seen('step1'),12),[await p.evaluate(E),await said(p)]); await p.wait_for_timeout(500); await shot(p,'terms')
    r=await tap(p,'#geo-skip-btn'); await p.wait_for_timeout(700); ck('terms not ticked: does not go on, and says why',await p.evaluate(seen('step1')) and await said(p),[r,await said(p)]); await p.evaluate("__geo.mode='deny'"); await p.check('#ob-agree-chk',force=True)
    g=await p.evaluate("(function(){var e=document.querySelector('#step1 .cta-gold,#geo-btn'); return e?('#'+(e.id||'')):'';})()"); r=await tap(p,'#step1 [onclick="obFinish()"]'); await p.wait_for_timeout(4500); ck('location refused at sign-up: still goes on',not await p.evaluate(seen('step1')),[g,r,await said(p)]); await shot(p,'after-refused'); ck('sign-up to the end: no page errors',not p.errs,p.errs)
    if await p.evaluate(seen('ob-inv-later')): r=await tap(p,'#ob-inv-later'); ck('"Later" on the invite step takes a tap',r=='ok',r)
    ck('then the age question comes',await until(p,"ageAskIsOpen()",12)); await p.wait_for_timeout(600); await shot(p,'age'); A=await p.evaluate("Array.from(document.querySelectorAll('#age-ask button,.age-ask button,[id^=age] button')).map(function(b){return b.innerText.trim();})"); note('age question, answers',A)
    await p.evaluate("(function(){var b=Array.from(document.querySelectorAll('button')).filter(function(b){return /18-39/.test(b.innerText)&&b.offsetHeight;})[0]; b&&b.click();})()"); await p.wait_for_timeout(1500); ck('after the age question the map is there, with SOS',await p.evaluate(seen('sos-btn'))); await shot(p,'home'); t=await p.evaluate("document.elementFromPoint(innerWidth/2,(function(){var r=document.getElementById('sos-btn').getBoundingClientRect();return r.top+r.height/2})()).closest('#sos-btn')?'ok':'covered'"); ck('the SOS button is not covered on the first screen',t=='ok',t)
    await p.reload(wait_until='domcontentloaded'); await p.wait_for_timeout(3500); ck('opened again: no second sign-up',not await p.evaluate(seen('ob-submit-btn'))); await p.context.close()
async def t_alone(b):
    p=await phone(b,L,me='Sol',ua=UA,size=SIZE,state=st(L,user={'name':'Sol','phone':'','ageBand':'18_39'}),geo=('deny',0,0,0)); await ready(p); await p.evaluate(CATCH); r=await tap(p,'#sos-btn'); ck('no SHOMERs, no location: SOS still starts',r=='ok' and await until(p,"sosPhase==='active'",20),r); await p.wait_for_timeout(2500); t=await p.evaluate("document.getElementById('ss-t').textContent+' | '+document.getElementById('ss-s').textContent+' | '+__toasts.map(function(x){return x[0];}).join(' | ')"); ck('no SHOMERs: says that nobody was alerted and to call the police',re.search('100',t) and not re.search('Alert sent to|נשלחה התרעה ל[1-9]|אתה לא לבד',t),t); ck('no SHOMERs, no location: does not claim a location was shared',not re.search('location shared|מיקומך שותף|تمت مشاركة موقعك',t),t); ck('no SHOMERs: right language',mine(t),t); await shot(p,'alone'); await p.context.close()
async def t_offline(b):
    p=await phone(b,L,me='Off',ua=UA,size=SIZE,state=st(L,**linked('Off',['Ben']))); await ready(p); await p.evaluate(CATCH); await p.context.set_offline(True); await p.wait_for_timeout(600)
    for n,js,sel in (('first aid','openGuide()','guide-topics'),('CPR steps',"openGuide();openGuideTopic('cpr')",'guide-detail'),('emergency numbers',"op('sh-em')",'sh-em')):
        await p.evaluate(js); await p.wait_for_timeout(800); ck(f'no connection: {n} opens',await p.evaluate(seen(sel))); await p.evaluate("closeAll()"); await p.wait_for_timeout(400)
    await p.evaluate("openReport&&(phoneVerified=function(){return true})"); await p.evaluate("(function(){try{user.verified=true;SS.user.verified=true;}catch(e){} op('sh-rep');})()"); await p.wait_for_timeout(700); k=len(await p.evaluate('__toasts')); await p.evaluate("document.getElementById('rep-ta').value='test'"); r=await tap(p,'#rep-send-btn'); await p.wait_for_timeout(3000); t=[x[0] for x in (await p.evaluate('__toasts'))[k:]]; note('report with no connection, what it says',[r,t]); ck('report with no connection: does not say it was shared with everyone',not re.search('✓ (?!.*(טלפון|phone|saved|נשמר))',' '.join(t)),t); await shot(p,'report-offline'); await p.evaluate('closeAll()')
    await p.evaluate("SS.fakeCall={on:true,code:'abc',name:'Mum'}; fakeCallStart({ok:function(){},fail:function(){}})"); await p.wait_for_timeout(1200); ck('no connection: the fake call rings',await p.evaluate(seen('fc-ov'))); await shot(p,'fakecall'); ck('no connection: no page errors',not p.errs,p.errs); await p.context.close()
async def t_session(b):
    p=await phone(b,L,me='Ses',ua=UA,size=SIZE,state=st(L,**linked('Ses',['Ben']))); await ready(p); await p.evaluate(CATCH); await p.evaluate("(function(){ var u=FB.authUser; if(u){ window.__gt=0; var o=u.getIdToken.bind(u); u.getIdToken=function(f){ __gt++; return f?o(true):Promise.resolve('expired.token.x'); }; } })()"); B=await phone(b,L,me='Ben',state=st(L,**linked('Ben',['Ses']))); await ready(B)
    r=await tap(p,'#sos-btn'); await until(p,"sosPhase==='active'",20); ck('sign-in ran out while the app was open: the SOS still arrives',await until(B,"!!document.getElementById('in-sos-%s')"%uid('Ses'),30),[r,await said(p)]); await p.context.close(); await B.context.close()
async def t_update(b):
    p=await phone(b,L,me='Upd',ua=UA,size=SIZE,state=st(L,**linked('Upd',['Ben']))); await ready(p); await p.evaluate(CATCH); await tap(p,'#sos-btn'); await until(p,"sosPhase==='active'",20); await p.evaluate("updShowBanner('v999',false)"); await p.wait_for_timeout(4500); ck('a new version during an SOS: does not cover Stop, does not reload',await p.evaluate("sosPhase")=='active' and await p.evaluate("(function(){var e=document.querySelector('.strobe-stop'),r=e.getBoundingClientRect(),t=document.elementFromPoint(r.left+r.width/2,r.top+r.height/2);return t===e||e.contains(t)})()")); await shot(p,'update-in-sos'); await p.context.close()
    p=await phone(b,L,me='Upe',ua=UA,size=SIZE,state=st(L,**linked('Upe',['Ben']))); await ready(p); await p.evaluate("updShowBanner('v999',false)"); await p.wait_for_timeout(900); up=await p.evaluate("!!document.getElementById('upd-modal')"); await p.evaluate("beginSOS('shake')"); await p.wait_for_timeout(700)
    ck('an SOS that starts under an open update notice: the notice goes away',up and not await p.evaluate("!!document.getElementById('upd-modal')"),up); await p.context.close()
async def t_signin(b):
    p=await new(b); r=await tap(p,'#ob-returning'); await p.wait_for_timeout(700); ck('sign in for someone who already has an account: the screen opens',r=='ok' and await p.evaluate(seen('si-submit-btn')),r); await shot(p,'signin'); t=await p.evaluate("document.getElementById('step-signin').innerText"); ck('sign-in screen: one language only',mine(t),t[:200]); ck('sign-in screen: does not ask for a name',not await p.evaluate(seen('ob-name')))
    for n,num in (('empty',''),('too short','05012')):
        k=len(await p.evaluate('__toasts')); await p.fill('#si-phone',num); await tap(p,'#si-submit-btn'); await p.wait_for_timeout(700); t=(await p.evaluate('__toasts'))[k:]; ck(f'sign-in number {n}: stays, and says why',t and mine(t[0][0]) and not await p.evaluate("!!document.getElementById('ob-code-inp')"),t)
    await p.fill('#si-phone','+972 050 000 0011'); r=await tap(p,'#si-submit-btn'); ck('sign-in: a number written with +972 and 0 leads to the code',r=='ok' and await until(p,"!!document.getElementById('ob-code-inp')",12) and '972500000011' in await p.evaluate("document.getElementById('ob-sms-panel').innerText"),r); await p.wait_for_timeout(1800); await p.fill('#ob-code-inp','123456'); r=await tap(p,'#ob-verify-twilio-btn'); ck('sign-in: the code button takes a tap',r=='ok',r); ck('sign-in: the code lets them in',await until(p,"!document.getElementById('ob-code-inp')||!document.getElementById('ob-code-inp').offsetHeight",15)); await p.wait_for_timeout(1500); await shot(p,'signed-in'); ck('sign-in: no page errors',not p.errs,p.errs); await p.context.close()
TESTS=[(k[2:],v) for k,v in list(globals().items()) if k.startswith('t_')]
async def m():
    start_server()
    async with async_playwright() as pw:
        b=await (pw.webkit.launch() if DEV=='iphone' else pw.chromium.launch(args=['--no-sandbox','--disable-gpu','--autoplay-policy=no-user-gesture-required']))
        for n,f in TESTS:
            if ONLY and n not in ONLY: continue
            try: await asyncio.wait_for(f(b),200)
            except Exception as e: ck(n+': the test itself ran to the end',False,(str(e) or type(e).__name__)[:300]); traceback.print_exc(limit=1)
            for c in list(b.contexts): await c.close()
        await b.close()
    done(f'FIRST {L} {DEV}')
asyncio.run(m())
