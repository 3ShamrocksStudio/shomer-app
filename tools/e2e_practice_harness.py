"""Shared harness for e2e_practice.py: local server, a fake SH✡MER Android plugin, a blocked network.
(c) 2026 3Shamrocks Studio (Dave Markovich). All rights reserved."""
import asyncio, json, sys, http.server, threading, functools, os
import os,sys; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import _offline   # no test reaches the live service
from playwright.async_api import async_playwright
FAKE="""
window.__sent=[];
(function(){ var N={hits:0,until:+(sessionStorage.getItem('u')||0),pwr:true,calls:[]}; window.__N=N;
 var P={ setVolSosConfig:function(c){ c=JSON.parse(JSON.stringify(c)); N.calls.push(c);
   if('pwr' in c) N.pwr=c.pwr===true;
   if('pwrTest' in c){ N.until=c.pwrTest===true?Date.now()+180000:0; if(c.pwrTest===true) N.hits=0; }
   return new Promise(function(r){ setTimeout(function(){ r({ok:true,version:468,fsi:true,fsiAllowed:true,notif:true,lock:true,reveal:true,tile:true,tileAsk:true,samsung:false,pwr:true,pwrOn:N.pwr,cancels:N.cancels}); },5); }); },
  pwrTestStatus:function(){ return new Promise(function(r){ setTimeout(function(){ r({hits:N.hits,on:N.until>Date.now()}); },5); }); },
  setShakeConfig:function(c){ N.shake=c; return Promise.resolve({ok:true,version:468,btnGate:true}); },
  openSosCountdown:function(){ N.cd=(N.cd||0)+1; return Promise.resolve(); },
  a11yStatus:function(){ return Promise.resolve({on:false,available:false}); }, isNative:function(){ return Promise.resolve({native:true,platform:'android'}); },
  speak:function(o){ N.said=(N.said||[]).concat(o.text); return Promise.resolve(); }, requestAddTile:function(){ N.tile=1; return Promise.resolve({result:'added'}); },
  cancelPreAlarm:function(){return Promise.resolve();}, stopAlarm:function(){return Promise.resolve();}, startAlarm:function(){return Promise.resolve();}, enableBackgroundShake:function(){return Promise.resolve();}, disableBackgroundShake:function(){return Promise.resolve();} };
 window.Capacitor={isNativePlatform:function(){return true;},getPlatform:function(){return 'android';},Plugins:{ShomerNative:P},registerPlugin:function(){return P;}};
 /* the gesture as the phone does it: a practice hit while the window is open, otherwise the REAL countdown */
 N.gesture=function(){ if(!N.pwr) return 'off'; if(N.until>Date.now()){ N.hits++; return 'practice'; } N.real=(N.real||0)+1; return 'REAL'; };
 var hid=false; Object.defineProperty(document,'hidden',{get:function(){return hid;},configurable:true}); Object.defineProperty(document,'visibilityState',{get:function(){return hid?'hidden':'visible';},configurable:true});
 N.lock=function(){ hid=true; document.dispatchEvent(new Event('visibilitychange')); }; N.unlock=function(){ hid=false; document.dispatchEvent(new Event('visibilitychange')); };
})();
"""
def serve(root,port):
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self,*a): pass
    s=http.server.ThreadingHTTPServer(('127.0.0.1',port),functools.partial(Q,directory=root)); threading.Thread(target=s.serve_forever,daemon=True).start(); return s
def state(lang,**k):
    s={"onboarded":True,"lang":lang,"user":{"name":"Tester","phone":"","ageBand":"18_39"},"consent":{"share":False,"tos":True,"ts":1,"ver":"2026-07-10-draft"},"_lastVerSeen":"v468","volPractice":{"passes":3,"v":453,"lock":1,"ls":1,"fsi":1}}
    s.update(k); return s
async def page(b,url,lang,st,scale=1,rm=False,tz=None):
    c=await b.new_context(viewport={"width":390,"height":844},device_scale_factor=2,locale={"he":"he-IL","en":"en-US","ar":"ar"}[lang],reduced_motion='reduce' if rm else 'no-preference',service_workers='block',**({'timezone_id':tz} if tz else {}))
    p=await c.new_page(); p.errs=[]; p.on('pageerror',lambda e:p.errs.append(str(e)[:200]))
    async def g(r):
        u=r.request.url
        await (r.continue_() if u.startswith('http://127.0.0.1') and r.request.method=='GET' else r.abort())
    await p.route('**/*',g)
    await p.add_init_script(FAKE+"if(!localStorage.getItem('shomer_state_v1')) localStorage.setItem('shomer_state_v1',%s);"%json.dumps(json.dumps(st)))
    await p.goto(url,wait_until='domcontentloaded'); return p
async def launch(p): return await p.chromium.launch(executable_path=os.environ.get('CHROMIUM') or None,args=['--no-sandbox','--no-zygote','--disable-gpu','--single-process'])
