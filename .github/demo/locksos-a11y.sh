#!/usr/bin/env bash
# v455: "Volume SOS anywhere" (VolumeA11yService) on an Android 14 emulator. Service enabled with
# adb; 5 volume presses (hardware level, emulator console) with the phone locked, the screen off,
# and SHOMER in the background. Expect: 5 presses via a11y, one FIRE, the countdown, one SOS.
# (c) 2026 3Shamrocks Studio (Dave Markovich). All rights reserved.
set -x
OUT=locksos-out; mkdir -p $OUT/seg
APK=native/android/app/build/outputs/apk/debug/app-debug.apk
P=il.co.shomerapp; D=.github/demo; SVC=$P/$P.VolumeA11yService
reup(){ adb get-state 2>/dev/null | grep -q device && return; for k in 1 2 3; do adb kill-server; sleep 2; adb start-server; timeout 90 adb wait-for-device && adb get-state | grep -q device && return; done; }
adb wait-for-device
# root, so keys can be written to the input device itself (sendevent): that path goes through the
# accessibility key filter like a real button; `input keyevent` is injected after it.
adb root; sleep 5; adb wait-for-device; reup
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
echo "volume key device: $VOLDEV" | tee $OUT/voldev.txt
adb shell settings put system screen_off_timeout 1800000
adb install -r -g "$APK"; adb shell pm grant $P android.permission.POST_NOTIFICATIONS
adb shell locksettings set-pin 1234
py(){ timeout 150 python3 -u $D/locksos.py "$@" 2>&1 | grep -v "^sockets\|^pages\|devtools not ready" | tee -a $OUT/seg/$SEG.txt; }
unlock(){ adb shell input keyevent KEYCODE_WAKEUP; sleep 1; adb shell input swipe 540 1900 540 500 300; sleep 3; adb shell input text 1234; sleep 1; adb shell input keyevent 66; sleep 3; }
# one `input` call, five keys: separate calls take ~1.5 s each here (outside the 5 s window); the
# emulator console's "event send" never reached Android as volume keys (0 presses in two runs)
# five real presses ~180 ms apart on the input device (115 = KEY_VOLUMEUP, 114 = KEY_VOLUMEDOWN)
volN(){ local k=$1 n=$2; adb shell "for i in \$(seq 1 $n); do sendevent $VOLDEV 1 $k 1; sendevent $VOLDEV 0 0 0; sleep 0.06; sendevent $VOLDEV 1 $k 0; sendevent $VOLDEV 0 0 0; sleep 0.12; done"; }
vol5(){ if [ "$1" = 24 ]; then volN 115 5; else volN 114 5; fi; }
SEG=setup
adb shell am start -n $P/.MainActivity; for i in 1 2 3 4; do sleep 8; reup; done
py setup
adb logcat -c
adb shell settings put secure enabled_accessibility_services $SVC
adb shell settings put secure accessibility_enabled 1
sleep 8
adb shell settings get secure enabled_accessibility_services | tee -a $OUT/seg/setup.txt
adb shell dumpsys accessibility | grep -iE "VolumeA11y|Bound services|Enabled services" | head -6 | tee -a $OUT/seg/setup.txt
adb logcat -d -s ShomerVol:I | tee -a $OUT/seg/setup.txt
begin(){ reup; SEG=$1; echo "=== $1 ===" | tee -a $OUT/steps.log; timeout 60 python3 -u $D/locksos.py cancel >/dev/null 2>&1; adb shell am start -a android.intent.action.MAIN -c android.intent.category.HOME >/dev/null; sleep 17; py ensure; adb logcat -c; adb shell log -t ShomerVol "=== $1 ==="; }
end(){ sleep 1; adb logcat -d -s ShomerLock:I ShomerVol:I AndroidRuntime:E 2>/dev/null | grep -E "ShomerLock|ShomerVol|FATAL|AndroidRuntime" >> $OUT/seg/$SEG.txt; }

