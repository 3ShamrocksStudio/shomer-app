package il.co.shomerapp;

/**
 * 270 (29 Dec 2026): is the phone STILL being shaken? Kept free of Android classes so tests/power-shake.test.js and
 * tests/false-alarm.test.js run it on a plain JVM.
 *
 * A phone tossed on a bed or dropped can look like three quick turns of the hand while it tumbles and bounces, and so
 * can lively hands. But a tossed phone comes to rest, and a hand that calls for help goes on. So the first shake only
 * starts the question. The answer is yes when at least two more turns of the hand (strokes above {@code goG}, each
 * against the one before) come 0.5 s or more later, within 4 s. Someone who shakes, stops and shakes again is heard too.
 * (c) 2026 3Shamrocks Studio (Dave Markovich). All rights reserved.
 */
final class KeepShaking {
  static final long WAIT_MS = 500, UNTIL_MS = 4000, TURN_GAP = 500;
  static final int TURNS = 2;
  private static final double G = 9.81, TAU_MS = 1000, REVERSE = -0.3;
  private final double go, lo;
  private double gx, gy, gz, px, py, pz, pm, lx, ly, lz;
  private long lastT = -1, asked = -1, lt = -1;
  private boolean above; private int turns;

  /** {@code thrG} the stroke threshold of the user's shake sensitivity; {@code maxRange} of the sensor (m/s^2, 0 = unknown). */
  KeepShaking(double thrG, double maxRange) {
    double g = Math.min(1.2, 0.75 * thrG) * G;
    if (maxRange > 0) g = Math.min(g, Math.max(0.8 * G, 0.75 * maxRange - 0.5 * G));
    go = g; lo = 0.6 * g;
  }

  /** The first shake was seen at {@code t}: from now on count what follows. */
  void ask(long t) { asked = t; turns = 0; }
  boolean over(long t) { return asked >= 0 && t - asked > UNTIL_MS; }

  /** Every sample of the window (ms, m/s^2 including gravity). True when the phone is still being shaken. */
  boolean push(long t, double x, double y, double z) {
    if (lastT < 0) { gx = x; gy = y; gz = z; lastT = t; return false; }
    long dt = Math.max(1, Math.min(200, t - lastT)); lastT = t;
    double a = dt / (TAU_MS + dt);
    gx += a * (x - gx); gy += a * (y - gy); gz += a * (z - gz);
    double ax = x - gx, ay = y - gy, az = z - gz, m = Math.sqrt(ax * ax + ay * ay + az * az);
    if (!above) { if (m <= go) return false; above = true; pm = 0; }
    if (m > pm) { pm = m; px = ax; py = ay; pz = az; }
    if (m >= Math.max(0.5 * pm, lo)) return false;
    above = false;   // one stroke is over
    double n = pm * Math.sqrt(lx * lx + ly * ly + lz * lz);
    boolean turn = lt >= 0 && t - lt < TURN_GAP && n > 0 && px * lx + py * ly + pz * lz < REVERSE * n;
    lx = px; ly = py; lz = pz; lt = t;
    if (asked < 0 || t - asked < WAIT_MS || t - asked > UNTIL_MS || !turn) return false;
    return ++turns >= TURNS;
  }
}
