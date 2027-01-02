"""v471 E2E: which service each call goes to. Sign-up codes: the v2 service. Invite texts: the first service, the only one with /sendInvite.
Both services are answered here by a stand-in and every other request is blocked, so no text, call or invite can leave.
Usage: python3 tools/e2e_signup_address.py en 8861 [outdir]   (c) 2026 3Shamrocks Studio (Dave Markovich). All rights reserved."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from e2e_practice_harness import *
from urllib.parse import parse_qs
LANG=sys.argv[1]; PORT=int(sys.argv[2]); OUT=sys.argv[3] if len(sys.argv)>3 else '/tmp'; R=[]
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NEW='https://shomer-verify-v2-9638.twil.io'; OLD='https://shomer-verify-8701-prod.twil.io'
CORS={'Access-Control-Allow-Origin':'*'}; ME='12025550143'; REV='972500000000'
HOUR={'he':'בעוד שעה','en':'an hour','ar':'بعد ساعة'}[LANG]; WRONG={'he':'הקוד לא נכון','en':'That code isn','ar':'الرمز غير صحيح'}[LANG]
def ck(n,ok,x=None): R.append(bool(ok)); print(('PASS ' if ok else 'FAIL ')+LANG+' '+n+('' if x is None else '  '+json.dumps(x,ensure_ascii=False)[:260]),flush=True)
async def fresh(pw,U,phone,limit=None,tz='Asia/Jerusalem'):
    """limit: None = codes go out; a dict = the answer that comes with HTTP 429"""
    b=await launch(pw); calls=[]
    p=await page(b,U,LANG,{"onboarded":False,"lang":LANG,"user":{"name":"Tester","phone":phone}},tz=tz); E=p.evaluate
    async def tw(r):
        q=r.request; u=q.url; f={k:v[0] for k,v in parse_qs(q.post_data or '').items()}; calls.append((q.method,u,f))
        if u==NEW+'/sendOTP': a,s=(limit,429) if limit else ({'success':True,'status':'pending'},200)
        elif u==NEW+'/verifyOTP': ok=f.get('code')=='246810'; a,s={'success':ok,'verified':ok,'status':'approved' if ok else 'pending'},200
        elif u==OLD+'/sendInvite': a,s={'success':True},200
        else: a,s={'error':'not found'},404   # the real services answer 404 for a path they do not have
        await r.fulfill(status=s,headers=CORS,content_type='application/json',body=json.dumps(a))
    await p.route('**/*.twil.io/**',tw); await p.wait_for_timeout(2500)
    await E("""window.__reg=0; completeRegistration=async function(){__reg++;}; window.__w=[]; fbRestWrite=function(m,p){__w.push(p);return Promise.resolve();}; window.open=function(){return {};};
      window.__t=[]; var _t=toast; toast=function(a,b){__t.push(a==null?'(empty) '+(new Error()).stack.split('\\n').slice(2,5).join(' < '):a);return _t.apply(this,arguments);};""")
    await E("setLang('%s'); user={name:'Tester',phone:'%s'}; SS.user=SS.user||{}; SS.user.phone=''"%(LANG,phone)); p.b=b; return p,E,calls
st="document.getElementById('ob-sms-status').textContent"; er="document.getElementById('ob-verify-err').textContent"
async def m():
    serve(ROOT,PORT); U='http://127.0.0.1:%d/shomer.html'%PORT
    async with async_playwright() as pw:
        # 1. sign-up
        p,E,c=await fresh(pw,U,ME); await E("showSMSCodeScreen()"); await p.wait_for_timeout(1200)
        ck('sign-up asks the v2 service for a code, once',len(c)==1 and c[0][:2]==('POST',NEW+'/sendOTP') and c[0][2]['phone']=='+'+ME and c[0][2]['channel']=='sms',c); ck('it says the code was sent','✅' in await E(st),await E(st))
        await p.fill('#ob-code-inp','111111'); await p.click('#ob-verify-twilio-btn'); await p.wait_for_timeout(700); ck('a wrong code is refused',WRONG in await E(er) and await E("__reg===0"),await E(er))
        await p.fill('#ob-code-inp','246810'); await p.click('#ob-verify-twilio-btn'); await p.wait_for_timeout(700); ck('the right code signs up',await E("__reg===1"))
        ck('both checks went to the v2 service',[x[1] for x in c[1:]]==[NEW+'/verifyOTP']*2,[x[1] for x in c]); ck('no page errors',not p.errs,p.errs); await p.b.close()
        # 2. store-review sign-in
        p,E,c=await fresh(pw,U,REV); await E("showSMSCodeScreen()"); await p.wait_for_timeout(1000); ck('review number: no code is requested',c==[],c)
        await p.fill('#ob-code-inp','246810'); await p.click('#ob-verify-twilio-btn'); await p.wait_for_timeout(700)
        ck('review sign-in is checked by the v2 service',len(c)==1 and c[0][1]==NEW+'/verifyOTP' and c[0][2]['phone']=='+'+REV and await E("__reg===1"),[x[1] for x in c])
        await E("sendInviteSMS('12025550144','Dana','tok','code')"); await p.wait_for_timeout(400); ck('the review account never texts an invite',len(c)==1); await p.b.close()
        # 3. send limit
        for lim in ({'success':False,'error':'rate_limited'},{'success':False,'error':'Max send attempts reached','code':60203}):
            p,E,c=await fresh(pw,U,ME,lim); await E("showSMSCodeScreen()"); await p.wait_for_timeout(2200); s=await E(st)
            ck('send limit: says to try again in an hour',HOUR in s,s); ck('send limit: no automatic voice call',len(c)==1,[x[2].get('channel') for x in c]); ck('the button works again after it',await E("!document.getElementById('ob-resend-btn').disabled"))
            ck('send limit in Israel: 100','100' in s); await p.screenshot(path=f'{OUT}/{LANG}-limit.png'); await p.b.close()
        p,E,c=await fresh(pw,U,'12125550123',{'success':False,'error':'rate_limited'},'America/New_York'); await E("showSMSCodeScreen()"); await p.wait_for_timeout(1500); s=await E(st); ck('send limit in the US: 911, not 100','911' in s and '100' not in s,s); await p.screenshot(path=f'{OUT}/{LANG}-limit-us.png'); await p.b.close()
        # 4. invites
        p,E,c=await fresh(pw,U,ME); await E("SS.user.phone='%s'; SS.user.inviteName='Tester'; FB.uid='testuid'"%ME); ok=await E("sendInviteSMS('12025550144','Dana','tok1','123')"); await p.wait_for_timeout(500)
        ck('an invite goes to the first service, once',ok is True and len(c)==1 and c[0][:2]==('POST',OLD+'/sendInvite'),[x[1] for x in c])
        ck('with the right person and link',c and c[0][2]['phone']=='+12025550144' and c[0][2]['link']=='https://www.shomer-app.co.il/i/?g=tok1&c=123' and c[0][2]['fromName']=='Tester' and c[0][2]['fromPhone']=='+'+ME,c[0][2] if c else None)
        t=await E("__t"); ck('it says the invite was texted',any('✓' in (x or '') for x in t),t); ck('no page errors',not p.errs,p.errs); await p.b.close()
    print(f"{LANG}: {sum(R)}/{len(R)}"); sys.exit(0 if all(R) else 1)
asyncio.run(m())
