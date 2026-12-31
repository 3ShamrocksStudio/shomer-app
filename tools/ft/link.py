"""Is "connected" true on both phones? Every way a link can be one-sided, and whether an SOS gets through in each.
Dad = the one who invites, Son = the one who opens the invite. Real taps, database emulator, live rules.
Usage: python3 tools/ft/link.py he|en|ar   (c) 2026 3Shamrocks Studio (Dave Markovich)."""
import asyncio, sys, time, traceback
from ft_lib import *
L=sys.argv[1]; ONLY=sys.argv[2:]
T=lambda he,en,ar:{'he':he,'en':en,'ar':ar}[L]
CONN=re.compile(T(r'אתם מחוברים|כבר מחובר|כבר שומרים',r'You are connected|are connected$|Already connected|already guard',r'متصلان|متصل بالفعل'),re.M)
WAITC=T('ממתין לאישור של','Waiting for','بانتظار تأكيد'); GONE=T('אין חיבור','Not connected','لا يوجد ربط'); HALF=T('לא מחוברים','Not connected','غير متصلين'); NET=T('אין חיבור כרגע','No connection right now','لا يوجد اتصال')
SENTROW=T('עוד אף אחד לא הצטרף','Nobody has joined yet','لم ينضم أحد بعد'); ASKROW=T('צריך את האישור שלך','waiting for your yes','بانتظار تأكيدك'); NONE=T('לא נשלחה התרעה לאף שומר','No SHOMER was alerted','لم يُنبَّه أي حارس')
card=lambda who:"!!document.getElementById('in-sos-%s')"%uid(who)
OK="Object.defineProperty(window,'confirm',{value:function(){return true}});"
def state(me,ph,**k):
    s=st(L,SHOMER={"myName":me,"myCode":"","pairs":[]},circles=[{"id":"c1","name":"Family","type":"family"}],circleMembers=[],user={"name":me,"phone":ph,"ageBand":"18_39"},sosSalt="salt"+me,partnerSalts={},sos={'countdown':5}); s['user']['inviteName']=me; s['security']={'phoneVerified':True}; s.update(k); return s
async def new(b,me,ph,key=None,url=None,**k):
    p=await phone(b,L,me=key or me,state=state(me,ph),url=url,init=OK,geo=('ok',31.905,35.012,0),**k); await ready(p); await p.evaluate(CATCH); return p
async def invite(D,named=None):
    """Dad's own invite button, up to the WhatsApp message; gives back the link that went out"""
    if named: await D.evaluate("invNameSave('Dad');shareInvite({name:%s,phone:'972500000222'})"%json.dumps(named))
    else:
        await D.evaluate("invNameSave('Dad');shareInvite({name:'',phone:'',batch:true,prep:true}).then(function(r){r.commit();window.__link=r.txt;renderCircles();})")
    t=await until(D,"window.__link||(__open.filter(function(u){return u.indexOf('wa.me')>0}).slice(-1)[0])",12); await D.evaluate("window.__link=null;__open.length=0"); t=urllib.parse.unquote(t or ''); m=re.search(r'[?&#]g=([^&#\s]+)[^\s]*',t); q=m.group(0)
    g=re.search(r'[?&#]g=([^&#\s]+)',q).group(1); c=re.search(r'[?&#]c=(\d{4})',q); gb=re.search(r'[?&#]gb=([a-z0-9.]+)',q); return {'tok':g,'c':c and c.group(1) or '','gb':gb and gb.group(1) or ''}
async def openlink(S,i):
    """what a tap on the link in WhatsApp does: the app opens with that invite"""
    await S.evaluate("(i)=>{ document.querySelectorAll('.sheet.open').forEach(function(e){cl(e.id)}); gdClose('gd-accept'); localStorage.setItem('shomer_pending_invite',JSON.stringify({tok:i.tok,nm:'Dad',code:i.c,gb:i.gb,ts:Date.now()})); gdCheckInviteParam(); }",i); await until(S,"document.getElementById('gd-accept').getAttribute('aria-hidden')==='false'&&gdInviteMsg._kind!=='loading'",10); await S.wait_for_timeout(700); return await scr(S)
