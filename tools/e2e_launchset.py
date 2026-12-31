"""launch-set-1223 on a simulated phone (390 x 844), HE / EN / AR. Five checks:
1 an invite link shows who invited you before sign-up, and the terms box fits
2 the invitee's "Call" reaches the inviter (number taken from the invite)
3 SOS with no SHOMERs: says nobody was alerted, no "location shared", the call offer shows; with one SHOMER the count is 1
4 iPhone: the Google Play buttons on the landing page open the app in the browser
5 the changed screens fit at 390 px (no sideways overflow), with pictures for a look
Local copy only: a static server on 127.0.0.1, every other request aborted, names refused (_offline), the
workflow's netwall on the machine. The database is faked in the page; nothing is signed in and nothing is sent.
Usage: python3 tools/e2e_launchset.py OUTDIR    (c) 2026 3Shamrocks Studio (Dave Markovich). All rights reserved."""
import re, asyncio, json, os, sys, urllib.parse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import _offline   # no test reaches the live service
from e2e_practice_harness import serve, page, state, async_playwright, FAKE
async def launch(pw): return await pw.chromium.launch(args=['--no-sandbox','--disable-gpu'])   # one process per page: closing a page must not close the browser
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OUT=sys.argv[1] if len(sys.argv)>1 else 'launchset-out'; os.makedirs(OUT,exist_ok=True)
PORT=8861; U='http://127.0.0.1:%d/'%PORT; R=[]
NAMES={'he':'דנה','en':'Dana','ar':'دانا'}; LOC={'he':'he-IL','en':'en-US','ar':'ar'}
IPHONE='Mozilla/5.0 (iPhone; CPU iPhone OS 18_2 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.2 Mobile/15E148 Safari/604.1'
def ck(lang,n,ok,x=None): R.append(bool(ok)); print(('PASS ' if ok else 'FAIL ')+lang+' '+n+('' if x is None else '  '+json.dumps(x,ensure_ascii=False)[:240]))
FIT="(function(ids){ return ids.filter(function(i){ var e=document.getElementById(i); return e&&e.offsetWidth&&(e.scrollWidth>e.clientWidth+1||e.getBoundingClientRect().right>innerWidth+1||e.getBoundingClientRect().left<-1); }); })"
FAKEDB="""(function(ph){ window.__w=[]; var ref=function(p){ return { once:function(){ return Promise.resolve({ val:function(){ return /^invites\\//.test(p)?{fromUid:'u-inviter',ts:Date.now(),name:packInvite('Dana',ph,'')}:null; } }); },
  set:function(v){ __w.push(['set',p]); return Promise.resolve(); }, update:function(){ __w.push(['update',p]); return Promise.resolve(); }, remove:function(){ return Promise.resolve(); },
  on:function(){}, off:function(){}, child:function(c){ return ref(p+'/'+c); }, push:function(){ return ref(p+'/x'); }, transaction:function(){ return Promise.resolve({committed:true}); } }; };
  FB.ready=true; FB.uid='u-invitee'; FB.db={ref:ref}; })"""
async def fresh(b,lang,ua=None):
    kw=dict(viewport={"width":390,"height":844},device_scale_factor=2,locale=LOC[lang],service_workers='block')
    if ua: kw['user_agent']=ua
    c=await b.new_context(**kw); p=await c.new_page(); p.errs=[]; p.on('pageerror',lambda e:p.errs.append(str(e)[:200]))
    async def g(r): await (r.continue_() if r.request.url.startswith('http://127.0.0.1') and r.request.method=='GET' else r.abort())
    await p.route('**/*',g); return p
