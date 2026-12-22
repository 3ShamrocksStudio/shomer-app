#!/usr/bin/env bash
# The owner's phone test must never alert a real person, even if Cancel fails. With "SOS button on the lock screen"
# and "A strong shake shows the SOS button" both OFF, power + shake must still open the real countdown, and a
# countdown that runs to the end must start no alert in the web layer. Switches ON is the control (it must start one).
# Then the same after a restart with the app not opened. Offline, paired with nobody.
# (c) 2026 3Shamrocks Studio (Dave Markovich). All rights reserved.
bash "$(dirname "$0")/netwall.sh" check || exit 1   # the live service is refused for the whole run
set +x
OUT=locksos-out; mkdir -p $OUT; R=$OUT/guard.txt; : > $R
APK=native/android/app/build/outputs/apk/debug/app-debug.apk; P=il.co.shomerapp; D=.github/demo
adb wait-for-device; adb root; sleep 5; adb wait-for-device
adb shell "iptables -I OUTPUT ! -o lo -j REJECT; ip6tables -I OUTPUT ! -o lo -j REJECT"   # nothing leaves the emulator
adb shell settings put system screen_off_timeout 1800000
adb install -r -g "$APK" | tail -1; adb shell pm grant $P android.permission.POST_NOTIFICATIONS; adb shell dumpsys deviceidle whitelist +$P
adb shell am start -n $P/.MainActivity >/dev/null; sleep 32
py(){ timeout 100 python3 -u $D/locksos.py "$@" 2>&1 | grep -v "^sockets\|^pages\|devtools not ready" | tee -a $R; }
py setup; adb shell cmd connectivity airplane-mode enable; adb shell locksettings set-pin 1234
logs(){ adb logcat -d -s ShomerLock:I; }
H=$(adb shell wm size | grep -oE '[0-9]+x[0-9]+' | tail -1 | cut -dx -f2); Y=$((H-347))
gesture(){ adb shell input keyevent KEYCODE_SLEEP; sleep 7; adb logcat -c; adb shell input keyevent 26; sleep 0.8; python3 -u $D/shake.py 2.0 >/dev/null 2>&1; sleep 2; }
run(){ echo "--- $1" | tee -a $R; gesture; [ "$2" = cancel ] && { sleep 1.5; adb shell input swipe 540 $Y 540 $Y 110; sleep 1; adb shell input swipe 540 $Y 540 $Y 110; }; sleep 13
  adb logcat -d | grep "ShomerLock" | grep -E "countdown start|cancelled at|FIRE" | cut -c1-170 | tee -a $R
  echo "siren service: $(adb shell dumpsys activity services $P | grep -c 'ServiceRecord.*AlarmForegroundService')" | tee -a $R; }
run "switches ON, countdown runs out (control)" ; py result; py stop; py cancel; adb shell am force-stop $P; sleep 2; adb shell am start -n $P/.MainActivity >/dev/null; sleep 14; py ensure
py switches off; adb shell input keyevent KEYCODE_HOME; sleep 1
run "switches OFF, Cancel" cancel; py result
run "switches OFF, countdown runs out"; py result; py cancel
adb shell input keyevent KEYCODE_HOME; adb reboot; sleep 12; adb wait-for-device; adb root; sleep 4; adb wait-for-device
adb shell "iptables -I OUTPUT ! -o lo -j REJECT; ip6tables -I OUTPUT ! -o lo -j REJECT"   # nothing leaves the emulator
for k in $(seq 1 60); do [ "$(adb shell getprop sys.boot_completed | tr -d '\r')" = 1 ] && break; sleep 2; done; sleep 6
for k in 1 2 3 4 5 6; do adb shell dumpsys window | grep -q 'isKeyguardShowing=false' && break
  adb shell input keyevent KEYCODE_WAKEUP; sleep 2; adb shell wm dismiss-keyguard; sleep 3; adb shell input text 1234; sleep 1; adb shell input keyevent 66; sleep 5; done; sleep 25
echo "after the restart: $(adb shell dumpsys window | grep -m1 -oE 'isKeyguardShowing=[a-z]+') service $(adb shell dumpsys activity services $P | grep -c 'ServiceRecord.*ShakeService')" | tee -a $R
run "switches OFF, after a restart, app not opened, Cancel" cancel
run "switches OFF, after a restart, app not opened, countdown runs out"; sleep 12; py result
cp $R $OUT/RESULTS.txt; echo ==== ; cat $R
