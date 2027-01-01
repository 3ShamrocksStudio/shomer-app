"""The real Android app (native part of Google Play 1.0.209) on a simulated phone, with the page of today and with the next one.
Can a doubled step back leave the app's page? Is power + shake off in the phone itself? Does the quick tile alert with every switch off?
No SOS leaves: triggerSOS is a counter, and the live service is refused by the test wall. (c) 2027 3Shamrocks Studio (Dave Markovich)."""
import json, os, re, subprocess, sys, time, urllib.request
import websocket
P='il.co.shomerapp'; which=sys.argv[1]; bad=0
def sh(c,t=60):
    try: return subprocess.run(c,shell=True,capture_output=True,text=True,timeout=t).stdout
    except subprocess.TimeoutExpired: return ''
def ws():
    for _ in range(25):
        pid=sh('adb shell pidof '+P).strip()
        if pid:
            sh('adb forward tcp:9222 localabstract:webview_devtools_remote_'+pid.split()[0])
            try:
                l=[p for p in json.load(urllib.request.urlopen('http://127.0.0.1:9222/json',timeout=5)) if p.get('type')=='page']
                if l: return websocket.create_connection(l[0]['webSocketDebuggerUrl'],timeout=90,suppress_origin=True)
            except Exception: pass
        time.sleep(3)
    raise SystemExit('no page found')
def ev(js,again=True):
    try: return ev_(js)
    except Exception as e:
        print('NOTE',which,'the line to the page was lost:',str(e)[:80],'| app process',sh('adb shell pidof '+P).strip(),'|',sh("adb logcat -d -b crash | tail -5")[-300:],flush=True); why(); time.sleep(5); return ev_(js) if again else None
def why():
    for l in sh("adb logcat -d -b main,system,events,crash | grep -iE 'am_kill|am_proc_died|am_crash|am_anr|lowmemory|lmkd|killing [0-9]|has died|render process|renderer|fatal signal|wm_finish|wm_destroy|force stop' | grep -iE 'shomer|render|chrom|fatal|lmk|lowmem|webview' | tail -25").splitlines(): print('WHY',which,l[:260],flush=True)
    print('WHY',which,sh("adb shell dumpsys activity exit-info %s | grep -m6 -iE 'timestamp|reason|description|status'"%P).replace(chr(10),' | ')[:700],'| free memory',sh('adb shell cat /proc/meminfo | grep MemAvailable').strip(),flush=True)
def ev_(js):
    w=ws(); w.send(json.dumps({'id':1,'method':'Runtime.evaluate','params':{'expression':js,'awaitPromise':True,'returnByValue':True}}))
    while True:
        m=json.loads(w.recv())
        if m.get('id')==1:
            w.close(); r=m.get('result',{}).get('result',{}); return r.get('value',r.get('description'))
def ck(n,ok,x=None):
    global bad; bad+=not ok; print(('PASS ' if ok else 'FAIL ')+which+': '+n+('' if x is None else '  '+json.dumps(x,ensure_ascii=False)[:500]),flush=True)
