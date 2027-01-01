"""Joining, again and again on a slow phone: does the one who joined always learn that the other confirmed? (c) 2027 3Shamrocks Studio (Dave Markovich). All rights reserved."""
import asyncio, json, os, sys, time
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import pair
from pair import *
DIAG="JSON.stringify({pairs:gdState().pairs.map(function(p){return {id:p.id,tok:p.token,u:(p.partnerUid||'').slice(0,8),linked:p.linked,await:p.awaitConfirm,sending:p.sending,pending:p.pending,half:p.half}}),watch:FB._cfw,ready:FB.ready&&FB._authReady,vis:document.visibilityState,streams:(typeof FBS!=='undefined'?Object.keys(FBS):0)})"
async def one(b,i,mode):
    db('','DELETE'); A=await phone1(b,'1'); B=await phone1(b,'2'); pend={}; B.on('request',lambda r: pend.__setitem__(r,time.time())); B.on('requestfinished',lambda r: pend.pop(r,None)); B.on('requestfailed',lambda r: pend.pop(r,None))
    if 'slow' in mode: s=await B.context.new_cdp_session(B); await s.send('Network.enable'); await s.send('Network.emulateNetworkConditions',{'offline':False,'latency':350,'downloadThroughput':200000,'uploadThroughput':60000}); await s.send('Emulation.setCPUThrottlingRate',{'rate':4})
    k=await until(B,"gdFillIdentity._ok&&document.getElementById('gd-accept').getAttribute('aria-hidden')==='false'",60)
    if 'stall' in mode:
        n=[0]
        async def hold(route):
            if route.request.method=='GET' and 'text/event-stream' not in route.request.headers.get('accept','') and n[0]<1: n[0]+=1; return   # one answer that never comes, as on a train
            await route.continue_()
        await B.route('**/presence/*',hold)
    await tap(B,'#gd-accept-yes'); await until(A,"!!document.getElementById('invconf-yes')",60); await A.wait_for_timeout(300); r=await tap(A,'#invconf-yes'); t=time.time(); ok=await until(B,"gdState().pairs.some(function(p){return p.linked&&!p.awaitConfirm&&!p.sending})",45); dt=round(time.time()-t,1)
    ck('%s %d: the one who joined knows it is connected'%(mode,i),k and r=='ok' and ok,[dt] if ok else [dt,r,await B.evaluate(DIAG),[x.url[-60:]+' '+x.resource_type+' %ds'%(time.time()-v) for x,v in list(pend.items())][:12]]); await A.context.close(); await B.context.close()
async def go():
    start_server()
    async with async_playwright() as pw:
        b=await pw.chromium.launch(args=['--no-sandbox','--disable-gpu','--autoplay-policy=no-user-gesture-required'])
        for m,n in(('plain',3),('slow',6),('stall',2)):
            for i in range(n): await one(b,i+1,m)
        await b.close()
if __name__=='__main__': asyncio.run(go()); done('LINKS')
