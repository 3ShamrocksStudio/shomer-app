"""How smoothly the running SOS screen moves, live version against the next one, one phone at a time. (c) 2026 3Shamrocks Studio (Dave Markovich)."""
import asyncio, sys, time
from ft_lib import *
W=sys.argv[1]; ENGINES=(('iphone',(390,844)),('android',(360,740)))
SOS="sosNativeCdOK=function(){return false};sosPhase='countdown';curSosTrigger='manual';activateSOS()"
MEAS="""()=>new Promise(function(r){ var f=0,gap=0,last=performance.now(),t0=last,on=true; (function k(){ if(!on) return; f++; requestAnimationFrame(k); })(); var i=setInterval(function(){ var n=performance.now(); gap=Math.max(gap,n-last); last=n; if(n-t0>5000){ on=false; clearInterval(i); r({fps:Math.round(f/5),longest_stop_ms:Math.round(gap)}); } },20); })"""
async def m():
    start_server(); db('','DELETE'); i=0
    async with async_playwright() as pw:
        for dev,size in ENGINES:
            b=await (pw.webkit if dev=='iphone' else pw.chromium).launch(args=[] if dev=='iphone' else ['--no-sandbox','--disable-gpu','--autoplay-policy=no-user-gesture-required'])
            for run in range(4):
                i+=1; n='z%03d'%i; s=st('he',**linked(n,['Ben'])); s['simpleMode']=run==3
                p=await phone(b,'he',me=n,state=s,ua=ANDROID if dev=='android' else IPHONE,size=size,plugin=dev=='android')
                await until(p,"FB._authReady===true&&typeof MAP!=='undefined'&&MAP",15); await p.wait_for_timeout(1500); q=await p.evaluate(MEAS)
                await p.evaluate("(function(){ %s })()"%SOS); await p.wait_for_timeout(1500); a=await p.evaluate(MEAS); t=time.time()
                try: await p.screenshot(path='/tmp/z.png',timeout=20000); sh=round(time.time()-t,1)
                except Exception: sh='over 20'
                print('LAG',W,dev,run,'map',q,'SOS',a,'picture s',sh,flush=True); await p.context.close()
            await b.close()
asyncio.run(m())
