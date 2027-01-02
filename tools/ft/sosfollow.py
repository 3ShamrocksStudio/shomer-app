"""The place of a live SOS behind the lock. The sender is the real Android app (the Google Play manifest) on a simulated phone with a PIN, moving along a road like a car; the
SHOMER is the same page in a browser. Everything against the database emulator on this machine, the phone through a door (port 9001) that can be shut or made slow.
Usage: python3 tools/ft/sosfollow.py he|en|ar [names]   (c) 2027 3Shamrocks Studio (Dave Markovich). All rights reserved."""
import asyncio, json, math, os, re, socket, subprocess, sys, threading, time, traceback, urllib.request
import ft_lib, websocket, http.server
from ft_lib import *
L=sys.argv[1]; ONLY=sys.argv[2:]; P='il.co.shomerapp'; S=P+'/il.co.shomerapp.SosTrackService'; API=0
class TH(H):
    def end_headers(s): s.send_header('Access-Control-Allow-Origin','*'); s.send_header('Access-Control-Allow-Headers','content-type,x-client-version,x-firebase-client,x-firebase-gmpid,authorization,x-firebase-appcheck,x-firebase-locale'); s.send_header('Access-Control-Allow-Private-Network','true'); super().end_headers()
    def do_OPTIONS(s): s.send_response(204); s.end_headers()
    def do_GET(s):
        f=SDK+'/'+s.path.split('?')[0].split('/')[-1]
        if s.path.startswith('/sdk/') and os.path.exists(f): return s.out(open(f,'rb').read(),'text/css' if f.endswith('.css') else 'text/javascript')
        super().do_GET()
ft_lib.H=TH
DOOR={'open':True,'slow':0.0,'n':0}   # the phone's way to the database
def door():
    srv=socket.create_server(('127.0.0.1',9001),backlog=64); live=set()
    def pipe(a,b):
        try:
            while True:
                x=a.recv(65536)
                if not x or not DOOR['open']: break
                if DOOR['slow']: time.sleep(DOOR['slow'])
                b.sendall(x)
        except OSError: pass
        for s in(a,b):
            try: s.shutdown(socket.SHUT_RDWR)
            except OSError: pass
            s.close(); live.discard(s)
    def run():
        while True:
            a,_=srv.accept(); DOOR['n']+=1
            if not DOOR['open']: a.close(); continue
            try: b=socket.create_connection(('127.0.0.1',9000),timeout=10); b.settimeout(None)
            except OSError: a.close(); continue
            live.update((a,b)); threading.Thread(target=pipe,args=(a,b),daemon=True).start(); threading.Thread(target=pipe,args=(b,a),daemon=True).start()
    threading.Thread(target=run,daemon=True).start()
    def shut():
        DOOR['open']=False
        for s in list(live):
            try: s.shutdown(socket.SHUT_RDWR)
            except OSError: pass
    return shut
def sh(c,t=60):
    try: return subprocess.run(c,shell=True,capture_output=True,text=True,timeout=t).stdout
    except subprocess.TimeoutExpired: return ''
def ev(js,tries=12):
    err=''
    for k in range(tries):
        pid=sh('adb shell pidof '+P).split()
        try:
            sh('adb forward tcp:9222 localabstract:webview_devtools_remote_'+pid[0]); l=[p for p in json.load(urllib.request.urlopen('http://127.0.0.1:9222/json',timeout=5)) if p.get('type')=='page']
            w=websocket.create_connection(l[0]['webSocketDebuggerUrl'],timeout=25,suppress_origin=True); w.send(json.dumps({'id':1,'method':'Runtime.evaluate','params':{'expression':js,'awaitPromise':True,'returnByValue':True}}))
            while True:
                m=json.loads(w.recv())
                if m.get('id')==1: w.close(); r=m.get('result',{}).get('result',{}); return r.get('value',r.get('description'))
        except Exception as e: err=e; time.sleep(1.5)
    return 'no page: '+str(err)[:80]
A=lambda f,*a: asyncio.to_thread(f,*a)
async def evw(js,t):
    t0=time.time()
    while time.time()-t0<t:
        v=await A(ev,js,2)
        if v and not str(v).startswith('no page'): return v
        await asyncio.sleep(1)
    return None
def cap(n): sh('adb exec-out screencap -p > %s/%s-%s.png'%(OUT,L,n))
# ── the road: a straight line to the east ──
LAT0,LNG0=31.9000,35.0100; MLNG=111320*math.cos(math.radians(LAT0)); ROAD={'m':0.0,'v':0.0,'t':time.time(),'on':True}
def metres():
    n=time.time(); ROAD['m']+=ROAD['v']*(n-ROAD['t']); ROAD['t']=n; return ROAD['m']
def speed(v): metres(); ROAD['v']=v
def at(): return LNG0+metres()/MLNG
def behind(v):
    """how many metres a shown place is behind the phone"""
    return None if not v or v.get('lng') is None else round((at()-v['lng'])*MLNG)
