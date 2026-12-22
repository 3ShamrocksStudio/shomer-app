"""Launch screen captures from v471 on a simulated phone (Playwright, Chromium).
Demo names only (נועה, יוסי, אבי, דנה); SOS runs in practice mode, so nothing is sent.
Network beyond 127.0.0.1 is blocked except map tiles, fonts and the map library."""
import asyncio, json, os, sys, time
from playwright.async_api import async_playwright
BASE="http://127.0.0.1:8899/shomer.html"; OUT=sys.argv[1] if len(sys.argv)>1 else "out"; os.makedirs(OUT,exist_ok=True)
LOG=open(os.path.join(OUT,"log.txt"),"w")
def log(*a): print(*a); LOG.write(" ".join(str(x) for x in a)+"\n"); LOG.flush()
ME=(32.0779,34.7740)  # Dizengoff Square, Tel Aviv: a public spot, demo only
PEOPLE=[("נועה",32.0794,34.7726),("יוסי",32.0767,34.7752),("אבי",32.0786,34.7761)]
def state(lang):
    return {"onboarded":True,"lang":lang,"user":{"name":"דנה","phone":"","ageBand":"18_39"},"ageAsked":True,
            "consent":{"share":True,"tos":True,"ts":1,"ver":"2026-07-10-draft"},"_lastVerSeen":"v471","tourDone":True}
INIT="""try{localStorage.setItem('shomerTourDone','1');}catch(e){}
window.open=function(){return null}; try{navigator.vibrate=function(){return true}}catch(e){}"""
SEED="""(arg)=>{ const now=Date.now(); const g=gdState();
 try{ window.popupTurn=function(){return false}; window.tpMaybeShow=function(){}; window.locBarShow=function(){}; }catch(e){}
 try{ document.querySelectorAll('#tp-bar,#nudge-bar,#dyk-bar,#loc-bar').forEach(function(e){e.remove()}); }catch(e){}
 g.pairs=arg.people.map((p,i)=>({id:'g'+i,token:'t'+i,name:p[0],partnerUid:'u'+i,linked:true,pending:false,shareToThem:true,seeThem:true,lat:p[1],lng:p[2],ts:now,live:true}));
 SS.circleMembers=arg.people.map((p,i)=>({id:'m'+i,name:p[0],partnerUid:'u'+i,pairId:'g'+i,cid:'c1',lat:p[1],lng:p[2],ts:now}));
 try{ FB._peer={}; arg.people.forEach((p,i)=>{ FB._peer['u'+i]={lat:p[1],lng:p[2],ts:now}; }); }catch(e){}
 try{ if(!SS.checkin) SS.checkin={}; SS.checkin.SHOMERs=['m0','m1']; }catch(e){}
 try{ saveStore(); }catch(e){}
 try{ gdRenderMarkers(); }catch(e){ return 'render err '+e.message; }
 try{ if(window.MAP){ MAP.setView([arg.me[0]+0.0004,arg.me[1]],17,{animate:false}); } }catch(e){}
 return 'ok '+g.pairs.length; }"""
async def page(b, lang="he", video=None):
    kw=dict(viewport={"width":360,"height":640},device_scale_factor=3,locale="he-IL" if lang=="he" else "en-US",
            geolocation={"latitude":ME[0],"longitude":ME[1],"accuracy":10},permissions=["geolocation"],timezone_id="Asia/Jerusalem")
    if video: kw.update(record_video_dir=video,record_video_size={"width":1080,"height":1920})
    ctx=await b.new_context(**kw); pg=await ctx.new_page()
    async def guard(route):
        u=route.request.url
        if u.startswith("http://127.0.0.1"): return await route.continue_()
        if route.request.method=="GET" and any(k in u for k in ("basemaps.cartocdn","tile","cdnjs.cloudflare.com","unpkg.com","fonts.g")): return await route.continue_()
        return await route.abort()
    await pg.route("**/*",guard)
    await pg.add_init_script(INIT+"localStorage.setItem('shomer_state_v1', %s);"%json.dumps(json.dumps(state(lang))))
    pg.on("pageerror",lambda e: log("pageerror",str(e)[:200]))
    await pg.goto(BASE,wait_until="load",timeout=60000); await pg.wait_for_timeout(3500)
    try: await pg.evaluate("(l)=>{try{setLang(l)}catch(e){}}",lang)
    except Exception as e: log("setLang",e)
    r=await pg.evaluate(SEED,{"people":PEOPLE,"me":list(ME)}); log("seed",r)
    await pg.wait_for_timeout(2500)
    await pg.add_style_tag(content="*:focus,*:focus-visible{outline:none!important}")
    await pg.evaluate("()=>{try{document.activeElement&&document.activeElement.blur()}catch(e){}; [...document.querySelectorAll('body *')].forEach(function(e){ if(e.children.length===0 && (e.textContent||'').trim()==='1.0'){ var cs=getComputedStyle(e); e.style.visibility='hidden'; } });}")
    await pg.evaluate("()=>{document.querySelectorAll('#tp-bar,#nudge-bar,#dyk-bar,#loc-bar').forEach(function(e){e.remove()}); var f=document.getElementById('fb-status'); if(f) f.style.visibility='hidden';}")
    return ctx,pg
