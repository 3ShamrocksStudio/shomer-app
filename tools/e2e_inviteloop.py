"""v479 "people adding people" on three simulated phones (390 x 844): A invites B, B joins and invites C, and each one's SOS is
followed to see who gets it and who is refused. The real app code runs against a database EMULATOR on this machine, with the repo's
own rules, so links, refusals and counts are the server's answers and not a stand-in. Sign-in and the text-message code are faked here.
Nothing leaves the machine: _offline refuses every other name, and the workflow's netwall counts anything that tries.
Usage: python3 tools/e2e_inviteloop.py OUTDIR SDKDIR [oldrules]   (emulator on 127.0.0.1:9000 with the rules loaded)
(c) 2026 3Shamrocks Studio (Dave Markovich). All rights reserved."""
import asyncio, base64, http.server, json, os, re, sys, threading, time, urllib.parse, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import _offline   # no test reaches the live service
from playwright.async_api import async_playwright
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OUT=sys.argv[1]; SDK=sys.argv[2]; OLD='oldrules' in sys.argv; os.makedirs(OUT,exist_ok=True)
PORT=8870; U='http://127.0.0.1:%d/'%PORT; EMU='http://127.0.0.1:9000/'; R=[]; LOC={'he':'he-IL','en':'en-US','ar':'ar'}
ANDROID='Mozilla/5.0 (Linux; Android 14; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Mobile Safari/537.36'
IPHONE='Mozilla/5.0 (iPhone; CPU iPhone OS 18_2 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.2 Mobile/15E148 Safari/604.1'
def ck(n,ok,x=None): R.append(bool(ok)); print(('PASS ' if ok else 'FAIL ')+n+('' if x is None else '  '+json.dumps(x,ensure_ascii=False)[:300]),flush=True)
def b64(o): return base64.urlsafe_b64encode(json.dumps(o).encode()).decode().rstrip('=')
def tok(u): t=int(time.time()); return b64({'alg':'none','typ':'JWT'})+'.'+b64({'sub':u,'user_id':u,'iat':t,'auth_time':t,'exp':t+3600,'aud':'shomergency','iss':'https://securetoken.google.com/shomergency','firebase':{'sign_in_provider':'anonymous','identities':{}}})+'.'
def page_src():
    s=open(ROOT+'/shomer.html',encoding='utf8').read()
    for a,b in ((r"databaseURL: '[^']+'","databaseURL: 'http://127.0.0.1:9000'"),(r'const TWILIO_BASE="[^"]+"','const TWILIO_BASE="%s"'%U[:-1]),(r'const INVITE_BASE="[^"]+"','const INVITE_BASE="%s"'%U[:-1]),
        (r'window\.firebase\.initializeApp\(window\.SHOMER_FB\);',"{ window.firebase.initializeApp(window.SHOMER_FB); window.firebase.auth().useEmulator('%s',{disableWarnings:true}); }"%U[:-1])):
        s,n=re.subn(a,lambda m:b,s); assert n>=1,a
    return s.encode()
SRC=page_src(); N=[0]
class H(http.server.SimpleHTTPRequestHandler):
    def __init__(s,*a,**k): super().__init__(*a,directory=ROOT,**k)
    def log_message(s,*a): pass
    def out(s,b,t='application/json'): s.send_response(200); s.send_header('Content-Type',t); s.send_header('Content-Length',str(len(b))); s.end_headers(); s.wfile.write(b)
    def do_GET(s):
        if s.path.split('?')[0]=='/shomer.html': return s.out(SRC,'text/html; charset=utf-8')
        super().do_GET()
    def do_POST(s):
        d=s.rfile.read(int(s.headers.get('Content-Length') or 0)).decode(); p=s.path
        if 'accounts:signUp' in p: N[0]+=1; u='anon%04dxxxxxxxxxxxxxxxxxxxx'%N[0]; return s.out(json.dumps({'idToken':tok(u),'refreshToken':u,'expiresIn':'3600','localId':u}).encode())
        if 'accounts:lookup' in p: u=json.loads(base64.urlsafe_b64decode(json.loads(d)['idToken'].split('.')[1]+'==='))['sub']; return s.out(json.dumps({'users':[{'localId':u,'createdAt':'1','lastLoginAt':'1'}]}).encode())
        if '/v1/token' in p: u=urllib.parse.parse_qs(d)['refresh_token'][0]; return s.out(json.dumps({'access_token':tok(u),'id_token':tok(u),'refresh_token':u,'expires_in':'3600','user_id':u,'token_type':'Bearer'}).encode())
        if p=='/sendOTP': return s.out(b'{"success":true}')
        if p=='/verifyOTP': return s.out(b'{"verified":true}')
        s.send_error(404)
