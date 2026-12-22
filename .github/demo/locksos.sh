#!/usr/bin/env bash
# v454: lock-screen SOS on a real Android 14 emulator, happy paths and failure paths (a..j).
# See lock-sos-e2e.yml. No SOS reaches anyone: triggerSOS is a counter except in (h), which runs
# the real path in airplane mode on an emulator with no account and is wiped (pm clear) before the
# network comes back. Each test logs into its own segment; judge.py prints PASS/FAIL per test.
# (c) 2026 3Shamrocks Studio (Dave Markovich). All rights reserved.
bash "$(dirname "$0")/netwall.sh" check || exit 1   # the live service is refused for the whole run
set -x
OUT=locksos-out; mkdir -p $OUT/seg
APK=native/android/app/build/outputs/apk/debug/app-debug.apk
P=il.co.shomerapp
D=.github/demo
reup(){ adb get-state 2>/dev/null | grep -q device && return; for k in 1 2 3; do adb kill-server; sleep 2; adb start-server; timeout 90 adb wait-for-device && adb get-state | grep -q device && return; done; }
adb wait-for-device
adb shell settings put system screen_off_timeout 1800000
adb install -r -g "$APK"
adb shell pm grant $P android.permission.POST_NOTIFICATIONS || true
# a live log on the host, so a crash of the emulator itself still leaves its last lines
( while true; do adb logcat -v time 2>/dev/null >> $OUT/live-logcat.txt; sleep 3; done ) &
LIVELOG=$!
appup(){ adb shell am start -n $P/.MainActivity; for i in 1 2 3 4; do sleep 8; reup; done; adb shell pidof $P || { adb shell am start -n $P/.MainActivity; sleep 10; }; timeout 150 python3 -u $D/locksos.py setup | tee -a $OUT/drive.log; sleep 3; }
appup
py(){ timeout 90 python3 -u $D/locksos.py "$@" 2>&1 | grep -v "^sockets\|^pages" | tee -a $OUT/seg/$SEG.txt; }
# segment: clear logcat, run, then save this segment's log lines
# every test starts clean: no siren or countdown left from the one before, SHOMER's SOS screen
# (which stays above the lock screen after an SOS) sent home, shade closed
clean(){ timeout 60 python3 -u $D/locksos.py cancel >/dev/null 2>&1; adb shell cmd statusbar collapse; adb shell am start -a android.intent.action.MAIN -c android.intent.category.HOME >/dev/null 2>&1; sleep 2; }
begin(){ reup; SEG=$1; echo "=== $1 ===" | tee -a $OUT/steps.log; [ "$2" = nostub ] || clean; adb logcat -c; adb shell log -t ShomerLock "=== $1 ==="; [ "$2" = nostub ] || py ensure; }
end(){ sleep 1; adb logcat -d -s ShomerLock:I ShomerVol:I Capacitor/Console:I AndroidRuntime:E 2>/dev/null | grep -E "ShomerLock|ShomerVol|TEST triggerSOS|FATAL|AndroidRuntime" >> $OUT/seg/$SEG.txt; }
dump(){ adb shell uiautomator dump /sdcard/ui.xml >/dev/null 2>&1; adb shell cat /sdcard/ui.xml > $OUT/ui-$1.xml; }
center(){ python3 - "$OUT/ui-$1.xml" "$2" <<'PY'
import re,sys
x=open(sys.argv[1],encoding='utf-8',errors='ignore').read()
for m in re.finditer(r'<node [^>]*>',x):
    n=m.group(0); t=re.search(r' text="([^"]*)"',n); d=re.search(r'content-desc="([^"]*)"',n)
    if (t and re.fullmatch(sys.argv[2],t.group(1))) or (d and re.fullmatch(sys.argv[2],d.group(1))):
        b=list(map(int,re.findall(r'\d+',re.search(r'bounds="([^"]*)"',n).group(1)))); print((b[0]+b[2])//2,(b[1]+b[3])//2); break
PY
}
lockphone(){ adb shell input keyevent KEYCODE_SLEEP; sleep 2; adb shell input keyevent KEYCODE_WAKEUP; sleep 3; }
# find the SOS action on the lock screen (expanding the shade if needed): sets SX SY
findsos(){ local re=${2:-'SOS: tap here for help'}; dump $1; XY=$(center $1 "$re")
  # no shade expansion: a person looking at the lock screen sees only what is there
  echo "[$SEG] SOS action ($re) at: $XY" | tee -a $OUT/seg/$SEG.txt; set -- $XY; SX=$1; SY=$2; }
cancelxy(){ dump cd-$SEG; CXY=$(center cd-$SEG "${1:-Cancel, I.m OK}"); echo "[$SEG] Cancel at: $CXY" | tee -a $OUT/seg/$SEG.txt; }
POSTED='pkg=il.co.shomerapp user=UserHandle{0} id=2 '
notifstate(){ adb shell dumpsys notification --noredact > $OUT/notif-$1.txt; echo "[$SEG] guard notification present: $(grep -cF "$POSTED" $OUT/notif-$1.txt)" | tee -a $OUT/seg/$SEG.txt; }
resetsos(){ py cancel; sleep 14; adb shell cmd statusbar collapse; }
adb shell locksettings set-pin 1234
CANCEL="540 1800"   # the Cancel button fills the lower part of the countdown screen (1080x2400)

# ── T0 the notification carries the SOS action, public on the lock screen ──
begin T0_notification
notifstate t0; grep -nE "shomer_guard|vis=|actions=|SOS|contentIntent" $OUT/notif-t0.txt | head -30 >> $OUT/seg/$SEG.txt
lockphone; findsos t0; adb exec-out screencap -p > $OUT/t0-lockscreen.png
end

# ── (i) he / en / ar on the lock screen and on the countdown ──
for L in he ar en; do
  begin i_lang_$L
  py lang $L; sleep 3; lockphone
  case $L in he) RE='SOS: הקישו כאן לעזרה'; CR='ביטול, אני בסדר';; ar) RE='SOS: انقروا هنا للمساعدة'; CR='إلغاء، أنا بخير';; en) RE='SOS: tap here for help'; CR="Cancel, I.m OK";; esac
  findsos i$L "$RE"; adb exec-out screencap -p > $OUT/i-$L-lock.png
  # tap, read the countdown screen and press Cancel in one device command (well inside the 5 s)
  [ -n "$SX" ] && adb shell "input tap $SX $SY; sleep 0.7; screencap -p /sdcard/cd.png; uiautomator dump /sdcard/ui.xml >/dev/null; input tap $CANCEL"
  adb shell cat /sdcard/ui.xml > $OUT/ui-cd-$SEG.xml; adb exec-out cat /sdcard/cd.png > $OUT/i-$L-countdown.png
  CXY=$(center cd-$SEG "$CR"); echo "[$SEG] countdown cancel label ($CR) at: $CXY" | tee -a $OUT/seg/$SEG.txt
  grep -o 'text="[^"]*"' $OUT/ui-cd-$SEG.xml | grep -v 'text=""' | head -8 >> $OUT/seg/$SEG.txt
  sleep 6; end
