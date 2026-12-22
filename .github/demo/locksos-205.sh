#!/usr/bin/env bash
# build 205 screenshots (from the 202 script): the restyled countdown, early and late.
# v460 / build 202: the lock-screen entry shows the new text and a tap opens the countdown.
# (based on the v459 play-safe script): the countdown cannot be missed in Mute, cancels from the lock screen, and its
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
entry(){ echo 'צריכים עזרה\? הקישו כאן|Need help\? Tap here|تحتاجون مساعدة؟ انقروا هنا'; }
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
waitlog(){ for k in $(seq 1 20); do adb logcat -d -s ShomerLock:I | grep -q "$1" && return 0; sleep 0.5; done; return 1; }
scrH(){ adb shell wm size | grep -oE '[0-9]+x[0-9]+' | tail -1 | cut -dx -f2; }
tapCancel(){ local y=$(( $(scrH) - 347 )); echo "[$SEG] focus before cancel: $(adb shell dumpsys window | grep -m1 mCurrentFocus | tr -s ' ')" | tee -a $OUT/seg/$SEG.txt; echo "[$SEG] cancel tapped at: 540 $y" | tee -a $OUT/seg/$SEG.txt; adb shell input tap 540 $y; }

SEG=setup
adb shell dumpsys deviceidle whitelist +$P | tee -a $OUT/seg/setup.txt
adb shell am start -n $P/.MainActivity; for i in 1 2 3 4; do sleep 8; reup; done
py setup
adb shell locksettings set-pin 1234
for L in he en; do
  begin E_$L
  py lang $L; sleep 2
  lockphone; dump $SEG-lock; adb exec-out screencap -p > $OUT/shots/lock-$L.png
  python3 - $OUT/ui-$SEG-lock.xml <<'PY' | tee -a $OUT/seg/$SEG.txt
import re,sys
x=open(sys.argv[1],encoding='utf-8',errors='ignore').read()
for t in re.findall(r' text="([^"]*)"[^>]*package="com.android.systemui"',x):
    if any(k in t for k in ('עזרה','ספירה','help','countdown','مساعدة')): print('[lock text] '+t)
PY
  tapEntry $L; waitlog "countdown start"; sleep 1.5; adb exec-out screencap -p > $OUT/shots/countdown-$L.png
  tapCancel; waitlog "cancelled at" || { echo "[$SEG] second cancel tap" | tee -a $OUT/seg/$SEG.txt; tapCancel; }; sleep 1; evidence; sleep 2; notifs after; end
done
# v460: the Quick Settings tile, tapped with the phone locked
begin TILE
py lang he; sleep 2
adb shell cmd statusbar add-tile $P/.SosTileService 2>&1 | tee -a $OUT/seg/$SEG.txt
lockphone; adb shell cmd statusbar expand-settings; sleep 3
dump tile-qs; adb exec-out screencap -p > $OUT/shots/tile-qs-locked.png
TXY=$(center tile-qs 'SOS' com.android.systemui); echo "[$SEG] tile at: $TXY" | tee -a $OUT/seg/$SEG.txt
if [ -n "$TXY" ]; then adb shell input tap $TXY; else adb shell cmd statusbar click-tile $P/.SosTileService; echo "[$SEG] used click-tile" | tee -a $OUT/seg/$SEG.txt; fi
sleep 3; adb exec-out screencap -p > $OUT/shots/tile-countdown-locked.png
dump tile-after; echo "[$SEG] on screen after the tile: $(grep -oE '(text|content-desc)="[^"]+"' $OUT/ui-tile-after.xml | head -12 | tr '\n' ' ')" | tee -a $OUT/seg/$SEG.txt
echo "[$SEG] window focus: $(adb shell dumpsys window | grep -m2 -E 'mCurrentFocus|mFocusedApp' | tr -s ' ' | tr '\n' ' ')" | tee -a $OUT/seg/$SEG.txt
adb logcat -d | grep -iE "Background activity|BAL|SosCountdown|TileLifecycle|StatusBarIcon.*pending" | grep -i "shomer\|BAL_BLOCK" | tail -8 | tee -a $OUT/seg/$SEG.txt
tapCancel; sleep 1; evidence; sleep 2; notifs after; end
adb shell locksettings clear --old 1234 || true
python3 - $OUT <<'PY' | tee $OUT/RESULTS.txt
import os,re,sys
o=sys.argv[1]
want={'he':('צריכים עזרה? הקישו כאן','נפתחת ספירה קצרה, ואז השומרים שלכם מקבלים התראה עם המיקום. אפשר לבטל בלחיצה.'),'en':('Need help? Tap here','A short countdown starts, then your SHOMERs get an alert with your location. One tap cancels.')}
for L,(t1,t2) in want.items():
    p=os.path.join(o,'seg','E_'+L+'.txt'); s=open(p,encoding='utf-8',errors='ignore').read() if os.path.exists(p) else ''
    au=[int(x) for x in re.findall(r'alarm-usage players started: (\d+)',s)]; vb=[int(x) for x in re.findall(r'alarm-usage vibrations: (\d+)',s)]
    ok=bool(au) and au[0]>0 and ('[lock text] '+t1) in s and ('[lock text] '+t2) in s and len(re.findall(r'countdown start \(',s))==1 and len(re.findall('countdown cancelled at',s))==1 and 'web took SOS' not in s
    print('%s  %s: lock screen shows "%s" / "%s", tap opens the countdown, chime on the alarm stream (players %s, vibrations %s), Cancel sends nothing | %s'%('PASS' if ok else 'FAIL',L,t1,t2,au,vb,re.findall(r'\[lock text\][^\n]*|entry at: [^\n]*|countdown start[^\n]*|countdown cancelled at \d+ ms',s)))
s=open(os.path.join(o,'seg','TILE.txt'),encoding='utf-8',errors='ignore').read() if os.path.exists(os.path.join(o,'seg','TILE.txt')) else ''
ok='tile tapped, locked: true' in s and 'countdown over the lock screen: true' in s and 'keyguard: isKeyguardShowing=true' in s.replace('mKeyguardShowing','isKeyguardShowing') and len(re.findall(r'countdown start \(',s))==1 and len(re.findall('countdown cancelled at',s))==1 and 'web took SOS' not in s
print('%s  tile: tapped on the locked phone, countdown over the lock screen, Cancel sends nothing | %s'%('PASS' if ok else 'FAIL',re.findall(r'tile at: [^\n]*|used click-tile|tile tapped[^\n]*|countdown over the lock screen: \w+|keyguard: [^\n]*|countdown start[^\n]*|countdown cancelled at \d+ ms|tile open failed[^\n]*',s)))
for L in ('he','en'):
    p=os.path.join(o,'seg','E_'+L+'.txt'); t=open(p,encoding='utf-8',errors='ignore').read() if os.path.exists(p) else ''
    g=[float(x) for x in re.findall(r'gain (\d\.\d\d)',t)]
    ok=len(g)>=3 and abs(g[0]-0.30)<0.02 and all(b>a for a,b in zip(g,g[1:]))
    print('%s  chime %s: louder each second from ~30%% | gains %s'%('PASS' if ok else 'FAIL',L,g))
PY
