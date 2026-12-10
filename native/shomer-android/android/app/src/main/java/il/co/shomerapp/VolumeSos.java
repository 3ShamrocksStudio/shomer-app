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
 * v453 (Dave, 9 Dec: "pressing volume 5 times does nothing"):
 *  - ON BY DEFAULT. A missing switch now reads as on; only an explicit "off" from the web layer
 *    (before onboarding, or the user's own choice) turns it off. v448-v452 read a missing switch as
 *    off and the web layer kept it off until the user chose, unless notifications were allowed.
 *  - 5 or more presses: after it fires, the rest of the panic is ignored (VolumeSeq.LOCKOUT_MS).
 *  - a third route: VOLUME_CHANGED_ACTION (ShakeService). From Android 12 many phones (Pixel among
 *    them, config_volumeAdjustmentForRemoteGroupSessions=false) give the volume keys to a
 *    remote-volume session only when it has a real cast route, so the background session can stay
 *    silent. The level change is then counted instead, but only while neither the activity nor the
 *    session has delivered a key for ROUTE_QUIET_MS, so a press is never counted twice.
 *  - logcat tag "ShomerVol" for each counted press and each fire (no personal data).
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
    try { return c.getSharedPreferences(ShakeService.PREFS, Context.MODE_PRIVATE).getBoolean(PREF, true); }   // v453: on unless switched off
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

  /* ── v455: the accessibility route (VolumeA11yService) sees every volume key first, anywhere. When
     it is on, the same key also reaches the activity / the media session / the level watch a few ms
     later: those copies are not counted again. */
  static volatile long lastA11yMs = -1;
  static boolean fromA11y() { long t = lastA11yMs; return t >= 0 && SystemClock.elapsedRealtime() - t < DEDUPE_MS; }

  static void a11yPress(Context c, boolean repeat, boolean up) {
    lastA11yMs = SystemClock.elapsedRealtime();
    lastKeyRouteMs = lastA11yMs;
    press(c, repeat, "a11y", up);
  }

  static void activityPress(Context c, boolean repeat, boolean up) {
    if (fromA11y()) { lastActivityMs = SystemClock.elapsedRealtime(); return; }   // v455: counted by the a11y route
    lastActivityMs = SystemClock.elapsedRealtime();
    lastKeyRouteMs = lastActivityMs;
    press(c, repeat, "activity", up);
  }

  /* v457 (P0, Dave 9 Dec: an SOS fired while he turned a video down in Instagram): the media-session
     and level routes count ONLY while SHOMER is on screen and unlocked. In the background, in other
     apps and on the lock screen, only the accessibility route counts. In build 193 the level route
     counted every music volume change on the phone, from any app. */
  static boolean shomerOnScreen(Context c) {
    try {
      if (!BeatTask.webForeground || MainActivity.sActive == null) return false;
      android.app.KeyguardManager k = (android.app.KeyguardManager) c.getSystemService(Context.KEYGUARD_SERVICE);
      return k == null || !k.isKeyguardLocked();
    } catch (Throwable e) { return false; }
  }

  /** v453: a key that reached the background media session. */
  static void sessionPress(Context c, boolean up) {
    lastKeyRouteMs = SystemClock.elapsedRealtime();
    if (fromActivity() || fromA11y()) return;   // the activity (v455: or the a11y route) already counted this one
    if (!shomerOnScreen(c)) { log("session key ignored: SHOMER not on screen"); return; }   // v457
    press(c, false, "session", up);
  }

  /** v453: elapsedRealtime of the last key seen by the activity or the session. */
  static volatile long lastKeyRouteMs = -1;
  static final long ROUTE_QUIET_MS = 2000;

  /** v453: the volume level moved (VOLUME_CHANGED_ACTION). Counted only when no key route is
   *  delivering, i.e. the session is not receiving keys on this phone. */
  static void levelPress(Context c, boolean up) {
    /* v458 (decision 9 Dec): volume LEVEL changes never count any more, anywhere. In the foreground the
       keys come from MainActivity.dispatchKeyEvent (always, whatever the level); elsewhere only from
       the accessibility route. A level change cannot tell a press from another app's volume change. */
    log("level change ignored (keys only)");
  }

  /** v453: a cancel: the next 5 presses may fire again at once. */
  static void unlock() { SEQ.unlock(); }

  /** v455: the SOS went out: presses do nothing new for VolumeSeq.LOCKOUT_MS. */
  static void broadcastDone() { SEQ.broadcast(SystemClock.elapsedRealtime()); }

  /** v455: 5 more presses during the countdown: skip the rest of it. The lock-screen countdown if it is
   *  open, otherwise the native pre-alarm (and the web layer's own countdown). */
  private static void escalate(Context c) {
    SosCountdownActivity a = SosCountdownActivity.sLive;
    if (a != null && a.sendNow()) return;
    try { ShakeService.escalateNow(c); } catch (Throwable e) {}
  }

  /** v449: was this session callback the echo of a key the activity already counted? */
  static boolean fromActivity() {
    long t = lastActivityMs;
    return t >= 0 && SystemClock.elapsedRealtime() - t < DEDUPE_MS;
  }

  /** Count one key-down. Returns 0 if ignored, ESCALATE, progress, or PRESSES (fire). */
  static int count(long now, boolean repeat, boolean up) { return SEQ.press(now, repeat, up); }

  /** One volume key-down from any route. v457: with its direction (both buttons are the pattern). */
  static void press(Context c, boolean repeat, String route, boolean up) {
    try {
      boolean test = testing();
      if (!test && !enabled(c)) { log("ignored (switched off) via " + route); return; }
      // Never while the user is typing in SHOMER (the keyboard is up).
      if (typing()) { reset(); if (test) report(0); return; }
      long now = SystemClock.elapsedRealtime();
      int n = count(now, repeat, up);
      if (n == VolumeSeq.ESCALATE && !test) { log("ESCALATE via " + route + ": still pressing, broadcast now"); escalate(c); return; }   // v455
      if (n <= 0) return;   // bounce, long press, or the rest of a sequence that already fired
      log("press " + (up ? "UP " : "DOWN ") + n + "/" + PRESSES + " via " + route + (test ? " (test)" : ""));
      if (test) { tick(c, n >= PRESSES); report(n); if (n >= PRESSES) reset(); return; }
      if (n >= PRESSES) { SEQ.fired(now); log("FIRE via " + route); LockSos.openCountdown(c); }   // v459: every route opens the same countdown screen
    } catch (Throwable e) {}
  }

  private static void log(String m) { try { android.util.Log.i("ShomerVol", m); } catch (Throwable e) {} }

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
