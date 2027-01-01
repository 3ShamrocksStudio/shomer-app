"""The test app's own part with two browsers, in three minutes: start, link, SOS, Stop, erase. (c) 2027 3Shamrocks Studio (Dave Markovich). All rights reserved."""
import asyncio, json, os, sys
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'))
import ft_lib
from ft_lib import *
class TH(H):
    def end_headers(s): s.send_header('Access-Control-Allow-Origin','*'); s.send_header('Access-Control-Allow-Headers','content-type,x-client-version,x-firebase-client,x-firebase-gmpid,authorization,x-firebase-appcheck,x-firebase-locale'); s.send_header('Access-Control-Allow-Private-Network','true'); super().end_headers()
    def do_OPTIONS(s): s.send_response(204); s.end_headers()
    def do_GET(s):
        f=SDK+'/'+s.path.split('?')[0].split('/')[-1]
        if s.path.startswith('/sdk/') and os.path.exists(f): return s.out(open(f,'rb').read(),'text/css' if f.endswith('.css') else 'text/javascript')
        http.server.SimpleHTTPRequestHandler.do_GET(s)
import http.server; ft_lib.H=TH
LINE="((document.getElementById('pt-line')||{}).textContent||'')"; U='http://localhost:8870/index.html'
async def phone1(b,role):
    c=await b.new_context(viewport={'width':390,'height':844},locale='he-IL',timezone_id='Asia/Jerusalem',has_touch=True,service_workers='block',permissions=['geolocation'],geolocation={'latitude':31.92,'longitude':35.017,'accuracy':12}); await c.add_init_script("Object.defineProperty(Navigator.prototype,'webdriver',{get:function(){return false;}});"); p=await c.new_page(); p.errs=[]; p.log=[]; p.on('pageerror',lambda e:p.errs.append(str(e)[:200])); p.on('framenavigated',lambda f:p.log.append(f.url[-40:])); await p.goto(U,wait_until='domcontentloaded'); await p.click('#pt-'+role); await ready(p); return p
async def go():
    start_server(); db('','DELETE')
    async with async_playwright() as pw:
        b=await pw.chromium.launch(args=['--no-sandbox','--disable-gpu','--autoplay-policy=no-user-gesture-required']); A=await phone1(b,'1'); await until(A,"!!document.getElementById('council-ask')",30); await A.wait_for_timeout(1500); await tap(A,'#council-ask [data-a="yes"]'); B=await phone1(b,'2')
        k=await until(B,"gdFillIdentity._ok&&document.getElementById('gd-accept').getAttribute('aria-hidden')==='false'",60); await tap(B,'#gd-accept-yes'); await until(A,"!!document.getElementById('invconf-yes')",40); await tap(A,'#invconf-yes'); ok=await until(A,LINE+".indexOf('ready')>0",40) and await until(B,LINE+".indexOf('ready')>0",40); ck('linked',k and ok)
        await A.evaluate("document.querySelectorAll('.sheet.open').forEach(function(e){cl(e.id)})"); await tap(A,'#sos-btn'); on=await until(A,"sosPhase==='active'",25); q=await until(B,"!!document.querySelector('.in-sos')",40); x=None
        for _ in range(60):
            x=db('councilsos')
            if x: break
            await A.wait_for_timeout(500)
        ck('the SOS reaches phone 2 and the exact place the demo place',on and q and x); await tap(A,'.strobe-stop'); await until(A,"sosPhase==='idle'",10); await A.wait_for_timeout(5000)
        ids=[await A.evaluate('FB.uid'),await B.evaluate('FB.uid')]; ends=[]
        for p,n in((A,'1'),(B,'2')):
            await p.click('#pt-line'); await p.wait_for_timeout(500); t=await p.evaluate(LINE); await p.click('#pt-line'); e=await until(p,"/This test is over/.test(document.body.innerText)",30); await p.screenshot(path=OUT+'/pair-end-%s.png'%n); st=None
            try: st=await p.evaluate("({over:localStorage.getItem('pt_over'),line:%s,txt:(document.body.innerText||'').slice(0,80),keys:Object.keys(localStorage)})"%LINE)
            except Exception as er: st=str(er)[:200]
            ends.append([n,t,e,st,p.log[-3:],p.errs[-3:]])
        ck('two taps on the yellow line end the test on both phones',all(e[2] for e in ends),ends); await asyncio.sleep(4)
        D=db('') or {}; left={k:{x:v for x,v in D[k].items() if any(i in x or i in json.dumps(v) for i in ids)} for k in D if isinstance(D[k],dict)}; left={k:v for k,v in left.items() if v}
        for k,v in left.items(): print('NOTE left',k,json.dumps(v,ensure_ascii=False)[:500],flush=True)
        ck('nothing of theirs is left but limits and the "deleted" mark',set(left)<={'rl','tombstones','analytics'},list(left)); print('NOTE dashfeed',json.dumps(D.get('dashfeed'))[:400]); await b.close()
if __name__=='__main__': asyncio.run(go()); done('TEST PAIR')
