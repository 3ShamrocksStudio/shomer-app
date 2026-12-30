"""v480: the small reminder to add SHOMERs. When it shows, when it stops, and that nothing about an SOS waits for it. HE/EN/AR, 390 x 844.
Real page code against the database emulator on this machine (see e2e_inviteloop.py for the wall). The clock is moved by changing the dates kept on the phone.
Usage: python3 tools/e2e_grow.py OUTDIR SDKDIR   (c) 2026 3Shamrocks Studio (Dave Markovich). All rights reserved."""
from e2e_inviteloop import *
D=864e5; HR=36e5
TX={'he':['עזרו לקהילה שלכם להתחזק. הזמינו עוד שומרים.','עזרו לנו לגדול. כל מי שמצטרף מחזק את הקהילה שלנו.','ביחד אנחנו חזקים יותר. הזמינו אנשים שאתם סומכים עליהם להיות השומרים שלכם.'],
 'en':['Help your community grow stronger. Invite more SHOMERs.','Help us grow. Everyone who joins makes our community stronger.','Together we are stronger. Invite people you trust to be your SHOMERs.'],
 'ar':['ساعدوا مجتمعكم على أن يصبح أقوى. ادعوا المزيد من الحرّاس.','ساعدونا على أن نكبر. كل من ينضم يقوّي مجتمعنا.','معًا نحن أقوى. ادعوا أشخاصًا تثقون بهم ليكونوا حرّاسكم.']}
def mem(n,**k): return [dict({'id':'m%d'%i,'name':'Dana','partnerUid':'g%d'%i,'phoneCanon':'97250111223%d'%i},**k) for i in range(n)]
def st(lang,g=None,members=2,**k):
    now=time.time()*1000; s={'onboarded':True,'lang':lang,'user':{'name':'Tester','phone':'972500000041','inviteName':'Tester','ageBand':'18_39'},'ageAsked':True,'security':{'phoneVerified':True},'consent':{'share':True,'tos':True,'ts':1,'ver':'2026-07-10-draft'},'_lastVerSeen':'v480',
     'volPractice':{'passes':3,'v':453,'lock':1,'ls':1,'fsi':1},'circleMembers':members if isinstance(members,list) else mem(members),'loop':{'ts':now-20*D,'day':'2026-12-10','q':[],'done':{'new':1,'src':1,'had24':1},'step':1},'grow':dict({'first':now-20*D},**(g or {}))}
    s.update(k); return s
async def opn(b,lang,s,shabbat=False):
    p=await phone(b,lang,U+'shomer.html',init="try{ if(!localStorage.getItem('shomer_state_v1')){ localStorage.setItem('shomer_state_v1',%s); localStorage.setItem('shomerTourDone','1'); } }catch(e){}"%json.dumps(json.dumps(s)))
    await until(p,"typeof growMaybeShow==='function'&&typeof drillShabbatNow==='function'"); await p.evaluate("drillShabbatNow=function(){return %s}"%('true' if shabbat else 'false')); return p
CARD="!!document.getElementById('grow-bar')"; G="JSON.parse(localStorage.getItem('shomer_state_v1')).grow"
async def shows(p,t=30): return bool(await until(p,CARD,t))
async def never(p,t=16): return not await until(p,CARD,t)
sem=asyncio.Semaphore(5)
async def one(f,*a):
    async with sem:
        try: await f(*a)
        except Exception as e: ck('%s %s ran'%(f.__name__,a[1:2]),False,str(e)[:300])
async def look(b,lang):
    for i in range(3):
        p=await opn(b,lang,st(lang,{'i':i})); ok=await shows(p); d=await p.evaluate("(function(){var e=document.getElementById('grow-bar'); if(!e) return null; var r=e.getBoundingClientRect(), hit=[].slice.call(document.querySelectorAll('[id*=sos-btn],.sos-btn,#nav-sos,.nb-sos')).filter(function(x){var q=x.getBoundingClientRect(); return q.width&&q.bottom>r.top&&q.top<r.bottom&&q.right>r.left&&q.left<r.right;}).length; return {t:document.getElementById('grow-tx').textContent,fit:document.documentElement.scrollWidth<=innerWidth&&r.left>=0&&r.right<=innerWidth,sos:hit,h:[document.getElementById('grow-go').offsetHeight,document.getElementById('grow-later').offsetHeight],n:document.querySelectorAll('.nudge-bar').length,line:!!document.getElementById('ns-line'),b:r.bottom};})()")
        ck(f'{lang} message {i+1}: shows, the right words, alone on the screen',ok and d and d['t']==TX[lang][i] and d['n']==1 and not d['line'],d); ck(f'{lang} message {i+1}: fits, big enough to tap, the SOS button stays free',d and d['fit'] and min(d['h'])>=44 and d['sos']==0 and d['b']<690,d)
        await p.wait_for_timeout(400); await p.screenshot(path=f'{OUT}/grow-{lang}-{i+1}.png'); await p.context.close()
