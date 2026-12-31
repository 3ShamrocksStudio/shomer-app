"""The council board (dashboard.html) as an operator uses it: sign-in, empty, one call, many calls, outside the area, lost connection, every step of a call.
The sign-in service and the feed are played by this script; nothing real is contacted. Usage: python3 tools/ft/board.py [desk|wide|phone]
(c) 2026 3Shamrocks Studio (Dave Markovich). All rights reserved."""
import asyncio, collections, http.server, json, os, re, sys, threading, time, urllib.parse
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)),'..')); import _offline
from playwright.async_api import async_playwright
ROOT=os.path.abspath(os.environ.get('FT_ROOT','.')); SDK=os.environ.get('FT_SDK','/tmp/sdk'); OUT=os.environ.get('FT_OUT','out'); os.makedirs(OUT,exist_ok=True)
PAGE=os.environ.get('FT_BOARD') or ROOT+'/dashboard.html'; W=sys.argv[1] if len(sys.argv)>1 else 'desk'; SIZE={'desk':(1366,768),'wide':(1920,1080),'phone':(390,844)}[W]
HERE=os.path.dirname(os.path.abspath(__file__)); AUDIT=open(HERE+'/audit.js',encoding='utf8').read(); AXE=open(SDK+'/axe.min.js',encoding='utf8').read()
DOOR='functions/v1/command-feed' in open(PAGE,encoding='utf8').read()   # the version where a server answers for the account's own area
R=[]
def ck(n,ok,x=None): R.append((n,bool(ok))); print(('PASS ' if ok else 'FAIL ')+n+('' if x is None or ok else '  '+json.dumps(x,ensure_ascii=False)[:500]),flush=True); return bool(ok)
def note(n,x=None): print('NOTE '+n+('' if x is None else '  '+json.dumps(x,ensure_ascii=False)[:700]),flush=True)
STUB="""window.supabase={createClient:function(){ var S=window.__SB=JSON.parse(localStorage.getItem('__sb')||'{}'); window.__calls=[]; var E=function(m){return {data:{user:null,session:null},error:{message:m}}};
 return {auth:{ getSession:async function(){ return {data:{session:S.user?{access_token:'tok'}:null}}; }, getUser:async function(){ __calls.push('getUser'); if(S.down) return E('Failed to fetch'); return {data:{user:S.user||null},error:null}; },
  signInWithPassword:async function(o){ if(S.down) return E('Failed to fetch'); if(o.password!=='right-pass1') return E('Invalid login credentials'); S.user=S.next; localStorage.setItem('__sb',JSON.stringify(S)); return {data:{user:S.user},error:null}; },
  signUp:async function(o){ __calls.push('signUp'); if(S.down) throw new Error('Failed to fetch'); return {data:{user:{},session:null},error:null}; },
  resetPasswordForEmail:async function(){ return {error:null}; }, updateUser:async function(){ return {error:null}; }, signOut:async function(){ S.user=null; localStorage.setItem('__sb',JSON.stringify(S)); return {error:null}; } }}; }};"""
html=re.sub(r'<script src="https://cdn\.jsdelivr\.net/npm/@supabase[^>]*></script>','<script src="/__stub.js"></script>',open(PAGE,encoding='utf8').read()); assert '/__stub.js' in html
class H(http.server.SimpleHTTPRequestHandler):
    def __init__(s,*a,**k): super().__init__(*a,directory=ROOT,**k)
    def log_message(s,*a): pass
    def do_GET(s):
        p=s.path.split('?')[0]
        b=html.encode() if p=='/dashboard.html' else STUB.encode() if p=='/__stub.js' else None
        if b is None: return super().do_GET()
        s.send_response(200); s.send_header('Content-Type','text/html; charset=utf-8' if p.endswith('html') else 'text/javascript'); s.send_header('Content-Length',str(len(b))); s.end_headers(); s.wfile.write(b)
