#!/usr/bin/env bash
# v461 / build 203: power + shake (screen off or locked). No SOS reaches anyone (triggerSOS stub).
# (based on the v459 play-safe script): the countdown cannot be missed in Mute, cancels from the lock screen, and its
# notification never loops. Android 14 emulator, keys written to the input device (sendevent, root).
# No SOS reaches anyone (triggerSOS stub). (c) 2026 3Shamrocks Studio (Dave Markovich). All rights reserved.
bash "$(dirname "$0")/netwall.sh" check || exit 1   # the live service is refused for the whole run
set -x
OUT=locksos-out; mkdir -p $OUT/seg $OUT/shots
APK=native/android/app/build/outputs/apk/debug/app-debug.apk
P=il.co.shomerapp; D=.github/demo
reup(){ adb get-state 2>/dev/null | grep -q device && return; for k in 1 2 3; do adb kill-server; sleep 2; adb start-server; timeout 90 adb wait-for-device && adb get-state | grep -q device && return; done; }
adb wait-for-device; adb root; sleep 5; adb wait-for-device; reup
adb shell "iptables -I OUTPUT ! -o lo -j REJECT; ip6tables -I OUTPUT ! -o lo -j REJECT"   # nothing leaves the emulator
adb shell getevent -pl 2>/dev/null > $OUT/getevent.txt
VOLDEV=$(python3 - $OUT/getevent.txt <<'PY'
import sys,re
dev=None
for l in open(sys.argv[1],errors='ignore'):
    m=re.match(r'add device \d+: (\S+)',l)
    if m: dev=m.group(1)
    if 'KEY_VOLUMEDOWN' in l and dev: print(dev); break
PY
)
adb shell settings put system screen_off_timeout 1800000
adb install -r -g "$APK"; adb shell pm grant $P android.permission.POST_NOTIFICATIONS
volMix(){ local n=$1; adb shell "for i in \$(seq 1 $n); do k=115; [ \$((i % 2)) -eq 0 ] && k=114; sendevent $VOLDEV 1 \$k 1; sendevent $VOLDEV 0 0 0; sleep 0.06; sendevent $VOLDEV 1 \$k 0; sendevent $VOLDEV 0 0 0; sleep 0.14; done"; }
py(){ timeout 150 python3 -u $D/locksos.py "$@" 2>&1 | grep -v "^sockets\|^pages\|devtools not ready" | tee -a $OUT/seg/$SEG.txt; }
dump(){ adb shell uiautomator dump /sdcard/ui.xml >/dev/null 2>&1; adb shell cat /sdcard/ui.xml > $OUT/ui-$1.xml; }
# centre of the first node with this text (optionally only in this package)
center(){ python3 - "$OUT/ui-$1.xml" "$2" "$3" <<'PY'
import re,sys
x=open(sys.argv[1],encoding='utf-8',errors='ignore').read(); pk=sys.argv[3] if len(sys.argv)>3 else ''
for m in re.finditer(r'<node [^>]*>',x):
    n=m.group(0); t=re.search(r' text="([^"]*)"',n); g=re.search(r' package="([^"]*)"',n)
    if t and re.fullmatch(sys.argv[2],t.group(1)) and (not pk or (g and g.group(1)==pk)):
        b=list(map(int,re.findall(r'\d+',re.search(r'bounds="([^"]*)"',n).group(1)))); print((b[0]+b[2])//2,(b[1]+b[3])//2); break
PY
}
lockphone(){ adb shell input keyevent KEYCODE_SLEEP; sleep 2; adb shell input keyevent KEYCODE_WAKEUP; sleep 3; }
# any app language: the app may switch it back to its own (the web layer sends it)
entry(){ echo 'צריכים עזרה\? הקישו כאן|Need help\? Tap here|تحتاجون مساعدة؟ انقروا هنا'; }
cancelText(){ echo "ביטול, אני בסדר|Cancel, I.m OK|إلغاء، أنا بخير"; }
evidence(){ adb shell dumpsys audio > $OUT/audio-$SEG.txt; adb shell dumpsys vibrator_manager > $OUT/vib-$SEG.txt
  echo "[$SEG] alarm-usage players started: $(grep -cE 'usage=USAGE_ALARM' $OUT/audio-$SEG.txt)" | tee -a $OUT/seg/$SEG.txt
  echo "[$SEG] alarm-usage vibrations: $(grep -ciE 'usage[=: ]*(ALARM|USAGE_ALARM)' $OUT/vib-$SEG.txt)" | tee -a $OUT/seg/$SEG.txt
  echo "[$SEG] ringer mode: $(grep -m2 -iE 'mode \((internal|external)\)|ringer.?mode' $OUT/audio-$SEG.txt | tr -s ' ' | tr '\n' ' ')" | tee -a $OUT/seg/$SEG.txt
  echo "[$SEG] keyguard: $(adb shell dumpsys window | grep -m1 -oE 'isKeyguardShowing=[a-z]+|mKeyguardShowing=[a-z]+')" | tee -a $OUT/seg/$SEG.txt
  echo "[$SEG] top: $(adb shell dumpsys activity activities | grep -m1 -oE 'topResumedActivity=[^ ]+ [^ ]+ [^ ]+')" | tee -a $OUT/seg/$SEG.txt; }
notifs(){ adb shell dumpsys notification --noredact > $OUT/notif-$SEG-$1.txt
  echo "[$SEG] $1: permanent entry (id=2) $(grep -cF 'pkg=il.co.shomerapp user=UserHandle{0} id=2 ' $OUT/notif-$SEG-$1.txt), countdown (id=12) $(grep -cF 'pkg=il.co.shomerapp user=UserHandle{0} id=12 ' $OUT/notif-$SEG-$1.txt)" | tee -a $OUT/seg/$SEG.txt; }
begin(){ reup; SEG=$1; echo "=== $1 ===" | tee -a $OUT/steps.log; timeout 60 python3 -u $D/locksos.py cancel >/dev/null 2>&1; adb shell am start -a android.intent.action.MAIN -c android.intent.category.HOME >/dev/null 2>&1; sleep 3; py ensure; adb logcat -c; adb shell log -t ShomerLock "=== $1 ==="; }
end(){ sleep 1; adb logcat -d -s ShomerLock:I | grep ShomerLock | cut -c1-200 | sed "s/^/LOG $SEG /"; adb logcat -d -s ShomerLock:I ShomerVol:I AndroidRuntime:E 2>/dev/null | grep -E "ShomerLock|ShomerVol|FATAL|AndroidRuntime" >> $OUT/seg/$SEG.txt; }
tapEntry(){ dump $SEG-lock; XY=$(center $SEG-lock "$(entry $1)"); echo "[$SEG] entry at: $XY" | tee -a $OUT/seg/$SEG.txt; [ -n "$XY" ] && adb shell input tap $XY; }
# uiautomator never sees the countdown (its animations never let the screen go idle), so Cancel is
# tapped where the gold pill always is: centred, 347 px above the bottom (1080 wide, 420 dpi)
scrH(){ adb shell wm size | grep -oE '[0-9]+x[0-9]+' | tail -1 | cut -dx -f2; }
tapCancel(){ local y=$(( $(scrH) - 347 )); echo "[$SEG] cancel tapped at: 540 $y" | tee -a $OUT/seg/$SEG.txt; adb shell input tap 540 $y; }

SEG=setup
adb shell dumpsys deviceidle whitelist +$P | tee -a $OUT/seg/setup.txt
adb shell am start -n $P/.MainActivity; for i in 1 2 3 4; do sleep 8; reup; done
py setup
py lang en
adb shell locksettings set-pin 1234
screenOn(){ adb shell dumpsys power | grep -m1 -oE 'mWakefulness=[A-Za-z]+'; }
off(){ [ "$(screenOn)" = "mWakefulness=Awake" ] && adb shell input keyevent 26; sleep 6; echo "[$SEG] before: $(screenOn)" | tee -a $OUT/seg/$SEG.txt; }
press(){ adb shell input keyevent 26; }
shk(){ python3 -u $D/shake.py ${1:-1.6} ${2:-shake} >> $OUT/seg/$SEG.txt 2>&1; }
shot(){ adb exec-out screencap -p > $OUT/shots/$1.png; }
stamp(){ adb logcat -d -v epoch -s ShomerLock:I | grep -E "power|countdown|FIRE|notification countdown|web took" > $OUT/seg/$SEG-times.txt; }

waitlog(){ for k in $(seq 1 20); do adb logcat -d -s ShomerLock:I | grep -q "$1" && return 0; sleep 0.5; done; return 1; }
dumpTry(){ for k in 1 2 3 4; do dump $1; grep -q 'text="' $OUT/ui-$1.xml && return 0; sleep 1; done; }
[ -n "$LOSE" ] && py lose; sleep ${SETTLE:-0}   # time for the test sign-up to reach the disk
# 206: after an app update, without opening SHOMER, power + shake must still work
SEG=U1_update_no_open; echo "=== $SEG ===" | tee -a $OUT/steps.log
adb shell am start -a android.intent.action.MAIN -c android.intent.category.HOME >/dev/null 2>&1; sleep 2
adb logcat -c; adb install -r "$APK" 2>&1 | tail -1 | tee -a $OUT/seg/$SEG.txt; sleep 10
echo "[$SEG] ShakeService after update: $(adb shell dumpsys activity services $P | grep -c 'ShakeService')" | tee -a $OUT/seg/$SEG.txt
off; press; sleep 0.8; shk 2.0; waitlog "countdown start"; sleep 1; shot u1-after-update
timeout 60 python3 -u $D/locksos.py cancel >/dev/null 2>&1; sleep 2; end

begin P1_off_press_shake_cancel
off; press; sleep 0.8; shk 2.0; waitlog "countdown start"; sleep 1; shot p1-alert
# 207: the full-screen intent opens the countdown screen by itself; Cancel is tapped first (the slow dumpsys
# evidence used to eat the whole 10 s countdown before the tap), evidence after
waitlog "handed to the screen"; sleep 1; shot p1-screen; tapCancel; waitlog "cancelled at" || { sleep 1; tapCancel; }; evidence; stamp; sleep 2; notifs after; end

# 207: the owner's real use: lock the phone, then ~0.9 s later ONE press + shake (the lock press used to block it for 2 s)
begin L1_lock_then_quick_press_shake
# start from screen on with no window open (the wake press's 5 s window has closed), then lock and, ~0.9 s
# later, one press; both keys sent from ONE device shell so the gap is not stretched by adb round trips
off; press; sleep 6.5; echo "[$SEG] before: $(screenOn)" | tee -a $OUT/seg/$SEG.txt
adb shell "input keyevent 26; log -t ShomerLock 'L1 key: lock'; sleep 0.9; input keyevent 26; log -t ShomerLock 'L1 key: wake'"
sleep 0.4; shk 2.0; waitlog "countdown start"; sleep 1; shot l1-after
adb logcat -d -v epoch -s ShomerLock:I | grep -E "L1 key|power press|power window|FIRE|countdown start" > $OUT/seg/$SEG-times.txt
timeout 60 python3 -u $D/locksos.py cancel >/dev/null 2>&1; sleep 2; end

begin P7_notification_cancel_action
off; press; sleep 0.8; shk 2.0; waitlog "countdown start"; sleep 0.5
shot p7-before; read BX BY CX CY <<< "$(python3 $D/notifpos.py $OUT/shots/p7-before.png)"
adb shell input tap $CX $CY; sleep 1.2; shot p7-actions   # the chevron expands it: the actions show
read AX AY <<< "$(python3 $D/notifpos.py $OUT/shots/p7-actions.png action)"; echo "[$SEG] notification cancel action at: $AX $AY" | tee -a $OUT/seg/$SEG.txt
adb shell input tap $AX $AY; sleep 3; adb shell cmd statusbar collapse; notifs after; end

begin P2_shake_alone
off; shk 1.6; sleep 4; end
begin P3_power_alone
off; press; sleep 7; end
begin P4_power_then_walking
off; press; sleep 0.3; shk 5 walk; sleep 2; end
begin P5_power_then_running
off; press; sleep 0.3; shk 5 run; sleep 2; end
begin P6_three_presses_shake
off; adb shell input keyevent 26 26 26; sleep 0.3; shk 1.6; sleep 4; end

adb shell locksettings clear --old 1234 || true
python3 - $OUT <<'PY' | tee $OUT/RESULTS.txt
import os,re,sys
o=sys.argv[1]
def g(n): p=os.path.join(o,'seg',n+'.txt'); return open(p,encoding='utf-8',errors='ignore').read() if os.path.exists(p) else ''
c=lambda s,p: len(re.findall(p,s))
s=g('U1_update_no_open'); ok=('service restart after android.intent.action.MY_PACKAGE_REPLACED' in s) and ('power + shake: FIRE' in s)
print('%s  U1 after an app update, app not opened: 1 press + shake -> countdown | %s'%('PASS' if ok else 'FAIL',re.findall(r'ShakeService after update: \d+|service restart after \S+|power press[^\n]*|power \+ shake[^\n]*|countdown start[^\n]*',s)))
s=g('P1_off_press_shake_cancel'); t=g('P1_off_press_shake_cancel-times')
def ts(p):
    m=re.search(r'^\s*([\d.]+).*'+p,t,re.M); return float(m.group(1)) if m else None
f=ts('power \\+ shake: FIRE'); a=ts('countdown start') or ts('notification countdown start')
lat=round(a-f,3) if f and a else None
how='screen' if 'countdown screen opened' in s else 'notification' if 'notification countdown start' in s else 'none'
ok=c(s,'window open \\d s')>=1 and c(s,'power \\+ shake: FIRE')==1 and lat is not None and lat<1.0 and c(s,'cancelled at \\d+ ms, nothing sent')==1 and 'web took SOS' not in s
print('%s  P1 screen off, 1 press + shake -> countdown (%s) %ss after the trigger, Cancel sends nothing | %s'%('PASS' if ok else 'FAIL',how,lat,re.findall(r'before: \S+|power press[^\n]*|power \+ shake[^\n]*|notification countdown[^\n]*|countdown start[^\n]*|countdown over the lock screen: \w+|notification body at: [^\n]*|cancelled at \d+ ms[^\n]*|alarm-usage players started: \d+',s)))
s=g('L1_lock_then_quick_press_shake'); t=g('L1_lock_then_quick_press_shake-times')
def tt(p):
    m=re.findall(r'^\s*([\d.]+).*'+p,t,re.M); return [float(x) for x in m]
kl,kw=tt('L1 key: lock'),tt('L1 key: wake'); k0=kl[0]-1.5 if kl else 9e18
doff=[x for x in tt('power press, screen off') if x>k0]; don=[x for x in tt('power press, screen on: window open') if doff and x>doff[0]]
fire=[x for x in tt('power \\+ shake: FIRE') if don and x>don[0]]
kgap=round(kw[0]-kl[0],3) if kl and kw else None
dgap=round(don[0]-doff[0],3) if doff and don else None
ok=dgap is not None and dgap<2.0 and len(fire)==1 and c(s,'countdown start')>=1
print('%s  L1 lock, then 1 press %ss later (keys; display changes %ss apart) + shake -> countdown | %s'%('PASS' if ok else 'FAIL',kgap,dgap,re.findall(r'before: [^\n]*|power press[^\n]*|power \+ shake[^\n]*|countdown start[^\n]*',s)))
s=g('P7_notification_cancel_action'); ok=c(s,'power \\+ shake: FIRE')==1 and c(s,'notification countdown cancelled at \\d+ ms, nothing sent')==1 and 'web took SOS' not in s
print('%s  P7 "Cancel, I\'m OK" action on the countdown notification | %s'%('PASS' if ok else 'FAIL',re.findall(r'notification cancel action at: [^\n]*|notification countdown[^\n]*',s)))
for n,lbl in (('P2_shake_alone','shake alone'),('P3_power_alone','power alone'),('P4_power_then_walking','power, then walking'),('P5_power_then_running','power, then running'),('P6_three_presses_shake','3 quick presses + shake')):
    s=g(n); ok=c(s,'FIRE')==0 and c(s,'countdown start')==0 and c(s,'notification countdown start')==0
    print('%s  %s -> nothing | %s'%('PASS' if ok else 'FAIL',lbl,re.findall(r'before: \S+|power press[^\n]*|power window closed[^\n]*|power \+ shake[^\n]*|shake peaks sent \d+',s)))
PY
