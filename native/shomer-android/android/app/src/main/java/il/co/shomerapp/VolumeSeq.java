package il.co.shomerapp;

/**
 * The volume-SOS press counter, kept free of Android classes so tests/volume-sos.test.js can run it
 * on a plain JVM. (c) 2026 3Shamrocks Studio (Dave Markovich). All rights reserved.
 *
 * v457 RULE (Dave, 9 Dec 2026, P0: an SOS fired while he lowered a video's volume in Instagram):
 * "Press both volume buttons, again and again." It fires when, inside a rolling WINDOW_MS (5 s),
 * there are PRESSES (6) or more presses that include at least MIN_EACH (2) UP and 2 DOWN. Adjusting
 * a volume (one direction, maybe one overshoot back) never makes that; panic mashing of both sides
 * does. Kept from before:
 *  - a key event closer than BOUNCE_MS to the previous one is bounce (or auto-repeat) and is ignored;
 *    a long press (repeatCount > 0) is ignored. Neither ever resets the count;
 *  - after it fires, nothing new for LOCKOUT_MS (no second SOS), until unlock() (a Cancel);
 *  - ESCALATION: the same pattern again while the countdown runs returns ESCALATE once (send now);
 *  - after a broadcast(now), nothing new for LOCKOUT_MS.
 */
final class VolumeSeq {
  static final int PRESSES = 6;
  static final int MIN_EACH = 2;
  static final long WINDOW_MS = 5000;
  static final long BOUNCE_MS = 60;
  static final long LOCKOUT_MS = 15000;
  static final int ESCALATE = -1;
  private static final int CAP = 128;   // > WINDOW_MS / BOUNCE_MS

  /** Presses inside the window, oldest first. */
  private static final class Win {
    final long[] t = new long[CAP]; final boolean[] up = new boolean[CAP]; int n;
    void add(long now, boolean u) {
      int k = 0;
      while (k < n && now - t[k] > WINDOW_MS) k++;
      if (k > 0) { System.arraycopy(t, k, t, 0, n - k); System.arraycopy(up, k, up, 0, n - k); n -= k; }
      if (n == CAP) { System.arraycopy(t, 1, t, 0, CAP - 1); System.arraycopy(up, 1, up, 0, CAP - 1); n--; }
      t[n] = now; up[n] = u; n++;
    }
    boolean matches() {
      if (n < PRESSES) return false;
      int u = 0; for (int i = 0; i < n; i++) if (up[i]) u++;
      return u >= MIN_EACH && (n - u) >= MIN_EACH;
    }
    void clear() { n = 0; }
  }

  private final Win main = new Win(), esc = new Win();
  private long lockUntil = Long.MIN_VALUE;
  private boolean escOpen;
  private long lastRaw = Long.MIN_VALUE;

  /** One key-down at {@code now} (ms), {@code up} = VOLUME_UP. Returns 0 if ignored, ESCALATE, or the
   *  progress 1..PRESSES-1; PRESSES means the pattern is complete: fire (the caller calls fired()). */
  synchronized int press(long now, boolean repeat, boolean up) {
    long prev = lastRaw;
    lastRaw = now;
    if (repeat) return 0;
    if (prev != Long.MIN_VALUE && now - prev < BOUNCE_MS) return 0;
    if (lockUntil != Long.MIN_VALUE && now < lockUntil) {
      if (!escOpen) return 0;
      esc.add(now, up);
      if (esc.matches()) { escOpen = false; esc.clear(); lockUntil = Math.max(lockUntil, now + LOCKOUT_MS); return ESCALATE; }
      return 0;
    }
    main.add(now, up);
    if (main.matches()) return PRESSES;
    return Math.min(main.n, PRESSES - 1);   // one direction alone never gets past PRESSES - 1
  }

  synchronized void reset() { main.clear(); }

  /** Fired at {@code now}: clear, no second SOS for LOCKOUT_MS, escalation open. */
  synchronized void fired(long now) { main.clear(); esc.clear(); lockUntil = now + LOCKOUT_MS; escOpen = true; }

  /** The SOS was broadcast: no escalation any more, nothing new for LOCKOUT_MS from now. */
  synchronized void broadcast(long now) { escOpen = false; esc.clear(); lockUntil = Math.max(lockUntil == Long.MIN_VALUE ? now : lockUntil, now + LOCKOUT_MS); }

  /** A Cancel: the next pattern may fire again straight away. */
  synchronized void unlock() { main.clear(); esc.clear(); lockUntil = Long.MIN_VALUE; escOpen = false; }
}
