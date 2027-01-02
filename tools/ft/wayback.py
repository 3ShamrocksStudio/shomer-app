"""The way back from v491, tried out: a phone that runs v491 gets the way back (the v485 page under a higher number) through the app's own updater, in the middle of an
invite or of an SOS. Nothing may be lost: the invite can still be answered, the link is never half, a running SOS keeps running, reaches the other phone and can be stopped.
Usage: WB=<folder of the way back> python3 tools/ft/wayback.py he|en|ar [names]   (c) 2027 3Shamrocks Studio (Dave Markovich). All rights reserved."""
import os, sys
_h=os.path.dirname(os.path.abspath(__file__)); _s=open(_h+'/link.py',encoding='utf8').read(); exec(_s[:_s.index('async def t_not_confirmed(')])
import ft_lib, traceback
WB=os.environ['WB']; NEWSRC=ft_lib.SRC; _r=ft_lib.ROOT; ft_lib.ROOT=WB; OLDSRC=ft_lib.page_src(); ft_lib.ROOT=_r
vn=lambda b: re.search(rb"var APP_VER ?= ?['\"](v\d+)",b).group(1).decode(); VN,VO=vn(NEWSRC),vn(OLDSRC)
LIVE={'dir':_r}
class H2(ft_lib.H):
    def do_GET(s):
        f=s.path.split('?')[0]
        if f in('/version.json','/sw.js'): return s.out(open(LIVE['dir']+f,'rb').read(),'application/json' if f.endswith('n') else 'text/javascript')
        super().do_GET()
ft_lib.H=H2
def publish(new): ft_lib.SRC=NEWSRC if new else OLDSRC; LIVE['dir']=_r if new else WB
VER="(typeof APP_VER!=='undefined'?APP_VER:'')"
async def look(p): 
    """the app comes back to the front: its own look for an update"""
    await p.evaluate("sessionStorage.removeItem('shomerVerCheckedAt'); _checkForUpdate()")
async def goback(p,t=14):
    await look(p); ok=await until(p,VER+"==='"+VO+"'",t)
    if ok: await ready(p); await p.evaluate(CATCH); await p.wait_for_timeout(1200)
    return bool(ok)
SHOWN="document.getElementById('gd-accept').getAttribute('aria-hidden')==='false'&&document.getElementById('gd-accept-yes').offsetHeight>20"
LINKED="gdState().pairs.some(function(p){return p.linked&&!p.awaitConfirm&&!p.half})"
async def done_link(S,D,n,r):
    ok=await until(S,LINKED,20); ok2=await until(D,LINKED,10); await S.wait_for_timeout(1500); ck(n+': in the end both phones are linked, on the server too',ok and ok2 and srv('Dad','Son') and srv('Son','Dad'),[r,ok,ok2,db('pairs')]); await both(S,D,n,True); await close(D,S)
async def start(b):
    db('','DELETE'); publish(True); D=await new(b,'Dad','972500000111'); i=await invite(D); S=await new(b,'Son','972500000222'); return D,S,i
async def t_open_invite(b):
    D,S,i=await start(b); v=await openlink(S,i); publish(False); u=await goback(S); ck('the son has the invite open and did not answer: the way back loads',u or await S.evaluate(VER)==VN,await S.evaluate(VER)); a=await until(S,SHOWN,12); ck('open invite: it is on his screen (again)',a,await S.evaluate("[APP_VER,localStorage.getItem('shomer_later_invite'),localStorage.getItem('shomer_pending_invite')]"))
    if not a: await openlink(S,i)
    if await S.evaluate(VER)!=VO: note('open invite: the update waited',await S.evaluate(VER))
    r=await approve(S); r2=await confirm(D); await goback(S); await goback(D); await done_link(S,D,'open invite',[r,r2])
