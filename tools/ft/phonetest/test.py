"""The test app for real phones, tried out first on a simulated one: phone 2 = the real Android app (native part of Google Play 1.0.209) locked, silent and swiped away,
phone 1 = the same page in a browser. Everything against the database emulator on this machine. (c) 2027 3Shamrocks Studio (Dave Markovich). All rights reserved."""
import asyncio, json, os, re, subprocess, sys, time, urllib.request
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'))
import ft_lib, websocket
from ft_lib import *
P='il.co.shomerapp.test'
class TH(H):
    def end_headers(s): s.send_header('Access-Control-Allow-Origin','*'); s.send_header('Access-Control-Allow-Headers','content-type,x-client-version,x-firebase-client,x-firebase-gmpid,authorization,x-firebase-appcheck,x-firebase-locale'); s.send_header('Access-Control-Allow-Private-Network','true'); super().end_headers()
    def do_OPTIONS(s): s.send_response(204); s.end_headers()
    def do_GET(s):
        f=SDK+'/'+s.path.split('?')[0].split('/')[-1]
        if s.path.startswith('/sdk/') and os.path.exists(f): return s.out(open(f,'rb').read(),'text/css' if f.endswith('.css') else 'text/javascript')
        http.server.SimpleHTTPRequestHandler.do_GET(s)
import http.server; ft_lib.H=TH
def sh(c,t=60):
    try: return subprocess.run(c,shell=True,capture_output=True,text=True,timeout=t).stdout
    except subprocess.TimeoutExpired: return ''
def ev(js):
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
async def evw(js,t):
    t0=time.time()
    while time.time()-t0<t:
        v=await asyncio.to_thread(ev,js)
        if v and not str(v).startswith('no page'): return v
        await asyncio.sleep(2)
    return None
