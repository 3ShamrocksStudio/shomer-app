#!/usr/bin/env bash
# 253: a practice is left open and the phone restarts; the first power + shake afterwards must be a REAL countdown.
# (252 is the control: its practice flag is compared with a clock that restarts at boot.)
# Based on reboot-siren.sh, 252: the case Play flagged on Android 15. The phone restarts, SH✡MER is NOT opened, its service comes back
# from BOOT_COMPLETED, then one power press + a hard shake runs the countdown to the end and the siren
# service must start in the foreground. Passes only if nothing crashed and no start was refused.
# The emulator is offline from before the restart, is paired with nobody, and is thrown away: no SOS leaves it.
# (c) 2026 3Shamrocks Studio (Dave Markovich). All rights reserved.
bash "$(dirname "$0")/netwall.sh" check || exit 1   # the live service is refused for the whole run
set -x
OUT=locksos-out; mkdir -p $OUT/seg $OUT/shots
APK=native/android/app/build/outputs/apk/debug/app-debug.apk
P=il.co.shomerapp; D=.github/demo
adb wait-for-device; adb root; sleep 5; adb wait-for-device
adb shell "iptables -I OUTPUT ! -o lo -j REJECT; ip6tables -I OUTPUT ! -o lo -j REJECT"   # nothing leaves the emulator
echo "Android $(adb shell getprop ro.build.version.release) API $(adb shell getprop ro.build.version.sdk)" | tee $OUT/seg/setup.txt
adb shell settings put system screen_off_timeout 1800000
adb install -r -g "$APK"; adb shell pm grant $P android.permission.POST_NOTIFICATIONS
adb shell dumpsys deviceidle whitelist +$P
adb shell am start -n $P/.MainActivity; sleep 32
timeout 150 python3 -u $D/locksos.py setup 2>&1 | grep -v "^sockets\|^pages\|devtools not ready" | tee -a $OUT/seg/setup.txt
adb shell cmd connectivity airplane-mode enable; sleep 2
sleep 60   # the clock before the restart must be well ahead of the clock after it
timeout 60 python3 -u $D/locksos.py practiceopen 2>&1 | grep practice | tee -a $OUT/seg/setup.txt
adb shell am start -a android.intent.action.MAIN -c android.intent.category.HOME; sleep 2
adb reboot; sleep 12; adb wait-for-device; adb root; sleep 4; adb wait-for-device
adb shell "iptables -I OUTPUT ! -o lo -j REJECT; ip6tables -I OUTPUT ! -o lo -j REJECT"   # nothing leaves the emulator
for k in $(seq 1 60); do [ "$(adb shell getprop sys.boot_completed | tr -d '\r')" = "1" ] && break; sleep 2; done
sleep 30
echo "airplane mode after the restart: $(adb shell cmd connectivity airplane-mode)" | tee -a $OUT/seg/setup.txt
S=$OUT/seg/reboot.txt
adb logcat -d -s ShomerLock:I | grep -E "service restart|listening" | tee -a $S
echo "main screen ever opened since the restart: $(adb logcat -d -s ActivityTaskManager:I | grep -c 'shomerapp/.MainActivity')" | tee -a $S
echo "ShakeService running: $(adb shell dumpsys activity services $P | grep -c 'ServiceRecord.*ShakeService')" | tee -a $S
run(){ # $1 = round
  adb logcat -c
  adb shell dumpsys power | grep -q 'mWakefulness=Awake' && adb shell input keyevent 26; sleep 6
  adb shell input keyevent 26; sleep 0.8; python3 -u $D/shake.py 2.0 >> $S 2>&1
  sleep 4; adb exec-out screencap -p > $OUT/shots/countdown-$1.png
  sleep 11
  adb shell dumpsys activity services $P > $OUT/services-$1.txt
  adb exec-out screencap -p > $OUT/shots/after-$1.png
  adb logcat -d > $OUT/logcat-$1.txt
  { echo "--- round $1"; grep -E "ShomerLock" $OUT/logcat-$1.txt | grep -E "power|FIRE|countdown" ; 
    grep -E "FATAL EXCEPTION|ForegroundServiceStartNotAllowed|ForegroundServiceDidNotStart|FGS type .* not allowed|Process: $P" $OUT/logcat-$1.txt | head -20
    grep -A12 'ServiceRecord.*AlarmForegroundService' $OUT/services-$1.txt | grep -E "ServiceRecord|isForeground|foregroundServiceType|types=" ; } | tee -a $S
}
run 1
adb shell am force-stop $P 2>/dev/null; true
python3 - $OUT <<'PY' | tee $OUT/RESULTS.txt
import re,sys
o=sys.argv[1]; s=open(o+'/seg/reboot.txt',errors='ignore').read(); sv=open(o+'/services-1.txt',errors='ignore').read()
fired='FIRE (lock)' in s
crash=re.findall(r'FATAL EXCEPTION[^\n]*|ForegroundServiceStartNotAllowed[^\n]*|ForegroundServiceDidNotStart[^\n]*',s)
m=re.search(r'ServiceRecord[^\n]*AlarmForegroundService.*?(?=\n\s*\* ServiceRecord|\Z)',sv,re.S); blk=m.group(0) if m else ''
fg='isForeground=true' in blk
print('service back after the restart: %s'%('service restart after android.intent.action.BOOT_COMPLETED' in s))
print('power + shake ran the countdown to the end: %s'%fired)
print('siren service in the foreground: %s %s'%(fg,re.findall(r'types=0x[0-9a-f]+|foregroundServiceType=\S+',blk)))
print('crash or refused start lines: %d %s'%(len(crash),crash[:4]))
print('practice hits logged after the restart: %d'%len(re.findall('practice\) detected',open(o+'/logcat-1.txt',errors='ignore').read())))
print('%s  practice left open, restart, first power + shake is real'%('PASS' if fired and fg and not crash else 'FAIL'))
PY
