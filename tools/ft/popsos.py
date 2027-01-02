"""An invite pop-up never covers, delays or outlives an SOS. Every pop-up (waiting, added, "is waiting for your yes", "you were invited") on every kind of
phone, in the normal and in the simple mode: a real tap on SOS starts it at once, the pop-up is gone, Cancel and Stop are free, and nothing is lost.
Usage: python3 tools/ft/popsos.py he|en|ar   (c) 2027 3Shamrocks Studio (Dave Markovich). All rights reserved."""
import asyncio, sys
from ft_lib import *
L=sys.argv[1]; ONLY=set(filter(None,(os.environ.get('FT_ONLY') or '').split(',')))
SIZES=[('phone',390,844),('android',360,740),('small',320,568),('low',360,600),('lying down',740,360),('tablet',820,1180)]
OFF="window.sosNativeCdOK=sosNativeCdOK=function(){return false}; popupSchedule=function(){}; tourMaybeStart=function(){}; nudgeMaybeShow=function(){}; tpMaybeShow=function(){}; window._sosLastFire=0;"
PAIR="(gdState().pairs.filter(function(x){return x.partnerUid==='%s'})[0])"
INV="{acceptedBy:'%s',acceptedName:'Cat',acceptedPhone:'972500000002',ts:Date.now()}"
POPS={
 'waiting':("(function(){var p=Object.assign({},%s); p.id='gWait'; p.name='Cat'; p.awaitConfirm=true; p.initiator=false; gdState().pairs.push(p); jpWait(p);})()",'#jp-pop.wait'),
 'added':("jpAdded(%s)",'#jp-pop.ok'),
 'question':("(function(){var p=gdPairByToken('tokcat'); gdConfirmAcceptance(p,%s,'tokcat','%s',null);})()",'#invconf-bar'),
 'invited':("localStorage.setItem('shomer_pending_invite',JSON.stringify({tok:'tokinv',nm:'Dan',code:'1234',gb:'',ts:Date.now()})); gdCheckInviteParam()",'#gd-accept.on'),
}
N=[0]
async def app(b,size,simple=False,**k):
    N[0]+=1; me='p%03d'%N[0]; s=st(L,**linked(me,['Ben'])); s['circleMembers'][0].update(name='Ben',phoneCanon='972500000001'); s['user'].update(name='Ann',phone='972500000009',inviteName='Ann'); s['security']={'phoneVerified':True}
    s['SHOMER']['pairs'].append({"id":"gCat","token":"tokcat","name":"","rel":"","shareToThem":True,"seeThem":True,"addedTs":int(time.time()*1000),"initiator":True,"pending":True,"linked":False}); s.update(k)
    if simple: s['simple']={'on':True,'set':True,'asked':True}
    db('invites/tokcat','PUT',{'from':uid(me),'fromName':'Ann','ts':int(time.time()*1000),'acceptedBy':uid('Cat'),'acceptedName':'Cat','acceptedPhone':'972500000002'})
    p=await phone(b,L,me=me,state=s,size=size,geo=('ok',31.9,35.01,0)); await ready(p); await p.evaluate(OFF); p.me=me
    await p.evaluate("document.querySelectorAll('#jp-pop,#invconf-bar,#loc-bar,#toasts .toast,#ns-line').forEach(function(e){e.remove()}); gdClose('gd-accept'); if(fbWatchApproval._busy) fbWatchApproval._busy={}; fbWatchApproval._keep=fbWatchApproval._fns; fbWatchApproval._fns={}"); return p
async def show(p,kind):
    js,sel=POPS[kind]; u=uid('Ben'); n=js.count('%s'); js=js%((PAIR%u,) if kind in('waiting','added') else (INV%uid('Cat'),uid('Cat')) if kind=='question' else ()) if n else js
    if kind=='question': await p.evaluate("fbWatchApproval._fns=fbWatchApproval._keep||{}")
    if kind=='invited': db('invites/tokinv','PUT',{'fromUid':uid('Dan'),'ts':int(time.time()*1000),'name':await p.evaluate("packInvite('Dan','972500000004','1234')")})
    await p.evaluate(js); ok=await until(p,"(function(){var e=document.querySelector('%s'); return !!e&&e.getBoundingClientRect().height>40})()"%sel,12)
    if kind=='invited': ok=ok and await until(p,"!gdInviteMsg._kind&&document.getElementById('gd-accept-yes').offsetHeight>40",10)
    await p.wait_for_timeout(700); return bool(ok),sel
