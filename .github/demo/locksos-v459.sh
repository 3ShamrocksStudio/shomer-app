#!/usr/bin/env bash
# v459 PLAY-SAFE: the countdown cannot be missed in Mute, cancels from the lock screen, and its
# notification never loops. Android 14 emulator, keys written to the input device (sendevent, root).
# No SOS reaches anyone (triggerSOS stub). (c) 2026 3Shamrocks Studio (Dave Markovich). All rights reserved.
bash "$(dirname "$0")/netwall.sh" check || exit 1   # the live service is refused for the whole run
set -x
OUT=locksos-out; mkdir -p $OUT/seg $OUT/shots
APK=native/android/app/build/outputs/apk/debug/app-debug.apk
P=il.co.shomerapp; D=.github/demo
reup(){ adb get-state 2>/dev/null | grep -q device && return; for k in 1 2 3; do adb kill-server; sleep 2; adb start-server; timeout 90 adb wait-for-device && adb get-state | grep -q device && return; done; }
adb wait-for-device; adb root; sleep 5; adb wait-for-device; reup
adb shell getevent -pl 2>/dev/null > $OUT/getevent.txt
VOLDEV=$(python3 - $OUT/getevent.txt <<'PY'
import sys,re
dev=None
for l in open(sys.argv[1],errors='ignore'):
    m=re.match(r'add device \d+: (\S+)',l)
    if m: dev=m.group(1)
    if 'KEY_VOLUMEDOWN' in l and dev: print(dev); break
PY
)
adb shell settings put system screen_off_timeout 1800000
adb install -r -g "$APK"; adb shell pm grant $P android.permission.POST_NOTIFICATIONS
volMix(){ local n=$1; adb shell "for i in \$(seq 1 $n); do k=115; [ \$((i % 2)) -eq 0 ] && k=114; sendevent $VOLDEV 1 \$k 1; sendevent $VOLDEV 0 0 0; sleep 0.06; sendevent $VOLDEV 1 \$k 0; sendevent $VOLDEV 0 0 0; sleep 0.14; done"; }
py(){ timeout 150 python3 -u $D/locksos.py "$@" 2>&1 | grep -v "^sockets\|^pages\|devtools not ready" | tee -a $OUT/seg/$SEG.txt; }
dump(){ adb shell uiautomator dump /sdcard/ui.xml >/dev/null 2>&1; adb shell cat /sdcard/ui.xml > $OUT/ui-$1.xml; }
# centre of the first node with this text (optionally only in this package)
center(){ python3 - "$OUT/ui-$1.xml" "$2" "$3" <<'PY'
import re,sys
x=open(sys.argv[1],encoding='utf-8',errors='ignore').read(); pk=sys.argv[3] if len(sys.argv)>3 else ''
for m in re.finditer(r'<node [^>]*>',x):
    n=m.group(0); t=re.search(r' text="([^"]*)"',n); g=re.search(r' package="([^"]*)"',n)
    if t and re.fullmatch(sys.argv[2],t.group(1)) and (not pk or (g and g.group(1)==pk)):
        b=list(map(int,re.findall(r'\d+',re.search(r'bounds="([^"]*)"',n).group(1)))); print((b[0]+b[2])//2,(b[1]+b[3])//2); break
PY
}
lockphone(){ adb shell input keyevent KEYCODE_SLEEP; sleep 2; adb shell input keyevent KEYCODE_WAKEUP; sleep 3; }
# any app language: the app may switch it back to its own (the web layer sends it)
entry(){ echo 'SH✡MER פעיל. הקישו ל-SOS|SH✡MER is on. Tap for SOS|SH✡MER يعمل. انقروا لـ SOS'; }
cancelText(){ echo "ביטול, אני בסדר|Cancel, I.m OK|إلغاء، أنا بخير"; }
evidence(){ adb shell dumpsys audio > $OUT/audio-$SEG.txt; adb shell dumpsys vibrator_manager > $OUT/vib-$SEG.txt
  echo "[$SEG] alarm-usage players started: $(grep -cE 'usage=USAGE_ALARM' $OUT/audio-$SEG.txt)" | tee -a $OUT/seg/$SEG.txt
  echo "[$SEG] alarm-usage vibrations: $(grep -ciE 'usage[=: ]*(ALARM|USAGE_ALARM)' $OUT/vib-$SEG.txt)" | tee -a $OUT/seg/$SEG.txt
  echo "[$SEG] ringer mode: $(grep -m2 -iE 'mode \((internal|external)\)|ringer.?mode' $OUT/audio-$SEG.txt | tr -s ' ' | tr '\n' ' ')" | tee -a $OUT/seg/$SEG.txt
  echo "[$SEG] keyguard: $(adb shell dumpsys window | grep -m1 -oE 'isKeyguardShowing=[a-z]+|mKeyguardShowing=[a-z]+')" | tee -a $OUT/seg/$SEG.txt
  echo "[$SEG] top: $(adb shell dumpsys activity activities | grep -m1 -oE 'topResumedActivity=[^ ]+ [^ ]+ [^ ]+')" | tee -a $OUT/seg/$SEG.txt; }
notifs(){ adb shell dumpsys notification --noredact > $OUT/notif-$SEG-$1.txt
  echo "[$SEG] $1: permanent entry (id=2) $(grep -cF 'pkg=il.co.shomerapp user=UserHandle{0} id=2 ' $OUT/notif-$SEG-$1.txt), countdown (id=12) $(grep -cF 'pkg=il.co.shomerapp user=UserHandle{0} id=12 ' $OUT/notif-$SEG-$1.txt)" | tee -a $OUT/seg/$SEG.txt; }
begin(){ reup; SEG=$1; echo "=== $1 ===" | tee -a $OUT/steps.log; timeout 60 python3 -u $D/locksos.py cancel >/dev/null 2>&1; adb shell am start -a android.intent.action.MAIN -c android.intent.category.HOME >/dev/null 2>&1; sleep 3; py ensure; adb logcat -c; adb shell log -t ShomerLock "=== $1 ==="; }
end(){ sleep 1; adb logcat -d -s ShomerLock:I ShomerVol:I AndroidRuntime:E 2>/dev/null | grep -E "ShomerLock|ShomerVol|FATAL|AndroidRuntime" >> $OUT/seg/$SEG.txt; }
tapEntry(){ dump $SEG-lock; XY=$(center $SEG-lock "$(entry $1)"); echo "[$SEG] entry at: $XY" | tee -a $OUT/seg/$SEG.txt; [ -n "$XY" ] && adb shell input tap $XY; }
# uiautomator never sees the countdown (its animations never let the screen go idle), so Cancel is
# tapped where the gold pill always is: centred, 347 px above the bottom (1080 wide, 420 dpi)
scrH(){ adb shell wm size | grep -oE '[0-9]+x[0-9]+' | tail -1 | cut -dx -f2; }
tapCancel(){ local y=$(( $(scrH) - 347 )); echo "[$SEG] cancel tapped at: 540 $y" | tee -a $OUT/seg/$SEG.txt; adb shell input tap 540 $y; }

SEG=setup
adb shell am start -n $P/.MainActivity; for i in 1 2 3 4; do sleep 8; reup; done
py setup
# Mute (Samsung "Mute" = ringer silent): ring volume to 0, then one more step down = silent
adb shell cmd media_session volume --stream 2 --set 0 2>&1 | tail -1 | tee -a $OUT/seg/setup.txt || true
adb shell media volume --stream 2 --set 0 2>&1 | tail -1 | tee -a $OUT/seg/setup.txt || true
adb shell cmd media_session volume --stream 2 --adj lower 2>&1 | tail -1 | tee -a $OUT/seg/setup.txt || true
adb shell dumpsys audio | grep -m2 -iE "mode \((internal|external)\)" | tee -a $OUT/seg/setup.txt
adb shell locksettings set-pin 1234

begin T1_mute_locked_tap_cancel
lockphone; tapEntry en; sleep 1.5; evidence; adb exec-out screencap -p > $OUT/t1-countdown.png
tapCancel en; sleep 3; notifs after
# the entry again: a NEW countdown, once, no loop
lockphone; tapEntry en; sleep 1.5; tapCancel en; sleep 3; notifs after2; end

begin T2_cancel_from_notification
lockphone; tapEntry en; sleep 3
adb shell cmd statusbar expand-notifications; sleep 2; dump t2-shade
NXY=$(center t2-shade "$(cancelText en)" com.android.systemui); echo "[$SEG] notification cancel action at: $NXY" | tee -a $OUT/seg/$SEG.txt
[ -n "$NXY" ] && adb shell input tap $NXY; sleep 3; adb shell cmd statusbar collapse; notifs after; end

begin T3_cancel_code_set
py setpin; lockphone; tapEntry en; sleep 1.5; tapCancel en; sleep 3; notifs after; end

begin T4_mute_app_open_both_buttons
adb shell locksettings clear --old 1234; adb shell input keyevent KEYCODE_WAKEUP; adb shell wm dismiss-keyguard; sleep 1
adb shell am start -n $P/.MainActivity; sleep 5
volMix 8; sleep 1.5; evidence; sleep 12; notifs after; end

begin T5_locked_volume_playsafe_info
adb shell locksettings set-pin 1234; lockphone; volMix 8; sleep 5; end

# screenshots, he and en, 1080x2340: the language goes straight into the app's prefs (root) and the
# countdown is started directly, so the web layer cannot switch the language back in between
adb shell wm size 1080x2340; sleep 3
for L in he en; do
  SEG=shot_$L
  adb shell am force-stop $P; sleep 1
  adb shell "sed -i -E 's#(<string name=\"app_lang\">)[a-z]+(</string>)#\\1$L\\2#' /data/data/$P/shared_prefs/shomer_native.xml; grep app_lang /data/data/$P/shared_prefs/shomer_native.xml" | tee -a $OUT/seg/$SEG.txt
  lockphone; adb shell am start -n $P/.SosCountdownActivity | tee -a $OUT/seg/$SEG.txt; sleep 3.2
  adb exec-out screencap -p > $OUT/shots/countdown-$L.png
  tapCancel; sleep 2; adb logcat -d -s ShomerLock:I | grep -E "countdown (start|cancelled)" | tail -2 >> $OUT/seg/$SEG.txt
done
adb shell wm size reset
adb shell locksettings clear --old 1234 || true

python3 - $OUT <<'PY' | tee $OUT/RESULTS.txt
import os,re,sys
o=sys.argv[1]
def g(n): p=os.path.join(o,'seg',n+'.txt'); return open(p,encoding='utf-8',errors='ignore').read() if os.path.exists(p) else ''
c=lambda s,p: len(re.findall(p,s))
def num(s,label):
    m=re.findall(re.escape(label)+r': (\d+)',s); return [int(x) for x in m]
s=g('T1_mute_locked_tap_cancel')
au=num(s,'alarm-usage players started'); vb=num(s,'alarm-usage vibrations')
ok=c(s,'countdown start')==2 and c(s,'countdown cancelled')==2 and c(s,'web took SOS')==0 and 'keyguard: isKeyguardShowing=true' in s.replace('mKeyguardShowing','isKeyguardShowing') and (au and au[0]>0) and (vb and vb[0]>0)
print('%s  T1 mute+locked: countdown over the lock screen, alarm audio + vibration, cancel sends nothing | start %d, cancelled %d, web SOS %d, alarm players %s, alarm vibrations %s'%('PASS' if ok else 'FAIL',c(s,'countdown start'),c(s,'countdown cancelled'),c(s,'web took SOS'),au,vb))
print('   ', ' / '.join(l.split('] ',1)[1] for l in s.splitlines() if l.startswith('[T1') and ('keyguard' in l or 'ringer' in l or 'top:' in l)))
nd=re.findall(r'(during|after|after2): permanent entry \(id=2\) (\d+), countdown \(id=12\) (\d+)',s)
ok=any(x[0]=='after' and x[1]!='0' and x[2]=='0' for x in nd) and any(x[0]=='after2' and x[2]=='0' for x in nd) and c(s,'countdown start')==2
print('%s  notification: after Cancel only the permanent entry; re-tap = one new countdown | %s'%('PASS' if ok else 'FAIL', nd))
s=g('T2_cancel_from_notification'); ok=c(s,'cancel from the notification')==1 and c(s,'countdown cancelled')==1 and c(s,'web took SOS')==0
print('%s  T2 "Cancel, I\'m OK" on the notification | %s'%('PASS' if ok else 'FAIL', re.findall(r'notification cancel action at: [^\n]*|cancel from the notification|countdown cancelled at \d+ ms',s)))
s=g('T3_cancel_code_set'); ok=c(s,'countdown cancelled')==1 and c(s,'web took SOS')==0
print('%s  T3 cancel code set: one-tap cancel of the countdown (no code, as in the app), nothing sent | %s'%('PASS' if ok else 'FAIL', re.findall(r'cancel code set: \w+|countdown cancelled at \d+ ms',s)))
s=g('T4_mute_app_open_both_buttons'); au=num(s,'alarm-usage players started'); ok=c(s,'FIRE via activity')==1 and c(s,'countdown start')==1 and c(s,'ShomerLock: FIRE')==1 and c(s,'web took SOS')==1
print('%s  T4 mute, app open, both buttons -> countdown -> SOS | %s, alarm players %s'%('PASS' if ok else 'FAIL', re.findall(r'FIRE via \w+|countdown start[^\n]*|countdown done at \d+ ms|web took SOS: \w+',s), au))
s=g('T5_locked_volume_playsafe_info'); print('INFO  T5 locked + volume on the play-safe build (no accessibility service) | presses %d, FIRE %d'%(c(s,'ShomerVol: press'),c(s,'ShomerVol: FIRE')))
for L in ('he','en'):
    s=g('shot_'+L); print('SHOT  %s: %s'%(L,' | '.join(re.findall(r'app_lang">\w+|countdown start \([^)]*\)|countdown cancelled at \d+ ms',s))))
PY
ls -la $OUT/shots
