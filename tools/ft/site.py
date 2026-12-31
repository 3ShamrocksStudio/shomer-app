"""The Command page, its guided demo, the order form and the welcome page: links, form, every step, texts. Nothing is sent: the request service is played here.
Usage: FT_SITE=<studio site folder> python3 tools/ft/site.py desk|phone     (c) 2026 3Shamrocks Studio (Dave Markovich). All rights reserved."""
import asyncio, collections, http.server, json, os, re, sys, threading
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)),'..')); import _offline
from playwright.async_api import async_playwright
ROOT=os.path.abspath(os.environ['FT_SITE']); SDK=os.environ.get('FT_SDK','/tmp/sdk'); OUT=os.environ.get('FT_OUT','out'); os.makedirs(OUT,exist_ok=True); W=sys.argv[1]; SIZE={'desk':(1366,768),'phone':(390,844)}[W]
HERE=os.path.dirname(os.path.abspath(__file__)); AUDIT=open(HERE+'/audit.js',encoding='utf8').read(); AXE=open(SDK+'/axe.min.js',encoding='utf8').read(); R=[]
def ck(n,ok,x=None): R.append((n,bool(ok))); print(('PASS ' if ok else 'FAIL ')+n+('' if x is None or ok else '  '+json.dumps(x,ensure_ascii=False)[:500]),flush=True)
def note(n,x=None): print('NOTE '+n+('' if x is None else '  '+json.dumps(x,ensure_ascii=False)[:600]),flush=True)
class H(http.server.SimpleHTTPRequestHandler):
    def __init__(s,*a,**k): super().__init__(*a,directory=ROOT,**k)
    def log_message(s,*a): pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',8891),H); threading.Thread(target=srv.serve_forever,daemon=True).start(); U='http://127.0.0.1:8891/shomer-command/'
async def pg(b,path,mode='ok'):
    c=await b.new_context(viewport={'width':SIZE[0],'height':SIZE[1]},locale='he-IL',timezone_id='Asia/Jerusalem',service_workers='block'); p=await c.new_page(); p.errs=[]; p.miss=[]; p.posts=[]; p.mode=mode
    p.on('pageerror',lambda e:p.errs.append(str(e)[:240])); p.on('response',lambda r:p.miss.append(r.url) if r.status>=400 and '127.0.0.1' in r.url and 'favicon' not in r.url else None)
    async def g(r):
        u=r.request.url
        if 'supabase.co' in u:
            if r.request.method=='OPTIONS': return await r.fulfill(status=204,headers={'Access-Control-Allow-Origin':'*','Access-Control-Allow-Headers':'*','Access-Control-Allow-Methods':'*'})
            p.posts.append([u.split('/')[-1],r.request.post_data])
            if p.mode=='down': return await r.abort('internetdisconnected')
            return await r.fulfill(status=200 if p.mode=='ok' else 500,content_type='application/json',headers={'Access-Control-Allow-Origin':'*'},body='{"ok":true}' if p.mode=='ok' else '{"message":"x"}')
        if 'cdnjs.cloudflare.com' in u:
            f=SDK+'/'+u.split('?')[0].split('/')[-1]; return await (r.fulfill(path=f,content_type='text/css' if f.endswith('.css') else 'text/javascript',headers={'Access-Control-Allow-Origin':'*'}) if os.path.exists(f) else r.abort())
        if 'supabase-js' in u: return await r.fulfill(status=200,content_type='text/javascript',headers={'Access-Control-Allow-Origin':'*'},body="window.supabase={createClient:function(){return {auth:{getUser:async function(){return {data:{user:null}}}}}}};")
        if 'firebaseio.com' in u: return await r.fulfill(status=200,content_type='application/json',headers={'Access-Control-Allow-Origin':'*'},body='null')
        if u.startswith(('http://127.0.0.1:8891/','data:','blob:')): return await r.continue_()
        await r.abort()
    await c.route('**/*',g); await p.add_init_script("if(window===top){window.__open=[]; window.open=function(u){__open.push(String(u));return {};};} window.print=function(){top.__printed=1;};"+AUDIT); await p.goto(U+path,wait_until='load'); await p.wait_for_timeout(900); return p
async def shot(p,n): 
    try: await p.screenshot(path=f'{OUT}/site-{W}-{n}.png',timeout=9000)
    except Exception as e: note('no picture '+n,str(e)[:90])