def calm():   # the simulated phone's own home screen sometimes stops answering and its message covers the app
    x=sh('adb exec-out uiautomator dump /dev/tty'); m=re.search(r'text="Close app"[^>]*bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"',x)
    if m: a=list(map(int,m.groups())); sh('adb shell input tap %d %d'%((a[0]+a[2])//2,(a[1]+a[3])//2)); print('NOTE',which,'closed the message of the simulated phone\'s home screen',flush=True); time.sleep(2)
def prefs(): return sorted(set(re.findall(r'name="(pwr_shake_enabled|[a-z_]*reveal[a-z_]*|[a-z_]*lock[a-z_]*)" value="(true|false)"',sh("adb shell \"run-as %s sh -c 'cat shared_prefs/*.xml'\""%P))))
WAIT="const z=t=>new Promise(r=>setTimeout(r,t));"
STUB="window.__hits=window.__hits||0; window.triggerSOS=function(t){ window.__hits++; };"
def start(): sh('adb shell am start -n %s/.MainActivity'%P); time.sleep(25)
def seed(lock,rev,pwr): return ev("(async()=>{"+WAIT+STUB+"SS.onboarded=true; try{localStorage.setItem('shomerTourDone','1');}catch(e){} SS.tourDone=true; SS.ageAsked=Date.now(); SS.user=SS.user||{}; SS.user.ageBand='18_39'; SS.volPractice={passes:3,v:453,lock:1,ls:1,fsi:1}; SS.lockSos={enabled:%s,v:2}; SS.shakeReveal={enabled:%s,v:2}; SS.pwrShake={enabled:%s}; SS.trn={v2:1,pass:Date.now()-864e5,next:Date.now()+864e6}; saveStore(); var o=document.getElementById('ob'); if(o) o.style.display='none'; volSosSync(); await z(3000); volSosSync(); await z(2500); return [APP_VER,window._volNativeVer,history.length,location.href]; })()"%(lock,rev,pwr))
if which=='door':   # today's page; a link opens the next version inside this same app
    LINK="adb shell am start -W -a android.intent.action.VIEW -d 'https://www.shomer-app.co.il/i/?try=1' -n %s/.MainActivity"%P
    LOOK="(async()=>{"+WAIT+STUB+"await z(1500); return {v:APP_VER,path:location.pathname,native:shomerIsNative(),plugin:window._volNativeVer||0,id:localStorage.getItem('try_mark')||'',on:!!SS.onboarded,lock:!!(SS.lockSos&&SS.lockSos.enabled)}; })()"
    start(); seed('true','false','false'); ev("localStorage.setItem('try_mark','same phone')"); a=ev(LOOK); ck('the app opens today\'s version',a['v']=='v485' and '/try/' not in a['path'],a)
    sh(LINK); time.sleep(25); b=ev(LOOK); ck('a tap on the link, the app is open: the next version, in the same app, with the same account and the phone\'s own part',b['v']!=a['v'] and b['path']=='/try/shomer.html' and b['native'] and b['plugin']==a['plugin']>0 and b['id']==a['id'] and b['on'] and b['lock'],b)
    sh('adb exec-out screencap -p > out/android-door.png'); p=dict(prefs()); ck('the SOS button on the lock screen stays on',p.get('lock_sos_enabled')=='true',p)
    sh('adb shell am force-stop '+P); time.sleep(2); start(); c=ev(LOOK); ck('closed and opened again: today\'s version, nothing lost',c['v']==a['v'] and '/try/' not in c['path'] and c['id']==a['id'] and c['on'],c)
    sh('adb shell am force-stop '+P); time.sleep(2); sh(LINK); time.sleep(30); d=ev(LOOK); ck('a tap on the link, the app is closed: the next version',d['v']==b['v'] and d['path']=='/try/shomer.html' and d['native'],d)
    print('TOTAL ANDROID door: %d failed'%bad); sys.exit(0)
start()
if which=='live':
    s=seed('true','true','true'); print('NOTE live:',s,flush=True); p=dict(prefs()); ck('the older app really is the one under test, with power + shake on after the practice',s[1]==467 and p.get('pwr_shake_enabled')=='true',[s,p])
else:
    s=ev("(async()=>{"+WAIT+STUB+"return [APP_VER,window._volNativeVer,history.length,location.href]; })()"); p=dict(prefs()); ck('only by opening the new page: power + shake and the banner are off in the phone itself, the lock-screen button stays on',s[1]==467 and p.get('pwr_shake_enabled')=='false' and any(k.find('reveal')>=0 and v=='false' for k,v in p.items()) and any(k.find('lock')>=0 and v=='true' for k,v in p.items()),[s,p])
    c=None
    calm(); print('NOTE the first-use tour was open and is ended:',ev("(function(){var on=!!document.querySelector('.tour-ov.on'); tourEnd(); return on})()"),flush=True)
    for _ in range(12):
        c=ev("(function(){var e=document.getElementById('old-ok'); return e?document.getElementById('vol-test').innerText:''})()")
        if c: break
        if _==2: print('NOTE in the way:',ev("(function(){var q=['upd-modal','inbox-banner','invname-bar','invconf-bar','loc-bar','tour'].filter(function(i){return document.getElementById(i)}); return [q,popupBusy(),pwrOldDue(),document.body.className,document.querySelectorAll('.sheet.open').length]})()"),flush=True); ev("(function(){var m=document.getElementById('upd-modal'); if(m) m.remove(); document.querySelectorAll('.sheet.open').forEach(function(e){cl(e.id)}); return 1})()")
        time.sleep(5)
    ck('the person who had practised is told',bool(c),c)
    sh('adb exec-out screencap -p > out/android-older-app-told.png'); ev("(function(){var e=document.getElementById('old-ok'); e&&e.click(); return 1})()")
# the power button, pressed for real
n=0; seen=[]
for k in range(4):   # the phone is slow to start its listener and to sleep: pressed four times, and the page with power + shake off must stay deaf all four
    sh('adb logcat -c'); sh('adb shell input keyevent KEYCODE_SLEEP'); time.sleep(7); off=sh("adb shell dumpsys power | grep -m1 mWakefulness=").strip(); sh('adb shell input keyevent KEYCODE_WAKEUP'); time.sleep(7); on=sh("adb shell dumpsys power | grep -m1 mWakefulness=").strip()
    h=len(re.findall('power press',sh('adb logcat -d -s ShomerLock:I'))); n+=h; seen.append([off,on,h]); sh('adb shell wm dismiss-keyguard'); time.sleep(2)
    if which=='live' and h: break
print('NOTE the power button:',seen,flush=True); ck('the screen really went off and on',any('Asleep' in o or 'Dozing' in o for o,_,_ in seen) and all('Awake' in w for _,w,_ in seen),seen)
if which=='live': ck('today: the older app listens to the power button',n>0,n)
else: ck('with the new page it no longer listens to the power button at all',n==0,n)
for R in (1,):
    try:
        start_mark=ev("(function(){ window.__mark=Math.random(); return window.__mark; })()")
        r=ev("(async()=>{"+WAIT+"for(let k=0;k<40;k++){ const d=[0,5,20,40,58,60,62,70,120,310][k%10]; op('sh-circles'); gdOpen('gd-accept'); const both=()=>document.querySelectorAll('.sheet.open').forEach(e=>cl(e.id)); gdClose('gd-accept'); if(d%10) setTimeout(both,d); else { both(); const t=Date.now(); while(Date.now()-t<160){} } await z(620); } return [window.__mark,location.href,history.length]; })()")
        ck('round %d: a screen and a pop-up closed together 40 times: still on the same page'%R,isinstance(r,list) and r[0]==start_mark,r)
        r=ev("(async()=>{"+WAIT+"for(let k=0;k<5;k++){ op('sh-circles'); await z(300); history.back(); history.back(); await z(900); } return [window.__mark,location.href]; })()")
        ck('round %d: even two steps back at once, asked'%R+' for directly, do not leave the page in the Android app',isinstance(r,list) and r[0]==start_mark,r)
    except SystemExit: ck('round %d: the app is still open'%R,False)
    if R<1: sh('adb shell am force-stop '+P); start()
# the quick tile with every switch off: a full countdown nobody cancelled
ev("window.__hits=0"); seed('false','false','false'); sh('adb shell cmd statusbar remove-tile %s/.SosTileService'%P); time.sleep(3); sh('adb shell pkill -f com.android.systemui'); time.sleep(20); start(); ev("window.__hits=0"); seed('false','false','false'); sh('adb shell cmd statusbar add-tile %s/.SosTileService'%P); time.sleep(6)   # the page of before left the simulated phone with a tile that no longer answers after the reinstall
calm()
for clicks in (1,2,3):   # the simulated phone itself sometimes misses the tap on the tile
    sh('adb shell cmd statusbar click-tile %s/.SosTileService'%P); time.sleep(4); top=sh("adb shell dumpsys activity activities | grep -m1 -o 'topResumedActivity=.*'").strip()[:120]+' taps %d'%clicks
    if 'Countdown' in top: break

sh('adb exec-out screencap -p > out/android-tile-%s.png'%which); time.sleep(16); h=ev("window.__hits"); 
if which=='live': print('NOTE live: quick tile with every switch off: countdown on top:',top,'| alerts sent to the page:',h,flush=True)
else: ck('the quick tile with every switch off: the countdown ends and the SOS starts',bool(h and h>=1),[h,top])
ev("(async()=>{ try{ await Capacitor.Plugins.ShomerNative.stopAlarm(); }catch(e){} return 1 })()"); seed('true','true','true'); print('NOTE',which,'prefs at the end',prefs(),flush=True)
print('TOTAL ANDROID %s: %s'%(which,'0 failed' if not bad else '%d failed'%bad),flush=True)
