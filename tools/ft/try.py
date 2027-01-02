"""The test address: the next version under /try/ beside today's app, on a phone that already uses today's app in the browser. Is it the same person without signing in,
does a real SOS from it reach a phone with today's app and the other way round, and is today's app unharmed afterwards, also with no internet?
FT_ROOT = today's files, FT_TRY = the next version's. Usage: python3 tools/ft/try.py he|en|ar   (c) 2027 3Shamrocks Studio (Dave Markovich)."""
import asyncio, sys
import ft_lib
from ft_lib import *
L=sys.argv[1]; TRY=os.path.abspath(os.environ['FT_TRY']); r0=ft_lib.ROOT; ft_lib.ROOT=TRY; TSRC=page_src(); ft_lib.ROOT=r0; V=lambda s:re.search(rb"var APP_VER='(v\d+)'",s).group(1).decode(); NOW,NEXT=V(SRC),V(TSRC)
class TH(H):
    def translate_path(s,path):
        q=path.split('?')[0]
        if not q.startswith('/try/'): return super().translate_path(path)
        s.directory,d=TRY,s.directory
        try: return super().translate_path(path[4:])
        finally: s.directory=d
    def do_GET(s):
        if s.path.split('?')[0]=='/try/shomer.html': return s.out(TSRC,'text/html; charset=utf-8')
        if s.path.split('?')[0].startswith('/try/') and not os.path.exists(s.translate_path(s.path)): MISS.append(s.path)
        super().do_GET()
MISS=[]; ft_lib.H=TH; card=lambda who:"!!document.getElementById('in-sos-%s')"%uid(who); OK="Object.defineProperty(window,'confirm',{value:function(){return true}});"
async def who(p): return await p.evaluate("({v:APP_VER,uid:FB.uid,name:SS.user&&SS.user.name,on:!!SS.onboarded,n:(SS.circleMembers||[]).length,signup:!!(document.getElementById('onboard')||{}).offsetHeight})")
async def fire(A,B,a,n,wait=14):
    await A.evaluate("document.querySelectorAll('.sheet.open').forEach(function(e){cl(e.id)});sosNativeCdOK=function(){return false};window._sosLastFire=0;triggerSOS('manual')"); on=await until(A,"sosPhase==='active'",14); got=bool(await until(B,card(a),wait)); ck(n+': the other phone gets it',on and got,[on,got]); return got
async def stop(A,B,a,n):
    await A.wait_for_timeout(2500); h=await tap(A,'.strobe-stop'); off=await until(A,"sosPhase==='idle'",8); await A.evaluate("document.querySelectorAll('#sos-resolve').forEach(function(e){e.classList.remove('on')})"); gone=await until(B,'!'+card(a),15); ck(n+': Stop ends it on both',h=='ok' and off and gone,[h,off,gone]); await A.wait_for_timeout(1500)
async def go():
    start_server(); db('','DELETE')
    async with async_playwright() as pw:
        b=await pw.chromium.launch(args=['--no-sandbox','--disable-gpu','--autoplay-policy=no-user-gesture-required'])
        mk=lambda a,o:st(L,sos={'countdown':5},security={'phoneVerified':True},**linked(a,[o])); A=await phone(b,L,me='Dad',state=mk('Dad','Son'),init=OK,sw='allow'); B=await phone(b,L,me='Son',state=mk('Son','Dad'),init=OK); await ready(A); await ready(B); w0=await who(A); ck('before: today\'s app',w0['v']==NOW and w0['on'],w0)
        await A.evaluate("navigator.serviceWorker.ready.then(function(){return 1})"); await A.wait_for_timeout(4000)
        await A.goto(U+'try/shomer.html',wait_until='domcontentloaded'); await ready(A); k=len(A.nav); await A.wait_for_timeout(9000); w=await who(A); ck('the test address opens the next version, and it is the same person without signing in',w['v']==NEXT!=NOW and w['uid']==w0['uid'] and w['name']==w0['name'] and w['n']==w0['n'] and w['on'] and not w['signup'],[w0,w]); ck('it stays open: no reload by itself',len(A.nav)==k,A.nav[-3:])
        ck('no file is missing under the test address',not MISS,MISS[:6])
        await fire(A,B,'Dad','an SOS from the next version to today\'s app'); await stop(A,B,'Dad','from the next version')
        await fire(B,A,'Son','an SOS from today\'s app to the next version'); await stop(B,A,'Son','from today\'s app')
        await A.context.set_offline(True); A.block='127.0.0.1'; await A.evaluate("document.querySelectorAll('.sheet.open').forEach(function(e){cl(e.id)});window._sosLastFire=0;triggerSOS('manual')"); await until(A,"sosPhase==='active'",14); await A.wait_for_timeout(5000); t=await A.evaluate("document.getElementById('sos-strobe').innerText"); ck('no internet: the other phone has nothing, and the screen does not say it was sent',not await B.evaluate(card('Dad')) and not re.search('נשלח|sent to|was sent|أُرسل',t),t[:200])
        A.block=None; await A.context.set_offline(False); ck('the internet is back: the SOS goes out by itself',bool(await until(B,card('Dad'),40))); await stop(A,B,'Dad','after no internet'); ck('no page errors (next version)',not A.errs,A.errs[:3]); A.errs.clear()
        await A.goto(U+'shomer.html',wait_until='domcontentloaded'); await ready(A); w=await who(A); ck('back at the usual address: today\'s app, the same person',w['v']==NOW and w['uid']==w0['uid'] and w['n']==w0['n'] and w['on'],w); await A.wait_for_timeout(12000)
        s=await A.evaluate("navigator.serviceWorker.getRegistrations().then(function(r){return r.map(function(x){return x.scope})})"); ck('nothing of the test address stays behind',not [x for x in s if '/try/' in x],s)
        await A.reload(wait_until='domcontentloaded'); await A.wait_for_timeout(6000); await A.context.set_offline(True); A.block='127.0.0.1:%d'%PORT
        try: await A.reload(wait_until='domcontentloaded')
        except Exception as e: note('reload',str(e)[:120])
        ck('with no internet today\'s app still opens, as before the test',bool(await until(A,"typeof APP_VER!=='undefined'&&APP_VER==='%s'&&!!document.getElementById('sos-btn')"%NOW,12))); A.block=None; await A.context.set_offline(False)
        ck('no page errors (today\'s app)',not A.errs and not B.errs,[A.errs[:3],B.errs[:3]]); await b.close()
asyncio.run(go()); done('TEST ADDRESS '+L)