async def t_later(b):
    D,S,i=await start(b); await openlink(S,i); x=await tap(S,'#gd-accept-later'); await S.wait_for_timeout(700); k=await S.evaluate("localStorage.getItem('shomer_later_invite')"); publish(False); u=await goback(S); a=await until(S,SHOWN,12); ck('"decide later", then the way back: the invite is shown again',x=='ok' and u and a,[x,bool(k),u,a])
    if not a: await openlink(S,i)
    r=await approve(S); r2=await confirm(D); await done_link(S,D,'decide later',[r,r2])
HIDE="(h)=>{if(h) Object.defineProperty(document,'hidden',{configurable:true,get:function(){return true}}); else delete document.hidden; document.dispatchEvent(new Event('visibilitychange'))}"   # back to the browser's own value: it says hidden by itself when the page is left
KEYS="[localStorage.getItem('shomer_pending_invite'),localStorage.getItem('shomer_later_invite')]"
async def t_closed_open(b):
    """the invite is open, the phone puts the app away and closes it; the next start is the way back, without the updater"""
    D,S,i=await start(b); await openlink(S,i); await S.evaluate(HIDE,True); k=await S.evaluate(KEYS); publish(False); await S.reload(wait_until='domcontentloaded'); await ready(S); a=await until(S,SHOWN,12); ck('invite open, app closed by the phone, next start is the way back: the invite is shown',a and await S.evaluate(VER)==VO,[k,a]); r=await approve(S); r2=await confirm(D); await done_link(S,D,'closed with the invite open',[r,r2])
async def t_consent_open(b):
    """Join is tapped, the question about sharing the place is on the screen, and then the app is closed"""
    D,S,i=await start(b); await openlink(S,i); await S.evaluate("SS.consent={share:false,tos:true,ts:0,ver:''};saveStore();document.getElementById('gd-my-invname').value='Son'"); r=await join(S); q=await until(S,"document.getElementById('gd-consent').getAttribute('aria-hidden')==='false'",8); publish(False); await S.reload(wait_until='domcontentloaded'); await ready(S); a=await until(S,SHOWN,12); ck('closed on the question about sharing the place: the next start shows the invite, on the way back too',q and a and await S.evaluate(VER)==VO,[r,q,a]); await S.evaluate("SS.consent={share:true,tos:true,ts:1,ver:LEGAL_VER};saveStore()"); r=await approve(S); r2=await confirm(D); await done_link(S,D,'closed on that question',[r,r2])
async def t_later_cold(b):
    """left for later, the app closed, and opened three days later on the way back"""
    D,S,i=await start(b); await openlink(S,i); await tap(S,'#gd-accept-later'); await S.wait_for_timeout(500); await S.evaluate("(function(){var p=JSON.parse(localStorage.getItem('shomer_later_invite'));p.ts-=3*864e5;localStorage.setItem('shomer_later_invite',JSON.stringify(p))})()"); publish(False); await S.reload(wait_until='domcontentloaded'); await ready(S); a=await until(S,SHOWN,12); ck('"decide later", three days, next start is the way back: the invite is shown',a and await S.evaluate(VER)==VO,a); r=await approve(S); r2=await confirm(D); await done_link(S,D,'later, three days',[r,r2])
async def t_stay(b):
    """v491 itself: away and back changes nothing, closed with the invite open = shown again, answered = not shown again, three times later = no more"""
    D,S,i=await start(b); await openlink(S,i); await S.evaluate(HIDE,True); k=await S.evaluate(KEYS); await S.evaluate(HIDE,False); k2=await S.evaluate(KEYS); ck('away for a moment and back: the invite is still open and nothing counts as joining',bool(k[0]) and k2==[None,None] and await S.evaluate(SHOWN),[k,k2])
    await S.reload(wait_until='domcontentloaded'); await ready(S); a=await until(S,SHOWN,12); ck('app closed with the invite open, same version: it is shown again',a); ck('and nothing counts as joining after the start',await S.evaluate(KEYS)==[None,None],await S.evaluate(KEYS))
    n=[]
    for _ in range(5):
        x=await tap(S,'#gd-accept-later') if await S.evaluate(SHOWN) else '-'; await S.wait_for_timeout(500); await S.reload(wait_until='domcontentloaded'); await ready(S); n.append(bool(await until(S,SHOWN,8)))
    ck('left for later again and again: shown three more times, then no more',n==[True,True,True,False,False],n)
    await openlink(S,i); r=await approve(S); r2=await confirm(D); await until(S,LINKED,20); await S.wait_for_timeout(1500); await S.reload(wait_until='domcontentloaded'); await ready(S); await S.wait_for_timeout(5000); ck('answered: the next start does not show the invite again',not await S.evaluate(SHOWN) and await S.evaluate(KEYS)==[None,None],await S.evaluate(KEYS)); await done_link(S,D,'after all that',[r,r2])
