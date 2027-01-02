"""v471 E2E: the last sign-up step, "Invite your SHOMERs". HE/EN/AR at phone size.
Every request beyond 127.0.0.1 is blocked and the write and open functions are recorders, so nothing can be sent.
Usage: python3 tools/e2e_onboarding.py en 8831 [outdir]   (c) 2026 3Shamrocks Studio (Dave Markovich). All rights reserved."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from e2e_practice_harness import *
LANG=sys.argv[1]; PORT=int(sys.argv[2]); OUT=sys.argv[3] if len(sys.argv)>3 else '/tmp'; R=[]
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def ck(n,ok,x=None): R.append(bool(ok)); print(('PASS ' if ok else 'FAIL ')+LANG+' '+n+('' if x is None else '  '+json.dumps(x,ensure_ascii=False)[:260]),flush=True)
TT={'he':('הזמינו את השומרים שלכם','שלחו הזמנה','אחר כך','לשומרים שלך','אין לך עדיין שומרים'),'en':('Invite your SHOMERs','Send invite','Later','your SHOMERs','You have no SHOMERs to alert yet'),'ar':('ادعوا حرّاسكم','أرسلوا دعوة','لاحقًا','حُرّاسك','ليس لديك حُرّاس')}[LANG]
STUB="""window.__w=[];window.__open=[]; fbRestWrite=function(m,p,v){__w.push(m+' '+p);return Promise.resolve();}; window.open=function(u){__open.push(u);return {};};
 navigator.share=function(o){__open.push('share');return Promise.resolve();}; activateSOS=function(){__w.push('SOS');}; startSosAlarm=function(){};
 FB.ready=true; FB.uid='testuid'; FB._authReady=true; fbWatchApproval=function(){};"""
async def fresh(pw,U,url=''):   # its own browser each time: --single-process Chromium ends with its first context
    b=await launch(pw)
    p=await page(b,U+url,LANG,{"onboarded":False,"lang":LANG,"security":{"phoneVerified":True},"user":{"name":"Tester","phone":"12025550143"}}); E=p.evaluate
    await p.wait_for_timeout(2500); await E(STUB); await E("setLang('%s'); user={name:'Tester',phone:'12025550143'}; goStep(1)"%LANG); await p.wait_for_timeout(400); p.b=b; return p,E
VIS="(function(i){var e=document.getElementById(i); if(!e) return false; var r=e.getBoundingClientRect(); return r.width>0&&r.height>0&&getComputedStyle(e).visibility!=='hidden';})"
async def m():
    serve(ROOT,PORT); U='http://127.0.0.1:%d/shomer.html'%PORT
    async with async_playwright() as pw:
        # 1. Later
        p,E=await fresh(pw,U); d=await E("document.getElementById('ob-d1').textContent"); ck('location step: the SOS goes to your own SHOMERs',TT[3] in d,d); await p.screenshot(path=f'{OUT}/{LANG}-ob1.png')
        await E("document.getElementById('geo-skip-btn').click()"); await p.wait_for_timeout(300); ck('the location step is in one language',(LANG=='he') or not await E("/[\\u0590-\\u05FF]/.test(document.getElementById('step1').textContent)")); ck('terms still come first',await E("!SS.onboarded&&obCurStep===1"))
        await E("document.getElementById('ob-agree-chk').checked=true; document.getElementById('geo-skip-btn').click()"); await p.wait_for_timeout(3500); await p.screenshot(path=f'{OUT}/{LANG}-ob2.png')
        ck('invite step shows, with its words',await E(VIS+"('step2')") and (await E("[document.getElementById('ob-h2').textContent,document.getElementById('ob-inv-go').textContent.trim(),document.getElementById('ob-inv-later').textContent.trim()]"))==list(TT[:3]),await E("document.getElementById('ob-d2').textContent"))
        ck('fits a phone: no sideways scroll, both buttons on screen',await E("document.documentElement.scrollWidth<=innerWidth&&document.getElementById('ob-inv-later').getBoundingClientRect().bottom<=innerHeight"),await E("[document.getElementById('ob-inv-later').getBoundingClientRect().bottom,innerHeight]"))
        ck('both buttons are at least 44 px high',await E("['ob-inv-go','ob-inv-later'].every(i=>document.getElementById(i).getBoundingClientRect().height>=44)"))
        ck('nothing opens over it',await E("!ageAskIsOpen()&&!document.getElementById('vol-test')&&!document.querySelector('.tour-ov.on')"))
        ck('already signed up: a reload would not start over',await E("SS.onboarded===true&&JSON.parse(localStorage.getItem('shomer_state_v1')).onboarded===true"))
        for l in ('he','ar','en',LANG): await E("setLang('%s')"%l)
        ck('language change keeps the step',await E("document.getElementById('ob-h2').textContent")==TT[0])
        await p.click('#ob-inv-later'); await p.wait_for_timeout(900); ck('Later: on the map, sign-up gone',await E("getComputedStyle(document.getElementById('ob')).display==='none'&&document.getElementById('app').classList.contains('on')&&!window._obInv"))
        await p.wait_for_timeout(4500); ck('then the age question alone, as before',await E("ageAskIsOpen()&&!document.querySelector('.tour-ov.on')"),await E("[ageAskIsOpen(),!!document.querySelector('.tour-ov.on'),document.body.className,!!document.getElementById('vol-test'),sosPhase]")); await p.screenshot(path=f'{OUT}/{LANG}-ob3.png')
        ck('Later sent nothing',not [x for x in await E("__w") if 'invites/' in x or x=='SOS'] and not await E("__open.length"),await E("__w")); ck('no page errors',not p.errs,p.errs); await p.b.close()
        # 2. Send invite: the existing flow, up to the WhatsApp button
        p,E=await fresh(pw,U); await E("document.getElementById('ob-agree-chk').checked=true; document.getElementById('geo-skip-btn').click()"); await p.wait_for_timeout(1000); await p.click('#ob-inv-go'); await p.wait_for_timeout(900)
        ck('Send invite asks how they will recognise you, in this language',await E(VIS+"('invname-bar')") and (LANG!='ar' or await E("!/[A-Za-z]{3}/.test(document.getElementById('invname-bar').textContent)"))); await p.screenshot(path=f'{OUT}/{LANG}-ob4.png'); await p.wait_for_timeout(5000); ck('no other card over it',await E("!ageAskIsOpen()&&!document.querySelector('.tour-ov.on')"))
        await p.fill('#invname-in','Dana'); await p.click('#invname-bar .nudge-cta'); await p.wait_for_timeout(500); ck('then the sharing consent',await E("document.getElementById('gd-consent').getAttribute('aria-hidden')==='false'"))
        await E("gdConsentAgree()"); await p.wait_for_timeout(1500); ck('then the WhatsApp card; nothing opened yet',await E(VIS+"('invwho-bar')") and await E("__open.length===0")); await p.screenshot(path=f'{OUT}/{LANG}-ob5.png')
        await p.wait_for_timeout(3500); ck('the age question waits for it',await E("!ageAskIsOpen()")); await p.click('#invwho-go'); await p.wait_for_timeout(600); ck('the button opens WhatsApp only on a tap',await E("__open.length===1&&__open[0].indexOf('https://wa.me/?text=')===0")); await p.b.close()
        # 3. arrived from an invite, or already has a SHOMER: no invite step
        p,E=await fresh(pw,U,'?g=gtesttoken1#n=Dana'); await E("document.getElementById('ob-agree-chk').checked=true; document.getElementById('geo-skip-btn').click()"); await p.wait_for_timeout(1500); ck('from an invite: no extra step, the approve screen opens',await E("!window._obInv&&getComputedStyle(document.getElementById('ob')).display==='none'&&document.getElementById('gd-accept').getAttribute('aria-hidden')==='false'")); await p.b.close()
        p,E=await fresh(pw,U); await E("gdState().pairs.push({id:'x',token:'t',name:'Dana',linked:true}); document.getElementById('ob-agree-chk').checked=true; document.getElementById('geo-skip-btn').click()"); await p.wait_for_timeout(900); ck('has a SHOMER already: straight to the map',await E("!window._obInv")); await p.b.close()
        # 4. an SOS during the step
        p,E=await fresh(pw,U); await E("document.getElementById('ob-agree-chk').checked=true; document.getElementById('geo-skip-btn').click()"); await p.wait_for_timeout(1000); await E("sosNativeCdOK=function(){return false}; triggerSOS('manual')"); await p.wait_for_timeout(900)
        ck('an SOS during the step closes it and shows the countdown',await E("!window._obInv&&getComputedStyle(document.getElementById('ob')).display==='none'&&sosPhase==='countdown'"),await E("sosPhase")); await p.screenshot(path=f'{OUT}/{LANG}-ob6.png'); s=await E("document.getElementById('sos-cd-sub').textContent"); ck('the countdown says nobody is linked yet',TT[4] in s,s); await E("cancelCountdown('test')"); await p.wait_for_timeout(300); ck('cancelled, nothing sent',await E("sosPhase==='idle'") and 'SOS' not in await E("__w")); await p.b.close()
        # 5. the owner's phone test: no connection, Cancel missed. Stopping the SOS in the app empties the waiting alert
    async with async_playwright() as pw:
        p,E=await fresh(pw,U); await E("SS.onboarded=true; enterApp(true); busWrite=function(c){__w.push('bus '+c);return Promise.resolve(false);}; userLat=32;userLng=34.8"); await p.wait_for_timeout(800)
        await E("window._sosLastFire=0; sosPhase='active'; curSosId='t1'; SS.sosLive={id:'t1',ts:Date.now()}; sosBroadcast('t1','unknown')"); await p.wait_for_timeout(14500); ck('no connection: the alert waits on the phone',await E("sosQueueRead().length===1"),await E("sosQueueRead().length"))
        await E("sosPhase='active'; sosActive=true; curSosId='t1'; resolveSOS(true,{})"); await p.wait_for_timeout(1500); ck('stopped in the app: nothing is left waiting to be sent',await E("sosQueueRead().length===0"),await E("[sosQueueRead().length,sosPhase]")); await p.b.close()
    print(f"{LANG}: {sum(R)}/{len(R)}"); sys.exit(0 if all(R) else 1)
asyncio.run(m())