def driver():
    tok=open(os.path.expanduser('~/.emulator_console_auth_token')).read().strip(); s=None
    while True:
        try:
            if s is None: s=socket.create_connection(('127.0.0.1',5554),timeout=10); s.sendall(('auth %s\n'%tok).encode())
            if ROAD['on']: s.sendall(('geo fix %.6f %.6f\n'%(at(),LAT0)).encode())
            s.setblocking(False)
            try: s.recv(65536)
            except BlockingIOError: pass
            s.setblocking(True)
        except OSError: s=None
        time.sleep(1)
# ── what Android says ──
def svc():
    o=sh('adb shell dumpsys activity services '+S); return {'fg':'isForeground=true' in o,'raw':re.findall(r'isForeground=[^\n]*',o)[:1],'type':(re.findall(r'types?=0x(\w+)',o) or [None])[-1],'there':'ServiceRecord' in o}
def reads():
    """location requests of the app that are active now, per provider"""
    o=sh('adb shell dumpsys location'); o=re.split(r'\n\s*(?:Event Log|Historical Records|Historical Aggregate|Last Known|Location Events)',o)[0]
    return [re.sub(r'\s+',' ',x.strip())[:130] for x in o.splitlines() if P in x and re.search(r'Request\[|UpdateRecord',x) and 'ProviderRequest' not in x and 'com.google' not in x]
def extra():
    """the readings of the service: every 5 or 15 seconds. The page on the screen asks without a pause (0), as it always did; that isn't counted"""
    return [x for x in reads() if not re.search(r'@0[ ,\]]|interval=0 ',x)]
def state_of_screen(): return sh('adb shell dumpsys power | grep -m1 mWakefulness=').strip().split('=')[-1]
def tracklog(n=400): return [x.split('ShomerTrack: ')[-1].strip() for x in sh('adb logcat -d -s ShomerTrack:I | tail -%d'%n).splitlines() if 'ShomerTrack: ' in x]
def notice():
    o=sh('adb shell dumpsys notification --noredact'); m=re.search(r'NotificationRecord\([^\n]*pkg=%s [^\n]*id=15 .*?(?=\n\s*NotificationRecord\(|\Z)'%re.escape(P),o,re.S)
    if not m: return None
    g=lambda k:(re.search(k+r'=(?:String|SpannableString)? ?\(([^\n]*)\)',m.group(0)) or [None,None])[1]
    return {'title':g('android.title'),'text':g('android.text'),'vis':(re.search(r'vis=(\w+)',m.group(0)) or [0,''])[1],'imp':(re.search(r'mImportance=(\w+)',m.group(0)) or [0,''])[1],'sound':(re.search(r'mSound=(\S+)',m.group(0)) or [0,''])[1].strip(','),'actions':(re.search(r'actions=(\d+)',m.group(0)) or [0,'0'])[1]}
SOUND=lambda: any('state:started' in x and ('USAGE_ALARM' in x or 'USAGE_MEDIA' in x and 'android.media.MediaPlayer' in x) for x in sh('adb shell dumpsys audio').splitlines())
awake=lambda: 'Awake' in sh('adb shell dumpsys power | grep -m1 mWakefulness=')
locked=lambda: bool(re.search(r'(?:mKeyguardShowing|isKeyguardShowing|showing)=true',sh('adb shell dumpsys window | grep -iE "keyguardshowing"; adb shell dumpsys activity activities | grep -m1 KeyguardShowing')))
def lock():
    for _ in range(4):
        sh('adb shell input keyevent KEYCODE_SLEEP'); time.sleep(2.5)
        if not awake(): return
def unlock():
    sh('adb shell input keyevent KEYCODE_WAKEUP'); time.sleep(1.5); sh('adb shell wm dismiss-keyguard'); time.sleep(1.5)
    if locked(): sh('adb shell input text 1111'); sh('adb shell input keyevent KEYCODE_ENTER'); time.sleep(2)
def openapp(): sh('adb shell am start -n %s/il.co.shomerapp.MainActivity'%P)
def swipe():
    rc=sh('adb shell dumpsys activity recents'); t=re.search(r'Task\{\S+ #(\d+)[^\n]*'+re.escape(P)+r'(?!\.sos)',rc)
    for c in('am stack remove %s','am task remove %s'):
        if t: sh('adb shell '+c%t.group(1))
        time.sleep(1)
        if not re.search(r'Recent #\d+[^\n]*'+re.escape(P)+r'[ }/]',sh('adb shell dumpsys activity recents')): return True
    return False
async def wait(f,t,every=1.0):
    t0=time.time()
    while time.time()-t0<t:
        if await A(f): return round(time.time()-t0,1)
        await asyncio.sleep(every)
    return None
me=[None]
rec=lambda: db('sos/'+me[0]) or {}
def bus():
    for k,v in (db('invites') or {}).items():
        if k.startswith('sos_'+me[0][:20]): p=str(v.get('name','')).split('|'); return {'on':p[0]=='1','lat':float(p[2] or 0) if len(p)>2 else 0,'lng':float(p[3]) if len(p)>3 and p[3] else None,'la':p[5] if len(p)>5 else None,'ts':v.get('ts'),'raw':v.get('name')}
    return {}
