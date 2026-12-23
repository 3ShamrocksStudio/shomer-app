#!/usr/bin/env bash
# A phone put down after a call must not open power + shake; a real press still must. A real call on the simulated
# phone (its own modem, no network), its proximity sensor near / far, then the same hard shake each time.
# The page's triggerSOS is a stub and every packet is refused: no SOS leaves. (c) 2026 3Shamrocks Studio (Dave Markovich).
# All rights reserved.
bash "$(dirname "$0")/netwall.sh" check || exit 1   # the live service is refused for the whole run
set +x
D=.github/demo; P=il.co.shomerapp; OUT=locksos-out; mkdir -p $OUT; N=${ROUNDS:-5}; NUM=5550100
adb wait-for-device; adb root; sleep 5; adb wait-for-device; adb shell "iptables -I OUTPUT ! -o lo -j REJECT; ip6tables -I OUTPUT ! -o lo -j REJECT"
adb shell settings put system screen_off_timeout 1800000; adb shell settings put secure lock_screen_lock_after_timeout 0
adb install -r -g native/android/app/build/outputs/apk/debug/app-debug.apk | tail -1; adb shell dumpsys deviceidle whitelist +$P >/dev/null
adb shell am start -n $P/.MainActivity >/dev/null; sleep 32
for k in 1 2 3 4 5; do o=$(timeout 100 python3 -u $D/locksos.py setup 2>&1 | tail -1); echo "$o"; echo "$o" | grep -q "^setup" && break; sleep 15; done
near(){ adb emu sensor set proximity 0 >/dev/null; }; far(){ adb emu sensor set proximity 10 >/dev/null; }
st(){ echo "$(adb shell dumpsys power | grep -oE 'mWakefulness=[A-Za-z]+' | head -1) $(adb shell dumpsys display | grep -oE 'mScreenState=[A-Z]+|mGlobalDisplayState=[A-Z]+' | head -1)"; }
call(){ adb emu gsm call $NUM >/dev/null; sleep 3; adb emu gsm accept $NUM >/dev/null; adb shell input keyevent KEYCODE_CALL; sleep 4; near; sleep 3; echo "   at the ear: $(st)"; }
fin(){ local w=$1 n=$2; sleep 3; adb logcat -d -s ShomerLock:I > /tmp/l; local f=$(grep -c "FIRE" /tmp/l) o=$(grep -c "window open" /tmp/l); echo "$n | window opened $o | SOS countdown $f | wanted $w"; echo "$n|$f|$w" >> /tmp/res; far; adb emu gsm cancel $NUM >/dev/null; [ $f != 0 ] && sleep 16; adb shell am force-stop com.android.dialer 2>/dev/null; adb shell input keyevent KEYCODE_WAKEUP; adb shell wm dismiss-keyguard; adb shell input keyevent KEYCODE_HOME; sleep 9; adb logcat -c; }
shake(){ python3 -u $D/shake.py 2.0 >/dev/null 2>&1; }
: > /tmp/res; far; adb shell input keyevent KEYCODE_HOME; sleep 8; adb logcat -c
for i in $(seq $N); do
  call; adb emu gsm cancel $NUM >/dev/null; sleep 1; far; sleep .9; echo "   arm down: $(st)"; shake; fin 0 "call over, arm down, shaken"
  call; far; sleep .9; shake; fin 0 "still in the call, arm down, shaken"
  call; adb shell input keyevent 26; sleep .8; echo "   pressed: $(st)"; shake; fin 1 "in a call, still near, power pressed, shaken"
  call; adb emu gsm cancel $NUM >/dev/null; sleep 1; far; sleep 2; adb shell input keyevent 26; sleep 2; adb shell input keyevent 26; sleep .8; shake; fin 1 "call over, locked, power pressed, shaken"
  adb shell input keyevent 26; sleep 6; adb shell input keyevent 26; sleep .8; shake; fin 1 "locked phone, power pressed, shaken"
done
adb logcat -d > $OUT/logcat.txt; echo "=== totals"; awk -F'|' '{n[$1]++; f[$1]+=($2>0); w[$1]=$3} END{for(k in n) print (((w[k]==1&&f[k]==n[k])||(w[k]==0&&f[k]==0))?"PASS":"FAIL"), k": countdown "f[k]" of "n[k]", wanted "(w[k]==1?n[k]:0)}' /tmp/res
