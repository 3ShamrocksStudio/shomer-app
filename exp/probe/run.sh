#!/usr/bin/env bash
# Screen-off volume-key probe. Real key events written to the input device (sendevent, needs root),
# which is the same path a physical button takes. (c) 2026 3Shamrocks Studio (Dave Markovich).
set -x
OUT=probe-out; mkdir -p $OUT
P=exp.probe
adb wait-for-device; adb root; sleep 5; adb wait-for-device
adb shell getprop ro.build.version.sdk | tee $OUT/sdk.txt
adb shell getevent -pl > $OUT/getevent.txt 2>/dev/null
VOLDEV=$(awk '/add device/{d=$4} /KEY_VOLUMEDOWN/{print d; exit}' $OUT/getevent.txt); echo "dev=$VOLDEV" | tee -a $OUT/sdk.txt
adb shell settings put system screen_off_timeout 1800000
adb install -r -g exp/probe/app/build/outputs/apk/debug/app-debug.apk
adb shell settings put secure enabled_accessibility_services $P/$P.KeyA11y
adb shell settings put secure accessibility_enabled 1
sleep 5
mix(){ adb shell "for i in \$(seq 1 $1); do k=115; [ \$((i % 2)) -eq 0 ] && k=114; sendevent $VOLDEV 1 \$k 1; sendevent $VOLDEV 0 0 0; sleep 0.06; sendevent $VOLDEV 1 \$k 0; sendevent $VOLDEV 0 0 0; sleep 0.25; done"; }
vget(){ adb shell cmd media_session volume --stream 3 --get 2>&1 | tail -1; }
vset(){ adb shell cmd media_session volume --stream 3 --set $1 >/dev/null 2>&1 || adb shell media volume --stream 3 --set $1; }
scen(){ # mode label screen vol
  local mode=$1 lab=$2 scr=$3 v=$4
  adb shell input keyevent KEYCODE_WAKEUP; adb shell wm dismiss-keyguard; sleep 1
  adb shell am start -n $P/.Main --es mode $mode >/dev/null; sleep 3
  vset $v; sleep 1
  [ "$scr" = off ] && { adb shell input keyevent KEYCODE_SLEEP; sleep 4; }
  adb logcat -c
  echo "=== $lab mode=$mode screen=$scr vol_before=$(vget)" | tee -a $OUT/all.txt
  adb shell dumpsys power | grep -m1 -E "mWakefulness=" | tee -a $OUT/all.txt
  adb shell dumpsys audio | grep -m2 -iE "^\s*(mMusicActive|isMusicActive|Stream volumes)" | tee -a $OUT/all.txt
  if [ -n "$FAST" ]; then mixf 12; else mix 8; fi; sleep 2
  adb logcat -d -s EXP:I | grep EXP | tee -a $OUT/all.txt
  adb logcat -d | grep -iE "no associated routing session|MediaSessionService.*volume" | head -5 | tee -a $OUT/all.txt
  echo "vol_after=$(vget)" | tee -a $OUT/all.txt
  adb shell dumpsys power | grep -m1 -E "mWakefulness=" | tee -a $OUT/all.txt
}
mixf(){ adb shell "for i in \$(seq 1 $1); do k=115; [ \$((i % 2)) -eq 0 ] && k=114; sendevent $VOLDEV 1 \$k 1; sendevent $VOLDEV 0 0 0; sleep 0.05; sendevent $VOLDEV 1 \$k 0; sendevent $VOLDEV 0 0 0; sleep 0.07; done"; }
scen none none_off off 7
scen silent silent_off off 7
scen session session_off off 7
scen silent silent_off_at_max off 15
scen silent silent_off_at_zero off 0
FAST=1 scen silent silent_off_fast_12 off 7
# a secure lock (PIN) on, screen off
adb shell locksettings set-pin 1234
adb shell input keyevent KEYCODE_WAKEUP; sleep 1
adb shell am start -n $P/.Main --es mode silent >/dev/null 2>&1; sleep 2
adb shell input keyevent KEYCODE_SLEEP; sleep 4; adb logcat -c
echo "=== silent_off_PIN (service started before lock)" | tee -a $OUT/all.txt
mix 8; sleep 2; adb logcat -d -s EXP:I | grep EXP | tee -a $OUT/all.txt
adb shell dumpsys media_session | grep -iE "volume|active=|state=" | head -30 > $OUT/media_session.txt
adb shell dumpsys audio > $OUT/dumpsys_audio.txt
adb shell locksettings clear --old 1234 || true
python3 - <<'PY' | tee probe-out/SUMMARY.txt
import re
t=open('probe-out/all.txt',errors='ignore').read().split('=== ')[1:]
for s in t:
    head=s.splitlines()[0]
    print(head[:60].ljust(62),'POLL:',len(re.findall('POLL',s)),'SESSINFO:',len(re.findall('SESSINFO',s)),'OBS:',len(re.findall('OBS volume_music',s)), 'VOLUME_CHANGED:',len(re.findall('VOLUME_CHANGED',s)),'(screen-off:',len(re.findall('VOLUME_CHANGED.*interactive=false',s)),')',
          'a11y keys:',len(re.findall('A11Y key',s)),'(screen-off:',len(re.findall('A11Y key.*interactive=false',s)),')',
          'remote cb:',len(re.findall('REMOTE onAdjust',s)), re.findall(r'vol_after=\S*',s))
PY
