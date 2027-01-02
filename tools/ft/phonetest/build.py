"""Puts the test app's page together: python3 build.py <files of the next version> <www folder> <until ISO> <key> [ci]   ci = against the emulator on this machine, for the automatic test only.
(c) 2027 3Shamrocks Studio (Dave Markovich)."""
import datetime, glob, os, re, shutil, sys
src,www,until,key=sys.argv[1:5]; ci=len(sys.argv)>5; here=os.path.dirname(os.path.abspath(__file__)); p=www+'/index.html'; s=open(p,encoding='utf8').read()
code=s+''.join(open(f,encoding='utf8',errors='ignore').read() for f in glob.glob(src+'/*.js')+glob.glob(src+'/*.json') if not f.endswith('sw.js'))
for f in glob.glob(src+'/*.js')+glob.glob(src+'/*.json')+glob.glob(src+'/*.png')+glob.glob(src+'/*.jpg'):   # only what the page uses
    n=os.path.basename(f)
    if n not in('firebase.json','database.rules.json','sw.js') and n in code and not os.path.exists(www+'/'+n): shutil.copy(f,www)
for d in('img','sound','zones'): shutil.copytree(src+'/'+d,www+'/'+d,dirs_exist_ok=True)
s,n=re.subn(r"<script>\(function\(\)\{var LIVE='.*?</script>",'',s,flags=re.S)   # the workflow may have taken it out already
assert "LIVE='https://www.shomer-app.co.il" not in s
ver=re.search(r"var APP_VER='(v\d+)'",s).group(1); ms=int(datetime.datetime.fromisoformat(until.replace('Z','+00:00')).timestamp()*1000)
if key!='live':   # 'live' = today's app as it is, only for the automatic test: the one that stands next to the test app
    h=open(here+'/harness.js',encoding='utf8').read(); h=h[h.index('*/')+2:].replace('__UNTIL__',str(ms)).replace('__KEY__',key).replace('__LANG__','he').replace('__VER__',ver); assert '__' not in re.sub(r"pt_|__proto__",'',h) or not re.search(r'__[A-Z]+__',h)
    s,n=re.subn(r'<head([^>]*)>',lambda m:m.group(0)+'\n<script>'+h.strip()+'</script>',s,count=1); assert n==1
if ci:
    for a,b in((r"databaseURL: '[^']+'","databaseURL: 'http://localhost:9000'"),(r'const TWILIO_BASE="[^"]+"','const TWILIO_BASE="http://localhost:8870"'),(r'const INVITE_BASE="[^"]+"','const INVITE_BASE="http://localhost:8870"'),
      (r'window\.firebase\.initializeApp\(window\.SHOMER_FB\);',"{ window.firebase.initializeApp(window.SHOMER_FB); window.firebase.auth().useEmulator('http://localhost:8870',{disableWarnings:true}); }")):
        s,n=re.subn(a,lambda m:b,s); assert n>=1,a
    s=s.replace('https://www.gstatic.com/firebasejs/10.12.2/','http://localhost:8870/sdk/').replace('https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/','http://localhost:8870/sdk/')
[open(www+'/'+x,'w',encoding='utf8').write(s) for x in('index.html','shomer.html')];   # the page goes by both names: after an invite it calls itself shomer.html
print('test app:',ver,'until',until,'ci' if ci else 'real','|',len(os.listdir(www)),'files')