http.server.ThreadingHTTPServer.allow_reuse_address=True
srv=http.server.ThreadingHTTPServer(('127.0.0.1',8890),H); threading.Thread(target=srv.serve_forever,daemon=True).start(); U='http://127.0.0.1:8890/dashboard.html?login=1'
KM=(31.90857,35.00693)
def user(city='מודיעין-מכבים-רעות',ok=True,area=True,**md): return {'email':'ops@example.org','app_metadata':dict({'approved':True},**({'command':{'name':city,'lat':KM[0],'lng':KM[1]}} if DOOR and area else {})) if ok else {},'user_metadata':dict(org='מוקד בדיקה',territory=city,**md)}
class Feed:
    def __init__(s): s.rows={}; s.mode='ok'; s.n=0
    def sos(s,k,lat,lng,ago=30,status='active',type='sos'): s.rows['sf_'+k]={'type':type,'lat':lat,'lng':lng,'ts':int(time.time()*1000)-ago*1000,'status':status}
async def board(b,F,sb,url=U,extra=''):
    c=await b.new_context(viewport={'width':SIZE[0],'height':SIZE[1]},locale='he-IL',timezone_id='Asia/Jerusalem',service_workers='block'); p=await c.new_page(); p.errs=[]; p.cons=[]
    p.on('pageerror',lambda e:p.errs.append(str(e)[:240])); p.on('console',lambda m:p.cons.append(m.text[:240]) if m.type=='error' and not re.search('ERR_|Failed to load|net::',m.text) else None)
    async def g(r):
        u=r.request.url
        if 'functions/v1/command-feed' in u:
            H={'Access-Control-Allow-Origin':'*','Access-Control-Allow-Headers':'*'}
            if r.request.method=='OPTIONS': return await r.fulfill(status=204,headers=H)
            F.n+=1
            if F.mode=='down': return await r.abort('internetdisconnected')
            if F.mode=='denied': return await r.fulfill(status=500,content_type='application/json',headers=H,body='{"error":"x"}')
            U=(sb.get('user') or sb.get('next') or {}).get('app_metadata',{}).get('command')
            if not U: return await r.fulfill(status=403,content_type='application/json',headers=H,body='{"error":"no_area"}')
            return await r.fulfill(status=200,content_type='application/json',headers=H,body=json.dumps({'rows':F.rows,'days':{},'ev':{},'on':0,'at':int(time.time()*1000)}))
        if 'firebaseio.com' in u:
            F.n+=1
            if F.mode=='down': return await r.abort('internetdisconnected')
            if F.mode=='denied': return await r.fulfill(status=401,content_type='application/json',headers={'Access-Control-Allow-Origin':'*'},body='{"error":"Permission denied"}')
            if F.mode=='slow': await asyncio.sleep(9)
            m=re.search(r'startAt=(\d+)',u); a=int(m.group(1)) if m else 0; o={k:v for k,v in F.rows.items() if v['ts']>=a}
            return await r.fulfill(status=200,content_type='application/json',headers={'Access-Control-Allow-Origin':'*'},body=json.dumps(o or None))
        if 'cdnjs.cloudflare.com' in u:
            f=SDK+'/'+u.split('?')[0].split('/')[-1]
            return await (r.fulfill(path=f,content_type='text/css' if f.endswith('.css') else 'text/javascript',headers={'Access-Control-Allow-Origin':'*'}) if os.path.exists(f) else r.abort())
        if u.startswith('http://127.0.0.1:8890/') or u.startswith(('data:','blob:')): return await r.continue_()
        await r.abort()
    await c.route('**/*',g)
    await p.add_init_script("if(!localStorage.getItem('__sb')) localStorage.setItem('__sb',%s); window.__beeps=0; window.__open=[]; window.open=function(u){__open.push(String(u));return {focus:function(){}};}; window.print=function(){window.__printed=1};(function(){var A=window.AudioContext; if(A){var o=A.prototype.createOscillator; A.prototype.createOscillator=function(){__beeps++; return o.call(this)};}})();%s"%(json.dumps(json.dumps(sb)),AUDIT+extra))
    await p.goto(url,wait_until='domcontentloaded'); return p
async def until(p,js,t=15):
    for _ in range(int(t*5)):
        try:
            v=await p.evaluate(js)
            if v: return v
        except Exception: pass
        await p.wait_for_timeout(200)
    return None
