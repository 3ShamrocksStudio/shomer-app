"""Launch screen captures from v471 on a simulated phone (Playwright, Chromium).
Demo names only (נועה, יוסי, אבי, דנה); SOS runs in practice mode, so nothing is sent.
Network beyond 127.0.0.1 is blocked except map tiles, fonts and the map library."""
import _offline  # the browser reaches only this machine and static map/font sources, from its first request
# 23 Dec he-02 redo: the street-route services real users reach (GET only) are allowed too, so the alert shows the real route
ROUTE_HOSTS=('valhalla1.openstreetmap.de','router.project-osrm.org')
_offline.RULES+=''.join(' , EXCLUDE '+h for h in ROUTE_HOSTS)
import asyncio, json, os, sys, time
from playwright.async_api import async_playwright
BASE="http://127.0.0.1:8899/shomer.html"; OUT=sys.argv[1] if len(sys.argv)>1 else "out"; os.makedirs(OUT,exist_ok=True)
BLOCKED=[0,0]
NOLABELS=[True]
VW=[360]  # viewport width in css px; 412 for the My SHOMERs rows (a common Android width) so status chips are not cut
LOG=open(os.path.join(OUT,"log.txt"),"w")
def log(*a): print(*a); LOG.write(" ".join(str(x) for x in a)+"\n"); LOG.flush()
ME=(32.0779,34.7740)  # Dizengoff Square, Tel Aviv: a public spot, demo only
PEOPLE=[("נועה",32.07849,34.77328),("יוסי",32.07640,34.77392),("אבי",32.07767,34.77510)]
# My SHOMERs capture only: invented people per circle (family / friends / neighbours), placed far outside the map view
CIRCLE_PEOPLE=[("נועה","fam"),("יוסי","fam"),("אבי","fam"),("מיכל","frnd"),("רון","frnd"),("תמר","nbr"),("איתי","nbr"),("שירה","nbr"),("עומר","nbr")]
def state(lang):
    return {"onboarded":True,"lang":lang,"user":{"name":"דנה","phone":"","ageBand":"18_39"},"ageAsked":True,
            "consent":{"share":True,"tos":True,"ts":1,"ver":"2026-07-10-draft"},"_lastVerSeen":"v471","tourDone":True}
INIT="""try{localStorage.setItem('shomerTourDone','1');}catch(e){}
window.open=function(){return null}; try{navigator.vibrate=function(){return true}}catch(e){}"""
SEED="""(arg)=>{ const now=Date.now(); const g=gdState();
 try{ window.popupTurn=function(){return false}; window.tpMaybeShow=function(){}; window.locBarShow=function(){}; }catch(e){}
 try{ document.querySelectorAll('#tp-bar,#nudge-bar,#dyk-bar,#loc-bar').forEach(function(e){e.remove()}); }catch(e){}
 g.pairs=arg.people.map((p,i)=>({id:'g'+i,token:'t'+i,name:p[0],partnerUid:'u'+i,linked:true,pending:false,shareToThem:true,seeThem:true,lat:p[1],lng:p[2],ts:now,live:true}));
 SS.circleMembers=arg.people.map((p,i)=>({id:'m'+i,name:p[0],partnerUid:'u'+i,pairId:'g'+i,cid:(p[3]||'fam'),lat:p[1],lng:p[2],ts:now}));
 try{ FB._peer={}; arg.people.forEach((p,i)=>{ FB._peer['u'+i]={lat:p[1],lng:p[2],ts:now}; }); }catch(e){}
 try{ if(!SS.checkin) SS.checkin={}; SS.checkin.SHOMERs=['m0','m1']; }catch(e){}
 try{ saveStore(); }catch(e){}
 try{ gdRenderMarkers(); }catch(e){ return 'render err '+e.message; }
 try{ if(typeof MAP!=='undefined'&&MAP){ MAP.setView([arg.me[0]-0.0004,arg.me[1]],17,{animate:false}); window._shotView=[arg.me[0]-0.0004,arg.me[1]]; } }catch(e){}
 return 'ok '+g.pairs.length; }"""