def db(p,m='GET',v=None):
    r=urllib.request.Request(EMU+p+'.json',method=m,headers={'Authorization':'Bearer owner'},data=None if v is None else json.dumps(v).encode()); return json.loads(urllib.request.urlopen(r,timeout=10).read())
def as_user(p,u):
    try: return urllib.request.urlopen(EMU+p+'.json?auth='+tok(u),timeout=10).status
    except urllib.error.HTTPError as e: return e.code
async def phone(b,lang,url,ua=None,bot=False,init=''):
    c=await b.new_context(viewport={'width':390,'height':844},device_scale_factor=2,locale=LOC[lang],service_workers='block',geolocation={'latitude':31.90,'longitude':35.01},permissions=['geolocation'],**({'user_agent':ua} if ua else {}))
    p=await c.new_page(); p.errs=[]; p.on('pageerror',lambda e:p.errs.append(str(e)[:200])); p.lang=lang
    async def g(r):
        u=r.request.url
        if u.startswith('https://www.gstatic.com/firebasejs/'):
            f=SDK+'/'+u.split('/')[-1]
            return await (r.fulfill(path=f,content_type='text/javascript') if os.path.exists(f) else r.abort())
        await (r.continue_() if re.match(r'http://127\.0\.0\.1:(8870|9000)/',u) or 'cdnjs.cloudflare.com' in u or 'cartocdn' in u or 'fonts.g' in u else r.abort())
    await p.route('**/*',g)
    await p.add_init_script(("" if bot else "Object.defineProperty(Navigator.prototype,'webdriver',{get:function(){return false;}});")+"window.__open=[]; window.open=function(u){ __open.push(u); return {}; };"+init)
    await p.goto(url,wait_until='domcontentloaded'); return p
async def until(p,js,t=20):
    for _ in range(int(t*4)):
        try:
            v=await p.evaluate(js)
            if v: return v
        except Exception: pass
        await p.wait_for_timeout(250)
    return None
def seen(i): return "(function(){var e=document.getElementById('%s'); if(!e) return false; var r=e.getBoundingClientRect(); return r.width>0&&r.height>0&&getComputedStyle(e).visibility!=='hidden';})()"%i
async def signup(p,name,num,shot=None):
    E=p.evaluate; await until(p,"typeof obStep0==='function'&&typeof loopStart==='function'"); await E("setLang('%s')"%p.lang); await p.wait_for_timeout(700)
    if shot: await p.screenshot(path=f'{OUT}/{shot}.png')
    await p.fill('#ob-name',name); await p.fill('#ob-phone',num); await p.click('#ob-submit-btn'); ok=await until(p,seen('ob-code-inp'))
    if not ok: ck(name+': reached the code screen',False,await E("document.getElementById('ob').innerText.slice(0,200)")); return False
    await p.wait_for_timeout(600); await p.fill('#ob-code-inp','123456'); await p.click('#ob-verify-twilio-btn'); ok=await until(p,"SS.security&&SS.security.phoneVerified&&obCurStep===1",25); await p.wait_for_timeout(400)
    await E("document.getElementById('ob-agree-chk').checked=true; document.getElementById('geo-skip-btn').click()"); return bool(ok) and await until(p,"SS.onboarded===true")
async def approve(p):
    ok=await until(p,"document.getElementById('gd-accept').getAttribute('aria-hidden')==='false'&&gdFillIdentity._ok===true",30)
    if ok: await p.wait_for_timeout(300); await p.evaluate("document.getElementById('gd-accept-yes').click()")
    if await until(p,"document.getElementById('gd-consent').getAttribute('aria-hidden')==='false'",3): await p.evaluate("gdConsentAgree()")
    return ok