VIS="(function(s){var e=document.querySelector(s); if(!e) return false; var r=e.getBoundingClientRect(),c=getComputedStyle(e); return r.width>0&&r.height>0&&c.display!=='none'&&c.visibility!=='hidden'})"
STATE="({state:(document.getElementById('sc-state')||{}).innerText,emerg:document.body.classList.contains('sc-emerg'),strip:%s('#live-strip'),stripText:(document.getElementById('live-strip')||{}).innerText,warn:(document.getElementById('fd-down')||{}).innerText||'',alarm:!!_alarmTimer,pop:!!document.getElementById('sos-pop'),feed:document.getElementById('feed').innerText.slice(0,300),others:(document.getElementById('emg-others')||{}).innerText||'',beeps:__beeps})"%VIS
async def shot(p,n): 
    try: await p.screenshot(path=f'{OUT}/board-{W}-{n}.png',timeout=9000)
    except Exception as e: note('no picture '+n,str(e)[:100])
async def tick(p): await p.evaluate("loadLive(_curCityObj)"); await p.wait_for_timeout(900)
C=(31.90,35.01)   # Modi'in
async def signed(b,F,city='מודיעין-מכבים-רעות',**k):
    p=await board(b,F,{'user':user(city)},**k); await until(p,VIS+"('#app')&&typeof MAP!=='undefined'&&!!MAP&&!!_curCityObj&&(!!_liveInitDone||!!document.getElementById('fd-down'))",20); await p.wait_for_timeout(700); return p
async def t_signin(b):
    F=Feed(); p=await board(b,F,{'next':user()}); err="document.getElementById('gate-err').textContent"; await p.wait_for_timeout(900)
    ck('sign-in screen shows',await p.evaluate(VIS+"('#login-btn')")); await shot(p,'signin')
    await p.click('#login-btn'); ck('empty sign-in says what is missing',await p.evaluate(err)); note('empty sign-in',await p.evaluate(err))
    await p.fill('#email','ops@example.org'); await p.fill('#pass','bad'); await p.click('#login-btn'); await p.wait_for_timeout(300); e=await p.evaluate(err); ck('wrong password: message in Hebrew only',e and not re.search('[A-Za-z]{4,}',e),e)
    ck('wrong password does not open the board',not await p.evaluate(VIS+"('#app')"))
    await p.evaluate("__SB.down=1"); await p.click('#login-btn'); await p.wait_for_timeout(300); e=await p.evaluate(err); ck('sign-in with no connection: message in Hebrew only',e and not re.search('[A-Za-z]{4,}',e),e)
    await p.click('#to-signup'); await p.wait_for_timeout(200); await p.click('#signup-btn'); ck('empty request says what is missing',await p.evaluate(err)); await shot(p,'request')
    await p.fill('#su-org','x'); await p.fill('#su-email','a@example.org'); await p.fill('#su-pass','12345678'); n=await p.evaluate("document.getElementById('su-terr').options.length"); ck('request form offers a list of places',n>50,n)
    await p.evaluate("document.getElementById('su-terr').selectedIndex=1; document.getElementById('gate-err').textContent=''"); await p.click('#signup-btn'); await p.wait_for_timeout(400); ck('request with no connection tells the person',await p.evaluate(err),{'shown':await p.evaluate(err),'errors':p.errs})
    await p.evaluate("__SB.down=0"); await p.click('#signup-btn'); await p.wait_for_timeout(400); ck('request sent: says so',await p.evaluate(err)); await p.evaluate("document.getElementById('gate-err').textContent=''")
    await p.fill('#email',''); await p.click('#to-reset'); await p.wait_for_timeout(200); ck('reset with no address says what is missing',await p.evaluate(err)); await p.fill('#email','ops@example.org'); await p.click('#to-reset'); await p.wait_for_timeout(300); ck('reset: neutral answer',await p.evaluate(err))
    await p.fill('#pass','right-pass1'); await p.click('#login-btn'); ck('right password opens the board',await until(p,VIS+"('#app')",10)); await p.wait_for_timeout(900)
    await p.evaluate("document.getElementById('signout').click()"); ck('sign out leaves the board',await until(p,"typeof __calls!=='undefined'&&!%s('#app')"%VIS,8)); await p.context.close()
    p=await board(b,F,{'user':user(ok=False)}); await p.wait_for_timeout(1500); ck('account without approval stays outside, and is told',not await p.evaluate(VIS+"('#app')") and await p.evaluate(err)); await shot(p,'waiting'); await p.context.close()
    p=await board(b,F,{'user':None},url='http://127.0.0.1:8890/dashboard.html'); ck('no account: goes to the sample page',await until(p,"location.pathname.indexOf('shomer-command')>=0",8)); await p.context.close()
    p=await board(b,F,{'user':user(),'down':1},url='http://127.0.0.1:8890/dashboard.html'); await p.wait_for_timeout(2500); ck('signed-in council, sign-in service not answering: is NOT sent to sample data','shomer-command' not in p.url,p.url); await p.context.close()
