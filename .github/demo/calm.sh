#!/usr/bin/env bash
# The calm SOS countdown: (1) the spoken lines with the phone's own voices, as files; (2) in the app: when the chime and
# the line play, that Cancel cuts the line, and that a language without a voice still gets the chime.
# Offline for part 2, triggerSOS is a stub: no SOS leaves the emulator. (c) 2026 3Shamrocks Studio (Dave Markovich).
bash "$(dirname "$0")/netwall.sh" check || exit 1   # the live service is refused for the whole run
set +x
OUT=locksos-out; mkdir -p $OUT/voice; R=$OUT/RESULTS.txt; : > $R; D=.github/demo; P=il.co.shomerapp
SDK=$ANDROID_HOME; BT=$(ls -d $SDK/build-tools/*/ | sort -V | tail -1); JAR=$(ls -d $SDK/platforms/android-*/android.jar | sort -V | tail -1)
adb wait-for-device; adb root; sleep 5; adb wait-for-device; adb shell settings put system screen_off_timeout 1800000
adb shell "iptables -I OUTPUT ! -o lo -j REJECT; ip6tables -I OUTPUT ! -o lo -j REJECT"   # nothing leaves the emulator
adb install -r -g native/android/app/build/outputs/apk/debug/app-debug.apk | tail -1; adb shell dumpsys deviceidle whitelist +$P
adb shell am start -n $P/.MainActivity >/dev/null; sleep 32
py(){ timeout 100 python3 -u $D/locksos.py "$@" 2>&1 | grep -v "^sockets\|^pages\|devtools not ready"; }
for k in 1 2 3 4 5; do o=$(py setup); echo "$o"; echo "$o" | grep -q "^setup" && break; sleep 15; done
# let the test phone's own home screen settle first (it hangs right after the first start and swallows touches)
adb shell settings put global hide_error_dialogs 1; adb shell input keyevent KEYCODE_HOME; sleep 45; for k in 1 2 3; do adb shell input keyevent KEYCODE_HOME; sleep 2; done
adb shell cmd connectivity airplane-mode enable; adb shell locksettings set-pin 1234
H=$(adb shell wm size | grep -oE '[0-9]+x[0-9]+' | tail -1 | cut -dx -f2); Y=$((H-347))
one(){ # lang, seconds to wait before Cancel
  adb shell input keyevent KEYCODE_WAKEUP; adb shell wm dismiss-keyguard; sleep 1; adb shell input text 1234; adb shell input keyevent 66; sleep 2
  adb shell am start -n $P/.MainActivity >/dev/null; sleep 4; py lang $1; sleep 1
  adb shell input keyevent KEYCODE_SLEEP; sleep 6; adb logcat -c; adb shell input keyevent 26; sleep 0.8; python3 -u $D/shake.py 2.0 >/dev/null 2>&1
  for k in $(seq 1 25); do adb logcat -d -s ShomerLock:I | grep -q "countdown start" && break; sleep 0.2; done
  sleep $2; adb shell input swipe 540 $Y 540 $Y 110; sleep 6
  echo "screen: $(adb shell dumpsys power | grep -m1 mWakefulness=)" | tee -a $R
  echo "== $1, Cancel after about $2 s" | tee -a $R
  adb logcat -d -v time -s ShomerLock:I | grep -v "TOUCH\|beginning" | awk '{print $2, substr($0,index($0,": ")+2)}' | tee -a $R
  adb logcat -d | grep -E "FATAL EXCEPTION|il.co.shomerapp.*Exception" | head -5 | tee -a $R
}
adb shell media volume --stream 4 --get 2>/dev/null | tail -1
one en 8; one he 8; one ar 8; one en 4; one he 4; one ar 4; one en 6; one he 6; one ar 6
echo "RESULT started $(grep -c "countdown start" $R) cancelled $(grep -c "cancelled at" $R) fired-through $(grep -ciE "time is up|ran out|sending" $R)"
true
# run again after the voice hand-over fix
