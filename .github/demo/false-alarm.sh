#!/usr/bin/env bash
# When does power + shake open an SOS countdown nobody asked for, and does a real one always open? See false-alarm.py.
# The page's triggerSOS is a stub and every packet is refused: no SOS leaves. (c) 2026 3Shamrocks Studio (Dave Markovich).
# All rights reserved.
bash "$(dirname "$0")/netwall.sh" check || exit 1   # the live service is refused for the whole run
set +x
D=.github/demo; P=il.co.shomerapp; mkdir -p locksos-out
adb wait-for-device; adb root; sleep 5; adb wait-for-device; adb shell "iptables -I OUTPUT ! -o lo -j REJECT; ip6tables -I OUTPUT ! -o lo -j REJECT"
adb shell settings put system screen_off_timeout 1800000; adb shell settings put secure lock_screen_lock_after_timeout 0; adb logcat -G 16M
adb install -r -g native/android/app/build/outputs/apk/debug/app-debug.apk | tail -1; adb shell dumpsys deviceidle whitelist +$P >/dev/null
adb shell am start -n $P/.MainActivity >/dev/null; sleep 32
py(){ timeout 100 python3 -u $D/locksos.py "$@" 2>&1 | tail -1; }
for k in 1 2 3 4 5; do o=$(py setup); echo "$o"; echo "$o" | grep -q "^setup" && break; sleep 15; done; py lang en
adb shell settings put global hide_error_dialogs 1; adb shell input keyevent KEYCODE_HOME; sleep 40
[ "$LOCK" = swipe ] && adb shell locksettings set-disabled false; adb shell locksettings get-disabled; [ "$LOCK" = swipe ] || { [ "$LOCK" = no ] && { adb shell locksettings set-disabled true; adb shell wm user-rotation lock 0; } || adb shell locksettings set-pin 1234; }
python3 -u $D/false-alarm.py "$LOCK"