def gone(sel): return "!document.querySelector('%s')"%sel
async def sos_of(p): return '#smp-sos' if await p.evaluate("simpleOn()") else '#sos-btn'
WHERE="""(s)=>{ var e=document.querySelector(s), r=e.getBoundingClientRect(), x=r.left+r.width/2, y=r.top+r.height/2, n=0, c=0, by=''; [[0,0],[-.3,0],[.3,0],[0,-.3],[0,.3]].forEach(function(d){ var t=document.elementFromPoint(x+d[0]*r.width,y+d[1]*r.height); n++; if(t&&(t===e||e.contains(t))) c++; else by=t?(t.id||t.className||t.tagName)+'':'outside'; }); return {free:c+'/'+n,by:by,top:Math.round(r.top),h:Math.round(r.height),H:innerHeight,card:(function(){var k=document.querySelector('#jp-pop .jp-card,#invconf-bar .jp-card,#gd-accept.on .jp-card'); if(!k) return null; var q=k.getBoundingClientRect(); return [Math.round(q.top),Math.round(q.bottom)];})()}; }"""
async def t_reach(b):
    """a real tap on SOS with the pop-up open. Cancel is tapped after 0.4 s, as fast as a hand: 60 ms after the start the screen scrolls Cancel into view (also without a pop-up), and a tap in that very moment can land beside it"""
    async def one(nm,w,h,simple,kind):
        p=await app(b,(w,h),simple); tag='%s%s, %s'%(nm,' simple mode' if simple else '',kind)
        try:
            btn=await sos_of(p); base=await p.evaluate(WHERE,btn); ok,sel=await show(p,kind); w_=await p.evaluate(WHERE,btn); await p.screenshot(path=f"{OUT}/{L}-pop-{tag.replace(', ','-').replace(' ','_')}.png")
            inside=await p.evaluate("(function(){var c=document.querySelector('%s .jp-sos'); return !!(c&&c.offsetHeight>=44)})()"%sel); t0=time.time(); r=await tap(p,sel+' .jp-sos' if inside else btn) if ok else 'no pop-up'
            s=await until(p,"sosPhase==='countdown'",3); dt=round(time.time()-t0,2); g=await until(p,gone(sel),2); await p.wait_for_timeout(400); c=await tap(p,'#sos-cd-cancel'); off=await until(p,"sosPhase==='idle'",4)
            if base['free']!='5/5' and not inside: note(tag+': SOS is not wholly free even without a pop-up',base)
            ck(tag+': one real tap on SOS starts it, the pop-up is gone, Cancel works',ok and r=='ok' and s and g and c=='ok' and off,[ok,r,s,g,c,off,dt,w_,'own SOS button' if inside else ''])
            ck(tag+': the whole SOS button is free, or the card has one of its own',inside or w_['free']==base['free'],[w_,base])
        except Exception as e: ck(tag+': ran',False,str(e)[:300])
        ck(tag+': no page errors',not p.errs,p.errs[:2]); await p.context.close()
    jobs=[(n,w,h,s,k) for n,w,h in SIZES for s in (False,True) for k in POPS]; sem=asyncio.Semaphore(4)
    async def go(j):
        async with sem: await one(*j)
    await asyncio.gather(*[go(j) for j in jobs])
async def t_auto(b):
    """an SOS that starts by itself (shake, timer) over an open pop-up; and the pop-up that comes back afterwards"""
    for simple in (False,True):
        for kind in POPS:
            p=await app(b,(360,740),simple); ok,sel=await show(p,kind); tag=('simple mode, ' if simple else '')+kind
            await p.evaluate("triggerSOS('shake')"); await p.wait_for_timeout(120); g=await p.evaluate(gone(sel)); r=await tap(p,'#sos-pre-cancel'); off=await until(p,"sosPhase==='idle'",4); ck(tag+': a shake SOS clears it at once, its Cancel is free',ok and g and r=='ok' and off,[ok,g,r,off])
            if kind!='waiting': back=await until(p,"!!document.querySelector('%s')"%sel,40); ck(tag+': not lost, it comes back after the SOS',back,await p.evaluate("[localStorage.getItem('shomer_later_invite'),JSON.stringify(SS.jpNew||[]),sosPhase,document.activeElement&&document.activeElement.tagName]"))
            await p.context.close()
