package il.co.shomerapp;

/**
 * The rules of SosTrackService, without Android, so they are tested on the JVM (tests/sos-place.test.js).
 * (c) 2027 3Shamrocks Studio (Dave Markovich). All rights reserved.
 */
final class SosPlaceRule {
  static final long FIRST_MS = 12_000L;         // the page's own alert always goes first
  static final long GAP_MS = 10_000L;           // on the move: at most this often
  static final long STILL_MS = 60_000L;         // standing still, freshly measured: "still here"
  static final long OLD_MS = 240_000L;          // no new place at all: the same one, with its own time, as the page does
  static final float MOVE_M = 20f;

  private SosPlaceRule() {}

  /** An older place never replaces a newer one. A much weaker one doesn't push away a good one for 20 seconds, then it does: a person who is
   *  being moved must not stay on an old good spot. Times on the running clock in ms, accuracies in metres, below 0 = none. */
  static boolean better(long oldMs, float oldAcc, long newMs, float newAcc) {
    if (oldMs < 0) return true;
    if (newMs < oldMs) return false;
    return !(oldAcc >= 0 && newMs - oldMs < 20_000L && (newAcc < 0 || newAcc > Math.max(50f, oldAcc * 3)));
  }

  /** Is it time to send? ms and metres; lastSent 0 = nothing arrived yet. */
  static boolean due(long now, long sinceHandOver, long lastSent, boolean newFix, float moved, float acc, float lastAcc) {
    if (sinceHandOver < FIRST_MS) return false;
    if (lastSent == 0) return true;
    long d = now - lastSent;
    if (d < 0) return true;                     // the phone's clock was set back
    if (!newFix) return d >= OLD_MS;
    if (d < GAP_MS) return false;
    return moved >= MOVE_M || d >= STILL_MS || (acc > 0 && lastAcc > 2 * acc);
  }

  /** What my SOS record says about the SOS {@code sid} that began at t0: -1 it was stopped, -2 another one has taken over, 1 it is live, 0 it isn't
   *  written there yet (the page does that, never this service). */
  static int verdict(String sid, long t0, String id, long ts, boolean resolved) {
    if (sid.equals(id)) return resolved ? -1 : 1;
    return !resolved && ts > t0 + 60_000L ? -2 : 0;
  }

  /** The same 60 characters as packSOS in shomer.html: 1|name|lat|lng|tag|seconds since the place was measured. */
  static String pack(String name, double la, double ln, String tag, long age) {
    String n = name == null ? "" : name.replace('|', ' ').trim(); if (n.length() > 12) n = n.substring(0, 12);
    String o = String.format(java.util.Locale.US, "1|%s|%.4f|%.4f|%s|%d", n, la, ln, tag == null ? "" : tag, age);
    return o.length() <= 60 ? o : o.substring(0, 60);
  }
}
