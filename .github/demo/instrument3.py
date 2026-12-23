"""Test build only: the simulated phone has no earpiece, so its phone app never darkens the screen at the ear. This lets the
test hold the same Android lock a phone app holds in a call (PROXIMITY_SCREEN_OFF_WAKE_LOCK), released the same way when the
call ends (the screen waits for the ear to leave). SHOMER's own code is not told. (c) 2026 3Shamrocks Studio (Dave Markovich).
All rights reserved."""
p='native/shomer-android/android/app/src/main/java/il/co/shomerapp/ShakeService.java'; s=open(p,encoding='utf-8').read()
a='      LockSos.log("power + shake listening (display)");\n'
assert s.count(a)==1
s=s.replace(a,a+'''      if (earRx == null) { earRx = new BroadcastReceiver() { PowerManager.WakeLock l; @Override public void onReceive(Context c, Intent i) { try {
          if (l == null) l = ((PowerManager) c.getSystemService(Context.POWER_SERVICE)).newWakeLock(PowerManager.PROXIMITY_SCREEN_OFF_WAKE_LOCK, "test:ear");
          if (i.getBooleanExtra("on", false)) { if (!l.isHeld()) l.acquire(120000); } else if (l.isHeld()) l.release(PowerManager.RELEASE_FLAG_WAIT_FOR_NO_PROXIMITY);
          LockSos.log("TEST ear lock " + l.isHeld()); } catch (Throwable e) { LockSos.log("TEST ear lock " + e); } } };
        IntentFilter ef = new IntentFilter("test.EAR"); if (Build.VERSION.SDK_INT >= 33) getApplicationContext().registerReceiver(earRx, ef, Context.RECEIVER_EXPORTED); else getApplicationContext().registerReceiver(earRx, ef); }
''').replace("  private void stopPwr() {","  private static BroadcastReceiver earRx;\n  private void stopPwr() {",1)
open(p,'w',encoding='utf-8').write(s); print('ear lock added')
