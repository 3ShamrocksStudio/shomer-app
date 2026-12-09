"""v454 lock-screen SOS emulator test: PASS/FAIL per test from the segment logs (locksos.sh).
(c) 2026 3Shamrocks Studio (Dave Markovich). All rights reserved."""
import os, re, sys
out = sys.argv[1]
def seg(n):
    p = os.path.join(out, 'seg', n + '.txt')
    return open(p, encoding='utf-8', errors='ignore').read() if os.path.exists(p) else ''
def c(s, pat): return len(re.findall(pat, s))
def hits(s):   # SOS handed to the web layer and accepted (native log, survives a page reload)
    return c(s, r'web took SOS')
crash = lambda s: c(s, r'FATAL EXCEPTION.*|AndroidRuntime.*il\.co\.shomerapp')
R = []
def rep(name, ok, ev): R.append(('PASS' if ok else 'FAIL', name, ev))

s = seg('T0_notification'); xy = re.search(r'SOS action \(.*?\) at: (\d+ \d+)', s)
rep('T0 SOS action on the lock screen', bool(xy) and 'guard notification present: 1' in s, 'action at %s; guard channel lines %d' % (xy.group(1) if xy else '-', c(s, 'shomer_guard')))
for L in ('he', 'ar', 'en'):
    s = seg('i_lang_' + L); a = re.search(r'SOS action \((.*?)\) at: (\d+ \d+)', s); k = re.search(r'countdown cancel label \((.*?)\) at: (\d+ \d+)', s)
    rep('(i) %s: lock-screen action + countdown text' % L, bool(a) and bool(k) and c(s, 'countdown cancelled') == 1 and c(s, 'FIRE') == 0,
        'action "%s" %s; cancel "%s" %s; cancelled %d, FIRE %d' % (a.group(1) if a else '?', 'found' if a else 'NOT found', k.group(1) if k else '?', 'found' if k else 'NOT found', c(s, 'countdown cancelled'), c(s, 'FIRE')))
s = seg('b_cancel_4900ms'); m = re.search(r'countdown cancelled at (\d+) ms', s)
rep('(b) Cancel late in the countdown: no SOS', bool(m) and c(s, 'FIRE') == 0 and hits(s) == 0,
    'cancelled at %s ms, FIRE %d, web SOS %d' % (m.group(1) if m else '?', c(s, 'FIRE'), hits(s)))
s = seg('a_ten_taps')
rep('(a) 10 rapid taps: 1 countdown, <=1 SOS', c(s, 'countdown start') == 1 and c(s, 'ShomerLock.*FIRE') <= 1 and hits(s) <= 1,
    'countdown start %d, ignored taps %d, FIRE %d, web SOS %d' % (c(s, 'countdown start'), c(s, 'tap ignored'), c(s, 'ShomerLock.*FIRE'), hits(s)))
for k, n in (('c1_screen_off', 'screen off'), ('c2_other_app', 'other app opened'), ('c3_incoming_call', 'incoming call')):
    s = seg(k)
    rep('(c) %s mid-countdown: completes once or cancels, never twice' % n, c(s, 'countdown start') == 1 and c(s, 'ShomerLock.*FIRE') <= 1 and hits(s) <= 1 and not crash(s),
        'start %d, done %d, cancelled %d, FIRE %d, web SOS %d' % (c(s, 'countdown start'), c(s, 'countdown done'), c(s, 'countdown cancelled'), c(s, 'ShomerLock.*FIRE'), hits(s)))
s1, s2, s3 = seg('d1_running_60s'), seg('d2_walking_30s'), seg('d3_shaking_55s')
rep('(d) running 60 s / walking 30 s: no reveal, no SOS', c(s1 + s2, 'reveal posted') == 0 and c(s1 + s2, 'FIRE|countdown start') == 0,
    'running: detections %d reveals %d; walking: detections %d reveals %d' % (c(s1, 'shake detected'), c(s1, 'reveal posted'), c(s2, 'shake detected'), c(s2, 'reveal posted')))
rep('(d) shaking 55 s: exactly 1 reveal (rate limit 60 s), no SOS', 1 >= c(s3, 'reveal posted') >= 1 and c(s3, 'FIRE|countdown start') == 0 and hits(s3) == 0,
    'detections %d, reveals %d, rate-limited %d, FIRE %d, web SOS %d' % (c(s3, 'shake detected'), c(s3, 'reveal posted'), c(s3, 'rate-limited'), c(s3, 'FIRE'), hits(s3)))
s = seg('g_battery_saver')
rep('(g) battery saver: still fires once', c(s, 'ShomerLock.*FIRE') == 1 and hits(s) == 1, 'FIRE %d, web SOS %d' % (c(s, 'ShomerLock.*FIRE'), hits(s)))
s = seg('j_volume_5')
rep('(j) volume 5 presses, app open: fires once', c(s, 'ShomerVol.*FIRE') == 1 and hits(s) == 1, 'presses logged %d, FIRE %d, web SOS %d' % (c(s, 'ShomerVol.*press'), c(s, 'ShomerVol.*FIRE'), hits(s)))
s = seg('e1_doze'); rep('(e) Doze (force-idle): button stays', 'guard notification present: 1' in s or re.search(r'present: [1-9]', s) is not None, re.findall(r'present: \d+', s))
s = seg('e2_process_killed'); m = re.search(r'back after ~(\d+) s', s)
rep('(e) process killed: button comes back', bool(m), 'back after ~%s s' % (m.group(1) if m else 'NEVER (120 s)'))
s = seg('e3_reboot'); pr = re.findall(r'present: (\d+)', s)
rep('(e) reboot: button back after the first unlock', len(pr) == 2 and int(pr[1]) > 0, 'before unlock %s, after unlock %s' % tuple((pr + ['?', '?'])[:2]))
s = seg('f_no_notif_permission'); m = re.search(r'notif=(\w+) practice_perm_box_visible=(\w+).*settings_row="([^"]*)"', s)
rep('(f) notifications denied: in-app prompt', bool(m) and m.group(1) == 'false' and m.group(2) == 'true' and 'permission' in m.group(3).lower(),
    m.group(0)[:220] if m else 'no answer')
s = seg('h_airplane'); st = re.findall(r'sosPhase=(\w+).*?online=(\w+) queued=(\w+)', s)
rep('(h) airplane mode: SOS path runs offline, no crash', bool(st) and st[0][0] != 'idle' and not crash(s),
    'states %s, crashes %d' % (st, crash(s)))
for r in R: print('%s  %s  | %s' % r)
print('%d/%d passed' % (sum(1 for r in R if r[0] == 'PASS'), len(R)))