shown=lambda B: B.evaluate("(function(){var v=SOSBUS.lastV['%s'],k=Object.keys(fbLiveSos||{}).map(function(i){return fbLiveSos[i]}).filter(function(x){return x&&x.uid==='%s'&&!x.resolved})[0]; return v&&v.active!==false?{lat:v.lat,lng:v.lng,at:v.at||0,age:v.at?Math.round((Date.now()-v.at)/1000):null,map:k?k.lng:null,card:!!document.getElementById('in-sos-%s')}:null})()"%(me[0],me[0],me[0]))
async def app(**k):
    """a clean phone with Ann on it, linked to Ben in the browser"""
    sh('adb shell am force-stop '+P); db('','DELETE'); sh('adb shell pm clear '+P)
    for x in('ACCESS_FINE_LOCATION','ACCESS_COARSE_LOCATION','POST_NOTIFICATIONS','CAMERA','READ_CONTACTS','RECORD_AUDIO'):
        if x not in k.get('without',()): sh('adb shell pm grant %s android.permission.%s'%(P,x))
    sh('adb shell appops set %s USE_FULL_SCREEN_INTENT %s'%(P,'deny' if k.get('nofsi') else 'allow')); sh('adb shell dumpsys deviceidle whitelist -'+P); sh('adb logcat -c'); await A(unlock); openapp()
    await evw("typeof SS!=='undefined'&&typeof FB!=='undefined'&&FB._authReady&&!!FB.uid",90); s=st(L,**linked('Ann',['Ben'])); s['sos']={'countdown':5}; s['security']={'pin':'1234','phoneVerified':True}; s['shake']={'enabled':False}; s.update(k.get('state') or {})
    await A(ev,"localStorage.setItem('shomer_state_v1',%s);localStorage.setItem('shomerTourDone','1');setTimeout(function(){location.reload()},50);1"%json.dumps(json.dumps(s))); await asyncio.sleep(3)
    await evw("typeof FB!=='undefined'&&FB._authReady&&SS.onboarded&&gdState().pairs.length===1&&!!FB.uid",60); await asyncio.sleep(6); u=await A(ev,"FB.uid"); me[0]=u
    for x,y in((uid('Ann'),uid('Ben')),(uid('Ben'),uid('Ann'))): db('pairs/%s/%s'%(x,y),'DELETE')
    for x,y in((u,uid('Ben')),(uid('Ben'),u)): db('pairs/%s/%s'%(x,y),'PUT',{'name':'x','token':'tok','ts':1})
    await evw("FB._pairedUids&&Object.keys(FB._pairedUids).length===1&&(window._volNativeVer||0)>=459&&userLat!=null",40); return u
async def ben(b,name=None):
    s=json.loads(json.dumps(st(L,**linked('Ben',['Ann']))).replace(uid('Ann'),me[0])); db('pairs/'+uid('Ann'),'DELETE'); db('pairs/%s/%s'%(uid('Ben'),uid('Ann')),'DELETE'); db('pairs/%s/%s'%(uid('Ben'),me[0]),'PUT',{'name':'x','token':'tok','ts':1})
    if name: s=json.loads(json.dumps(s).replace('"name": "Ann"','"name": '+json.dumps(name)))
    B=await phone(b,L,me='Ben',state=s,geo=('ok',31.9040,35.0200,0)); await ready(B); return B
async def press():
    """SOS on the phone's own screen: the page's button, then the phone's countdown"""
    await A(ev,"(function(){document.querySelectorAll('.sheet.open').forEach(function(e){cl(e.id)}); document.querySelectorAll('.nudge-bar,#drill-ov').forEach(function(e){e.remove()}); document.getElementById('sos-btn').click(); return 1})()")
async def active(t=40): return await evw("sosPhase==='active'&&!!SS.sosLive&&SS.sosLive.id",t)
PIN="(function(){ var u='%s', t=respTarget&&respTarget.key==='sos:'+u?[respTarget.lat,respTarget.lng]:null, l=respRouteLayers[3], c=document.getElementById('in-sos-'+u), m=document.getElementById(MAP.getContainer().id).getBoundingClientRect(); if(!t||!l) return null; var q=MAP.latLngToContainerPoint(l.getLatLng()); var g=gdState().pairs.filter(function(p){return p.partnerUid===u})[0], k=g&&mapLayers.SHOMER[g.id], kl=k&&k.getLatLng(); return {dot:kl?Math.round(distMeters(kl.lat,kl.lng,SOSBUS.lastV[u].lat,SOSBUS.lastV[u].lng)):null,x:Math.round(q.x+m.left),y:Math.round(q.y+m.top),card:c?Math.round(c.getBoundingClientRect().bottom):0,w:innerWidth,h:innerHeight,off:Math.round(distMeters(l.getLatLng().lat,l.getLatLng().lng,SOSBUS.lastV[u].lat,SOSBUS.lastV[u].lng))}; })()"
async def seenpin(B):
    """the pin of the SOS is really on the SHOMER's screen: not outside it, not under the card"""
    await B.evaluate("(function(){ var t=document.querySelector('#sos-tko.on .tk-b'); if(t) t.click(); })()"); await asyncio.sleep(1); p=await B.evaluate(PIN%me[0]); return p,bool(p and 0<p['x']<p['w'] and p['card']+30<p['y']<p['h'] and p['off']<5 and (p['dot'] or 0)<5)
