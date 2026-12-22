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
# Ringer SILENT (Samsung "Mute"): the emulator has no shell command that reaches SILENT, so persist it
# and restart the Android framework, which reads it back at start
adb shell cmd audio help > $OUT/cmd-audio-help.txt 2>&1 || true
adb shell settings put global mode_ringer 0; sleep 4; adb shell sync
echo "[setup] persisted mode_ringer=$(adb shell settings get global mode_ringer)" | tee -a $OUT/seg/setup.txt
adb shell stop; sleep 3; adb shell start
for i in $(seq 1 40); do sleep 5; reup; adb shell dumpsys audio 2>/dev/null | grep -q "mode (internal) = SILENT" && break; done
adb shell input keyevent KEYCODE_WAKEUP; adb shell wm dismiss-keyguard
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

# ── v459b (Dave's review): ringer SILENT, both volume buttons with the app open, and the in-app SOS
# button: the native screen within 1 s, alarm beeps + vibration, colour green -> amber -> red. ──
SEG=setup
# the restart can drop runtime grants: grant every permission the app asks for, so no dialog covers a test
for pm in $(adb shell dumpsys package $P | sed -n '/requested permissions:/,/install permissions:/p' | grep -oE 'android\.permission\.[A-Z_]+'); do adb shell pm grant $P $pm 2>/dev/null; done
adb shell dumpsys package $P | grep -E "POST_NOTIFICATIONS: granted|ACCESS_FINE_LOCATION: granted|CAMERA: granted" | tr -s ' ' | tee -a $OUT/seg/setup.txt
adb shell dumpsys deviceidle whitelist +$P | tee -a $OUT/seg/setup.txt   # no battery dialog over the test
adb shell am start -n $P/.MainActivity; for i in 1 2 3 4; do sleep 8; reup; done
py setup
py lang he
echo "[setup] ringer: $(adb shell dumpsys audio | grep -m1 -iE 'mode \(internal\)' | tr -s ' ')" | tee -a $OUT/seg/setup.txt
adb shell wm size 1080x2340; sleep 3
adb shell input keyevent KEYCODE_WAKEUP; adb shell wm dismiss-keyguard; sleep 1

# early / mid / late frames, taken ON the device (fast) with their times, pulled afterwards
shots(){ adb shell "sleep $2; for t in early mid late; do echo \$t \$(date +%s.%N); screencap -p /sdcard/s_\$t.png; [ \$t = late ] || sleep 2.4; done" > $OUT/seg/$SEG-shots.txt 2>&1 & }
pullshots(){ wait; for t in early mid late; do adb pull /sdcard/s_$t.png $OUT/shots/$1-$t.png >/dev/null; done; cat $OUT/seg/$SEG-shots.txt >> $OUT/seg/$SEG.txt; }

begin T4_silent_app_open_both_buttons
adb shell am start -n $P/.MainActivity; sleep 5; py lang he
volMix 8 & shots vol 2.8; wait; evidence; pullshots vol; sleep 4; py hits; notifs after
adb logcat -d -v epoch -s ShomerLock:I ShomerVol:I | grep -E "FIRE via|countdown opened|countdown start|countdown done|FIRE \(|web took" > $OUT/seg/$SEG-times.txt; end

begin T6_sos_button_in_app
adb shell am start -n $P/.MainActivity; sleep 5; py lang he
py sosbtn; shots btn 0.6; py webcd; wait; evidence; pullshots btn; sleep 4; py btnhits; notifs after
adb logcat -d -v epoch -s ShomerLock:I | grep -E "in-app SOS button|countdown start|countdown done|FIRE \(|web took" > $OUT/seg/$SEG-times.txt; end

adb shell wm size reset

python3 - $OUT <<'PY' | tee $OUT/RESULTS.txt
import os,re,sys
o=sys.argv[1]
def g(n): p=os.path.join(o,'seg',n+'.txt'); return open(p,encoding='utf-8',errors='ignore').read() if os.path.exists(p) else ''
c=lambda s,p: len(re.findall(p,s))
def num(s,label): return [int(x) for x in re.findall(re.escape(label)+r': (\d+)',s)]
def lat(t,a,b):
    ta=re.search(r'^\s*([\d.]+).*'+a,t,re.M); tb=re.search(r'^\s*([\d.]+).*'+b,t,re.M)
    return round(float(tb.group(1))-float(ta.group(1)),3) if ta and tb else None
print([l for l in g('setup').splitlines() if 'ringer' in l][-1:])
def shotsec(name, startpat):
    t=g(name+'-times'); st=re.search(r'^\s*([\d.]+).*'+startpat,t,re.M); out=[]
    for m in re.finditer(r'^(early|mid|late) ([\d.]+)',g(name),re.M):
        out.append('%s %.1fs'%(m.group(1),float(m.group(2))-float(st.group(1))) if st else m.group(1)+' ?')
    return out
print('SHOTS vol (seconds into the countdown):', shotsec('T4_silent_app_open_both_buttons','countdown start'))
print('SHOTS btn (seconds into the countdown):', shotsec('T6_sos_button_in_app','countdown start'))
s=g('T4_silent_app_open_both_buttons'); t=g('T4_silent_app_open_both_buttons-times')
au=num(s,'alarm-usage players started'); vb=num(s,'alarm-usage vibrations'); L=lat(t,'FIRE via','countdown start')
rs='mode (internal) = SILENT' in s
ok=rs and c(s,'FIRE via activity')==1 and c(s,'countdown start')==1 and c(s,'countdown done')==1 and c(s,'web took SOS: lock')==1 and L is not None and L<1.0 and au and au[0]>0 and vb and vb[0]>0
print('%s  T4 silent, app open, both buttons -> native screen in %ss -> SOS | alarm players %s, alarm vibrations %s | %s'%('PASS' if ok else 'FAIL',L,au,vb,re.findall(r'ringer: [^\n]*|FIRE via \w+|countdown start[^\n]*|countdown done at \d+ ms|web took SOS: \w+|web triggerSOS hits=\d+',s)))
s=g('T6_sos_button_in_app'); t=g('T6_sos_button_in_app-times'); L=lat(t,'in-app SOS button','countdown start')
au=num(s,'alarm-usage players started')
ok=c(s,'countdown start \\(\\d+ s, \\w+, button\\)')==1 and 'web countdown=false' in s and c(s,'web took SOS: button')==1 and 'activate=1' in s and au and au[0]>0
print('%s  T6 in-app SOS button -> same native screen (no web countdown) in %ss -> SOS goes out at once | %s'%('PASS' if ok else 'FAIL',L,re.findall(r'countdown start[^\n]*|web countdown=\w+[^\n]*|countdown done at \d+ ms|FIRE \(\w+\)|web took SOS: \w+|activate=\d+[^\n]*',s)))
PY
ls -la $OUT/shots
