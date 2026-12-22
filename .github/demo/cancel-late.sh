#!/usr/bin/env bash
# Later taps, twice in a row, in Hebrew, half of them just after the app was restarted.
# Is a missed Cancel on the locked phone a test glitch or a real fault? Many Cancel taps, counted one by one:
# PIN lock, both ways in (the lock-screen entry, power + shake), after a normal lock and after a restart with
# the app not opened. A tap is a 110 ms press, like a finger, or the emulator's instant tap; some come the moment
# the screen has focus. On a miss it records what had focus and what the input system did with the touch.
# Offline, paired with nobody, triggerSOS is a stub: no SOS leaves the emulator.
# (c) 2026 3Shamrocks Studio (Dave Markovich). All rights reserved.
bash "$(dirname "$0")/netwall.sh" check || exit 1   # the live service is refused for the whole run
set +x
OUT=locksos-out; mkdir -p $OUT/seg $OUT/shots; R=$OUT/taps.txt; : > $R
APK=native/android/app/build/outputs/apk/debug/app-debug.apk; P=il.co.shomerapp; D=.github/demo
T0=$(date +%s)
adb wait-for-device; adb root; sleep 5; adb wait-for-device
echo "Android $(adb shell getprop ro.build.version.release)"
adb shell settings put system screen_off_timeout 1800000
adb install -r -g "$APK" | tail -1; adb shell pm grant $P android.permission.POST_NOTIFICATIONS; adb shell dumpsys deviceidle whitelist +$P
adb shell am start -n $P/.MainActivity >/dev/null; sleep 32
py(){ timeout 100 python3 -u $D/locksos.py "$@" 2>&1 | grep -v "^sockets\|^pages\|devtools not ready"; }
py setup; py lang he
# let the test phone's own home screen settle first: right after the first start it hangs ("Application Not
# Responding: nexuslauncher") and Android then hands touches to nobody
adb shell settings put global hide_error_dialogs 1; adb shell input keyevent KEYCODE_HOME; sleep 45; for k in 1 2 3; do adb shell input keyevent KEYCODE_HOME; sleep 2; done
echo "before the first try: $(adb shell dumpsys window | grep -m1 -oE 'mCurrentFocus=.*' | tr -d '\r') ANRs $(adb logcat -d | grep -c 'ANR in')"
adb shell cmd connectivity airplane-mode enable; adb shell locksettings set-pin 1234
H=$(adb shell wm size | grep -oE '[0-9]+x[0-9]+' | tail -1 | cut -dx -f2); Y=$((H-347))
logs(){ adb logcat -d -s ShomerLock:I; }
N=${CYCLES:-12}
for i in $(seq 1 $N); do
  c=warm; if [ $((i%2)) = 1 ]; then c=fresh; adb shell am force-stop $P; sleep 1; adb shell am start -n $P/.MainActivity >/dev/null; sleep 14; py ensure; adb shell input keyevent KEYCODE_HOME; sleep 1; fi
  [ $((i%4)) -ge 2 ] && { py switches off; c="$c switches-off"; adb shell input keyevent KEYCODE_HOME; } || { py switches on; c="$c switches-on"; adb shell input keyevent KEYCODE_HOME; }
  adb shell input keyevent KEYCODE_SLEEP; sleep 7; adb logcat -c; adb shell input keyevent 26; sleep 0.8; python3 -u $D/shake.py 2.0 >/dev/null 2>&1; sleep 3.5
  f1=$(adb shell dumpsys window | grep -m1 -oE 'mCurrentFocus=.*' | tr -d '\r'); adb shell input swipe 540 $Y 540 $Y 110; sleep 1; adb shell input swipe 540 $Y 540 $Y 110; sleep 1.5
  if ! logs | grep -q "countdown start"; then r=SKIP; elif logs | grep -q "cancelled at"; then r=OK; else r=MISS; fi
  t=$(logs | grep -oE "TOUCH action 0" | wc -l)
  echo "$r cycle $i $c | touches the app received before it ended: $t | $(logs | grep -oE 'OPENED at [0-9]+|cancelled at [0-9]+' | tr '\n' ' ')| $f1" | tee -a $R
  [ $r = OK ] || { adb logcat -d | grep -E "InputDispatcher|ShomerLock|ANR|not responding|Skipped [0-9]+ frames|START u0.*shomer|Displayed|SosCountdown" | grep -v chime | tail -30 | cut -c1-280 | sed 's/^/       /' | tee -a $R; sleep 8; adb shell am start -n $P/.MainActivity >/dev/null; sleep 5; py cancel; adb shell input keyevent KEYCODE_HOME; }
done
echo "RESULT cycles OK $(grep -c '^OK' $R) MISS $(grep -c '^MISS' $R) SKIP $(grep -c '^SKIP' $R)" | tee $OUT/RESULTS.txt