async def scr(S): return await S.evaluate("(function(){ var a=document.getElementById('gd-accept'), on=a.getAttribute('aria-hidden')==='false'; return {on:on,kind:gdInviteMsg._kind||'',title:on?document.getElementById('gd-ident-n').textContent:'',ph:on?document.getElementById('gd-ident-p').textContent:'',text:on?document.getElementById('gd-ident-hint').textContent:'',approve:on&&document.getElementById('gd-accept-yes').offsetHeight>0,toasts:(window.__toasts||[]).map(function(t){return t[0]}).slice(-3)}; })()")
def said(v): return '\n'.join([v['title'],v['text']]+v['toasts'])
async def approve(S):
    await S.evaluate("(function(){var i=document.getElementById('gd-my-invname'); if(!i.value) i.value='Son';})()"); r=await tap(S,'#gd-accept-yes'); await until(S,"gdState().pairs.some(function(p){return p.linked&&p.partnerUid})",10); await S.wait_for_timeout(900); return r
async def confirm(D):
    if not await until(D,"!!document.getElementById('invconf-yes')",15): return 'ok' if await D.evaluate("gdState().pairs.some(function(p){return p.linked})") else 'never asked'   # a personal invite with the right code links by itself
    await D.wait_for_timeout(400); r=await tap(D,'#invconf-yes'); await until(D,"gdState().pairs.some(function(p){return p.linked})",8); await D.wait_for_timeout(1500); return r
async def rows(p,wait=False): 
    await p.evaluate("document.getElementById('gd-accept').getAttribute('aria-hidden')==='false'&&gdClose('gd-accept'); openCircles()"); await p.wait_for_timeout(1600); return await p.evaluate("Array.from(document.querySelectorAll('#circ-members .cm-row')).filter(function(r){return NW||!r.classList.contains('inv-wait')}).map(function(r){return r.innerText.replace(/\\s+/g,' ').trim();})".replace('NW','true' if wait else 'false'))
def srv(a,b): return bool(db('pairs/%s/%s'%(uid(a),uid(b))))
async def sos(A,B,who):
    """A sends a real SOS (emulator). Did B's phone show it, what did A's screen say"""
    await A.evaluate("gdClose('gd-accept');document.querySelectorAll('.sheet.open').forEach(function(e){cl(e.id)});sosNativeCdOK=function(){return false};window._sosLastFire=0;triggerSOS('manual')"); await until(A,"sosPhase==='active'",12); got=bool(await until(B,card(who),14)); await A.wait_for_timeout(1500); tx=await A.evaluate("(document.querySelector('#sos-strobe .strobe-panel')||{innerText:''}).innerText.replace(/\\s+/g,' ')"); await tap(A,'.strobe-stop'); await until(A,"sosPhase==='idle'",8); await A.wait_for_timeout(2500); return got,tx
async def both(S,D,n,want):
    g1,t1=await sos(S,D,S.me); g2,t2=await sos(D,S,D.me)
    print('REACH',n,'| the son\'s SOS reached dad:',g1,'| dad\'s SOS reached the son:',g2,'| son\'s screen:',t1[:110],'| dad\'s screen:',t2[:110],flush=True)
    if want: ck(f'{n}: an SOS gets through both ways',g1 and g2,[g1,g2,t1,t2])
    else: ck(f'{n}: an SOS does not get through, and both screens say so',not g1 and not g2 and NONE in t1 and NONE in t2,[g1,g2,t1,t2])
async def again(p): await p.reload(wait_until='domcontentloaded'); await ready(p); await p.evaluate(CATCH); await p.wait_for_timeout(3000)
async def shot(p,n): await p.screenshot(path=f'{OUT}/{L}-link-{n}.png')
async def close(*ps):
    for p in ps: ck('no page errors',not p.errs,p.errs[:3]); await p.context.close()
async def couple(b,ok=True,named=None):
    db('','DELETE'); D=await new(b,'Dad','972500000111'); i=await invite(D,named); S=await new(b,'Son','972500000222'); v=await openlink(S,i); r=await approve(S)
    if ok: r2=await confirm(D); await until(S,"gdState().pairs.some(function(p){return p.linked&&!p.awaitConfirm})",15); await S.wait_for_timeout(2500); ck('a normal invite links both phones',r=='ok' and r2=='ok' and srv('Dad','Son') and srv('Son','Dad'),[v,r,r2,db('pairs')])
    return D,S,i
