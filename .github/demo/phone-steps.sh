#!/usr/bin/env bash
# The owner's phone test, step by step, on a simulated phone, plus the mistakes that could happen in it.
# Every packet out of the emulator is rejected and the page only records its writes: nothing can reach anyone.
# (c) 2026 3Shamrocks Studio (Dave Markovich). All rights reserved.
bash "$(dirname "$0")/netwall.sh" check || exit 1   # the live service is refused for the whole run
set +x
OUT=locksos-out; mkdir -p $OUT/shots; R=$OUT/RESULTS.txt; : > $R; P=il.co.shomerapp; D=.github/demo
APK=native/android/app/build/outputs/apk/debug/app-debug.apk
say(){ echo "$*" | tee -a $R; }
wall(){ adb shell "iptables -C OUTPUT ! -o lo -j REJECT 2>/dev/null || iptables -I OUTPUT ! -o lo -j REJECT; ip6tables -C OUTPUT ! -o lo -j REJECT 2>/dev/null || ip6tables -I OUTPUT ! -o lo -j REJECT"; adb shell iptables -S OUTPUT | grep -c "! -o lo -j REJECT"; }
ev(){ timeout 100 python3 -u $D/ev.py "$1" 2>&1 | tail -1; }
logs(){ adb logcat -d -s ShomerLock:I; }
waitlog(){ local n=$(( $2 * 4 )); for k in $(seq 1 $n); do logs | grep -q "$1" && return 0; sleep 0.25; done; return 1; }
air(){ adb shell settings get global airplane_mode_on | tr -d '\r'; }
wifi(){ adb shell settings get global wifi_on | tr -d '\r'; }
NET="(()=>{var a=JSON.parse(localStorage.getItem('__net')||'[]');return a.filter(x=>x[1]==='ONLINE').map(x=>x.join(' ')).join(' || ')||'none';})()"
ST="'phase='+sosPhase+' waiting='+sosQueueRead().length+' live='+!!SS.sosLive+' strip='+document.getElementById('sos-strip').classList.contains('on')+' signedUp='+SS.onboarded+' powerShake='+pwrWanted()"
adb wait-for-device; adb root; sleep 5; adb wait-for-device
say "wall before the app is installed: $(wall)"
adb shell settings put system screen_off_timeout 1800000
adb install -r -g "$APK" | tail -1; adb shell pm grant $P android.permission.POST_NOTIFICATIONS; adb shell dumpsys deviceidle whitelist +$P >/dev/null
adb shell am start -n $P/.MainActivity >/dev/null; sleep 35
say "start: $(ev "$ST")"; adb shell locksettings set-pin 1234 >/dev/null
H=$(adb shell wm size | grep -oE '[0-9]+x[0-9]+' | tail -1 | cut -dx -f2); Y=$((H-347))
tap(){ adb shell input swipe 540 $Y 540 $Y 110; }
unlock(){ for k in 1 2 3 4 5 6; do adb shell dumpsys window | grep -q 'isKeyguardShowing=false' && return; adb shell input keyevent KEYCODE_WAKEUP; sleep 2; adb shell wm dismiss-keyguard; sleep 3; adb shell input text 1234; sleep 1; adb shell input keyevent 66; sleep 5; done; }
# lock, one short power press, shake
trigger(){ adb shell dumpsys power | grep -q 'mWakefulness=Awake' && adb shell input keyevent 26; sleep 6.5; adb logcat -c; adb shell input keyevent 26; sleep 0.8; python3 -u $D/shake.py 2.0 >/dev/null 2>&1; waitlog "countdown start" 7 || { say "FAIL $1: no countdown | $(logs | tail -3 | cut -c1-140 | tr '\n' ';')"; return 1; }; }
cancel(){ # name, wait
  trigger "$1" || return; sleep $2; adb exec-out screencap -p > $OUT/shots/$3.png; local n=0
  for k in 1 2 3 4; do tap; n=$k; waitlog "countdown cancelled" 1 && break; done
  logs | grep -q "countdown cancelled" && ! logs | grep -q "FIRE (" && say "PASS $1: cancelled on tap $n, $(logs | grep -oE 'line: (started|done|goes on[a-z ]*)' | sort -u | tr '\n' ',')" || say "FAIL $1"; }
