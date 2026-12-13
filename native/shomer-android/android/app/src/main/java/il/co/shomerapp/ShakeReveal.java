package il.co.shomerapp;

/**
 * v454: "Shake to reveal" detector (Dave, 9 Dec 2026). A strong shake never fires an SOS: it only
 * posts the "Need help? Tap SOS" notification (ShakeService). Kept free of Android classes so
 * tests/lock-sos.test.js can run it on a plain JVM.
 * (c) 2026 3Shamrocks Studio (Dave Markovich). All rights reserved.
 *
 * Rule: 3 peaks of the raw acceleration magnitude above 2.7 g inside 1.5 s, each 60..260 ms after
 * the previous one (the rhythm of a hand shaking a phone back and forth). Rejected:
 *  - running and walking: foot strikes come 270..720 ms apart, slower than the 260 ms chain gap, and
 *    while a steady stride rhythm is seen (4 regular intervals of 1.5 g strikes) nothing counts for 2 s;
 *  - a drop: free fall (under 0.3 g for 60 ms) wipes the chain and mutes the detector for 1.5 s, so the
 *    bounces on landing never count;
 *  - impact ringing: samples closer than 60 ms belong to one peak (hysteresis + refractory).
 * After a detection the rest of that shake is ignored for 2 s; the 60 s rate limit lives in the service.
 */
final class ShakeReveal {
  static final double G = 9.81;
  static final double THR_DEFAULT = 2.7 * G;  // shake peak (lock-screen reveal)
  final double THR, THR_LO;                    // THR_LO: must fall below this before the next peak counts
  final long GAP_MAX;
  ShakeReveal() { this(2.7, 260); }
  /** v466: the power + shake window uses a slightly easier shake (it only runs for 6 s after a wake press). */
  ShakeReveal(double thrG, long gapMax) { THR = thrG * G; THR_LO = THR * 0.8; GAP_MAX = gapMax; }
  static final int PEAKS = 3;
  static final long WIN_MS = 1500;
  static final long GAP_MIN = 60;
  static final double STEP = 1.5 * G, STEP_LO = 1.2 * G;
  static final long STEP_REFRACT = 200;
  static final double FF = 0.3 * G;
  static final long FF_MS = 60, FF_MUTE = 1500;
  static final long GAIT_HOLD = 2000, QUIET_MS = 2000;

  private boolean above, stepAbove;
  private final long[] pk = new long[PEAKS];
  private int n;
  private final long[] steps = new long[5];
  private int sn;
  private long ff0 = -1, muteUntil = Long.MIN_VALUE, gaitUntil = Long.MIN_VALUE, quietUntil = Long.MIN_VALUE;

  /** One sample (ms, m/s^2 including gravity). True when a deliberate shake completes. */
  synchronized boolean push(long t, double x, double y, double z) {
    double m = Math.sqrt(x * x + y * y + z * z);
    // free fall: a drop or a toss
    if (m < FF) {
      if (ff0 < 0) ff0 = t;
      else if (t - ff0 >= FF_MS) { n = 0; muteUntil = t + FF_MUTE; }
    } else ff0 = -1;
    // gait: foot strikes at a steady 270..720 ms rhythm
    if (!stepAbove && m > STEP) {
      stepAbove = true;
      if (sn == 0 || t - steps[sn - 1] >= STEP_REFRACT) addStep(t);
    } else if (stepAbove && m < STEP_LO) stepAbove = false;
    // shake peaks
    boolean fired = false;
    if (!above && m > THR) {
      above = true;
      fired = peak(t);
    } else if (above && m < THR_LO) above = false;
    return fired;
  }

  private boolean peak(long t) {
    if (t < muteUntil || t < quietUntil || t < gaitUntil) { n = 0; return false; }
    if (n > 0) {
      long dt = t - pk[n - 1];
      if (dt < GAP_MIN) return false;                       // same peak, still ringing
      if (dt > GAP_MAX || t - pk[0] > WIN_MS) { n = 0; }    // too slow: start a new chain here
    }
    pk[n++] = t;
    if (n >= PEAKS) { n = 0; quietUntil = t + QUIET_MS; return true; }
    return false;
  }

  private void addStep(long t) {
    if (sn == steps.length) { System.arraycopy(steps, 1, steps, 0, steps.length - 1); sn--; }
    steps[sn++] = t;
    if (sn < steps.length) return;
    long[] iv = new long[sn - 1];
    for (int i = 1; i < sn; i++) iv[i - 1] = steps[i] - steps[i - 1];
    long[] s = iv.clone(); java.util.Arrays.sort(s);
    double med = (s[1] + s[2]) / 2.0;
    if (med < 270 || med > 720) return;
    for (long v : iv) if (Math.abs(v - med) > 0.25 * med) return;
    gaitUntil = t + GAIT_HOLD;
    n = 0;
  }

  synchronized void reset() { n = 0; sn = 0; above = false; stepAbove = false; ff0 = -1; }
}