async def t_not_confirmed(b):
    db('','DELETE'); D=await new(b,'Dad','972500000111'); i=await invite(D); q=await rows(D,True); await shot(D,'dad-invite-sent'); ck('dad sees that his invite went out and nobody joined yet',any(SENTROW in x for x in q),q); S=await new(b,'Son','972500000222'); v=await openlink(S,i); ck('the son sees who invites him',v['approve'] and v['title']=='Dad',v); await approve(S)
    q=await rows(S); await shot(S,'son-waiting-list'); ck('son approved, dad not yet: his list says waiting, and that an SOS does not get through',any(WAITC in x and 'SOS' in x for x in q),q)
    v=await openlink(S,i); await shot(S,'son-waiting'); ck('he opens the same link again: never "connected"',not CONN.search(said(v)),v); await S.evaluate('__open.length=0'); r=await tap(S,'#gd-nudge'); u=urllib.parse.unquote(await S.evaluate("__open.slice(-1)[0]||''")); ck('one tap opens a WhatsApp reminder to dad that says what to tap',r=='ok' and '972500000111' in u and T('כן, חבר/י','Yes, connect','نعم، اربط') in u,[r,u]); ck('it says who has to confirm, and what to tap',v['on'] and WAITC in v['title'] and 'Dad' in v['title'] and T('כן, חבר/י','Yes, connect','نعم، اربط') in v['text'],v)
    q=await rows(D,True); await shot(D,'dad-asked'); a=await D.evaluate("(document.getElementById('invconf-bar')||{innerText:''}).innerText"); ck('dad is asked, in his language, and his list says someone waits for his yes',T('אישר את ההזמנה','accepted your invite','وافق شخص') in a and any(ASKROW in x and 'Son' in x for x in q),[a,q]); await both(S,D,'approved, not confirmed',False)
    j=await invite(D); v=await openlink(S,j); ck('a second invite from dad: never "connected"',not CONN.search(said(v)),v)
    await D.reload(wait_until='domcontentloaded'); await ready(D); await D.evaluate(CATCH); v=await openlink(S,i); r=await confirm(D); ok=await until(S,"gdInviteMsg._kind==='already'",15); v=await scr(S); await shot(S,'son-connected'); ck('dad says yes: the open screen turns to connected by itself, with his name and number',r=='ok' and ok and CONN.search(v['title']) and 'Dad' in v['title'] and '111' in v['ph'],[r,v]); await both(S,D,'confirmed',True); await close(D,S)
async def t_removed(b):
    D,S,i=await couple(b); q=await rows(D); await D.evaluate("removeMember(SS.circleMembers[0].id)"); await D.wait_for_timeout(1500); ck('dad removes the son: gone from his list and from the server',not await D.evaluate("SS.circleMembers.length") and not srv('Dad','Son'),q)
    await S.reload(wait_until='domcontentloaded'); await ready(S); await S.evaluate(CATCH); await S.wait_for_timeout(3500); q=await rows(S); await shot(S,'son-one-sided-list'); ck('the son opens the app: his list says not connected, an SOS does not get through',any(HALF in x and 'SOS' in x for x in q),q); await S.wait_for_timeout(2500); ck('nobody was added back silently',not srv('Dad','Son') and not await D.evaluate("SS.circleMembers.length"))
    await both(S,D,'dad removed the son',False); v=await openlink(S,i); await shot(S,'son-old-link'); ck('he opens the old link: never "connected"',not CONN.search(said(v)),v)
    j=await invite(D); v=await openlink(S,j); await shot(S,'son-new-invite'); ck('a new invite from dad: he can approve it (the reported screen)',v['approve'] and v['title']=='Dad' and not CONN.search(said(v)),v)
    if not v['approve']: await close(D,S); return
    await approve(S); r=await confirm(D); await until(S,"gdState().pairs.some(function(p){return p.linked&&!p.awaitConfirm})",15); await S.wait_for_timeout(2500); q=[await rows(S),await rows(D)]; ck('linked again, one row on each phone',r=='ok' and srv('Dad','Son') and srv('Son','Dad') and len(q[0])==1 and len(q[1])==1 and HALF not in q[0][0],[r,q]); await both(S,D,'linked again by a new invite',True); await close(D,S)
