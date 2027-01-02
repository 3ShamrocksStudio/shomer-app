"""The "SOS is down" line: shown when it should be, never when nobody knows, and never in the way. (c) 2027 3Shamrocks Studio (Dave Markovich)."""
import sys
from ft_lib import *
L=sys.argv[1]; SAY={}
async def go():
    start_server()
    async with async_playwright() as pw:
        b=await pw.chromium.launch(args=['--no-sandbox','--disable-gpu']); now=int(time.time()*1000)
        for n,ans,want in (('down',{'down':True,'last':now},True),('works',{'down':False,'last':now},False),('down, said 4 hours ago',{'down':True,'last':now-4*3600000},False),('no answer',None,False),('nonsense','<b>x</b>',False),('"down" as a text',{'down':'true','last':now},False)):
            p=await phone(b,L,me='Son',state=st(L),size=(360,740)); SAY['a']=ans
            async def g(r):
                a=SAY['a']; await (r.abort() if a is None else r.fulfill(status=200,headers={'Access-Control-Allow-Origin':'*'},content_type='text/plain',body=a if isinstance(a,str) else json.dumps(a)))
            await p.context.route('https://raw.githubusercontent.com/**',g); await ready(p); await p.evaluate("window.__x=0;sosDownCheck()"); await p.wait_for_timeout(1500); on=await p.evaluate(seen('sos-down-bar')); ck('%s: the line is %s'%(n,'there' if want else 'not there'),on==want,on)
            if want:
                t=await p.evaluate("document.getElementById('sos-down-bar').innerText"); ck('it says what to do, in one language, with the police number','100' in t and ('SHOMERs' in t)==(L=='en'),t); k=await p.evaluate("(function(){var r=document.getElementById('sos-down-bar').getBoundingClientRect(),h=(document.querySelector('#sos-btn')).getBoundingClientRect(),e=document.elementFromPoint(h.left+h.width/2,h.top+h.height/2);return [r.left>=0&&r.right<=innerWidth+1&&r.height<130,!!(e&&e.closest('#sos-btn')),r.height];})()"); ck('it fits, and the SOS button is free',k[0] and k[1],k); await p.screenshot(path=f'{OUT}/{L}-down-notice.png')
                await p.evaluate("window._sosPractice=true;beginSOS('practice')"); await p.wait_for_timeout(700); c=await p.evaluate("(function(){var r=document.getElementById('sos-cd-cancel').getBoundingClientRect(),e=document.elementFromPoint(r.left+r.width/2,r.top+r.height/2),B=document.getElementById('sos-down-bar').getBoundingClientRect(),f=document.elementFromPoint(B.left+20,B.top+B.height/2);return [!!(e&&e.closest('#sos-cd-cancel')),!(f&&f.closest('#sos-down-bar'))];})()"); ck('the countdown lies over it, Cancel is free',c[0] and c[1],c); await p.evaluate("cancelCountdown()"); SAY['a']={'down':False,'last':now}; await p.evaluate("sosDownCheck()"); await p.wait_for_timeout(1200); ck('works again: the line goes',not await p.evaluate(seen('sos-down-bar')))
            ck('no script errors (%s)'%n,not p.errs,p.errs); await p.context.close()
        await b.close()
asyncio.run(go()); done('DOWN NOTICE '+L)
