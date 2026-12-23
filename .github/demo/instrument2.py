"""Test build only: where the time goes between the start of the countdown screen and the moment it can take a touch.
(c) 2026 3Shamrocks Studio (Dave Markovich). All rights reserved."""
p='native/shomer-android/android/app/src/main/java/il/co/shomerapp/SosCountdownActivity.java'; s=open(p,encoding='utf-8').read()
def r(a,b):
    global s
    assert s.count(a)==1,(s.count(a),a); s=s.replace(a,b)
r("    super.onCreate(b);\n    try {\n      if (Build","    final long z0 = SystemClock.elapsedRealtime(); zz = z0; super.onCreate(b); zlog(\"super\");\n    try {\n      if (Build")
r("    try { buildUi(); }\n","    zlog(\"fonts\");\n    try { buildUi(); zlog(\"buildUi\"); }\n")
r("    alarm.start(fromNotif > 0","    zlog(\"alarm new\"); alarm.start(fromNotif > 0")
r("    postNotification();\n    t0 =","    zlog(\"alarm start\"); postNotification(); zlog(\"notification\");\n    t0 =")
r("    tick.run();\n  }\n","    tick.run(); zlog(\"first tick\");\n    final View dv = getWindow().getDecorView();\n    dv.getViewTreeObserver().addOnPreDrawListener(new android.view.ViewTreeObserver.OnPreDrawListener() { int n; public boolean onPreDraw() { if (n < 3) zlog(\"predraw \" + n); if (++n >= 3) dv.getViewTreeObserver().removeOnPreDrawListener(this); h.postAtFrontOfQueue(() -> { if (n < 4) zlog(\"drawn\"); }); return true; } });\n  }\n  private long zz; private void zlog(String w) { LockSos.log(\"TIME \" + w + \" +\" + (SystemClock.elapsedRealtime() - zz) + \" ms\"); }\n")
r("    tick.run(); zlog(","    h.postDelayed(whereCancel, 300); tick.run(); zlog(")
r("  private long zz;","""  private String wc = ""; private final Runnable whereCancel = new Runnable() { public void run() { try { int[] a = new int[2]; plate.getLocationOnScreen(a); android.view.View d = getWindow().getDecorView(); String w = (a[0] + plate.getWidth() / 2) + " " + (a[1] + plate.getHeight() / 2) + " size " + plate.getWidth() + "x" + plate.getHeight() + " window " + d.getWidth() + "x" + d.getHeight(); if (!w.equals(wc)) LockSos.log("CANCEL AT " + w); wc = w; } catch (Throwable e) {} h.postDelayed(this, 250); } };
  private long zz;""")
open(p,'w',encoding='utf-8').write(s); print('timing added')
