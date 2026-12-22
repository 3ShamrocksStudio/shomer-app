#!/usr/bin/env bash
# The worst case on purpose: a normal phone WITH internet, a fresh start, sign-up, a signed-up user, an SOS that runs
# out, a restart, and the app opened again. The wall must refuse every contact with the live service.
# (c) 2026 3Shamrocks Studio (Dave Markovich). All rights reserved.
set +x
bash .github/demo/netwall.sh check || exit 1
D=.github/demo; P=il.co.shomerapp; APK=native/android/app/build/outputs/apk/debug/app-debug.apk; mkdir -p locksos-out
ev(){ timeout 100 python3 -u $D/ev.py "$1" 2>&1 | tail -1; }
alive(){ q=$(adb shell pidof $P); [ "$q" = "$PID" ] && return; echo "!! process $PID -> ${q:-none}"
  adb shell dumpsys activity exit-info $P | grep -aE "reason=|description=|timestamp=" | head -9 | cut -c1-260
  adb logcat -d -b all | grep -aE "am_proc_died|am_kill|am_crash|Killing [0-9]+:|FATAL|Fatal signal|has died|Force stopping|Force finishing|WebViewUpdate|depends on provider|lowmemorykiller|OutOfMemory" | tail -25 | cut -c1-240
  [ -z "$q" ] && { adb shell am start -n $P/.MainActivity >/dev/null; sleep 40; }; PID=$(adb shell pidof $P); }
rep(){ alive; echo "-- after $1"; bash $D/netwall.sh report | tail -1; }
adb wait-for-device; adb root; sleep 5; adb wait-for-device; adb shell settings put system screen_off_timeout 1800000
echo "airplane mode: $(adb shell settings get global airplane_mode_on)"
adb install -r -g "$APK" | tail -1; adb shell dumpsys deviceidle whitelist +$P >/dev/null; adb shell am start -n $P/.MainActivity >/dev/null; sleep 45; PID=$(adb shell pidof $P); echo "app process $PID"; adb logcat -G 16M
echo "phone online: $(ev "navigator.onLine"), other sites reachable: $(ev "fetch('https://example.com/',{mode:'no-cors'}).then(()=>'yes',e=>'no '+e)")"
rep "a fresh start"
echo "sign-up: $(ev "(async()=>{user={name:'Tester',phone:'972541112233'};showSMSCodeScreen();await new Promise(r=>setTimeout(r,15000));return document.getElementById('ob-sms-status').textContent;})()")"; rep "asking for a sign-up code"
echo "signed up: $(ev "(async()=>{SS.onboarded=true;SS.user={name:'Tester',phone:'972541112233'};SS.consent={share:true,tos:true,ts:1};SS.lockSos={enabled:true,v:2};saveStore();await new Promise(r=>setTimeout(r,3000));location.reload();return 'yes';})()")"; sleep 60
echo "database client: $(ev "'ready='+FB.ready+' signed in='+!!FB._authReady+' location='+(userLat!=null)")"; rep "a signed-up start (presence)"
echo "SOS: $(ev "(async()=>{triggerSOS('button');await new Promise(r=>setTimeout(r,25000));return 'phase='+sosPhase+' waiting='+sosQueueRead().length;})()")"; sleep 30; rep "an SOS that ran out"
adb reboot; sleep 12; adb wait-for-device; for k in $(seq 1 60); do [ "$(adb shell getprop sys.boot_completed | tr -d '\r')" = 1 ] && break; sleep 2; done; sleep 75; rep "a restart, app not opened"
adb shell input keyevent KEYCODE_WAKEUP; adb shell wm dismiss-keyguard; adb shell am start -n $P/.MainActivity >/dev/null; sleep 60; echo "opened again: $(ev "'phase='+sosPhase+' waiting='+sosQueueRead().length+' online='+navigator.onLine")"; rep "opening the app with the SOS still running"
echo "=== final"; bash $D/netwall.sh report && echo "PASS nothing reached the live service" || echo "FAIL"
