"""Every screen of the app: opened, read (cut-off text, wrong language, names, contrast) and every button on it pressed with a real tap, on a fresh phone each time.
Usage: python3 tools/ft/crawl.py he|en|ar android|iphone   (c) 2026 3Shamrocks Studio (Dave Markovich)."""
import asyncio, sys, time, collections
from ft_lib import *
L,DEV=sys.argv[1],sys.argv[2]; ONLY=set(filter(None,(os.environ.get('FT_ONLY') or '').split(','))); PRESS=os.environ.get('FT_PRESS','1')=='1'
SIZE={'android':(360,740),'iphone':(390,844),'small':(320,568),'tablet':(820,1180)}[DEV]; UA=ANDROID if DEV in('android','small') else IPHONE
AUDIT=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'audit.js'),encoding='utf8').read(); AXE=open(SDK+'/axe.min.js',encoding='utf8').read()
now="Date.now()"
V={'name':'Ben','active':True,'lat':31.905,'lng':35.012}
S=collections.OrderedDict([
 ('map',''),('menu','toggleDD()'),('legend','toggleLegend()'),('legend-emergency-places','toggleLegend();essToggleMenu()'),('howto','openHowTo()'),('guide','openGuide()'),('guide-cpr',"openGuide();openGuideTopic('cpr')"),('emergency-numbers',"op('sh-em')"),('help',"op('sh-help');helpCountry()"),
 ('report',"navTo('rep')"),('report-event','openReport()'),('circles',"openCircles()"),('circles-manage','openCircles();openManage()'),('arrivals','openArrivals()'),('profile',"op('sh-prof')"),
 ('settings',"op('sh-set');document.querySelectorAll('#sh-set [aria-expanded=false]').forEach(function(e){try{e.click()}catch(_){}})"),('checkin',"op('sh-checkin');renderCiGuardians()"),('auto-sos',"op('sh-dms')"),('alarm-sound',"op('sh-alarm')"),('my-area','openUpdates()'),
 ('terms',"openLegal('tos')"),('privacy',"openLegal('privacy')"),('accessibility',"openLegal('a11y')"),('disclaimer',"openLegal('disclaimer')"),('country-list',"openCCPicker('ob-cc')"),('connection-status','explainStatus()'),('connection-panel','toggleDiagPanel(true)'),
 ('set-code','openSetPin()'),('stop-with-code',"SS.security.pin='1234';sosPhase='active';openSosPin(function(){},{})"),('practice','pwrStepOpen()'),('ways-to-call','waysOpen()'),('practice-help','trnHelpDue=function(){return true;}; trnHelpOpen()'),('practice-reminder','trnDue=function(){return true;}; drillShabbatNow=drillSuppressed=function(){return false;}; trnRemindOpen()'),('lock-screen-step','lockStepOpen()'),('lock-screen-settings','lscOpen()'),('full-screen-permission','fsiNeeded=function(){return true;}; fsiStepOpen()'),
 ('shake-test','shakeTestOpen()'),('age','ageAskOpen(true)'),('simple-mode','simpleSet(true)'),('simple-map','simpleSet(true);simpleMapOpen()'),('simple-places','simpleOpenPlaces()'),('ask-all-good',"gaOpen('mBen')"),('asked-all-good',"gaShow('%s',{id:'gaX',level:'check',name:'Ben',ts:%s})"%(uid('Ben'),now)),('alert-from-shomer',"gaShow('%s',{id:'gaY',level:'alert',name:'Ben',ts:%s})"%(uid('Ben'),now)),
 ('need-a-hand','assistAsk(true)'),('someone-needs-a-hand',"assistShow('%s',{id:'as1',level:'help',name:'Ben',ts:%s})"%(uid('Ben'),now)),('tell-the-shomers','openSignalSheet()'),('missing-person',"openPersonAlert('mBen')"),('edit-shomer',"openMemberEdit('mBen')"),('find-friend','findFriendOpen()'),('invite-who','inviteWhoAsk(function(){})'),('invite-name','invNameAsk(function(){})'),('invite-panel',"showInvitePanel('Ben','972500000001','tok','1234',true)"),('enter-invite-code','gdEnterCodeOpen()'),
 ('invite-waiting',"(function(){var p=Object.assign({},gdState().pairs[0],{id:'gWait',name:'Dan',awaitConfirm:true,initiator:false});gdState().pairs.push(p);jpWait(p);if(!document.querySelector('#jp-pop.wait'))throw new Error('no pop-up')})()"),('invite-added-me',"jpOkShow(Object.assign({},gdState().pairs[0],{initiator:false}))"),('invite-added-them',"jpOkShow(gdState().pairs[0])"),('invite-question',"gdConfirmAcceptance(gdPairByToken('tokcat'),{acceptedBy:'%s',acceptedName:'Cat',acceptedPhone:'972500000002',ts:Date.now()},'tokcat','%s',null)"%(uid('Cat'),uid('Cat'))),
 ('invite-received',"gdFillIdentity&&gdOpen('gd-accept')"),('location-consent',"gdOpen('gd-consent')"),('theft-evidence','openTheftEvidence()'),('theft-guard',"openSelfieGuard('')"),('fake-call',"SS.fakeCall={on:true,code:'cheese cake',caller:''};fakeCallStart({practice:true})"),('fake-call-answered',"SS.fakeCall={on:true,code:'cheese cake',caller:''};fakeCallStart({practice:true});document.querySelector('#fc-ov .ans').click()"),('navigate-with','navChoice(31.905,35.012)'),('add-defibrillator','aedPlaceMode()'),
 ('daily-question','drillOpenCard()'),('learn-card',"learnOpenCard('cpr')"),('whats-new',"fetch('version.json').then(function(r){return r.json()}).then(function(d){updShowBanner(d.v,true,d.notes)})"),('update-available',"updShowBanner('v999',false)"),('install-android',"isRunningNative=function(){return false;}; popupTurn=function(){return true;}; localStorage.removeItem('shomerGetAppDismissed'); showGetAppBanner(); var b=document.querySelector('.getapp-banner'); if(/Android/.test(navigator.userAgent)?!b:b) throw new Error(b?'an iPhone was offered the Android app':'the card did not open')"),('install-iphone','popupTurn=isIOSSafariTab=function(){return true;}; maybePromptInstall()'),('notifications-ask',"isIOSSafariTab=function(){return false};window.bgAlertsState=function(){return 'default'};maybePromptBackgroundAlerts();if(!document.getElementById('ba-act'))throw new Error('the card did not open')"),('past-event',"togglePastEvents()"),
 ('checkin-question',"SS.checkin={enabled:true,SHOMERs:['mBen'],freqMin:30,windowSec:120,due:0,awaiting:false};checkinPrompt()"),('checkin-missed',"SS.checkin={enabled:true,SHOMERs:[],freqMin:30,windowSec:120,due:0,awaiting:false};checkinMiss()"),('auto-sos-strip',"startDMS()"),
 ('sos-countdown',"sosNativeCdOK=function(){return false};beginSOS('manual')"),('sos-before-auto',"triggerSOS('shake')"),('sos-active',"sosNativeCdOK=function(){return false};sosPhase='countdown';curSosTrigger='manual';activateSOS()"),('sos-active-map',"sosNativeCdOK=function(){return false};sosPhase='countdown';curSosTrigger='manual';activateSOS();setTimeout(minimizeStrobe,600)"),('sos-how-did-it-end',"document.getElementById('sos-resolve').classList.add('on')"),
 ('sos-received',"showIncomingSOS('%s','Ben',%s,0)"%(uid('Ben'),json.dumps(V))),('sos-received-old',"showIncomingSOS('%s','Ben',%s,Date.now()-3000000)"%(uid('Ben'),json.dumps(V))),('sos-coming',"showIncomingSOS('%s','Ben',%s,0);document.querySelector('.in-sos .go').click()"%(uid('Ben'),json.dumps(V))),
 ('signup','@new'),('signup-signin','@new;obShowSignIn()'),('signup-location','@new;goStep(1)'),('signup-invite','@new;obInvPaint();goStep(2)'),('signup-code',"@new;user={name:'Ann',phone:'972500000011'};showSMSCodeScreen()"),
])
GUIDE=[]
def mk(i,new):
    n='q%03d'%i; s=st(L,**linked(n,['Ben'])); s['circleMembers'][0].update(name='Ben',phoneCanon='972500000001'); s['SHOMER']['pairs'].append({"id":"gCat","token":"tokcat","name":"Cat","rel":"","shareToThem":True,"seeThem":True,"addedTs":int(time.time()*1000),"initiator":True,"pending":True,"linked":False,"ph":"972500000002"})
    s['reports']=[{"id":"r1","type":"theft","desc":"","loc":"","lat":31.9,"lng":35.01,"photos":[],"ts":int(time.time()*1000)-3600000,"anon":True}]; s['sosHistory']=[{"id":"s1","ts":int(time.time()*1000)-86400000,"lat":31.9,"lng":35.01,"trigger":"manual","resolution":"test","broadcast":True}]
    if new: s=None
    return n,s