async def look(p,n):
    x=await p.evaluate("(l)=>__ft.audit(document.body,l)",'he')
    for k in x[:25]: note('site text/size '+n,k)
    try:
        await p.evaluate(AXE)
        for k in await p.evaluate("""async()=>{var r=await axe.run(document,{runOnly:['color-contrast','button-name','link-name','label','select-name','image-alt']}); return [].concat.apply([],r.violations.map(function(v){return v.nodes.slice(0,12).map(function(n){return [v.id,n.target.join(' ').slice(0,90),(n.any[0]&&n.any[0].message||'').slice(0,120)]})}))}"""): note('site reader/contrast '+n,k)
    except Exception as e: note('axe '+n,str(e)[:100])
async def links(b):
    done={}
    for path in ('','demo/','checkout/','checkout/?plan=council','terms/','welcome/'):
        p=await pg(b,path); ck('page opens: '+(path or 'Command'),not p.errs and not p.miss,[p.errs,p.miss])
        w=await p.evaluate("document.documentElement.scrollWidth-innerWidth"); ck('no sideways scroll: '+(path or 'Command'),w<=1,w)
        L=await p.evaluate("Array.from(document.querySelectorAll('a[href]')).map(function(a){return [a.getAttribute('href'),a.href,(a.textContent||'').trim().slice(0,40)]})"); await shot(p,'page-'+re.sub(r'\W+','-',path or 'command')); await look(p,path or 'Command')
        for h,full,t in L:
            if h.startswith('#'):
                if len(h)>1 and not await p.evaluate("(i)=>!!document.getElementById(i)",h[1:]): ck(f'link goes somewhere: {path} {h}',False,t)
            elif full.startswith('http://127.0.0.1:8891/'):
                q=full.split('#')[0].split('?')[0]; f=q.replace('http://127.0.0.1:8891/',ROOT+'/'); f=f+'index.html' if f.endswith('/') else f
                ok=os.path.exists(f) or os.path.exists(f+'/index.html'); done[q]=ok
                if ok and '#' in full and full.split('#')[1]: 
                    ok2=('id="%s"'%full.split('#')[1]) in open(f if os.path.isfile(f) else f+'/index.html',encoding='utf8').read(); 
                    if not ok2: ck(f'link to a part that exists: {path} {h}',False,t)
            else: done[full]='outside'
        await p.context.close()
    bad=[k for k,v in done.items() if v is False]; ck('every link inside the site leads to a page',not bad,bad); note('outside links, to check by hand',[k for k,v in done.items() if v=='outside'])
async def form(b):
    p=await pg(b,''); M="document.getElementById('a-msg').textContent"; m0=await p.evaluate(M)
    await p.evaluate("document.getElementById('a-go').scrollIntoView({block:'center'})"); await p.click('#a-go'); await p.wait_for_timeout(400); m=await p.evaluate(M); ck('request form, empty: says what is missing',m!=m0 and not any(x[0]=='command_intake_submit' for x in p.posts),m)
    await p.fill('#a-name','בדיקה'); await p.fill('#a-org','יישוב בדיקה'); await p.fill('#a-email','not-an-address'); await p.click('#a-go'); await p.wait_for_timeout(400); ck('request form, wrong address: stops',not any(x[0]=='command_intake_submit' for x in p.posts),await p.evaluate(M)); note('wrong address message',await p.evaluate(M)); await shot(p,'form-wrong')
    await p.fill('#a-email','test@example.org'); p.mode='down'; await p.click('#a-go'); await p.wait_for_timeout(2500); m=await p.evaluate(M); ck('request form, no connection: says so and can be sent again',re.search('לא נשלח|לא הצל|שוב|מייל',m) and not await p.evaluate("document.getElementById('a-go').disabled"),m); note('no connection message',m); await shot(p,'form-down')
    p.mode='ok'; await p.click('#a-go'); await p.wait_for_timeout(1500); n=[x for x in p.posts if x[0]=='command_intake_submit']; ck('request form: sent once after that, and says so',len(n)>=1,[len(n),await p.evaluate("document.getElementById('ask').innerText.slice(0,200)")]); note('after sending',await p.evaluate("(document.getElementById('ask')||document.body).innerText.slice(0,240)")); await shot(p,'form-sent'); ck('request form: no page errors',not p.errs,p.errs); await p.context.close()
