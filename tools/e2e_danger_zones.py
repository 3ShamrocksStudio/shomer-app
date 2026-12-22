"""v452 E2E: danger zones. Entry card + beep/buzz once per 10 min, exit closes it, never during onboarding
or typing, Settings toggle OFF by default, test mode sends nothing, opt-in contact alert rides ONLY on
presence/<uid>.dz (never dashfeed), contact-side card with call / police script / SOS alarm. HE/EN/AR, 390px.
All network beyond 127.0.0.1 is blocked."""
import asyncio, json, sys
import os,sys; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'.')); import _offline   # no test reaches the live service
from playwright.async_api import async_playwright

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8899/shomer.html"
OUT = sys.argv[2] if len(sys.argv) > 2 else "/mnt/user-data/outputs/shomer-dz-452"
fails = 0
def chk(name, ok, extra=None):
    global fails
    if not ok: fails += 1
    print(("PASS " if ok else "FAIL ") + name + ("" if extra is None else "  " + json.dumps(extra, ensure_ascii=False)[:400]))

RAMALLAH = {"latitude": 31.9038, "longitude": 35.2034, "accuracy": 15}
MODIIN = {"latitude": 31.8980, "longitude": 35.0104, "accuracy": 15}
INIT = """
try{ localStorage.setItem('shomerTourDone','1'); }catch(e){}
window.__vib=[]; try{ navigator.vibrate=function(p){ window.__vib.push(p); return true; }; }catch(e){}
window.__tel=[]; window.__open=[]; window.open=function(u){ window.__open.push(u); return null; };
"""
def state(lang, onboarded=True, tell=False):
    return {"onboarded": onboarded, "lang": lang, "user": {"name": "Dana", "phone": "", "ageBand": "18_39"}, "ageAsked": True,
            "consent": {"share": True, "tos": True, "ts": 1, "ver": "2026-07-10-draft"}, "_lastVerSeen": "v452", "tourDone": True,
            "settings": {"dzTell": tell} if tell else {}}

async def page(b, lang, st, geo=MODIIN):
    ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, locale={"he":"he-IL","en":"en-US","ar":"ar"}[lang],
                              geolocation=geo, permissions=["geolocation"])
    pg = await ctx.new_page()
    async def guard(route):
        u = route.request.url
        if not u.startswith("http://127.0.0.1"):
            if route.request.method == "GET" and ("cdnjs.cloudflare.com" in u or "unpkg" in u or "tile" in u or "fonts.g" in u): return await route.continue_()
            return await route.abort()
        return await route.continue_()
    await pg.route("**/*", guard)
    await pg.add_init_script(INIT + "if(!localStorage.getItem('shomer_state_v1')) localStorage.setItem('shomer_state_v1', %s);" % json.dumps(json.dumps(st)))
    await pg.goto(BASE + "?t=" + lang, wait_until="load", timeout=60000)
    await pg.wait_for_timeout(3000)
    await pg.evaluate("(l)=>{ try{ setLang(l); }catch(e){} }", lang)
    await pg.wait_for_function("() => window.DZ && DZ.loaded", timeout=15000)
    return ctx, pg

FAKE_FB = """() => { window.__w=[]; window.__pres=[];
  FB.ready=true; FB.uid='me'; FB._authReady=true;
  FB.db={ref:function(p){ return {set:function(v){ window.__pres.push([p,JSON.parse(JSON.stringify(v))]); return Promise.resolve(); }, push:function(v){ window.__w.push(['push',p,v]); return Promise.resolve(); },
     onDisconnect:function(){ return {remove:function(){}}; }, on:function(){}, off:function(){}, once:function(){ return Promise.resolve({val:function(){return null;}}); }}; }};
  window.fbRestWrite=function(m,p,v){ window.__w.push([m,p,v]); return Promise.resolve(true); };
  var g=gdState(); g.pairs=[{id:'g1',token:'t1',name:'Friend',partnerUid:'u2',linked:true,pending:false,shareToThem:true,seeThem:true}];
  SS.circleMembers=[{id:'m1',name:'Friend',partnerUid:'u2',pairId:'g1',phoneCanon:'972541234567',cid:'c1'}];
}"""