IDX=[0]
async def openp(b,name):
    IDX[0]+=1; js=S[name]; new=js.startswith('@new'); n,s=mk(IDX[0],new); js=js.replace('@new;','').replace('@new','')
    p=await phone(b,L,me=n,state=s,ua=UA,size=SIZE,plugin=(DEV in('android','small')),init=AUDIT,geo=('ok',31.90,35.01,0))
    await until(p,"typeof showIncomingSOS==='function'&&typeof simpleBoot==='function'",15)
    if new: await p.evaluate("setLang('%s')"%L)
    else: await until(p,"FB._authReady===true&&typeof MAP!=='undefined'&&MAP",12)
    await p.evaluate("popupSchedule=function(){}; tourMaybeStart=function(){}; nudgeMaybeShow=function(){}; tpMaybeShow=function(){}; popupTurn=function(){return true};"); await p.wait_for_timeout(500)
    await p.evaluate("document.querySelectorAll('#toasts .toast,#nudge-bar,.nudge-bar,#tp-bar,#ns-line').forEach(function(e){e.remove()})")
    p.base=await p.evaluate('__ft.layers()'); p.s0=await p.evaluate('__ft.snap()'); err=None
    if js:
        err=await p.evaluate("(function(){try{ %s; return null }catch(e){ return String(e) }})()"%js)
    await p.wait_for_timeout(1100); return p,err
