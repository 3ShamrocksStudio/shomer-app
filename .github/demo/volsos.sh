#!/usr/bin/env bash
# v453: volume-SOS on a real Android input pipeline (emulator). See volume-sos-e2e.yml.
bash "$(dirname "$0")/netwall.sh" check || exit 1   # the live service is refused for the whole run
set -x
OUT=volsos-out; mkdir -p $OUT
APK=native/android/app/build/outputs/apk/debug/app-debug.apk
P=il.co.shomerapp
adb wait-for-device
adb shell settings put system screen_off_timeout 1800000
adb install -r -g "$APK"
adb shell pm grant $P android.permission.POST_NOTIFICATIONS || true
adb shell appops set $P USE_FULL_SCREEN_INTENT allow || true
adb logcat -c
adb shell am start -n $P/.MainActivity
for i in 1 2 3 4; do sleep 10; adb devices | tee -a $OUT/devices.txt; adb get-state 2>/dev/null | grep -q device || { adb reconnect; adb wait-for-device; }; done
timeout 120 python3 -u .github/demo/volsos.py setup | tee $OUT/drive.log
sleep 3
adb shell run-as $P cat shared_prefs/shomer_native.xml > $OUT/prefs.xml 2>&1 || true
vol(){ adb shell dumpsys audio | grep -A8 -- "- STREAM_MUSIC:" | grep -m1 "streamVolume\|Current" ; }
# v453: presses are injected with `input keyevent` from a loop running ON the device: they go
# through InputManager -> PhoneWindowManager -> the app window / the media session, the same path
# as the hardware key (no root on this image for /dev/input). Each `input` call takes ~0.3-0.5 s,
# so these are steady presses; fast mashing (80-150 ms) is covered by the VolumeSeq JVM test.
code(){ [ "$1" = KEY_VOLUMEUP ] && echo 24 || echo 25; }
press(){ local c=$(code $1) n=$2; adb shell "for i in \$(seq 1 $n); do input keyevent $c; done"; }
hold(){ local c=$(code $1); adb shell "input keyevent --longpress $c"; }
mark(){ echo "=== $1 ===" | tee -a $OUT/steps.log; adb shell log -t ShomerVol "=== $1 ==="; }
cancel(){ timeout 60 python3 -u .github/demo/volsos.py cancel | tee -a $OUT/drive.log; sleep 2; }

mark "A foreground, WebView focused: 7 presses (VOLUP)"
vol | tee -a $OUT/steps.log
press KEY_VOLUMEUP 7
sleep 2; vol | tee -a $OUT/steps.log; adb shell run-as il.co.shomerapp cat shared_prefs/shomer_native.xml >> $OUT/steps.log 2>&1
sleep 0; vol | tee -a $OUT/steps.log
timeout 60 python3 -u .github/demo/volsos.py hits | tee -a $OUT/drive.log
cancel; sleep 16

mark "B foreground: 10 presses up/down mixed"
adb shell "for i in 1 2 3 4 5; do input keyevent 24; input keyevent 25; done"
sleep 2; timeout 60 python3 -u .github/demo/volsos.py hits | tee -a $OUT/drive.log
cancel; sleep 16

mark "C foreground: long press (1.5 s) then 3 presses = no fire"
hold KEY_VOLUMEDOWN
press KEY_VOLUMEDOWN 3
sleep 6

mark "D background (HOME): 6 presses "
adb shell input keyevent KEYCODE_HOME; sleep 4
press KEY_VOLUMEUP 6
sleep 3; cancel; sleep 16

mark "E screen off: 6 presses "
adb shell input keyevent KEYCODE_SLEEP; sleep 5
press KEY_VOLUMEDOWN 6
sleep 3; adb shell input keyevent KEYCODE_WAKEUP; sleep 2; cancel; sleep 4

mark "F volume at max, background: 6 x VOLUP"
adb shell input keyevent KEYCODE_HOME; sleep 2
adb shell media volume --stream 3 --set 15 >/dev/null 2>&1 || adb shell cmd media_session volume --stream 3 --set 15 || true
sleep 2
press KEY_VOLUMEUP 6
sleep 3; cancel

timeout 60 adb logcat -d > $OUT/logcat.txt || true
grep -E "ShomerVol|AndroidRuntime|FATAL" $OUT/logcat.txt > $OUT/shomervol.txt || true
cat $OUT/shomervol.txt
adb shell dumpsys media_session > $OUT/media_session.txt 2>&1 || true
ls -la $OUT
