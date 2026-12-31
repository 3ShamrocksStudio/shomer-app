"""CPR beat and figure: does the deepest press land on the beep? 60 s per language (he, en, ar) with the fix,
20 s per language with the fix switched off (before), then deterministic frames of the card in use for the video.
Local copy only: a static server on 127.0.0.1, every other request aborted, names refused (_offline), and the
workflow's netwall on the machine. Nothing is signed in and nothing is sent.
Usage: python3 tools/e2e_cpr_sync.py OUTDIR    (c) 2026 3Shamrocks Studio (Dave Markovich). All rights reserved."""
import asyncio, json, sys, os, http.server, threading, functools, statistics
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import _offline   # no test reaches the live service
from playwright.async_api import async_playwright
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OUT=sys.argv[1] if len(sys.argv)>1 else 'cprsync-out'; os.makedirs(OUT,exist_ok=True)
PORT=8857; DEEP=.42; FIG=.545; STEP=60/110
def serve():
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self,*a): pass
    s=http.server.ThreadingHTTPServer(('127.0.0.1',PORT),functools.partial(Q,directory=ROOT)); threading.Thread(target=s.serve_forever,daemon=True).start()
def state(lang): return {"onboarded":True,"lang":lang,"user":{"name":"Tester","phone":"","ageBand":"18_39"},"consent":{"share":False,"tos":True,"ts":1,"ver":"2026-07-10-draft"},"_lastVerSeen":"v470","ageAsked":1,"tourDone":True}   # a returning user: the age question was already answered
SAMPLER="""
window.__S=[]; (function loop(){ try{ if(CPR&&CPR.on&&CPR.ctx&&CPR.times.length){ var g=document.querySelector('svg.gd-art-svg linearGradient[id^="f9c"][id$="g"]');
  if(g){ var s=g.ownerSVGElement; while(s.ownerSVGElement) s=s.ownerSVGElement; var c=CPR.ctx;
    __S.push([performance.now(), c.currentTime-(c.outputLatency||0)-(c.baseLatency||0), s.getCurrentTime(), CPR.times[CPR.times.length-1], window.__ev||'']); } } }catch(e){}
  requestAnimationFrame(loop); })();
"""
def score(S,skip_after_event=1.5):
    errs=[]; last_ev=-1e9; prev=''
    for t,a,v,b,ev in S:
        if ev!=prev: last_ev=t; prev=ev
        ph=((a-b)/STEP)%1.0
        if min(ph,1-ph)*STEP>1/60: continue            # only frames within one 60 Hz frame of a beep
        if t-last_ev<skip_after_event*1000: continue
        d=((v/FIG)%1.0)-((ph+DEEP)%1.0); d-=round(d); errs.append(abs(d*FIG*1000))
    if not errs: return 'no frames on a beep'
    errs.sort(); q=lambda p: errs[int(p*(len(errs)-1))]
    return 'frames on a beep %d | ms from the deepest press: median %.1f, p95 %.1f, max %.1f | within one 30 fps frame %.1f%%'%(len(errs),q(.5),q(.95),errs[-1],100*sum(e<=33.4 for e in errs)/len(errs))
async def open_card(b,lang,video=None):
    kw=dict(viewport={"width":390,"height":844},device_scale_factor=2,locale={"he":"he-IL","en":"en-US","ar":"ar"}[lang],service_workers='block')
    c=await b.new_context(**kw); p=await c.new_page(); p.errs=[]; p.on('pageerror',lambda e:p.errs.append(str(e)[:200]))
    async def g(r): await (r.continue_() if r.request.url.startswith('http://127.0.0.1') and r.request.method=='GET' else r.abort())
    await p.route('**/*',g)
    await p.add_init_script("localStorage.setItem('shomerTourDone','1');"+"if(!localStorage.getItem('shomer_state_v1')) localStorage.setItem('shomer_state_v1',%s);"%json.dumps(json.dumps(state(lang)))+SAMPLER)
    await p.goto('http://127.0.0.1:%d/shomer.html'%PORT,wait_until='domcontentloaded'); await p.wait_for_timeout(6000)
    await p.evaluate("()=>{ try{ openGuide(); }catch(e){} openGuideTopic('cpr'); }"); await p.wait_for_timeout(1500)
    await p.evaluate("()=>{ gdStepGo(3); try{ gdAutoStop(); }catch(e){} }"); await p.wait_for_timeout(800)   # step 4, steps stay put
    info=await p.evaluate("""()=>{ var b=document.getElementById('cpr-btn'), r=b&&b.getBoundingClientRect(), sh=document.getElementById('sh-guide');
      var top=r?document.elementFromPoint(r.left+r.width/2,r.top+r.height/2):null;
      return {btn:!!b, rect:r?[Math.round(r.left),Math.round(r.top),Math.round(r.width),Math.round(r.height)]:null, sheet:sh?sh.className:null,
              onTop:top?(top.id||top.className||top.tagName):null, fig:!!document.querySelector('svg.gd-art-svg linearGradient[id^="f9c"]')}; }""")
    await p.screenshot(path=os.path.join(OUT,'open-%s.png'%lang)); print('open',lang,info)
    return c,p
async def tap_beat(p):
    try: await p.click('#cpr-btn',timeout=5000); return 'screen tap'
    except Exception as e:
        print('tap by script (page click not possible:',str(e).split(chr(10))[0][:80],')')
        await p.evaluate("()=>{ var b=document.getElementById('cpr-btn'); b.scrollIntoView({block:'center'}); b.click(); }"); return 'SCRIPT tap (covered)'
