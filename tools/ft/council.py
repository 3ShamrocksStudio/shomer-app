"""From the phone to the council's screen: the real app page on a simulated phone, the real council screen in the same browser, the repo's own rules in the database
emulator and the council's real server code between them. Usage: python3 tools/ft/council.py he|en|ar   Needs council_server.mjs (started here) and PGLITE_DIR.
Not proven here: a real phone's GPS, and the server at its real address.   (c) 2027 3Shamrocks Studio (Dave Markovich). All rights reserved."""
import asyncio, subprocess, sys, time, traceback
from ft_lib import *
L=sys.argv[1]; CS='http://127.0.0.1:8871'; P0=(31.912345,35.012345)
LIST={'v':1,'councils':[{'id':'kfar-test','test':True,'name':{'he':'כפר הבדיקה','en':'Test Village','ar':'قرية الاختبار'},'lat':31.91,'lng':35.01,'km':10}]}
COUNCILS="(function(){ var f=window.fetch; window.fetch=function(u,o){ if(/councils\\.json/.test(String((u&&u.url)||u))) return Promise.resolve(new Response(%s,{status:200,headers:{'Content-Type':'application/json'}})); return f.apply(this,arguments); }; })();"%json.dumps(json.dumps(LIST))
SB="window.supabase={createClient:function(){ var u=window.__user, s={access_token:window.__tok,user:u}; return {auth:{getSession:async function(){return {data:{session:s}};},getUser:async function(){return {data:{user:u}};},onAuthStateChange:function(){return {data:{subscription:{unsubscribe:function(){}}}};},signOut:async function(){return {};}}}; }};"
def ask(path,method='GET',body=None,auth=None):
    r=urllib.request.Request(CS+path,method=method,data=body,headers={'Authorization':auth} if auth else {})
    try:
        with urllib.request.urlopen(r,timeout=15) as x: return x.status,x.read()
    except urllib.error.HTTPError as e: return e.code,e.read()
def dash():
    s=open(ROOT+'/dashboard.html',encoding='utf8').read()
    s=s.replace('upgrade-insecure-requests','')   # the test page comes from this machine, with no certificate
    s,n=re.subn(r'<script src="https://cdn\.jsdelivr[^>]*supabase[^>]*></script>',lambda m:'<script>'+SB+'</script>',s); assert n==1
    return re.sub(r'(<(?:script|link)[^>]*cdnjs[^>]*?) integrity="[^"]*"',r'\1',s)
async def board(b,who,size=(1366,768)):
    c=await b.new_context(viewport={'width':size[0],'height':size[1]},locale='he-IL',timezone_id='Asia/Jerusalem',service_workers='block'); p=await c.new_page(); p.errs=[]; p.asked=[]
    p.on('pageerror',lambda e:p.errs.append(str(e)[:240])); user=json.loads(ask('/user?t='+who)[1]); page=dash()
    async def g(r):
        q=r.request; u=q.url; p.asked.append(u)
        if re.match(r'http://127\.0\.0\.1:%d/dashboard\.html'%PORT,u): return await r.fulfill(status=200,content_type='text/html; charset=utf-8',body=page)
        if '.supabase.co/' in u:
            if q.method=='OPTIONS': return await r.fulfill(status=204,headers={'Access-Control-Allow-Origin':'*','Access-Control-Allow-Headers':'*','Access-Control-Allow-Methods':'*'})
            s,t=await asyncio.to_thread(ask,'/'+u.split('.supabase.co/',1)[1],q.method,q.post_data_buffer,q.headers.get('authorization'))
            return await r.fulfill(status=s,content_type='application/json',headers={'Access-Control-Allow-Origin':'*'},body=t)
        if 'cdnjs.cloudflare.com' in u:
            f=SDK+'/'+u.split('?')[0].split('/')[-1]; return await (r.fulfill(path=f,content_type='text/css' if f.endswith('.css') else 'text/javascript',headers={'Access-Control-Allow-Origin':'*'}) if os.path.exists(f) else r.abort())
        await (r.continue_() if u.startswith(U) else r.abort())
    await c.route('**/*',g); await p.add_init_script('window.__user=%s; window.__tok=%s;'%(json.dumps(user),json.dumps(who)))
    await p.goto(U+'dashboard.html?evp=0',wait_until='domcontentloaded'); ok=await until(p,"typeof MAP!=='undefined'&&!!MAP&&!!window._curCityObj",25); ck('council screen (%s) opens, signed in'%who,ok,p.errs); return p