SOUND=lambda: [x.strip()[:200] for x in sh('adb shell dumpsys audio').splitlines() if 'state:started' in x and ('USAGE_ALARM' in x or 'USAGE_MEDIA' in x)]   # what really plays now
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
    sh('adb shell dumpsys deviceidle whitelist +'+P); sh('adb shell am start -n %s/il.co.shomerapp.MainActivity'%P); q=await evw("!!document.getElementById('pt-2')",90); cap('pick'); ck('phone 2 asks only which phone it is',q); await asyncio.to_thread(ev,"document.getElementById('pt-2').click()")
    v=await evw("typeof APP_VER!=='undefined'&&typeof SS!=='undefined'&&SS.onboarded&&[APP_VER,shomerIsNative(),window._volNativeVer||0,SS.user.name,location.hostname]",60); ck('phone 2: the next version, in the real Android app, as "Test 2"',bool(v) and v[1] is True and v[3]=='Test 2',v)
    async with async_playwright() as pw:
        b=await pw.chromium.launch(args=['--no-sandbox','--disable-gpu','--autoplay-policy=no-user-gesture-required']); c=await b.new_context(viewport={'width':390,'height':844},locale='he-IL',timezone_id='Asia/Jerusalem',has_touch=True,service_workers='block',permissions=['geolocation'],geolocation={'latitude':31.92,'longitude':35.017,'accuracy':12}); A=await c.new_page(); A.errs=[]; A.on('pageerror',lambda e:A.errs.append(str(e)[:200])); u='http://localhost:8870/index.html'
        await c.add_init_script("Object.defineProperty(Navigator.prototype,'webdriver',{get:function(){return false;}});"); await A.goto(u,wait_until='domcontentloaded'); await A.screenshot(path=OUT+'/phone1-pick.png'); await A.click('#pt-1'); await ready(A)
        q=await until(A,"!!document.getElementById('council-ask')",30); await A.screenshot(path=OUT+'/phone1-council.png'); await A.wait_for_timeout(1500); r=await tap(A,'#council-ask [data-a="yes"]') if q else 'not asked'; ck('phone 1 is asked about our demo place, and one tap agrees',r=='ok',r)
        g=await evw("document.getElementById('gd-accept').getAttribute('aria-hidden')==='false'",60); k=await evw("gdFillIdentity._ok&&!document.getElementById('gd-accept-yes').disabled&&document.getElementById('gd-accept').innerText",60); cap('join'); ck('phone 2 finds phone 1 by itself and asks whether to join, with no code to type',g and k and 'Test 1' in k,str(k)[:200]); await asyncio.to_thread(ev,"document.getElementById('gd-accept-yes').click()")
        y=await until(A,"!!document.getElementById('invconf-yes')",40); await A.screenshot(path=OUT+'/phone1-confirm.png'); r=await tap(A,'#invconf-yes') if y else 'not asked'; ck('phone 1 confirms with one tap',r=='ok',r)
        a=await until(A,LINE+".indexOf('ready')>0",40); b2=await evw(LINE+".indexOf('ready')>0",40); ck('both say that they are ready',a and b2,[await A.evaluate(LINE),await asyncio.to_thread(ev,LINE)]); pr=db('pairs') or {}; ck('two people are linked, and nobody else exists',len(pr)==2 and all(len(x)==1 for x in pr.values()),{k:list(x) for k,x in pr.items()})
        cap('ready'); await asyncio.sleep(20); ck('nothing rings before an SOS',not ALARM())
        print('NOTE sound',sh('adb shell cmd media_session volume --stream 2 --set 0')[-80:],sh("adb shell dumpsys audio | grep -m1 'mode (external)'").strip(),flush=True); sh('adb shell input keyevent KEYCODE_HOME'); await asyncio.sleep(2); rc=sh('adb shell dumpsys activity recents'); tid=re.search(r'#(\d+) type=standard[^\n]*'+re.escape(P)+r'|Task\{\S+ #(\d+)[^\n]*'+re.escape(P),rc); tid=tid and (tid.group(1) or tid.group(2)); print('NOTE recents',[x.strip()[:160] for x in rc.splitlines() if P in x][:4],flush=True); sh('adb shell am stack remove %s'%tid); await asyncio.sleep(2); gone=P not in sh('adb shell dumpsys activity recents | grep -i "Recent #"'); sh('adb shell input keyevent KEYCODE_SLEEP'); await asyncio.sleep(4); w=sh('adb shell dumpsys power | grep -m1 mWakefulness=').strip(); ck('phone 2 is swiped away and its screen is off',gone and 'Awake' not in w,[tid,gone,w])
        await A.evaluate("document.querySelectorAll('.sheet.open').forEach(function(e){cl(e.id)})"); r=await tap(A,'#sos-btn'); on=await until(A,"sosPhase==='active'",25); t=await rings(True,150); await asyncio.sleep(3); w=sh('adb shell dumpsys power | grep -m1 mWakefulness=').strip(); snd=SOUND(); card='shomer_guard' in sh('adb shell dumpsys notification --noredact | grep -i channel=shomer_guard'); vol=sh("adb shell dumpsys audio | grep -A4 -m1 'STREAM_ALARM'").strip().replace('\n',' ')[:160]; cap('rings'); ck('SOS on phone 1: the locked, silent, swiped-away phone 2 rings',r=='ok' and on and t is not None,[r,on,'seconds',t,w,vol,snd[:2],'card on the lock screen',card]); ck('within 2 minutes',t is not None and t<=120,t)
        rows=[k for k in (db('dashfeed') or {}) if k.startswith('sf_')]; ck('one call for the council screen, with the exact place by consent',len(rows)==1 and len(db('councilsos') or {})==1,[rows,len(db('councilsos') or {})]); to=set((db('ping') or {}).keys()); ck('the alert went to the one linked phone and to nobody else',to<=set(pr),[list(to)])
        await A.screenshot(path=OUT+'/phone1-sos.png'); r=await tap(A,'.strobe-stop'); off=await until(A,"sosPhase==='idle'",10); t=await rings(False,120); ck('Stop: phone 2 goes quiet by itself',r=='ok' and off and t is not None,[r,off,'seconds',t]); ck('and the exact place is gone',not db('councilsos'))
        await A.wait_for_timeout(4000); await A.screenshot(path=OUT+'/phone1-stopped.png'); r=await tap(A,'.sheet.open .sh-x'); ck('the list that opened with the SOS closes with one tap',r=='ok',r); await A.wait_for_timeout(1500); await A.screenshot(path=OUT+'/phone1-after.png'); sh('adb shell input keyevent KEYCODE_SLEEP'); await A.wait_for_timeout(62000); await c.set_offline(True); await A.evaluate("document.querySelectorAll('#drill-ov,.drill-card').forEach(function(e){e.remove()})"); r=await tap(A,'#sos-btn'); on=await until(A,"sosPhase==='active'",25); await A.wait_for_timeout(5000); await A.screenshot(path=OUT+'/phone1-offline.png'); tx=await A.evaluate("document.getElementById('sos-strobe').innerText"); ck('no internet on phone 1: it says that the SOS was not sent yet',on and 'עוד לא נשלח' in tx,[r,tx[:120]]); ck('and phone 2 is quiet',not ALARM())
        await c.set_offline(False); t=await rings(True,150); cap('rings-again'); ck('the internet is back: phone 2 rings',on and t is not None,t); await tap(A,'.strobe-stop'); t=await rings(False,120); ck('Stop again: quiet',t is not None,t); ck('no errors on phone 1',not A.errs,A.errs[:3])
        d=await b.new_context(); await d.add_init_script("(function(){var D=Date,o=40*864e5;Date=class extends D{constructor(...a){super(...(a.length?a:[D.now()+o]))} static now(){return D.now()+o}};})()"); E=await d.new_page(); await E.goto(u,wait_until='commit'); await E.wait_for_timeout(1500); x=await E.evaluate("document.body.innerText"); ck('after the last day it only says that the test is over','This test is over' in x and not await E.evaluate("typeof APP_VER!=='undefined'"),x[:80]); await b.close()
asyncio.run(go()); done('TEST APP')
