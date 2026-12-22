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
py setup; py lang en
adb shell cmd connectivity airplane-mode enable; adb shell locksettings set-pin 1234
H=$(adb shell wm size | grep -oE '[0-9]+x[0-9]+' | tail -1 | cut -dx -f2); Y=$((H-347))
logs(){ adb logcat -d -s ShomerLock:I; }
waitlog(){ local n=$(( $2 * 4 )); for k in $(seq 1 $n); do logs | grep -q "$1" && return 0; sleep 0.25; done; return 1; }
focus(){ adb shell dumpsys window | grep -m1 -oE 'mCurrentFocus=.*' | tr -d '\r'; }
entryXY(){ adb shell uiautomator dump /sdcard/ui.xml >/dev/null 2>&1; adb shell cat /sdcard/ui.xml | python3 -c "
import re,sys
for n in re.findall(r'<node [^>]*>',sys.stdin.read()):
    if re.search(r' text=\"(Need help\? Tap here|צריכים עזרה\? הקישו כאן)\"',n):
        b=list(map(int,re.findall(r'\d+',re.search(r'bounds=\"([^\"]*)\"',n).group(1)))); print((b[0]+b[2])//2,(b[1]+b[3])//2); break"; }
press(){ [ $1 = instant ] && adb shell input tap 540 $Y || adb shell input swipe 540 $Y 540 $Y 110; }
cycle(){ # phase way tap when
  local xy f got
  adb shell input keyevent KEYCODE_SLEEP; sleep 6.5; adb logcat -c
  if [ $2 = entry ]; then adb shell input keyevent KEYCODE_WAKEUP; sleep 1.5; xy=$(entryXY); [ -n "$xy" ] || { sleep 2; xy=$(entryXY); }; [ -n "$xy" ] || { echo "SKIP $* | the entry was not found on the lock screen" | tee -a $R; return; }; adb shell input tap $xy
  else adb shell input keyevent 26; sleep 0.8; python3 -u $D/shake.py 2.0 >/dev/null 2>&1; fi
  waitlog "countdown start" 7 || { echo "SKIP $* | no countdown | $(logs | tail -3 | cut -c1-160 | tr '\n' ';')" | tee -a $R; return; }
  for k in $(seq 1 16); do f=$(focus); echo "$f" | grep -q SosCountdownActivity && break; sleep 0.25; done
  [ $4 = later ] && { waitlog "OPENED at" 6; sleep 0.7; }
  f=$(focus); press $3
  echo "       $(logs | grep -oE 'TIME .*' | tr '\n' ' ')" | tee -a $R.times
  local tm; if waitlog "cancelled at" 2; then tm="$(logs | grep -oE 'OPENED at [0-9]+|TOUCH action 0 .*at [0-9]+' | sed -E 's/ y .* at/ at/' | tr '\n' ' ')"; echo "OK   $* | $tm | $(logs | grep -oE 'cancelled at [0-9]+ ms' | tail -1) | $(adb shell dumpsys window | grep -m1 -oE 'isKeyguardShowing=[a-z]+')" | tee -a $R; return; fi
  echo "MISS $* | focus before the tap: $f | focus after: $(focus)" | tee -a $R
  adb logcat -d | grep -E "InputDispatcher|ShomerLock|ANR|not responding|Slow|Skipped [0-9]+ frames|Choreographer" | tail -14 | cut -c1-260 | sed 's/^/       /' | tee -a $R
  got=none; for n in 2 3; do press finger; waitlog "cancelled at" 1 && { got=$n; break; }; done
  sleep 1; echo "     worked on tap: $got | fired: $(logs | grep -c 'FIRE (lock)')" | tee -a $R
  if [ $got = none ]; then sleep 6; adb shell am start -n $P/.MainActivity >/dev/null; sleep 5; py cancel; adb shell input keyevent KEYCODE_HOME; fi
}
adb shell iptables -I OUTPUT ! -o lo -j REJECT
set1(){ local ph=$1 n=$2; for i in $(seq 1 $n); do [ $(( $(date +%s) - T0 )) -gt 1500 ] && { echo "time is up at $ph $i" | tee -a $R; return; }
  [ $((i%2)) = 1 ] && w=later || w=atonce; [ $((i%3)) = 0 ] && t=instant || t=finger
  cycle $ph entry $t $w; cycle $ph shake $t $w; done; }
set1 lock 2
echo "--- restart"; adb reboot; sleep 12; adb wait-for-device; adb root; sleep 4; adb wait-for-device
adb shell "iptables -I OUTPUT ! -o lo -j REJECT; ip6tables -I OUTPUT ! -o lo -j REJECT"   # nothing leaves the emulator
for k in $(seq 1 60); do [ "$(adb shell getprop sys.boot_completed | tr -d '\r')" = 1 ] && break; sleep 2; done; sleep 6
for k in 1 2 3 4 5 6; do adb shell dumpsys window | grep -q 'isKeyguardShowing=false' && break
  adb shell input keyevent KEYCODE_WAKEUP; sleep 2; adb shell wm dismiss-keyguard; sleep 3; adb shell input text 1234; sleep 1; adb shell input keyevent 66; sleep 5; done; sleep 25
echo "after the restart: $(adb shell dumpsys window | grep -m1 -oE 'isKeyguardShowing=[a-z]+') service $(adb shell dumpsys activity services $P | grep -c 'ServiceRecord.*ShakeService') main screen opened $(adb logcat -d -s ActivityTaskManager:I | grep -c 'shomerapp/.MainActivity')" | tee -a $R
set1 restart 7
python3 - $R <<'PY' | tee $OUT/RESULTS.txt
import sys,re,collections
c=collections.Counter()
for l in open(sys.argv[1],errors='ignore'):
    m=re.match(r'(OK|MISS|SKIP)\s+(\w+) (\w+) (\w+) (\w+)',l)
    if m: r,ph,way,t,w=m.groups(); c[(ph,way,r)]+=1; c[('all','all',r)]+=1; c[('tap',t,r)]+=1; c[('when',w,r)]+=1
for k in sorted({x[:2] for x in c}): print('RESULT %-8s %-8s taps %d worked %d missed %d (not run %d)'%(k[0],k[1],c[k+('OK',)]+c[k+('MISS',)],c[k+('OK',)],c[k+('MISS',)],c[k+('SKIP',)]))
PY