async def later(b):
    p=await opn(b,'en',st('en')); 
    for k in (1,2,3):
        ok=await shows(p); t=ok and await p.evaluate("document.getElementById('grow-tx').textContent"); ck(f'"Later" {k}: the next message comes, one after another',t==TX['en'][k-1],t)
        await p.click('#grow-later'); g=await p.evaluate(G); ck(f'"Later" {k}: it closes and is remembered',g.get('later')==k and not await p.evaluate(CARD),g)
        if k==1:
            await p.evaluate("sessionStorage.removeItem('shomer_pop_shown')"); await p.reload(wait_until='domcontentloaded'); await until(p,"typeof drillShabbatNow==='function'"); await p.evaluate("drillShabbatNow=function(){return false}"); ck('opened again the same day: not again',await never(p)); ck('the daily question still gets its turn',await until(p,"!!document.getElementById('tp-bar')",12))
        await p.evaluate("SS.grow.last-=14*864e5+1000; saveStore(); sessionStorage.removeItem('shomer_pop_shown')"); await p.reload(wait_until='domcontentloaded'); await until(p,"typeof drillShabbatNow==='function'"); await p.evaluate("drillShabbatNow=function(){return false}")
    ck('after three in a row: never again',await never(p)); await p.context.close()
async def send_(b):
    p=await opn(b,'he',st('he',{'later':2})); ok=await shows(p); await p.click('#grow-go'); go=await until(p,"document.getElementById('invwho-go')&&!document.getElementById('invwho-go').disabled",25); g=await p.evaluate(G); ck('"Send invite" opens the invite people already know, and starts the count of "Later" again',ok and go and g.get('later')==0,g)
    ck('nothing was opened or sent by itself',await p.evaluate("__open.length")==0); await p.click('#invwho-go'); await p.wait_for_timeout(500); g=await p.evaluate(G); ck('after an invite is sent the reminder rests',g.get('sent',0)>time.time()*1000-60000); await p.context.close()
async def no(b,n,s,shabbat=False,js=None,t=16):
    p=await opn(b,'en',s,shabbat); 
    if js: await p.evaluate(js)
    ck('not shown: '+n,await never(p,t),await p.evaluate(G)); await p.context.close()
async def yes(b,n,s,t=30):
    p=await opn(b,'en',s); ck('shown: '+n,await shows(p,t),await p.evaluate(G)); await p.context.close()
async def five(b):
    p=await opn(b,'en',st('en',members=5)); a=await never(p); await p.evaluate("SS.circleMembers.pop(); saveStore(); sessionStorage.removeItem('shomer_pop_shown')"); await p.reload(wait_until='domcontentloaded'); await until(p,"typeof drillShabbatNow==='function'"); await p.evaluate("drillShabbatNow=function(){return false}")
    ck('5 confirmed SHOMERs: it stops for good, also when one leaves later',a and await never(p) and (await p.evaluate(G)).get('off')==1); await p.context.close()
async def none(b):
    p=await opn(b,'he',st('he',members=0)); ck('no SHOMERs: only the line on the map, never both',await until(p,"!!document.getElementById('ns-line')",25) and await never(p,10)); await p.context.close()
async def sosopen(b):
    p=await opn(b,'en',st('en')); await shows(p); await p.evaluate("sosNativeCdOK=function(){return false}; triggerSOS('manual')"); ck('an SOS closes it at once and the countdown is on screen',await until(p,"sosPhase==='countdown'&&!"+CARD,2)); await p.wait_for_timeout(2500); g=await p.evaluate(G); await p.evaluate("cancelCountdown('test')")
    ck('a cancelled countdown: quiet for an hour',0.9*HR<g.get('quiet',0)-time.time()*1000<1.1*HR,g); await p.evaluate("SS.grow.last=0; saveStore(); sessionStorage.removeItem('shomer_pop_shown'); POPQ.shown=false; growMaybeShow()"); ck('and it does not come back after the countdown',await never(p,12)); await p.context.close()
    p=await opn(b,'en',st('en')); await shows(p); await p.evaluate("showIncomingSOS('g1','Dana',{lat:32,lng:34.8,ts:Date.now()},0)"); ck("a SHOMER's SOS arriving closes it at once",not await p.evaluate(CARD) and await p.evaluate("!!document.querySelector('.in-sos')")); await p.wait_for_timeout(2500); g=await p.evaluate(G); ck("after a SHOMER's SOS: quiet for 48 hours",47*HR<g.get('quiet',0)-time.time()*1000<49*HR,g); await p.context.close()