async def t_empty(b):
    F=Feed(); F.rows['hb_a']={'type':'presence','lat':31.9,'lng':35.0,'ts':int(time.time()*1000)-20000,'status':'v2'}
    p=await signed(b,F); s=await p.evaluate(STATE); ck('empty board: no alarm, no warning',not s['emerg'] and not s['alarm'] and not s['warn'] and not s['strip'],s); await shot(p,'empty'); ck('empty board: no page errors',not p.errs and not p.cons,[p.errs,p.cons])
    F.rows={}; await p.evaluate("typeof _FEED==='undefined'||(_FEED.fullAt=0)"); await tick(p); s=await p.evaluate(STATE); DOOR or ck('a feed with nothing in it is not called a lost connection',not s['warn'],s['warn']); await p.context.close()
async def t_one(b):
    F=Feed(); F.rows['hb_a']={'type':'presence','lat':31.9,'lng':35.0,'ts':int(time.time()*1000)-20000,'status':'v2'}; p=await signed(b,F); F.sos('one',C[0],C[1],5); await tick(p); s=await p.evaluate(STATE)
    ck('new SOS: banner, strip, alarm, pop-up',s['emerg'] and s['strip'] and s['alarm'] and s['pop'],s); ck('new SOS: state line no longer says calm','אין אירוע חירום' not in (s['state'] or ''),s['state']); await shot(p,'sos-new')
    await p.click('#sos-pop-go'); await p.wait_for_timeout(1100); s=await p.evaluate(STATE); ck('opening the event stops the sound and opens the panel',not s['alarm'] and await p.evaluate(VIS+"('#resp')"),s); await shot(p,'sos-open')
    # every step, the way an operator would
    log=[]
    for r in range(60):
        a=await p.evaluate("""()=>{ var it=document.querySelector('#fl-body .fl-it.todo'); if(!it) return document.getElementById('fl-next')?'next':'none'; var k=it.id.slice(6), c=it.querySelector('.fl-ctl');
          var na=it.querySelector('.fl-na button'); var chips=c.querySelectorAll('.fl-chips button:not(.lock)'); var save=c.querySelector('.fl-b'); var inp=c.querySelector('input');
          if(k==='team'){ it.querySelector('.fl-nab').click(); na.click(); return k; }
          if(k==='danger'){ chips[0].click(); save.click(); return k; } if(k==='notify'){ save.click(); return k; }
          if(k==='disp'){ chips[0].click(); save.click(); return k; }
          if(inp){ inp.value='0501234567 בדיקה'; save.click(); return k; } if(chips.length){ chips[0].click(); return k; } if(save){ save.click(); return k; } return 'stuck '+k; }""")
        log.append(a); await p.wait_for_timeout(130)
        if a.startswith('stuck') or a=='none': break
        if a=='next':
            t=await p.evaluate("document.getElementById('fl-next').innerText"); await p.evaluate("document.getElementById('fl-next').click()"); await p.wait_for_timeout(500)
            if 'סגירת' in t: log.append('close'); break
    ck('every step of a call can be done and the call closed','close' in log,log[-12:]); await p.wait_for_timeout(1200); await shot(p,'sos-closed')
    await p.evaluate("document.querySelectorAll('.acct-ov').forEach(function(e){e.remove()})"); await tick(p); await tick(p); s=await p.evaluate(STATE); ck('a closed call stays closed after the next reads',not s['alarm'] and not s['strip'] and not s['emerg'],s)
    F.sos('two',C[0]+.01,C[1],2); await tick(p); s=await p.evaluate(STATE); ck('the next call still raises the alarm',s['emerg'] and s['strip'] and s['alarm'],s)
    F.rows['sf_two']['status']='resolved'; await p.evaluate("typeof _FEED==='undefined'||(_FEED.fullAt=0)"); await tick(p); s=await p.evaluate(STATE); ck('the person stops the SOS: board goes calm',not s['emerg'] and not s['alarm'] and not s['strip'],s); ck('one call: no page errors',not p.errs and not p.cons,[p.errs[:3],p.cons[:3]]); await p.context.close()
