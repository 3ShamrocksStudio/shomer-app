# CPR share page test: simulated iPhone (WebKit) and Android (Chromium). Local server only; every outside request refused.
import json, sys, asyncio
from playwright.async_api import async_playwright
OUT='out'; R={}
async def run(p, name, btype, dev, extra={}):
    b=await getattr(p,btype).launch()
    ctx=await b.new_context(**p.devices[dev], locale='he-IL', **extra)
    ext=[]
    async def route(r):
        u=r.request.url
        if u.startswith('http://127.0.0.1:8899/'): await r.continue_()
        else: ext.append(u); await r.abort()
    await ctx.route('**/*', route)
    pg=await ctx.new_page(); errs=[]
    pg.on('pageerror', lambda e: errs.append(str(e)))
    await pg.goto('http://127.0.0.1:8899/page/index.html'); await pg.wait_for_timeout(1500)
    res={'external_requests':ext}
    res['overflow']=await pg.evaluate('document.documentElement.scrollWidth>document.documentElement.clientWidth')
    await pg.screenshot(path=f'{OUT}/{name}_top.png')
    await pg.screenshot(path=f'{OUT}/{name}_full.png', full_page=True)
    for i in range(9):
        await pg.evaluate(f'go({i})'); await pg.wait_for_timeout(500)
        await pg.locator('#gd-sp').screenshot(path=f'{OUT}/{name}_step{i+1}.png')
    await pg.evaluate('go(3)')
    # beat with sound
    await pg.click('#cpr-btn'); await pg.wait_for_timeout(3300)
    res['beat']=await pg.evaluate('({on:CPR.on,n:CPR.n,state:CPR.ctx&&CPR.ctx.state,label:document.getElementById("cpr-lbl").textContent,stat:document.getElementById("cpr-stat").textContent,audioSession:!!navigator.audioSession})')
    await pg.screenshot(path=f'{OUT}/{name}_beat.png')
    await pg.click('#cpr-btn'); await pg.wait_for_timeout(300)
    res['stopped']=await pg.evaluate('CPR.on===false')
    res['errors']=errs
    await b.close(); return res
async def run_silent(p, name, btype, dev):
    # phone keeps sound locked (silent switch on old iPhone, or audio blocked): the page must say so and never fake a silent beat
    b=await getattr(p,btype).launch(); ctx=await b.new_context(**p.devices[dev], locale='he-IL')
    await ctx.add_init_script("""(function(){var A=window.AudioContext||window.webkitAudioContext; function F(){var c=new A(); Object.defineProperty(c,'state',{get:function(){return 'suspended';}}); c.resume=function(){return Promise.resolve();}; return c;} window.AudioContext=F; window.webkitAudioContext=F;})();""")
    await ctx.route('**/*', lambda r: r.continue_() if r.request.url.startswith('http://127.0.0.1:8899/') else r.abort())
    pg=await ctx.new_page(); await pg.goto('http://127.0.0.1:8899/page/index.html'); await pg.wait_for_timeout(1200)
    await pg.click('#cpr-btn'); await pg.wait_for_timeout(1200)
    res=await pg.evaluate('({on:CPR.on,msg:document.getElementById("cpr-off").hidden?"":document.getElementById("cpr-off").textContent})')
    await pg.locator('#cpr-m').screenshot(path=f'{OUT}/{name}_silent.png'); await b.close(); return res
async def main():
    async with async_playwright() as p:
        R['iphone']=await run(p,'iphone','webkit','iPhone 13')
        R['android']=await run(p,'android','chromium','Pixel 7')
        R['iphone_reduced_motion']=await run(p,'iphone_rm','webkit','iPhone 13',{'reduced_motion':'reduce'})
        R['iphone_small']=await run(p,'iphone_se','webkit','iPhone SE')
        R['iphone_silent']=await run_silent(p,'iphone','webkit','iPhone 13')
        R['android_silent']=await run_silent(p,'android','chromium','Pixel 7')
    json.dump(R,open(f'{OUT}/results.json','w'),ensure_ascii=False,indent=1); print(json.dumps(R,ensure_ascii=False,indent=1))
asyncio.run(main())
