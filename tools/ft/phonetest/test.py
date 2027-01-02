"""The test app for real phones, tried out first on a simulated one: phone 2 = the real Android app (native part of Google Play 1.0.209) locked, silent and swiped away,
phone 1 = the same page in a browser. Everything against the database emulator on this machine. (c) 2027 3Shamrocks Studio (Dave Markovich). All rights reserved."""
import asyncio, json, os, re, subprocess, sys, time, urllib.request
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'))
import ft_lib, websocket
from ft_lib import *
P='il.co.shomerapp.test'; REAL='il.co.shomerapp'
POP="(function(){var d=document.getElementById('jp-pop');return d&&d.offsetHeight>40?[d.classList.contains('ok')?'added':'waiting',d.innerText.replace(/\\s+/g,' ')]:null})()"
SIGN=[]; T00=time.time()   # every sign-in of every app, in order
class TH(H):
    def end_headers(s): s.send_header('Access-Control-Allow-Origin','*'); s.send_header('Access-Control-Allow-Headers','content-type,x-client-version,x-firebase-client,x-firebase-gmpid,authorization,x-firebase-appcheck,x-firebase-locale'); s.send_header('Access-Control-Allow-Private-Network','true'); super().end_headers()
    def do_OPTIONS(s): s.send_response(204); s.end_headers()
    def out(s,b,t='application/json',c=200):
        if s.command=='POST' and re.search('signUp|lookup|/v1/token',s.path): SIGN.append((round(time.time()-T00,1),re.search('signUp|lookup|token',s.path).group(0),''.join(re.findall(rb'(?:localId|user_id)": "(\w{8})',b)[0].decode() if re.findall(rb'(?:localId|user_id)": "(\w{8})',b) else '?'),'phone' if 'wv' in s.headers.get('User-Agent','') else 'browser'))
        super().out(b,t,c)
    def do_GET(s):
        f=SDK+'/'+s.path.split('?')[0].split('/')[-1]
        if s.path.startswith('/sdk/') and os.path.exists(f): return s.out(open(f,'rb').read(),'text/css' if f.endswith('.css') else 'text/javascript')
        http.server.SimpleHTTPRequestHandler.do_GET(s)
import http.server; ft_lib.H=TH
def sh(c,t=60):
    try: return subprocess.run(c,shell=True,capture_output=True,text=True,timeout=t).stdout
    except subprocess.TimeoutExpired: return ''
def ev(js,P=P):
    for k in range(20):
        pid=sh('adb shell pidof '+P).strip()
        try:
            sh('adb forward tcp:9222 localabstract:webview_devtools_remote_'+pid.split()[0]); l=[p for p in json.load(urllib.request.urlopen('http://127.0.0.1:9222/json',timeout=5)) if p.get('type')=='page']
            w=websocket.create_connection(l[0]['webSocketDebuggerUrl'],timeout=60,suppress_origin=True); w.send(json.dumps({'id':1,'method':'Runtime.evaluate','params':{'expression':js,'awaitPromise':True,'returnByValue':True}}))
            while True:
                m=json.loads(w.recv())
                if m.get('id')==1: w.close(); r=m.get('result',{}).get('result',{}); return r.get('value',r.get('description'))
        except Exception as e: err=e; time.sleep(3)
    return 'no page: '+str(err)[:80]
