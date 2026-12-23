package il.co.shomerapp;

/**
 * v467 (Dave, 13 Dec 2026): the power + shake window also takes a shake that the v461 rule missed on a
 * real phone (screen locked, one press, shake hard: nothing happened). Kept free of Android classes so
 * tests/power-shake.test.js runs it on a plain JVM.
 *
 * Why: ShakeReveal counts peaks of the RAW magnitude (gravity included) that come at most 300 ms apart.
 * A firm shake at a natural pace (1.5..2 Hz), a few separate hard jerks, or a vertical shake whose low
 * point reads near 0 g never completes it, and a steady shake can even be taken for walking and muted.
 * On a phone whose accelerometer tops out at 2 g per axis it can never fire at all.
 *
 * Rule: remove gravity (slow average), then count strong strokes of the hand: peaks of the linear
 * acceleration above the sensitivity threshold (low 1.9 g, medium 1.5 g, high 1.2 g, never above 75 %
 * of what the sensor can read), 60..900 ms apart. A stroke whose direction REVERSES the one before,
 * within 400 ms, is a turn of the hand (slower than that is an arm swinging while walking); three turns within 3 s fire (back, forth, back, forth; or two hard jerks, each one
 * out and back). A stroke that is no turn breaks the chain when it comes quickly (a foot strike between
 * arm swings), and is only a pause between jerks when it comes 450..900 ms after the last one.
 * Walking, running, car bumps and drops cannot do this: they push hard one way (up), but the way back
 * is gravity only, never more than 1 g, so a reversing stroke above the threshold never comes.
 * 261 (23 Dec 2026): a phone in the air reads almost nothing. FF_MS of that (a fall of about 12 cm) means tossed or
 * dropped: what was counted is wiped and nothing counts for FF_MUTE after the last such moment, so the bounces and
 * tumbles on a bed or a floor are not strokes. An up and down shake passes near zero far quicker than that.
 * (c) 2026 3Shamrocks Studio (Dave Markovich). All rights reserved.
 */
final class StrokeShake {
  static final double G = 9.81;
  static final int REVERSALS = 3;
  static final long GAP_MIN = 60, REV_GAP = 400, PAUSE_MS = 450, GAP_MAX = 900, WIN_MS = 3000;
  static final double TAU_MS = 1000, WARM_TAU = 150, REVERSE = -0.3;
  static final long WARM_MS = 250;
  static final double STEP_G = 1.0, DOWN_G = 1.6;

  static final double FF_G = 0.35; static final long FF_MS = 160, FF_MUTE = 1000;

  private long ffFrom = -1, ffLast = Long.MIN_VALUE / 4;
  final double THR, THR_LO;
  private double gx, gy, gz; private long lastT = -1, startT;
  private boolean above; private double px, py, pz, pm; private long pt;   // the stroke being measured
  private double lx, ly, lz; private long lt = -1;                         // the last finished stroke
  private final long[] steps = new long[5]; private int sn; private boolean stepAbove;
  private long downAt = Long.MIN_VALUE / 4, gaitUntil = Long.MIN_VALUE;
  private static final int RN = 8; private final long[] rt = new long[RN]; private int n;  // times of the reversals

  /** {@code thrG} the stroke threshold in g; {@code maxRange} what the sensor can read (m/s^2, 0 = unknown). */
  StrokeShake(double thrG, double maxRange) {
    double thr = thrG * G;
    if (maxRange > 0) thr = Math.min(thr, Math.max(1.0 * G, 0.75 * maxRange - 0.5 * G));
    THR = thr; THR_LO = thr * 0.6;
  }

  static double thrFor(String sens) { return "low".equals(sens) ? 1.9 : "high".equals(sens) ? 1.2 : 1.5; }