ROOTJS="""(base)=>{ var top=Array.from(document.querySelectorAll('body *')).filter(function(e){ var s=getComputedStyle(e); return (s.position==='fixed'||s.position==='absolute'&&e.parentElement===document.body)&&__ft.vis(e)&&e.offsetWidth>60&&e.offsetHeight>30&&!e.closest('#map,#toasts'); }); var nw=top.filter(function(e){ return base.indexOf(__ft.id(e))<0&&!top.some(function(o){return o!==e&&o.contains(e)&&base.indexOf(__ft.id(o))<0;}); }); window.__roots=nw; return nw.map(__ft.id); }"""
async def screen(b,name,sem,res):
    async with sem:
        p=None
        try:
            p,err=await openp(b,name); roots=await p.evaluate(ROOTJS,p.base) if name not in('map',) and not S[name].startswith('@new') else []
            opened=bool(roots) or name in('map','past-event',*(('install-android',) if DEV=='iphone' else ()),'legend','legend-emergency-places','add-defibrillator','sos-how-did-it-end') or S[name].startswith('@new') or bool(await toasts(p))
            for _ in range(12):   # a slow phone: up to 3 more seconds for the screen itself, instead of taking any small change for it
                if opened or err: break
                opened=bool(await p.evaluate("!!document.querySelector('.sheet.open')")) or bool(roots:=await p.evaluate(ROOTJS,p.base))
                if not opened: await p.wait_for_timeout(250)
            if not opened: opened=(await p.evaluate('__ft.snap()'))!=p.s0; note('no new layer, something on the screen changed: '+name) if opened else None
            ck(f'open {name}',opened and not err and not p.errs,None if opened and not err and not p.errs else {'opened':roots,'error':err,'page errors':p.errs})
            iss=await p.evaluate("(l)=>{ var R=(window.__roots&&__roots.length)?__roots:[document.body]; return [].concat.apply([],R.map(function(r){return __ft.audit(r,l);})); }",L)
            for k in iss: res['issue'][(k[0],k[1],k[2])].add(name)
            try:
                await p.evaluate(AXE); ax=await p.evaluate("""async()=>{ var R=(window.__roots&&__roots.length)?__roots:[document.body]; var r=await axe.run({include:R},{runOnly:['color-contrast','button-name','link-name','label','select-name','aria-allowed-attr','aria-required-attr','aria-valid-attr-value','aria-roles','aria-required-children','aria-required-parent','aria-dialog-name','aria-toggle-field-name','aria-input-field-name','image-alt','nested-interactive','input-button-name'],resultTypes:['violations']}); return [].concat.apply([],r.violations.map(function(v){ return v.nodes.map(function(n){ var d=(n.any[0]&&n.any[0].data)||{}; return [v.id,String(n.target[0]).slice(0,90),v.id==='color-contrast'?(d.contrastRatio+' needs '+d.expectedContrastRatio+' '+d.fgColor+' on '+d.bgColor):'']; }); })); }""")
                for k in ax: res['axe'][tuple(k)].add(name)
            except Exception as e: note('axe did not run on '+name,str(e)[:160])
            await p.screenshot(path=f'{OUT}/{L}-{DEV}-{name}.png',timeout=30000)
            n=await p.evaluate("()=>{ var R=(window.__roots&&__roots.length)?__roots:[document.body]; window.__c=[].concat.apply([],R.map(function(r){return __ft.clicks(r);})); return __c.map(function(e){return [__ft.path(e),__ft.nm(e),e.tagName+(e.type?':'+e.type:'')];}); }"); res['count'][name]=n
        except Exception as e: ck(f'open {name}',False,str(e)[:300])
        finally:
            if p: await p.context.close()
