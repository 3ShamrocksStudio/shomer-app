package il.co.shomerapp;

/**
 * 261 (23 Dec 2026): did the screen come on because someone pressed the power button, or because the phone
 * left the ear? Kept free of Android classes so tests/false-alarm.test.js runs it on a plain JVM.
 *
 * During a call Android darkens the screen while something is close to it and lights it again when the arm
 * comes down. The phone stays awake all that time: isInteractive() stays true and no SCREEN_ON / SCREEN_OFF
 * is sent (PowerManager docs; DisplayPowerProximityStateController). The display listener saw only "on" and
 * power + shake took it for a press, so putting the phone down after a call could start an SOS.
 *
 * Rule, as narrow as it can be. A screen-on is NOT a press only if all of these are true:
 *  - the screen went dark while the phone stayed awake,
 *  - the proximity sensor said "near" in the dark and then "far" (Android waits 250 ms after "far" before it
 *    lights the screen, so "far" is always here first).
 * Everything else is a press, as before: a press in a call with the phone still near (Android lights the
 * screen for it), no proximity sensor or no answer from it, any SCREEN_ON broadcast (sent only when the phone
 * really wakes), and every wake of a sleeping or locked phone.
 * (c) 2026 3Shamrocks Studio (Dave Markovich). All rights reserved.
 */
final class WakeRule {
  static final int NONE = 0, PRESS_ON = 1, PRESS_OFF = 2, DARK = 3;
  private boolean known, on, dark, sawNear, far, skipped;

  synchronized void start(boolean screenOn) { known = true; on = screenOn; dark = sawNear = far = skipped = false; }

  /** The display listener: {@code awake} = PowerManager.isInteractive(). DARK = start the proximity sensor. */
  synchronized int display(boolean screenOn, boolean awake) {
    if (known && on == screenOn) return NONE;   // same state again: brightness, or the twin event
    known = true; on = screenOn;
    if (!screenOn) {
      skipped = false;
      if (awake) { dark = true; sawNear = far = false; return DARK; }
      dark = false; return PRESS_OFF;
    }
    boolean ear = dark && sawNear && far;
    dark = false;
    if (ear) { skipped = true; return NONE; }
    return PRESS_ON;
  }

  /** SCREEN_ON / SCREEN_OFF: the phone really woke up or went to sleep. */
  synchronized int broadcast(boolean screenOn) {
    if (screenOn) {
      boolean late = skipped; skipped = false; dark = false;
      if (known && on && !late) return NONE;    // the display listener already counted it
      known = true; on = true; return PRESS_ON;
    }
    boolean wasDark = dark; dark = false; skipped = false;
    if (known && !on) return wasDark ? PRESS_OFF : NONE;   // it fell asleep in the dark: the next wake is a real one
    known = true; on = false; return PRESS_OFF;
  }

  synchronized void proximity(boolean near) { if (!dark) return; if (near) { sawNear = true; far = false; } else far = true; }
  synchronized boolean dark() { return dark; }
}
