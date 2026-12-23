"""Cases for false-alarm.sh on a simulated phone: a real call on its own modem (nobody is dialled outside it), its ear sensor
near / far, and movements from moves.txt played into its motion sensor. moves.txt is made-up physics (tests/FalseAlarmSim.java):
toss and hands are the tries that DID set off build 260's rule; the others are the first ones drawn, not picked.
(c) 2026 3Shamrocks Studio (Dave Markovich). All rights reserved."""
import os, re, socket, subprocess, sys, time, collections
LOCK = sys.argv[1] != 'no'; P = 'il.co.shomerapp'; NUM = '5550100'
M = {l.split('|')[0]: [tuple(map(float, s.split(','))) for s in l.split('|')[1].split()] for l in open(os.path.join(os.path.dirname(__file__), 'moves.txt'))}
def sh(c, t=40):
    try: return subprocess.run(['adb', 'shell', c], capture_output=True, text=True, timeout=t).stdout
    except subprocess.TimeoutExpired: return ''
con = socket.create_connection(('127.0.0.1', 5554), timeout=10); con.settimeout(0.2)
def rd():
    try: return con.recv(65536).decode(errors='ignore')
    except Exception: return ''
def emu(c): con.sendall((c + '\n').encode()); time.sleep(.15); return rd()
time.sleep(.5); rd(); emu('auth ' + open(os.path.expanduser('~/.emulator_console_auth_token')).read().strip())
def move(name):
    t0 = time.time()
    for i, (x, y, z) in enumerate(M[name]):
        d = t0 + .02 * i - time.time()
        if d > 0: time.sleep(d)
        con.sendall(b'sensor set acceleration %.1f:%.1f:%.1f\n' % (x, y, z))
        if i % 50 == 0: rd()
    emu('sensor set acceleration 0:0:9.81')
key = lambda k: sh('input keyevent %s' % k)
near = lambda: emu('sensor set proximity 0'); far = lambda: emu('sensor set proximity 10')
log = lambda: sh('logcat -d -s ShomerLock:I')
def awake(): return 'mWakefulness=Awake' in sh('dumpsys power')
def lit(): return bool(re.search(r'mScreenState=ON|mState=ON|state ON', sh('dumpsys display | grep -m3 -E "mScreenState=|mState="')))
def wait(f, s):
    e = time.time() + s
    while time.time() < e:
        if f(): return True
        time.sleep(.15)
    return False
def off():
    if awake(): key('KEYCODE_SLEEP'); wait(lambda: not awake(), 4)
    time.sleep(3)
def ring():
    emu('gsm call ' + NUM); time.sleep(3.5); emu('gsm accept ' + NUM); key('KEYCODE_CALL'); return wait(lambda: 'mCallState=2' in sh('dumpsys telephony.registry'), 8)
def ear():   # in a call, at the ear: the screen must be dark while the phone is awake, or the case is not what it says
    ok = ring(); time.sleep(1.5); near(); dark = wait(lambda: not lit(), 6); time.sleep(1.5); return ok and dark and awake()
def down():
    far(); return wait(lit, 5)
def hang(): emu('gsm cancel ' + NUM); time.sleep(1.2)
def fired(): return bool(re.search(r'countdown start|countdown screen opened|notification countdown', log()))
def node(t):
    sh('uiautomator dump /sdcard/u.xml'); x = sh('cat /sdcard/u.xml')
    for n in re.findall(r'<node [^>]*>', x):
        if re.search(r' text="%s' % t, n): b = list(map(int, re.findall(r'\d+', re.search(r'bounds="([^"]*)"', n).group(1)))); return (b[0] + b[2]) // 2, (b[1] + b[3]) // 2
H = int(re.findall(r'x(\d+)', sh('wm size'))[-1])
def cancel():   # one tap, once Cancel can be seen
    wait(lambda: 'OPENED at' in log() or 'notification countdown start' in log(), 3); time.sleep(.8)
    if 'notification countdown start' in log() and 'countdown start (' not in log().replace('notification countdown start (', ''): xy = node('Cancel') or (540, H - 347)
    else: xy = (540, H - 347)
    sh('input swipe %d %d %d %d 110' % (*xy, *xy)); ok = wait(lambda: 'cancelled at' in log(), 2.5)
    if not ok:
        for _ in range(2):
            sh('input swipe %d %d %d %d 110' % (*xy, *xy))
            if wait(lambda: 'cancelled at' in log(), 1.5): break
        else: time.sleep(9)
    return ok and 'FIRE (lock)' not in log()