async def page(b, lang="he", video=None, people=None, vh=640):
    kw=dict(service_workers="block",viewport={"width":VW[0],"height":vh},device_scale_factor=3,locale="he-IL" if lang=="he" else "en-US",
            geolocation={"latitude":ME[0],"longitude":ME[1],"accuracy":10},permissions=["geolocation"],timezone_id="Asia/Jerusalem")
    if video: kw.update(record_video_dir=video,record_video_size={"width":1080,"height":1920})
    ctx=await b.new_context(**kw); pg=await ctx.new_page()
    async def guard(route):
        u=route.request.url
        if u.startswith("http://127.0.0.1"): return await route.continue_()
        if NOLABELS[0] and ("World_Dark_Gray_Reference" in u or "dark_only_labels" in u): return await route.abort()
        if route.request.method=="GET" and any(k in u for k in ("basemaps.cartocdn","tile","cdnjs.cloudflare.com","unpkg.com","fonts.g")): return await route.continue_()
        if route.request.method=="GET" and any(("//"+h+"/") in u for h in ROUTE_HOSTS): log("route GET",u.split("?")[0]); return await route.continue_()
        BLOCKED[0]+=1
        if route.request.method!="GET":
            BLOCKED[1]+=1; log("blocked write",route.request.method,u.split("?")[0][:160],"type",route.request.resource_type)
        return await route.abort()
    await pg.route("**/*",guard)
    await pg.add_init_script(INIT+"localStorage.setItem('shomer_state_v1', %s);"%json.dumps(json.dumps(state(lang))))
    pg.on("pageerror",lambda e: log("pageerror",str(e)[:200]))
    await pg.goto(BASE,wait_until="load",timeout=60000); await pg.wait_for_timeout(3500)
    try: await pg.evaluate("(l)=>{try{setLang(l)}catch(e){}}",lang)
    except Exception as e: log("setLang",e)
    r=await pg.evaluate(SEED,{"people":people or PEOPLE,"me":list(ME)}); log("seed",r)
    await pg.wait_for_timeout(2500)
    await pg.add_style_tag(content="*:focus,*:focus-visible{outline:none!important}")
    await pg.evaluate("()=>{try{document.activeElement&&document.activeElement.blur()}catch(e){}; [...document.querySelectorAll('body *')].forEach(function(e){ if(e.children.length===0 && (e.textContent||'').trim()==='1.0'){ var cs=getComputedStyle(e); e.style.visibility='hidden'; } });}")
    await pg.evaluate("()=>{document.querySelectorAll('#tp-bar,#nudge-bar,#dyk-bar,#loc-bar').forEach(function(e){e.remove()}); var f=document.getElementById('fb-status'); if(f) f.style.visibility='hidden';}")
    return ctx,pg
async def shot(pg,name):
    try: await pg.evaluate("()=>{try{ if(window._shotView&&typeof MAP!=='undefined'&&MAP){ MAP.setView(window._shotView,window._shotZoom||17,{animate:false}); } }catch(e){}}"); await pg.wait_for_timeout(900)
    except Exception: pass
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
async def _card_log(pg):
    try: log("card",await pg.evaluate("()=>{var d=document.querySelector('.in-sos-dist'); return d?d.textContent:'none'}"))
    except Exception as e: log("card err",e)
