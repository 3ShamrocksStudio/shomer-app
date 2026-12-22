"""Test build only: the countdown screen logs every touch it receives and when Android finished opening it,
so a missed Cancel can be told apart: never delivered by the system, or delivered and ignored by the app.
(c) 2026 3Shamrocks Studio (Dave Markovich). All rights reserved."""
import sys
p='native/shomer-android/android/app/src/main/java/il/co/shomerapp/SosCountdownActivity.java'
s=open(p,encoding='utf-8').read()
a="  void cancelFromNotification()"
assert s.count(a)==1
s=s.replace(a,"""  private long tt() { return SystemClock.elapsedRealtime() - t0; }
  @Override public boolean dispatchTouchEvent(android.view.MotionEvent e) { boolean r = super.dispatchTouchEvent(e); LockSos.log("TOUCH action " + e.getActionMasked() + " y " + (int) e.getRawY() + " flags " + e.getFlags() + " handled " + r + " at " + tt() + " ms"); return r; }
  @Override public void onEnterAnimationComplete() { super.onEnterAnimationComplete(); LockSos.log("OPENED at " + tt() + " ms"); }
  @Override public void onWindowFocusChanged(boolean f) { super.onWindowFocusChanged(f); LockSos.log("FOCUS " + f + " at " + tt() + " ms"); }
"""+a)
open(p,'w',encoding='utf-8').write(s); print('instrumented')