async def t_son_repairs(b):
    D,S,i=await couple(b,named='Son'); await D.evaluate("removeMember(SS.circleMembers[0].id)"); await D.wait_for_timeout(1000); q=await rows(S); await until(S,"SS.circleMembers.some(function(m){return m.half})",8); await S.wait_for_timeout(600); await S.evaluate("document.querySelectorAll('#circ-members .cm-row').forEach(function(r){if(!r.closest('.cm-card.open'))r.click()})"); await S.wait_for_timeout(500); await shot(S,'son-repair'); await S.evaluate("invNameSave('Son')"); r=await tap(S,'[data-a=reinvite]')
    t=await until(S,"__open.filter(function(u){return u.indexOf('wa.me')>0}).slice(-1)[0]",10); t=urllib.parse.unquote(t or ''); m=re.search(r'[?&#]g=([^&#\s]+)',t); c=re.search(r'[?&#]c=(\d{4})',t); q=await rows(S); ck('one tap on "New invite" in the row opens a new invite to dad, nothing linked before he approves',r=='ok' and m and '972500000111' in t and len(q)==1 and not srv('Dad','Son') and not srv('Son','Dad'),[r,t[:200],q])
    if not m: await close(D,S); return
    v=await openlink(D,{'tok':m.group(1),'c':c and c.group(1) or '','gb':''}); await D.evaluate("document.getElementById('gd-my-invname').value='Dad'"); await tap(D,'#gd-accept-yes'); r=await confirm(S); await until(D,"gdState().pairs.some(function(p){return p.linked&&!p.awaitConfirm})",15); await D.wait_for_timeout(2500); q=[await rows(S),await rows(D)]; ck('dad approves, the son confirms: linked, one row on each phone',v['approve'] and r=='ok' and srv('Dad','Son') and srv('Son','Dad') and len(q[0])==1 and len(q[1])==1,[v,r,q,db('pairs')]); await both(S,D,'repaired from the son\'s phone',True); await close(D,S)
async def t_reinstalled(b):
    D,S,i=await couple(b); await D.context.close(); D=await new(b,'Dad','972500000111',key='Dad2'); q=await rows(D); ck('dad on a new phone: his list is empty',not q,q); await until(D,"!!SS.oldAcct",12); q=await rows(D,True); await shot(D,'dad-new-phone'); ck('dad on a new phone: the app says that his SHOMERs have to be invited again',any(T('כבר היה רשום','already on','مسجّلًا') in x for x in q),q); await both(S,D,'dad reinstalled',None) if False else None
    g,t=await sos(S,D,'Son'); print('REACH dad reinstalled | the son\'s SOS reached the new phone:',g,'| son\'s screen:',t[:120],flush=True); ck('the son\'s SOS does not reach the new phone (known: needs a new invite)',not g,[g,t])
    j=await invite(D); v=await openlink(S,j); ck('a new invite from the new phone: he can approve it',v['approve'],v); await approve(S); r=await confirm(D); await until(S,"gdState().pairs.some(function(p){return p.linked&&!p.awaitConfirm})",15); await S.wait_for_timeout(2500); q=await rows(D); ck('linked with the new phone',r=='ok' and srv('Dad2','Son') and len(q)==1,[r,q]); await both(S,D,'new phone, new invite',True)
    db('pairs/%s/%s'%(uid('Dad'),uid('Son')),'DELETE'); await S.reload(wait_until='domcontentloaded'); await ready(S); await S.evaluate(CATCH); await S.wait_for_timeout(5000); q=await rows(S); ck('the old phone is gone for good: still one row, still connected',len(q)==1 and HALF not in q[0] and await S.evaluate('sosReachCount()')==1,[q,await S.evaluate('gdState().pairs.map(function(p){return [p.partnerUid,p.linked,p.half,p.ph]})')]); await both(S,D,'old phone gone, new phone linked',True); await close(D,S)
