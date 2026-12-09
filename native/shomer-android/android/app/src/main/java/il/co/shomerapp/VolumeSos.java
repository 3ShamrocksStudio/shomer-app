package il.co.shomerapp;

import android.content.Context;
import android.os.SystemClock;

/**
 * v448: SOS by pressing a volume key 5 times (Dave, 9 Dec 2026). Replaces button + shake, which
 * failed twice on a real phone, and works for someone who cannot move their arms.
 *
 * Presses reach this class from two places, both on the main thread:
 *  - MainActivity.dispatchKeyEvent while SHOMER is on screen (the key event carries its repeat count);
 *  - the remote-volume MediaSession that ShakeService keeps active, which is where Android sends the
 *    volume keys when SHOMER is in the background or the screen is off (no repeat count there, so a
 *    held key is recognised by its 50 ms auto-repeat rhythm).
 * Five presses of either key inside WINDOW_MS start the same native 10 s pre-alarm a shake did, then
 * the normal SOS flow. The system volume is never touched: both routes consume the key.
 *
 * Test mode (set from the web layer for 90 s at most) reports the live count to the page and never
 * fires anything.
 */
final class VolumeSos {
  static final int PRESSES = 5;
  static final long WINDOW_MS = 3000;     // the five presses must land inside this window
  static final long REPEAT_MS = 90;       // closer than this is a key auto-repeat (held key), never a finger
  static final String PREF = "vol_sos_enabled";

  /** elapsedRealtime until which test mode is on (0 = off). */
  static volatile long testUntil = 0;

  private static int count;
  private static long first, lastRaw = -1;

  private VolumeSos() {}

  static boolean enabled(Context c) {
    try { return c.getSharedPreferences(ShakeService.PREFS, Context.MODE_PRIVATE).getBoolean(PREF, false); }
    catch (Throwable e) { return false; }
  }

  static boolean testing() { return SystemClock.elapsedRealtime() < testUntil; }

  /** Should a volume key be taken by SHOMER (and the volume left alone)? */
  static boolean active(Context c) { return testing() || enabled(c); }

  static synchronized void reset() { count = 0; first = 0; }

  /** Count one key-down. Returns the presses in the current sequence (0 = sequence reset). */
  static synchronized int count(long now, boolean repeat) {
    long gap = lastRaw < 0 ? Long.MAX_VALUE : now - lastRaw;
    lastRaw = now;
    // A held key (long press) is not a sequence of presses: drop the whole sequence.
    if (repeat || gap < REPEAT_MS) { count = 0; first = 0; return 0; }
    if (count == 0 || now - first > WINDOW_MS) { count = 0; first = now; }
    count++;
    return count;
  }

  /** One volume key-down from either route. */
  static void press(Context c, boolean repeat) {
    try {
      boolean test = testing();
      if (!test && !enabled(c)) return;
      // Never while the user is typing in SHOMER (the keyboard is up).
      if (typing()) { reset(); if (test) report(0); return; }
      int n = count(SystemClock.elapsedRealtime(), repeat);
      if (test) { report(n); if (n >= PRESSES) reset(); return; }
      if (n >= PRESSES) { reset(); fire(c); }
    } catch (Throwable e) {}
  }

  private static boolean typing() {
    try {
      MainActivity a = MainActivity.sActive;
      if (a == null || !BeatTask.webForeground) return false;
      androidx.core.view.WindowInsetsCompat w =
          androidx.core.view.ViewCompat.getRootWindowInsets(a.getWindow().getDecorView());
      return w != null && w.isVisible(androidx.core.view.WindowInsetsCompat.Type.ime());
    } catch (Throwable e) { return false; }
  }

  private static void report(int n) {
    try { MainActivity a = MainActivity.sActive; if (a != null) a.notifyVolCount(n); } catch (Throwable e) {}
  }

  private static void fire(Context c) {
    ShakeService s = ShakeService.sInst;
    if (s != null) { s.fireSos("volume"); return; }
    // The service should always be up while this is on; if the OS killed it, start the countdown
    // from here and hand the SOS to the open app.
    try { ShakeService.armNativeAlarm(c); } catch (Throwable e) {}
    try { MainActivity a = MainActivity.sActive; if (a != null) a.fireWebSos("volume"); } catch (Throwable e) {}
  }
}
