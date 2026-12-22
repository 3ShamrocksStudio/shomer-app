# The web pre-alarm in real Chrome: what is heard, second by second. Only this folder is reachable (every other address
# is blocked) and the send functions are stubs, so no SOS can leave. (c) 2026 3Shamrocks Studio (Dave Markovich).
import os,sys; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','tools')); import _offline   # no test reaches the live service
from playwright.sync_api import sync_playwright as S
import subprocess, time, json, sys
srv=subprocess.Popen([sys.executable,'-m','http.server','8765'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL); time.sleep(1)
REC='''()=>{ window.__rec=[]; window.__sent=[]; const C=AudioNode.prototype.connect; window.__buz=[];
 navigator.vibrate=function(p){ window.__buz.push(1); return true; };
 AudioNode.prototype.connect=function(d,...a){ if(d===this.context.destination&&!this.__r){ const x=this.context; if(!x.__sp){ const p=x.createScriptProcessor(2048,1,1); p.__r=true; x.__sp=p;
   p.onaudioprocess=e=>{ const b=e.inputBuffer.getChannelData(0); let m=0; for(const v of b) m=Math.max(m,Math.abs(v)); window.__rec.push([performance.now(),m]); }; C.call(p,x.destination); } C.call(this,x.__sp); }
  return C.call(this,d,...a); }; }'''
STUB='''()=>{ activateSOS=function(){ __sent.push('activate'); }; startSosAlarm=function(){ __sent.push('siren'); }; triggerSOS=function(){ __sent.push('trigger'); };
 sosPreEnd=function(){ window._sosPre=false; clearInterval(_sosPreT); _sosPreT=null; sosPreHide(); __sent.push('end'); }; }'''
def shape(r,t0,secs):
    out=[]
    for i in range(secs*4):
        v=[m for t,m in r if t0+i*250<=t<t0+i*250+250]; out.append(round(max(v),2) if v else 0)
    return out
bad=0
with S() as p:
    b=p.chromium.launch(channel='chrome',args=['--autoplay-policy=no-user-gesture-required'])
    for lang in ('he','en','ar'):
        for mode in ('full','cancel','simple','offline'):
            if lang!='he' and mode in('simple','offline'): continue
            c=b.new_context(viewport={'width':390,'height':844},service_workers='block'); g=c.new_page(); errs=[]
            g.on('pageerror',lambda e:errs.append(str(e)[:120]))
            c.route('**/*',lambda r:r.continue_() if r.request.url.startswith('http://localhost:8765/') and not(mode=='offline' and '/sound/' in r.request.url) else r.abort())
            g.add_init_script('('+REC+')()'); g.goto('http://localhost:8765/shomer.html',wait_until='load'); g.wait_for_timeout(2500); g.evaluate(STUB)
            g.evaluate(f"setLang('{lang}')"); g.wait_for_timeout(1200)
            if mode=='simple': g.evaluate("()=>{ simpleOn=function(){return true;}; }")
            t0=g.evaluate("()=>{ curSosTrigger='shake'; sosPhase='countdown'; const t=performance.now(); sosPreStart(); return t; }")
            if mode=='cancel':
                g.wait_for_timeout(700); g.screenshot(path=f'{lang}.png'); g.evaluate("()=>document.getElementById('sos-pre-cancel').click()"); g.wait_for_timeout(3500)
            else: g.wait_for_timeout(10800)
            r=g.evaluate("()=>({rec:__rec,sent:__sent,buz:__buz.length,on:document.getElementById('sos-pre').classList.contains('on')})")
            s=shape(r['rec'],t0,11 if mode!='cancel' else 4)
            if mode=='cancel': ok=max(s[:3])>0.05 and max(s[5:])<0.01 and not r['sent'] and not r['on']
            else:
                beats=[max(s[k*4:k*4+4]) for k in range(2,10)]
                ok=all((v>0.15) if k%2==0 else (v<0.05) for k,v in zip(range(2,10),beats)) and max(s[:4])>0.05 and r['sent']==['end'] and r['buz'] in (10,11) and max(beats)-min(v for v in beats if v>0.15)<0.12
            bad+=not ok
            print('PASS' if ok else 'FAIL',lang,mode,'sent',r['sent'],'buzz',r['buz'],'levels per quarter second',s,'errors',errs[:3],flush=True); c.close()
    b.close()
srv.kill(); sys.exit(bad>0)
