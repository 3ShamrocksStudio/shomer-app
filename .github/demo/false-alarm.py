"""Cases for false-alarm.sh on a simulated phone: a real call on its own modem (nobody is dialled outside it), its ear sensor
near / far, and movements from moves.txt played into its motion sensor. moves.txt is made-up physics (tests/FalseAlarmSim.java):
toss and hands are the tries that DID set off build 260's rule; the others are the first ones drawn, not picked.
(c) 2026 3Shamrocks Studio (Dave Markovich). All rights reserved."""
import base64, io, os, re, socket, subprocess, sys, time, collections
from PIL import Image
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
CUT = float(os.environ.get('CUT', '9'))   # stop a movement early, so that there is time left to press Cancel in the countdown
def move(name):
    t0 = time.time()
    for i, (x, y, z) in enumerate(M[name]):
        if i > 50 * CUT and re.match('keep|three|live|hard|firm', name): break
        d = t0 + .02 * i - time.time()
        if d > 0: time.sleep(d)
        con.sendall(b'sensor set acceleration %.1f:%.1f:%.1f\n' % (x, y, z))
        if i % 50 == 0: rd()
    emu('sensor set acceleration 0:0:9.81')
key = lambda k: sh('input keyevent %s' % k)
near = lambda: emu('sensor set proximity 0'); far = lambda: emu('sensor set proximity 10')
log = lambda: sh('logcat -d -s ShomerLock:I')
def awake(): return 'mWakefulness=Awake' in sh('dumpsys power')
def disp(): return ' '.join(sh('dumpsys display | grep -oE "(mScreenState|mState|mGlobalDisplayState)=[A-Z]+"').split())
def lit(): return '=OFF' not in disp()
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
DIAG = []; ONLY = os.environ.get('ONLY', '')
def hold(on): sh('am broadcast -a test.EAR --ez on %s' % ('true' if on else 'false'))
def ear():   # in a call, at the ear: the screen must be dark while the phone is awake, or the case is not what it says
    emu('sensor set acceleration 0:9.5:2.4'); ok = ring(); time.sleep(1.5); hold(True); near(); dark = wait(lambda: not lit(), 6); time.sleep(1.5); up = awake()
    if not DIAG or not (ok and dark and up):
        DIAG.append(1)
        if len(DIAG) < 4: print('  call check: active', ok, 'dark', dark, 'awake', up, '|', disp(), '|', sh('dumpsys power | grep -iE "proximity"')[:500].replace('\n', ' ; '), '|', sh('dumpsys telecom | grep -iE "audio.?route|mRoute|current.?state" | tail -4')[:400].replace('\n', ' ; '), '|', sh('dumpsys window | grep -m1 mCurrentFocus').strip(), '|', sh('dumpsys sensorservice | grep -i proxim')[:400].replace('\n', ' ; '), flush=True)
    return ok and dark and up
def down():
    far(); return wait(lit, 5)
def hang(): emu('gsm cancel ' + NUM); hold(False); time.sleep(1.2)
def fired(): return bool(re.search(r'countdown start|countdown screen opened|notification countdown', log()))
def node(t):
    sh('uiautomator dump /sdcard/u.xml'); x = sh('cat /sdcard/u.xml')
    for n in re.findall(r'<node [^>]*>', x):
        if re.search(r' text="%s' % t, n): b = list(map(int, re.findall(r'\d+', re.search(r'bounds="([^"]*)"', n).group(1)))); return (b[0] + b[2]) // 2, (b[1] + b[3]) // 2
def spot():   # where Cancel really is now: the phone may have turned sideways while it was shaken
    a = re.findall(r'CANCEL AT (\d+) (\d+) size (\S+) window (\S+)', log())
    if a: SEEN.add(a[-1][3]); return int(a[-1][0]), int(a[-1][1])
    if 'handed to the screen' in log() or 'notification countdown start' not in log(): return None
    return heads()
PIC = []; MISS = []; SIDE = []
def shot(tag):   # a small picture in the log, twice, so that the place of the tap can be checked by eye
    if len(PIC) < 3: PIC.append(1); im = Image.open('/tmp/s.png').convert('RGB').crop((0, 0, 1080, 1100)).resize((432, 440)); b = io.BytesIO(); im.save(b, 'JPEG', quality=50); print('PIC', tag, base64.b64encode(b.getvalue()).decode(), flush=True)
