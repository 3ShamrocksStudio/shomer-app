"""Import this first in every script that opens a browser: the browser can reach this machine and five static
sources (map libraries, map tiles, fonts), nothing else, from its first request on (service workers and start-up too), so no test can write to the live service.
(c) 2026 3Shamrocks Studio (Dave Markovich). All rights reserved."""
from playwright.async_api import BrowserType as _A
from playwright.sync_api import BrowserType as _S
RULES='--host-resolver-rules=MAP * ~NOTFOUND , EXCLUDE 127.0.0.1 , EXCLUDE localhost , EXCLUDE cdnjs.cloudflare.com , EXCLUDE *.basemaps.cartocdn.com , EXCLUDE server.arcgisonline.com , EXCLUDE unpkg.com , EXCLUDE fonts.googleapis.com , EXCLUDE fonts.gstatic.com'
def _wrap(cls):
    for name in ('launch','launch_persistent_context'):
        old=getattr(cls,name)
        def new(self,*a,_old=old,**k):
            if self.name!='chromium': k['proxy']={'server':'http://127.0.0.1:9','bypass':'127.0.0.1,localhost'}   # a dead proxy: same effect
            else: k['args']=[x for x in (k.get('args') or []) if 'host-resolver-rules' not in x]+[RULES,'--disable-quic']
            return _old(self,*a,**k)
        setattr(cls,name,new)
_wrap(_A); _wrap(_S)