async def run(b, lang):
    t = f"[{lang}]"
    # A. settings: OFF by default, rows present
    ctx, pg = await page(b, lang, state(lang))
    s = await pg.evaluate("""() => { const t=document.getElementById('dz-tell-tog'); return {exists: !!t, on: t&&t.classList.contains('on'), aria: t&&t.getAttribute('aria-checked'), stored: !!(SS.settings&&SS.settings.dzTell),
       label: t&&t.closest('.set-row').querySelector('.sr-nm').textContent, test: [...document.querySelectorAll('#sh-set .sr-nm')].some(e=>/בדיקת אזהרת|Test the danger|تجربة تحذير/.test(e.textContent)) }; }""")
    chk(f"{t} settings toggle exists and is OFF by default", s["exists"] and not s["on"] and s["aria"] == "false" and not s["stored"], s)
    chk(f"{t} settings test row exists", s["test"], s)
    # B. test mode: card + beep/buzz, nothing sent
    await pg.evaluate(FAKE_FB)
    await pg.evaluate("() => dzTest()"); await pg.wait_for_timeout(800)
    c = await pg.evaluate("""() => { const c=document.getElementById('dz-card'); return {card: !!c, txt: c&&c.innerText, btns: c?c.querySelectorAll('.ga-btn').length:0, vib: window.__vib.length, w: window.__w.length}; }""")
    chk(f"{t} test mode: card with 3 actions, buzz, nothing sent", c["card"] and c["btns"] == 3 and c["vib"] == 1 and c["w"] == 0, c)
    await pg.screenshot(path=f"{OUT}/{lang}-1-test-card.png")
    await pg.click("#dz-card [data-a=police]"); await pg.click("#dz-card [data-a=out]"); await pg.wait_for_timeout(400)
    c2 = await pg.evaluate("() => ({open: window.__open.length, w: window.__w.length, sos: (typeof sosPhase!=='undefined'?sosPhase:'?')})")
    chk(f"{t} test mode: police/out do not dial or navigate", c2["open"] == 0 and c2["w"] == 0, c2)
    await pg.click("#dz-card .ga-x"); await ctx.close()

    # C. real entry, contacts OFF: card, one buzz, no writes; exit closes; re-entry inside 10 min = no second buzz
    ctx, pg = await page(b, lang, state(lang))
    await pg.evaluate(FAKE_FB)
    await ctx.set_geolocation(RAMALLAH); await pg.wait_for_timeout(300)
    await pg.evaluate("() => { userLat=31.9038; userLng=35.2034; dzCheck(15); }"); await pg.wait_for_timeout(600)
    c = await pg.evaluate("""() => { const c=document.getElementById('dz-card'); return {card: !!c, head: c&&c.querySelector('.ga-hd b').textContent, vib: window.__vib.length, w: window.__w.filter(x=>x[1]==='alarms').length,
        dz: window.__pres.filter(p=>p[1]&&p[1].dz).length, cur: DZ.cur&&DZ.cur.id}; }""")
    want = {"he": "שימו לב: נכנסתם לשטח A. הכניסה לישראלים אסורה ומסוכנת.", "en": "Heads up: you have entered Area A.", "ar": "انتبهوا: دخلتم المنطقة (أ)."}[lang]
    chk(f"{t} entering Area A (Ramallah): card + one buzz, contacts OFF = nothing sent", c["card"] and want in c["head"] and c["vib"] == 1 and c["w"] == 0 and c["dz"] == 0 and c["cur"] == "wb-area-a", c)
    await pg.screenshot(path=f"{OUT}/{lang}-2-entry-card.png")
    await pg.click("#dz-card [data-a=out]"); await pg.wait_for_timeout(300)
    o = await pg.evaluate("() => window.__open.slice(-1)[0]||''")
    chk(f"{t} 'get me out' opens directions to the last safe point", "google.com/maps/dir" in o and "destination=31.89" in o, o)
    await pg.evaluate("() => { userLat=31.8980; userLng=35.0104; dzCheck(15); }"); await pg.wait_for_timeout(300)
    x = await pg.evaluate("() => ({card: !!document.getElementById('dz-card'), cur: DZ.cur})")
    chk(f"{t} leaving the zone closes the card", not x["card"] and x["cur"] is None, x)
    await pg.evaluate("() => { userLat=31.9038; userLng=35.2034; dzCheck(15); }"); await pg.wait_for_timeout(500)
    r = await pg.evaluate("() => ({card: !!document.getElementById('dz-card'), vib: window.__vib.length})")
    chk(f"{t} re-entry inside 10 min: card again, no second beep/buzz", r["card"] and r["vib"] == 1, r)
    # edge jitter: a point just outside does NOT count as an exit
    await ctx.close()

    # D. never during onboarding / typing
    ctx, pg = await page(b, lang, state(lang, onboarded=False))
    await pg.evaluate("() => { userLat=31.9038; userLng=35.2034; dzCheck(15); }"); await pg.wait_for_timeout(700)
    d = await pg.evaluate("() => ({card: !!document.getElementById('dz-card'), vib: window.__vib.length})")
    chk(f"{t} onboarding: no card, no beep", not d["card"] and d["vib"] == 0, d)
    await ctx.close()
    ctx, pg = await page(b, lang, state(lang))
    await pg.evaluate("() => { const i=document.createElement('input'); i.id='__ti'; document.body.appendChild(i); i.focus(); userLat=31.9038; userLng=35.2034; dzCheck(15); }")
    await pg.wait_for_timeout(1500)
    d1 = await pg.evaluate("() => ({card: !!document.getElementById('dz-card'), vib: window.__vib.length})")
    await pg.evaluate("() => { document.getElementById('__ti').blur(); POPQ.typedAt=0; }"); await pg.wait_for_timeout(3800)
    d2 = await pg.evaluate("() => ({card: !!document.getElementById('dz-card'), vib: window.__vib.length})")
    chk(f"{t} typing: held while typing, shown after", (not d1["card"]) and d1["vib"] == 0 and d2["card"] and d2["vib"] == 1, [d1, d2])
    await ctx.close()

    # E. contacts ON: push to linked SHOMER, position only on presence/me.dz, never dashfeed; exit stops it
    ctx, pg = await page(b, lang, state(lang, tell=True))
    await pg.evaluate(FAKE_FB)
    on = await pg.evaluate("() => document.getElementById('dz-tell-tog').classList.contains('on')")
    await pg.evaluate("() => { userLat=31.9038; userLng=35.2034; dzCheck(15); }"); await pg.wait_for_timeout(800)
    e = await pg.evaluate("""() => { const al=window.__w.filter(x=>x[1]==='alarms'); const pres=window.__pres.filter(p=>p[0]==='presence/me'&&p[1].dz);
        const leak=window.__pres.filter(p=>p[0].indexOf('presence/')!==0 && JSON.stringify(p[1]).indexOf('"dz"')>=0).length + window.__w.filter(x=>x[1]!=='alarms'&&JSON.stringify(x[2]||{}).indexOf('"dz"')>=0).length;
        return {alarms: al.map(a=>({to:a[2].toUid, tag:a[2].tag, body:a[2].body})), dz: pres.length?pres[pres.length-1][1].dz:null, leak: leak, share: !!DZ.share}; }""")
    dz = e["dz"] or {}
    chk(f"{t} contacts ON: one push to the linked SHOMER only", on and len(e["alarms"]) == 1 and e["alarms"][0]["to"] == "u2" and e["alarms"][0]["tag"] == "dz", e)
    chk(f"{t} contacts ON: live position on presence/me.dz with a 2 h expiry, nothing in any other path",
        dz.get("lat") is not None and dz.get("until", 0) - dz.get("since", 0) == 7200000 and e["leak"] == 0, e)
    await pg.evaluate("() => { userLat=31.8980; userLng=35.0104; dzCheck(15); }"); await pg.wait_for_timeout(500)
    f = await pg.evaluate("() => { const last=window.__pres.filter(p=>p[0]==='presence/me').slice(-1)[0]; return {share: !!DZ.share, lastHasDz: !!(last&&last[1].dz), alarms: window.__w.filter(x=>x[1]==='alarms').length}; }")
    chk(f"{t} contacts ON: leaving stops sharing (dz removed) and tells them once", not f["share"] and not f["lastHasDz"] and f["alarms"] == 2, f)
    await ctx.close()

    # F. contact side
    ctx, pg = await page(b, lang, state(lang))
    await pg.evaluate(FAKE_FB)
    await pg.evaluate("() => { const n=Date.now(); dzPeerCheck({u2:{lat:31.9,lng:35.2,ts:n,dz:{z:'wb-area-a',since:n-1000,until:n+3600000,ts:n,lat:31.9038,lng:35.2034}}}); }")
    await pg.wait_for_timeout(600)
    g = await pg.evaluate("""() => { const c=document.getElementById('dz-peer'); return {card: !!c, head: c&&c.querySelector('.ga-hd b').textContent, where: c&&c.querySelector('.dz-where').textContent,
        acts: c?[...c.querySelectorAll('[data-a]')].map(b=>b.getAttribute('data-a')):[]}; }""")
    chk(f"{t} contact side: card with name, zone, live location and actions", g["card"] and "Friend" in g["head"] and g["where"] == "31.9038, 35.2034" and g["acts"] == ["call", "police", "sos", "map"], g)
    await pg.click("#dz-peer [data-a=police]"); await pg.wait_for_timeout(300)
    sc = await pg.evaluate("() => { const s=document.querySelector('#dz-peer .dz-txt'); return s&&s.textContent; }")
    chk(f"{t} contact side: police script shows name, zone and location", bool(sc) and "Friend" in sc and "31.90380, 35.20340" in sc, sc)
    await pg.screenshot(path=f"{OUT}/{lang}-3-contact-card.png")
    # unlinked uid is ignored; stale record is ignored
    await pg.evaluate("() => { dzPeerClose(); const n=Date.now(); dzPeerCheck({zz:{dz:{z:'wb-area-a',since:1,until:n+3600000,ts:n,lat:1,lng:1}}, u2:{dz:{z:'wb-area-a',since:5,until:n-1,ts:n,lat:1,lng:1}}}); }")
    await pg.wait_for_timeout(400)
    h = await pg.evaluate("() => !!document.getElementById('dz-peer')")
    chk(f"{t} contact side: ignores non-linked people and expired records", not h, h)
    await ctx.close()

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for lang in ["he", "en", "ar"]:
            await run(b, lang)
        await b.close()
    print("FAILS", fails)
    sys.exit(1 if fails else 0)
asyncio.run(main())