  /** One sample (ms, m/s^2 including gravity). True when a deliberate shake completes. */
  synchronized boolean push(long t, double x, double y, double z) {
    if (lastT < 0) {   // gravity starts as 1 g in the direction of the first sample (it may be mid-stride)
      double m0 = Math.sqrt(x * x + y * y + z * z); if (m0 < 0.1 * G) return false;
      gx = x * G / m0; gy = y * G / m0; gz = z * G / m0; startT = lastT = t; return false;
    }
    if (x * x + y * y + z * z < FF_G * FF_G * G * G) {
      if (ffFrom < 0) ffFrom = t;
      if (t - ffFrom >= FF_MS) ffLast = t;
    } else ffFrom = -1;
    if (t - ffLast < FF_MUTE) {   // in the air, or just landed: start over, "down" may be another way now
      above = false; n = 0; lt = -1; sn = 0; stepAbove = false; startT = lastT = t;
      double m1 = Math.sqrt(x * x + y * y + z * z); if (m1 > 0.5 * G) { gx = x * G / m1; gy = y * G / m1; gz = z * G / m1; }
      return false;
    }
    long dt = Math.max(1, Math.min(200, t - lastT)); lastT = t;
    double a = dt / ((t - startT < WARM_MS ? WARM_TAU : TAU_MS) + dt);
    gx += a * (x - gx); gy += a * (y - gy); gz += a * (z - gz);
    double ax = x - gx, ay = y - gy, az = z - gz, m = Math.sqrt(ax * ax + ay * ay + az * az);
    if (t - startT < WARM_MS) return false;   // settle first (the hand is still on the button)
    gait(t, (ax * gx + ay * gy + az * gz) / G);
    if (t < gaitUntil) { above = false; n = 0; lt = -1; return false; }
    if (!above) {
      if (m > THR) { above = true; px = ax; py = ay; pz = az; pm = m; pt = t; }
      return false;
    }
    if (m > pm) { px = ax; py = ay; pz = az; pm = m; pt = t; }
    if (m >= Math.max(THR_LO, 0.5 * pm)) return false;   // half the peak also ends it: a wrist shake keeps a sideways pull
    above = false;
    return stroke(pt, px, py, pz, pm);
  }

  /* Walking and running: foot strikes push the phone UP at a steady 250..800 ms rhythm, and nothing ever
     pulls it down harder than gravity. A steady up-beat with no strong down-stroke mutes the rule for 2 s
     (an arm swinging with the phone in hand would otherwise look like strokes). A shake up and down has
     the up-beat too, but also down-strokes beyond 1.6 g, which no stride can make: that keeps it counting. */
  private void gait(long t, double up) {
    if (up < -DOWN_G * G) { downAt = t; gaitUntil = Long.MIN_VALUE; }
    if (!stepAbove && up > STEP_G * G) {
      stepAbove = true;
      if (sn == 0 || t - steps[sn - 1] >= 200) {
        if (sn == steps.length) { System.arraycopy(steps, 1, steps, 0, sn - 1); sn--; }
        steps[sn++] = t;
        if (sn == steps.length && t - downAt > 1500) {
          long[] iv = new long[sn - 1]; for (int i = 1; i < sn; i++) iv[i - 1] = steps[i] - steps[i - 1];
          long[] o = iv.clone(); java.util.Arrays.sort(o); double med = (o[1] + o[2]) / 2.0;
          boolean steady = med >= 250 && med <= 800;
          for (long v : iv) if (Math.abs(v - med) > 0.3 * med) steady = false;
          if (steady) gaitUntil = t + 2000;
        }
      }
    } else if (stepAbove && up < STEP_G * G * 0.6) stepAbove = false;
  }

  private boolean stroke(long t, double x, double y, double z, double m) {
    boolean rev = false;
    if (lt >= 0) {
      long gap = t - lt;
      if (gap < GAP_MIN) return false;                                   // still the same stroke
      double lm = Math.sqrt(lx * lx + ly * ly + lz * lz);
      rev = gap <= REV_GAP && (x * lx + y * ly + z * lz) < REVERSE * m * lm;   // a turn of the hand is quick
      if (gap > GAP_MAX) { n = 0; rev = false; }                         // a long pause: start again
      else if (!rev && gap < PAUSE_MS) n = 0;   // a quick stroke that is no turn: a stride or an arm swing, not a shake
    }
    lx = x; ly = y; lz = z; lt = t;
    if (rev) {
      if (n == RN) { System.arraycopy(rt, 1, rt, 0, RN - 1); n--; }
      rt[n++] = t;
      int k = 0; for (int i = 0; i < n; i++) if (t - rt[i] <= WIN_MS) rt[k++] = rt[i];
      n = k;
      if (n >= REVERSALS) { n = 0; lt = -1; return true; }
    }
    return false;
  }
}
