#!/usr/bin/env bash
# v454: lock-screen SOS on a real Android 14 emulator. See lock-sos-e2e.yml.
# (c) 2026 3Shamrocks Studio (Dave Markovich). All rights reserved.
set -x
OUT=locksos-out; mkdir -p $OUT
APK=native/android/app/build/outputs/apk/debug/app-debug.apk
P=il.co.shomerapp
adb wait-for-device
adb shell settings put system screen_off_timeout 1800000
adb install -r -g "$APK"
adb shell pm grant $P android.permission.POST_NOTIFICATIONS || true
adb logcat -c
adb shell am start -n $P/.MainActivity
# The adb link to the emulator can drop under load (seen in the first run): restart the server and wait.
reup(){ adb get-state 2>/dev/null | grep -q device && return; for k in 1 2 3; do adb kill-server; sleep 2; adb start-server; timeout 90 adb wait-for-device && adb get-state | grep -q device && return; done; }
for i in 1 2 3 4; do sleep 10; reup; done
adb shell pidof il.co.shomerapp || adb shell am start -n $P/.MainActivity; sleep 8
timeout 120 python3 -u .github/demo/locksos.py setup | tee $OUT/drive.log
sleep 3
mark(){ reup; echo "=== $1 ===" | tee -a $OUT/steps.log; adb shell log -t ShomerLock "=== $1 ==="; }
dump(){ adb shell uiautomator dump /sdcard/ui.xml >/dev/null 2>&1; adb shell cat /sdcard/ui.xml > $OUT/ui-$1.xml; }
# centre of the first node whose text matches $2 in dump $1
center(){ python3 - "$OUT/ui-$1.xml" "$2" <<'PY'
import re,sys
x=open(sys.argv[1],encoding='utf-8',errors='ignore').read()
for m in re.finditer(r'<node [^>]*>',x):
    n=m.group(0); t=re.search(r' text="([^"]*)"',n); d=re.search(r'content-desc="([^"]*)"',n)
    if (t and re.fullmatch(sys.argv[2],t.group(1))) or (d and re.fullmatch(sys.argv[2],d.group(1))):
        b=list(map(int,re.findall(r'\d+',re.search(r'bounds="([^"]*)"',n).group(1)))); print((b[0]+b[2])//2,(b[1]+b[3])//2); break
PY
}
locked(){ adb shell dumpsys window | grep -iE "mDreamingLockscreen|isKeyguardShowing|mShowingLockscreen|KeyguardShowing" | head -3 | tee -a $OUT/steps.log; adb shell dumpsys trust 2>/dev/null | grep -i "deviceLocked" | head -2 | tee -a $OUT/steps.log; }
top(){ adb shell dumpsys activity activities | grep -E "mResumedActivity|topResumedActivity" | head -2 | tee -a $OUT/steps.log; }
hits(){ timeout 60 python3 -u .github/demo/locksos.py hits | tee -a $OUT/steps.log; }
lockphone(){ adb shell input keyevent KEYCODE_SLEEP; sleep 2; adb shell input keyevent KEYCODE_WAKEUP; sleep 3; }
tapsos(){
  dump $1
  XY=$(center $1 'SOS')
  if [ -z "$XY" ]; then adb shell cmd statusbar expand-notifications; sleep 2; dump $1b; XY=$(center $1b 'SOS'); fi
  echo "SOS button at: $XY" | tee -a $OUT/steps.log
  [ -n "$XY" ] && adb shell input tap $XY
}

mark "1 notification: SOS action, lock-screen visibility"
adb shell dumpsys notification --noredact > $OUT/notif.txt
grep -nE "shomer_guard|vis=|actions=|\"SOS\"|SOS" $OUT/notif.txt | head -40 | tee -a $OUT/steps.log

mark "2 secure lock (PIN) and lock the screen"
adb shell locksettings set-pin 1234
lockphone; locked
adb exec-out screencap -p > $OUT/1-lockscreen.png

mark "3 tap SOS on the lock screen, then Cancel"
tapsos lock1
sleep 2; top; locked
adb exec-out screencap -p > $OUT/2-countdown.png
dump cd1; XY=$(center cd1 "Cancel, I'm OK"); echo "Cancel at: $XY" | tee -a $OUT/steps.log
[ -n "$XY" ] && adb shell input tap $XY
sleep 7; hits; top

mark "4 tap SOS on the lock screen, let it run to 0"
lockphone; locked
tapsos lock2
sleep 2; top; adb exec-out screencap -p > $OUT/3-countdown.png
sleep 8; top; hits
adb exec-out screencap -p > $OUT/4-after-fire.png
timeout 60 python3 -u .github/demo/locksos.py cancel | tee -a $OUT/drive.log
sleep 4

mark "5 shake (emulator accelerometer), screen locked"
lockphone
adb emu sensor status | tee -a $OUT/steps.log || true
python3 -u .github/demo/shake.py 1.6 | tee -a $OUT/steps.log
sleep 3
adb shell dumpsys notification --noredact > $OUT/notif-reveal.txt
grep -nE "shomer_reveal|Need help|timeout" $OUT/notif-reveal.txt | head -20 | tee -a $OUT/steps.log
dump reveal; adb exec-out screencap -p > $OUT/5-reveal.png

mark "6 shake again within 60 s (rate limit)"
sleep 4
python3 -u .github/demo/shake.py 1.6 | tee -a $OUT/steps.log
sleep 3

mark "7 still: no shake, nothing posted"
sleep 5

adb shell locksettings clear --old 1234 || true
timeout 60 adb logcat -d > $OUT/logcat.txt || true
grep -E "ShomerLock|ShomerVol|AndroidRuntime|FATAL|TEST triggerSOS" $OUT/logcat.txt > $OUT/shomerlock.txt || true
cat $OUT/shomerlock.txt
ls -la $OUT
