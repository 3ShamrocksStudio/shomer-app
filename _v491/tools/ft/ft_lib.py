"""Shared parts of the full test (31 Dec 2026): the real app page against a database EMULATOR on this machine with the repo's own rules, with a
faked sign-in and text-message service, any number of simulated phones, and controls for the network, the location and the clock of the sign-in.
Nothing leaves the machine: _offline refuses every other name and the workflow's netwall counts anything that tries.
(c) 2026 3Shamrocks Studio (Dave Markovich). All rights reserved."""
import asyncio, base64, http.server, json, os, re, sys, threading, time, urllib.parse, urllib.request, urllib.error
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)),'..')); import _offline   # no test reaches the live service
from playwright.async_api import async_playwright
ROOT=os.path.abspath(os.environ.get('FT_ROOT') or os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..')); SDK=os.environ.get('FT_SDK','/tmp/sdk'); OUT=os.environ.get('FT_OUT','out'); os.makedirs(OUT,exist_ok=True)
PORT=int(os.environ.get('FT_PORT','8870')); U='http://127.0.0.1:%d/'%PORT; EMU='http://127.0.0.1:9000/'; LOC={'he':'he-IL','en':'en-US','ar':'ar'}
ANDROID='Mozilla/5.0 (Linux; Android 14; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Mobile Safari/537.36'
IPHONE='Mozilla/5.0 (iPhone; CPU iPhone OS 18_2 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.2 Mobile/15E148 Safari/604.1'
R=[]
def ck(n,ok,x=None): R.append((n,bool(ok))); print(('PASS ' if ok else 'FAIL ')+n+('' if x is None else '  '+json.dumps(x,ensure_ascii=False)[:420]),flush=True); return bool(ok)
def note(n,x=None): print('NOTE '+n+('' if x is None else '  '+json.dumps(x,ensure_ascii=False)[:600]),flush=True)
def b64(o): return base64.urlsafe_b64encode(json.dumps(o).encode()).decode().rstrip('=')
def tok(u,life=3600): t=int(time.time()); return b64({'alg':'none','typ':'JWT'})+'.'+b64({'sub':u,'user_id':u,'iat':t,'auth_time':t,'exp':t+life,'aud':'shomergency','iss':'https://securetoken.google.com/shomergency','firebase':{'sign_in_provider':'anonymous','identities':{}}})+'.'
def page_src(f='shomer.html'):
    s=open(ROOT+'/'+f,encoding='utf8').read()
    for a,b in ((r"databaseURL: '[^']+'","databaseURL: 'http://127.0.0.1:9000'"),(r'const TWILIO_BASE="[^"]+"','const TWILIO_BASE="%s"'%U[:-1]),(r'const INVITE_BASE="[^"]+"','const INVITE_BASE="%s"'%U[:-1]),
        (r'window\.firebase\.initializeApp\(window\.SHOMER_FB\);',"{ window.firebase.initializeApp(window.SHOMER_FB); window.firebase.auth().useEmulator('%s',{disableWarnings:true}); }"%U[:-1])):
        s,n=re.subn(a,lambda m:b,s); assert n>=1,a
    return s.encode()
SRC=page_src(); OLD=os.path.exists(ROOT+'/shomer-old.html') and page_src('shomer-old.html')   # the version before, for two phones that are not updated together
N=[0]; LOCK=threading.Lock()
class H(http.server.SimpleHTTPRequestHandler):
    def __init__(s,*a,**k): super().__init__(*a,directory=ROOT,**k)
    def log_message(s,*a): pass
    def out(s,b,t='application/json',c=200): s.send_response(c); s.send_header('Content-Type',t); s.send_header('Content-Length',str(len(b))); s.end_headers(); s.wfile.write(b)
    def do_GET(s):
        if s.path.split('?')[0]=='/shomer.html': return s.out(SRC,'text/html; charset=utf-8')
        if OLD and s.path.split('?')[0]=='/shomer-old.html': return s.out(re.sub(rb"APP_VER ?= ?(['\"])v\d+",lambda m:b"APP_VER="+m.group(1)+re.search(rb"APP_VER ?= ?['\"](v\d+)",SRC).group(1),OLD),'text/html; charset=utf-8')
        super().do_GET()
    def do_POST(s):
        d=s.rfile.read(int(s.headers.get('Content-Length') or 0)).decode(); p=s.path
        if 'accounts:signUp' in p:
            with LOCK: N[0]+=1; u='anon%04dxxxxxxxxxxxxxxxxxxxx'%N[0]
            return s.out(json.dumps({'idToken':tok(u),'refreshToken':u,'expiresIn':'3600','localId':u}).encode())
        if 'accounts:lookup' in p: u=json.loads(base64.urlsafe_b64decode(json.loads(d)['idToken'].split('.')[1]+'==='))['sub']; return s.out(json.dumps({'users':[{'localId':u,'createdAt':'1','lastLoginAt':'1'}]}).encode())
        if '/v1/token' in p:
            u=urllib.parse.parse_qs(d)['refresh_token'][0]
            return s.out(json.dumps({'access_token':tok(u),'id_token':tok(u),'refresh_token':u,'expires_in':'3600','user_id':u,'token_type':'Bearer'}).encode())
        if p=='/sendOTP': return s.out(b'{"success":true}')
        if p=='/verifyOTP':
            try: code=str((json.loads(d) if d.strip().startswith('{') else {k:v[0] for k,v in urllib.parse.parse_qs(d).items()}).get('code'))
            except Exception: code=''
            return s.out(b'{"verified":true}' if code=='123456' else b'{"verified":false}')
        s.send_error(404)
def start_server(): s=http.server.ThreadingHTTPServer(('127.0.0.1',PORT),H); threading.Thread(target=s.serve_forever,daemon=True).start(); return s
def db(p,m='GET',v=None):
    r=urllib.request.Request(EMU+p+'.json',method=m,headers={'Authorization':'Bearer owner'},data=None if v is None else json.dumps(v).encode()); return json.loads(urllib.request.urlopen(r,timeout=10).read())
def uid(name): return ('t'+name+'x'*28)[:28]
def st(lang,**k):
    s={"onboarded":True,"lang":lang,"user":{"name":"Tester","phone":"","ageBand":"18_39"},"ageAsked":True,"consent":{"share":True,"tos":True,"ts":1,"ver":"2026-07-10-draft"},"_lastVerSeen":"v478","volPractice":{"passes":3,"v":453,"lock":1,"ls":1,"fsi":1}}
    s.update(k); return s
def linked(me,others,salts=True):
    """state + server records for `me` linked with every name in `others`"""
    pairs=[{"id":"g"+o,"token":"tok"+o+me,"name":o,"rel":"","shareToThem":True,"seeThem":True,"addedTs":1,"initiator":True,"pending":False,"partnerUid":uid(o),"linked":True,"color":"#2962FF"} for o in others]
    mem=[{"id":"m"+o,"cid":"c1","name":o,"rel":"","phoneCanon":"97250000%04d"%(sum(map(ord,o))%10000),"registered":True,"partnerUid":uid(o),"pairId":"g"+o,"pending":False,"emoji":"","color":"#2962FF","lat":None,"lng":None,"shareTo":True,"seeThem":True,"sos":False} for o in others]
    for o in others: db('pairs/%s/%s'%(uid(me),uid(o)),'PUT',{'name':o,'token':'tok','ts':1}); db('pairs/%s/%s'%(uid(o),uid(me)),'PUT',{'name':me,'token':'tok','ts':1})
    d={"SHOMER":{"myName":me,"myCode":"","pairs":pairs},"circles":[{"id":"c1","name":"Family","type":"family"}],"circleMembers":mem,"user":{"name":me,"phone":"","ageBand":"18_39"}}
    if salts: d["sosSalt"]="salt"+me; d["partnerSalts"]={uid(o):"salt"+o for o in others}
    return d
FAKE_PLUGIN=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','e2e_practice_harness.py'),encoding='utf8').read().split('FAKE="""',1)[1].split('"""',1)[0]
GEO="""(function(){ var G={mode:'%s',lat:%f,lng:%f,delay:%d}; window.__geo=G; var err=function(c){ return {code:c,message:'x',PERMISSION_DENIED:1,POSITION_UNAVAILABLE:2,TIMEOUT:3}; };
 var give=function(ok,no){ if(G.mode==='deny'){ setTimeout(function(){ no&&no(err(1)); },20); return; } if(G.mode==='never') return; setTimeout(function(){ if(G.mode==='never') return; ok({coords:{latitude:G.lat,longitude:G.lng,accuracy:12,altitude:null,heading:null,speed:null},timestamp:Date.now()}); },G.delay); };
 var g={getCurrentPosition:function(a,b){ give(a,b); },watchPosition:function(a,b){ give(a,b); var t=setInterval(function(){ if(G.mode==='ok'&&!G.delay) give(a,b); },3000); return t; },clearWatch:function(t){ clearInterval(t); }};
 Object.defineProperty(navigator,'geolocation',{value:g,configurable:true}); })();"""
async def phone(b,lang,me=None,state=None,ua=None,url=None,init='',geo=('ok',31.90,35.01,0),plugin=False,size=(390,844),tz='Asia/Jerusalem',sw='block',webdriver=False):
    c=await b.new_context(viewport={'width':size[0],'height':size[1]},device_scale_factor=2,locale=LOC[lang],service_workers=sw,timezone_id=tz,has_touch=True,**({'user_agent':ua} if ua else {}))
    p=await c.new_page(); p.errs=[]; p.cons=[]; p.dead=False; p.lang=lang; p.me=me; p.dialogs=[]; p.nav=[]; p.block=None; p.hang=None; p.stall=None; p.stalled=None
    p.on('pageerror',lambda e:p.errs.append(str(e)[:240])); p.on('console',lambda m:p.cons.append(m.text[:240]) if m.type=='error' else None)
    async def dlg(d):
        p.dialogs.append(d.type+': '+d.message[:200])
        try: await d.dismiss()
        except Exception: pass
    p.on('dialog',dlg)
    p.on('framenavigated',lambda f:p.nav.append([round(time.time()%100000,1),f.url[:120]]) if f==p.main_frame else None); p.on('crash',lambda *_:p.nav.append([round(time.time()%100000,1),'CRASH']))
    async def g(r):
        u=r.request.url
        if p.block and re.search(p.block,u): return await r.abort('internetdisconnected')
        if p.stall and re.search(p.stall,u) and r.request.method=='GET' and r.request.resource_type=='fetch': p.stall=None; p.stalled=u; await asyncio.sleep(90); return await r.abort()   # one single answer that never comes, everything else works
        if p.hang and re.search(p.hang,u) and r.request.method!='GET': await asyncio.sleep(60); return await r.abort()   # connected, but nothing comes back
        if me and 'accounts:signUp' in u:
            i=uid(me); return await r.fulfill(status=200,content_type='application/json',headers={'Access-Control-Allow-Origin':'*'},body=json.dumps({'idToken':tok(i),'refreshToken':i,'expiresIn':'3600','localId':i}))
        if u.startswith('https://www.gstatic.com/firebasejs/'):
            f=SDK+'/'+u.split('/')[-1]; return await (r.fulfill(path=f,content_type='text/javascript') if os.path.exists(f) and not p.dead else r.abort())
        if 'cdnjs.cloudflare.com' in u:
            f=SDK+'/'+u.split('?')[0].split('/')[-1]
            if os.path.exists(f) and not p.dead: return await r.fulfill(path=f,content_type='text/css' if f.endswith('.css') else 'text/javascript',headers={'Access-Control-Allow-Origin':'*'})
            return await r.abort()
        if 'cartocdn' in u: return await r.abort()
        await (r.continue_() if re.match(r'http://127\.0\.0\.1:(%d|9000)/'%PORT,u) else r.abort())
    await c.route('**/*',g)
    js=("" if webdriver else "Object.defineProperty(Navigator.prototype,'webdriver',{get:function(){return false;}});")+"window.__open=[]; window.open=function(u){ __open.push(String(u)); return {}; };"+GEO%geo+(FAKE_PLUGIN+"window.__N.ver=470;" if plugin else '')+init
    if state is not None: js+="try{ if(!localStorage.getItem('shomer_state_v1')){ localStorage.setItem('shomer_state_v1',%s); localStorage.setItem('shomerTourDone','1'); } }catch(e){}"%json.dumps(json.dumps(state))
    await p.add_init_script(js); await p.goto(url or U+'shomer.html',wait_until='domcontentloaded'); return p
async def until(p,js,t=20):
    for _ in range(int(t*5)):
        try:
            v=await p.evaluate(js)
            if v: return v
        except Exception: pass
        await p.wait_for_timeout(200)
    return None
def seen(i): return "(function(){var e=document.getElementById('%s'); if(!e) return false; var r=e.getBoundingClientRect(); return r.width>0&&r.height>0&&getComputedStyle(e).visibility!=='hidden';})()"%i
async def ready(p): 
    ok=await until(p,"typeof FB!=='undefined'&&FB._authReady===true&&FB._pairedUids!==undefined",25); await p.wait_for_timeout(2600); return ok
async def toasts(p): return await p.evaluate("Array.from(document.querySelectorAll('#toasts .toast')).map(function(t){return t.textContent;})")
CATCH="(function(){ window.__toasts=[]; var o=toast; toast=function(t,c,a){ __toasts.push([String(t),c||'']); return o(t,c,a); }; window.toast=toast; })()"
async def tap(p,sel):
    """a real tap at the middle of the element; says what lies on top if something else would take it"""
    h=await p.evaluate("""(s)=>{ var e=typeof s==='string'?document.querySelector(s):s; if(!e||!e.offsetWidth) return ['missing']; var r=e.getBoundingClientRect(); if(r.top<0||r.bottom>innerHeight){ e.scrollIntoView({block:'center'}); r=e.getBoundingClientRect(); }
      var x=r.left+r.width/2,y=r.top+r.height/2,t=document.elementFromPoint(x,y); return [(t&&(t===e||e.contains(t)||t.contains(e)&&t.tagName==='BUTTON'))?'ok':'covered by '+(t?(t.id||t.className||t.tagName):'nothing'),x,y]; }""",sel)
    if h[0]!='ok': return h[0]
    await p.mouse.click(h[1],h[2]); return 'ok'
def done(name):
    f=[n for n,o in R if not o]; print(f'TOTAL {name}: {len(R)-len(f)} passed, {len(f)} failed'); sys.exit(0)
