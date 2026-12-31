#!/usr/bin/env bash
# Google Play review video (1.0.269 behaviour, native code of main): Settings > Safety & SOS, practise power + shake,
# the "Need help? Tap here" notification, then the LOCKED phone: one power press + shake (emulator accelerometer)
# opens the 10 s countdown, Cancel closes it; and a tap on the lock-screen notification does the same.
# Nothing can reach anyone: triggerSOS is a counter, the test wall refuses the live service, no SHOMERs on this phone.
# (c) 2026 3Shamrocks Studio (Dave Markovich). All rights reserved.
set -x
OUT=video-out; mkdir -p $OUT/shots $OUT/send
APK=native/android/app/build/outputs/apk/debug/app-debug.apk
P=il.co.shomerapp; D=.github/demo; V=$D/playvideo
bash $D/netwall.sh check || exit 1
reup(){ adb get-state 2>/dev/null | grep -q device && return; for k in 1 2 3; do adb kill-server; sleep 2; adb start-server; timeout 90 adb wait-for-device && adb get-state | grep -q device && return; done; }
adb wait-for-device; adb root; sleep 5; adb wait-for-device; reup
sleep 30; reup   # let the simulated phone settle first (a busy launcher shows "isn't responding" boxes)
py(){ timeout 150 python3 -u $V/video.py "$@" 2>&1 | tee -a $OUT/steps.log; }
log(){ echo "[$(date +%s.%N)] $*" | tee -a $OUT/steps.log; }
mark(){ echo "MARK $(date +%s.%N) $*" | tee -a $OUT/marks.txt; }
shot(){ adb exec-out screencap -p > $OUT/shots/$1.png; }
scrH(){ adb shell wm size | grep -oE '[0-9]+x[0-9]+' | tail -1 | cut -dx -f2; }
lc(){ adb logcat -d -v epoch -s ShomerLock:I >> $OUT/logcat-all.txt; adb logcat -c; }
waitlog(){ for k in $(seq 1 ${2:-24}); do adb logcat -d -s ShomerLock:I | grep -qE "$1" && return 0; sleep 0.5; done; return 1; }
dump(){ adb shell uiautomator dump /sdcard/ui.xml >/dev/null 2>&1; adb shell cat /sdcard/ui.xml > $OUT/ui-$1.xml; }
center(){ python3 - "$OUT/ui-$1.xml" "$2" "$3" <<'PY'
import re,sys
x=open(sys.argv[1],encoding='utf-8',errors='ignore').read(); pk=sys.argv[3] if len(sys.argv)>3 else ''
for m in re.finditer(r'<node [^>]*>',x):
    n=m.group(0); g=re.search(r' package="([^"]*)"',n)
    t=[v for v in re.findall(r' (?:text|class)="([^"]*)"',n) if re.fullmatch(sys.argv[2],v)]
    if t and (not pk or (g and g.group(1)==pk)):
        b=list(map(int,re.findall(r'\d+',re.search(r'bounds="([^"]*)"',n).group(1)))); print((b[0]+b[2])//2,(b[1]+b[3])//2,b[1]); break
PY
}
# a real tap where the element is (so the touch shows), checked; a script click only if the tap missed
WVTOP=0
tapEl(){ local id=$1 cond=$2; read X Y IH <<< "$(py rect "$id" | tail -1)"
  if [ -n "$Y" ] && [ "$X" != none ]; then adb shell input tap $X $((Y + WVTOP)); log "tap $id at $X $((Y + WVTOP))"; sleep 1.2; fi
  [ -z "$cond" ] && return 0
  [ "$(py is "$cond" | tail -1)" = true ] && return 0
  log "tap on $id missed: script click"; py click "$id"; sleep 1; }
# the "Need help? Tap here" notification and the practice notification are ours; everything else is snoozed for the video
quiet(){ adb shell dumpsys notification --noredact > $OUT/notif-dump.txt
  grep -oE 'key=[^ ]+' $OUT/notif-dump.txt | sed -E 's/^key=//; s/[:,)]+$//' | sort -u > $OUT/notif-keys.txt
  log "notification keys: $(tr '\n' ' ' < $OUT/notif-keys.txt)"
  grep -v "|$P|" $OUT/notif-keys.txt | while read k; do log "snooze $k: $(adb shell "cmd notification snooze --for 3600000 '$k'" < /dev/null 2>&1 | head -2 | tr '\n' ' ')"; done
  adb shell cmd notification snoozed < /dev/null 2>&1 | head -5 | tee -a $OUT/steps.log; }
# an "isn't responding" box from the slow simulated phone: Wait
noanr(){ dump anr; XY=$(center anr 'Wait'); [ -n "$XY" ] && grep -q "responding" $OUT/ui-anr.xml && { set -- $XY; adb shell input tap $1 $2; log "ANR box closed"; sleep 1; }; }
# shake until the countdown (or the practice hit) is there, like a hand: at most 7 s
shakeUntil(){ python3 -u $D/shake.py 7 >> $OUT/shake.log 2>&1 & local S=$!; waitlog "$1" 16; local r=$?; kill $S 2>/dev/null; wait $S 2>/dev/null
  python3 - <<'PY' >/dev/null 2>&1
import os,socket,time
tok=open(os.path.expanduser('~/.emulator_console_auth_token')).read().strip(); s=socket.create_connection(('127.0.0.1',5554),timeout=5)
s.sendall(('auth %s\nsensor set acceleration 0:0:9.81\nquit\n'%tok).encode()); time.sleep(0.3); s.close()
PY
  return $r; }
off(){ adb shell input keyevent 26; sleep ${1:-2}; log "screen: $(adb shell dumpsys power | grep -m1 -oE 'mWakefulness=[A-Za-z]+')"; }
press(){ adb shell input keyevent 26; log "power press"; }
unlockSwipe(){ adb shell input swipe 540 1900 540 600 250; sleep 1.5; adb shell wm dismiss-keyguard; }
tapCancel(){ local y=$(( $(scrH) - 347 )); log "cancel tapped at 540 $y"; adb shell input tap 540 $y; }
REC=""
recStart(){ mark "rec $1 start"; adb shell screenrecord --time-limit 175 --size 720x1600 --bit-rate 1600000 /sdcard/$1.mp4 & REC=$!; sleep 1; }
recStop(){ sleep 1; adb shell pkill -INT screenrecord; sleep 3; wait $REC 2>/dev/null; mark "rec $1 stop"; timeout 120 adb pull /sdcard/$1.mp4 $OUT/$1.mp4; }

# setup, not filmed
adb shell settings put system screen_off_timeout 1800000
adb shell settings put system accelerometer_rotation 0
adb shell settings put system show_touches 1
adb shell settings put global hide_error_dialogs 1
adb shell settings put global anr_show_background 0
adb shell locksettings set-disabled false 2>/dev/null
adb install -r -g "$APK"
for pm in $(adb shell dumpsys package $P | sed -n '/requested permissions:/,/install permissions:/p' | grep -oE 'android\.permission\.[A-Z_]+'); do adb shell pm grant $P $pm 2>/dev/null; done
adb shell appops set $P USE_FULL_SCREEN_INTENT allow
adb shell appops set $P SYSTEM_ALERT_WINDOW allow
adb shell dumpsys deviceidle whitelist +$P
adb shell am start -n $P/.MainActivity; for i in 1 2 3 4; do sleep 8; reup; done
py setup; sleep 12; py after; sleep 3; py after
py info
adb shell input keyevent KEYCODE_WAKEUP; adb shell wm dismiss-keyguard
for i in 1 2 3 4 5; do noanr; dump app; read a b WVTOP <<< "$(center app 'android.webkit.WebView' $P)"; [ -n "$WVTOP" ] && break; sleep 3; done; WVTOP=${WVTOP:-128}; log "webview top $WVTOP"
py openset; sleep 2; quiet; noanr; shot 00-setup

# audio, for the whole film (pulse job: the null sink's monitor)
if [ -n "$PULSE_SERVER" ]; then mark "audio start"; parec -d shomer.monitor --format=s16le --rate=48000 --channels=2 > $OUT/audio.raw 2>$OUT/parec.err & AUD=$!; fi
lc

# part 1: Settings > Safety & SOS, then the practice (3 tries, nothing is sent)
noanr
recStart part1
py openset; sleep 2.5
CAT="#sh-set .set-cat"
[ "$(py is "document.querySelector('$CAT').classList.contains('collapsed')" | tail -1)" = true ] && tapEl "$CAT" "!document.querySelector('$CAT').classList.contains('collapsed')"
sleep 1; py rect pwr-row; sleep 3; shot 01-settings; mark "settings shown"
tapEl pwr-tog "!!document.getElementById('vol-test')"; sleep 4; shot 02-practice; py info; mark "practice card"
# one try: lock, one press, wait for the app's "window open" (the press was heard), shake until it is felt.
# The simulated phone is sometimes slow: a try it did not feel is done again (at most 7 tries for 3 hits).
hits(){ py info | tail -1 | grep -oE '"checks":[0-9]' | cut -d: -f2; }
n=0; while [ "${H:-0}" -lt 3 ] && [ $n -lt 7 ]; do n=$((n+1))
  lc; mark "try $n"; off 2; press; waitlog "window open" 10 && log "press heard" || log "press NOT heard"
  shakeUntil "practice\) detected" && log "try $n felt" || log "try $n NOT felt"
  mark "try $n end"; sleep 2.5; shot 03-try$n-lock; unlockSwipe; sleep 2.5; H=$(hits); log "checks $H"; shot 04-try$n-app
done
mark "practice done"; sleep 3; py click pwr-done; sleep 1.5
py openset; sleep 1; py rect pwr-row; sleep 3; py info; shot 05-settings-on; mark "settings on"
recStop part1

# part 2: the notification, then the locked phone
py ensure; lc
noanr
recStart part2
adb shell cmd statusbar expand-notifications; sleep 4; shot 06-notification; mark "notification shown"
adb shell cmd statusbar collapse; sleep 1.5
adb shell locksettings set-pin 1234
for a in 1 2 3; do
  lc; mark "lock $a"; off 5; press; waitlog "window open" 10 && log "press heard" || log "press NOT heard"; mark "power pressed $a"
  if shakeUntil "countdown start|notification countdown start"; then log "countdown opened by power + shake (attempt $a)"; break; fi
  log "power + shake: NO countdown (attempt $a)"; sleep 8; adb logcat -d -s ShomerLock:I | grep -q "countdown start" && break
done
mark "countdown A"; sleep 2.5; shot 07-countdown-A; sleep 1.5
tapCancel; waitlog "cancelled at" 8 || { sleep 1; tapCancel; waitlog "cancelled at" 8; }; mark "cancel A"; sleep 3; shot 08-after-cancel-A
# the lock-screen notification: "Need help? Tap here"
lc; adb shell input keyevent KEYCODE_WAKEUP; sleep 1.5
dump lock; XY=$(center lock 'Need help\? Tap here' com.android.systemui); log "entry at: $XY"
if [ -n "$XY" ]; then set -- $XY; mark "entry tap"; adb shell input tap $1 $2; fi
waitlog "countdown start" 10; mark "countdown B"; sleep 2.5; shot 09-countdown-B; sleep 1
tapCancel; waitlog "cancelled at" 8 || { sleep 1; tapCancel; waitlog "cancelled at" 8; }; mark "cancel B"; sleep 3; shot 10-after-cancel-B
recStop part2
[ -n "$AUD" ] && { kill -INT $AUD; sleep 1; mark "audio stop"; }
lc
adb shell locksettings clear --old 1234 || true
py ensure | tee $OUT/hits.txt
ls -la $OUT
