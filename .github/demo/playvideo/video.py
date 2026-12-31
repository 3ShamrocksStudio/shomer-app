"""Google Play review video, emulator driver (WebView DevTools). No SOS can leave the emulator: setup swaps the
web layer's triggerSOS for a counter, the test wall refuses the live service, and no SHOMERs exist on this phone.
Usage: video.py setup | after | ensure | openset | top | rect <id> | click <id> | is <js> | info | cancel
(c) 2026 3Shamrocks Studio (Dave Markovich). All rights reserved."""
import json, subprocess, sys, time, urllib.request
import websocket

def sh(cmd):
    return subprocess.run(cmd, shell=True, capture_output=True, text=True).stdout

def page_ws():
    for _ in range(25):
        pid = sh("adb shell pidof il.co.shomerapp").strip()
        if pid:
            sh("adb forward tcp:9222 localabstract:webview_devtools_remote_" + pid.split()[0])
            try:
                pages = [p for p in json.load(urllib.request.urlopen("http://127.0.0.1:9222/json", timeout=5)) if p.get('type') == 'page']
                if pages: return pages[0]['webSocketDebuggerUrl']
            except Exception: pass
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

STUB = """window.__realTrigger=window.__realTrigger||triggerSOS; if(window.__sosHits===undefined) window.__sosHits=0;
  window.triggerSOS=function(t){ window.__sosHits++; console.log('TEST triggerSOS '+t); };"""
ws = websocket.create_connection(page_ws(), timeout=60, suppress_origin=True)
step = sys.argv[1]
if step == 'setup':   # a returning user "Dana" (no phone number), English, power + shake not practised yet; then the app restarts
    print(ev(ws, """(async()=>{ %s
      Object.assign(SS, {onboarded:true, lang:'en', user:Object.assign({}, SS.user||{}, {name:'Dana', phone:'', ageBand:'18_39'}),
        consent:{share:false,tos:true,ts:1,ver:'2026-07-10-draft'}, _lastVerSeen:APP_VER,
        ageAsked:Date.now(), volPractice:{passes:3,v:453,lock:1,ls:1,fsi:1}, lockSos:{enabled:true,v:2}, shakeReveal:{enabled:true,v:2},
        trn:{v2:1, snooze:Date.now()+9e9, later:0}});
      SS.tourDone=true; delete SS.pwrShake; saveStore(); try{ localStorage.setItem('shomerTourDone','1'); }catch(e){} try{ sessionStorage.setItem('shomer_pop_shown','1'); }catch(e){}
      setTimeout(function(){ location.reload(); }, 300);
      return 'state saved, reloading, web='+APP_VER; })()""" % STUB))
elif step == 'after':   # after the restart: the stub again, no pop-ups, nothing open
    print(ev(ws, """(async()=>{ %s
      window.volPracticeMaybe=function(){}; try{ POPQ.shown=true; POPQ.q=[]; }catch(e){}
      try{ ['tp-bar','upd-modal','vol-test','vol-tip'].forEach(i=>{var e=document.getElementById(i);if(e)e.remove()}); }catch(e){}
      try{ closeAll(); }catch(e){} try{ volTestClose(); }catch(e){} try{ SS.ageAsked=SS.ageAsked||Date.now(); SS.tourDone=true; saveStore(); ageAskHide(); }catch(e){} try{ tourEnd(); var t=document.getElementById('tour-ov'); if(t) t.classList.remove('on'); }catch(e){}
      try{ if(currentLang!=='en') setLang('en'); }catch(e){}
      try{ volSosSync(); }catch(e){} await new Promise(r=>setTimeout(r,2000));
      var ob=document.getElementById('ob');
      return 'after restart: web='+APP_VER+' lang='+currentLang+' ob='+(ob?getComputedStyle(ob).display:'-')+' pwrOK='+window._pwrOK+' pwrWanted='+pwrWanted()+' lock='+lockSosWanted()+' name='+(SS.user&&SS.user.name); })()""" % STUB))
elif step == 'ensure':
    print(ev(ws, "(()=>{ %s window.volPracticeMaybe=function(){}; try{ POPQ.shown=true; POPQ.q=[]; }catch(e){} return 'stub ok, hits='+window.__sosHits+' lang='+currentLang; })()" % STUB))
elif step == 'openset':
    print(ev(ws, """(async()=>{ try{ volTestClose(); }catch(e){} op('sh-set'); await new Promise(r=>setTimeout(r,700));
      try{ pwrReflect(); volSosReflect && volSosReflect(); }catch(e){}
      var b=document.querySelector('#sh-set .sh-body'); if(b) b.scrollTop=0; return 'settings open: '+document.getElementById('sh-set').classList.contains('open'); })()"""))
elif step == 'top':
    print(ev(ws, "(()=>{ var b=document.querySelector('#sh-set .sh-body'); if(b) b.scrollTo({top:0,behavior:'smooth'}); return 'top'; })()"))
elif step == 'rect':   # scroll it into view, then its centre in device pixels inside the WebView
    print(ev(ws, """(async()=>{ var a='%s', e=document.getElementById(a)||document.querySelector(a); if(!e) return 'none';
      var r0=e.getBoundingClientRect(); if(r0.top<60||r0.bottom>innerHeight-60){ e.scrollIntoView({block:'center',behavior:'smooth'}); await new Promise(r=>setTimeout(r,900)); }
      var r=e.getBoundingClientRect(), d=devicePixelRatio; return Math.round((r.left+Math.min(r.width/2,140))*d)+' '+Math.round((r.top+r.height/2)*d)+' '+Math.round(innerHeight*d); })()""" % sys.argv[2]))
elif step == 'click':
    print(ev(ws, "(()=>{ var a='%s', e=document.getElementById(a)||document.querySelector(a); if(!e) return 'none'; e.click(); return 'clicked'; })()" % sys.argv[2]))
elif step == 'is':
    print(ev(ws, "(()=>{ try{ return String(!!(%s)); }catch(e){ return 'err '+e; } })()" % sys.argv[2]))
elif step == 'info':
    print(ev(ws, """(()=>{ var g=function(i){ var e=document.getElementById(i); return e?e.textContent.trim().slice(0,140):'-'; };
      return JSON.stringify({lang:currentLang, pwrOK:window._pwrOK, pwrWanted:pwrWanted(), lock:lockSosWanted(), pwrSub:g('pwr-sub'), trnR:g('trn-r'), trnSt:g('trn-st'),
        checks:document.querySelectorAll('#pwr-cks .vp-ck.on').length, card:!!document.getElementById('vol-test'), hits:window.__sosHits, sosPhase:sosPhase}); })()"""))
elif step == 'cancel':
    print(ev(ws, """(async()=>{ const p=Capacitor.Plugins.ShomerNative; try{ await p.cancelPreAlarm(); }catch(e){} try{ await p.stopAlarm(); }catch(e){} return 'cancelled, hits='+window.__sosHits; })()"""))
