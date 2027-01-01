#!/usr/bin/env bash
# (c) 2027 3Shamrocks Studio (Dave Markovich). All rights reserved.
mkdir -p out; P=il.co.shomerapp.test; adb wait-for-device; adb root; sleep 4; adb wait-for-device; adb shell settings put system screen_off_timeout 1800000; adb shell settings put global hide_error_dialogs 1
bash .github/demo/netwall.sh check || exit 1
adb reverse tcp:9000 tcp:9000; adb reverse tcp:8870 tcp:8870; adb install -r -g /tmp/ci.apk; adb shell dumpsys package $P | grep -iE 'versionName|pathPrefix|shomer-app' | head -5
FT_ROOT=/tmp/www_ci FT_OUT=out timeout 1500 python3 -u tools/ft/phonetest/test.py 2>&1 | tee out/result.txt; adb logcat -d -b crash | head -20; exit 0