async def send(p):   # Send invite, from the step to the WhatsApp tap. Returns [link, text, the name that was already filled in]
    await p.click('#ob-inv-go'); nm=None
    if await until(p,seen('invname-bar'),3): nm=await p.input_value('#invname-in'); await p.click('#invname-bar .nudge-cta')
    if await until(p,"document.getElementById('gd-consent').getAttribute('aria-hidden')==='false'",2): await p.evaluate("gdConsentAgree()")
    if not await until(p,"document.getElementById('invwho-go')&&!document.getElementById('invwho-go').disabled",20): return None
    n=await p.evaluate("__open.length"); await p.click('#invwho-go'); await p.wait_for_timeout(500); o=await p.evaluate("__open"); t=urllib.parse.unquote(o[-1].split('text=')[1]) if len(o)==n+1 else ''
    m=re.search(r'https://www\.shomer-app\.co\.il/(i/\S+)',t); return [m and m.group(1),t,nm]
OPEN={'he':'חשוב: ההתראה מגיעה מיד כש-SH✡MER פתוחה אצלך בטלפון.','en':'Important: you get the alert at once while SH✡MER is open on your phone.','ar':'مهم: يصلك التنبيه فورًا حين يكون SH✡MER مفتوحًا على هاتفك.'}
STEP={'he':'הזמינו את השומרים שלכם','en':'Invite your SHOMERs','ar':'ادعوا حرّاسكم'}
async def sos(who,phones,gets,k):
    p=phones[who]; u=p.uid; await p.evaluate("sosNativeCdOK=function(){return false}; triggerSOS('manual')"); on=await until(p,"sosPhase==='active'",25); t0=time.time()
    ck(f'{k} SOS from {who}: it starts',on); saw={}
    for n in [x for x in phones if x!=who]: saw[n]=bool(await until(phones[n],"!!document.getElementById('in-sos-%s')"%u,20 if n in gets else 1)); 
    dt=round(time.time()-t0,1); await p.wait_for_timeout(1500); ping=db('ping') or {}; rung=sorted(n for n in phones if n!=who and ((ping.get(phones[n].uid) or {}).get(u) or {}).get('level')=='alarm')
    ck(f'{k} SOS from {who}: on the screen of {"+".join(gets)} and nobody else',sorted(n for n in saw if saw[n])==sorted(gets),[saw,f'{dt}s']); ck(f'{k} SOS from {who}: the ringing alarm goes to {"+".join(gets)} and nobody else',rung==sorted(gets),rung)
    code={n:as_user('sos/'+u,phones[n].uid) for n in phones if n!=who}; ck(f'{k} SOS from {who}: the server lets only them read it',all((code[n]==200)==(n in gets) for n in code),code)
    if k=='1': 
        for n in gets: await phones[n].screenshot(path=f'{OUT}/sos-{who}-at-{n}-{phones[n].lang}.png')
    await p.evaluate("resolveSOS(true,{})"); gone=[await until(phones[n],"!document.getElementById('in-sos-%s')||/resolved|ok|בסדר|safe|بخير/i.test(document.getElementById('in-sos-%s').textContent)"%(u,u),20) for n in gets]; ck(f'{k} SOS from {who}: ends for everyone when it is stopped',all(gone),gone)
