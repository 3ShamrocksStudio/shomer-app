"""The page for the Android test build: python3 sosfollow_page.py <repo> <www>. The app's own page, line for line, with the emulator on this machine as its server.
(c) 2027 3Shamrocks Studio (Dave Markovich). All rights reserved."""
import glob, os, re, shutil, sys
src,www=sys.argv[1:3]; p=www+'/index.html'; s=open(p,encoding='utf8').read()
code=s+''.join(open(f,encoding='utf8',errors='ignore').read() for f in glob.glob(src+'/*.js')+glob.glob(src+'/*.json') if not f.endswith('sw.js'))
for f in glob.glob(src+'/*.js')+glob.glob(src+'/*.json')+glob.glob(src+'/*.png')+glob.glob(src+'/*.jpg'):
    n=os.path.basename(f)
    if n not in('firebase.json','database.rules.json','sw.js') and n in code and not os.path.exists(www+'/'+n): shutil.copy(f,www)
for d in('img','sound','zones'): shutil.copytree(src+'/'+d,www+'/'+d,dirs_exist_ok=True)
s=re.sub(r"<script>\(function\(\)\{var LIVE='.*?</script>",'',s,flags=re.S); s=re.sub(r"(?m)^.*var LIVE='https://www\.shomer-app\.co\.il/shomer\.html.*$",'',s); assert "LIVE='https://www.shomer-app.co.il" not in s   # no hop to the live site
for a,b in((r"databaseURL: '[^']+'","databaseURL: 'http://localhost:9001'"),(r'const TWILIO_BASE="[^"]+"','const TWILIO_BASE="http://localhost:8870"'),(r'const INVITE_BASE="[^"]+"','const INVITE_BASE="http://localhost:8870"'),
  (r'window\.firebase\.initializeApp\(window\.SHOMER_FB\);',"{ window.firebase.initializeApp(window.SHOMER_FB); window.firebase.auth().useEmulator('http://localhost:8870',{disableWarnings:true}); }")):
    s,n=re.subn(a,lambda m:b,s); assert n>=1,a
s=s.replace('https://www.gstatic.com/firebasejs/10.12.2/','http://localhost:8870/sdk/').replace('https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/','http://localhost:8870/sdk/')
[open(www+'/'+x,'w',encoding='utf8').write(s) for x in('index.html','shomer.html')]; print('test page:',re.search(r"var APP_VER='(v\d+)'",s).group(1))
