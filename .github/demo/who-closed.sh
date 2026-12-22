#!/usr/bin/env bash
# The app's process went away once in a while about two minutes after the first start on an ONLINE simulated phone.
# Watch the process second by second and print who ended it. (c) 2026 3Shamrocks Studio (Dave Markovich). All rights reserved.
bash "$(dirname "$0")/netwall.sh" check || exit 1   # the live service is refused for the whole run
set +x
D=.github/demo; P=il.co.shomerapp; APK=native/android/app/build/outputs/apk/debug/app-debug.apk; mkdir -p locksos-out
ev(){ timeout 60 python3 -u $D/ev.py "$1" 2>&1 | tail -1 | cut -c1-120; }
adb wait-for-device; adb root; sleep 5; adb wait-for-device; adb shell settings put system screen_off_timeout 1800000; adb logcat -G 16M
adb install -r -g "$APK" | tail -1; adb logcat -c; adb shell dumpsys deviceidle whitelist +$P >/dev/null; adb shell am start -n $P/.MainActivity >/dev/null; for i in 1 2 3 4 5 6 7 8 9 10; do p=$(adb shell pidof $P); [ -n "$p" ] && break; sleep 0.5; done; echo "started pid $p"
watch(){ for i in $(seq 1 $1); do q=$(adb shell pidof $P); if [ "$q" != "$p" ]; then echo "!! t=${SECONDS}s pid $p -> ${q:-none}"
  adb logcat -d -b all | grep -aE "am_proc_died|am_kill|am_crash|am_proc_start.*shomer|Killing [0-9]+:|FATAL|Fatal signal|has died|Force stopping|PackageManager.*(installed|replaced|Update)|WebViewUpdate|package.*webview|dynamite|depends on provider|lowmemory" | grep -aE "$p|shomer|webview|WebView|FATAL|provider" | grep -vE "WebViewUpdateService|SystemServerTiming" | tail -30 | cut -c1-240
  adb shell dumpsys activity exit-info $P | grep -aE "reason=|description=|timestamp=" | head -8 | cut -c1-240; adb logcat -c; p=$q; [ -z "$q" ] && { adb shell am start -n $P/.MainActivity >/dev/null; sleep 4; p=$(adb shell pidof $P); }; fi; sleep 2; done; }
SECONDS=0; watch 50; echo "A: only open: page $(ev "document.readyState")"
adb shell dumpsys activity activities | grep -aE "topResumedActivity|ResumedActivity" | head -2; echo "== exits"; adb shell dumpsys activity exit-info $P | grep -aE "reason=|description=|timestamp=" | cut -c1-260; echo "== END"