SKIP=re.compile('lang-btn|set-lang|leaflet-control-zoom|leaflet-marker-pane|^\\.skip-link')
async def press(b,name,i,lab,sem,res):
    async with sem:
        p=None
        try:
            p,_=await openp(b,name)
            if name not in('map',) and not S[name].startswith('@new'): await p.evaluate(ROOTJS,p.base)
            pos=await p.evaluate("""([i,path,nm])=>{ var R=(window.__roots&&__roots.length)?__roots:[document.body]; var c=[].concat.apply([],R.map(function(r){return __ft.clicks(r);})); var e=c[i]; if(!e||__ft.path(e)!==path) e=c.filter(function(x){return __ft.path(x)===path&&__ft.nm(x)===nm;})[0]; if(!e) return null; window.__e=e; e.scrollIntoView({block:'center',behavior:'instant'}); return 1; }""",[i,lab[0],lab[1]])
            if not pos: res['gone'].append((name,lab)); return
            await p.wait_for_timeout(250)
            h=await p.evaluate("()=>{ var e=__e,r=e.getBoundingClientRect(),x=r.left+r.width/2,y=r.top+r.height/2,t=document.elementFromPoint(x,y); var ok=t&&(t===e||e.contains(t)||(e.labels&&Array.from(e.labels).some(function(l){return l.contains(t)}))); if(!ok&&r.height>4){ var pts=[[.2,.5],[.8,.5],[.5,.25],[.5,.75]]; for(var k=0;k<4&&!ok;k++){ x=r.left+r.width*pts[k][0]; y=r.top+r.height*pts[k][1]; t=document.elementFromPoint(x,y); ok=t&&(t===e||e.contains(t)); } } __act.length=0; __open.length=0; document.querySelectorAll('#toasts .toast').forEach(function(x){x.remove()}); window.__s=__ft.snap(); window.__n0=(window.__N&&__N.calls.length)||0; return [ok?1:0,x,y,t?__ft.path(t):'nothing',Math.round(r.top),Math.round(r.bottom)]; }")
            if not h[0]: res['covered'].append((name,lab,h[3],h[4:])); return
            e0=len(p.errs); c0=len(p.cons); await p.mouse.click(h[1],h[2]); await p.wait_for_timeout(900)
            try: a=await p.evaluate("()=>({same:window.__s===undefined?false:__ft.snap()===__s,act:__act.slice(0,6),open:__open.slice(0,3),toast:Array.from(document.querySelectorAll('#toasts .t-tx')).map(function(t){return t.textContent;}),ncalls:((window.__N&&__N.calls.length)||0)-(window.__n0||0),url:location.href})")
            except Exception: a={'same':False,'act':['page reloaded'],'open':[],'toast':[],'ncalls':0,'url':''}
            if len(p.errs)>e0: res['error'].append((name,lab,p.errs[e0:][:2]))
            bad=[c for c in p.cons[c0:] if not re.search('ERR_|Failed to load|net::|favicon',c)]
            if bad: res['console'].append((name,lab,bad[:2]))
            did=(not a['same']) or a['act'] or a['open'] or a['toast'] or p.dialogs or a['ncalls']
            if not did and not lab[2].startswith(('INPUT','TEXTAREA','SELECT')): res['nothing'].append((name,lab))
            for t in a['toast']: res['toast'][t].add(name)
            for x in a['act']+a['open']+p.dialogs: res['out'][re.sub(r'\d{6,}','#',x)[:150]].add(name)
            iss=await p.evaluate("(l)=>__ft.audit(document.body,l)",L) if not a['same'] else []
            for k in iss: res['issue'][(k[0],k[1],k[2])].add(name+' > '+lab[1][:24])
            res['pressed']+=1
        except Exception as e: res['broke'].append((name,lab,str(e)[:140]))
        finally:
            if p: await p.context.close()
