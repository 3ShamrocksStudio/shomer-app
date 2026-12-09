package il.co.shomerapp;

/**
 * v450: the volume-SOS press counter, kept free of Android classes so tests/volume-sos.test.js can
 * run it on a plain JVM (© 2026 3Shamrocks Studio (Dave Markovich). All rights reserved.)
 *
 * Rule (Dave, 9 Dec 2026): "Press any volume button 5 times fast." Same idea as the built-in
 * Emergency SOS on Android and iPhone, and it must never fail under panic:
 *  - volume UP and DOWN count together, in any order, as one sequence (the caller passes both);
 *  - rolling window: it fires when the last 5 counted presses fall inside WINDOW_MS (5 s);
 *  - a key event closer than BOUNCE_MS to the previous one is key bounce (or the 50 ms auto-repeat
 *    of a held key reaching the background media session) and is ignored. It never resets the count;
 *  - a long press (repeatCount > 0) is ignored. It never resets the count either.
 * v449 and older reset the whole sequence on any gap under 90 ms, so fast panicked mashing failed.
 * v453: 5 OR MORE presses. After it fires, every press for LOCKOUT_MS is ignored (the 6th, 7th,
 *  10th press of the same panic never counts towards a second sequence), until unlock() (a cancel).
 * v455 (Dave, 9 Dec: "a panicked user keeps pressing"):
 *  - presses after the 5th never cancel or reset anything;
 *  - ESCALATION: 5 more presses (rolling 5 s) while the cancel countdown runs return ESCALATE once:
 *    the caller skips the rest of the countdown and broadcasts now. Only Cancel can stop it;
 *  - after a broadcast (broadcast(now): the countdown ended, or an escalation) presses do nothing for
 *    LOCKOUT_MS; after that they may start a new SOS, as before.
 */
final class VolumeSeq {
  static final int PRESSES = 5;
  static final long WINDOW_MS = 5000;
  static final long BOUNCE_MS = 60;
  static final long LOCKOUT_MS = 15000;   // v453: > the 10 s countdown, so a still-mashing hand is ignored
  static final int ESCALATE = -1;         // v455: the countdown should end now (5 more presses during it)

  private boolean escOpen;                // v455: fired, countdown running, escalation still possible
  private final long[] esc = new long[PRESSES];
  private int en;

  private long lockUntil = Long.MIN_VALUE;

  private final long[] times = new long[PRESSES];   // counted presses, oldest first
  private int n;
  private long lastRaw = Long.MIN_VALUE;

  /** One key-down at time {@code now} (ms). Returns 0 if ignored, otherwise the presses now inside
   *  the window (1..PRESSES). PRESSES means fire; the caller then calls {@link #reset()}. */
  synchronized int press(long now, boolean repeat) {
    long prev = lastRaw;
    lastRaw = now;
    if (repeat) return 0;                                            // held key: ignore, keep count
    if (prev != Long.MIN_VALUE && now - prev < BOUNCE_MS) return 0;  // bounce / auto-repeat: ignore
    if (lockUntil != Long.MIN_VALUE && now < lockUntil) {            // v453: just fired: no second SOS
      if (!escOpen) return 0;                                        // v455: ...and after a broadcast, nothing
      int k = 0;                                                     // v455: count towards escalation
      while (k < en && now - esc[k] > WINDOW_MS) k++;
      if (k > 0) { System.arraycopy(esc, k, esc, 0, en - k); en -= k; }
      if (en == PRESSES) { System.arraycopy(esc, 1, esc, 0, PRESSES - 1); en--; }
      esc[en++] = now;
      if (en >= PRESSES) { escOpen = false; en = 0; lockUntil = Math.max(lockUntil, now + LOCKOUT_MS); return ESCALATE; }
      return 0;
    }
    // Drop presses that have slid out of the rolling window.
    int k = 0;
    while (k < n && now - times[k] > WINDOW_MS) k++;
    if (k > 0) { System.arraycopy(times, k, times, 0, n - k); n -= k; }
    if (n == PRESSES) { System.arraycopy(times, 1, times, 0, PRESSES - 1); n--; }
    times[n++] = now;
    return n;
  }

  synchronized void reset() { n = 0; }

  /** v453: the sequence fired at {@code now}: clear it and ignore presses for LOCKOUT_MS. */
  synchronized void fired(long now) { n = 0; lockUntil = now + LOCKOUT_MS; escOpen = true; en = 0; }

  /** v455: the SOS was broadcast (countdown over, or escalated): no escalation any more, and nothing
   *  new for LOCKOUT_MS from now. */
  synchronized void broadcast(long now) { escOpen = false; en = 0; lockUntil = Math.max(lockUntil == Long.MIN_VALUE ? now : lockUntil, now + LOCKOUT_MS); }

  /** v453: a cancel: the next 5 presses may fire again straight away. */
  synchronized void unlock() { n = 0; lockUntil = Long.MIN_VALUE; escOpen = false; en = 0; }
}
