#!/usr/bin/env bash
# v454: retry of the emulator gaps (a, c screen off, c call, g, j) on a fresh emulator, app data
# wiped (pm clear) before every test. Countdown = cancel window, 10 s. One try each.
# (c) 2026 3Shamrocks Studio (Dave Markovich). All rights reserved.
bash "$(dirname "$0")/netwall.sh" check || exit 1   # the live service is refused for the whole run
set -x
OUT=locksos-out; mkdir -p $OUT/seg
APK=native/android/app/build/outputs/apk/debug/app-debug.apk
P=il.co.shomerapp; D=.github/demo
reup(){ adb get-state 2>/dev/null | grep -q device && return; for k in 1 2 3; do adb kill-server; sleep 2; adb start-server; timeout 90 adb wait-for-device && adb get-state | grep -q device && return; done; }
adb wait-for-device; adb shell settings put system screen_off_timeout 1800000
adb install -r -g "$APK"
adb shell locksettings set-pin 1234
py(){ timeout 150 python3 -u $D/locksos.py "$@" 2>&1 | grep -v "^sockets\|^pages\|devtools not ready" | tee -a $OUT/seg/$SEG.txt; }
fresh(){ reup; SEG=$1; echo "=== $1 ===" | tee -a $OUT/steps.log
  adb shell input keyevent KEYCODE_WAKEUP; adb shell input swipe 540 1900 540 500 300; adb shell input text 1234; adb shell input keyevent 66; sleep 2
  adb shell pm clear $P; adb shell pm grant $P android.permission.POST_NOTIFICATIONS
  adb shell am start -n $P/.MainActivity; for i in 1 2 3 4; do sleep 8; reup; done
  py setup; sleep 6; adb logcat -c; adb shell log -t ShomerLock "=== $1 ==="; }
end(){ sleep 1; adb logcat -d -s ShomerLock:I ShomerVol:I AndroidRuntime:E 2>/dev/null | grep -E "ShomerLock|ShomerVol|FATAL|AndroidRuntime" >> $OUT/seg/$SEG.txt; }
dump(){ adb shell uiautomator dump /sdcard/ui.xml >/dev/null 2>&1; adb shell cat /sdcard/ui.xml > $OUT/ui-$1.xml; }
center(){ python3 - "$OUT/ui-$1.xml" "$2" <<'PY'
import re,sys
x=open(sys.argv[1],encoding='utf-8',errors='ignore').read()
for m in re.finditer(r'<node [^>]*>',x):
    n=m.group(0); t=re.search(r' text="([^"]*)"',n)
    if t and re.fullmatch(sys.argv[2],t.group(1)):
        b=list(map(int,re.findall(r'\d+',re.search(r'bounds="([^"]*)"',n).group(1)))); print((b[0]+b[2])//2,(b[1]+b[3])//2); break
PY
}
lockphone(){ adb shell input keyevent KEYCODE_SLEEP; sleep 2; adb shell input keyevent KEYCODE_WAKEUP; sleep 3; }
findsos(){ dump $1; XY=$(center $1 'SOS: tap here for help'); echo "[$SEG] SOS on lock screen at: $XY" | tee -a $OUT/seg/$SEG.txt; set -- $XY; SX=$1; SY=$2; }

fresh a_ten_taps
lockphone; findsos a; adb exec-out screencap -p > $OUT/a-lock.png
adb shell "for i in 1 2 3 4 5 6 7 8 9 10; do input tap $SX $SY & sleep 0.08; done; wait"
sleep 15; end

fresh c1_screen_off
lockphone; findsos c1; adb shell input tap $SX $SY; sleep 2
adb shell input keyevent KEYCODE_SLEEP; sleep 14; adb shell input keyevent KEYCODE_WAKEUP; sleep 3; end

fresh c3_incoming_call
lockphone; findsos c3; adb shell input tap $SX $SY; sleep 2
adb emu gsm call 5551234; sleep 12; adb emu gsm cancel 5551234; sleep 3; end

fresh g_battery_saver
adb shell settings put global low_power 1; adb shell cmd power set-mode 1 || true; sleep 2
adb shell dumpsys power | grep -m2 -iE "mSettingBatterySaverEnabled|BatterySaver" >> $OUT/seg/$SEG.txt
lockphone; findsos g; adb shell input tap $SX $SY; sleep 14
adb shell cmd power set-mode 0 || true; adb shell settings put global low_power 0; end

fresh j_volume_5
adb shell am start -n $P/.MainActivity; sleep 5
adb shell dumpsys activity activities | grep -m1 -E "topResumedActivity|mResumedActivity" >> $OUT/seg/$SEG.txt
python3 -u $D/keys.py KEY_VOLUMEUP 5 >> $OUT/seg/$SEG.txt 2>&1; sleep 6; end

adb shell locksettings clear --old 1234 || true
python3 - $OUT <<'PY' | tee $OUT/RESULTS.txt
import os,re,sys
o=sys.argv[1]
def g(n): p=os.path.join(o,'seg',n+'.txt'); return open(p,encoding='utf-8',errors='ignore').read() if os.path.exists(p) else ''
c=lambda s,p: len(re.findall(p,s))
R=[]
s=g('a_ten_taps'); R.append(('(a) 10 rapid taps', c(s,'countdown start')==1 and c(s,'ShomerLock.*FIRE')<=1 and c(s,'web took SOS')<=1, 'start %d, extra taps ignored %d, FIRE %d, web %d'%(c(s,'countdown start'),c(s,'tap ignored'),c(s,'ShomerLock.*FIRE'),c(s,'web took SOS'))))
for k,n in (('c1_screen_off','(c) screen off mid-countdown'),('c3_incoming_call','(c) incoming call mid-countdown')):
    s=g(k); R.append((n, c(s,'countdown start')==1 and c(s,'ShomerLock.*FIRE')<=1 and c(s,'web took SOS')<=1 and c(s,'countdown done')+c(s,'countdown cancelled')==1, 'start %d, done %d, cancelled %d, FIRE %d, web %d'%(c(s,'countdown start'),c(s,'countdown done'),c(s,'countdown cancelled'),c(s,'ShomerLock.*FIRE'),c(s,'web took SOS'))))
s=g('g_battery_saver'); R.append(('(g) battery saver', c(s,'ShomerLock.*FIRE')==1 and c(s,'web took SOS')==1, 'FIRE %d, web %d'%(c(s,'ShomerLock.*FIRE'),c(s,'web took SOS'))))
s=g('j_volume_5'); R.append(('(j) volume x5, app open', c(s,'ShomerVol.*FIRE')==1 and c(s,'web took SOS: volume')==1, 'presses %d, FIRE %d, web %d'%(c(s,'ShomerVol: press'),c(s,'ShomerVol.*FIRE'),c(s,'web took SOS: volume'))))
for n,ok,e in R: print('%s  %s  | %s'%('PASS' if ok else 'FAIL',n,e))
for k in ('a_ten_taps','c1_screen_off','c3_incoming_call','g_battery_saver','j_volume_5'):
    print('--',k); [print('  '+l[:150]) for l in g(k).splitlines() if 'Shomer' in l or 'at:' in l]
PY
ls -la $OUT
