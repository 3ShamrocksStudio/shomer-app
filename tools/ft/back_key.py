"""The browser's own Back key (Alt+Left in a real Chromium window, not a command from the test), pressed while an SOS counts down. A browser may skip
history steps that were added without a tap, which only its own Back button shows. Needs a screen: xvfb-run -a python3 tools/ft/back_key.py he|en|ar
(c) 2027 3Shamrocks Studio (Dave Markovich)."""
import sys, subprocess
sys.argv=sys.argv[:2]
from link import *
def key(k,n=1,gap=.12):
    w=subprocess.run(['xdotool','search','--onlyvisible','--name','SH|שומר|Chrom'],capture_output=True,text=True).stdout.split()
    for x in w[-1:]: subprocess.run(['xdotool','windowfocus','--sync',x],timeout=5)
    for _ in range(n): subprocess.run(['xdotool','key','--clearmodifiers',k]); time.sleep(gap)
    return w
async def go():
    start_server()
    async with async_playwright() as pw:
        b=await pw.chromium.launch(args=['--no-sandbox','--disable-gpu','--autoplay-policy=no-user-gesture-required']); h=await pw.chromium.launch(headless=False,args=['--no-sandbox','--disable-gpu','--autoplay-policy=no-user-gesture-required','--window-size=500,960'])
        D,S,i=await couple(b); st_=await S.evaluate("localStorage.getItem('shomer_state_v1')"); await S.context.close()
        async def open_():
            p=await phone(h,L,me='Son',state=json.loads(st_),init=OK,geo=('ok',31.905,35.012,0),url=U+'terms.html'); await p.mouse.click(4,4); await p.goto(U+'shomer.html',wait_until='domcontentloaded'); await ready(p); await p.evaluate("window._sosLastFire=0;document.querySelectorAll('#nudge-bar,.nudge-bar,#tp-bar,.tour-ov').forEach(function(e){e.remove()})"); return p
        S=await open_(); w=key('alt+Left'); await S.wait_for_timeout(1500); ck('the key really is the Back of this browser: with nothing running it leaves the app','terms.html' in S.url,[S.url,w]); await S.context.close()
        if BACK_TO<487: print('LEFT OUT the rest (a fault that was fixed after v%d; this is the way back to it)'%BACK_TO); await b.close(); await h.close(); return
        for n,gap in ((1,.1),(2,.9),(3,.15),(6,.15),(5,.9)):
            S=await open_(); await S.click('#sos-btn'); cd=await until(S,"sosPhase==='countdown'",5); await S.wait_for_timeout(700); key('alt+Left',n,gap); await S.wait_for_timeout(600); on='shomer.html' in S.url and bool(await until(S,"typeof sosPhase!=='undefined'&&sosPhase==='active'",16)); got=bool(await until(D,card('Son'),14)) if on else False
            ck('SOS tapped, then the Back key %d times (%.1f s apart): still here, and the SOS reaches the SHOMER'%(n,gap),bool(cd) and on and got,[bool(cd),S.url,on,got]); 
            if on: await tap(S,'.strobe-stop'); await until(S,"sosPhase==='idle'",8); await S.wait_for_timeout(2500)
            await S.context.close(); db('sos/'+uid('Son'),'DELETE'); await D.wait_for_timeout(1200)
        S=await open_(); await S.click('#sos-btn'); await S.wait_for_timeout(900); key('alt+Left'); await S.wait_for_timeout(500); await S.click('#sos-cd-cancel') if 'shomer.html' in S.url else None; x=bool(await until(S,"typeof sosPhase!=='undefined'&&sosPhase==='idle'",4)); await S.wait_for_timeout(800); n=0
        while n<5 and 'shomer.html' in S.url: key('alt+Left'); n+=1; await S.wait_for_timeout(900)
        ck('cancelled: nobody is held here, Back leaves within five presses',x and 'terms.html' in S.url,[x,n,S.url]); await S.context.close()
        # nobody has touched the page since it loaded (a reload, then the timer fires): a browser may then ignore every step that was added. Measured and said, not promised
        S=await open_(); await S.reload(wait_until='domcontentloaded'); await ready(S); await S.evaluate("window._sosLastFire=0;dmsActive=true;triggerSOS('dms')"); await S.wait_for_timeout(900); key('alt+Left'); await S.wait_for_timeout(900); note('timer SOS on a page nobody touched, one Back: '+('still here' if 'shomer.html' in S.url else 'the browser leaves'),S.url); await S.context.close()
        await b.close(); await h.close()
asyncio.run(go()); done('BACK KEY '+L)