R = collections.OrderedDict(); T0 = time.time()
def case(name, want, steps, n):
    for i in range(n):
        if time.time() - T0 > 62 * 60: print('TIME UP before', name, i); return
        off(); far(); sh('logcat -c'); r = R.setdefault((name, want), [0, 0, 0, 0])   # tries, countdowns, first-tap cancels, not run
        ok = steps(i)
        if ok is False: r[3] += 1; print('NOT RUN |', name, i, '| lit', lit(), 'awake', awake(), flush=True)
        else:
            time.sleep(1.2); f = fired(); r[0] += 1; r[1] += f; c = ''
            if f: k = cancel(); r[2] += k; c = ' cancel on the first tap: %s' % k
            L = [re.sub(r'.*ShomerLock: ', '', l)[:70] for l in log().split('\n') if re.search('power|dark|FIRE|start|cancelled', l)]
            print('%s | %s #%d | countdown %s%s | %s' % ('ok ' if f == want else 'BAD', name, i, f, c, ' ; '.join(L[:9])), flush=True)
        emu('gsm cancel ' + NUM); far(); time.sleep(.6)
        if not awake(): key('KEYCODE_WAKEUP')
        sh('am force-stop com.google.android.dialer; am force-stop com.android.dialer'); key('KEYCODE_HOME'); time.sleep(1)
def seq(*f):
    def g(i):
        for x in f:
            if x(i) is False: return False
    return g
m = lambda k, n: (lambda i: move('%s%d' % (k, i % n))); z = lambda s: (lambda i: time.sleep(s)); press = lambda i: key(26); c = lambda f: (lambda i: f())
real = lambda i: move(('hard%d' if i % 2 else 'firm%d') % (i % 12))
def shade(i):
    key('KEYCODE_WAKEUP'); time.sleep(1.5)
    if not LOCK: sh('cmd statusbar expand-notifications'); time.sleep(1.5)
    xy = node('Need help'); 
    if not xy: return False
    sh('input tap %d %d' % xy); time.sleep(1)
print('locked phone' if LOCK else 'phone without a lock', '| call test:', flush=True)
case('call over, arm down, phone tossed on a bed', False, seq(c(ear), c(hang), c(down), m('toss', 5)), 5)
case('call over, arm down, lively hands', False, seq(c(ear), c(hang), c(down), m('hands', 5)), 5)
case('still in the call, arm down, lively hands', False, seq(c(ear), c(down), m('hands', 5)), 5)
case('talking on speaker, phone in the hand', False, seq(c(ring), m('talk', 5)), 5)
case('screen lit by itself, everyday movement', False, seq(lambda i: key('KEYCODE_WAKEUP'), lambda i: move((['bed0', 'pocket0', 'walk0', 'pocket1', 'bed1', 'pocket2', 'walk1', 'pocket3', 'bed2', 'bed3'])[i])), 10)
case('screen lit by itself, tossed on a bed (tries that set off 260)', False, seq(lambda i: key('KEYCODE_WAKEUP'), m('toss', 5)), 5)
case('one press by accident, phone still', False, seq(press, z(6.5)), 3)
case('one press by accident, phone moved about', False, seq(press, m('move', 6)), 6)
case('one tap on "Need help? Tap here"', True, shade, 3)
case('SOS: press + shake', True, seq(press, z(.4), real), 10)
case('SOS: right after a call, two presses + shake', True, seq(c(ear), c(hang), c(down), z(1), press, z(1.2), press, z(.4), real), 8)
case('SOS: in a call, phone still near, press + shake', True, seq(c(ear), press, z(.4), real), 6)
print('=== RESULT', 'locked' if LOCK else 'no lock')
for (n, w), (t, f, k, x) in R.items(): print('%-62s tries %2d | countdowns %2d | wanted %2d%s%s' % (n, t, f, t if w else 0, ' | stopped by the first tap %d of %d' % (k, f) if f else '', ' | not run %d' % x if x else ''))