TXT="(function(s){var e=document.querySelector(s); return e&&getComputedStyle(e).display!=='none'?e.innerText.replace(/\\s+/g,' ').trim():'';})(%s)"
def at(la,ln): return "Object.values((liveLayer&&liveLayer._byId)||{}).some(function(m){var l=m&&m.getLatLng&&m.getLatLng();return !!l&&Math.abs(l.lat-%s)<0.0002&&Math.abs(l.lng-%s)<0.0002;})"%(la,ln)
PINS="JSON.stringify(Object.values((liveLayer&&liveLayer._byId)||{}).map(function(m){return m.getLatLng?m.getLatLng():null;}))"
def has(s,rx): return "%s.test(%s)"%(rx,TXT%json.dumps(s))
async def txt(p,s): return await p.evaluate(TXT%json.dumps(s))
def key(): return [k for k,v in (db('dashfeed') or {}).items() if k.startswith('sf_') and v.get('status')=='active']
async def person(b,name,at=P0,link=True):
    s=st(L,**linked(name,['Ben'])); s['sos']={'countdown':5}
    return await phone(b,L,me=name,state=s,geo=('ok',at[0],at[1],0),init=COUNCILS,url=U+'shomer.html'+('?council=kfar-test' if link else ''))
async def sos(p): r=await tap(p,'#sos-btn'); return await until(p,"sosPhase==='active'",15) and r=='ok'
async def stop(p): v=await p.evaluate("(function(){var s=document.getElementById('sos-strobe');return (s&&s.offsetHeight)?'.strobe-stop':'#ss-cancel';})()"); return await tap(p,v)=='ok' and await until(p,"sosPhase==='idle'",6)
async def main(b):
    db('','DELETE'); db('feedreader','PUT','councilreaderxxxxxxxxxxxxxxx')
    D1=await board(b,'desk1'); D2=await board(b,'desk2',(1100,800)); N=await board(b,'other')
    A=await person(b,'Ann'); await ready(A)
    q=await until(A,"!!document.getElementById('council-ask')",30); ck('the resident came with the village link: the question is asked, and the SOS button under it stays free',q and await A.evaluate("(function(){var r=document.getElementById('sos-btn').getBoundingClientRect(),e=document.elementFromPoint(r.left+r.width/2,r.top+r.height/2);return !!(e&&e.closest('#sos-btn'));})()"))
    await A.screenshot(path=f'{OUT}/{L}-council-question.png'); ck('nothing was shared before the answer',not db('councilsos')); await A.wait_for_timeout(1300); r=await tap(A,'#council-ask [data-a="yes"]'); ck('agreed with one real tap',r=='ok' and await until(A,"!!(SS.settings&&SS.settings.council&&SS.settings.council.id==='kfar-test')",4),r)
    ck('agreeing alone shares nothing: only an SOS does',not db('councilsos')); await A.wait_for_timeout(1500)
    t0=time.time(); ck('the SOS goes active',await sos(A)); on=await until(D1,has('#live-strip','/SOS/'),40); ck('the SOS is on the council screen',on,[round(time.time()-t0,1),await txt(D1,'#live-strip')]); ck('within 30 seconds of the button',on and time.time()-t0<30,round(time.time()-t0,1))
    ex=await until(D1,has('.xp-tag','/±/'),20); ck('with the exact place and how exact it is',ex,await txt(D1,'.xp-tag')); ck('the point on the map is where the phone is',await until(D1,at(*P0),10),await D1.evaluate(PINS))
    await D1.screenshot(path=f'{OUT}/{L}-council-sos.png'); ck('the second screen of the same village shows it too',await until(D2,has('#live-strip','/SOS/'),25)); w=await until(D2,"!!document.getElementById('sos-pop')",5); r=await tap(D2,'#sos-pop-x'); ck('its SOS window opens over everything, and one tap closes it',w and r=='ok' and await until(D2,"!document.getElementById('sos-pop')",3),r); _k0=(key() or ["none"])[0]; _js="(function(){ var k=%s, rv=((_boardLoad().reviews||{})[k]||{}); return {rings:!!_alarmTimer, silenced:!!_alarmSilenced, strip:getComputedStyle(document.getElementById('live-strip')).display!=='none'&&/SOS/.test(document.getElementById('live-strip').innerText), list:/SOS/.test(document.getElementById('feed').innerText), place:!!document.querySelector('.xp-tag'), onMap:!!(_liveEvents[k]&&_liveEvents[k].m), status:rv.status||'open'}; })()"%json.dumps(_k0); await D2.wait_for_timeout(6500); _v=[await D2.evaluate(_js),await D1.evaluate(_js)]; ck('closing that window only closes the window: it still rings, and the SOS is still open, in the list and on the map, on both screens',all(x['rings'] and not x['silenced'] and x['strip'] and x['list'] and x['onMap'] and x['status']=='open' for x in _v),_v); await until(N,has('#live-strip','/SOS/'),25); ck('the next village sees only an area, never the exact place','31.9123' not in await N.content() and not await txt(N,'.xp-tag') or not re.search('±',await txt(N,'.xp-tag')),await txt(N,'.xp-tag'))
    k=(key() or ['none'])[0]; (await tap(D1,'#sos-pop-go')=='ok') or await D1.evaluate("openResponse(%s)"%json.dumps(k)); await D1.wait_for_timeout(600); await D1.evaluate("_whoSet(%s,'רבש״ץ')"%json.dumps(k)); ck('who takes it is written on one screen and read on the other',await until(D2,has('#feed','/רבש״ץ/'),25),(await txt(D2,'#feed'))[:160]); await D1.screenshot(path=f'{OUT}/{L}-council-event.png')
    await D1.evaluate("closeResponse(true)"); r=await tap(D2,'#call-btn'); await D2.wait_for_timeout(400); r2=await tap(D2,'#ph-k [data-v="hazard"]'); r3='not open' if r!='ok' else await D2.fill('#ph-w','עץ נפל על הכביש',timeout=5000) or 'ok'; await D2.evaluate("_phPick(31.9131,35.0141)"); await D2.evaluate("phSave(false)"); ck('a phone call written during the SOS is on the other screen too',r=='ok' and r2=='ok' and r3=='ok' and await until(D1,has('#feed','/עץ נפל/'),25),[r,r2,r3]); ck('and the SOS is still on top',await txt(D1,'#live-strip')!='' or 'SOS' in await txt(D1,'#feed'))
    await A.evaluate("__geo.lat=31.9141"); ck('the person moves: the point follows',await until(D1,at(31.9141,P0[1]),45))
    await A.evaluate("__geo.mode='never'"); t2=time.time(); ol=await until(D1,has('.xp-tag','/מיקום אחרון/'),115); ck('the phone is locked, no new place comes in: within 2 minutes the screen says it is the last place, with its time',ol,[round(time.time()-t2),await txt(D1,'.xp-tag')]); ck('and the SOS is still live on the screen',await D1.evaluate(has('#live-strip','/SOS/'))); await D1.screenshot(path=f'{OUT}/{L}-council-locked.png')
    await A.evaluate("__geo.mode='ok'"); ck('unlocked: the screen shows a fresh place again',await until(D1,"!"+has('.xp-tag','/מיקום אחרון/')+"&&"+has('.xp-tag','/±/'),45),await txt(D1,'.xp-tag'))
    t1=time.time(); ck('Stop on the phone',await stop(A)); gone=False
    for _ in range(50):
        if not db('councilsos'): gone=True; break
        await A.wait_for_timeout(200)
    ck('the exact place is deleted from the server within 10 seconds',gone,round(time.time()-t1,1)); off=await until(D1,"!("+at(31.9141,P0[1])+")&&!document.querySelector('.xp-tag[data-xid^=\"sf_\"]')&&!_boardRows.live.some(function(r){return /^sf_/.test(r.id);})&&!/31\\.914/.test(document.body.innerText)",40); ck('the SOS and the exact place leave the council screen',off,round(time.time()-t1,1)); ck('within a minute of Stop',off and time.time()-t1<60); ck('the phone call written by hand is still there',await D1.evaluate(has('#feed','/עץ נפל/'))); await D1.screenshot(path=f'{OUT}/{L}-council-after.png')
    db('','PATCH',{'rl':None,'dashfeed':None,'dashown':None,'sos':None}); B=await person(b,'Dan',(31.9055,35.0055),link=False); await ready(B); await B.wait_for_timeout(1500); ck('somebody who was never asked sees no question',not await B.evaluate("!!document.getElementById('council-ask')")); ck('their SOS goes active',await sos(B))
    ck('it reaches the council screen as an area',await until(D1,has('#live-strip','/SOS/'),40),await txt(D1,'.xp-tag')); await D1.wait_for_timeout(9000); ck('their exact place was never sent',not db('councilsos') and '31.9055' not in await D1.content()); ck('and it ends with Stop',await stop(B) and await until(D1,'!'+has('#live-strip','/SOS/'),45))
    ck('no errors on any page',not A.errs+B.errs+D1.errs+D2.errs+N.errs,[A.errs,B.errs,D1.errs,D2.errs,N.errs]); out=[u for p in (D1,D2,N) for u in p.asked if '31.9123' in u or '35.0123' in u]; ck('no address service or other site was given the exact place',not out,out[:3])
async def run():
    start_server(); s=subprocess.Popen(['node','--no-warnings','tools/ft/council_server.mjs','8871'],cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True); line=s.stdout.readline(); ck('the council server starts',line.startswith('council server ready'),line[:200])
    try:
        async with async_playwright() as pw:
            b=await pw.chromium.launch()
            try: await main(b)
            except Exception as e: ck('the test ran to its end',False,traceback.format_exc()[-900:])
            await b.close()
    finally: s.terminate()
    done('council '+L)
asyncio.run(run())
