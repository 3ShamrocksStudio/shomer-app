"""Runs one line of script in the app's page. (c) 2026 3Shamrocks Studio (Dave Markovich). All rights reserved."""
import sys,io,contextlib,re
src=open(__file__.replace('ev.py','locksos.py')).read(); src=src[:src.index('ws = websocket.create_connection')]
ns={}; b=io.StringIO()
with contextlib.redirect_stdout(b):
    exec(compile(src,'locksos-head','exec'),ns); ws=ns['websocket'].create_connection(ns['page_ws'](),timeout=60,suppress_origin=True)
print(ns['ev'](ws,sys.argv[1]))
