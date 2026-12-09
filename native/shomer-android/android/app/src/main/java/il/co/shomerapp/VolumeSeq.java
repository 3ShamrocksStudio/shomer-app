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
 */
final class VolumeSeq {
  static final int PRESSES = 5;
  static final long WINDOW_MS = 5000;
  static final long BOUNCE_MS = 60;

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
    // Drop presses that have slid out of the rolling window.
    int k = 0;
    while (k < n && now - times[k] > WINDOW_MS) k++;
    if (k > 0) { System.arraycopy(times, k, times, 0, n - k); n -= k; }
    if (n == PRESSES) { System.arraycopy(times, 1, times, 0, PRESSES - 1); n--; }
    times[n++] = now;
    return n;
  }

  synchronized void reset() { n = 0; }
}