BN='Alexander O\'Katzenelson'; CN='נועה (Noa) كوهين 2'   # 24 and 18 letters, three scripts
async def chain(b,langs,k):
    db('','DELETE'); la,lb,lc=langs; day=time.strftime('%Y-%m-%d',time.gmtime())
    A=await phone(b,la,U+'index.html?src=whatsapp_testers'); await A.wait_for_timeout(1200); await A.goto(U+'shomer.html',wait_until='domcontentloaded')
    ck(f'{k} A ({la}) signs up',await signup(A,{'he':'דנה','en':'Dana','ar':'دانا'}[la],'0500000011')); ck(f'{k} A gets the invite step',await until(A,"window._obInv&&"+seen('step2'))); await until(A,"FB._authReady===true"); A.uid=await A.evaluate("FB.uid")
    ck(f'{k} A: no approved line on it',not await A.evaluate(seen('ob-inv-ok'))); await A.wait_for_timeout(700); await A.screenshot(path=f'{OUT}/{la}-step-new.png')
    r=await send(A); ck(f'{k} A sends one invite, by their own tap',r and r[0],r and r[1]); 
    if not (r and r[0]): return
    ck(f'{k} A: the name from sign-up is already filled in',r[2]=={'he':'דנה','en':'Dana','ar':'دانا'}[la],r[2]); ck(f'{k} the invite says when the alert arrives, in {la}',OPEN[la] in r[1])
    B=await phone(b,lb,U+r[0],ua=ANDROID); await B.wait_for_timeout(900); ck(f'{k} B ({lb}) opens the link and lands on sign-up',await until(B,"location.pathname.endsWith('shomer.html')"))
    ck(f'{k} B on Android in a browser: Google Play is offered before signing up',await until(B,seen('ob-play'))); await B.evaluate("setLang('%s')"%lb); await B.wait_for_timeout(600); await B.screenshot(path=f'{OUT}/{lb}-play-invited.png')
    ck(f'{k} B: Google Play opens the right page',await B.evaluate("document.getElementById('ob-play-go').href")=='https://play.google.com/store/apps/details?id=il.co.shomerapp'); await B.click('#ob-play-x'); ck(f'{k} B: "Continue here" puts it away',not await B.evaluate(seen('ob-play')))
    ck(f'{k} B signs up',await signup(B,BN,'0500000012')); ck(f'{k} B sees who invited them and approves',await approve(B)); await until(B,"FB._authReady===true"); B.uid=await B.evaluate("FB.uid")
    ok=await until(B,"window._obInv&&"+seen('step2'),15); d=await B.evaluate("[document.getElementById('ob-h2').textContent,document.getElementById('ob-inv-ok').textContent,ageAskIsOpen(),!!document.querySelector('.tour-ov.on')]"); ck(f'{k} B gets the same step right after approving',ok and d[0]==STEP[lb] and await B.evaluate(seen('ob-inv-ok')),d); ck(f'{k} B: nothing else opens over it',not d[2] and not d[3])
    await B.wait_for_timeout(3500); await B.screenshot(path=f'{OUT}/{lb}-step-joined.png'); ck(f'{k} B: it fits the phone',await B.evaluate("document.documentElement.scrollWidth<=innerWidth&&document.getElementById('ob-inv-later').getBoundingClientRect().bottom<=innerHeight"),await B.evaluate("document.getElementById('ob-inv-later').getBoundingClientRect().bottom"))
    ck(f'{k} before A confirms, nobody is linked',not await B.evaluate("sosReachCount()") and not await A.evaluate("sosReachCount()"))
    ck(f'{k} A is asked "is this who you invited?"',await until(A,seen('invconf-bar'))); await A.wait_for_timeout(300); await A.screenshot(path=f'{OUT}/{la}-confirm.png'); ck(f'{k} the question is in {la}',(la=='en') or not re.search('[A-Za-z]{4,}',(await A.evaluate("document.getElementById('invconf-bar').innerText")).replace('SH✡MER','').replace(BN,'')),await A.evaluate("document.getElementById('invconf-bar').innerText")); ck(f'{k} A: no false "different number" warning about a group link',not await A.evaluate("/⚠️/.test(document.getElementById('invconf-bar').innerText)")); ck(f'{k} A sees the name exactly as B typed it',await A.evaluate("document.querySelector('#invconf-bar b').textContent")==BN); await A.evaluate("document.getElementById('invconf-yes').click()")
    ck(f'{k} A and B are linked both ways',await until(A,"sosReachCount()===1") and await until(B,"sosReachCount()===1",30))
    r=await send(B); ck(f'{k} B sends an invite from that step',r and r[0],r and r[1]); 
    if not (r and r[0]): return
    ck(f'{k} the invite says when the alert arrives, in {lb}',OPEN[lb] in r[1])
    C=await phone(b,lc,U+r[0],ua=IPHONE); await C.wait_for_timeout(900); ck(f'{k} C ({lc}) on an iPhone: no Google Play box',await until(C,"typeof obPlayDue==='function'") and not await C.evaluate(seen('ob-play')))
    ck(f'{k} C signs up',await signup(C,CN,'0500000013')); ck(f'{k} C approves',await approve(C)); await until(C,"FB._authReady===true"); C.uid=await C.evaluate("FB.uid"); ck(f'{k} C gets the step too',await until(C,"window._obInv&&"+seen('ob-inv-ok'),15)); cs=await C.evaluate("document.getElementById('ob-inv-ok').textContent"); ck(f'{k} C sees the whole name of B, kept apart from the sentence',('\u2068'+BN+'\u2069') in cs,cs); await C.wait_for_timeout(600); await C.screenshot(path=f'{OUT}/{lc}-step-joined.png')
    await C.click('#ob-inv-later'); ck(f'{k} C taps "Later" and is on the map',await until(C,"!window._obInv&&getComputedStyle(document.getElementById('ob')).display==='none'")); ck(f'{k} C: "Later" sent nothing',await C.evaluate("__open.length")==0)
    ck(f'{k} B is asked about C and confirms',await until(B,seen('invconf-bar'))); ck(f'{k} B sees the name exactly as C typed it',await B.evaluate("document.querySelector('#invconf-bar b').textContent")==CN)
    if k=='1': await B.wait_for_timeout(300); await B.screenshot(path=f'{OUT}/name-mixed-{lb}.png')
    await B.evaluate("document.getElementById('invconf-yes').click()"); ck(f'{k} B and C are linked both ways',await until(B,"sosReachCount()===2") and await until(C,"sosReachCount()===1",30))
    P={'A':A,'B':B,'C':C}; pr=db('pairs') or {}; ck(f'{k} the server holds exactly A-B and B-C',{x:sorted(y for y in P if P[y].uid in (pr.get(P[x].uid) or {})) for x in P}=={'A':['B'],'B':['A','C'],'C':['B']})
    for q in P.values(): await until(q,"FB._pairedUids&&Object.keys(FB._pairedUids).length>0",20)
    await sos('A',P,['B'],k); await sos('C',P,['B'],k); await sos('B',P,['A','C'],k)
    for q in P.values(): await until(q,"!(SS.loop&&SS.loop.q&&SS.loop.q.length)",60)
    lp=((db('analytics') or {}).get('loop') or {}); t={}
    for x in lp.values():
        for m in x: t[m]=t.get(m,0)+x[m]
    if OLD: ck(f'{k} older database rules: the counts are refused, everything above still works',not lp,lp)
    else: ck(f'{k} the totals are right',t=={'new':3,'src_whatsapp':1,'src_invite':2,'sent':2,'sent24':2,'joined':2,'linked':2,'had24':3},t); ck(f'{k} the totals hold no person',all(isinstance(v,int) for x in lp.values() for v in x.values()))
    await C.reload(wait_until='domcontentloaded'); await C.wait_for_timeout(4000); ck(f'{k} C opens it again: the step does not come back',not await C.evaluate("!!window._obInv")); 
    ck(f'{k} no page errors',not (A.errs+B.errs+C.errs),A.errs+B.errs+C.errs); [await q.context.close() for q in P.values()]