async def run(b,lang):
    he=lang=='he'
    # 1. invite link -> download page -> app sign-up, name shown, terms box fits
    p=await fresh(b,lang)
    await p.goto(U+'index.html?g=TESTTOKEN0001&c=1234#n='+urllib.parse.quote(NAMES[lang]),wait_until='domcontentloaded'); await p.wait_for_timeout(5000)
    st=await p.evaluate("()=>{ try{ setLang&&setLang(%s); }catch(e){} try{ applyTranslations(); }catch(e){} var d=document.getElementById('ob-d0'); return {url:location.pathname+location.hash, d0:d&&d.textContent, shown:!!(d&&d.offsetHeight)}; }"%json.dumps(lang))
    ck(lang,'invite link opens the app sign-up',st['url'].startswith('/shomer.html'),st['url'])
    ck(lang,'sign-up says who invited you',st['shown'] and NAMES[lang] in (st['d0'] or ''),st['d0'])
    await p.screenshot(path=f'{OUT}/{lang}-1-invite-signup.png')
    try: await p.evaluate("()=>{ var e=document.getElementById('ob-agree-lbl'); if(e) e.scrollIntoView({block:'center'}); }"); await p.wait_for_timeout(300); await p.screenshot(path=f'{OUT}/{lang}-1b-terms.png')
    except Exception: pass
    bad=await p.evaluate(FIT+"(['ob-d0','ob-agree-lbl','ob-agree-txt'])"); ck(lang,'sign-up texts fit at 390 px',not bad,bad)
    ck(lang,'no script errors on sign-up',not p.errs,p.errs); await p.context.close()
    # 2. invitee accepts: the inviter's number comes with the invite, so Call works
    p=await page(b,U+'shomer.html',lang,state(lang,ageAsked=True)); E=p.evaluate; await p.wait_for_timeout(4500)
    r=await E("()=>{ "+FAKEDB+"('972500000000'); SS.consent=Object.assign(SS.consent||{},{share:true,ts:Date.now()}); window.gdRequireConsent=function(){return true;}; try{ gdConnect('TESTTOKEN0002','Dana',true); }catch(e){ return 'err '+e.message; } return 'ok'; }")
    await p.wait_for_timeout(1200)
    m=await E("()=>{ var m=(SS.circleMembers||[]).find(function(x){return x.partnerUid==='u-inviter';}); return m?{ph:m.phoneCanon||'',wait:!!m.awaitConfirm}:null; }")
    ck(lang,'invitee gets the inviter as a SHOMER with a number',r=='ok' and m and m['ph']=='972500000000',[r,m])
    tel=await E("()=>{ var m=(SS.circleMembers||[]).find(function(x){return x.partnerUid==='u-inviter';}); return m&&m.phoneCanon?('tel:+'+m.phoneCanon):''; }")
    ck(lang,'Call dials the inviter in international form',tel=='tel:+972500000000',tel)
    await p.screenshot(path=f'{OUT}/{lang}-2-invitee-toast.png'); await p.context.close()
    # 3. SOS with nobody to alert, then with one SHOMER
    p=await page(b,U+'shomer.html',lang,state(lang,circleMembers=[],ageAsked=True)); E=p.evaluate; await p.wait_for_timeout(4500)
    await E("()=>{ SS.circleMembers=[]; SS.consent.share=true; window.__sentSos=[]; window.fbAlertPairedSos=function(){ __sentSos.push(1); }; sosPhase='countdown'; curSosTrigger='manual'; activateSOS(); }"); await p.wait_for_timeout(2600)
    s=await E("()=>({t:(document.getElementById('ss-t')||{}).textContent||'', s:(document.getElementById('ss-s')||{}).textContent||'', call:!!document.getElementById('callpol-bar'), phase:sosPhase})")
    ck(lang,'no SHOMERs: says nobody was alerted and to call the police',s['phase']=='active' and ('100' in s['s'] or '911' in s['s'] or '112' in s['s']) and (('לא נשלחה' in s['s']) if he else True),s)
    ck(lang,'no SHOMERs: title says nothing about the location',not any(w in s['t'] for w in ('מיקום','location','موقع')),s['t'])
    ck(lang,'no SHOMERs: the call offer is on screen',s['call'])
    tt=await E("()=>Array.from(document.querySelectorAll('.toast,#toast,[class*=toast]')).map(function(e){return e.textContent;}).join(' | ')")
    ck(lang,'no SHOMERs: no notice says the SOS is being sent to SHOMERs',not any(w in tt for w in ('שולח SOS','Sending SOS','جارٍ إرسال')),tt[:200])
    t2=await E("()=>{ window._myPos=function(){ return {lat:32.08,lng:34.78}; }; try{ reflectSosType(); }catch(e){ return 'err '+e.message; } return (document.getElementById('ss-t')||{}).textContent||''; }")
    ck(lang,'no SHOMERs: still nothing about the location once it is known',not any(w in t2 for w in ('מיקום','location','موقع')),t2)
    await p.screenshot(path=f'{OUT}/{lang}-3-sos-no-shomers.png')
    bad=await E(FIT+"(['ss-t','ss-s','callpol-bar'])"); ck(lang,'SOS texts fit at 390 px',not bad,bad)
    await E("()=>{ try{ sosImOk(); }catch(e){} }"); await p.wait_for_timeout(800)
    n=await E("()=>{ SS.circleMembers=[{id:'m1',name:'Dana',partnerUid:'g1',phoneCanon:'972501112233'},{id:'m2',name:'Waiting',awaitConfirm:true,partnerUid:'g2'},{id:'m3',name:'Pend',pending:true,partnerUid:'g3'}]; return sosReachCount(); }")
    ck(lang,'one confirmed SHOMER of three counts as 1',n==1,n)
    ck(lang,'no script errors in SOS',not p.errs,p.errs); await p.context.close()
    # 6. the first-use tour is open when an SOS starts (countdown, then active)
    p=await page(b,U+'shomer.html',lang,state(lang,circleMembers=[],ageAsked=True)); E=p.evaluate; await p.wait_for_timeout(4500)
    TOUR="()=>!!document.querySelector('#tour-ov.on')"
    await E("()=>{ try{ localStorage.removeItem('shomerTourDone'); }catch(e){} SS.circleMembers=[]; startFeatureTour(true); }"); await p.wait_for_timeout(600)
    ck(lang,'tour: open before the SOS',await E(TOUR))
    await E("()=>{ window.sosNativeCdOK=function(){return false;}; beginSOS('manual'); }"); await p.wait_for_timeout(500)
    ck(lang,'tour: closed by the SOS countdown',not await E(TOUR))
    await E("()=>{ try{ startFeatureTour(true); }catch(e){} }"); await p.wait_for_timeout(300)
    ck(lang,'tour: cannot open during the countdown',not await E(TOUR))
    await E("()=>{ try{ cancelCountdown(); }catch(e){} }"); await p.wait_for_timeout(800)
    await E("()=>{ sosPhase='idle'; sosActive=false; startFeatureTour(true); }"); await p.wait_for_timeout(600)
    ck(lang,'tour: open again before the second SOS',await E(TOUR))
    await E("()=>{ SS.consent.share=true; sosPhase='countdown'; curSosTrigger='manual'; activateSOS(); }"); await p.wait_for_timeout(2700)
    ck(lang,'tour: closed by the active SOS, no dark layer',not await E(TOUR) and await E("()=>{ var o=document.getElementById('tour-ov'); return !o||getComputedStyle(o).display==='none'; }"))
    HIT="""(sel)=>{ var e=document.querySelector(sel); if(!e||!e.offsetWidth) return 'missing'; var r=e.getBoundingClientRect(); var t=document.elementFromPoint(r.left+r.width/2,r.top+r.height/2); return (t&&(t===e||e.contains(t)))?'ok':('covered by '+(t&&(t.id||t.className)||'nothing')); }"""
    VIS="""()=>{ var s=document.getElementById('sos-strobe'); return (s&&s.offsetHeight)?'.strobe-stop':'#ss-cancel'; }"""
    stopSel=await E(VIS); st1=await E(HIT,stopSel); call1=await E(HIT,'#callpol-go')
    msg=await E("""()=>{ var bad=['No SHOMER','לא נשלחה','لم يُنبَّه']; var els=Array.from(document.querySelectorAll('#toasts .toast,#ss-s')).filter(function(e){ return e.offsetHeight&&bad.some(function(b){return e.textContent.indexOf(b)>=0;}); }); var c=document.getElementById('callpol-bar'); var q=c&&c.getBoundingClientRect();
      return els.map(function(e){ var r=e.getBoundingClientRect(); var t=document.elementFromPoint(r.left+r.width/2,r.top+Math.min(14,r.height/2)); var free=!!(t&&(t===e||e.contains(t))); var under=q?!(q.bottom<=r.top||q.top>=r.bottom):false; return {id:e.id||'toast',free:free,underCall:under}; }); }""")
    ck(lang,'tour then SOS: the Stop on screen takes a tap ('+stopSel+')',st1=='ok',st1)
    ck(lang,'tour then SOS: Call takes a tap',call1=='ok',call1)
    ck(lang,'"nobody was alerted" is on screen and not covered by the police offer',any(m['free'] and not m['underCall'] for m in msg),msg)
    await p.screenshot(path=f'{OUT}/{lang}-5-sos-after-tour.png')
    await E("()=>{ try{ startFeatureTour(true); }catch(e){} }"); await p.wait_for_timeout(300)
    ck(lang,'tour: cannot open during the active SOS',not await E(TOUR))
    await E("()=>{ stopMaxAttention(); toast('test notice','amb'); }"); await p.wait_for_timeout(400)   # strobe off, SOS still on: the red strip is the screen
    st2=await E(HIT,'#ss-cancel'); line2=await E(HIT,'#ss-s')
    ck(lang,'strobe off: notices leave the SOS strip free (Stop and the "nobody alerted" line)',st2=='ok' and line2=='ok',[st2,line2])
    await p.screenshot(path=f'{OUT}/{lang}-6-sos-strip-with-notices.png')
    box=await p.locator('#ss-cancel').bounding_box(); await p.mouse.click(box['x']+box['width']/2,box['y']+box['height']/2); await p.wait_for_timeout(900)
    st=await E("()=>({phase:sosPhase, t:(document.getElementById('ss-t')||{}).textContent||''})")
    ck(lang,'a real tap on Stop is received',st['phase']!='active' or any(w in st['t'] for w in ('הושתקה','Siren stopped','إسكات')),st)
    ck(lang,'no script errors (tour + SOS)',not p.errs,p.errs); await p.context.close()
    # 7. police number: English (US) phone; Israel by time zone, by location, by +972 account; a phone really in the US
    for tzid,setup,want,name in (('Asia/Jerusalem',"",'100','in Israel, no location yet'),
                                ('Asia/Jerusalem',"userLat=32.08; userLng=34.78;",'100','in Israel, location found'),
                                ('Etc/UTC',"SS.country='IL';",'100','phone clock on UTC, +972 account, no location'),
                                ('America/New_York',"userLat=40.71; userLng=-74.0;",'911','really in the US')):
        c=await b.new_context(viewport={"width":390,"height":844},locale='en-US',timezone_id=tzid,service_workers='block'); q=await c.new_page()
        async def g(r): await (r.continue_() if r.request.url.startswith('http://127.0.0.1') and r.request.method=='GET' else r.abort())
        await q.route('**/*',g); await q.add_init_script("localStorage.setItem('shomer_state_v1',%s);"%json.dumps(json.dumps(state(lang,ageAsked=True))))
        await q.goto(U+'shomer.html',wait_until='domcontentloaded'); await q.wait_for_timeout(3500)
        got=await q.evaluate("()=>{ "+setup+" return policeNum(); }")
        ck(lang,'police number, English (US) phone '+name+': '+want,got==want,got); await c.close()
    # 8. claims texts at 390 px: update note, status lines, get-app banner, iPhone tips, notification prompt, quiz question, privacy page
    FITX="(sel)=>{ var bad=[]; document.querySelectorAll(sel).forEach(function(e){ if(!e.offsetWidth) return; var r=e.getBoundingClientRect(); if(e.scrollWidth>e.clientWidth+1||r.right>innerWidth+1||r.left<-1) bad.push((e.id||e.className||e.tagName)+''); }); return bad; }"
    p=await page(b,U+'shomer.html',lang,state(lang,ageAsked=True)); E=p.evaluate; await p.wait_for_timeout(4500)
    await E("()=>{ window.popupTurn=function(){return true;}; window.popupSchedule=function(k,pr,fn){ try{fn();}catch(e){} }; window.nativeTooOld=function(){return false;}; window.popupTypingOrSetup=function(){return false;}; document.querySelectorAll('#nudge-bar,.nudge-bar,#tour-ov').forEach(function(e){e.remove();}); try{ localStorage.setItem('shomerTourDone','1'); }catch(e){} }")
    nt=await E("()=>fetch('version.json',{cache:'no-store'}).then(function(r){return r.json();}).then(function(d){ try{ updShowBanner(d.v,true,d.notes); }catch(e){ return 'err '+e.message; } var m=document.getElementById('upd-modal'); return m?m.textContent.slice(0,1200):'no modal'; })")
    await p.wait_for_timeout(500); await E("()=>{ document.querySelectorAll('#nudge-bar,.nudge-bar,#tour-ov').forEach(function(e){e.remove();}); try{ localStorage.setItem('shomerTourDone','1'); }catch(e){} }"); await p.screenshot(path=f'{OUT}/{lang}-7a-update-note.png')
    ck(lang,'claims: update note says the alarm may come late, iPhone needs the app open',any(w in nt for w in ('באיחור','may come late','قد يتأخر')),nt[:160])
    bad=await E("()=>{ var b=[]; document.querySelectorAll('#upd-modal *').forEach(function(e){ if(!e.offsetWidth) return; var r=e.getBoundingClientRect(); if(r.right>innerWidth+1||r.left<-1) b.push((e.id||e.className||e.tagName)+' '+Math.round(r.left)+'-'+Math.round(r.right)); }); return b.slice(0,6); }")
    ck(lang,'claims: update note stays inside the 390 px screen',not bad,bad)
    await E("()=>{ var m=document.getElementById('upd-modal'); if(m) m.remove(); document.querySelectorAll('#toasts .toast').forEach(function(t){t.remove();}); }")
    lines=[]
    for ps in ('granted','install-required','default'):
        await E("(ps)=>{ window.fbForceReconnect=function(){}; FB.ready=true; FB.connected=true; FB._authReady=true; FB.pushState=ps; document.querySelectorAll('#toasts .toast').forEach(function(t){ if(/מחובר|connected|متصل/.test(t.textContent)&&!/✓/.test(t.textContent)) t.remove(); }); explainStatus(); }",ps); await p.wait_for_timeout(250)
    tt=await E("()=>Array.from(document.querySelectorAll('#toasts .toast')).map(function(t){return t.textContent;})")
    tt=[t for t in tt if '✓' in t or '⚠' in t]
    ck(lang,'claims: status lines make no promise about a closed app',len(tt)>=3 and not any(w in ' '.join(tt) for w in ('סגורה','app is closed','backgrounded','مغلق')),tt)
    await E("()=>{ document.querySelectorAll('#nudge-bar,.nudge-bar,#tour-ov').forEach(function(e){e.remove();}); try{ localStorage.setItem('shomerTourDone','1'); }catch(e){} }"); await p.screenshot(path=f'{OUT}/{lang}-7b-status-lines.png')
    ck(lang,'claims: status lines fit at 390 px',not await E(FITX,'#toasts .toast, #toasts .t-tx'))
    await E("()=>{ document.querySelectorAll('#toasts .toast').forEach(function(t){t.remove();}); var q=(typeof TRAIN_Q!=='undefined'?TRAIN_Q:null); }")
    qq=await E("""()=>{ var he=currentLang==='he', ar=currentLang==='ar'; var t=he?'איך השומרים שלכם יכולים לקבל SOS כשהטלפון שלהם נעול?':ar?null:'How can your SHOMERs get your SOS when their phone is locked?';
      var found=null; try{ var src=document.documentElement.innerHTML; }catch(e){}
      for(var k in window){ try{ var v=window[k]; if(Array.isArray(v)&&v.length>5&&Array.isArray(v[0])&&typeof v[0][1]==='string'){ for(var i=0;i<v.length;i++){ if(String(v[i][1]).indexOf('נעול')>=0&&String(v[i][1]).indexOf('SOS')>=0){ found=v[i]; break; } } } }catch(e){} if(found) break; }
      if(!found) return null; var q=he?found[1]:(ar&&found[7])?found[7]:found[3], opts=he?found[2]:(ar&&found[8])?found[8]:found[4];   /* Arabic falls back to English when the entry has none, as the app does */ toast(q+'  ·  '+(opts&&opts[0]||''),''); return [q,opts&&opts[0]]; }""")
    await p.wait_for_timeout(250); await E("()=>{ document.querySelectorAll('#nudge-bar,.nudge-bar,#tour-ov').forEach(function(e){e.remove();}); try{ localStorage.setItem('shomerTourDone','1'); }catch(e){} }"); await p.screenshot(path=f'{OUT}/{lang}-7c-quiz-question.png')
    ck(lang,'claims: quiz question is the locked-phone one, answer names the Android app',bool(qq) and 'Android' in (qq[1] or '') or 'אנדרואיד' in str(qq) or 'أندرويد' in str(qq),qq)
    await p.context.close()
    # get-app banner (Android browser), iPhone tips, notification prompt
    p=await fresh(b,lang,'Mozilla/5.0 (Linux; Android 14; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Mobile Safari/537.36')
    await p.add_init_script("localStorage.setItem('shomer_state_v1',%s);"%json.dumps(json.dumps(state(lang,ageAsked=True))))
    await p.goto(U+'shomer.html',wait_until='domcontentloaded'); await p.wait_for_timeout(4500)
    g=await p.evaluate("()=>{ window.popupTurn=function(){return true;}; try{ localStorage.removeItem('shomerGetAppDismissed'); showGetAppBanner(); }catch(e){ return 'err '+e.message; } var b=document.querySelector('.getapp-banner'); return b?b.textContent:'none'; }")
    ck(lang,'claims: get-app banner says lock-screen SOS in this language, no tracking claim',any(w in g for w in ({'he':('מסך הנעילה',),'en':('lock screen',),'ar':('القفل',)}[lang])) and not any(w in g for w in ('סגורה','app is closed','مغلق')),g[:120])
    await p.wait_for_timeout(300); await p.evaluate("()=>{ document.querySelectorAll('#nudge-bar,.nudge-bar,#tour-ov').forEach(function(e){e.remove();}); try{ localStorage.setItem('shomerTourDone','1'); }catch(e){} }"); await p.screenshot(path=f'{OUT}/{lang}-7d-getapp-banner.png')
    ck(lang,'claims: get-app banner fits at 390 px',not await p.evaluate(FITX,'.getapp-banner, .getapp-banner *'))
    await p.evaluate("()=>{ document.querySelectorAll('.getapp-banner').forEach(function(e){e.remove();}); try{ localStorage.removeItem('shomerAlertsPrompted'); }catch(e){} window.bgAlertsState=function(){return 'default';}; maybePromptBackgroundAlerts(); }"); await p.wait_for_timeout(300)
    a=await p.evaluate("()=>{ var d=document.querySelector('.a2hs'); return d?d.textContent:'none'; }")
    ck(lang,'claims: notification prompt makes no closed-app promise',a!='none' and not any(w in a for w in ('סגורה','app is closed','مغلق')),a[:140])
    await p.evaluate("()=>{ document.querySelectorAll('#nudge-bar,.nudge-bar,#tour-ov').forEach(function(e){e.remove();}); try{ localStorage.setItem('shomerTourDone','1'); }catch(e){} }"); await p.screenshot(path=f'{OUT}/{lang}-7e-notif-prompt.png'); ck(lang,'claims: notification prompt fits at 390 px',not await p.evaluate(FITX,'.a2hs, .a2hs *'))
    await p.context.close()
    p=await fresh(b,lang,IPHONE); await p.add_init_script("localStorage.setItem('shomer_state_v1',%s);"%json.dumps(json.dumps(state(lang,ageAsked=True))))
    await p.goto(U+'shomer.html',wait_until='domcontentloaded'); await p.wait_for_timeout(4500)
    a=await p.evaluate("()=>{ window.popupTurn=function(){return true;}; try{ sessionStorage.removeItem('shomerInstallDismissed'); maybePromptInstall(); }catch(e){ return 'err '+e.message; } var d=document.querySelector('.ios-install'); return d?d.textContent:'none'; }")
    ck(lang,'claims: iPhone tip says SOS reaches you while SH✡MER is open',any(w in a for w in ('פתוחה','is open','مفتوحًا')),a[:160])
    await p.wait_for_timeout(300); await p.evaluate("()=>{ document.querySelectorAll('#nudge-bar,.nudge-bar,#tour-ov').forEach(function(e){e.remove();}); try{ localStorage.setItem('shomerTourDone','1'); }catch(e){} }"); await p.screenshot(path=f'{OUT}/{lang}-7f-iphone-tip.png'); ck(lang,'claims: iPhone tip fits at 390 px',not await p.evaluate(FITX,'.ios-install, .ios-install *'))
    await p.context.close()
    # privacy page, the alarm and danger-zone paragraphs in this language
    p=await fresh(b,lang); await p.goto(U+'privacy.html',wait_until='domcontentloaded'); await p.wait_for_timeout(1500)
    key={'he':'אזעקה לשומרים שלך','en':'An alarm to your SHOMERs','ar':'إنذار لحُرّاسكم'}[lang]
    pv=await p.evaluate("""(k)=>{ var li=Array.from(document.querySelectorAll('li')).find(function(e){return e.textContent.indexOf(k)>=0;}); if(!li) return null; li.scrollIntoView({block:'center'}); var r=li.getBoundingClientRect();
       var dz=Array.from(document.querySelectorAll('p')).filter(function(e){return /SH✡MER/.test(e.textContent)&&/(Area A|שטח A|H1)/.test(e.textContent);}).map(function(e){return e.textContent;}).join(' ');
       return {txt:li.textContent.slice(0,200), fits:r.right<=innerWidth+1&&r.left>=-1&&li.scrollWidth<=li.clientWidth+1, dzPush:/push notification|התראת דחיפה|إشعارًا فوريًا/.test(dz)}; }""",key)
    await p.wait_for_timeout(300); await p.screenshot(path=f'{OUT}/{lang}-7g-privacy.png')
    ck(lang,'claims: privacy page alarm paragraph is there and fits',pv and pv['fits'],pv)
    ck(lang,'claims: privacy page no longer calls the danger-zone notice a push',pv and not pv['dzPush'],pv)
    await p.context.close()
    # 9. the SOS card's distance and time as DRAWN: each number beside its own unit, in reading order
    p=await page(b,U+'shomer.html',lang,state(lang,ageAsked=True)); E=p.evaluate; await p.wait_for_timeout(4500)
    MEAS="""(want)=>{ var d=document.querySelector('.in-sos-dist'); if(!d) return {err:'no card line'}; var tn=d.firstChild; while(tn&&tn.nodeType!==3) tn=tn.firstChild; if(!tn) return {err:'no text'};
      var t=tn.textContent, out={txt:t}; function x(tok,from){ var i=t.indexOf(tok,from||0); if(i<0) return null; var r=document.createRange(); r.setStart(tn,i); r.setEnd(tn,i+tok.length); var b=r.getBoundingClientRect(); return {i:i,l:b.left,r:b.right}; }
      var a=x(want[0]), au=x(want[1],a?a.i:0), b=x(want[2],au?au.i:0), bu=x(want[3],b?b.i:0); out.pos=[a,au,b,bu]; if(!a||!au||!b||!bu) return out;
      var rtl=getComputedStyle(d).direction==='rtl'; out.rtl=rtl;
      out.ok = rtl ? (a.l>b.r && au.r<=a.l+1 && au.l>b.r-1 && bu.r<=b.l+1) : (a.r<b.l && au.l>=a.r-1 && au.r<b.l+1 && bu.l>=b.r-1);
      return out; }"""
    UN={'he':('מ׳','ק״מ','דק׳'),'en':('m','km','min'),'ar':('م','كم','د')}[lang]
    cases=[('walk 233 m, 3 min',32.0779,34.7762,233,180,'foot',['233',UN[0],'3 ',UN[2]]),
           ('drive 2.4 km, 6 min',32.0779,34.7995,2400,360,'car',['2.40',UN[1],'6 ',UN[2]])]
    for name,lat,lng,dist,dur,mode,want in cases:
        await E("(a)=>{ try{ document.querySelectorAll('[id^=in-sos-]').forEach(function(e){e.remove();}); }catch(e){} userLat=32.0779; userLng=34.7740; showIncomingSOS('u0','Noa',{lat:a[0],lng:a[1],ts:Date.now(),name:'Noa'},0); }",[lat,lng])
        await p.wait_for_timeout(2500)
        r=await E("(a)=>{ respRoute={kind:'street',dist:a[0],dur:a[1],mode:a[2],from:[userLat,userLng],to:[respTarget.lat,respTarget.lng],ts:Date.now()}; updateResponderDistance(); return 1; }",[dist,dur,mode])
        m=await E(MEAS,want)
        ck(lang,'SOS card as drawn, '+name+': each number beside its unit, in reading order',m.get('ok') is True,m)
        await p.screenshot(path=f'{OUT}/{lang}-9-sos-distance-{mode}.png')
    await E("()=>{ respRoute={kind:'direct',dist:0,from:[userLat,userLng],to:[respTarget.lat,respTarget.lng],ts:Date.now()}; updateResponderDistance(); }")
    dl=await E("()=>{ var d=document.querySelector('.in-sos-dist'); return d?d.textContent:''; }")
    ck(lang,'SOS card, direct line: native unit, no Latin m in he / ar',(lang=='en') or (' m' not in dl and 'km' not in dl),dl)
    ck(lang,'no script errors (distance)',not p.errs,p.errs); await p.context.close()
    # 10. "no SHOMERs yet" line on the map, 360 px wide
    c=await b.new_context(viewport={"width":360,"height":740},device_scale_factor=2,locale=LOC[lang],service_workers='block'); p=await c.new_page(); p.errs=[]; p.on('pageerror',lambda e:p.errs.append(str(e)[:200]))
    async def g(r): await (r.continue_() if r.request.url.startswith('http://127.0.0.1') and r.request.method=='GET' else r.abort())
    await p.route('**/*',g); await p.add_init_script(FAKE+"if(!localStorage.getItem('shomer_state_v1')) localStorage.setItem('shomer_state_v1',%s);"%json.dumps(json.dumps(state(lang,ageAsked=True,circleMembers=[]))))
    await p.goto(U+'shomer.html',wait_until='domcontentloaded'); await p.wait_for_timeout(4500); E=p.evaluate
    ON="()=>!!document.getElementById('ns-line')"
    SET="(k)=>{ try{ localStorage.setItem('shomerTourDone','1'); document.querySelectorAll('#tour-ov,#nudge-bar,.nudge-bar').forEach(function(e){e.remove();}); }catch(e){} FB.ready=true; FB.connected=true; FB._authReady=true; window.__inv=0; window.shareInvite=function(){ window.__inv++; };"\
        " if(k==='none'){ FB._pairedUids={}; SS.circleMembers=[]; gdState().pairs=[]; } if(k==='one'){ FB._pairedUids={u1:{name:'x'}}; SS.circleMembers=[{id:'m1',name:'Dana',partnerUid:'u1',pairId:'g1'}]; gdState().pairs=[{id:'g1',partnerUid:'u1',linked:true,token:'t1',name:'Dana'}]; }"\
        " if(k==='loading'){ FB._pairedUids=undefined; SS.circleMembers=[]; gdState().pairs=[]; } nsLineTick(); return !!document.getElementById('ns-line'); }"
    await E(SET,'loading'); await p.wait_for_timeout(2300); ck(lang,'no-SHOMERs line: hidden while the list is still loading',not await E(ON))
    await E(SET,'one'); await p.wait_for_timeout(2300); ck(lang,'no-SHOMERs line: hidden with one SHOMER linked',not await E(ON))
    await E(SET,'none'); await p.wait_for_timeout(2300); ck(lang,'no-SHOMERs line: shown when nobody is linked',await E(ON))
    lay=await E("""()=>{ var l=document.getElementById('ns-line'); if(!l) return {err:'none'}; var r=l.getBoundingClientRect(); function hit(sel){ var e=document.querySelector(sel); if(!e||!e.offsetWidth) return false; var q=e.getBoundingClientRect(); return !(q.bottom<=r.top||q.top>=r.bottom||q.right<=r.left||q.left>=r.right); }
       var t=l.querySelector('.ns-tx'); return {txt:l.textContent, fits:r.left>=0&&r.right<=innerWidth&&t.scrollWidth<=t.clientWidth+1, sos:hit('#sos-btn'), legend:hit('#map-legend'), status:hit('#fb-status'), zoom:hit('.leaflet-control-zoom'), nav:hit('.bnav,#bnav,.bottom-nav'), h:Math.round(r.height)}; }""")
    ck(lang,'no-SHOMERs line: fits at 360 px and covers no SOS button, legend, status, zoom or bottom strip',lay.get('fits') and not any(lay.get(k) for k in ('sos','legend','status','zoom','nav')),lay)
    await p.screenshot(path=f'{OUT}/{lang}-10-no-shomers-line.png')
    await E("()=>{ document.querySelector('#ns-line .ns-go').click(); }"); await p.wait_for_timeout(200)
    ck(lang,'no-SHOMERs line: Send invite opens the existing invite',await E("()=>window.__inv===1"))
    await E(SET,'none'); await p.wait_for_timeout(300); had=await E(ON); await E("()=>{ var x=document.querySelector('#ns-line .ns-x'); if(x) x.click(); }"); await p.wait_for_timeout(2300)
    ck(lang,'no-SHOMERs line: X hides it (24 h)',had and not await E(ON) and await E("()=>Date.now()-(+localStorage.getItem('shomer_ns_hidden'))<5000"),had)
    await E("()=>{ localStorage.removeItem('shomer_ns_hidden'); }")
    await E(SET,'none'); await p.wait_for_timeout(300)
    await c.set_offline(True); await p.wait_for_timeout(2300); ck(lang,'no-SHOMERs line: hidden offline',not await E(ON)); await c.set_offline(False); await E(SET,'none'); await p.wait_for_timeout(300)
    ck(lang,'no-SHOMERs line: back when online and nobody linked',await E(ON))
    await E("()=>{ window.sosNativeCdOK=function(){return false;}; beginSOS('manual'); }"); await p.wait_for_timeout(150)
    ck(lang,'no-SHOMERs line: gone the moment an SOS countdown starts',not await E(ON))
    await p.wait_for_timeout(2300); ck(lang,'no-SHOMERs line: stays hidden during the countdown',not await E(ON))
    await E("()=>{ SS.consent.share=true; sosPhase='countdown'; curSosTrigger='manual'; activateSOS(); }"); await p.wait_for_timeout(2300)
    ck(lang,'no-SHOMERs line: stays hidden during the SOS',not await E(ON))
    await E("()=>{ try{ cancelCountdown(); }catch(e){} try{ resolveSOS(true,{safe:true}); }catch(e){} sosPhase='idle'; sosActive=false; document.body.classList.remove('sos-live'); }"); await p.wait_for_timeout(300)
    await E("()=>{ window._sosPractice=true; }"); await p.wait_for_timeout(2300); ck(lang,'no-SHOMERs line: hidden during practice',not await E(ON)); await E("()=>{ window._sosPractice=false; }")
    ck(lang,'no script errors (no-SHOMERs line)',not p.errs,p.errs); await c.close()
    # 11. Sign-up for a brand-new person: every refusal shows a plain message (fake code service, nothing leaves the wall)
    c=await b.new_context(viewport={"width":360,"height":740},device_scale_factor=2,locale=LOC[lang],service_workers='block'); p=await c.new_page(); p.errs=[]; p.on('pageerror',lambda e:p.errs.append(str(e)[:200]))
    async def g2(r): await (r.continue_() if r.request.url.startswith('http://127.0.0.1') and r.request.method=='GET' else r.abort())
    await p.route('**/*',g2)
    SVC={'mode':'ok','sent':0,'last':''}
    async def svc(r):
        u=r.request.url
        if r.request.method=='OPTIONS': return await r.fulfill(status=204,headers={'Access-Control-Allow-Origin':'*','Access-Control-Allow-Headers':'Content-Type','Access-Control-Allow-Methods':'POST, OPTIONS'})
        m=SVC['mode']; H={'Access-Control-Allow-Origin':'*','Content-Type':'application/json'}
        if u.endswith('/sendOTP'):
            SVC['sent']+=1; SVC['last']=r.request.post_data or ''
            if m=='net': return await r.abort()
            if m=='limit': return await r.fulfill(status=429,headers=H,body=json.dumps({'success':False,'code':60203,'error':'rate_limited'}))
            if m=='fail': return await r.fulfill(status=200,headers=H,body=json.dumps({'success':False,'error':'Invalid parameter To'}))
            return await r.fulfill(status=200,headers=H,body=json.dumps({'success':True,'status':'pending'}))
        if u.endswith('/verifyOTP'):
            if m=='net': return await r.abort()
            if m=='expired': return await r.fulfill(status=200,headers=H,body=json.dumps({'success':False,'verified':False,'expired':True,'error':'expired_or_used'}))
            return await r.fulfill(status=200,headers=H,body=json.dumps({'success':False,'verified':False,'status':'pending'}))
        await r.abort()
    await p.route(re.compile(r'https://shomer-verify-[^/]*\.twil\.io/.*'),svc)
    await p.add_init_script(FAKE+"if(!localStorage.getItem('shomer_state_v1')) localStorage.setItem('shomer_state_v1',%s);"%json.dumps(json.dumps(state(lang,onboarded=False,user={"name":"","phone":""}))))
    await p.goto(U+'shomer.html',wait_until='domcontentloaded'); await p.wait_for_timeout(3500); E=p.evaluate
    START="(ph)=>{ window._otpSending=false; window._lastOtpSend=0; _otpSends=0; _autoCallTried=false; window._otpLastCode=null; user={name:'T',phone:ph,city:''}; enterAppAnonymously(); return true; }"
    READ="""()=>{ var st=document.getElementById('ob-sms-status'), sub=document.getElementById('ob-sms-sub'), er=document.getElementById('ob-verify-err'), inp=document.getElementById('ob-code-inp');
       var r=st?st.getBoundingClientRect():null; return {st:st?st.textContent:'', sub:sub?sub.textContent:'', err:er?er.textContent:'', inputShown:!!(inp&&inp.offsetParent), stVisible:!!(r&&r.height>0&&r.top>=0&&r.bottom<=innerHeight), fs:st?getComputedStyle(st).fontSize:''}; }"""
    BAD=('Failed','rate_limited','Invalid parameter','expired_or_used','undefined','null')
    def plain(t): return bool(t.strip()) and not any(x in t for x in BAD)
    async def case(name,ph,mode,wait=1500):
        SVC['mode']=mode; SVC['sent']=0; await E(START,ph); await p.wait_for_timeout(wait); return await E(READ)
    il='972521234567'; us='12025550123'
    o=await case('il','972521234567','ok'); ck(lang,'sign-up: ordinary Israeli number gets "code sent" and the screen says it was sent',SVC['sent']==1 and plain(o['st']) and '✅' in o['st'] and o['stVisible'],o)
    ck(lang,'sign-up: the number goes to the service as +972...',('%2B'+il) in SVC['last'] or ('+'+il) in SVC['last'],SVC['last'][:40].replace(il,'<il>'))
    await p.screenshot(path=f'{OUT}/{lang}-11-signup-sent.png')
    o=await case('us',us,'ok'); ck(lang,'sign-up: ordinary US number gets "code sent"',SVC['sent']==1 and '✅' in o['st'],o)
    await E("()=>{ document.getElementById('ob-code-inp').value='123'; verifyTwilioCode(); }"); await p.wait_for_timeout(300); o=await E(READ)
    ck(lang,'code step: fewer than 6 digits says what to type',plain(o['err']),o['err'])
    SVC['mode']='wrong'; await E("()=>{ window._otpLastCode=null; document.getElementById('ob-code-inp').value='111111'; verifyTwilioCode(); }"); await p.wait_for_timeout(800); o=await E(READ)
    ck(lang,'code step: wrong code says so plainly',plain(o['err']) and '❌' in o['err'],o['err'])
    SVC['mode']='expired'; await E("()=>{ window._otpLastCode=null; document.getElementById('ob-code-inp').value='222222'; verifyTwilioCode(); }"); await p.wait_for_timeout(800); o=await E(READ)
    ck(lang,'code step: expired code says how to get a new one',plain(o['err']) and '⏳' in o['err'],o['err'])
    SVC['mode']='net'; await E("()=>{ window._otpLastCode=null; document.getElementById('ob-code-inp').value='333333'; verifyTwilioCode(); }"); await p.wait_for_timeout(800); o=await E(READ)
    ck(lang,'code step: no connection says so plainly',plain(o['err']),o['err'])
    o=await case('limit',il,'limit'); ck(lang,'sign-up: too many codes says wait an hour (no automatic call)',SVC['sent']==1 and plain(o['st']),o)
    o=await case('fail',il,'fail'); ck(lang,'sign-up: a refused send shows a plain message, not the service\'s words',plain(o['st']) and o['stVisible'],o)
    o=await case('net',il,'net',2500); ck(lang,'sign-up: no connection shows a plain message',plain(o['st']),o)
    await E("()=>{ _otpSends=4; window._otpSending=false; window._lastOtpSend=0; sendTwilioOTP(); }"); await p.wait_for_timeout(300); o=await E(READ)
    ck(lang,'sign-up: many tries in a row shows a plain message',plain(o['st']),o)
    fp=await E("()=>{ FOUNDER_PHONE='972549990000'; return FOUNDER_PHONE; }")   # a made-up number stands in for the founder's, so no real number is on the picture
    o=await case('founder',fp,'ok'); ck(lang,'founder number: no request is sent, the screen says no code was sent and why, code box hidden',SVC['sent']==0 and plain(o['st']) and 'support@' in o['st'] and not o['inputShown'] and o['stVisible'] and o['fs']=='13.5px',{k:v for k,v in o.items() if k!='sub'})
    nw=await E("()=>{ var b=document.querySelector('#ob-sms-status bdi'); var n=document.getElementById('ob-sms-noget'); return {emailOneLine: !!b && b.getClientRects().length===1, nogetHidden: !n || !n.offsetParent}; }")
    ck(lang,'founder screen: the email stays on one line and the no-code line is hidden',nw['emailOneLine'] and nw['nogetHidden'],nw)
    await p.screenshot(path=f'{OUT}/{lang}-11-signup-founder.png')
    await E("()=>{ sessionStorage.setItem('shomerFounderOk','?founder=1'); }"); o=await case('founder-link',fp,'ok')
    ck(lang,'founder number with the private link: the code is requested',SVC['sent']==1,None)
    await E("()=>{ sessionStorage.removeItem('shomerFounderOk'); SS.onboarded=true; SS.user=SS.user||{}; SS.user.phone='972521234567'; }"); o=await case('onboarded',il,'ok')
    ck(lang,'already signed-up device: no request, and it says why',SVC['sent']==0 and plain(o['st']),o)
    await E("()=>{ SS.onboarded=false; }")
    ck(lang,'no script errors (sign-up)',not p.errs,p.errs); await c.close()
    # format check on the form itself
    c=await b.new_context(viewport={"width":360,"height":740},locale=LOC[lang],service_workers='block'); p=await c.new_page(); p.errs=[]; p.on('pageerror',lambda e:p.errs.append(str(e)[:200]))
    await p.route('**/*',g2); await p.add_init_script(FAKE+"if(!localStorage.getItem('shomer_state_v1')) localStorage.setItem('shomer_state_v1',%s);"%json.dumps(json.dumps(state(lang,onboarded=False,user={"name":"","phone":""}))))
    await p.goto(U+'shomer.html',wait_until='domcontentloaded'); await p.wait_for_timeout(3500)
    t=await p.evaluate("""()=>{ var out=[]; var old=window.toast; window.toast=function(m){ out.push(String(m)); try{ old&&old.apply(this,arguments); }catch(e){} };
       var ph=document.getElementById('ob-phone'); if(!ph) return {err:'no field'}; ph.value='123'; try{ obStep0(); }catch(e){ out.push('ERR '+e.message); } return {msgs:out, screen:!!document.getElementById('ob-sms-panel')}; }""")
    ck(lang,'sign-up form: a too-short number is refused with a message and no code screen',t.get('msgs') and not t.get('screen') and not any(m.startswith('ERR') for m in t['msgs']) and (lang=='en' or 'Invalid' not in t['msgs'][0]),t)
    await c.close()
    # 4. iPhone on the landing page
    p=await fresh(b,lang,IPHONE); await p.goto(U+'index.html',wait_until='domcontentloaded'); await p.wait_for_timeout(2500)
    l=await p.evaluate("()=>Array.from(document.querySelectorAll('a.btn-orange')).map(function(a){return [a.getAttribute('href'),a.getAttribute('target')];})")
    ck(lang,'iPhone: every download button opens the app in the browser',l and all(h=='shomer.html' and not t for h,t in l),l)
    await p.screenshot(path=f'{OUT}/{lang}-4-iphone-landing.png'); await p.context.close()
async def main():
    serve(ROOT,PORT)
    async with async_playwright() as pw:
        b=await launch(pw)
        for lang in ('he','en','ar'): await run(b,lang)
        await b.close()
    try:   # pictures into the log too (390 px JPEG, base64), so they can be looked at without the artifact
        from PIL import Image; import glob, io, base64
        for fn in sorted(glob.glob(f'{OUT}/*.png')):
            im=Image.open(fn).convert('RGB'); im=im.resize((390,int(im.height*390/im.width))); b=io.BytesIO(); im.save(b,'JPEG',quality=72)
            print('PICTURE '+os.path.basename(fn)+' '+base64.b64encode(b.getvalue()).decode())
    except Exception as e: print('no pictures in the log:',e)
    line='launch-set: %d of %d checks pass'%(sum(R),len(R)); print(line); open(f'{OUT}/RESULTS.txt','a').write(line+'\n'); sys.exit(0 if all(R) else 1)
asyncio.run(main())