async def t_closed(b):
    """dad's app is closed when the son approves: the question waits for him, comes back until he answers, and is in his list too"""
    db('','DELETE'); D=await new(b,'Dad','972500000111'); i=await invite(D); await D.goto('about:blank'); S=await new(b,'Son','972500000222'); await openlink(S,i); await approve(S); q=await rows(S); ck('dad\'s app is closed: the son\'s list says waiting for dad',any(WAITC in x for x in q),q)
    async def reopen(): await D.goto(U+'shomer.html',wait_until='domcontentloaded'); await ready(D); await D.evaluate(CATCH)
    await reopen(); a=await until(D,"(document.getElementById('invconf-bar')||{}).innerText",15); ck('dad opens the app later: he is asked at once, with the name and number',a and 'Son' in a and '222' in a,a); await D.goto('about:blank'); await reopen(); a=await until(D,"!!document.getElementById('invconf-bar')",15); ck('closed without an answer: he is asked again the next time',a)
    await D.evaluate("document.getElementById('invconf-bar').remove()"); q=await rows(D,True); r=await tap(D,'.inv-wait .inv-wait-b'); a=await until(D,"!!document.getElementById('invconf-yes')",10); await shot(D,'dad-list-asks'); ck('his list shows who waits, and its button asks again',any(ASKROW in x and 'Son' in x for x in q) and r=='ok' and a,[q,r,a]); ck('nothing is linked before his yes',not srv('Dad','Son'))
    r=await confirm(D); ok=await until(S,"gdState().pairs.some(function(p){return p.linked&&!p.awaitConfirm})",15); await S.wait_for_timeout(2500); q=[await rows(S),await rows(D)]; await shot(S,'son-list-connected'); await shot(D,'dad-list-connected'); LINKED=T('מחוברים','Connected','متصلان'); ck('after his yes both lists say connected, in the same word',r=='ok' and ok and all(len(x)==1 and LINKED in x[0] and HALF not in x[0] for x in q),[r,q]); await both(S,D,'confirmed later',True); await close(D,S)
async def t_quiet(b):
    """a phone with no sign of life for a week (replaced, or the app removed) is not shown as a plain connected"""
    D,S,i=await couple(b); k='invites/salt_%s_%s'%(uid('Dad')[:16],uid('Son')[:16]); r=db(k); ck('dad\'s app left a sign',bool(r and r.get('ts')),r); old=int(time.time()*1000)-9*864*10**5; db(k+'/ts','PUT',old)
    await S.evaluate("(t)=>{PAIR_REL=0;gdState().pairs.forEach(function(p){p.ts=p.acceptedTs=p.addedTs=p.signTs=t});SS.circleMembers.forEach(function(m){m.ts=0;m.live=false});saveStore()}",old); await S.wait_for_timeout(600)
    if await S.evaluate("SS.circleMembers.some(function(m){return m.live})"): note('dad is open right now'); await D.goto('about:blank'); await S.evaluate("(t)=>{SS.circleMembers.forEach(function(m){m.ts=0;m.live=false});gdState().pairs.forEach(function(p){p.ts=t})}",old)
    q=await rows(S); await shot(S,'son-quiet'); ck('9 days without a sign: the list says it, with a new invite one tap away',any('9' in x and 'SOS' in x for x in q) and await S.evaluate("!!document.querySelector('.cm-card.open [data-a=reinvite]')"),q)
    await D.goto(U+'shomer.html',wait_until='domcontentloaded'); await ready(D); await D.evaluate("SS.pairBeat=0;pairBeat()"); await D.wait_for_timeout(1500); n=db(k); ck('dad opens the app: a new sign is left',n and n['ts']>old+8*864*10**5,n); await S.evaluate("(t)=>pairSign(t[0],t[1])",[uid('Dad'),n['ts']]); q=await rows(S); ck('and the list is back to connected',len(q)==1 and '9' not in q[0].replace('972500000111',''),q); await close(D,S)
