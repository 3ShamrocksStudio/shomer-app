package il.co.shomerapp;

/**
 * v461 (Dave, 10 Dec): SOS with the phone in a pocket, screen off or locked: ONE press of the power
 * button, then a hard shake within 5 s. Kept free of Android classes so tests/power-shake.test.js runs
 * it on a plain JVM.
 *  - A press that turns the screen ON opens a 5 s window; the accelerometer runs only inside it.
 *  - Inside the window the existing hard-shake rule must be met (ShakeReveal: 3 peaks > 2.7 g within
 *    1.5 s, gait and drops rejected).
 *  - Several presses within 2 s never count (Samsung's 3-4 press SOS, Android's 5-press Emergency SOS,
 *    a quick off-on): a screen-on press opens nothing if it comes within 2 s of the previous screen-on
 *    press or within 0.7 s of a screen-off press, and any further press ends an open window. So a shake
 *    that completes early waits until 2 s after the press, then fires.
 *  - v465: the press that LOCKED the phone only blocks a wake press for 0.7 s (it used to block for 2 s,
 *    so "lock, then one quick press + shake" was silently ignored).
 *  - A shake without a press, or a press without a shake, does nothing.
 *  - v467: inside the window a shake also counts when StrokeShake sees it (4 reversing hand strokes
 *    after gravity is removed). A real locked phone missed firm shakes with the raw-magnitude rule alone.
 *  - 270 (29 Dec 2026, Dave: no alarm may go off on its own): the shake opens the countdown only if the hand goes on
 *    shaking (KeepShaking). A phone tossed or dropped stops; so does a lively gesture. A shake that stopped too soon
 *    is SHORT: nothing starts, and the phone buzzes and shows the one-tap SOS button, and another 6 s
 *    are open for shaking again without a new press. Once a shake was seen, the
 *    screen going dark no longer ends the window (it can time out in the middle of a real shake).
 * (c) 2026 3Shamrocks Studio (Dave Markovich). All rights reserved.
 */
final class PowerShake {
  static final long WINDOW_MS = 6000, MULTI_MS = 2000, WAKE_REPEAT_MS = 1200;
  static final double PWR_THR_G = 2.4; static final long PWR_GAP_MAX = 300;
  static final int NONE = 0, ARM = 1, DISARM = 2, FIRE = 3, SHORT = 4;

  private long armedAt = -1, shakeAt = -1, goAt = -1, until = 0, lastOnPress = Long.MIN_VALUE / 4, lastOffPress = Long.MIN_VALUE / 4;
  private ShakeReveal det = new ShakeReveal(PWR_THR_G, PWR_GAP_MAX);
  // v467: a second detector that takes the shakes real hands make (see StrokeShake); either one fires
  private double strokeG = 1.5, maxRange = 0;
  private StrokeShake strokes = new StrokeShake(strokeG, maxRange);
  private KeepShaking keep = new KeepShaking(strokeG, maxRange);
  private boolean again, dark;   // 270: the second chance after a short shake is running; the screen went dark meanwhile

  /** v467: {@code g} the stroke threshold (the shake sensitivity), {@code range} the sensor's range in m/s^2
   *  (0 = unknown). Used from the next press on. */
  synchronized void setStroke(double g, double range) { strokeG = g; maxRange = range; }

  /** A power press: {@code screenOn} true when it turned the screen on. Returns ARM, DISARM or NONE. */
  synchronized int press(long t, boolean screenOn) {
    // v466: only a burst of WAKE presses blocks (Samsung / Android multi-press SOS, camera double press).
    // The press that locked the phone never blocks the next wake press any more.
    boolean multi = screenOn && t - lastOnPress < WAKE_REPEAT_MS;
    if (screenOn) lastOnPress = t; else lastOffPress = t;
    if (armedAt >= 0) {
      if (t - armedAt < 150) return NONE;               // the same press reported twice (display + broadcast)
      boolean later = t - armedAt > MULTI_MS;           // not a burst of presses
      if (!screenOn && later && (shakeAt >= 0 || again)) { dark = true; return NONE; }   // 270: the screen timed out in the middle of a shake
      clear();
      if (!(screenOn && dark)) return DISARM;           // a second press ends the window
    }                                                   // 270: ... but the first one after the screen timed out starts a new one
    dark = false;
    if (!screenOn || multi) return NONE;
    armedAt = t; again = false; listen(t);
    return ARM;
  }

  /** One accelerometer sample (ms on the same clock as the presses). FIRE, DISARM (window over) or NONE. */
  synchronized int sample(long t, double x, double y, double z) {
    if (armedAt < 0) return NONE;
    if (keep.push(t, x, y, z) && goAt < 0) goAt = t;
    if (shakeAt < 0 && t <= until) {
      boolean a = det.push(t, x, y, z), b = strokes.push(t, x, y, z);   // both always see every sample
      if (a || b) { shakeAt = t; keep.ask(t); }
    }
    return poll(t);
  }

  /** Time passing without samples (a timer): FIRE once 2 s have gone by after the press if a shake that went on
   *  is already there; SHORT when a shake was seen but stopped; DISARM when the window closes without one. */
  synchronized int poll(long t) {
    if (armedAt < 0) return NONE;
    if (goAt >= 0 && t - armedAt >= MULTI_MS) { clear(); return FIRE; }
    if (goAt < 0 && keep.over(t)) { if (again) clear(); else { again = true; listen(t); } return SHORT; }   // one more window: they may shake again
    if (t > until && shakeAt < 0) { clear(); return DISARM; }
    return NONE;
  }

  private void listen(long t) {
    until = t + WINDOW_MS; shakeAt = -1; goAt = -1;
    det = new ShakeReveal(PWR_THR_G, PWR_GAP_MAX); strokes = new StrokeShake(strokeG, maxRange); keep = new KeepShaking(strokeG, maxRange);
  }

  synchronized boolean armed() { return armedAt >= 0; }
  synchronized long armedAt() { return armedAt; }
  private void clear() { armedAt = -1; shakeAt = -1; goAt = -1; again = false; }
}