async def edges(b):
    db('','DELETE'); now=int(time.time()*1000)
    # the invite is no longer good: the step still comes, without "approved"
    for lang in ('he','en','ar'):
        db('invites/gdead0001','PUT',{'fromUid':'someone','ts':now,'name':'Dana|972500000011||','acceptedBy':'other'})
        p=await phone(b,lang,U+'i/?g=gdead0001&c=1234'); await signup(p,'Eve','050000002'+str(len(lang)+('he','en','ar').index(lang))); ok=await until(p,"gdInviteMsg._kind==='used'",30); await p.evaluate("gdDeclineInvite()"); ck(f'{lang} a used invite: closing it brings the step, with no "approved" line',ok and await until(p,"window._obInv&&"+seen('step2'),5) and not await p.evaluate(seen('ob-inv-ok')))
        await p.evaluate("sosNativeCdOK=function(){return false}; triggerSOS('manual')"); ck(f'{lang} an SOS closes the step at once',await until(p,"!window._obInv&&sosPhase==='countdown'",3)); await p.evaluate("cancelCountdown('test')"); await p.context.close()
    # someone who has been here for a while accepts an invite: the small card, as before, not the full step
    st={'onboarded':True,'lang':'en','user':{'name':'Old','phone':'972500000031','inviteName':'Old'},'ageAsked':True,'security':{'phoneVerified':True},'consent':{'share':True,'tos':True,'ts':1,'ver':'2026-07-10-draft'},'_lastVerSeen':'v481'}
    keep="try{ if(!localStorage.getItem('shomer_state_v1')){ localStorage.setItem('shomer_state_v1',%s); localStorage.setItem('shomerTourDone','1'); } }catch(e){}"%json.dumps(json.dumps(st))
    db('invites/gold000001','PUT',{'fromUid':'someone','ts':now,'name':'Dana|972500000011||'})
    p=await phone(b,'en',U+'i/?g=gold000001&c=1234',init=keep); ok=await approve(p); await p.wait_for_timeout(4000); ck('someone already here approves an invite: no full step, the small card is queued',ok and await p.evaluate("!window._obInv&&!!(localStorage.getItem('shomer_invyours_pending')||document.getElementById('inv-bar'))")); await p.context.close()
    # Android in a browser with nobody: may still be told about the app. With a SHOMER: never (installing would start a new sign-in)
    p=await phone(b,'en',U+'shomer.html',ua=ANDROID,init=keep); await until(p,"typeof showGetAppBanner==='function'&&typeof MAP!=='undefined'"); await p.evaluate("popupTurn=function(){return true}; showGetAppBanner()"); ck('Android browser, no SHOMERs: the app banner can show',await p.evaluate("!!document.querySelector('.getapp-banner')"))
    await p.evaluate("document.querySelector('.getapp-banner').remove(); gdState().pairs.push({id:'x',token:'t',name:'Dana',linked:true}); showGetAppBanner()"); ck('Android browser, with a SHOMER: it never shows',not await p.evaluate("!!document.querySelector('.getapp-banner')")); await p.context.close()
    for lang in ('he','en','ar'):
        p=await phone(b,lang,U+'shomer.html',ua=ANDROID); await until(p,"typeof obPlayPaint==='function'"); await p.evaluate("setLang('%s')"%lang); await p.wait_for_timeout(1200); ck(f'{lang} Android browser, no invite: Google Play before signing up, and it fits',await p.evaluate(seen('ob-play')) and await p.evaluate("document.documentElement.scrollWidth<=innerWidth"),await p.evaluate("document.getElementById('ob-play-t').textContent")); await p.screenshot(path=f'{OUT}/{lang}-play-new.png'); await p.context.close()
    p=await phone(b,'en',U+'shomer.html',ua=ANDROID,init="window.Capacitor={isNativePlatform:function(){return true},getPlatform:function(){return 'android'},Plugins:{}};"); await p.wait_for_timeout(2500); ck('inside the Android app: no Google Play box',not await p.evaluate(seen('ob-play'))); await p.context.close()
    # the text for one person (add by phone), and Arabic
    p=await phone(b,'ar',U+'shomer.html',bot=True); await until(p,"typeof inviteTextFor==='function'"); await p.evaluate("setLang('ar')"); t=await p.evaluate("inviteTextFor('دانا','tok','1234')"); ck('the personal invite is in Arabic and says when the alert arrives',OPEN['ar'] in t and 'Join' not in t,t); await p.evaluate("loopStart()"); ck('a test robot is never counted',await p.evaluate("!SS.loop.q.length")); await p.context.close()
async def m():
    s=http.server.ThreadingHTTPServer(('127.0.0.1',PORT),H); threading.Thread(target=s.serve_forever,daemon=True).start()
    async with async_playwright() as pw:
        b=await pw.chromium.launch(args=['--no-sandbox','--disable-gpu'])
        try:
            if OLD: await chain(b,('en','he','ar'),'old')
            else:
                for k,l in (('1',('he','en','ar')),('2',('en','ar','he')),('3',('ar','he','en'))): await chain(b,l,k)
                await edges(b)
        except Exception as e: ck('the run itself',False,str(e)[:300])
    print(f'INVITE LOOP {"older rules " if OLD else ""}{sum(R)}/{len(R)}'); sys.exit(0 if all(R) and R else 1)
if __name__=='__main__': asyncio.run(m())