async def shot(pg,name):
    try: await pg.evaluate("()=>{try{document.activeElement&&document.activeElement.blur()}catch(e){}}")
    except Exception: pass
    await pg.screenshot(path=os.path.join(OUT,name+".png")); log("shot",name)
async def cast_start(pg,name):
    d=os.path.join(OUT,"frames_"+name); os.makedirs(d,exist_ok=True)
    cdp=await pg.context.new_cdp_session(pg); st={"n":0,"t":[],"d":d,"cdp":cdp}
    import base64
    def on_frame(ev):
        i=st["n"]; st["n"]+=1
        open(os.path.join(d,"f%05d.jpg"%i),"wb").write(base64.b64decode(ev["data"]))
        st["t"].append(ev["metadata"]["timestamp"])
        asyncio.ensure_future(cdp.send("Page.screencastFrameAck",{"sessionId":ev["sessionId"]}))
    cdp.on("Page.screencastFrame",on_frame)
    await cdp.send("Page.startScreencast",{"format":"jpeg","quality":92,"maxWidth":1080,"maxHeight":1920,"everyNthFrame":1})
    return st
async def cast_stop(st,name):
    try: await st["cdp"].send("Page.stopScreencast")
    except Exception: pass
    t=st["t"]; d=st["d"]
    if len(t)<2: log(name,"cast frames",len(t)); return
    with open(os.path.join(d,"list.txt"),"w") as f:
        for i in range(len(t)):
            dur=(t[i+1]-t[i]) if i+1<len(t) else 0.5
            f.write("file 'f%05d.jpg'\nduration %.4f\n"%(i,max(dur,0.001)))
        f.write("file 'f%05d.jpg'\n"%(len(t)-1))
    log(name,"cast frames",len(t),"span %.1fs"%(t[-1]-t[0]))
async def scene(b,name,js=None,wait=1800,video=False,after=None):
    try:
        ctx,pg=await page(b)
        st=await cast_start(pg,name) if video else None
        if video: await pg.wait_for_timeout(1200)
        if js:
            try: r=await pg.evaluate(js); log(name,"js",r)
            except Exception as e: log(name,"js error",str(e)[:200])
        await pg.wait_for_timeout(wait)
        await shot(pg,name)
        if after: await after(pg)
        if video: await pg.wait_for_timeout(800); await cast_stop(st,name)
        await ctx.close()
    except Exception as e: log(name,"FAILED",str(e)[:300])
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(args=["--no-sandbox","--disable-dev-shm-usage","--autoplay-policy=no-user-gesture-required"])
        await scene(b,"s1_map")
        async def cd_more(pg):
            for i,t in enumerate((2500,3000)): await pg.wait_for_timeout(t); await shot(pg,"s2_countdown_%d"%i)
        await scene(b,"s2_countdown","()=>{practiceSOS(); return sosPhase}",1500,video=True,after=cd_more)
        await scene(b,"s3_incoming","()=>{showIncomingSOS('u0','נועה',{lat:32.0794,lng:34.7726,ts:Date.now(),name:'נועה'},0); return 'ok'}",2500,video=True)
        await scene(b,"s4_shomers","()=>{op('sh-circles'); try{renderCircles()}catch(e){} return 'ok'}",1800)
        await scene(b,"s5_checkin","()=>{op('sh-checkin'); try{renderCiGuardians()}catch(e){} return 'ok'}",1800)
        await scene(b,"s6_cpr","()=>{op('sh-guide'); openGuideTopic('cpr'); return 'ok'}",2200,video=True)
        async def set_scroll(pg):
            try:
                r=await pg.evaluate("""()=>{ var row=document.getElementById('sos-practice-row'); if(!row) return 'no row';
                  var hd=[...document.querySelectorAll('#sh-set *')].find(function(e){return e.children.length<4 && /בטיחות/.test(e.textContent||'') && (e.onclick||e.getAttribute('onclick')||e.getAttribute('role')==='button')});
                  if(hd) hd.click(); return hd?'clicked '+(hd.className||hd.tagName):'no header'; }""")
                log("s7 open",r); await pg.wait_for_timeout(900)
                await pg.evaluate("()=>{var r=document.getElementById('sos-practice-row'); r&&r.scrollIntoView({block:'center'});}")
                await pg.wait_for_timeout(700); await shot(pg,"s7_settings_practice")
            except Exception as e: log("s7 scroll",str(e)[:200])
        await scene(b,"s7_settings","()=>{op('sh-set'); return 'ok'}",1500,after=set_scroll)
        await scene(b,"s8_fakecall","()=>{window._fcPractice=true; fakeCallStart({ok:function(){},fail:function(){}}); return 'ok'}",2200,video=True)
        async def practice_flow(pg):
            for i in range(4): await pg.wait_for_timeout(3000); await shot(pg,"s9_practice_%d"%i)
        await scene(b,"s9_practice_run","()=>{practiceSOS(); return sosPhase}",1000,video=True,after=practice_flow)
        await b.close()
asyncio.run(main())