async def t_halfway(b):
    D,S,i=await start(b); await openlink(S,i); S.hang=r'/invites/'; await S.evaluate("document.getElementById('gd-my-invname').value='Son'"); r=await join(S); await S.wait_for_timeout(1500); publish(False); S.once('framenavigated',lambda fr: setattr(S,'hang',None)); u=await goback(S,20); S.hang=None; f=await S.evaluate("gdState().pairs.map(function(p){return [!!p.linked,!!p.sending,!!p.awaitConfirm]})")
    a=await until(D,"!!document.getElementById('invconf-yes')",40); ck('tapped Join, no answer yet, then the way back: it is sent by itself and dad is asked',u and a,[r,u,a,f]); ck('and it never says connected before his yes',not await S.evaluate(LINKED),f)
    if not a: await openlink(S,i); await approve(S)
    r2=await confirm(D); await done_link(S,D,'joining halfway',[r,r2])
async def t_halfway_twice(b):
    """the network fails on the way back too, at its first try: what the live version does then. It must be whole again at the latest when the app is opened the next time"""
    D,S,i=await start(b); await openlink(S,i); S.hang=r'/invites/'; await S.evaluate("document.getElementById('gd-my-invname').value='Son'"); r=await join(S); await S.wait_for_timeout(1500); publish(False); u=await goback(S,20); await S.wait_for_timeout(3000); S.hang=None; a=await until(D,"!!document.getElementById('invconf-yes')",30); note('no network on the way back either: dad was asked without opening the app again',bool(a)); ck('and it never says connected before his yes',not await S.evaluate(LINKED))
    if not a: await S.reload(wait_until='domcontentloaded'); await ready(S); a=await until(D,"!!document.getElementById('invconf-yes')",40)
    ck('no network on the way back either: dad is asked at the latest when the app is opened again',u and a,[r,u,a]); r2=await confirm(D); await done_link(S,D,'no network twice',[r,r2])
async def t_waiting(b):
    D,S,i=await start(b); await openlink(S,i); r=await approve(S); await S.wait_for_timeout(1500); publish(False); u=await goback(S); w=await S.evaluate("gdState().pairs.map(function(p){return [!!p.linked,!!p.awaitConfirm]})"); ck('joined and waiting for the yes, then the way back: still waiting, not connected',u and len(w)==1 and w[0][1],[u,w]); q=await until(D,"!!document.getElementById('invconf-yes')",15); u2=await goback(D); q2=await until(D,"!!document.getElementById('invconf-yes')",30); ck('dad had the question open: he is asked again after the way back',q and u2 and q2,[q,u2,q2]); r2=await confirm(D); await done_link(S,D,'waiting for the yes',[r,r2])
async def t_yes_unsent(b):
    D,S,i=await start(b); await openlink(S,i); await approve(S); await until(D,"!!document.getElementById('invconf-yes')",15); D.block=r':9000/'; await D.wait_for_timeout(400); r=await answer(D,'yes'); await D.wait_for_timeout(1500); publish(False); u=await goback(D,20); D.block=None; await D.wait_for_timeout(500); u2=await goback(S); a=await until(S,LINKED,45); ck('dad said yes, it never reached the server, then the way back: his yes is not lost',r=='ok' and u and u2 and a,[r,u,u2,a,await D.evaluate("!!document.getElementById('invconf-yes')")])
    if not a: await confirm(D)
    await done_link(S,D,'yes not sent yet',r)