say "== step 1: airplane mode"; adb shell cmd connectivity airplane-mode enable; sleep 4; say "airplane=$(air) wifi=$(wifi)"; adb shell input keyevent KEYCODE_HOME
say "== the filmed part: the switch off, then on, offline"
say "labels: $(ev "document.getElementById('pwr-lbl').textContent+' | '+document.getElementById('pwr-sub').textContent")"
say "switch: $(ev "(async()=>{var t=document.getElementById('pwr-tog');if(pwrWanted())t.click();await new Promise(r=>setTimeout(r,1500));var a=pwrWanted();await new Promise(r=>setTimeout(r,500));return 'off, wanted='+a;})()")"
adb shell input keyevent KEYCODE_HOME; adb shell input keyevent 26; sleep 6.5; adb logcat -c; adb shell input keyevent 26; sleep 0.8; python3 -u $D/shake.py 2.0 >/dev/null 2>&1; sleep 4; logs | grep -q "countdown start" && say "FAIL switch off still fires" || say "PASS switch off: nothing opens"
unlock; adb shell am start -n $P/.MainActivity >/dev/null; sleep 8; say "switch: $(ev "(async()=>{var t=document.getElementById('pwr-tog');t.click();await new Promise(r=>setTimeout(r,2000));return 'on, wanted='+pwrWanted();})()")"
say "notification: $(adb shell dumpsys notification --noredact | grep -A60 'pkg=il.co.shomerapp' | grep -E 'android.title=|android.text=|flags=' | head -4 | tr -s ' ' | tr '\n' ';')"; adb shell input keyevent KEYCODE_HOME
say "== step 2 and 3: locked, one press, shake, Cancel"; cancel "first Cancel" 4 s3a; cancel "Cancel near the end" 6.5 s3b
unlock; say "after: $(ev "$ST")"
say "== step 4: restart, unlock, wait a minute, lock, again"; adb reboot; sleep 12; adb wait-for-device; adb root; sleep 4; adb wait-for-device
for k in $(seq 1 60); do [ "$(adb shell getprop sys.boot_completed | tr -d '\r')" = 1 ] && break; sleep 2; done
say "airplane mode after the restart=$(air) wifi=$(wifi) wall=$(wall)"; sleep 6; unlock; sleep 60
cancel "Cancel after a restart" 2 s4a; cancel "Cancel after a restart, again" 3 s4b
say "== the mistake: Cancel is missed, the siren starts"
unlock; adb shell am start -n $P/.MainActivity >/dev/null; sleep 12; trigger "missed Cancel"; waitlog "FIRE (" 14 && say "the siren case started"; sleep 8; unlock; sleep 6; adb exec-out screencap -p > $OUT/shots/miss-1.png
say "running, offline: $(ev "$ST")"
say "stop button on screen: $(ev "(()=>{var b=document.getElementById('ss-cancel')||document.getElementById('sosr-cancel');var r=b.getBoundingClientRect();b.click();return b.textContent.trim()+' '+Math.round(r.width)+'x'+Math.round(r.height);})()")"; sleep 1.5; adb exec-out screencap -p > $OUT/shots/miss-2.png
say "asks for the code: $(ev "document.getElementById('sos-pin').classList.contains('on')+' '+document.getElementById('pin-ttl').textContent")"
say "code typed: $(ev "(()=>{'1234'.split('').forEach(d=>{var b=[...document.querySelectorAll('#sos-pin button')].find(x=>x.textContent.trim()===d);b.click();});var ok=[...document.querySelectorAll('#sos-pin button')].find(x=>x.textContent.trim()==='✓'||/✓/.test(x.textContent));if(document.getElementById('sos-pin').classList.contains('on')&&ok)ok.click();return document.getElementById('sos-pin').classList.contains('on')?'still open':'closed';})()")"; sleep 3
S="$(ev "$ST")"; adb exec-out screencap -p > $OUT/shots/miss-3.png; echo "$S" | grep -q "phase=idle waiting=0 live=false strip=false" && say "PASS stopped with the code, offline: $S" || say "FAIL stop: $S"
say "siren: $(adb shell dumpsys activity services $P | grep -c 'ServiceRecord.*AlarmForegroundService') running"
say "== step 6: airplane mode off (writes are recorded, not sent)"; adb shell cmd connectivity airplane-mode disable; sleep 45; adb shell am start -n $P/.MainActivity >/dev/null; sleep 25
say "online=$(ev "navigator.onLine") wall=$(wall)"; W="$(ev "$NET")"; say "would have been sent after a stopped SOS: $W"
echo "$W" | grep -qE '"level":"alarm"|/sos/|PUT /invites|sosPush|palerts' && say "LOOK: something left" || say "PASS no alert would leave"
say "after a reload: $(adb shell am force-stop $P; sleep 2; adb shell am start -n $P/.MainActivity >/dev/null; sleep 25; ev "$ST")"; say "would have been sent after the reload: $(ev "$NET")"
say "== control: the SOS is NOT stopped before airplane mode goes off"; ev "localStorage.removeItem('__net')" >/dev/null; adb shell cmd connectivity airplane-mode enable; sleep 4; trigger "control"; waitlog "FIRE (" 14; sleep 15; unlock; sleep 5; say "running: $(ev "$ST")"
adb shell cmd connectivity airplane-mode disable; sleep 60; say "control, would have been sent: $(ev "$NET" | cut -c1-900)"