async def t_mixed(b):
    """one phone still on the version before"""
    if not OLD: note('no older version here'); return
    O=U+'shomer-old.html'
    db('','DELETE'); D=await new(b,'Dad','972500000111',url=O); i=await invite(D); S=await new(b,'Son','972500000222'); await openlink(S,i); await approve(S); v=await openlink(S,i); ck('older version on dad\'s phone: the son is told to wait, not connected',WAITC in v['title'],v); r=await confirm(D); ok=await until(S,"gdState().pairs.some(function(p){return p.linked&&!p.awaitConfirm})",15); await S.wait_for_timeout(2500); ck('older version on dad\'s phone: his yes links both',r=='ok' and ok and srv('Dad','Son') and srv('Son','Dad'),[r,ok]); await both(S,D,'dad on the older version',True)
    await D.evaluate("removeMember(SS.circleMembers[0].id)"); await D.wait_for_timeout(1500); await S.evaluate("pairAudit._t=0;pairAudit()"); await until(S,"SS.circleMembers.some(function(m){return m.half})",15); q=await rows(S); ck('older version on dad\'s phone: he removes the son, and the son\'s list says not connected',any(HALF in x for x in q),q); await close(D,S)
    db('','DELETE'); D=await new(b,'Dad','972500000111'); i=await invite(D); S=await new(b,'Son','972500000222',url=O); await openlink(S,i); await approve(S); r=await confirm(D); ok=await until(S,"gdState().pairs.some(function(p){return p.linked&&!p.awaitConfirm})",15); await S.wait_for_timeout(2500); ck('older version on the son\'s phone: dad\'s yes links both',r=='ok' and ok and srv('Dad','Son') and srv('Son','Dad'),[r,ok]); await both(S,D,'the son on the older version',True)
    await D.evaluate("removeMember(SS.circleMembers[0].id)"); await D.wait_for_timeout(1500); v=await openlink(S,i); note('older version on the son\'s phone, dad removed him: it still says',said(v)); await S.goto(U+'shomer.html',wait_until='domcontentloaded'); await ready(S); await S.evaluate(CATCH); await S.wait_for_timeout(3500); q=await rows(S); ck('the son\'s phone gets the new version: the old one-sided link is found by itself and shown as not connected',any(HALF in x for x in q) and await S.evaluate('sosReachCount()')==0,q); await close(D,S)
async def t_son_gone(b):
    D,S,i=await couple(b); await S.evaluate("removeMember(SS.circleMembers[0].id)"); await S.wait_for_timeout(1200); await D.reload(wait_until='domcontentloaded'); await ready(D); await D.evaluate(CATCH); await D.wait_for_timeout(3500); q=await rows(D); ck('the son removed dad: dad\'s list says not connected',any(HALF in x for x in q),q); await both(S,D,'the son removed dad',False); ck('nobody was added back silently',not srv('Son','Dad')); await close(D,S)
async def t_healthy(b):
    D,S,i=await couple(b); v=await openlink(S,i); ck('really linked, same link again: says connected, and with whom',CONN.search(v['title'] or '') and 'Dad' in v['title'],v); j=await invite(D); v=await openlink(S,j); ck('really linked, another invite: says connected, and with whom',CONN.search(v['title'] or '') and 'Dad' in v['title'] and not v['approve'],v)
    await S.context.set_offline(True); await S.evaluate('__toasts.length=0'); v=await openlink(S,i); await shot(S,'son-offline'); ck('no internet: says no connection, never "connected"',NET in v['title'] and not CONN.search(said(v)),v); await S.context.set_offline(False); await S.wait_for_timeout(9000); v=await scr(S); ck('internet back: the screen answers by itself',CONN.search(v['title'] or ''),v); await D.evaluate('__toasts.length=0'); v=await openlink(D,j); ck('dad opens his own link: his own invite',not CONN.search(said(v)),v)
    q=[await rows(S),await rows(D)]; ck('both lists show a normal row, nothing about a broken link',len(q[0])==1 and HALF not in q[0][0] and not any(HALF in x for x in q[1]),q); await both(S,D,'really linked',True); await close(D,S)