async def demo(b):
    p=await pg(b,'demo/'); ck('demo: loading ends',await until(p,"!document.getElementById('loader')||getComputedStyle(document.getElementById('loader')).display==='none'||getComputedStyle(document.getElementById('loader')).opacity==='0'",20)); await shot(p,'demo-start'); await p.click('#go'); t=[]
    for i in range(12):
        await p.wait_for_timeout(1600 if i else 6500); s=await p.evaluate("({n:document.getElementById('t-num').innerText,t:document.getElementById('t-title').innerText,b:document.getElementById('t-body').innerText.length,end:getComputedStyle(document.getElementById('end')).display!=='none'&&document.getElementById('end').getBoundingClientRect().height>50&&getComputedStyle(document.getElementById('end')).visibility!=='hidden'})")
        if s['end']: break
        r=await p.evaluate("(()=>{var r=document.getElementById('tip').getBoundingClientRect();return [r.left,r.top,r.right,r.bottom,innerWidth,innerHeight]})()"); t.append(s['t']); ck('demo step %d fits on the screen: '%(i+1)+s['t'],r[0]>=-1 and r[1]>=-1 and r[2]<=r[4]+1 and r[3]<=r[5]+1 and s['b']>5,[r,s]); await shot(p,'demo-%02d'%(i+1)); await p.click('#t-next')
    ck('demo: nine steps and then the end',len(t)==9 and len(set(t))==9,t); await shot(p,'demo-end'); ck('demo: no page errors',not p.errs and not p.miss,[p.errs[:4],p.miss[:4]])
    await p.click('#q4-a button >> nth=0'); await p.wait_for_timeout(500); note('answer to the last question',await p.evaluate("document.getElementById('q4').innerText.slice(0,160)")); await p.click('#end-explore'); await p.wait_for_timeout(700); ck('demo: explore alone works',await p.evaluate("document.getElementById('end').getBoundingClientRect().height<50||getComputedStyle(document.getElementById('end')).display==='none'||getComputedStyle(document.getElementById('end')).visibility==='hidden'||+getComputedStyle(document.getElementById('end')).opacity<.05")); await shot(p,'demo-explore')
    await p.click('#pill-tour'); await p.wait_for_timeout(1200); ck('demo: back to the tour works',await p.evaluate("document.getElementById('tip').getBoundingClientRect().height>50||document.getElementById('intro').getBoundingClientRect().height>50")); await p.context.close()
async def until(p,js,t):
    for _ in range(t*5):
        try:
            if await p.evaluate(js): return True
        except Exception: pass
        await p.wait_for_timeout(200)
    return False
async def order(b):
    p=await pg(b,'checkout/?plan=pilot'); V="(function(i){var e=document.getElementById(i);return !!e&&e.getClientRects().length>0})"
    await shot(p,'order-1'); await p.click('#to2'); await p.wait_for_timeout(500); ck('order: goes to the details',await p.evaluate(V+"('org')")); await p.click('#to3'); await p.wait_for_timeout(400); ck('order, empty: stays and marks what is missing',await p.evaluate(V+"('org')&&document.querySelectorAll('[aria-invalid=true]').length>0")); await shot(p,'order-missing')
    for i,v in (('org','יישוב בדיקה'),('payer','ועד בדיקה'),('residents','900'),('name','בדיקה'),('email','test@example.org'),('phone','0500000001')):
        if await p.evaluate(V+"('%s')"%i): await p.fill('#'+i,v)
    await p.click('#to3'); await p.wait_for_timeout(600); ck('order: goes to the summary',await p.evaluate(V+"('pay')")); n=len([x for x in p.posts if 'submit' in x[0]]); await p.click('#pay'); await p.wait_for_timeout(500); ck('order: nothing goes out before both boxes are ticked',len([x for x in p.posts if 'submit' in x[0]])==n); await shot(p,'order-3')
    await p.check('#c-terms'); await p.check('#c-100'); await p.click('#pay'); await p.wait_for_timeout(1800); note('order after the button',await p.evaluate("document.querySelector('main').innerText.slice(0,500)")); await shot(p,'order-after'); ck('order: no page errors',not p.errs,p.errs); note('order requests',[x[0] for x in p.posts]); await p.context.close()
    p=await pg(b,'checkout/?plan=council'); await p.wait_for_timeout(300); ck('council quote form shows',await p.evaluate(V+"('q-org')")); await p.context.close()
async def main():
    async with async_playwright() as pw:
        b=await pw.chromium.launch()
        for t in (links,form,demo,order):
            try: await asyncio.wait_for(t(b),400)
            except Exception as e: ck(t.__name__+' ran to the end',False,repr(e)[:300])
        await b.close()
    f=[n for n,o in R if not o]; print(f'TOTAL site {W}: {len(R)-len(f)} passed, {len(f)} failed')
asyncio.run(main())
