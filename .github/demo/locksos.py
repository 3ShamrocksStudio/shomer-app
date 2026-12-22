"""v454 lock-screen SOS emulator test driver (WebView DevTools). setup | hits | cancel.
No SOS ever leaves the emulator: setup swaps the web layer's triggerSOS for a counter.
(c) 2026 3Shamrocks Studio (Dave Markovich). All rights reserved."""
import json, subprocess, sys, time, urllib.request
import websocket

def sh(cmd):
    return subprocess.run(cmd, shell=True, capture_output=True, text=True).stdout

def page_ws():
    for _ in range(25):
        socks = []   # v453: `cat /proc/net/unix` hung adb and dropped the emulator; the socket name is derived from the pid
        pid = sh("adb shell pidof il.co.shomerapp").strip()
        if pid: socks = socks or ['webview_devtools_remote_' + pid.split()[0]]
        print('sockets', socks, 'pid', pid)
        if socks:
            sh(f"adb forward tcp:9222 localabstract:{socks[-1]}")
            try:
                allp = json.load(urllib.request.urlopen("http://127.0.0.1:9222/json", timeout=5))
                print('pages', [(p.get('type'), p.get('url', '')[:80]) for p in allp])
                pages = [p for p in allp if p.get('type') == 'page']
                if pages: return pages[0]['webSocketDebuggerUrl']
            except Exception as e: print('devtools not ready', e)
        time.sleep(3)
    raise SystemExit('no webview page found')

_id = [0]
def ev(ws, js):
    _id[0] += 1
    ws.send(json.dumps({'id': _id[0], 'method': 'Runtime.evaluate', 'params': {'expression': js, 'awaitPromise': True, 'returnByValue': True}}))
    while True:
        m = json.loads(ws.recv())
        if m.get('id') == _id[0]:
            r = m.get('result', {}).get('result', {}); return r.get('value', r.get('description'))

ws = websocket.create_connection(page_ws(), timeout=60, suppress_origin=True)
step = sys.argv[1]
if step == 'setup':
    print(ev(ws, """(async()=>{
      window.__realTrigger=window.__realTrigger||triggerSOS; window.__sosHits=0; window.triggerSOS=function(t){ window.__sosHits++; console.log('TEST triggerSOS '+t); };
      try{ ['tp-bar','upd-modal','vol-test','vol-tip'].forEach(i=>{var e=document.getElementById(i);if(e)e.remove()}); }catch(e){}
      window.volPracticeMaybe=function(){}; window._volTest=false; window._volPractice=false;
      SS.onboarded=true; SS.volSos={enabled:true,v:3}; SS.lockSos={enabled:true,v:2}; SS.shakeReveal={enabled:true,v:2};
      try{ SS.volPractice={passes:3,v:453,lock:1}; }catch(e){} saveStore();
      const p=Capacitor.Plugins.ShomerNative;
      const cfg={enabled:true,test:false,lock:true,reveal:true,lang:'en',cd:10,pwr:true};
      const r=await p.setVolSosConfig(cfg);
      await new Promise(r=>setTimeout(r,2500));
      const r2=await p.setVolSosConfig(cfg);
      return 'setup '+JSON.stringify(r2)+' web='+APP_VER; })()"""))
elif step == 'lose':
    print(ev(ws,"SS.onboarded=false; saveStore(); 'the page forgets the sign-up, the phone side is untouched'"))
elif step == 'ensure':
    print(ev(ws,"'WHY signed up='+(!!SS.onboarded)+' power+shake wanted='+pwrWanted()+' sosPhase='+sosPhase+' stored='+/\"onboarded\":true/.test(localStorage.getItem('shomer_state_v1')||'')"))
    print(ev(ws, """(()=>{ if(window.__sosHits===undefined){ window.__realTrigger=window.__realTrigger||triggerSOS; window.__sosHits=0;
      window.triggerSOS=function(t){ window.__sosHits++; console.log('TEST triggerSOS '+t); }; window.volPracticeMaybe=function(){};
      ['vol-test','vol-tip','upd-modal'].forEach(i=>{var e=document.getElementById(i);if(e)e.remove()}); return 'stub re-armed'; } return 'stub ok web='+APP_VER; })()"""))
elif step == 'practiceopen':
    print(ev(ws, "(async()=>{ const p=Capacitor.Plugins.ShomerNative; await p.setVolSosConfig({enabled:true,test:false,lock:true,reveal:true,lang:'en',cd:10,pwr:true,pwrTest:true}); return 'practice open '+JSON.stringify(await p.pwrTestStatus()); })()"))