async def names(b):
    p=await phone(b,'he',U+'shomer.html'); await until(p,"typeof packInvite==='function'&&typeof gdApprovedText==='function'")
    for n in ("Alexander O'Katzenelson",'דנה','دانا','Dana (work) 2','محمد عبد الله','נועה-Noa'):
        r=await p.evaluate("(function(n){ return unpackInvite(packInvite(n,'+972500000041','')).name; })(%s)"%json.dumps(n)); t={}
        for l in ('he','en','ar'): await p.evaluate("setLang('%s')"%l); t[l]=await p.evaluate("gdApprovedText(%s)"%json.dumps(n))
        ck('name kept whole and as typed: '+n,r==n and all('\u2068'+n+'\u2069' in x for x in t.values()),r)
    await p.evaluate("(function(){ var h='<div style=\"position:fixed;inset:0;z-index:999999;background:#122850;color:#fff;font:600 15px Heebo,Arial;padding:14px;overflow:hidden\">'; [['he','rtl'],['en','ltr'],['ar','rtl']].forEach(function(l){ setLang(l[0]); ['דנה','Dana (work) 2','دانا'].forEach(function(n){ h+='<p dir=\"'+l[1]+'\" style=\"margin:0 0 16px\">'+ESC(gdApprovedText(n))+'</p>'; }); }); document.body.insertAdjacentHTML('beforeend',h+'</div>'); })()"); await p.wait_for_timeout(400); await p.screenshot(path=f'{OUT}/names.png'); await p.context.close()
async def run():
    s=http.server.ThreadingHTTPServer(('127.0.0.1',PORT),H); threading.Thread(target=s.serve_forever,daemon=True).start(); db('','DELETE'); now=time.time()*1000
    async with async_playwright() as pw:
        b=await pw.chromium.launch(args=['--no-sandbox','--disable-gpu'])
        L=lambda d:{'ts':now-d*D,'day':'2026-12-28','q':[],'done':{'new':1,'src':1,'had24':1},'step':1}
        J=[(look,b,l) for l in ('he','en','ar')]+[(later,b),(send_,b),(five,b),(none,b),(sosopen,b),(names,b)]
        J+=[(yes,b,'4 confirmed and 3 still waiting count as 4',st('en',members=mem(4)+[dict(x,id='w'+x['id'],partnerUid='w'+x['id'],pending=True,phoneCanon='97250999887'+x['id'][1]) for x in mem(3)])),(yes,b,'the last one was 14 days ago',st('en',{'last':now-14*D-9e4})),(yes,b,'an SOS three days ago',st('en',sosHistory=[{'id':'x','ts':now-3*D,'broadcast':True}]))]
        old=st('en'); old.pop('loop'); old.pop('grow'); J+=[(no,b,'someone from before this version, right after the update',old)]
        J+=[(no,b,'signed up 2 days ago',st('en',{'first':now-2*D},loop=L(2))),(no,b,'an invite was sent 2 days ago',st('en',{'sent':now-2*D})),(no,b,'the last one was 13 days ago',st('en',{'last':now-13*D})),(no,b,'an SOS yesterday',st('en',sosHistory=[{'id':'x','ts':now-D,'broadcast':True}])),
            (no,b,'within the hour after a practice, a check-in or first aid',st('en',{'quiet':now+5e5})),(no,b,'Shabbat',st('en'),True),(no,b,'a check-in is waiting for an answer',st('en'),False,"SS.checkin=Object.assign(SS.checkin||{},{awaiting:true})"),(no,b,'first aid is open',st('en'),False,"document.getElementById('sh-guide').classList.add('open')"),(no,b,'practice is on',st('en'),False,"window._volTest=true"),(no,b,'another card is up',st('en'),False,"var x=document.createElement('div'); x.id='inbox-banner'; document.body.appendChild(x)")]
        await asyncio.gather(*[one(*j) for j in J])
        await b.close()
    src=open(ROOT+'/shomer.html',encoding='utf8').read(); i=src.rindex('function communityNudge(){'); ck('the older rotating line no longer asks to invite','SHOMER - more eyes' not in src[i:i+3500] and 'openGuardians' not in src[i:i+3500]); i=src.index('v480 "HELP YOUR'); blk=src[i:src.index('setInterval(growTick',i)]; ck('in the app only: no push, no text message',not re.search(r'pushNotify|schedule\(|sendInviteSMS|Notification',blk))
    print(f'GROW {sum(R)}/{len(R)}'); sys.exit(0 if all(R) else 1)
asyncio.run(run())