async def stopcode():
    """Stop, with the cancel code"""
    await A(ev,"(function(){sosImOk(); return 1})()"); asked=None
    for k in range(3):
        if k: note('Stop: the code had to be typed again',[k,await A(ev,"[sosPhase,document.hidden,_pinBuf,!!document.querySelector('#sos-pin.on'),(document.getElementById('pin-err')||{}).textContent]")])
        await asyncio.sleep(1.5); q=await A(ev,"sosPhase==='active'"); asked=q if asked is None else asked
        if q is False: break
        await A(ev,"(function(){ if(!document.querySelector('#sos-pin.on')) sosImOk(); _pinBuf=''; '1234'.split('').forEach(function(d){pinDigit(d)}); return 1})()")
    return asked
async def ended(B,n,t=20):
    """the strict end: service, notice and reading gone, the records say so, and nothing more is written while the phone drives on"""
    a=await wait(lambda: not svc()['fg'],t,.5); r=await A(extra); x=await A(svc); c=await wait(lambda: rec().get('resolved') is True and not bus().get('on'),t); ck(f'{n}: the service and its notice are gone, the location is not read any more',a is not None and not x['fg'] and not r and not notice(),['seconds',a,x,r]); ck(f'{n}: the SOS is over in both records',c is not None,[c,rec().get('resolved'),bus().get('raw')])
    w=lambda: json.dumps([{k:v for k,v in rec().items() if k in('id','lat','lng','la','resolved','ts')},bus().get('raw')],sort_keys=True); was=w(); speed(20); await asyncio.sleep(35); q=w(); x=await A(extra); ck(f'{n}: 35 seconds later, still driving: nothing more was written and nothing reads the location',q==was and not x and not (await A(svc))['fg'],[x,q==was or [was,q]])
    if B: ck(f'{n}: gone from the SHOMER\'s screen',await until(B,"!document.getElementById('in-sos-%s')"%me[0],25))