async def t_running(b):
    """nothing opens over a running SOS, and nothing over one that just arrived"""
    p=await app(b,(360,740)); await p.evaluate("triggerSOS('manual')"); on=await until(p,"sosPhase==='active'",15); await p.evaluate("jpAdded(%s); jpWait(Object.assign({},%s,{awaitConfirm:true}))"%(PAIR%uid('Ben'),PAIR%uid('Ben'))); await p.evaluate("fbWatchApproval._fns=fbWatchApproval._keep||{}; fbWatchApproval._recheck('tokcat')"); seen_=0
    for _ in range(40):
        seen_+=await p.evaluate("document.querySelectorAll('#jp-pop,#invconf-bar,#gd-accept.on').length"); await p.wait_for_timeout(150)
    r=await tap(p,'.strobe-stop'); off=await until(p,"sosPhase==='idle'",10); ck('a running SOS: no pop-up opens over it, Stop is free',on and not seen_ and r=='ok' and off,[on,seen_,r,off]); await p.context.close()
    for kind in POPS:
        p=await app(b,(360,740)); ok,sel=await show(p,kind); await p.evaluate("showIncomingSOS('%s','Ben',{name:'Ben',active:true,lat:31.905,lng:35.012},0)"%uid('Ben')); t0=time.time(); g=await until(p,gone(sel),3); dt=round(time.time()-t0,2); r=await tap(p,'.in-sos .go'); ck(kind+': somebody\'s SOS arrives: the pop-up is gone and "I am coming" is free',ok and g and dt<1 and r=='ok',[ok,g,dt,r]); await p.context.close()
async def t_broken(b):
    """the pop-up part of the page is missing or broken: SOS doesn't need it"""
    p=await app(b,(360,740)); await p.evaluate("jpSos=window.jpSos=function(){ throw new Error('broken') }; jpClose=window.jpClose=undefined"); r=await tap(p,'#sos-btn'); s=await until(p,"sosPhase==='countdown'",3); a=await until(p,"sosPhase==='active'",15); ck('the pop-up part is broken: SOS starts and goes out all the same',r=='ok' and s and a,[r,s,a]); await p.context.close()
async def t_timer(b):
    """a safety timer that runs is not an SOS: an invite can be read and answered, and after joining the person is told"""
    p=await app(b,(360,740)); await p.evaluate("startDMS()"); ok,sel=await show(p,'invited'); await p.wait_for_timeout(3000); ck('a safety timer runs: the invite stays open',ok and await p.evaluate("!!document.querySelector('%s')"%sel),ok); await p.evaluate("gdAcceptInvite._tok=null; gdClose('gd-accept')")
    ok,sel=await show(p,'waiting'); ck('and "waiting for the yes" is shown',ok); await p.context.close()
async def t_screens(b):
    """"added" waits while somebody reads first aid, calls for help, writes a report, or is in the call that gets them out of a situation"""
    for nm,js,close in (('first aid',"openGuide();openGuideTopic('cpr')","document.querySelectorAll('.sheet.open').forEach(function(e){cl(e.id)})"),('emergency numbers',"op('sh-em')","cl('sh-em')"),('a report',"navTo('rep')","document.querySelectorAll('.sheet.open').forEach(function(e){cl(e.id)}); var r=document.getElementById('rep-sheet'); r&&r.remove()"),
      ('the call that gets you out',"SS.fakeCall={on:true,code:'cheese cake',caller:''};fakeCallStart({practice:true})","window._fcAbort&&_fcAbort(); var o=document.getElementById('fc-ov'); o&&o.remove()"),('the auto SOS screen',"op('sh-dms')","cl('sh-dms')")):
        p=await app(b,(360,740)); await p.evaluate(js); await p.wait_for_timeout(600); await p.evaluate("jpAdded(%s)"%(PAIR%uid('Ben'))); await p.wait_for_timeout(4000); over=await p.evaluate("!!document.getElementById('jp-pop')"); await p.screenshot(path=f"{OUT}/{L}-over-{nm.replace(' ','_')}.png"); await p.evaluate("(function(){%s})()"%close); back=await until(p,"!!document.querySelector('#jp-pop.ok')",12); ck('"added" doesn\'t open over '+nm+', and comes when it is closed',not over and back,[over,bool(back)]); await p.context.close()
    p=await app(b,(360,740)); await p.evaluate("openGuide();openGuideTopic('cpr')"); js,sel=POPS['question']; await p.evaluate("fbWatchApproval._fns=fbWatchApproval._keep||{}"); await p.evaluate(js%(INV%uid('Cat'),uid('Cat'))); await p.wait_for_timeout(2500); over=await p.evaluate("!!document.querySelector('%s')"%sel); await p.evaluate("document.querySelectorAll('.sheet.open').forEach(function(e){cl(e.id)})"); back=await until(p,"!!document.querySelector('%s')"%sel,20); ck('"is waiting for your yes" doesn\'t open over first aid either, and comes afterwards',not over and back,[over,bool(back)]); await p.context.close()
    p=await app(b,(360,740)); await p.evaluate("openCircles()"); await p.wait_for_timeout(600); await p.evaluate("jpAdded(%s)"%(PAIR%uid('Ben'))); ck('over My SHOMERs it does open: that is where a yes is given',await until(p,"!!document.querySelector('#jp-pop.ok')",6)); await p.context.close()