async def ev(p,name,js=None):
    await p.evaluate("(n)=>{ window.__ev=n; }",name)
    if js: await p.evaluate(js)
async def run(b,lang,secs,fix,log):
    c,p=await open_card(b,lang)
    if not fix: await p.evaluate("()=>{ window.cprSyncFig=function(){}; }")
    how=await tap_beat(p); await p.wait_for_timeout(3200)                    # tap; the spoken line, then the beat
    lbl=await p.evaluate("()=>{ var l=document.getElementById('cpr-lbl'); return l?l.textContent:''; }")
    cdp=await c.new_cdp_session(p); t=0
    plan=[(15,'stop',"()=>cprStop()"),(17,'restart',"()=>cprStart(1)"),(25,'step 5',"()=>gdStepGo(4)"),(28,'step 4 again',"()=>gdStepGo(3)"),
          (35,'list view',"()=>gdStepsAll()"),(39,'list view closed',"()=>gdStepsAll()"),(45,'background',None)] if secs>=60 else []
    for at,name,js in plan:
        await p.wait_for_timeout(int((at-t)*1000)); t=at; await ev(p,name,js)
        if name=='background':
            await cdp.send('Page.setWebLifecycleState',{'state':'frozen'}); await asyncio.sleep(5); await cdp.send('Page.setWebLifecycleState',{'state':'active'}); t+=5; await ev(p,'back')
    await p.wait_for_timeout(int((secs-t)*1000))
    S=await p.evaluate("()=>__S"); n=await p.evaluate("()=>CPR.n")
    close=''
    if fix:   # close the card with the sheet's own X, as a person would: the beat must stop
        try:
            await p.click('#sh-guide .sh-x',timeout=5000); n1=await p.evaluate("()=>CPR.n"); await p.wait_for_timeout(2500)
            st=await p.evaluate("()=>[CPR.on,CPR.n]"); close=' | closed with X: beat on=%s, beeps after close %d'%(st[0],st[1]-n1)
        except Exception as e: close=' | close by X failed: %s'%str(e).split(chr(10))[0][:80]
    line='%s %-2s %3ds %s, beeps %d label "%s" | %s | page errors %d%s'%('AFTER ' if fix else 'BEFORE',lang,secs,how,n,lbl,score(S),len(p.errs),close)
    print(line); log.write(line+'\n'); await c.close()
async def frames(b):
    """The card in use, for the video: the real page with the beat on (label, red button, pulsing ring), frozen
    and stepped by hand so each frame is exact. Figure on the deepest press at each beep, ring pulse as its CSS."""
    c,p=await open_card(b,'he')
    await tap_beat(p); await p.wait_for_timeout(3500)
    await p.evaluate("()=>{ clearInterval(CPR.timer); CPR.timer=null; CPR.vis.forEach(clearTimeout); CPR.vis=[]; try{ CPR.ctx.suspend(); }catch(e){} try{ fcHush(); }catch(e){} }")
    await p.evaluate("()=>{ var m=document.getElementById('cpr-m'); if(m) m.scrollIntoView({block:'start'}); }")
    await p.wait_for_timeout(600)
    d=os.path.join(OUT,'frames'); os.makedirs(d,exist_ok=True); FPS=30; N=510; FIRST=.40
    for n in range(N):
        tt=n/FPS
        await p.evaluate("""(a)=>{ var t=a[0], first=a[1], step=a[2], deep=a[3], fig=a[4];
          var g=document.querySelector('svg.gd-art-svg linearGradient[id^="f9c"][id$="g"]'); var s=g.ownerSVGElement; while(s.ownerSVGElement) s=s.ownerSVGElement;
          s.pauseAnimations(); s.setCurrentTime(((t-first)/step+deep+10)*fig);   /* deepest press on every beep */
          var r=document.getElementById('cpr-ring'), b=document.getElementById('cpr-btn'); var k=Math.floor((t-first)/step+1e-9), since=t-(first+k*step);
          r.classList.remove('beat','hit'); b&&b.classList.remove('hit');
          if(k>=0&&k<30){ if(since<0.42){ r.classList.add('beat'); var an=r.getAnimations(); an.forEach(function(x){ x.pause(); x.currentTime=since*1000; }); }
                          if(since<0.16){ r.classList.add('hit'); b&&b.classList.add('hit'); } } }""",[tt,FIRST,STEP,DEEP,FIG])
        await p.screenshot(path=os.path.join(d,'%04d.png'%n))
    json.dump({'fps':FPS,'frames':N,'first_beep_s':FIRST,'beeps':30,'step_s':STEP},open(os.path.join(OUT,'frames.json'),'w'))
    lbl=await p.evaluate("()=>document.getElementById('cpr-lbl').textContent"); print('frames',N,'label',lbl,'page errors',len(p.errs)); await c.close()
async def main():
    serve(); log=open(os.path.join(OUT,'RESULTS.txt'),'w')
    async with async_playwright() as pw:
        b=await pw.chromium.launch(args=['--no-sandbox','--autoplay-policy=no-user-gesture-required'])
        for lang in ('he','en','ar'):
            await run(b,lang,20,False,log); await run(b,lang,60,True,log)
        if '--frames' in sys.argv: await frames(b)   # frames for a video, only when asked
        await b.close()
asyncio.run(main())
