"""v471 E2E: every message that says whom to call shows the number of the country the person is in (Israel 100/101/102, US 911, India 112/102/101).
All network is blocked and the write functions are recorders, so nothing can be sent.
Usage: python3 tools/e2e_emergency_numbers.py en 8871 [outdir]   (c) 2026 3Shamrocks Studio (Dave Markovich). All rights reserved."""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from e2e_practice_harness import *
LANG=sys.argv[1]; PORT=int(sys.argv[2]); OUT=sys.argv[3] if len(sys.argv)>3 else '/tmp'; R=[]
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def ck(n,ok,x=None): R.append(bool(ok)); print(('PASS ' if ok else 'FAIL ')+LANG+' '+n+('' if x is None else '  '+json.dumps(x,ensure_ascii=False)[:300]),flush=True)
nums=lambda s: re.findall(r'(?<![\d.])\d{3}(?!\d)',s or '')
WANT={'IL':('Asia/Jerusalem','100','101','102'),'US':('America/New_York','911','911','911'),'IN':('Asia/Kolkata','112','102','101')}
def uniq(l):
    o=[]
    for x in l:
        if not o or o[-1]!=x: o.append(x)
    return o
async def m():
    serve(ROOT,PORT); U='http://127.0.0.1:%d/shomer.html'%PORT
    async with async_playwright() as pw:
        for cc,(tz,p_,a_,f_) in WANT.items():
            all3=uniq([p_,a_,f_]); b=await launch(pw); p=await page(b,U,LANG,state(LANG),tz=tz); E=p.evaluate; await p.wait_for_timeout(2500)
            await E("window.__w=[]; fbRestWrite=function(m,p){__w.push(p);return Promise.resolve();}; window.__t=[]; void 0"); await E("setLang('%s')"%LANG); await p.wait_for_timeout(300)
            ck(cc+' country',await E("emergCountry()")==cc,await E("emergCountry()")); g=lambda i:E("(document.getElementById('%s')||{}).textContent||''"%i)
            async def t(js):   # what the toast shows
                await E("document.getElementById('toasts').innerHTML=''"); await E("void(%s)"%js); return await E("(document.querySelector('#toasts .t-tx')||{}).textContent||''")
            s=await g('sos-cd-legal-txt'); ck(cc+' SOS countdown',nums(s)==all3,s)
            s=await g('em-now'); ck(cc+' contact page, immediate danger',nums(s)==[p_],s)
            await E("respondToSOS(40.7,-74,'Dana',{}); void 0"); await p.wait_for_timeout(200)   # the line is written when helping starts
            s=await g('resp-pill-dis'); ck(cc+' helping someone: not a substitute line',nums(s)==all3 and (LANG=='he' or not re.search('[א-ת]',s)),s); await E("try{stopResponderNav()}catch(e){}; void 0")
            await E("SS.onboarded=true; try{startFeatureTour(true)}catch(e){}; void 0"); s=await E("(tourSteps().map(x=>emMsg(x.b)).filter(x=>/\\d{3}/.test(x))).join(' | ')"); ck(cc+' first tour',nums(s)==all3,s); shown=''
            for _ in range(5):
                if re.search(r'\d{3}',await E("(document.querySelector('#tour-bub p')||{}).textContent||''")): shown=await E("document.querySelector('#tour-bub p').textContent"); break
                await E("tourNext()"); await p.wait_for_timeout(150)
            ck(cc+' first tour, on screen',nums(shown)==all3,shown); await p.screenshot(path=f'{OUT}/{LANG}-em-{cc}-tour.png'); await E("tourEnd()")
            s=await t("toast('\\u26A0 Alert not sent yet - no connection. Retrying automatically. Call 100 now','sos')"); ck(cc+' alert not sent',nums(s)==[p_],s)
            s=await t("toast('\\u26A0 ההתרעה טרם נשלחה - ננסה שוב אוטומטית. התקשר/י 100 עכשיו','sos')"); ck(cc+' alert not sent, Hebrew',nums(s)==[p_],s)
            s=await t("toast('\\u26A0 ليس لديك حُرّاس بعد لتلقّي التنبيه - اتصل بـ 100. ثم أضِف حُرّاسًا','amb')"); ck(cc+' no SHOMERs yet, Arabic',nums(s)==[p_],s)
            s=await t("toast('100 points','grn')"); ck(cc+' a plain 100 is left alone',nums(s)==['100'],s)
            await E("openGuide()"); await p.wait_for_timeout(500); s=await g('gd-disc'); ck(cc+' first-aid note',nums(s)==[a_] and (cc=='IL' or not re.search('MDA|מד״א|نجمة',s)),s)
            await E("window.confirm=function(m){window.__c=m;return false;}; localStorage.removeItem('shomerResponderAck'); responderSafetyOK(); void 0"); s=await E("window.__c||''"); ck(cc+' safety note before helping',nums(s)==[p_],s)
            left=await E("""(()=>{var o=[],w=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT),n;while(n=w.nextNode()){var t=n.nodeValue,q=n.parentElement;if(!q||q.closest('script,style,#toasts,template'))continue;if(/(call|dial|חייג|התקשר|اتصل)[^.]{0,24}(^|[^\\d])(100|101|102)(?!\\d)/i.test(t))o.push((q.id||q.className)+': '+t.trim().slice(0,90));}return o;})()""")
            if cc=='US': ck(cc+' nothing else on the page says 100, 101 or 102',not left,left)
            if cc=='US':   # lands in Israel: the lines follow
                await E("userLat=32.08; userLng=34.78; _RGCC=null; emApplyCountry()"); s=await g('sos-cd-legal-txt'); ck('US to Israel: the countdown line follows',nums(s)==['100','101','102'],s)
            ck(cc+' no page errors',not p.errs,p.errs); await p.b.close() if hasattr(p,'b') else await b.close()
    print(f"{LANG}: {sum(R)}/{len(R)}"); sys.exit(0 if all(R) else 1)
asyncio.run(m())
