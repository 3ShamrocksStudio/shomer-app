#!/usr/bin/env bash
# The countdown as a notification (full screen not allowed): Cancel inside it, in three languages, on a locked phone.
# Then 3 quick power presses alone. Offline, paired with nobody, triggerSOS is a stub: no SOS leaves the emulator.
# (c) 2026 3Shamrocks Studio (Dave Markovich). All rights reserved.
set +x
OUT=locksos-out; mkdir -p $OUT; R=$OUT/RESULTS.txt; : > $R; D=.github/demo; P=il.co.shomerapp
adb wait-for-device; adb root; sleep 5; adb wait-for-device; adb shell settings put system screen_off_timeout 1800000
adb install -r -g native/android/app/build/outputs/apk/debug/app-debug.apk | tail -1; adb shell dumpsys deviceidle whitelist +$P
adb shell am start -n $P/.MainActivity >/dev/null; sleep 32
py(){ timeout 100 python3 -u $D/locksos.py "$@" 2>&1 | grep -v "^sockets\|^pages\|devtools not ready"; }
for k in 1 2 3 4 5; do o=$(py setup); echo "$o" | cut -c1-200; echo "$o" | grep -q "^setup" && break; sleep 15; done
adb shell settings put global hide_error_dialogs 1; adb shell input keyevent KEYCODE_HOME; sleep 45; adb shell input keyevent KEYCODE_HOME
adb shell cmd connectivity airplane-mode enable; adb shell appops set $P USE_FULL_SCREEN_INTENT deny
logs(){ adb logcat -d -s ShomerLock:I; }
for l in en he ar en he ar; do
  adb shell am start -n $P/.MainActivity >/dev/null; sleep 4; py lang $l | cut -c1-80; adb shell input keyevent KEYCODE_HOME; sleep 1
  adb shell input keyevent KEYCODE_SLEEP; sleep 7; adb logcat -c; adb shell input keyevent 26; sleep 0.8; python3 -u $D/shake.py 2.0 >/dev/null 2>&1
  for k in $(seq 1 20); do logs | grep -q "notification countdown start" && break; sleep 0.2; done; sleep 0.6
  how=none
  for k in 1 2 3; do adb shell uiautomator dump /sdcard/u.xml >/dev/null 2>&1; adb shell cat /sdcard/u.xml > /tmp/u.xml
    xy=$(python3 -c "
import re;x=open('/tmp/u.xml',encoding='utf-8',errors='ignore').read()
for n in re.findall(r'<node [^>]*>',x):
    t=re.search(r' text=\"([^\"]*)\"',n).group(1)
    if re.fullmatch(r'ביטול, אני בסדר|Cancel, I.{1,6}m OK|إلغاء، أنا بخير',t,re.I):
        b=list(map(int,re.findall(r'\d+',re.search(r'bounds=\"([^\"]*)\"',n).group(1))));print((b[0]+b[2])//2,(b[1]+b[3])//2);break")
    [ -n "$xy" ] && { adb shell input tap $xy; how="tap $xy"; sleep 1; logs | grep -q "cancelled at" && break; }; done
  logs | grep -q "cancelled at" || { how="$how, then swipe the shade"; adb shell cmd statusbar expand-notifications; sleep 1; adb exec-out screencap -p > $OUT/$l.png; }
  sleep 1; echo "$(logs | grep -q 'cancelled at' && echo OK || echo MISS) $l notification Cancel | $how | $(logs | grep -oE 'notification countdown start.*|handed to the screen|.*cancelled at.*sent|web took SOS.*|FIRE \(.*' | sed 's/.*I ShomerLock: //' | tr '\n' ';')" | tee -a $R
  adb shell cmd statusbar collapse; sleep 12
done
for i in 1 2 3; do adb shell input keyevent KEYCODE_SLEEP; sleep 7; adb logcat -c; adb shell "input keyevent 26; sleep 0.25; input keyevent 26; sleep 0.25; input keyevent 26"; sleep 9
  echo "$(logs | grep -qE 'countdown start|: FIRE' && echo MISS || echo OK) 3 quick power presses $i | $(logs | sed 's/.*I ShomerLock: //' | grep -v beginning | tr '\n' ';' | cut -c1-200)" | tee -a $R; done
echo "RESULT OK $(grep -c '^OK' $R) MISS $(grep -c '^MISS' $R)"; adb logcat -d | grep -c "FATAL EXCEPTION"