async def t_added_unseen(b):
    D,S,i=await start(b); await openlink(S,i); r=await approve(S); r2=await confirm(D); await until(S,LINKED,15); await S.wait_for_timeout(1500); publish(False); u=[await goback(S),await goback(D)]; ck('just connected, "added" still on both screens: the way back loads on both',all(u),u); await done_link(S,D,'just connected',[r,r2])
async def t_mixed(b):
    D,S,i=await start(b); publish(False); u=await goback(D); i=await invite(D); publish(True); await openlink(S,i); r=await approve(S); r2=await confirm(D); ck('dad already on the way back, the son still on '+VN,u and await S.evaluate(VER)==VN and await D.evaluate(VER)==VO,[u]); await done_link(S,D,'dad on the way back, son not',[r,r2])
    D,S,i=await start(b); publish(False); u=await goback(S); await openlink(S,i); r=await approve(S); r2=await confirm(D); ck('the son already on the way back, dad still on '+VN,u and await D.evaluate(VER)==VN and await S.evaluate(VER)==VO,[u]); await done_link(S,D,'son on the way back, dad not',[r,r2])
async def pair(b):
    db('','DELETE'); publish(True); out=[]
    for me,o in(('Dad','Son'),('Son','Dad')): s=st(L,**linked(me,[o])); s['user'].update(name=me,phone='97250000011'+('1' if me=='Dad' else '2'),inviteName=me); s['security']={'phoneVerified':True}; s['sos']={'countdown':5}; p=await phone(b,L,me=me,state=s,init=OK,geo=('ok',31.905,35.012,0)); await ready(p); await p.evaluate(CATCH+";sosNativeCdOK=function(){return false}"); out.append(p)
    return out
SID="(SS.sosLive||{}).id||''"
async def stopit(p):
    """the Stop that is on the screen: in an SOS that came back after a restart it stands in a bar of its own"""
    await until(p,"!!(document.getElementById('sosr-cancel')||{}).offsetHeight||!!(document.querySelector('.strobe-stop')||{}).offsetHeight",10); return await tap(p,await p.evaluate("(document.getElementById('sosr-cancel')||{}).offsetHeight?'#sosr-cancel':'.strobe-stop'"))
async def t_sos_running(b):
    D,S=await pair(b); r=await tap(S,'#sos-btn'); on=await until(S,"sosPhase==='active'",20); g=await until(D,card('Son'),15); id0=await S.evaluate(SID); publish(False); await look(S); await look(D); await S.wait_for_timeout(9000); v=await S.evaluate(VER); ck('an SOS is running: the way back waits, the SOS goes on',r=='ok' and on and g and v==VN and await S.evaluate("sosPhase==='active'"),[r,on,g,v])
    dv=await D.evaluate(VER); g2=await until(D,card('Son'),25); ck('the phone that gets it: the SOS is on its screen all the same',g2,[dv,g2])
    await S.reload(wait_until='domcontentloaded'); back=await until(S,VER+"==='"+VO+"'&&sosPhase==='active'",30); id1=await S.evaluate(SID); ck('the phone closes the app in the middle and it opens as the way back: the same SOS runs on',back and id0 and id0==id1,[back,id0,id1]); rec=db('sos/'+uid('Son')) or {}; ck('and it was never ended on the server',rec.get('id')==id0 and not rec.get('resolved'),rec)
    if await D.evaluate(VER)!=VO: await D.reload(wait_until='domcontentloaded'); await ready(D)
    g3=await until(D,card('Son'),25); ck('the other phone, on the way back too: the SOS is still on its screen',g3,await D.evaluate(VER)); t=await stopit(S); off=await until(S,"sosPhase==='idle'",10); gone=await until(D,"!("+card('Son')+")",25); rec=db('sos/'+uid('Son')) or {}; ck('Stop works there, and the other phone is told',t=='ok' and off and gone and (rec.get('resolved') or not rec),[t,off,gone,rec]); await close(D,S)