def heads():   # the banner of the countdown on an unlocked phone: "Cancel, I'm OK" is the first button under the red SOS mark
    open('/tmp/s.png', 'wb').write(subprocess.run(['adb', 'exec-out', 'screencap', '-p'], capture_output=True).stdout)
    im = Image.open('/tmp/s.png').convert('RGB'); red = None
    for y in range(40, min(1500, im.size[1]), 3):
        rx = [x for x in range(50, im.size[0] // 2, 4) if (lambda c: c[0] > 200 and c[1] < 70 and c[2] < 90)(im.getpixel((x, y)))]
        if rx: red = y; break
    if red is None and len(MISS) < 6:
        MISS.append(1); b = io.BytesIO(); f = im.resize((im.size[0] // 3, im.size[1] // 3)); f.save(b, 'JPEG', quality=45); print('PIC no-banner', base64.b64encode(b.getvalue()).decode())
        print('   no banner | %s | %s | %s | posted %s' % (im.size, disp(), sh('dumpsys window | grep -E "mCurrentFocus|isKeyguardShowing=|mDreaming"').split(), sh('dumpsys notification --noredact | grep -E "NotificationRecord.*shomer" | cut -c1-170')), [l[-90:] for l in log().split('\n')[-9:]], sh('logcat -d | grep -iE "headsup|HeadsUp|FullScreenIntent|NotifInterrupt" | tail -8')[-900:], flush=True)
    if red and im.size[0] > im.size[1]: SIDE.append(1)
    return (rx[len(rx) // 2] + 230, red + 189) if red else None
SEEN = set()
def cancel():   # one tap on Cancel, 0.8 s after it can be seen
    far()   # to press Cancel the hand takes the phone off the ear
    wait(lambda: 'OPENED at' in log() or 'notification countdown start' in log(), 3); time.sleep(.8); ok = None
    for k in range(3):
        xy = spot()
        if not xy: print('   Cancel not found', sh('dumpsys window | grep -m1 mCurrentFocus').strip(), flush=True); continue
        sh('input swipe %d %d %d %d 110' % (*xy, *xy)); hit = wait(lambda: 'cancelled at' in log(), 2)
        if ok is None: ok = hit
        if hit: break
        if 'CANCEL AT' not in log(): shot('after a tap at %s,%s that did not cancel' % xy)
    if 'cancelled at' not in log(): time.sleep(9)
    if 'FIRE (lock)' in log():   # it reached the stub: stop the siren so that the next case starts clean
        for k in range(4):
            o = subprocess.run(['timeout', '60', 'python3', '-u', os.path.join(os.path.dirname(__file__), 'locksos.py'), 'stop'], capture_output=True, text=True).stdout
            if 'stopped' in o: break
        print('   ran out, siren stopped:', o.strip()[-60:], flush=True)
    return bool(ok)
R = collections.OrderedDict(); T0 = time.time()
def case(name, want, steps, n):
    if ONLY and not re.search(ONLY, name): return
    for i in range(n):
        if time.time() - T0 > 62 * 60: print('TIME UP before', name, i); return
        emu('sensor set acceleration 0:9.8:0.5'); time.sleep(1); off(); far(); sh('logcat -c'); r = R.setdefault((name, want), [0, 0, 0, 0])   # tries, countdowns, first-tap cancels, not run
        ok = steps(i)
        if ok is False: r[3] += 1; print('NOT RUN |', name, i, '| lit', lit(), 'awake', awake(), flush=True)
        else:
            time.sleep(1.2); f = fired(); r[0] += 1; r[1] += f; c = ''
            if f: k = cancel(); r[2] += k; c = ' cancel on the first tap: %s' % k
            L = [re.sub(r'.*ShomerLock: ', '', l)[:70] for l in log().split('\n') if re.search('power|dark|FIRE|start|cancelled', l)]
            tl = re.findall(r'TOUCH action 0 .*|CANCEL AT .*', log()) if f and not k else []
            for q in tl[:6]: print('   ', q)
            print('%s | %s #%d | countdown %s%s | %s' % ('ok ' if f == want else 'BAD', name, i, f, c, ' ; '.join(L[:9])), flush=True)
        emu('gsm cancel ' + NUM); hold(False); far(); time.sleep(.6)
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
# ── 29 Dec: 264 against no-false-alarm-1229 (NEW=1). "picked" = tries that set off 264's rule in the model ──
NEW = os.environ.get('NEW') == '1'
def pyd(*a): return subprocess.run(['timeout', '100', 'python3', '-u', os.path.join(os.path.dirname(__file__), 'locksos.py'), *a], capture_output=True, text=True).stdout.strip()[-160:]
def note(t): return lambda i: (time.sleep(1.5), print('   banner "Need help? Tap SOS":', 'shown' if 'reveal posted' in log() else 'not shown', '| app opened instead' if 'SHOMER opened' in log() else '', flush=True))[0]
def use(i): key('KEYCODE_WAKEUP'); time.sleep(11)
def tapon(t, used=False):
    def g(i):
        key('KEYCODE_WAKEUP'); time.sleep(1.5)
        if sys.argv[1] == 'no' or used: time.sleep(1); sh('wm dismiss-keyguard' if used else 'true'); time.sleep(5); sh('cmd statusbar expand-notifications'); time.sleep(1.5)
        xy = node('Need help')
        if t == 'SOS' and not node('SOS"'):
            if not xy: return False
            sh('input swipe %d %d %d %d 300' % (xy[0], xy[1], xy[0], xy[1] + 500)); time.sleep(1.2)
        xy = node('SOS"') if t == 'SOS' else xy
        if not xy: return False
        sh('input tap %d %d' % xy); time.sleep(1.5)
        print('   tap at', xy, '| locked', 'isKeyguardShowing=true' in sh('dumpsys window'), '|', re.findall(r'mCurrentFocus=.*', sh('dumpsys window'))[:1], flush=True)
    return g
def practised(on):
    def g(i):
        if i == 0: key('KEYCODE_WAKEUP'); print('  ', pyd('practised' if on else 'never'), flush=True); key('KEYCODE_HOME'); off()
    return g
def cases29():
    case('A screen lit by itself, tossed on a bed (picked)', False, seq(lambda i: key('KEYCODE_WAKEUP'), m('ltoss', 5), note('')), 5)
    case('A pressed, dropped on the floor (picked)', False, seq(press, z(.4), m('drop', 5), note('')), 5)
    case('A pressed, lively hands (picked)', False, seq(press, z(.4), m('live', 5), note('')), 5)
    case('A pressed, dropped on the floor (as drawn)', False, seq(press, z(.4), m('dropany', 6)), 6)
    case('A pressed, lively hands (as drawn)', False, seq(press, z(.4), m('liveany', 6)), 6)
    case('A SOS: press + shake until the countdown', True, seq(press, z(.4), m('keep', 12)), 12)
    case('SOS: press + shake', True, seq(press, z(.4), real), 12)
    case('A SOS: press + three hard shakes, then stop', True, seq(press, z(.4), m('three', 4), note('')), 4)
    case('A shaken hard with no press, phone in use', False, seq(use, m('keep', 3), note('')), 3)
    if sys.argv[1] != 'no': case('A shaken hard with no press, locked', False, seq(m('keep', 3), note('')), 2)
    case('A one tap on "Need help? Tap here", ' + ('lock screen' if sys.argv[1] != 'no' else 'phone in use'), sys.argv[1] != 'no' or not NEW, seq(tapon('body'), note('')), 4)
    if sys.argv[1] == 'swipe': case('A one tap on "Need help? Tap here", opened and in use', not NEW, seq(tapon('body', True), note('')), 4)
    case('A one tap on SOS in that notice', True, tapon('SOS'), 3)
    case('A never practised: press + shake', not NEW, seq(practised(False), press, z(.4), m('keep', 12)), 4)
    case('A practised: press + shake', True, seq(practised(True), press, z(.4), m('keep', 12)), 3)
print('locked phone' if LOCK else 'phone without a lock', '| call test:', flush=True)
case('call over, arm down, phone tossed on a bed', False, seq(c(ear), c(hang), c(down), m('toss', 5)), 10)
case('call over, arm down, lively hands', False, seq(c(ear), c(hang), c(down), m('hands', 5)), 10)
case('still in the call, arm down, lively hands', False, seq(c(ear), c(down), m('hands', 5)), 5)
case('talking on speaker, phone in the hand', False, seq(c(ring), m('talk', 5)), 5)
case('screen lit by itself, everyday movement', False, seq(lambda i: key('KEYCODE_WAKEUP'), lambda i: move((['bed0', 'pocket0', 'walk0', 'pocket1', 'bed1', 'pocket2', 'walk1', 'pocket3', 'bed2', 'bed3'])[i])), 10)
case('screen lit by itself, tossed on a bed (tries that set off 260)', False, seq(lambda i: key('KEYCODE_WAKEUP'), m('toss', 5)), 5)
case('one press by accident, phone still', False, seq(press, z(6.5)), 3)
case('one press by accident, phone moved about', False, seq(press, m('move', 6)), 6)
case('one tap on "Need help? Tap here"', True, shade, 3)
case('SOS: press + shake', True, seq(press, z(.4), real), 10)
case('SOS: right after a call, two presses + shake', True, seq(c(ear), c(hang), c(down), z(1), press, z(1.2), press, z(.4), real), 12)
case('SOS: in a call, phone still near, press + shake', True, seq(c(ear), press, z(.4), real), 12)
case('SOS: phone turned sideways after a call, two presses + shake', True, seq(c(ear), c(hang), c(down), z(1), press, z(1.2), press, z(.4), lambda i: move(('hard5', 'firm8', 'hard9')[i % 3])), 9)
cases29()
print('banner sideways', len(SIDE)); print('countdown window sizes seen', SEEN); print('=== RESULT', 'locked' if LOCK else 'no lock')
for (n, w), (t, f, k, x) in R.items(): print('%-62s tries %2d | countdowns %2d | wanted %2d%s%s' % (n, t, f, t if w else 0, ' | stopped by the first tap %d of %d' % (k, f) if f else '', ' | not run %d' % x if x else ''))