async def t_not_them(b):
    db('','DELETE'); D=await new(b,'Dad','972500000111'); i=await invite(D); S=await new(b,'Son','972500000222'); await openlink(S,i); await approve(S); await until(D,"!!document.getElementById('invconf-no')",15); r=await tap(D,'#invconf-no'); await S.wait_for_timeout(9000); q=[await rows(D),await rows(S)]; ck('dad says "not them": nothing waits for his yes any more, and the other phone holds no link',r=='ok' and not any(ASKROW in x for x in await rows(D,True)) and not q[1] and not srv('Son','Dad') and not srv('Dad','Son'),[r,q]); await close(D,S)
async def t_removed_offline(b):
    D,S,i=await couple(b); await D.context.set_offline(True); await D.wait_for_timeout(500); await D.evaluate("removeMember(SS.circleMembers[0].id)"); await D.wait_for_timeout(600); t=await toasts(D); await D.reload(wait_until='domcontentloaded') if False else None; await D.context.set_offline(False); await D.wait_for_timeout(1500); await D.reload(wait_until='domcontentloaded'); await ready(D); await D.wait_for_timeout(5000); q=await rows(D); ck('dad removes the son with no internet: he stays removed, and the server follows once it is back',not q and not srv('Dad','Son'),[t,q,db('pairs')]); await close(D,S)
async def t_cancel_after_accept(b):
    db('','DELETE'); D=await new(b,'Dad','972500000111'); i=await invite(D); S=await new(b,'Son','972500000222'); await openlink(S,i); await approve(S); await until(D,"!!document.getElementById('invconf-bar')",15); await D.evaluate("var g=gdState(); g.pairs.filter(function(p){return p.pending}).forEach(function(p){inviteKill(p.token)}); g.pairs=[]; saveStore(); document.getElementById('invconf-bar').remove()"); await S.wait_for_timeout(9000); q=await rows(S); ck('dad cancels after the son approved: the son is told, and does not wait for ever',not q and not srv('Son','Dad'),[q,await scr(S)]); await close(D,S)
async def t_fast_clock(b):
    db('','DELETE'); D=await new(b,'Dad','972500000111'); i=await invite(D); S=await phone(b,L,me='Son',state=state('Son','972500000222'),init=OK+"(function(){var n=Date.now;Date.now=function(){return n.call(Date)+300000};})();",geo=('ok',31.905,35.012,0)); await ready(S); await S.evaluate(CATCH); await openlink(S,i); await approve(S); await confirm(D); await until(S,"gdState().pairs.some(function(p){return p.linked&&!p.awaitConfirm})",15); await S.wait_for_timeout(2500)
    g,t=await sos(S,D,'Son'); await S.wait_for_timeout(1500); q=await rows(S); ck('a phone whose clock is 5 minutes ahead: the SOS arrives, the locked-phone alarm too, and the link is not called broken',g and not any(HALF in x for x in q) and NONE not in t and db('ping/%s/%s'%(uid('Dad'),uid('Son'))),[g,t,q,db('ping')]); await close(D,S)
async def t_cancelled(b):
    db('','DELETE'); D=await new(b,'Dad','972500000111'); i=await invite(D); await rows(D); r=await tap(D,'.inv-wait-b'); await D.wait_for_timeout(1500); q=await D.evaluate("document.querySelectorAll('#circ-members .cm-row').length"); S=await new(b,'Son','972500000222'); v=await openlink(S,i); ck('dad cancels his invite: the row goes, and the link says not found',r=='ok' and not q and not v['approve'] and not CONN.search(said(v)),[r,q,v]); await close(D,S)
async def m():
    import urllib.parse
    start_server()
    async with async_playwright() as pw:
        b=await pw.chromium.launch(args=['--no-sandbox','--disable-gpu','--autoplay-policy=no-user-gesture-required'])
        for n,f in list(globals().items()):
            if not n.startswith('t_') or (ONLY and n[2:] not in ONLY): continue
            print('---',n,flush=True)
            try: await asyncio.wait_for(f(b),420)
            except Exception as e: ck(n+' ran to the end',False,traceback.format_exc()[-500:])
            for c in b.contexts: await c.close()
        await b.close()
import urllib.parse
if __name__=='__main__': asyncio.run(m()); done('LINK '+L)