done

# ── (b) Cancel at ~4.9 s: nothing sent ──
begin b_cancel_4900ms
# Cancel's position comes from the English countdown seen in (i); both taps are timed on the device
lockphone; findsos b
adb shell "input tap $SX $SY; sleep 3.0; input tap $CANCEL"   # an input tap takes ~1-1.5 s to land on this emulator: lands ~4.5 s in (logged)
sleep 5; py hits; end

# ── (a) 10 rapid taps on the notification action: one countdown, one SOS ──
begin a_ten_taps
lockphone; findsos a
adb shell "for i in 1 2 3 4 5 6 7 8 9 10; do input tap $SX $SY & sleep 0.08; done; wait"
sleep 9; py hits; end
resetsos

# ── (c1) screen turns off during the countdown ──
begin c1_screen_off
lockphone; findsos c1; adb shell input tap $SX $SY; sleep 1.5
adb shell input keyevent KEYCODE_SLEEP; sleep 8; adb shell input keyevent KEYCODE_WAKEUP; sleep 3
py hits; end
resetsos

# ── (c2) another app opened during the countdown ──
begin c2_other_app
lockphone; findsos c2; adb shell input tap $SX $SY; sleep 1.5
adb shell am start -a android.settings.SETTINGS; sleep 8
py hits; end
resetsos

# ── (c3) incoming call during the countdown ──
begin c3_incoming_call
lockphone; findsos c3; adb shell input tap $SX $SY; sleep 1.5
adb emu gsm call 5551234; sleep 8; adb emu gsm cancel 5551234; sleep 2
py hits; end
resetsos