async def t_stop_while_open(b):
    F=Feed(); F.sos('x',*C,20); p=await signed(b,F); s=await p.evaluate(STATE); ck('SOS already open when the board opens: alarm and strip',s['emerg'] and s['strip'] and s['alarm'],s)
    await p.evaluate("openResponse('sf_x')"); await p.wait_for_timeout(900); F.rows['sf_x']['status']='resolved'; await p.evaluate("typeof _FEED==='undefined'||(_FEED.fullAt=0)"); await tick(p); t=await p.evaluate("(document.getElementById('resp')||{}).innerText||''")
    ck('person stopped the SOS while its panel is open: the panel says so','● חי' not in t.replace('●\xa0','● '),t[:160]); await shot(p,'stopped-while-open')
    await p.evaluate("document.querySelector('.resp-x').click()"); await p.wait_for_timeout(400); note('leaving an unfinished call asks',await p.evaluate("(document.getElementById('ask-ov')||{}).innerText||''")); await p.context.close()
async def t_many(b):
    F=Feed(); F.rows['hb_a']={'type':'presence','lat':31.9,'lng':35.0,'ts':int(time.time()*1000)-20000,'status':'v2'}; p=await signed(b,F)
    for i in range(9): F.sos('m%d'%i,C[0]+.01*(i%5),C[1]+.01*(i//3),60-i)
    await tick(p); s=await p.evaluate(STATE); n=await p.evaluate("_boardRows.live.length"); ck('nine calls at once: all nine in the list',n==9,n); m=re.search(r'· (\d+)',s['others']); ck('nine calls at once: the count of other open calls is right',m and int(m.group(1))==8,s['others'][:120]); await shot(p,'nine')
    await p.evaluate("(document.getElementById('sos-pop')||{remove:function(){}}).remove(); openResponse('sf_m8')"); await p.wait_for_timeout(900); F.sos('late',C[0],C[1]-.02,1); await tick(p); s=await p.evaluate(STATE); ck('a new call while working on another: alarm again and pop-up',s['alarm'] and s['pop'],s); await shot(p,'new-while-open')
    top=await p.evaluate("(()=>{var e=document.getElementById('sos-pop-go'); if(!e) return 'none'; var r=e.getBoundingClientRect(),t=document.elementFromPoint(r.left+r.width/2,r.top+r.height/2); return t===e?'ok':(t?t.id||t.className:'?')})()"); ck('the pop-up for the new call can be pressed over the open panel',top=='ok',top); ck('many calls: no page errors',not p.errs and not p.cons,[p.errs[:3],p.cons[:3]]); await p.context.close()
async def t_area(b):
    F=Feed(); F.sos('near',C[0]+.15,C[1],20); F.sos('far',C[0]+.18,C[1],20); p=await signed(b,F); await p.evaluate("window._testRows=%s"%json.dumps(F.rows)); n=await p.evaluate("[_curCityObj.lat,_curCityObj.lng,_boardRows.live.map(function(r){return r.id})]"); note('place centre and shown calls',n)
    d=await p.evaluate("['sf_near','sf_far'].map(function(k){var v=_testRows[k]; return Math.round(haversine(_curCityObj.lat,_curCityObj.lng,v.lat,v.lng)*10)/10})"); ck('calls inside 18 km show, outside do not',('sf_near' in n[2])==(d[0]<=18) and ('sf_far' in n[2])==(d[1]<=18),[d,n[2]]); await p.context.close()
    F=Feed(); F.rows['hb_a']={'type':'presence','lat':31.9,'lng':35.0,'ts':int(time.time()*1000)-20000,'status':'v2'}; p=await board(b,F,{'user':user('מועצה אזורית לא קיימת',area=False)}); await p.wait_for_timeout(4000); s=await p.evaluate(STATE); ck('a place that is not found on the map: the board says it cannot show calls, not that all is calm','אין אירוע חירום' not in (s['state'] or '') and 'אין אירוע חי' not in s['feed'] and s['warn'],[s['state'],s['feed'][:90],s['warn']]); note('place not found, warning',s['warn']); await shot(p,'place-not-found'); await p.context.close()
async def t_conn(b):
    for m,name in (('down','no connection'),('denied','reading refused')):
        F=Feed(); F.mode=m; F.sos('h',*C,20); p=await signed(b,F); s=await p.evaluate(STATE); ck(f'{name} from the start: warning on the board',s['warn'],s); ck(f'{name} from the start: does not also say there is no open emergency','אין אירוע חירום' not in (s['state'] or '') and 'אין אירוע חי' not in s['feed'],[s['state'],s['feed'][:120]]); await shot(p,'start-'+m)
        F.mode='ok'; await p.evaluate("typeof _FEED==='undefined'||(_FEED.fullAt=0)"); await tick(p); s=await p.evaluate(STATE); ck(f'{name}, then back: the waiting SOS shows with alarm',s['emerg'] and s['alarm'] and not s['warn'],s); 
        F.mode=m; await tick(p); s=await p.evaluate(STATE); ck(f'{name} during an SOS: it stays, with a warning',s['emerg'] and s['strip'] and s['warn'],s); await shot(p,'lost-'+m); await p.context.close()
    F=Feed(); F.rows['hb_a']={'type':'presence','lat':31.9,'lng':35.0,'ts':int(time.time()*1000)-20000,'status':'v2'}; p=await signed(b,F); F.mode='down'; await tick(p); s=await p.evaluate(STATE); ck('calm board loses its connection: warning, and no claim that all is calm',s['warn'] and 'אין אירוע חירום' not in (s['state'] or ''),[s['warn'],s['state']]); await shot(p,'calm-lost'); await p.context.close()
async def t_buttons(b):
    iss=collections.defaultdict(set); axe=collections.defaultdict(set); dead=[]; errs=[]
    async def scr(n,js,sosn=0):
        F=Feed(); F.rows['hb_a']={'type':'presence','lat':31.9,'lng':35.0,'ts':int(time.time()*1000)-20000,'status':'v2'}
        for i in range(sosn): F.sos('b%d'%i,C[0]+.01*i,C[1],20+i)
        p=await signed(b,F)
        await p.evaluate("(document.getElementById('sos-pop')||{remove:function(){}}).remove()"); base=js
        if js: await p.evaluate(js); await p.wait_for_timeout(1000)
        return p
    screens=[('main','',0),('main-sos','',2),('call','openResponse("sf_b0")',1),('settings','openSettings()',0),('team','openTeam()',0),('trends','openTrends()',0),('roster','openRoster()',0),('account','openAccount()',0),('improve','openImprove()',0),('all-events','openFeedAll()',2),('ranking','openRankAll()',0),('event-record','openEvEdit("sf_b0")',1),('advice','openRecDetail(0)',0)]
    for n,js,k in screens:
        try: p=await scr(n,js,k)
        except Exception as e: ck('board screen '+n,False,str(e)[:200]); continue
        ck('board screen '+n,not p.errs and not p.cons,[p.errs[:2],p.cons[:2]])
        for x in await p.evaluate("(l)=>__ft.audit(document.body,l)",'he'): iss[tuple(x[:3])].add(n)
        try:
            await p.evaluate(AXE)
            for x in await p.evaluate("""async()=>{var r=await axe.run(document,{runOnly:['color-contrast','button-name','link-name','label','select-name']}); return [].concat.apply([],r.violations.map(function(v){return v.nodes.slice(0,40).map(function(n){return [v.id,n.target.join(' ').slice(0,90),(n.any[0]&&n.any[0].message||'').slice(0,120)]})}))}"""): axe[tuple(x)].add(n)
        except Exception as e: note('axe '+n,str(e)[:120])
        await shot(p,'s-'+n)
        L=await p.evaluate("()=>{ var top=document.querySelector('.acct-ov,.resp.on')||document; window.__c=__ft.clicks(top).filter(function(e){var r=e.getBoundingClientRect(); return !e.closest('.leaflet-control-zoom')}); return __c.map(function(e,i){return [i,__ft.path(e),__ft.nm(e),e.tagName]}) }"); await p.context.close()
        seen=set(); todo=[]
        for i,pa,nm,tg in L:
            key=re.sub(r'\d+','#',pa+'|'+nm if len(L)<40 else pa); 
            if key in seen or tg in('INPUT','SELECT','TEXTAREA') or 'signout' in pa: continue
            seen.add(key); todo.append((i,pa,nm))
        sem=asyncio.Semaphore(4)
        async def one(i,pa,nm):
            async with sem:
                p=None
                try:
                    p=await scr(n,js,k); e0=len(p.errs); 
                    r=await p.evaluate("""([i,pa,nm])=>{ var top=document.querySelector('.acct-ov,.resp.on')||document; var c=__ft.clicks(top).filter(function(e){return !e.closest('.leaflet-control-zoom')}); var e=c[i]; if(!e||__ft.path(e)!==pa) e=c.filter(function(x){return __ft.path(x)===pa&&__ft.nm(x)===nm})[0]; if(!e) return ['gone']; e.scrollIntoView({block:'center'}); var r=e.getBoundingClientRect(),x=r.left+r.width/2,y=r.top+r.height/2,t=document.elementFromPoint(x,y); window.__snap=document.body.innerHTML.length+'|'+document.body.className; window.__cp=0; try{navigator.clipboard.writeText=function(){__cp++;return Promise.resolve()}}catch(_){} return [t&&(t===e||e.contains(t)||t.contains(e))?'ok':'covered by '+(t?__ft.path(t):'nothing'),x,y]; }""",[i,pa,nm])
                    if r[0]!='ok':
                        if r[0]!='gone': dead.append([n,pa,nm[:40],r[0]]); 
                        return
                    u0=p.url; await p.mouse.click(r[1],r[2]); await p.wait_for_timeout(700)
                    try: ch=await p.evaluate("(document.body.innerHTML.length+'|'+document.body.className)!==__snap||__open.length>0||__cp>0||window.__printed||location.href.indexOf('#')>0")
                    except Exception: ch=True
                    if len(p.errs)>e0: errs.append([n,pa,nm[:40],p.errs[e0:][:1]])
                    elif not ch and p.url==u0: dead.append([n,pa,nm[:40],'nothing changed'])
                    PRESSED[0]+=1
                except Exception as e: errs.append([n,pa,nm[:40],str(e)[:120]])
                finally:
                    if p: await p.context.close()
        await asyncio.gather(*[one(*t) for t in todo[:45]])
    ck('board buttons: none throws an error',not errs,errs[:8]); note('board buttons pressed',PRESSED[0]); 
    for d in dead: note('board button, no visible effect',d)
    for k,v in sorted(iss.items()): note('board text/size',[*k,sorted(v)])
    for k,v in sorted(axe.items()): note('board reader/contrast',[*k,sorted(v)])
PRESSED=[0]
async def main():
    async with async_playwright() as pw:
        b=await pw.chromium.launch(args=['--autoplay-policy=no-user-gesture-required'])
        for t in ([globals()['t_'+x] for x in sys.argv[2:]] or [t_signin,t_empty,t_one,t_stop_while_open,t_many,t_area,t_conn,t_buttons]):
            try: await asyncio.wait_for(t(b),900)
            except Exception as e: ck(t.__name__+' ran to the end',False,repr(e)[:300])
        await b.close()
    f=[n for n,o in R if not o]; print(f'TOTAL board {W}: {len(R)-len(f)} passed, {len(f)} failed')
asyncio.run(main())