async def t_sos_countdown(b):
    D,S=await pair(b); publish(False); r=await tap(S,'#sos-btn'); await until(S,"sosPhase==='countdown'",4); await look(S); on=await until(S,"sosPhase==='active'",15); g=await until(D,card('Son'),15); ck('the way back comes out during the 5 seconds before an SOS: the SOS goes out',r=='ok' and on and g,[r,on,g,await S.evaluate(VER)]); t=await stopit(S); off=await until(S,"sosPhase==='idle'",10); u=await goback(S,20); ck('after Stop the way back loads, and no SOS comes back',t=='ok' and off and u and await S.evaluate("sosPhase==='idle'"),[t,off,u]); await S.wait_for_timeout(4000); ck('still quiet 4 seconds later',await S.evaluate("sosPhase==='idle'")); await close(D,S)
async def t_sos_unsent(b):
    D,S=await pair(b); S.block=r':9000/'; r=await tap(S,'#sos-btn'); on=await until(S,"sosPhase==='active'",20); await S.wait_for_timeout(2500); g0=await D.evaluate(card('Son')); publish(False); await S.reload(wait_until='domcontentloaded'); await S.wait_for_timeout(3000); S.block=None; back=await until(S,VER+"==='"+VO+"'&&sosPhase==='active'",45); g=await until(D,card('Son'),40); ck('an SOS without internet, the app closes and opens as the way back, the internet returns: the SOS reaches the other phone',r=='ok' and on and not g0 and back and g,[r,on,g0,back,g]); await S.wait_for_timeout(1500); t=await stopit(S); off=await until(S,"sosPhase==='idle'",10); gone=await until(D,"!("+card('Son')+")",30); ck('and Stop ends it on both',t=='ok' and off and gone,[t,off,gone]); await close(D,S)
async def t_stop_unsent(b):
    D,S=await pair(b); r=await tap(S,'#sos-btn'); on=await until(S,"sosPhase==='active'",20); g=await until(D,card('Son'),15); S.block=r':9000/'; await S.wait_for_timeout(300); t=await stopit(S); await until(S,"sosPhase==='idle'",10); await S.wait_for_timeout(1500); publish(False); await S.reload(wait_until='domcontentloaded'); await S.wait_for_timeout(3000); S.block=None; gone=await until(D,"!("+card('Son')+")",60); rec=db('sos/'+uid('Son')) or {}; ck('Stop without internet, then the way back: the Stop still reaches the other phone, and no SOS starts again',on and g and t=='ok' and gone and await S.evaluate("sosPhase==='idle'"),[on,g,t,gone,rec]); await close(D,S)
async def t_offline_shell(b):
    """with the app's own offline store on, as on a real phone"""
    db('','DELETE'); publish(True); D=await new(b,'Dad','972500000111',sw='allow'); await until(D,"navigator.serviceWorker&&navigator.serviceWorker.controller",20); await D.reload(wait_until='domcontentloaded'); await ready(D); v=await D.evaluate(VER); publish(False); u=await goback(D,25); await D.wait_for_timeout(5000); c=await D.evaluate("caches.keys()"); ck('offline store on: the way back loads and takes the store over',v==VN and u and not any(VN in x for x in c),[v,u,c]); await D.reload(wait_until='domcontentloaded'); await D.wait_for_timeout(3000); ck('the next opening is the way back too',await D.evaluate(VER)==VO); await close(D)
async def w():
    start_server(); assert int(VO[1:])>int(VN[1:]),[VN,VO]; print('NOTE from',VN,'to',VO,flush=True)
    async with async_playwright() as pw:
        b=await pw.chromium.launch(args=['--no-sandbox','--disable-gpu','--autoplay-policy=no-user-gesture-required'])
        for n,f in [(n,f) for n,f in list(globals().items()) if n.startswith('t_') and (not ONLY or n[2:] in ONLY)]:
            print('---',n,flush=True)
            try: await asyncio.wait_for(f(b),400)
            except Exception as e: ck(n+' ran to the end',False,traceback.format_exc()[-500:])
            for c in b.contexts: await c.close()
        await b.close()
asyncio.run(w()); done('WAY BACK '+L)
