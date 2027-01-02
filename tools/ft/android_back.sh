#!/usr/bin/env bash
# (c) 2027 3Shamrocks Studio (Dave Markovich). All rights reserved.
mkdir -p out; P=il.co.shomerapp; adb wait-for-device; adb root; sleep 4; adb wait-for-device; adb shell settings put system screen_off_timeout 1800000; adb shell settings put global hide_error_dialogs 1
adb shell pm disable-user --user 0 com.google.android.apps.nexuslauncher
bash .github/demo/netwall.sh check || exit 1
for w in live next door; do adb install -r -g /tmp/$w.apk; adb shell pm grant $P android.permission.POST_NOTIFICATIONS; adb shell dumpsys deviceidle whitelist +$P >/dev/null; timeout 900 python3 -u tools/ft/android_back.py $w; adb shell am force-stop $P; done
adb logcat -d -b crash | head -20; exit 0