def etap(sel,t=40):
    """a real touch on the phone's own screen, in the middle of the element, and only if nothing lies over it"""
    js="(function(){ var e=document.querySelector(%s); if(!e||!e.offsetWidth) return ['missing']; var r=e.getBoundingClientRect(); if(r.top<0||r.bottom>innerHeight){ e.scrollIntoView({block:'center'}); r=e.getBoundingClientRect(); } var x=r.left+r.width/2,y=r.top+r.height/2,o=document.elementFromPoint(x,y); return [(o&&(o===e||e.contains(o)))?'ok':'covered by '+(o?(o.id||String(o.className)||o.tagName)+' in '+((o.closest('[id]')||{}).id):'nothing'),x,y]; })()"%json.dumps(sel); t0=time.time(); h=['missing']
    while time.time()-t0<t:
        h=ev(js); h=h if isinstance(h,list) else ['no page']
        if h[0]=='ok': break
        time.sleep(1.5)
    if h[0]!='ok': cap('covered'); return h[0]
    l=[p for p in json.load(urllib.request.urlopen('http://127.0.0.1:9222/json',timeout=5)) if p.get('type')=='page']; w=websocket.create_connection(l[0]['webSocketDebuggerUrl'],timeout=20,suppress_origin=True)
    for i,(k,q) in enumerate((('touchStart',[{'x':h[1],'y':h[2]}]),('touchEnd',[]))):
        w.send(json.dumps({'id':i+1,'method':'Input.dispatchTouchEvent','params':{'type':k,'touchPoints':q}}))
        while json.loads(w.recv()).get('id')!=i+1: pass
        time.sleep(.08)
    w.close(); return 'ok'
async def fixes():
    while True: await asyncio.to_thread(sh,'adb emu geo fix 35.017 31.92'); await asyncio.sleep(2)   # a phone outdoors gets its place again and again
async def evw(js,t,P=P):
    t0=time.time()
    while time.time()-t0<t:
        v=await asyncio.to_thread(ev,js,P)
        if v and not str(v).startswith('no page'): return v
        await asyncio.sleep(2)
    return None
SOUND=lambda: [x.strip()[:200] for x in sh('adb shell dumpsys audio').splitlines() if 'state:started' in x and ('USAGE_ALARM' in x or 'USAGE_MEDIA' in x and 'android.media.MediaPlayer' in x)]   # what really plays now
ALARM=lambda: bool(SOUND())
async def rings(want,t):
    t0=time.time()
    while time.time()-t0<t:
        if await asyncio.to_thread(ALARM)==want: return round(time.time()-t0,1)
        await asyncio.sleep(1)
    return None
