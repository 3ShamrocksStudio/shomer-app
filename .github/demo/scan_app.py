"""Looks inside the finished Play file (.aab) for the old store-review code and for secrets. Prints only what KIND of
thing was found, in which file and how often, never the value: this log is public.
(c) 2026 3Shamrocks Studio (Dave Markovich). All rights reserved."""
import io,re,subprocess,sys,zipfile,hashlib,collections
aab=sys.argv[1]; base=sys.argv[2]
old=re.search(rb"REVIEW_CODE='([^']+)'",subprocess.run(['git','show',base+':shomer.html'],capture_output=True).stdout).group(1)
P={
 'old store-review code':re.escape(old),
 'the name REVIEW_CODE':rb'REVIEW_CODE\b',
 'private key':rb'-----BEGIN [A-Z ]*PRIVATE KEY-----',
 'service account file':rb'"type"\s*:\s*"service_account"',
 'Twilio account id':rb'\bAC[0-9a-f]{32}\b','Twilio API key id':rb'\bSK[0-9a-f]{32}\b','Twilio verify service id':rb'\bVA[0-9a-f]{32}\b',
 'GitHub token':rb'\b(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{40,})','AWS key id':rb'\bAKIA[0-9A-Z]{16}\b',
 'Slack token':rb'\bxox[abprs]-[A-Za-z0-9-]{10,}','OpenAI/Anthropic style key':rb'\bsk-[A-Za-z0-9_-]{24,}','Stripe secret':rb'\b[sr]k_live_[A-Za-z0-9]{16,}',
 'SendGrid key':rb'\bSG\.[A-Za-z0-9_-]{16,}\.[A-Za-z0-9_-]{16,}','Supabase secret key':rb'\bsb_secret_[A-Za-z0-9_-]{16,}',
 'signed token (JWT)':rb'\beyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}',
 'Google API key (public by design, must be limited to this app)':rb'\bAIza[0-9A-Za-z_-]{35}\b',
 'Firebase server key':rb'\bAAAA[A-Za-z0-9_-]{7}:[A-Za-z0-9_-]{100,}',
 'named secret with a value':rb'''(?i)["']?\b(?:client_?secret|auth_?token|secret_?key|private_?key|api_?secret|password|passwd|keystore_?pass\w*)["']?\s*[:=]\s*["'][^"'\s]{8,}["']''',
}
C={k:re.compile(v) for k,v in P.items()}; found=collections.Counter(); files=0; hashes={}
def look(name,data,depth=0):
    global files; files+=1
    if data[:2]==b'PK' and depth<3:
        try:
            with zipfile.ZipFile(io.BytesIO(data)) as z:
                for n in z.namelist():
                    if not n.endswith('/'): look(name+'!'+n,z.read(n),depth+1)
            return
        except Exception: pass
    for k,c in C.items():
        m=c.findall(data)
        if not m and k!='the name REVIEW_CODE':   # UTF-16 text too
            m=c.findall(data.replace(b'\0',b''))
        if m: found[(k,name)]+=len(m)
    if re.search(r'assets/public/(index|shomer)\.html$',name) or name.endswith('google-services.json') or 'keystore' in name.lower() or name.endswith('.jks'): hashes[name]=hashlib.sha256(data).hexdigest()
with zipfile.ZipFile(aab) as z:
    for n in z.namelist():
        if not n.endswith('/'): look(n,z.read(n))
    pub=[n for n in z.namelist() if 'assets/public/' in n]
print('SCAN files looked at: %d, web files inside: %d'%(files,len(pub)))
for (k,n),c in sorted(found.items()): print('SCAN FOUND %s | %s | %d'%(k,n,c))
for k in P:
    if not any(x[0]==k for x in found): print('SCAN none: %s'%k)
html=[n for n in pub if n.endswith('public/shomer.html')]
with zipfile.ZipFile(aab) as z:
    s=z.read(html[0]) if html else b''
    print('SCAN web version inside: %s'%re.findall(rb"APP_VER='(v\d+)'",s)[:1]); print('SCAN shomer.html same as the branch: %s'%(s==subprocess.run(['git','show',sys.argv[3]+':shomer.html'],capture_output=True).stdout))
