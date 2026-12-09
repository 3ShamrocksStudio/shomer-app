package il.co.shomerapp;

/**
 * v454: the lock-screen SOS countdown (length = the user's cancel window, 5..15 s, default 10) as plain logic (no Android classes), so
 * tests/lock-sos.test.js can run it on a JVM. SosCountdownActivity drives it once a second.
 * (c) 2026 3Shamrocks Studio (Dave Markovich). All rights reserved.
 *
 * Contract: fire() is reported exactly once, only if the countdown ran to 0 without a cancel.
 * A cancel at any moment before that means nothing is ever sent. After a fire, cancel does nothing
 * here (the normal SOS cancel takes over from then on).
 */
final class SosCountdown {
  static final int DEFAULT_SECONDS = 10, MIN_SECONDS = 5, MAX_SECONDS = 15;
  final int SECONDS;
  static final int IDLE = 0, RUNNING = 1, CANCELLED = 2, FIRED = 3;

  private int state = IDLE;

  SosCountdown(int seconds) { SECONDS = Math.max(MIN_SECONDS, Math.min(MAX_SECONDS, seconds)); }
  SosCountdown() { this(DEFAULT_SECONDS); }
  private long start;

  synchronized boolean start(long now) {
    if (state != IDLE) return false;
    state = RUNNING; start = now;
    return true;
  }

  /** Whole seconds left (5..0), rounded up. */
  synchronized int left(long now) {
    if (state != RUNNING) return 0;
    long ms = SECONDS * 1000L - (now - start);
    if (ms <= 0) return 0;
    return (int) ((ms + 999) / 1000);
  }

  /** Call on every tick. True exactly once: the moment the countdown reaches 0 uncancelled. */
  synchronized boolean tick(long now) {
    if (state != RUNNING) return false;
    if (now - start >= SECONDS * 1000L) { state = FIRED; return true; }
    return false;
  }

  /** v455: escalation (still pressing): end now. True exactly once, only while running. */
  synchronized boolean fireNow() {
    if (state != RUNNING) return false;
    state = FIRED;
    return true;
  }

  /** True if this cancel stopped a running countdown (nothing will be sent). */
  synchronized boolean cancel() {
    if (state != RUNNING) return false;
    state = CANCELLED;
    return true;
  }

  synchronized int state() { return state; }
}