async def drive(B,n,secs,v=15,limit=35):
    """drives for a while and watches what the SHOMER sees. limit = the most seconds the shown place may be behind"""
    dark=not awake(); speed(v); await asyncio.sleep(25); f=0
    while f<40 and (await shown(B) or {}).get('lng') is None: f+=1; await asyncio.sleep(1)
    if f: note(f'{n}: the first place came {f} s later',[rec(),bus().get('raw'),(await A(tracklog))[-4:]])
    t0=time.time(); worst=0; places=set(); gaps=[]
    while time.time()-t0<secs:
        s=await shown(B); d=behind(s); gaps.append(d); worst=max(worst,d if d is not None else 9999); s and s['lng'] is not None and places.add(round(s['lng'],4)); await asyncio.sleep(3)
    ok=worst<=limit*v; ck(f'{n}: for {secs} s at {v*3.6:.0f} km/h the SHOMER sees the place move, never more than {limit} s behind',ok and len(places)>=secs/20 and not(dark and awake()),{'screen':state_of_screen(),'worst m':worst,'worst s':round(worst/v,1),'places seen':len(places),'typical m':sorted(x for x in gaps if x is not None)[len(gaps)//2] if gaps and all(x is not None for x in gaps) else None}); return ok

async def t_locked(b):
    """the main case: SOS in the app, phone locked, in a car"""
    speed(0); await app(); B=await ben(b); x=await A(reads); ck('before an SOS: no service, no notice',not (await A(svc))['there'] and not notice(),x); await press(); await wait(lambda: svc()['fg'],10,.3); z=await A(svc); y=await A(tracklog); ck('during the countdown: the service waits, and it has not asked for the location',z['fg'] and 'up, waiting for the countdown' in y and not any('reading the place' in i for i in y),[z,y[-3:]])
    sid=await active(); ck('the SOS runs',bool(sid),sid); got=await until(B,"!!document.getElementById('in-sos-%s')"%me[0],30); ck('the SHOMER has it',got); u=await wait(lambda: any('SOS handed over' in i for i in tracklog()),20); z=await A(svc); x=await wait(extra,10); ck('it reads the place now, and this test can see that',x is not None,await A(reads)); ck('the service runs, with the location type only',u is not None and z['fg'] and (API<35 or z['type'] and int(z['type'],16)==8),[z,await A(tracklog)]); q=await wait(SOUND,10); ck('the siren sounds as before',q is not None,None if q is not None else [x.strip()[:160] for x in sh('adb shell dumpsys audio').splitlines() if 'state:' in x][:6])
    n=await A(notice); W={'he':'המיקום פועל.','en':'Location is on.','ar':'الموقع يعمل.'}[L]; ck('the notice: quiet, hidden on a locked screen, no word about an SOS, no button',bool(n) and n['text']==W and 'SOS' not in str(n['title']) and n['vis'] in('SECRET','-1') and n['actions'] in('0',None) and n['sound'] in('null',''),n); sh('adb shell cmd statusbar expand-notifications'); await asyncio.sleep(2); await A(cap,'notice'); sh('adb shell cmd statusbar collapse')
    await A(lock); ck('locked, screen off',not awake() and locked(),[state_of_screen(),locked()]); await drive(B,'locked',120); p,v=await seenpin(B); ck('after 2 km the pin is still on the SHOMER\'s screen, under the card',v,p); d=await shown(B); ck('the age under the SOS is fresh, on the card and in the record',d['age'] is not None and d['age']<=35 and rec().get('la',99)<=35,[d,rec().get('la')]); ck('the pin on the map has moved too',d['map'] is not None and abs(d['map']-d['lng'])*MLNG<600,d); await B.screenshot(path=f'{OUT}/{L}-shomer-moving.png')
    sh('adb shell input keyevent KEYCODE_WAKEUP'); await asyncio.sleep(1.5); await A(cap,'lockscreen'); await A(lock)
    sh('adb shell dumpsys battery unplug'); sh('adb shell dumpsys deviceidle force-idle'); i=sh('adb shell dumpsys deviceidle get deep').strip(); await drive(B,'the phone is in its deepest sleep ('+i+')',90); sh('adb shell cmd power set-mode 1'); note('battery saving: what Android does with the location',sh('adb shell dumpsys power | grep -iE "location_mode|gps_mode" | head -3').strip())
    if API>=33: await drive(B,'battery saving is on',60)
    else:   # older Android may cut the location of every app while it saves battery with the screen off. Then the age has to say so
        speed(15); await asyncio.sleep(75); d=await shown(B); n=behind(d); ck('battery saving is on: the place moves, or the SHOMER sees how old it is',n is not None and (n<=35*15 or d['age'] is not None and d['age']*15>=n-300),[n,d])
    sh('adb shell cmd power set-mode 0'); sh('adb shell dumpsys deviceidle unforce'); sh('adb shell dumpsys battery reset')
    await drive(B,'after more than 5 minutes behind the lock',100)
    speed(0); await asyncio.sleep(75); r=rec(); ck('standing still: the place is measured again, about every minute',r.get('la',99)<=20 and time.time()*1000-r['ts']<75000,[r.get('la'),round(time.time()-r['ts']/1000)])
    shut(); speed(15); await asyncio.sleep(60); o=behind(await shown(B)); DOOR['open']=True; a=await wait(lambda: (behind(bus()) or 9999)<400,60); ck('no connection for a minute: the newest place goes out once it is back',o>700 and a is not None,['behind, before',o,'seconds',a]); 
    sh('adb shell cmd location set-location-enabled false'); speed(15); await asyncio.sleep(70); x=await shown(B); sh('adb shell cmd location set-location-enabled true'); ck('the location was switched off: the SHOMER sees how old the place is',x['age']>=45,x); a=await wait(lambda: (behind(bus()) or 9999)<400,60); ck('switched on again: it goes on',a is not None,a)
    ck('and the phone asked for the cancel code to stop',await A(unlock) is None and (openapp() or True) and await stopcode()); await ended(B,'Stop with the code'); ck('no page errors',not B.errs,B.errs[:3]); await B.context.close()
async def tiles(B):
    """real map pictures for the screenshots: fetched by this script, the page itself still reaches nothing"""
    async def g(r):
        try: q=urllib.request.Request(r.request.url,headers={'User-Agent':'Mozilla/5.0'}); x=await asyncio.to_thread(lambda: urllib.request.urlopen(q,timeout=15)); await r.fulfill(status=200,body=x.read(),content_type=x.headers.get('Content-Type'))
        except Exception: await r.abort()
    await B.route(re.compile(r'https://(server\.arcgisonline|[a-d]\.basemaps\.cartocdn)\.com/'),g)
async def t_show(b):
    """the pictures for Dave: the SHOMER's screen at the start, after one and after two minutes, and the phone that sent the SOS"""
    speed(0); ROAD['m']=0; await app(); B=await ben(b,{'he':'דנה','en':'Dana','ar':'دانا'}[L]); await tiles(B); await B.evaluate("(function(){ try{ MAP.eachLayer(function(l){ l.redraw&&l.redraw(); }); }catch(e){} })()"); await press(); await active(); await until(B,"!!document.getElementById('in-sos-%s')"%me[0],30); await seenpin(B); await until(B,"!!document.querySelector('#ga-ov .ga-code')",20); await B.evaluate("(function(){ var g=document.querySelector('#ga-ov .ga-code'); if(g){ if(!SS.security)SS.security={}; SS.security.pin='1234'; g.click(); '1234'.split('').forEach(function(d){pinDigit(d)}); } })()"); await asyncio.sleep(1); await tap(B,'.in-sos .in-b.go'); await asyncio.sleep(9); await B.screenshot(path=f'{OUT}/{L}-show-0.png'); await A(lock); speed(12)
    for i in(1,2): await asyncio.sleep(60); p,v=await seenpin(B); await asyncio.sleep(2); ck(f'picture {i}: the pin is on the screen',v,p); await B.screenshot(path=f'{OUT}/{L}-show-{i}.png')
    x=await B.evaluate("(function(){ MAP.setView([31.95,34.95],15,{animate:false}); return MAP.getCenter().lng; })()"); await asyncio.sleep(25); y=await B.evaluate('MAP.getCenter().lng'); ck('the SHOMER looked at another place on the map: it is not pulled back',abs(x-y)<1e-6,[x,y])
    await A(unlock); openapp(); await asyncio.sleep(2); await stopcode(); await B.context.close()
async def t_swiped(b):
    """swiped away behind the lock; then ended from the server, with no page alive on the phone"""
    speed(0); await app(); B=await ben(b); await press(); ck('swiped: the SOS runs',await active()); await wait(lambda: any('SOS handed over' in i for i in tracklog()),20); await asyncio.sleep(14); sh('adb shell input keyevent KEYCODE_HOME'); await asyncio.sleep(1); g=await A(swipe); await A(lock); x=str(await A(ev,'1',1)); ck('swiped: the app is swiped away',g); note('swiped: is the page still alive?',[API,x])
    if not x.startswith('no page'): await A(ev,"(function(){ setTimeout(function(){ location.href='about:blank'; },100); return 1})()",2); await asyncio.sleep(3); note('swiped: page taken away by hand',await A(ev,'location.href',1)); k=set((db('') or {}).keys()); await drive(B,'swiped away and locked',90); r=rec(); ck('swiped: still the same live SOS, and only the same records are written',r.get('resolved') is False and set((db('') or {}).keys())==k,[sorted(k),sorted((db('') or {}).keys())])
    o=json.dumps(rec()); ck('swiped: a stranger cannot read the place, the linked SHOMER can',rd('sos/'+me[0],uid('Eve')) in(401,403) and rd('sos/'+me[0],uid('Ben'))==200,[rd('sos/'+me[0],uid('Eve')),rd('sos/'+me[0],uid('Ben'))])
    await A(unlock); openapp(); await asyncio.sleep(1); q=await active(60); ck('swiped: opened again, the page shows the SOS that is still on',q); await drive(B,'swiped: and the place goes on with the page back',30); sh('adb shell input keyevent KEYCODE_HOME'); await asyncio.sleep(1); await A(swipe); await A(ev,"(function(){ setTimeout(function(){ location.href='about:blank'; },100); return 1})()",1); await asyncio.sleep(3); db('sos/'+me[0],'PATCH',{'resolved':True}); a=await wait(lambda: not svc()['fg'],90); ck('swiped: the SOS is closed on the server: the phone stops by itself',a is not None and not await A(extra) and 'stopped: the SOS was stopped' in await A(tracklog),[a,(await A(tracklog))[-3:]]); await B.context.close()
def rd(p,u):
    try: return urllib.request.urlopen(EMU+p+'.json?auth='+tok(u),timeout=10).status
    except urllib.error.HTTPError as e: return e.code
def countdown(): sh('adb shell am start -n %s/il.co.shomerapp.SosCountdownActivity'%P)   # what the SOS on the lock screen and the tile open
async def t_lockscreen(b):
    """the SOS starts on a locked phone: the countdown over the lock, and the phone is never opened"""
    speed(0); await app(); B=await ben(b); sh('adb shell input keyevent KEYCODE_HOME'); await A(lock); await asyncio.sleep(3); sh('adb shell input keyevent KEYCODE_WAKEUP'); await asyncio.sleep(1); k=locked(); await A(countdown); await asyncio.sleep(3); await A(cap,'countdown-locked'); sh('adb shell input keyevent KEYCODE_SLEEP')   # and the screen goes off in the middle of the countdown
    got=await until(B,"!!document.getElementById('in-sos-%s')"%me[0],60); ck('lock screen: the SOS arrives',k and got,[k,got]); ck('lock screen: and the phone is still locked',locked()); await drive(B,'lock screen, never opened',90); z=await A(svc); ck('lock screen: the service runs',z['fg'],[z,await A(tracklog)]); await A(unlock); openapp(); await active(30); await stopcode(); await ended(B,'lock screen, Stop'); await B.context.close()
async def t_noplace(b):
    """the SOS begins before the phone knows where it is, and the phone is locked at once"""
    speed(0); await app(); B=await ben(b); sh('adb shell cmd location set-location-enabled false'); sh('adb shell am force-stop '+P); ROAD['m']+=3000; openapp(); await evw("typeof FB!=='undefined'&&FB._authReady&&SS.onboarded&&!!FB.uid",60); await asyncio.sleep(8); note('no place yet',await A(ev,'String(userLat)')); await press(); ck('no place: the SOS goes out without one',await active() and await until(B,"!!document.getElementById('in-sos-%s')"%me[0],30)); await asyncio.sleep(4); await A(lock); await asyncio.sleep(15); sh('adb shell cmd location set-location-enabled true'); a=await wait(lambda: (behind(bus()) or 9999)<400,60); ck('no place: it follows as soon as the phone has one',a is not None,[a,bus().get('raw')]); await asyncio.sleep(20); d=await shown(B); ck('no place: and the pin is on the map too',d and d['map'] is not None,[d,rec()]); await drive(B,'no place at first, locked',45); await A(unlock); openapp(); await asyncio.sleep(2); await stopcode(); await ended(B,'no place at first, Stop'); await B.context.close()
async def t_cancel(b):
    """cancelled in the countdown, again and again: never read, never sent, nothing stays"""
    speed(15); await app(); B=await ben(b)
    for i,w in enumerate((.3,1,2,3.5,.1,.6)):
        sh('adb logcat -c'); await A(countdown); await wait(lambda: 'SosCountdownActivity' in sh('adb shell dumpsys activity activities | grep -m1 -E "(top|m)ResumedActivity"'),6,.1); await asyncio.sleep(w); sh('adb shell input keyevent KEYCODE_BACK'); await asyncio.sleep(.8)
        if 'SosCountdownActivity' in sh('adb shell dumpsys window | grep -m1 mCurrentFocus'): note('the first Back came before the window was ready, once more'); sh('adb shell input keyevent KEYCODE_BACK')
        a=await wait(lambda: not svc()['fg'],8,.3); y=await A(tracklog); ck(f'cancel after {w} s: nothing stays on, the location was never read',a is not None and not any('reading' in x for x in y) and not rec() and not bus().get('on') and not await A(extra),[a,y,await A(extra)])
    await asyncio.sleep(12); ck('cancelled: no SOS reached anybody',not await B.evaluate("!!document.getElementById('in-sos-%s')"%me[0]) and not (await A(svc))['there']); await B.context.close()
async def t_races(b):
    """Stop while a place is on its way, on a slow connection: many times. An SOS that comes back to life, or a phone that stays on, is the worst fault there is"""
    speed(20); await app(); bad=[]; n=0
    for i in range(7):
        DOOR['slow']=(0,.15,.4,.8,.4,1.2,.15)[i]; db('rl/'+me[0]+'/sos','DELETE'); await press(); s=await active(40); await wait(lambda: any('reading the place' in x for x in tracklog()),20); await asyncio.sleep((12.5,13,13.5,14,24,15,2)[i]); await stopcode(); n+=bool(s); a=await wait(lambda: not svc()['fg'],12,.3); DOOR['slow']=0
        c=await wait(lambda: rec().get('resolved') is True and bus().get('on') is False,45); await asyncio.sleep(12); o=[s,a,c,rec().get('resolved'),bus().get('raw'),await A(extra)]; (a is None or c is None or rec().get('resolved') is not True or bus().get('on') or o[5] or (await A(svc))['fg']) and bad.append(o); await asyncio.sleep(1)
    ck('7 times Stop in the middle of a write, up to 1.2 s slow per step: every time really over',n==7 and not bad,[n,bad])
async def t_silent(b):
    """a silent SOS that starts while the phone is locked and SHOMER isn't on the screen: Android refuses the service. The SOS goes out all the same, and the place follows once SHOMER is opened"""
    speed(0); await app(); B=await ben(b); sh('adb shell input keyevent KEYCODE_HOME'); await A(lock); await asyncio.sleep(12); await A(ev,"(function(){silentSOS('duress'); return 1})()"); got=await until(B,"!!document.getElementById('in-sos-%s')"%me[0],40); z=await A(svc); y=await A(tracklog); ck('silent, started behind the lock: the SOS arrives although Android refuses the service',got and rec().get('resolved') is False,[got,rec(),bus().get('raw'),z['fg'],y[-3:]]); note('what Android said',[API,y[-4:]]); ck('silent: no sound, and the app did not crash',not SOUND() and not sh('adb logcat -d -b crash').strip(),sh('adb logcat -d -b crash')[:300])
    if API>=34: ck('silent: refused, as Android says it must be',not z['fg'] and any('not allowed now' in x for x in y),[z,y[-3:]])
    await A(unlock); openapp(); a=await wait(lambda: svc()['fg'],25); await wait(notice,14); n=await A(notice); ck('silent: SHOMER opened: the place is followed from here on, and the notice says nothing of an SOS',a is not None and n and 'SOS' not in json.dumps(n),[a,n]); await A(lock); await drive(B,'silent, locked again',60); await A(unlock); openapp(); await asyncio.sleep(2); await A(ev,"(function(){resolveSOS(true,{safe:true}); return 1})()"); await ended(B,'silent, over'); await B.context.close()
async def t_killed(b):
    """Android kills the app in the middle; somebody presses "Stop" in Android's list of active apps; opened again"""
    speed(15); await app(); B=await ben(b); await press(); await active(); await wait(lambda: any('SOS handed over' in i for i in tracklog()),20); await asyncio.sleep(15); await A(lock); pid=sh('adb shell pidof '+P).split()[0]; sh('adb shell kill -9 '+pid); await asyncio.sleep(40); z=await A(svc); y=await A(tracklog); d=await shown(B); note('killed by the system: is it back by itself?',[API,z,y[-4:],d]); ck('killed: the SHOMER still has the SOS, with an honest age',d and d['age'] is not None and (z['fg'] or d['age']>=30),d)
    sh('adb shell am force-stop '+P); await asyncio.sleep(45); d=await shown(B); ck('force-stopped: nothing runs, and the age under the SOS grows',not (await A(svc))['there'] and d['age']>=35,d); await A(unlock); openapp(); q=await active(70); a=await wait(lambda: svc()['fg'],25); ck('opened again: the SOS is back on the screen and the place is followed again',q and a is not None,[q,a]); await A(lock); await drive(B,'after the restart, locked',60); await A(unlock); openapp(); await asyncio.sleep(2); await stopcode(); await ended(B,'after the restart, Stop'); await B.context.close()
async def t_nobody(b):
    """a countdown that the page turns into a practice (Google's review account), and one that no page ever takes over"""
    speed(15); await app(); await A(ev,"(function(){ SS.user.phone=REVIEW_PHONE; if(typeof user!=='undefined'&&user) user.phone=REVIEW_PHONE; saveStore(); setTimeout(function(){location.reload()},50); return 1})()"); await asyncio.sleep(4); await evw("typeof FB!=='undefined'&&FB._authReady&&SS.onboarded&&userLat!=null",60); await asyncio.sleep(6); v=await A(ev,'isReviewAccount()'); sh('adb logcat -c'); await A(countdown); a=await wait(lambda: any('reading the place' in x for x in tracklog()),15); c=await wait(lambda: not svc()['fg'] and any(x.startswith('stopped') for x in tracklog()),40); ck('the review account: a practice, and the location stops at once; nothing was written',v is True and a is not None and c is not None and not rec() and not bus().get('on') and not await A(extra),[v,a,c,await A(tracklog)])
    await app(); DOOR['open']=False; shut(); sh('adb shell am force-stop '+P); sh('adb logcat -c'); await A(countdown); t0=time.time(); a=await wait(lambda: any('reading the place' in x for x in tracklog()),20); await asyncio.sleep(2); sh("adb shell \"run-as %s rm -rf app_webview\" "%P); await A(ev,"(function(){ window.__shomerNativeSOS=function(){return 'wait'}; try{ delete SS.sosLive; sosPhase='idle'; saveStore(); }catch(e){} return 1})()",3); c=await wait(lambda: not svc()['fg'],150,2); DOOR['open']=True; ck('no page takes the SOS over: the location stops by itself within about 90 seconds',a is not None and c is not None and not await A(extra),[a,round(time.time()-t0),await A(tracklog)])
async def t_day(b):
    """a phone whose clock is set a day ahead goes on; 24 hours after the start it ends by itself, also with nobody there"""
    speed(0); await app(); await press(); await active(); await wait(lambda: any('SOS handed over' in i for i in tracklog()),20); await asyncio.sleep(14); await A(lock); sh('adb shell settings put global auto_time 0'); sh('adb shell "date @$(( $(date +%s) + 90000 ))"'); await asyncio.sleep(20); z=await A(svc); sh('adb shell "date @%d"'%int(time.time())); sh('adb shell settings put global auto_time 1'); ck('the clock jumped by a day: the live SOS is still followed',z['fg'],(await A(tracklog))[-3:])
    await A(unlock); openapp(); await asyncio.sleep(3); n='s%d'%(time.time()*1000-86400000+60000); x=rec(); db('sos/'+me[0],'PUT',{**x,'id':n}); await A(ev,"(function(){ curSosId='%s'; SS.sosLive.id='%s'; saveStore(); nativeSosSync(); return 1})()"%(n,n)); await asyncio.sleep(5); z=await A(svc); sh('adb shell input keyevent KEYCODE_HOME'); await asyncio.sleep(1); await A(swipe); await A(lock); a=await wait(lambda: not svc()['fg'],90); ck('24 hours after the start: it has ended by itself',z['fg'] and a is not None and not await A(extra) and 'stopped: 24 hours' in await A(tracklog),[z,a,(await A(tracklog))[-3:]])
async def t_nolocation(b):
    """no permission for the location at all: the SOS is exactly what it was"""
    speed(0); await app(without=('ACCESS_FINE_LOCATION','ACCESS_COARSE_LOCATION')); B=await ben(b); await press(); ck('no location permission: the SOS runs, the siren sounds, the SHOMER has it',await active() and await wait(SOUND,10) is not None and await until(B,"!!document.getElementById('in-sos-%s')"%me[0],30)); ck('no location permission: no service, no crash',not (await A(svc))['there'] and not sh('adb logcat -d -b crash').strip()); await stopcode(); ck('no location permission: Stop ends it',await wait(lambda: rec().get('resolved') is not False and not bus().get('on'),25) is not None); await B.context.close()
async def go():
    global API,shut
    start_server(); shut=door(); API=int(sh('adb shell getprop ro.build.version.sdk') or 0); print('Android',sh('adb shell getprop ro.build.version.release').strip(),API,L,flush=True); threading.Thread(target=driver,daemon=True).start(); sh('adb shell locksettings set-pin 1111')
    async with async_playwright() as pw:
        b=await pw.chromium.launch(args=['--no-sandbox','--disable-gpu','--autoplay-policy=no-user-gesture-required'])
        for n,f in [(n,f) for n,f in list(globals().items()) if n.startswith('t_') and (not ONLY or n[2:] in ONLY)]:
            print('──',n[2:],flush=True); DOOR.update(open=True,slow=0.0)
            try: await f(b)
            except Exception: ck(n+' ran to its end',False,traceback.format_exc()[-700:]); await A(cap,'broken-'+n[2:]); note('the log of the service',await A(tracklog))
        ck('the app never crashed',P not in sh('adb logcat -d -b crash'),sh('adb logcat -d -b crash')[:600]); await b.close()
asyncio.run(go()); done('THE PLACE BEHIND THE LOCK')
