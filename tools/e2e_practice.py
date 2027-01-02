"""v469 E2E: power + shake practice, help after repeated mistakes, other ways, reminders. HE/EN/AR.
The Android app is faked (setVolSosConfig / pwrTestStatus behave as build 209 and 252 do); every request beyond
127.0.0.1 is blocked, so nothing can be sent. Usage: python3 tools/e2e_practice.py en 8821 [outdir]
(c) 2026 3Shamrocks Studio (Dave Markovich). All rights reserved."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from e2e_practice_harness import *
OUT = sys.argv[3] if len(sys.argv) > 3 else '/tmp'
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LANG=sys.argv[1]; PORT=int(sys.argv[2]); R=[]
def ck(n,ok,x=None): R.append(ok); print(('PASS ' if ok else 'FAIL ')+LANG+' '+n+('' if x is None else '  '+json.dumps(x,ensure_ascii=False)[:260]))
async def m():
    serve(ROOT,PORT); U='http://127.0.0.1:%d/shomer.html'%PORT
    async with async_playwright() as pw:
        b=await launch(pw); p=await page(b,U,LANG,state(LANG)); E=p.evaluate
        await p.wait_for_timeout(4000)
        async def attempt(hit,away=300):
            await E("__N.lock()"); await p.wait_for_timeout(away); r=await E("__N.gesture()") if hit else None; await E("__N.unlock()"); await p.wait_for_timeout(350); return r
        T="document.querySelectorAll('#pwr-cks .vp-ck.on').length"
        ck('app up, plugin seen',await E("window._pwrOK===true&&sosPhase==='idle'"))
        # the app asks nothing on Shabbat. That rule is checked here with five fixed times; after that the suite runs as on a Wednesday,
        # so that it says the same on every day of the week (1 Jan 2027: the run that began after candle lighting failed for that alone)
        sh=await E("[[2026,11,30,12,0],[2027,0,1,12,0],[2027,0,1,15,0],[2027,0,2,10,0],[2027,0,2,16,30]].map(function(a){return drillShabbatNow(new Date(Date.UTC.apply(null,a)))})")
        ck('Shabbat: off on Wednesday and Friday noon, on from Friday evening to Saturday, off again on Saturday night',sh==[False,False,True,True,False],sh)
        await E("window.__sh=drillShabbatNow; drillShabbatNow=function(dt){return window.__sh(dt||new Date(Date.UTC(2026,11,30,12)))}")
        ck('practice is due for a user who never passed',await E("pwrStepNeeded()"))
        # 1229: power + shake is off until it has been practised, and nobody loses it quietly
        ck('never practised: power + shake is off in the app',await E("!pwrWanted()&&__N.pwr===false")); ck('so a press and a shake start nothing',(await E("__N.gesture()"))=='off')
        ck('someone who had put the practice off is asked again, once',await E("(function(){var k=JSON.stringify(SS.trn||{}); SS.trn={snooze:Date.now()+9e9,off:true,later:2}; var a=pwrStepNeeded(); SS.trn.snooze=Date.now()+9e9; var b=pwrStepNeeded(); SS.trn=JSON.parse(k); return a&&!b;})()"))
        await E("op('sh-set')"); await p.wait_for_timeout(400); await E("pwrReflect();document.getElementById('pwr-row').scrollIntoView({block:'center'})"); await p.wait_for_timeout(300); await p.screenshot(path=f'{OUT}/{LANG}-0.png')
        ck('Settings says it is off, and the switch is off',await E("!document.getElementById('pwr-tog').classList.contains('on')&&!document.getElementById('pwr-row').hidden"),await E("document.getElementById('pwr-sub').textContent"))
        await E("togglePwr()"); await p.wait_for_timeout(900); ck('the switch opens the practice, still off',await E("!!document.getElementById('pwr-cks')&&!pwrWanted()")); await E("volTestClose(); __N.said=[]"); await p.wait_for_timeout(300)
        await E("pwrStepOpen()"); await p.wait_for_timeout(700); await p.screenshot(path=f'{OUT}/{LANG}-1.png')
        ck('focus on the title',await E("document.activeElement&&document.activeElement.id==='trn-t'"))
        ck('steps spoken once',await E("(__N.said||[]).length===1"),await E("__N.said"))
        r=await attempt(True); ck('try 1 counts after unlocking',await E(T)==1 and r=='practice',[r,await E(T)]); await p.wait_for_timeout(1300); ck('and stays counted',await E(T)==1)
        await E("volSosSync()"); await p.wait_for_timeout(100)
        await attempt(False,2700); before=await E("document.getElementById('trn-st').textContent"); await p.wait_for_timeout(8200); now=await E("document.getElementById('trn-st').textContent")
        ck('a missed try says what to change, but only once the shake window has passed',before!=now and await E("document.getElementById('trn-two').hidden") and await E(T)==1,now)
        await attempt(False,2700); await E("__N.lock()"); await p.wait_for_timeout(200); await E("__N.unlock()"); await p.wait_for_timeout(200); ck('second miss offers a softer shake and other ways',await E("!!document.getElementById('trn-soft')&&!!document.getElementById('trn-ways')")); await p.screenshot(path=f'{OUT}/{LANG}-2.png')
        await E("document.getElementById('trn-soft').click()"); ck('softer shake reaches the app',await E("SS.shake.sens==='high'&&(__N.shake||{}).sens==='high'"))
        await attempt(True); ck('try 2 counts',await E(T)==2); ck('the two offers are gone once a try worked',await E("document.getElementById('trn-two').offsetHeight===0")); await p.wait_for_timeout(300); await p.screenshot(path=f'{OUT}/{LANG}-3.png')
        ck('try 3 is from memory, Show me is there',await E("!!document.getElementById('trn-show')&&!document.querySelector('.trn-s')"))
        await E("document.getElementById('trn-show').click()"); ck('Show me shows the steps',await E("!!document.querySelector('.trn-s')"))
        await attempt(True); await p.wait_for_timeout(300); await p.screenshot(path=f'{OUT}/{LANG}-4.png')
        ck('passed 3, window closed, saved',await E("__N.until===0&&!!SS.trn.pass&&!window._pwrTest"))
        ck('after passing 3 times it is on and REAL',(await E("pwrWanted()&&__N.gesture()"))=='REAL')
        ck('no longer due; reminder in ~30 days',await E("!pwrStepNeeded()&&!trnDue()&&Math.round((SS.trn.next-Date.now())/86400000)===30"))
        ck('nothing was sent or counted as an SOS',await E("sosPhase==='idle'&&!(SS.sosHistory||[]).length&&!(SS.sos.activeToday)"))
        await E("volTestClose()")
        # a try felt on the open phone and locked at once, late in the window: it must still count, with no "not yet"
        await E("pwrStepOpen()"); await p.wait_for_timeout(1500); lost=0
        for k in range(2):
            await E("_trn.t0=Date.now()-20000; _trn.missAt=Date.now()+5000; __N.gesture(); __N.lock()"); await p.wait_for_timeout(250); await E("__N.unlock()"); await p.wait_for_timeout(250); lost+=int(await E(T)!=k+1)+int(await E("_trn.miss>0"))
        ck('a try felt just before locking is never lost',lost==0,lost); await E("volTestClose(); SS.trn.pass=Date.now()")
        # power + shake switched off: no promise that it is real
        await E("SS.pwrShake={enabled:false}; pwrStepOpen()"); await p.wait_for_timeout(200); await E("__N.hits=3"); await p.wait_for_timeout(1300); ck('passed while switched off: says off and offers to turn it on',await E("!!document.getElementById('trn-on')")); await E("document.getElementById('trn-on').click()"); ck('Turn it on works',await E("pwrWanted()&&!document.getElementById('vol-test')"))
        # the window is renewed long before it can run out, and hits survive the renewal
        await E("pwrStepOpen()"); await p.wait_for_timeout(200); await E("__N.hits=1"); await p.wait_for_timeout(1200); await E("_trn.t0-=177000; __N.until-=177000"); await p.wait_for_timeout(1300); ck('card open for 3 minutes: window renewed, count kept',await E("__N.until-Date.now()>170000")and await E(T)==1,await E("Math.round((__N.until-Date.now())/1000)"))
        await E("_trn.t0-=20000; __N.until-=20000; __N.lock()"); await p.wait_for_timeout(100); ck('locking starts a full window',await E("__N.until-Date.now()>175000")); await E("__N.unlock()"); await E("volTestClose()"); await p.wait_for_timeout(100)
        # Later = later
        await E("SS.trn={}; pwrStepOpen(); document.getElementById('pwr-done').click()"); await p.wait_for_timeout(100)
        ck('Later: window closed, asked again after 2 days',await E("(function(){var a=!pwrStepNeeded(); SS.trn.snooze=Date.now()-1; return a&&pwrStepNeeded()&&__N.until===0&&!document.getElementById('vol-test');})()"))
        # close right after open must never leave the practice window on
        await E("pwrStepOpen(); volTestClose()"); await p.wait_for_timeout(200); ck('open then close at once: window off',await E("__N.until===0&&!window._pwrTest"))
        # real SOS wins
        await E("pwrStepOpen()"); await p.wait_for_timeout(200); await E("__N.cd=0; document.getElementById('trn-real').click()"); await p.wait_for_timeout(200)
        ck('Real emergency button opens the real countdown at once, practice off',await E("__N.cd===1&&!document.getElementById('vol-test')&&__N.until===0"))
        for k,o in (('practice','pwrStepOpen()'),('ways','waysOpen()'),('help',"SS.trn.mis=[Date.now()-7e6,Date.now()-8e6]; SS.trn.helpAt=0; trnHelpOpen()")):
            await E(o); await p.wait_for_timeout(120); had=await E("!!document.getElementById('vol-test')")
            await E("window.__o=sosNativeCdOK; sosNativeCdOK=function(){return false}; triggerSOS('manual')"); await p.wait_for_timeout(150)
            ck('real SOS closes the '+k+' card and starts the countdown',had and await E("sosPhase==='countdown'&&!document.getElementById('vol-test')&&__N.until===0"))
            await E("cancelCountdown(); sosNativeCdOK=window.__o")
        await E("__N.gesture()")
        # an SOS that is already running is never ended from a card
        await E("pwrStepOpen()"); await p.wait_for_timeout(100); await E("sosPhase='active'; document.getElementById('trn-real').click()"); ck('SOS button on the card never ends a running SOS',await E("sosPhase==='active'")); await E("sosPhase='idle'; sosActive=false")
        await E("pwrStepOpen(); (function(){var a=FB; sosRestore('s1',Date.now())})()"); await p.wait_for_timeout(200); ck('an SOS restored after a restart closes the card',await E("sosPhase==='active'&&!document.getElementById('vol-test')&&__N.until===0")); await E("resolveSOS(true,{safe:true})"); await p.wait_for_timeout(200); await E("SS.sosHistory=[]; SS.trn={pass:1,next:9e15}")
        # mistakes
        await E("SS.trn={pass:Date.now(),next:Date.now()+9e9}; sosNativeCdOK=function(){return false}; triggerSOS('manual'); cancelCountdown()"); ck('one cancelled alarm: no help card',await E("SS.trn.mis.length===1&&!trnHelpDue()"))
        await E("SS.trn.mis=[Date.now()-3*86400000,Date.now()-60000]"); ck('two, but the last one a minute ago: wait',await E("!trnHelpDue()"))
        await E("SS.trn.mis=[Date.now()-3*86400000,Date.now()-700000]"); ck('two in a week, 10 minutes later: due',await E("trnHelpDue()"))
        await E("volTestClose(); POPQ.q=[]; POPQ.shown=false; __N.lock(); __N.unlock()"); ck('help is queued on the next return to the app',await E("POPQ.q.some(function(x){return x.key==='trn-help'})||!!document.getElementById('mis-ok')")); await E("POPQ.q=[]; clearInterval(POPQ.t); POPQ.t=null")
        await E("trnHelpOpen()"); await p.wait_for_timeout(400); await p.screenshot(path=f'{OUT}/{LANG}-5.png'); ck('not again for 14 days',await E("!trnHelpDue()"))
        await E("document.getElementById('mis-ways').click()"); await p.wait_for_timeout(400); await p.screenshot(path=f'{OUT}/{LANG}-6.png')
        await E("volTestClose(); SS.trn.mis=[8*86400000+1].map(function(x){return Date.now()-x}); trnMistake()"); ck('old mistakes are forgotten after a week',await E("SS.trn.mis.length===1"))
        await E("SS.trn={}; trnCancels([Date.now()-5000000,Date.now()-900000]); trnCancels([Date.now()-5000000,Date.now()-900000])"); ck('app-reported cancels counted once',await E("SS.trn.mis.length===2"),await E("SS.trn.mis.length"))
        await E("SS.trn={mis:[Date.now()-3*86400000,Date.now()-700000]}; SS.sosHistory=[{id:'x',ts:Date.now()-3600000,resolution:'real',broadcast:true}]"); ck('never within 2 days of a real emergency',await E("!trnHelpDue()")); await E("SS.sosHistory=[]")
        await E("SS.trn={}; curSosTrigger='dms'; trnMistake(); curSosTrigger='manual'"); ck('a missed automatic check-in is not a mistake',await E("!(SS.trn.mis||[]).length"))
        await E("SS.lockSos.enabled=false; waysOpen(); document.getElementById('way-lock').click()"); await p.wait_for_timeout(100); ck('One tap on the lock screen switches it on',await E("lockSosWanted()")); await E("volTestClose()")
        await E("window.__s=drillShabbatNow; drillShabbatNow=function(){return true}; SS.trn={pass:1,next:1}"); ck('nothing opens on Shabbat',await E("!trnRemindOpen()&&!trnHelpDue()&&(SS.trn={},!pwrStepNeeded())")); await E("drillShabbatNow=window.__s")
        await E("SS.trn={off:true,v2:1}"); ck('No reminders also stops the first practice',await E("!pwrStepNeeded()"))
        for k,o in (('ways','waysOpen()'),('reminder',"SS.trn={pass:1,next:1}; trnRemindOpen()")):
            await E(o); await p.wait_for_timeout(120); ck('a real SOS button on the '+k+' card',await E("!!document.getElementById('trn-real')")); await E("volTestClose()")
        await E("SS.trn={}; practiceSOS(); cancelCountdown()"); ck('a cancelled practice is not a mistake',await E("!(SS.trn.mis||[]).length"))
        # repeated SOS keeps one tap
        await E("SS.sos.holdToArm=false; SS.sos._fires=[1,2,3].map(function(){return Date.now()-1000}); window._sosPractice=true; sosPhase='countdown'; curSosTrigger='manual'; activateSOS()"); ck('4 SOS in 30 minutes: still one tap, no forced hold',await E("SS.sos.holdToArm===false"))
        await E("resolveSOS(true)"); await p.wait_for_timeout(200); await E("closeAll&&closeAll()")
        # reminder
        await E("SS.trn={pass:1,next:Date.now()-1}; trnRemindOpen()"); await p.wait_for_timeout(300); await p.screenshot(path=f'{OUT}/{LANG}-7.png'); await E("document.getElementById('rem-off').click()"); ck('No reminders is kept',await E("SS.trn.off===true&&!trnDue()"))
        # settings rows
        await E("op('sh-set')"); await p.wait_for_timeout(500); await E("pwrReflect();document.getElementById('trn-row').scrollIntoView({block:'center'})"); await p.wait_for_timeout(300); await p.screenshot(path=f'{OUT}/{LANG}-8.png'); ck('Settings rows show',await E("!document.getElementById('trn-row').hidden&&document.getElementById('ways-row-nm').textContent.length>5"),await E("[document.getElementById('trn-row-nm').textContent,document.getElementById('ways-row-nm').textContent]"))
        await E("trnFromSettings()"); await p.wait_for_timeout(800); ck('Settings opens the practice',await E("!!document.getElementById('pwr-cks')"))
        # 200% text, small phone
        await p.set_viewport_size({'width':320,'height':568}); await E("document.documentElement.style.fontSize='200%'; document.querySelectorAll('.trn *').forEach(function(e){var z=parseFloat(getComputedStyle(e).fontSize); e.style.fontSize=(z*1.6)+'px'})"); await p.wait_for_timeout(200)
        ck('big text: the real SOS button stays on screen',await E("(function(){var r=document.getElementById('trn-real').getBoundingClientRect();return r.top>=0&&r.bottom<=innerHeight})()"))
        ck('320 px and big text: no sideways cut, all reachable by scroll',await E("(function(){var d=document.getElementById('vol-test'),r=d.getBoundingClientRect();return d.scrollWidth<=d.clientWidth+1&&r.top>=0&&r.bottom<=innerHeight})()")); await p.screenshot(path=f'{OUT}/{LANG}-9.png')
        await E("pwrStepOpen()"); await p.wait_for_timeout(200); await p.evaluate("sessionStorage.setItem('u',String(__N.until))"); await p.reload(wait_until='domcontentloaded'); was=await E("+sessionStorage.getItem('u')>Date.now()+100000"); await p.wait_for_timeout(3500); ck('app killed or reloaded during practice: the first start closes the window',was and await E("__N.until===0"))
        ck('no script errors',not p.errs,p.errs[:3]); await b.close()
    print(LANG,sum(R),'/',len(R))
asyncio.run(m())