LONG={'he':'אלכסנדרה מרקוביץ-כהן','en':'Alexandra Markovich-Cohen','ar':'عبدالرحمن محمد العبدالله'}[L][:24]
ASK={   # name, phone, code right, the inviter's own side
 'question':('Cat','972500000002',True,''),'a number I already have':('Cat','972500000001',True,''),'a long name':(LONG,'972500000002',True,"p.name='Alexandra';"),
 'a long name, no code, a number I already have':(LONG,'972500000001',False,''),'opened from another number':('Cat','972500000002',True,"p.toPh='zzz';"),'invited':None,'invited by a long name':None}
VIS="(s)=>{var e=document.querySelector(s); if(!e) return false; var r=e.getBoundingClientRect(),n=0; [[.5,.5],[.1,.5],[.9,.5],[.5,.15],[.5,.85]].forEach(function(d){var t=document.elementFromPoint(r.left+r.width*d[0],r.top+r.height*d[1]); if(t&&(t===e||e.contains(t))) n++}); return n===5}"
async def ask(p,k):
    if k.startswith('invited'):
        db('invites/tokinv','PUT',{'fromUid':uid('Dan'),'ts':int(time.time()*1000),'name':await p.evaluate("(n)=>packInvite(n,'972500000004','1234')",LONG if 'long' in k else 'Dan')}); await p.evaluate(POPS['invited'][0]); ok=await until(p,"!gdInviteMsg._kind&&document.getElementById('gd-accept-yes').offsetHeight>40",10); sel,yes='#gd-accept','#gd-accept-yes'
    else:
        a,ph,code,js=ASK[k]; await p.evaluate("fbWatchApproval._fns=fbWatchApproval._keep||{}"); await p.evaluate("([a,ph,u,code,ben])=>{var p=gdPairByToken('tokcat'); gdState().pairs.forEach(function(x){if(x.partnerUid===ben)x.ph='972500000001'}); %s gdConfirmAcceptance(p,{acceptedBy:u,acceptedName:a,acceptedPhone:ph,acceptedPh:%s,ts:Date.now()},'tokcat',u,code)}"%(js,"'yyy'" if js.startswith('p.toPh') else 'undefined'),[a,ph,uid('Cat'),code,uid('Ben')]); ok=await until(p,"!!document.getElementById('invconf-yes')",8); sel,yes='#invconf-bar','#invconf-yes'
    await p.wait_for_timeout(900); return bool(ok),sel,yes
async def t_buttons(b):
    """Yes and Join are in view on every ordinary phone, also with a warning or a long name. Where a card can't fit (very small phone), a clear "there is more" leads to them"""
    BIG=[('phone',390,844),('android',360,740)]; SMALL=[('low android',360,640),('small iPhone',375,667),('very small',320,568)]
    async def one(nm,w,h,simple,k,big):
        p=await app(b,(w,h),simple); tag='%s%s, %s'%(nm,' simple mode' if simple else '',k); ok,sel,yes=await ask(p,k); v=await p.evaluate(VIS,yes); st_=await p.evaluate("(s)=>{var j=document.querySelector(s),c=j&&j.querySelector('.jp-card'); return j?[j.className,c.clientHeight,c.scrollHeight,innerHeight]:null}",sel)
        await p.screenshot(path=f"{OUT}/{L}-ask-{tag.replace(', ','-').replace(' ','_')}.png")
        if big: ck(tag+': the button is in view without scrolling',ok and v,[ok,v,st_])
        else:
            n=0; sign=v or await p.evaluate(VIS,sel+' .jp-more')
            while not v and n<6 and await p.evaluate(VIS,sel+' .jp-more'): await tap(p,sel+' .jp-more'); await p.wait_for_timeout(700); n+=1; v=await p.evaluate(VIS,yes)
            ck(tag+': the button is in view, or "there is more" is, and leads to it',ok and sign and v,[ok,sign,v,n,st_])
            if n: note(tag+': needs a scroll',[n,st_])
        await p.context.close()
    jobs=[(n,w,h,s,k,S is BIG) for S in (BIG,SMALL) for n,w,h in S for s in (False,True) for k in ASK]; sem=asyncio.Semaphore(4)
    async def go(j):
        async with sem: await one(*j)
    await asyncio.gather(*[go(j) for j in jobs])
async def go():
    start_server()
    async with async_playwright() as pw:
        b=await pw.chromium.launch(args=['--no-sandbox','--disable-gpu','--autoplay-policy=no-user-gesture-required'])
        for n,f in [(n,f) for n,f in list(globals().items()) if n.startswith('t_') and (not ONLY or n[2:] in ONLY)]:
            try: await f(b)
            except Exception as e: ck(n+' ran to its end',False,str(e)[:400])
        await b.close()
asyncio.run(go()); done('POP-UPS AND SOS')