async def m():
    start_server(); db('','DELETE'); D=collections.defaultdict; res={'issue':D(set),'axe':D(set),'count':{},'gone':[],'covered':[],'error':[],'console':[],'nothing':[],'toast':D(set),'out':D(set),'broke':[],'pressed':0}
    async with async_playwright() as pw:
        eng=pw.webkit if DEV=='iphone' else pw.chromium
        b=await eng.launch(args=[] if DEV=='iphone' else ['--no-sandbox','--disable-gpu','--autoplay-policy=no-user-gesture-required'])
        q,_=await openp(b,'map'); ids=await q.evaluate("EMERGENCY_GUIDE.map(function(g){return g.id;})"); await q.context.close(); note('first aid topics',ids)
        for g in ids:
            if g!='cpr': S['guide-'+g]="openGuide();openGuideTopic('%s')"%g
        names=[n for n in S if not ONLY or n in ONLY]; sem=asyncio.Semaphore(6); await asyncio.gather(*[screen(b,n,sem,res) for n in names]); t0=time.time()
        jobs=[]; done_=set()
        for n in names:
            for i,lab in enumerate(res['count'].get(n,[])):
                key=(lab[0],lab[1]) if not n.startswith('guide-') or n=='guide-cpr' else ('guide',re.sub('.*> ','',lab[0]))
                if SKIP.search(lab[0]) or key in done_: continue
                done_.add(key); jobs.append((n,i,lab))
        if PRESS: await asyncio.gather(*[press(b,n,i,lab,sem,res) for n,i,lab in jobs])
        await b.close()
    tot=sum(len(v) for v in res['count'].values()); print(f"INVENTORY {L} {DEV}: {len(res['count'])} screens, {tot} buttons, links and fields on them, {len(jobs)} different ones, {res['pressed']} pressed in {time.time()-t0:.0f}s")
    print('SCREENS '+json.dumps({k:len(v) for k,v in res['count'].items()}))
    def dump(k,rows):
        print(f'#### {k}: {len(rows)}'); [print('  '+json.dumps(r,ensure_ascii=False)[:400]) for r in rows]
    for k in ('error','console','covered','nothing','gone','broke'): dump(k,res[k])
    dump('issues',[[*k,sorted(v)[:4],len(v)] for k,v in sorted(res['issue'].items())]); dump('axe',[[*k,sorted(v)[:3],len(v)] for k,v in sorted(res['axe'].items())]); dump('toasts',[[k,sorted(v)[:2]] for k,v in sorted(res['toast'].items())]); dump('leaves the app',[[k,sorted(v)[:2]] for k,v in sorted(res['out'].items())])
    done(f'CRAWL {L} {DEV}')
asyncio.run(m())