def cap(n): sh('adb exec-out screencap -p > %s/android-%s.png'%(OUT,n))
LINE="((document.getElementById('pt-line')||{}).textContent||'')"
async def go():
    start_server(); db('','DELETE')
    # today's own app is on the same phone, in use, with a SHOMER of its own: nothing of the test may reach either of them
    sh('adb shell am start -n %s/il.co.shomerapp.MainActivity'%REAL); await evw("typeof SS!=='undefined'&&!!localStorage",90,REAL); real=uid('RealShomer'); rs=st('he',**{'user':{'name':'Real','phone':'972500000555','ageBand':'18_39'}}); rs['circles']=[{'id':'c1','name':'Family','type':'family'}]
    rs['SHOMER']={'myName':'Real','myCode':'','pairs':[{'id':'gR','token':'tokreal','name':'RealShomer','rel':'','shareToThem':True,'seeThem':True,'addedTs':1,'initiator':True,'pending':False,'partnerUid':real,'linked':True}]}; rs['circleMembers']=[{'id':'mR','cid':'c1','name':'RealShomer','phoneCanon':'972500000556','registered':True,'partnerUid':real,'pairId':'gR','pending':False,'shareTo':True,'seeThem':True}]; rs['sosSalt']='saltReal'; rs['partnerSalts']={real:'saltRealShomer'}
    await asyncio.to_thread(ev,"localStorage.setItem('shomer_state_v1',%s);localStorage.setItem('shomerTourDone','1');setTimeout(function(){location.reload()},50);1"%json.dumps(json.dumps(rs)),REAL); me=await evw("typeof FB!=='undefined'&&FB._authReady&&SS.onboarded&&gdState().pairs.length===1&&FB.uid",60,REAL)
    for x,y in((me,real),(real,me)): db('pairs/%s/%s'%(x,y),'PUT',{'name':'x','token':'tokreal','ts':1})
    v=await evw("typeof APP_VER!=='undefined'&&[APP_VER,shomerIsNative(),location.hostname]",20,REAL); await asyncio.sleep(12); me2=await asyncio.to_thread(ev,"FB.uid",REAL); print('NOTE real app, account at first and 12 seconds later:',me,me2,SIGN,flush=True)
    if me2!=me: db('pairs/'+me,'DELETE'); db('pairs/%s/%s'%(real,me),'DELETE'); me=me2; db('pairs/%s/%s'%(me,real),'PUT',{'name':'x','token':'tokreal','ts':1}); db('pairs/%s/%s'%(real,me),'PUT',{'name':'x','token':'tokreal','ts':1}); await asyncio.sleep(4)
    cap('real-app'); ck("today's own app stands on the same phone, in use, with a SHOMER of its own",bool(me) and v and v[1],[v,bool(me)]); mine=lambda: json.dumps({k:{x:y for x,y in z.items() if (me or '?') in x+json.dumps(y) or real in x+json.dumps(y)} for k,z in (db('') or {}).items() if isinstance(z,dict) and k in('pairs','sos','ping','alarms','palerts','councilsos') and any((me or '?') in x+json.dumps(y) or real in x+json.dumps(y) for x,y in z.items())},sort_keys=True); was=mine()
    notes=lambda: sorted(set(re.findall(r'NotificationRecord\([^\n]*?pkg=%s [^\n]*?key=(\S+?): Notification\(channel=(\S+)'%re.escape(REAL),sh('adb shell dumpsys notification --noredact')))); nwas=notes(); print('NOTE standing notices of the real app before the test:',nwas,flush=True)   # its own permanent notice, no alert
    sh('adb shell input keyevent KEYCODE_HOME'); sh('adb shell settings put secure location_mode 0'); sh('adb shell cmd location set-location-enabled false')   # phone 2 has its location off, as in the session
    sh('adb shell am start -n %s/il.co.shomerapp.MainActivity'%P); q=await evw("!!document.getElementById('pt-2')",90); cap('pick'); ck('phone 2 asks only which phone it is',q); await asyncio.to_thread(etap,'#pt-2')
    v=await evw("typeof APP_VER!=='undefined'&&typeof SS!=='undefined'&&SS.onboarded&&[APP_VER,shomerIsNative(),window._volNativeVer||0,SS.user.name,location.hostname]",60); ck('phone 2: the next version, in the real Android app, as "Test 2"',bool(v) and v[1] is True and v[3]=='Test 2',v)
    async with async_playwright() as pw:
        b=await pw.chromium.launch(args=['--no-sandbox','--disable-gpu','--autoplay-policy=no-user-gesture-required']); c=await b.new_context(viewport={'width':390,'height':844},locale='he-IL',timezone_id='Asia/Jerusalem',has_touch=True,service_workers='block',permissions=['geolocation'],geolocation={'latitude':31.92,'longitude':35.017,'accuracy':12}); A=await c.new_page(); A.errs=[]; A.on('pageerror',lambda e:A.errs.append(str(e)[:200])); u='http://localhost:8870/index.html'
        await c.add_init_script("Object.defineProperty(Navigator.prototype,'webdriver',{get:function(){return false;}});"); await A.goto(u,wait_until='domcontentloaded'); await A.screenshot(path=OUT+'/phone1-pick.png'); await A.click('#pt-1'); await ready(A)
        q=await until(A,"!!document.getElementById('council-ask')",30); await A.screenshot(path=OUT+'/phone1-council.png'); await A.wait_for_timeout(1500); r=await tap(A,'#council-ask [data-a="yes"]') if q else 'not asked'; ck('phone 1 is asked about our demo place, and one tap agrees',r=='ok',r)
        g=await evw("document.getElementById('gd-accept').getAttribute('aria-hidden')==='false'",60); k=await evw("gdFillIdentity._ok&&!document.getElementById('gd-accept-yes').disabled&&document.getElementById('gd-accept').innerText",60); cap('join'); ck('phone 2 finds phone 1 by itself and asks whether to join, with no code to type',g and k and 'Test 1' in k,str(k)[:200]); bar="!!(document.getElementById('loc-bar')&&document.getElementById('loc-bar').offsetHeight>20)"; over=[]
        for _ in range(16): over.append(await asyncio.to_thread(ev,bar)); await asyncio.sleep(3)
        cap('join-location-off'); ck('location off on phone 2, the invite open for 48 seconds: no card lies over it',not any(x is True for x in over) and await asyncio.to_thread(ev,"userLat==null"),over); z=await asyncio.to_thread(etap,'#gd-accept-yes'); ck('a real touch on Join works, nothing lies over it',z=='ok',z)
        w2=await evw(POP,20); cap('waiting'); ck('phone 2: the pop-up says that it waits for the yes',bool(w2) and w2[0]=='waiting' and 'Test 1' in w2[1],w2)
        y=await until(A,"!!document.getElementById('invconf-yes')",40); await A.wait_for_timeout(1200); await A.screenshot(path=OUT+'/phone1-confirm.png'); r=await tap(A,'#invconf-yes') if y else 'not asked'; ck('phone 1 confirms with one tap',r=='ok',r)
        await until(A,"(%s||[])[0]==='added'"%POP,30); await A.wait_for_timeout(2600); p1=await A.evaluate(POP); await A.screenshot(path=OUT+'/phone1-added.png'); await evw("(%s||[])[0]==='added'"%POP,40); await asyncio.sleep(2.5); p2=await asyncio.to_thread(ev,POP); cap('added'); ck('both phones show that they were added, each with the name of the other',bool(p1) and p1[0]=='added' and 'Test 2' in p1[1] and bool(p2) and p2[0]=='added' and 'Test 1' in p2[1],[p1,p2])
        r=[await tap(A,'#jp-pop .jp-go') if p1 else 'no pop-up',await asyncio.to_thread(etap,'#jp-pop .jp-go')]; await A.wait_for_timeout(900); ck('one tap closes it on both',r==['ok','ok'] and not await A.evaluate(POP) and not await asyncio.to_thread(ev,POP),r); lb=await evw(bar,45); print('NOTE the location card comes after the invite, not over it:',lb,flush=True); sh('adb shell settings put secure location_mode 3'); sh('adb shell cmd location set-location-enabled true'); sh('adb emu geo fix 35.017 31.92')
        a=await until(A,LINE+".indexOf('ready')>0",40); b2=await evw(LINE+".indexOf('ready')>0",40); ck('both say that they are ready',a and b2,[await A.evaluate(LINE),await asyncio.to_thread(ev,LINE)]); pr={k:x for k,x in (db('pairs') or {}).items() if k not in(me,real)}; print('NOTE sign-ins so far:',SIGN,flush=True); ck('the two test phones are linked to each other and to nobody else',len(pr)==2 and all(len(x)==1 for x in pr.values()),{k:list(x) for k,x in pr.items()})
        cap('ready'); await asyncio.sleep(12); ck('nothing rings before an SOS',not ALARM())
        print('NOTE sound',sh('adb shell cmd media_session volume --stream 2 --set 0')[-80:],sh("adb shell dumpsys audio | grep -m1 'mode (external)'").strip(),flush=True); sh('adb shell input keyevent KEYCODE_HOME'); await asyncio.sleep(2); rc=sh('adb shell dumpsys activity recents'); tid=re.search(r'#(\d+) type=standard[^\n]*'+re.escape(P)+r'|Task\{\S+ #(\d+)[^\n]*'+re.escape(P),rc); tid=tid and (tid.group(1) or tid.group(2)); print('NOTE recents',[x.strip()[:160] for x in rc.splitlines() if P in x][:4],flush=True); sh('adb shell am stack remove %s'%tid); await asyncio.sleep(2); gone=P not in sh('adb shell dumpsys activity recents | grep -i "Recent #"'); sh('adb shell input keyevent KEYCODE_SLEEP'); await asyncio.sleep(4); w=sh('adb shell dumpsys power | grep -m1 mWakefulness=').strip(); ck('phone 2 is swiped away and its screen is off',gone and 'Awake' not in w,[tid,gone,w])
        await A.evaluate("document.querySelectorAll('.sheet.open').forEach(function(e){cl(e.id)})"); r=await tap(A,'#sos-btn'); on=await until(A,"sosPhase==='active'",25); t=await rings(True,150); await asyncio.sleep(3); w=sh('adb shell dumpsys power | grep -m1 mWakefulness=').strip(); snd=SOUND(); card='shomer_guard' in sh('adb shell dumpsys notification --noredact | grep -i channel=shomer_guard'); vol=sh("adb shell dumpsys audio | grep -A4 -m1 'STREAM_ALARM'").strip().replace('\n',' ')[:160]; cap('rings'); ck('SOS on phone 1: the locked, silent, swiped-away phone 2 rings',r=='ok' and on and t is not None,[r,on,'seconds',t,w,vol,snd[:2],'card on the lock screen',card]); ck('within 2 minutes',t is not None and t<=120,t)
        rows=[k for k in (db('dashfeed') or {}) if k.startswith('sf_')]; ck('one call for the council screen, with the exact place by consent',len(rows)==1 and len(db('councilsos') or {})==1,[rows,len(db('councilsos') or {})]); to=set((db('ping') or {}).keys()); own=[x for x in notes() if x[0] not in [y[0] for y in nwas] or not re.match('shomer-updates|shomer_guard$',x[1])]; print('NOTE and during the SOS of the test app:',notes(),flush=True); ck("the real app beside it: no SOS, no alert, and nothing of its person or that person's SHOMER was touched",mine()==was and await asyncio.to_thread(lambda: me not in json.dumps(db('sos') or {}) and real not in json.dumps([db('ping'),db('alarms'),db('palerts')])) and not own,[own,mine()[:300] if mine()!=was else 'same']); ck('the alert went to the one linked phone and to nobody else',to<=set(pr),[list(to)])
        await A.screenshot(path=OUT+'/phone1-sos.png'); r=await tap(A,'.strobe-stop'); off=await until(A,"sosPhase==='idle'",10); t=await rings(False,120); ck('Stop: phone 2 goes quiet by itself',r=='ok' and off and t is not None,[r,off,'seconds',t]); ck('and the exact place is gone',not db('councilsos'))
        await A.wait_for_timeout(4000); await A.screenshot(path=OUT+'/phone1-stopped.png'); r=await tap(A,'.sheet.open .sh-x'); ck('the list that opened with the SOS closes with one tap',r=='ok',r); await A.wait_for_timeout(1500); await A.screenshot(path=OUT+'/phone1-after.png'); sh('adb shell input keyevent KEYCODE_SLEEP'); await A.wait_for_timeout(62000); await c.set_offline(True); await A.evaluate("document.querySelectorAll('#drill-ov,.drill-card').forEach(function(e){e.remove()})"); r=await tap(A,'#sos-btn'); on=await until(A,"sosPhase==='active'",25); await A.wait_for_timeout(5000); await A.screenshot(path=OUT+'/phone1-offline.png'); tx=await A.evaluate("document.getElementById('sos-strobe').innerText"); ck('no internet on phone 1: it says that the SOS was not sent yet',on and 'עוד לא נשלח' in tx,[r,tx[:120]]); ck('and phone 2 is quiet',not ALARM())
        await c.set_offline(False); t=await rings(True,150); cap('rings-again'); ck('the internet is back: phone 2 rings',on and t is not None,t); await tap(A,'.strobe-stop'); t=await rings(False,120); ck('Stop again: quiet',t is not None,t); ck('no errors on phone 1',not A.errs,A.errs[:3])
        # the other way round, after a wrong start: both phones begin again, now the real Android app presses SOS, every tap a real touch
        await c.close(); sh('adb shell am force-stop '+P); sh('adb shell pm clear '+P); [sh('adb shell pm grant %s android.permission.%s'%(P,x)) for x in('ACCESS_FINE_LOCATION','ACCESS_COARSE_LOCATION','POST_NOTIFICATIONS')]; sh('adb shell input keyevent KEYCODE_WAKEUP'); sh('adb shell wm dismiss-keyguard'); sh('adb shell settings put secure location_mode 3'); sh('adb shell cmd location set-location-enabled true'); sh('adb emu geo fix 35.017 31.92'); geo=asyncio.ensure_future(fixes()); sh('adb shell am start -n %s/il.co.shomerapp.MainActivity'%P); await evw("!!document.getElementById('pt-1')",90); r=await asyncio.to_thread(etap,'#pt-1'); ck('again from the start: the real app is phone 1',r=='ok',r)
        c=await b.new_context(viewport={'width':390,'height':844},locale='he-IL',timezone_id='Asia/Jerusalem',has_touch=True,service_workers='block',permissions=['geolocation'],geolocation={'latitude':31.92,'longitude':35.017,'accuracy':12}); await c.add_init_script("Object.defineProperty(Navigator.prototype,'webdriver',{get:function(){return false;}});"); B=await c.new_page(); B.errs=[]; B.on('pageerror',lambda e:B.errs.append(str(e)[:200])); await B.goto(u,wait_until='domcontentloaded')
        # the app behind the question runs already, as somebody new. In run 53288992155 what it saved in its last moment replaced "Test 2", and phone 2 stood at the sign-up. Here it always saves at the worst moment; first without the guard, to see that this is the cause
        SAVE="window.addEventListener('pagehide',function(){ saveStore(); })"; WHO="(function(){ try{ return JSON.parse(localStorage.getItem('shomer_state_v1')).user.name }catch(e){ return 'nobody' } })()"
        cx=await b.new_context(viewport={'width':390,'height':844},locale='he-IL',service_workers='block'); await cx.add_init_script("Object.defineProperty(Storage.prototype,'setItem',{value:Storage.prototype.setItem,writable:false})"); X=await cx.new_page(); await X.goto(u,wait_until='domcontentloaded'); await X.wait_for_timeout(2500); await X.evaluate(SAVE); await X.click('#pt-2'); await X.wait_for_timeout(3000); w0=await X.evaluate(WHO); await cx.close()
        await B.wait_for_timeout(2500); await B.evaluate(SAVE); await B.click('#pt-2'); await B.wait_for_timeout(1500); w1=await B.evaluate(WHO); ck('the app saves at the very moment phone 2 is chosen: "Test 2" stays (without the guard it is lost)',w1=='Test 2' and w0!='Test 2',[w0,w1]); await ready(B)
        r=await asyncio.to_thread(etap,'#council-ask [data-a="yes"]',60); ck('phone 1, real app: the question about our demo place, one touch',r=='ok',r)
        k=await until(B,"gdFillIdentity._ok&&document.getElementById('gd-accept').getAttribute('aria-hidden')==='false'",60); r=await tap(B,'#gd-accept-yes') if k else 'not asked'; ck('phone 2 takes the newest invite, not the one of the first start',r=='ok',[r,list(x for x in (db('invites') or {}) if x.startswith('g'))])
        r=await asyncio.to_thread(etap,'#invconf-yes',60); await asyncio.sleep(3); cap('p1-linked'); ck('phone 1, real app: confirms with one touch',r=='ok',r); a=await evw(LINE+".indexOf('ready')>0",40); ck('both are ready again',a and await until(B,LINE+".indexOf('ready')>0",40),await asyncio.to_thread(ev,LINE))
        await asyncio.sleep(3); q1=await evw("(%s||[])[0]==='added'"%POP,20); cap('p1-added'); q2=await until(B,"(%s||[])[0]==='added'"%POP,20); ck('added again, on both phones, and it stays open on phone 1: SOS has to work over it',q1 and q2,[q1,q2]); op=await asyncio.to_thread(ev,"[].map.call(document.querySelectorAll('.sheet.open'),function(e){return e.id}).join()"); print('NOTE open on phone 1 before the SOS:',op,flush=True)
        if op: r=await asyncio.to_thread(etap,'.sheet.open .sh-x'); ck('the open list closes with one touch',r=='ok',r); await asyncio.sleep(1)
        r=await asyncio.to_thread(etap,'#sos-btn'); on=await evw("sosPhase==='active'",30); cap('p1-sos'); q=await until(B,"!!document.querySelector('.in-sos')&&/Test 1/.test(document.querySelector('.in-sos').innerText)",60); await B.screenshot(path=OUT+'/phone2-gets-sos.png'); ck('a real touch on SOS in the real app: the SOS runs',r=='ok' and on,[r,on]); ck('and phone 2 shows it',q); t0=time.time(); rows=[]
        while not rows and time.time()-t0<30: rows=list(db('councilsos') or {}); await asyncio.sleep(.5)
        ck('with the exact place for our demo place, within 30 seconds',len(rows)==1,[rows,round(time.time()-t0,1),await asyncio.to_thread(ev,"[userLat,userLng]")])
        r=await asyncio.to_thread(etap,'.strobe-stop'); off=await evw("sosPhase==='idle'",15); await asyncio.sleep(5); ck('a real touch on Stop ends it',r=='ok' and off and not db('councilsos'),[r,off])
        ids=[await asyncio.to_thread(ev,'FB.uid'),await B.evaluate('FB.uid')]; r=await asyncio.to_thread(etap,'#pt-line'); await asyncio.sleep(1); tx=await asyncio.to_thread(ev,LINE); await asyncio.to_thread(etap,'#pt-line'); e1=await evw("/This test is over/.test(document.body.innerText)",40); cap('p1-finished'); await B.click('#pt-line'); await B.wait_for_timeout(500); await B.click('#pt-line'); e2=await until(B,"/This test is over/.test(document.body.innerText)",40); ck('two taps on the yellow line end the test on both phones',e1 and e2 and 'Tap again' in str(tx),[tx,e1,e2])
        await asyncio.sleep(4); ck("at the end: the real app's person and link are exactly as before the test",mine()==was,None if mine()==was else [was[:200],mine()[:200]]); D=db('') or {}; left={k:[x for x,v in D[k].items() if any(i in x or i in json.dumps(v) for i in ids)] for k in D if isinstance(D[k],dict)}; left={k:v for k,v in left.items() if v}; print('NOTE left on the server by these two:',json.dumps(left)[:700],flush=True); ck('no person, link, invite, place or SOS of theirs is left on the server, only the "deleted" mark and the limits',set(left)<={'rl','tombstones','analytics'},left); print('NOTE closed calls left in the list:',[k for k,v in (D.get('dashfeed') or {}).items() if k.startswith('sf_')],flush=True)
        d=await b.new_context(); await d.add_init_script("(function(){var D=Date,o=40*864e5;Date=class extends D{constructor(...a){super(...(a.length?a:[D.now()+o]))} static now(){return D.now()+o}};})()"); E=await d.new_page(); await E.goto(u,wait_until='commit'); await E.wait_for_timeout(1500); x=await E.evaluate("document.body.innerText"); ck('after the last day it only says that the test is over','This test is over' in x and not await E.evaluate("typeof APP_VER!=='undefined'"),x[:80]); await b.close()
asyncio.run(go()); done('TEST APP')
