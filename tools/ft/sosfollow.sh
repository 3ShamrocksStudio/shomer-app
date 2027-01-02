#!/usr/bin/env bash
# (c) 2027 3Shamrocks Studio (Dave Markovich). All rights reserved.
mkdir -p out; P=il.co.shomerapp; L=$1; shift; adb wait-for-device; adb root; sleep 4; adb wait-for-device; adb shell settings put system screen_off_timeout 1800000; adb shell settings put global hide_error_dialogs 1; adb shell settings put secure location_mode 3
bash .github/demo/netwall.sh check || exit 1
for p in 8870 9001; do adb reverse tcp:$p tcp:$p; done; adb uninstall $P >/dev/null 2>&1; adb install -g /tmp/apk/app.apk
W=$(printf %s "$ONLY" | grep -oE '\[only [a-z ,]+\]' | sed 's/\[only //; s/\]//; s/,/ /g'); if [ -n "$W" ]; then T=""; for x in "$@"; do case " $W " in *" $x "*) T="$T $x";; esac; done; [ -n "$T" ] || { echo "nothing asked here"; exit 0; }; else T="$*"; fi
timeout 3900 python3 -u tools/ft/sosfollow.py $L $T 2>&1 | tee out/result.txt; adb logcat -d -b crash | head -20; grep -q 'TOTAL.* 0 failed' out/result.txt
