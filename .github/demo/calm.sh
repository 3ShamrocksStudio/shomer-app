#!/usr/bin/env bash
# The calm SOS countdown: (1) the spoken lines with the phone's own voices, as files; (2) in the app: when the chime and
# the line play, that Cancel cuts the line, and that a language without a voice still gets the chime.
# Offline for part 2, triggerSOS is a stub: no SOS leaves the emulator. (c) 2026 3Shamrocks Studio (Dave Markovich).
set +x
OUT=locksos-out; mkdir -p $OUT/voice; R=$OUT/RESULTS.txt; : > $R; D=.github/demo; P=il.co.shomerapp
SDK=$ANDROID_HOME; BT=$(ls -d $SDK/build-tools/*/ | sort -V | tail -1); JAR=$(ls -d $SDK/platforms/android-*/android.jar | sort -V | tail -1)
adb wait-for-device; adb root; sleep 5; adb wait-for-device; adb shell settings put system screen_off_timeout 1800000
( cd $D/ttsprobe && mkdir -p o && javac -nowarn --release 11 -encoding UTF-8 -cp $JAR -d o M.java && ${BT}d8 --lib $JAR --min-api 26 --output o $(find o -name '*.class') \
 && ${BT}aapt2 link -o u.apk --manifest AndroidManifest.xml -I $JAR && (cd o && zip -q ../u.apk classes.dex) && ${BT}zipalign -f 4 u.apk p.apk \
 && keytool -genkeypair -keystore k.jks -storepass android -keypass android -alias a -dname CN=t -keyalg RSA -validity 30 2>/dev/null; ${BT}apksigner sign --ks k.jks --ks-pass pass:android p.apk ) 2>&1 | tail -5
adb install -r -g $D/ttsprobe/p.apk | tail -1; adb logcat -c; adb shell am start -n il.co.ttsprobe/.M >/dev/null
for k in $(seq 1 100); do sleep 4; adb logcat -d -s TTSPROBE:I | grep -q ALLDONE && break; done
adb logcat -d -s TTSPROBE:I | sed 's/.*TTSPROBE: //' | tee -a $R
for f in en_a en_b he_a he_b ar_a ar_b; do adb pull /sdcard/Android/data/il.co.ttsprobe/files/$f.wav $OUT/voice/ 2>&1 | tail -1; done
adb install -r -g native/android/app/build/outputs/apk/debug/app-debug.apk | tail -1; adb shell dumpsys deviceidle whitelist +$P
adb shell am start -n $P/.MainActivity >/dev/null; sleep 32
py(){ timeout 100 python3 -u $D/locksos.py "$@" 2>&1 | grep -v "^sockets\|^pages\|devtools not ready"; }
py setup; adb shell cmd connectivity airplane-mode enable; adb shell locksettings set-pin 1234
H=$(adb shell wm size | grep -oE '[0-9]+x[0-9]+' | tail -1 | cut -dx -f2); Y=$((H-347))
one(){ # lang, seconds to wait before Cancel
  adb shell input keyevent KEYCODE_WAKEUP; adb shell wm dismiss-keyguard; sleep 1; adb shell input text 1234; adb shell input keyevent 66; sleep 2
  adb shell am start -n $P/.MainActivity >/dev/null; sleep 4; py lang $1; sleep 1
  adb shell input keyevent KEYCODE_SLEEP; sleep 6; adb logcat -c; adb shell input keyevent 26; sleep 0.8; python3 -u $D/shake.py 2.0 >/dev/null 2>&1
  for k in $(seq 1 25); do adb logcat -d -s ShomerLock:I | grep -q "countdown start" && break; sleep 0.2; done
  sleep $2; adb shell input swipe 540 $Y 540 $Y 110; sleep 6
  echo "== $1, Cancel after about $2 s" | tee -a $R
  adb logcat -d -v time -s ShomerLock:I | grep -E "countdown [0-9]+ s left|voice|cancelled|FIRE|countdown start|chime" | awk '{print $2, substr($0,index($0,": ")+2)}' | tee -a $R
  adb logcat -d | grep -E "FATAL EXCEPTION|il.co.shomerapp.*Exception" | head -5 | tee -a $R
}
one en 8; one he 8; one ar 8; one en 2.2
true