elif step == 'setpin':
    print(ev(ws, "(()=>{ SS.security=SS.security||{}; SS.security.pin='1234'; saveStore(); return 'cancel code set: '+_pinHas(); })()"))
elif step == 'lang':
    L = sys.argv[2]
    print(ev(ws, """(async()=>{ const p=Capacitor.Plugins.ShomerNative; try{ currentLang='%s'; window._volLangSent=currentLang; }catch(e){}
      const r=await p.setVolSosConfig({enabled:true,test:false,lock:true,reveal:true,lang:'%s',cd:10,pwr:true}); return 'lang %s '+JSON.stringify(r); })()""" % (L, L, L)))
elif step == 'perm':
    print(ev(ws, """(async()=>{ try{ volSosSync(); }catch(e){} await new Promise(r=>setTimeout(r,2500));
      try{ lockStepOpen(); }catch(e){ return 'lockStepOpen threw '+e; } await new Promise(r=>setTimeout(r,800));
      const b=document.getElementById('vp-perm'); const sub=document.getElementById('lock-tog-sub');
      const out='notif='+window._volNotif+' practice_perm_box_visible='+!!(b&&!b.hidden)+' text="'+(b?b.textContent:'')+'" settings_row="'+(sub?sub.textContent:'')+'"';
      try{ volTestClose(); }catch(e){} return out; })()"""))
elif step == 'real':
    print(ev(ws, "window.triggerSOS=window.__realTrigger; 'real triggerSOS restored: '+(typeof triggerSOS)"))
elif step == 'state':
    print(ev(ws, """'sosPhase='+sosPhase+' trigger='+curSosTrigger+' online='+navigator.onLine+' queued='+(typeof sosQueueRead==='function'?sosQueueRead().length:'n/a')+' pre='+!!window._sosPre"""))
elif step == 'stop':
    print(ev(ws, """(async()=>{ try{ sosStopRequest('native'); }catch(e){} try{ cancelCountdown && cancelCountdown('test'); }catch(e){} const p=Capacitor.Plugins.ShomerNative; try{ await p.stopAlarm(); }catch(e){} return 'stopped sosPhase='+sosPhase; })()"""))
elif step == 'switches':   # the two Settings rows, through the app's own sync
    on = 'true' if sys.argv[2] == 'on' else 'false'
    print(ev(ws, """(async()=>{ SS.lockSos.enabled=%s; SS.shakeReveal.enabled=%s; saveStore(); volSosSync(); await new Promise(r=>setTimeout(r,2500));
      return 'switches %s: lock='+lockSosWanted()+' shows-button='+shakeRevealWanted()+' power+shake='+pwrWanted(); })()""" % (on, on, sys.argv[2])))
elif step == 'result':
    print(ev(ws, "'web alert started: '+(window.__sosHits===undefined?'(page was reloaded)':window.__sosHits)+' sosPhase='+sosPhase+' queued='+(typeof sosQueueRead==='function'?sosQueueRead().length:'n/a')+' history='+((SS.sosHistory||[]).length)"))
elif step == 'hits':
    print(ev(ws, "'web triggerSOS hits='+window.__sosHits"))
elif step == 'sosbtn':
    print(ev(ws, """(async()=>{ const p=Capacitor.Plugins.ShomerNative; const r=await p.setVolSosConfig({enabled:true,test:false,lock:true,reveal:true,lang:'he',cd:10});
      window._volNativeVer=(r&&r.version)||0; window.__act=0; window.__siren=0;
      window.activateSOS=function(){ window.__act++; console.log('TEST activateSOS'); }; window.startSosAlarm=function(){ window.__siren++; };
      try{ SS.sos.holdToArm=false; }catch(e){} onSosTap(); return 'SOS button tapped, app='+window._volNativeVer+' nativeCdOK='+sosNativeCdOK(); })()"""))
elif step == 'webcd':
    print(ev(ws, """(()=>{ const ov=document.getElementById('sos-cd'), pre=document.getElementById('sos-pre');
      return 'web countdown='+!!((ov&&ov.classList.contains('on'))||(pre&&pre.classList.contains('on')))+' sosPhase='+sosPhase; })()"""))
elif step == 'btnhits':
    print(ev(ws, "'activate='+window.__act+' siren='+window.__siren+' sosPhase='+sosPhase"))
elif step == 'cancel':
    print(ev(ws, """(async()=>{ const p=Capacitor.Plugins.ShomerNative; try{ await p.cancelPreAlarm(); }catch(e){} try{ await p.stopAlarm(); }catch(e){}
      window._shakeFiredAt=0; return 'cancelled, hits='+window.__sosHits; })()"""))
