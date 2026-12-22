"""Test build only: a signed-up test user with one paired SHOMER, and every write to the outside is recorded instead of sent.
Online, a write 'succeeds', so anything that WOULD leave the phone shows up. (c) 2026 3Shamrocks Studio (Dave Markovich). All rights reserved."""
import re
f='native/www/index.html'; s=open(f,encoding='utf-8').read()
head="""<script>(function(){
 try{ if(!localStorage.getItem('shomer_state_v1')) localStorage.setItem('shomer_state_v1',JSON.stringify({onboarded:true,lang:'en',user:{name:'Tester',phone:'972541112233',inviteName:'Tester',ageBand:'18_39'},security:{phoneVerified:true,pin:'1234'},consent:{share:true,tos:true,ts:1,ver:'2026-07-10-draft'},volPractice:{passes:3,v:453,lock:1,ls:1,fsi:1},circleMembers:[{id:'m1',name:'Dana'}]})); localStorage.setItem('shomerTourDone','1'); }catch(e){}
 var of=window.fetch; function log(k,v){ try{ var a=JSON.parse(localStorage.getItem('__net')||'[]'); a.push([new Date().toISOString().slice(11,19),navigator.onLine?'ONLINE':'offline',k,v]); localStorage.setItem('__net',JSON.stringify(a.slice(-200))); console.log('NET '+k+' '+v);}catch(e){} }
 window.fetch=function(u,o){ var url=String((u&&u.url)||u); if(!/^https?:/.test(url)||/^https?:\\/\\/localhost/.test(url)) return of.apply(this,arguments); var m=((o&&o.method)||'GET').toUpperCase();
  if(m!=='GET') log('WRITE',m+' '+url.replace(/^https?:\\/\\/[^/]+/,'').replace(/\\?.*$/,'').slice(0,90)+' '+String((o&&o.body)||'').slice(0,150));
  return navigator.onLine?Promise.resolve(new Response(m==='GET'?'null':'{"ok":true}',{status:200,headers:{'Content-Type':'application/json'}})):Promise.reject(new TypeError('offline')); };
 var ox=XMLHttpRequest.prototype.open; XMLHttpRequest.prototype.open=function(m,u){ if(/^https?:/.test(u)&&!/localhost/.test(u)){ if(String(m).toUpperCase()!=='GET') log('XHR',m+' '+String(u).slice(0,120)); throw new Error('blocked in the test'); } return ox.apply(this,arguments); };
 try{ navigator.sendBeacon=function(u,b){ log('BEACON',String(u).slice(0,120)); return navigator.onLine; }; }catch(e){}
 window.EventSource=function(){ this.close=function(){}; this.addEventListener=function(){}; }; window.WebSocket=function(){ throw new Error('blocked in the test'); };
 setInterval(function(){ try{ if(typeof FB==='undefined') return; FB.ready=true; FB.uid='testuid'; FB.idToken='x'; FB._authReady=true; FB._pairedUids={shomer1:1}; if(userLat==null){ userLat=32.08; userLng=34.78; } }catch(e){} },200);
})();</script>"""
s=re.sub(r'<head([^>]*)>',lambda m:m.group(0)+head,s,count=1); open(f,'w',encoding='utf-8').write(s); print('page patched: records, never sends')
