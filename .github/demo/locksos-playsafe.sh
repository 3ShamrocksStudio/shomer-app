#!/usr/bin/env bash
# v458 PLAY-SAFE build (no AccessibilityService) on an Android 14 emulator:
#  P0 the installed app has no accessibility service; P1 app open, both buttons -> one SOS;
#  P2 a video plays in another app, SHOMER in the background, 10x volume DOWN -> nothing;
#  P3 lock screen: tap the SOS notification -> countdown (the cancel window) -> one SOS.
# Keys are written to the input device itself (sendevent, root). No SOS reaches anyone (triggerSOS stub).
# (c) 2026 3Shamrocks Studio (Dave Markovich). All rights reserved.
bash "$(dirname "$0")/netwall.sh" check || exit 1   # the live service is refused for the whole run
set -x
OUT=locksos-out; mkdir -p $OUT/seg
APK=native/android/app/build/outputs/apk/debug/app-debug.apk
P=il.co.shomerapp; D=.github/demo
reup(){ adb get-state 2>/dev/null | grep -q device && return; for k in 1 2 3; do adb kill-server; sleep 2; adb start-server; timeout 90 adb wait-for-device && adb get-state | grep -q device && return; done; }
adb wait-for-device; adb root; sleep 5; adb wait-for-device; reup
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
volN(){ local k=$1 n=$2; adb shell "for i in \$(seq 1 $n); do sendevent $VOLDEV 1 $k 1; sendevent $VOLDEV 0 0 0; sleep 0.06; sendevent $VOLDEV 1 $k 0; sendevent $VOLDEV 0 0 0; sleep 0.14; done"; }
volMix(){ local n=$1; adb shell "for i in \$(seq 1 $n); do k=115; [ \$((i % 2)) -eq 0 ] && k=114; sendevent $VOLDEV 1 \$k 1; sendevent $VOLDEV 0 0 0; sleep 0.06; sendevent $VOLDEV 1 \$k 0; sendevent $VOLDEV 0 0 0; sleep 0.14; done"; }
py(){ timeout 150 python3 -u $D/locksos.py "$@" 2>&1 | grep -v "^sockets\|^pages\|devtools not ready" | tee -a $OUT/seg/$SEG.txt; }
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
mediaPlay(){ python3 - <<'PY'
import math,struct,wave
w=wave.open('/tmp/tone.wav','w'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(22050)
w.writeframes(b''.join(struct.pack('<h',int(6000*math.sin(2*math.pi*440*i/22050))) for i in range(22050*90))); w.close()
PY
  adb push /tmp/tone.wav /sdcard/Download/tone.wav >/dev/null
  adb shell am start -a android.intent.action.VIEW -d file:///sdcard/Download/tone.wav -t audio/wav 2>&1 | tee -a $OUT/seg/$SEG.txt; sleep 4; }
front(){ adb shell input keyevent KEYCODE_WAKEUP; adb shell wm dismiss-keyguard; sleep 1; adb shell am start -n $P/.MainActivity; sleep 5
  adb shell dumpsys activity activities | grep -m2 -E "ResumedActivity" | tee -a $OUT/seg/$SEG.txt; }
begin(){ reup; SEG=$1; echo "=== $1 ===" | tee -a $OUT/steps.log; timeout 60 python3 -u $D/locksos.py cancel >/dev/null 2>&1; sleep 17; py ensure; adb logcat -c; adb shell log -t ShomerVol "=== $1 ==="; }
end(){ sleep 1; adb logcat -d -s ShomerLock:I ShomerVol:I AndroidRuntime:E 2>/dev/null | grep -E "ShomerLock|ShomerVol|FATAL|AndroidRuntime" >> $OUT/seg/$SEG.txt; }

SEG=setup
adb shell am start -n $P/.MainActivity; for i in 1 2 3 4; do sleep 8; reup; done
py setup
adb shell dumpsys package $P | grep -c -E "VolumeA11yService|BIND_ACCESSIBILITY_SERVICE" > $OUT/seg/P0.txt
adb shell dumpsys accessibility | grep -c -i shomer >> $OUT/seg/P0.txt

begin P1_app_open_both_buttons
front; volMix 8; sleep 4; end

begin P2_media_down10_background
adb shell input keyevent HOME; sleep 1; mediaPlay; volN 114 10; sleep 3; volN 115 1; sleep 12; end

begin P3_lockscreen_countdown
adb shell input keyevent HOME; adb shell locksettings set-pin 1234
adb shell input keyevent KEYCODE_SLEEP; sleep 2; adb shell input keyevent KEYCODE_WAKEUP; sleep 3
dump p3; XY=$(center p3 'SOS: tap here for help'); echo "[$SEG] SOS on lock screen at: $XY" | tee -a $OUT/seg/$SEG.txt
adb exec-out screencap -p > $OUT/p3-lock.png
[ -n "$XY" ] && adb shell input tap $XY; sleep 3; adb exec-out screencap -p > $OUT/p3-countdown.png; sleep 11; end
adb shell locksettings clear --old 1234 || true

python3 - $OUT <<'PY' | tee $OUT/RESULTS.txt
import os,re,sys
o=sys.argv[1]
def g(n): p=os.path.join(o,'seg',n+'.txt'); return open(p,encoding='utf-8',errors='ignore').read() if os.path.exists(p) else ''
c=lambda s,p: len(re.findall(p,s))
p0=g('P0').split()
print('%s  P0 no accessibility service in the installed app | package lines %s, accessibility lines %s'%('PASS' if p0[:1]==['0'] else 'FAIL', p0[0] if p0 else '?', p0[1] if len(p0)>1 else '?'))
s=g('P1_app_open_both_buttons'); ok=c(s,'ShomerVol: FIRE via activity')==1
print('%s  P1 app open, both buttons | activity keys %d, presses %d, FIRE %d, web SOS %d'%('PASS' if ok else 'FAIL',c(s,'activity key'),c(s,'via activity'),c(s,'ShomerVol: FIRE'),c(s,'web took SOS')))
s=g('P2_media_down10_background'); ok=c(s,'ShomerVol: FIRE')==0 and c(s,'countdown start')==0 and c(s,'web took SOS')==0
print('%s  P2 video in another app, 10x DOWN | counted %d, level ignored %d, session ignored %d, FIRE %d'%('PASS' if ok else 'FAIL',c(s,'ShomerVol: press'),c(s,'level change ignored'),c(s,'session key ignored'),c(s,'ShomerVol: FIRE')))
s=g('P3_lockscreen_countdown'); ok=c(s,'countdown start')==1 and c(s,'ShomerLock: FIRE')==1
print('%s  P3 lock screen -> countdown -> SOS | start %d, done %s, FIRE %d, web SOS %d'%('PASS' if ok else 'FAIL',c(s,'countdown start'),(re.findall(r'countdown done at (\d+) ms',s) or ['-'])[0],c(s,'ShomerLock: FIRE'),c(s,'web took SOS')))
for k in ('P1_app_open_both_buttons','P2_media_down10_background','P3_lockscreen_countdown'):
    print('--',k); [print('  '+l[:140]) for l in g(k).splitlines() if 'Shomer' in l or 'Resumed' in l or 'at:' in l]
PY
ls -la $OUT
