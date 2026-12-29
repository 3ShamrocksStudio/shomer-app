"""Test only: the Command page with the changed lines, phone and computer width. (c) 2026 3Shamrocks Studio (Dave Markovich)."""
import asyncio, base64, functools, http.server, io, threading
from PIL import Image
from playwright.async_api import async_playwright
h=functools.partial(http.server.SimpleHTTPRequestHandler,directory='site'); s=http.server.ThreadingHTTPServer(('127.0.0.1',8890),h); threading.Thread(target=s.serve_forever,daemon=True).start()
SPOTS={'start':'קובעים יחד','step1':'אחרי תרגול קצר','pocket':'מתרגלים פעם אחת','faq':'10 קילומטרים'}
async def m():
    async with async_playwright() as p:
        b=await p.chromium.launch()
        for w,hh in ((390,844),(1366,900)):
            c=await b.new_context(viewport={'width':w,'height':hh},locale='he-IL'); g=await c.new_page(); errs=[]
            g.on('pageerror',lambda e:errs.append(str(e)[:120]))
            await g.route('**/*',lambda r:r.continue_() if any(x in r.request.url for x in ('127.0.0.1','fonts.g','typekit')) else r.abort())
            await g.goto('http://127.0.0.1:8890/shomer-command/',wait_until='load'); await g.wait_for_timeout(2500)
            await g.evaluate("document.querySelectorAll('details').forEach(d=>d.open=true)")
            print(w,'sideways scroll',await g.evaluate('document.documentElement.scrollWidth>innerWidth'),'errors',errs,flush=True)
            for k,t in SPOTS.items():
                l=g.locator('p,span',has_text=t).last; await l.evaluate("e=>e.scrollIntoView({block:'center'})"); await g.wait_for_timeout(900)
                x=await l.evaluate("e=>{const r=e.getBoundingClientRect();return [e.innerText.trim().slice(0,200),Math.round(r.left),Math.round(r.right),e.scrollWidth>e.clientWidth+1&&getComputedStyle(e).display!='inline']}")
                print(w,k,x,flush=True)
                im=Image.open(io.BytesIO(await g.screenshot())).convert('RGB')
                if w>900: im.thumbnail((900,700))
                f=io.BytesIO(); im.save(f,'JPEG',quality=62); print('PIC',f'{w}-{k}',base64.b64encode(f.getvalue()).decode(),flush=True)
asyncio.run(m())