async def scene(b,name,js=None,wait=1800,video=False,after=None,people=None,vh=640,lang="he"):
    try:
        ctx,pg=await page(b,lang=lang,people=people,vh=vh)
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
SET="shomers"   # "shomers" = My SHOMERs rows, 2 mutual + 1 waiting for confirmation, legend dismissed (30 Dec); "he2" = alert screens from the launch set; "inc", "he", "en" = older sets
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(args=["--no-sandbox","--disable-dev-shm-usage","--autoplay-policy=no-user-gesture-required"])
        if SET=="en":
            L="en"; P=[("Noa",32.07849,34.77328),("Ben",32.07640,34.77392),("Avi",32.07767,34.77510)]
            INC=[("Noa",32.07849,34.77328),("Ben",32.07866,34.77657),("Avi",32.07767,34.77510)]
            CIR=[("Noa","fam"),("Ben","fam"),("Avi","fam"),("Maya","frnd"),("Ron","frnd"),("Tamar","nbr"),("Eitan","nbr"),("Shira","nbr"),("Omer","nbr")]
            far=[(n,31.30+0.02*i,34.30+0.02*i,c) for i,(n,c) in enumerate(CIR)]
            await scene(b,"e1_map",people=P,lang=L)
            await scene(b,"e2_incoming","()=>{showIncomingSOS('u0','Noa',{lat:32.07849,lng:34.77328,ts:Date.now(),name:'Noa'},0); window._shotView=[32.0805,34.7740]; window._shotZoom=16; return 'ok'}",2500,people=INC,lang=L)
            await scene(b,"e3_shomers","()=>{ var n=Date.now(); (SS.circleMembers||[]).forEach(function(m){ m.registered=true; m.live=true; m.seeThem=true; m.shareTo=true; m.ts=n; }); try{saveStore()}catch(e){} op('sh-circles'); try{renderCircles()}catch(e){} return 'ok'}",2400,people=far,lang=L)
            await scene(b,"e4_cpr_step4","()=>{op('sh-guide'); openGuideTopic('cpr'); setTimeout(function(){try{gdStepGo(3)}catch(e){} try{var e=document.getElementById('gd-sp'); if(e) e.scrollIntoView({block:'start'});}catch(e){}},700); return (typeof gdStepGo)}",3200,people=P,lang=L)
            await scene(b,"e5_lock","()=>{window._pwrOK=true; try{pwrStepOpen()}catch(e){return 'err '+e.message} return 'ok'}",2500,people=far,vh=780,lang=L)
            await scene(b,"e6_countdown","()=>{try{practiceSOS()}catch(e){return 'err '+e.message} setTimeout(function(){try{document.querySelectorAll('#toasts .toast').forEach(function(d){var x=d.querySelector('button'); if(x) x.click();});}catch(e){}},900); return 'ok'}",2300,people=P,lang=L)
        if SET=="shomers":
            VW[0]=412
            # invented people, placed out at sea off the coast (no real address); one waiting invite
            JS="""()=>{ var n=Date.now(); var ms=SS.circleMembers||[]; var g=gdState();
              ms.forEach(function(m,i){ if(i<2){ m.registered=true; m.live=true; m.seeThem=true; m.shareTo=true; m.ts=n; } else { m.awaitConfirm=true; m.registered=true; m.live=false; m.seeThem=false; m.ts=n; } });
              (g.pairs||[]).forEach(function(p,i){ if(i>=2){ p.awaitConfirm=true; p.live=false; p.seeThem=false; } }); try{ delete FB._peer['u2']; }catch(e){} SS.cmLeg={n:3,off:true};
              try{saveStore()}catch(e){} op('sh-circles'); try{renderCircles()}catch(e){}
              return 'ok '+ms.length; }"""
            SCROLL="""()=>{ var r=document.querySelectorAll('#sh-circles .cm-row'); if(!r.length) return 'no rows'; r[r.length-1].scrollIntoView({block:'end'}); var sc=r[0].closest('.sh-body,.sh-scroll,.sheet,.sh'); return 'rows '+r.length; }"""
            for L,ppl,fn in (("he",[("נועה",32.30,33.90,"fam"),("יוסי",32.31,33.91,"fam"),("טל",32.32,33.92,"frnd")],"s_he"),("en",[("Noa",32.30,33.90,"fam"),("Ben",32.31,33.91,"fam"),("Tal",32.32,33.92,"frnd")],"s_en")):
                async def aft(pg,fn=fn,SCROLL=SCROLL):
                    r=await pg.evaluate(SCROLL); log(fn,"scroll",r); await pg.wait_for_timeout(900); await pg.screenshot(path=os.path.join(OUT,fn+"_rows.png")); log("shot",fn+"_rows")
                await scene(b,fn,JS,2400,people=ppl,lang=L,vh=780,after=aft)
        if SET=="inc":
            # Noa up-right of me so the direct line and its label run clear of her; Ben left, Avi lower left; all clear of the SOS button
            NOA=(32.07918,34.77700)
            for L,nm,others,fn in (("he","נועה",(("יוסי",32.07976,34.77207),("אבי",32.07776,34.77250)),"h2_incoming"),("en","Noa",(("Ben",32.07976,34.77207),("Avi",32.07776,34.77250)),"x2_incoming")):
                ppl=[(nm,NOA[0],NOA[1])]+list(others)
                await scene(b,fn,"()=>{showIncomingSOS('u0','%s',{lat:%f,lng:%f,ts:Date.now(),name:'%s'},0); window._shotView=[32.0805,34.7740]; window._shotZoom=16; return 'ok'}"%(nm,NOA[0],NOA[1],nm),2500,people=ppl,lang=L)
        if SET=="he2":
            # 23 Dec: Noa east of me, same height, so her pin and LIVE label sit fully below the alert card; the route runs along the street
            NOA=(32.07770,34.77610)
            ppl=[("נועה",NOA[0],NOA[1]),("יוסי",32.07840,34.77207),("אבי",32.07676,34.77250)]   # all three pins and labels below the card
            await scene(b,"h2_incoming","()=>{showIncomingSOS('u0','נועה',{lat:%f,lng:%f,ts:Date.now(),name:'נועה'},0); window._shotView=[32.0805,34.7740]; window._shotZoom=16; return 'ok'}"%(NOA[0],NOA[1]),9000,people=ppl,lang="he",after=_card_log)
            ppl=[("Noa",NOA[0],NOA[1]),("Ben",32.07840,34.77207),("Avi",32.07676,34.77250)]
            await scene(b,"x2_incoming","()=>{showIncomingSOS('u0','Noa',{lat:%f,lng:%f,ts:Date.now(),name:'Noa'},0); window._shotView=[32.0805,34.7740]; window._shotZoom=16; return 'ok'}"%(NOA[0],NOA[1]),9000,people=ppl,lang="en",after=_card_log)
        log("blocked requests",BLOCKED[0],"of them writes",BLOCKED[1])
        await b.close()
asyncio.run(main())
