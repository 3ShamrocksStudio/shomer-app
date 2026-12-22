#!/usr/bin/env bash
# The app's process went away once in a while about two minutes after the first start on an ONLINE simulated phone.
# Watch the process second by second and print who ended it. (c) 2026 3Shamrocks Studio (Dave Markovich). All rights reserved.
bash "$(dirname "$0")/netwall.sh" check || exit 1   # the live service is refused for the whole run
set +x
D=.github/demo; P=il.co.shomerapp; APK=native/android/app/build/outputs/apk/debug/app-debug.apk; mkdir -p locksos-out
ev(){ timeout 60 python3 -u $D/ev.py "$1" 2>&1 | tail -1 | cut -c1-120; }
adb wait-for-device; adb root; sleep 5; adb wait-for-device; adb shell settings put system screen_off_timeout 1800000; adb logcat -G 16M
adb install -r -g "$APK" | tail -1; adb logcat -c; adb shell am start -n $P/.MainActivity >/dev/null; sleep 3; p=$(adb shell pidof $P); echo "started pid $p"
watch(){ for i in $(seq 1 $1); do q=$(adb shell pidof $P); if [ "$q" != "$p" ]; then echo "!! t=${SECONDS}s pid $p -> ${q:-none}"
  adb logcat -d -b all | grep -aE "am_proc_died|am_kill|am_crash|am_proc_start.*shomer|Killing [0-9]+:|FATAL|Fatal signal|has died|Force stopping|PackageManager.*(installed|replaced|Update)|WebViewUpdate|package.*webview|dynamite|depends on provider|lowmemory" | grep -aE "$p|shomer|webview|WebView|FATAL|provider" | tail -20 | cut -c1-240
  adb shell dumpsys activity exit-info $P | grep -aE "reason=|description=|timestamp=" | head -8 | cut -c1-240; adb logcat -c; p=$q; [ -z "$q" ] && { adb shell am start -n $P/.MainActivity >/dev/null; sleep 4; p=$(adb shell pidof $P); }; fi; sleep 2; done; }
watch 60; echo "A: only open, 2+ minutes: done"
echo "code: $(ev "(async()=>{user={name:'Tester',phone:'972541112233'};showSMSCodeScreen();await new Promise(r=>setTimeout(r,10000));return 'ok';})()")"; watch 40; echo "B: code asked: done"
echo "reload: $(ev "(async()=>{SS.onboarded=true;SS.user={name:'Tester',phone:'972541112233'};SS.consent={share:true,tos:true,ts:1};SS.lockSos={enabled:true,v:2};saveStore();await new Promise(r=>setTimeout(r,3000));location.reload();return 'yes';})()")"; watch 60; echo "C: signed up: done"
echo "== exits"; adb shell dumpsys activity exit-info $P | grep -aE "reason=|description=|timestamp=" | cut -c1-240
