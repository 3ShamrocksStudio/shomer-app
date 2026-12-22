# The changed first-aid cards at phone size, every step, three languages, as one picture per language. Network blocked. (c) 2026 3Shamrocks Studio.
import asyncio, sys, io, json
sys.path.insert(0,'tools')
from e2e_practice_harness import *
from PIL import Image
async def m():
    serve('.',8860); bad=0
    for L in ('he','en','ar'):
        async with async_playwright() as pw:
            b=await launch(pw); p=await page(b,'http://127.0.0.1:8860/shomer.html',L,state(L),); E=p.evaluate; await E("localStorage.setItem('shomerTourDone','1')"); await p.wait_for_timeout(4500)
            await E("SS.ageAsked=true; try{ageAskHide()}catch(e){}; try{popupClearLow()}catch(e){}; document.querySelectorAll('#vol-test,.tour-ov').forEach(e=>e.remove())")
            rows=[]
            await E("openGuide()"); await p.wait_for_timeout(700)
            for t in ('call','ptsd','choke','burn'):
                await E(f"openGuideTopic('{t}')"); await p.wait_for_timeout(900); await E("try{ageAskHide()}catch(e){}; try{gdAutoStop()}catch(e){}")
                n=await E("GD_SP.id==='%s'?GD_SP.n:0"%t); ims=[Image.open(io.BytesIO(await p.screenshot()))]
                for i in range(n):
                    await E(f"gdStepGo({i})"); await E("try{gdAutoStop()}catch(e){}"); await p.wait_for_timeout(350)
                    e=await p.query_selector('#gd-sp'); 
                    try: ims.append(Image.open(io.BytesIO(await e.screenshot(timeout=5000))))
                    except Exception as x: print('shot',t,i,str(x)[:80])
                r=await E("(function(){var d=document.getElementById('guide-detail');var im=[...d.querySelectorAll('img')];return {w:d.scrollWidth<=d.clientWidth+1,broken:im.filter(i=>i.complete&&!i.naturalWidth).map(i=>i.src),svgimg:d.querySelectorAll('svg image').length}})()")
                ok=n>0 and r['w'] and not r['broken']; bad+=not ok; print('PASS' if ok else 'FAIL',L,t,'steps',n,json.dumps(r),flush=True); rows.append(ims)
            print(L,'page errors',p.errs[:3]); W=300
            rs=[[im.convert('RGB').resize((W,int(im.height*W/im.width))) for im in r] for r in rows]
            for k,r in enumerate(rs):
                sm=r[1:]; h=max([x.height for x in sm]+[1]); c=5; R=(len(sm)+c-1)//c; H=max(R*(h+6),r[0].height); S=Image.new('RGB',((c+1)*(W+6),H),'#444'); S.paste(r[0],(0,0))
                for j,x in enumerate(sm): S.paste(x,((1+j%c)*(W+6),(j//c)*(h+6)))
                S.save(f"shots/card-{L}-{('call','ptsd','choke','burn')[k]}.png")
            await b.close()
    sys.exit(bad>0)
asyncio.run(m())