begin L_locked_screen_on
adb shell input keyevent KEYCODE_SLEEP; sleep 2; adb shell input keyevent KEYCODE_WAKEUP; sleep 3
vol5 25; sleep 3
adb exec-out screencap -p > $OUT/L-countdown.png; sleep 11; end

begin S_screen_off
adb shell input keyevent KEYCODE_SLEEP; sleep 4
vol5 24; sleep 3
adb exec-out screencap -p > $OUT/S-countdown.png; sleep 11; end

begin B_background_unlocked
adb shell locksettings clear --old 1234; adb shell input keyevent KEYCODE_WAKEUP; adb shell input keyevent 82; sleep 2   # unlocked for real: no PIN
adb shell am start -a android.settings.SETTINGS; sleep 3; adb shell dumpsys activity activities | grep -m1 -E "topResumedActivity|mResumedActivity" >> $OUT/seg/$SEG.txt
vol5 25; sleep 3
adb exec-out screencap -p > $OUT/B-countdown.png; sleep 11; end

adb shell locksettings set-pin 1234

begin M_mashing_30_locked
adb shell input keyevent KEYCODE_SLEEP; sleep 2; adb shell input keyevent KEYCODE_WAKEUP; sleep 3
volN 114 30; sleep 6
adb shell dumpsys media.audio_flinger 2>/dev/null | grep -c "Track" >> $OUT/seg/$SEG.txt; sleep 8; end

begin X_a11y_off_control
adb shell settings delete secure enabled_accessibility_services; adb shell settings put secure accessibility_enabled 0; sleep 5
adb shell input keyevent KEYCODE_SLEEP; sleep 4
vol5 24; sleep 14; adb shell input keyevent KEYCODE_WAKEUP; end

adb shell locksettings clear --old 1234 || true
python3 - $OUT <<'PY' | tee $OUT/RESULTS.txt
import os,re,sys
o=sys.argv[1]
def g(n): p=os.path.join(o,'seg',n+'.txt'); return open(p,encoding='utf-8',errors='ignore').read() if os.path.exists(p) else ''
c=lambda s,p: len(re.findall(p,s))
print('service:', ' / '.join(l.strip() for l in g('setup').splitlines() if 'VolumeA11y' in l or 'a11y service' in l)[:300])
for k,n in (('L_locked_screen_on','locked, screen on'),('S_screen_off','screen off'),('B_background_unlocked','unlocked, SHOMER in background')):
    s=g(k); ok=c(s,'via a11y')>=5 and c(s,'ShomerVol: FIRE via a11y')==1 and c(s,'countdown start')==1 and c(s,'ShomerLock: FIRE')==1 and c(s,'web took SOS')<=1
    print('%s  %s | keys seen by a11y %d, presses via a11y %d, vol FIRE %d, countdown %d, lock FIRE %d, web SOS %d'%('PASS' if ok else 'FAIL',n,c(s,'a11y key'),c(s,'press \\d/5 via a11y'),c(s,'FIRE via a11y'),c(s,'countdown start'),c(s,'ShomerLock: FIRE'),c(s,'web took SOS')))
s=g('M_mashing_30_locked'); okm=c(s,'ShomerVol: FIRE via a11y')==1 and c(s,'ShomerLock: FIRE')==1 and c(s,'countdown cancelled')==0
print('%s  30 presses, locked | keys %d, FIRE %d, ESCALATE %d, escalated %d, lock FIRE %d, cancelled %d'%('PASS' if okm else 'FAIL',c(s,'a11y key'),c(s,'ShomerVol: FIRE'),c(s,'ESCALATE'),c(s,'countdown escalated'),c(s,'ShomerLock: FIRE'),c(s,'countdown cancelled')))
s=g('X_a11y_off_control'); print('INFO  control, service OFF, screen off | presses %d, FIRE %d'%(c(s,'ShomerVol: press'),c(s,'ShomerVol: FIRE')))
for k in ('L_locked_screen_on','S_screen_off','B_background_unlocked','M_mashing_30_locked'):
    print('--',k); [print('  '+l[:140]) for l in g(k).splitlines() if 'Shomer' in l][:14]
PY
ls -la $OUT
