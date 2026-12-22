#!/usr/bin/env bash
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
adb shell "iptables -I OUTPUT ! -o lo -j REJECT; ip6tables -I OUTPUT ! -o lo -j REJECT"   # nothing leaves the emulator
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
# A slow press: the finger lands on Cancel about 2 s before the end and lifts after it. It must cancel, not send.
N=8
for i in $(seq 1 $N); do
  adb shell input keyevent KEYCODE_SLEEP; sleep 7; adb logcat -c; adb shell input keyevent 26; sleep 0.8; python3 -u $D/shake.py 2.0 >/dev/null 2>&1
  for k in $(seq 1 20); do logs | grep -q "countdown start" && break; sleep 0.2; done
  s0=$(adb logcat -d -v epoch -s ShomerLock:I | grep "countdown start" | tail -1 | awk '{print $1}'); now=$(adb shell date +%s.%N | tr -d '\r')
  python3 -c "import time;time.sleep(max(0,7.6-($now-$s0)))"; adb shell input swipe 540 $Y 540 $Y 3500; sleep 1.5
  if ! logs | grep -q "countdown start"; then r=SKIP; elif logs | grep -q "cancelled at"; then r=OK; else r=MISS; fi
  echo "$r slow press $i | $(logs | grep -oE 'TOUCH action [01] .* at [0-9]+ ms|cancelled at [0-9]+ ms|FIRE .*' | sed -E 's/ y .* at/ at/' | tr '\n' ' ')" | tee -a $R
  [ $r = OK ] || { adb logcat -d | grep -E "InputDispatcher|ShomerLock|ANR|not responding|Skipped [0-9]+ frames" | grep -v chime | tail -30 | cut -c1-260 | sed 's/^/       /' | tee -a $R; sleep 8; adb shell am start -n $P/.MainActivity >/dev/null; sleep 5; py cancel; adb shell input keyevent KEYCODE_HOME; }
done
echo "RESULT slow presses OK $(grep -c '^OK' $R) MISS $(grep -c '^MISS' $R) SKIP $(grep -c '^SKIP' $R)" | tee $OUT/RESULTS.txt
