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
 * the normal SOS flow.
 * v449: the volume keys still change the volume (Dave: a phone whose volume keys stop working is
 * not usable day to day). The activity counts the key and passes it on untouched; the background
 * session forwards every adjustment to the real stream (ShakeService.forwardVolume). When the key
 * reaches both routes (app on screen), the session copy is not counted twice (fromActivity).
 *
 * v450: "Press any volume button 5 times fast" (Dave, 9 Dec 2026). The counting rule lives in
 * VolumeSeq (5 presses, up and down mixed, inside a rolling 5 s window; bounce under 60 ms and long
 * presses are ignored and never reset the count). The old rule reset on any gap under 90 ms, which
 * broke fast panicked mashing.
 *
 * Test mode (set from the web layer for 90 s at most) reports the live count to the page, gives a
 * short haptic tick per counted press so the rhythm can be learnt, and never fires anything.
 */
final class VolumeSos {
  static final int PRESSES = VolumeSeq.PRESSES;
  static final String PREF = "vol_sos_enabled";

  /** elapsedRealtime until which test mode is on (0 = off). */
  static volatile long testUntil = 0;

  private static final VolumeSeq SEQ = new VolumeSeq();

  private VolumeSos() {}

  static boolean enabled(Context c) {
    try { return c.getSharedPreferences(ShakeService.PREFS, Context.MODE_PRIVATE).getBoolean(PREF, false); }
    catch (Throwable e) { return false; }
  }

  static boolean testing() { return SystemClock.elapsedRealtime() < testUntil; }

  /** Should a volume key be counted by SHOMER? (v449: the volume still moves either way.) */
  static boolean active(Context c) { return testing() || enabled(c); }

  static void reset() { SEQ.reset(); }

  /** v449: elapsedRealtime of the last key-down the activity saw. The same press then also reaches
   *  the media session (the activity no longer consumes it), and must not count a second time. */
  static volatile long lastActivityMs = -1;
  static final long DEDUPE_MS = 400;

  static void activityPress(Context c, boolean repeat) {
    lastActivityMs = SystemClock.elapsedRealtime();
    press(c, repeat);
  }

  /** v449: was this session callback the echo of a key the activity already counted? */
  static boolean fromActivity() {
    long t = lastActivityMs;
    return t >= 0 && SystemClock.elapsedRealtime() - t < DEDUPE_MS;
  }

  /** Count one key-down. Returns 0 if ignored (bounce / long press), else the presses in the window. */
  static int count(long now, boolean repeat) { return SEQ.press(now, repeat); }

  /** One volume key-down from either route. */
  static void press(Context c, boolean repeat) {
    try {
      boolean test = testing();
      if (!test && !enabled(c)) return;
      // Never while the user is typing in SHOMER (the keyboard is up).
      if (typing()) { reset(); if (test) report(0); return; }
      int n = count(SystemClock.elapsedRealtime(), repeat);
      if (n <= 0) return;   // bounce or long press: ignored, the count stays
      if (test) { tick(c, n >= PRESSES); report(n); if (n >= PRESSES) reset(); return; }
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

  /** v450: test mode only - a short tick per counted press, a firmer double buzz on the fifth. */
  private static void tick(Context c, boolean last) {
    try {
      android.os.Vibrator v = (android.os.Vibrator) c.getSystemService(Context.VIBRATOR_SERVICE);
      if (v == null) return;
      if (android.os.Build.VERSION.SDK_INT >= 26) {
        v.vibrate(last
            ? android.os.VibrationEffect.createWaveform(new long[]{0, 120, 80, 160}, new int[]{0, 255, 0, 255}, -1)
            : android.os.VibrationEffect.createOneShot(35, 200));
      } else v.vibrate(last ? 250 : 35);
    } catch (Throwable e) {}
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