# ── (d) shaking: running and walking for 60 s give nothing; 60 s of hard shaking gives at most 1 reveal ──
begin d1_running_60s
lockphone; python3 -u $D/shake.py 60 run >> $OUT/seg/$SEG.txt 2>&1; sleep 2; end
begin d2_walking_30s
python3 -u $D/shake.py 30 walk >> $OUT/seg/$SEG.txt 2>&1; sleep 2; end
begin d3_shaking_55s
python3 -u $D/shake.py 55 shake >> $OUT/seg/$SEG.txt 2>&1; sleep 3
adb shell dumpsys notification --noredact > $OUT/notif-d3.txt; echo "[$SEG] reveal notifications showing: $(grep -c 'shomer_reveal' $OUT/notif-d3.txt)" >> $OUT/seg/$SEG.txt
adb exec-out screencap -p > $OUT/d3-reveal.png
py hits; end

# ── (g) battery saver on: still works ──
begin g_battery_saver
adb shell settings put global low_power 1; adb shell cmd power set-mode 1 || true; sleep 2
lockphone; findsos g; adb shell input tap $SX $SY; sleep 9; py hits
adb shell cmd power set-mode 0 || true; adb shell settings put global low_power 0; end
resetsos

# ── (j) volume 5 presses, app open: fires once ──
begin j_volume_5
adb shell input keyevent KEYCODE_WAKEUP; sleep 1; adb shell input swipe 540 1900 540 500 300; sleep 1; adb shell input text 1234; adb shell input keyevent 66; sleep 2
adb shell am start -n $P/.MainActivity; sleep 5; adb shell dumpsys activity activities | grep -m1 -E "topResumedActivity|mResumedActivity" >> $OUT/seg/$SEG.txt
python3 -u $D/keys.py KEY_VOLUMEUP 5 >> $OUT/seg/$SEG.txt 2>&1   # hardware-level: `input keyevent` takes ~2 s per key on this emulator; sleep 4; py hits; end
resetsos

# ── (e1) Doze: the button stays ──
begin e1_doze nostub
adb shell dumpsys deviceidle force-idle | tee -a $OUT/seg/$SEG.txt; sleep 5; notifstate e1
adb shell dumpsys deviceidle unforce; end

# ── (e2) the system kills the process: START_STICKY brings the button back ──
begin e2_process_killed nostub
PID=$(adb shell pidof $P); adb shell run-as $P kill -9 $PID; echo "[$SEG] killed pid $PID" >> $OUT/seg/$SEG.txt
for i in $(seq 1 12); do sleep 10; adb shell dumpsys notification --noredact > $OUT/notif-e2.txt; grep -qF "$POSTED" $OUT/notif-e2.txt && { echo "[$SEG] back after ~$((i*10)) s, pid $(adb shell pidof $P)" >> $OUT/seg/$SEG.txt; break; }; done
notifstate e2; end

# ── (e3) reboot: before the first unlock, and after it ──
begin e3_reboot nostub
adb reboot; sleep 20; reup; adb wait-for-device
for i in $(seq 1 60); do [ "$(adb shell getprop sys.boot_completed | tr -d '\r')" = 1 ] && break; sleep 5; done
sleep 30; notifstate e3-before-unlock
adb shell input keyevent KEYCODE_WAKEUP; sleep 1; adb shell input swipe 540 1900 540 500 300; sleep 1; adb shell input text 1234; adb shell input keyevent 66
sleep 45; notifstate e3-after-unlock; end

# ── (f) notifications denied: the in-app prompt ──
begin f_no_notif_permission nostub
appup
adb shell pm revoke $P android.permission.POST_NOTIFICATIONS; sleep 3; appup
py perm; notifstate f
adb shell pm grant $P android.permission.POST_NOTIFICATIONS; end
appup

# ── (h) airplane mode: the real SOS path offline (no account on this emulator) ──
begin h_airplane nostub
py real
adb shell cmd connectivity airplane-mode enable; sleep 5
lockphone; findsos h; adb shell input tap $SX $SY; sleep 9
py state; sleep 14; py state; adb exec-out screencap -p > $OUT/h-offline.png
py stop; sleep 2
adb shell pidof $P >> $OUT/seg/$SEG.txt
end
adb shell pm clear $P   # the offline queue dies here, before the network is back
adb shell cmd connectivity airplane-mode disable

adb shell locksettings clear --old 1234 || true
timeout 60 adb logcat -d > $OUT/logcat.txt || true
kill $LIVELOG 2>/dev/null; pkill -f "adb logcat -v time" 2>/dev/null   # or the step never ends
python3 $D/judge.py $OUT | tee $OUT/RESULTS.txt
ls -la $OUT $OUT/seg
