package il.co.shomerapp;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.content.Context;
import android.content.Intent;
import android.os.Build;
import android.os.VibrationEffect;
import android.os.Vibrator;

import androidx.core.app.NotificationCompat;

/**
 * v454: SOS from the lock screen (Dave, 9 Dec 2026).
 *  - The "SHOMER is guarding" notification carries one "SOS" action and is visible on the lock
 *    screen (VISIBILITY_PUBLIC). The action opens SosCountdownActivity over the lock screen without
 *    unlocking (setAuthenticationRequired(false), API 31+): a countdown as long as the user's cancel
 *    window (default 10 s) with a huge Cancel. When it ends the SOS is broadcast at once, with no second
 *    cancel window (decision 9 Dec: the two used to stack to 15 s) - ShakeService.fireNow.
 *  - A strong shake (ShakeReveal) never fires anything: it posts a heads-up "Need help? Tap SOS"
 *    with the same action, which goes away after 30 s. At most once a minute.
 * No USE_FULL_SCREEN_INTENT here (Play keeps it for calling and alarm apps). No new data: nothing
 * leaves the phone until the existing SOS path runs. Logcat tag "ShomerLock" (no personal data).
 * (c) 2026 3Shamrocks Studio (Dave Markovich). All rights reserved.
 */
final class LockSos {
  static final String PREF_LOCK = "lock_sos_enabled";
  static final String PREF_REVEAL = "shake_reveal_enabled";
  static final String PREF_LANG = "app_lang";
  static final String PREF_CD = "lock_cd_s";   // the user's SOS cancel window (web: SS.sos.countdown)
  static final String CH_GUARD = "shomer_guard";     // replaces the silent "shomer_shake" channel: silent ones hide on many lock screens
  static final String CH_REVEAL = "shomer_reveal";
  static final int REVEAL_ID = 9;
  static final long REVEAL_SHOW_MS = 30000, REVEAL_EVERY_MS = 60000;

  private LockSos() {}

  static boolean lockOn(Context c) { return pref(c, PREF_LOCK); }

  /** 253: when countdowns were cancelled (times only, the last 10, on this phone only). The app reads them to
   *  offer help after repeated alarms by mistake; the native countdown never told it before. */
  static final String PREF_CANCELS = "sos_cancels";
  static synchronized void noteCancel(Context c) {
    try {
      android.content.SharedPreferences sp = c.getSharedPreferences(ShakeService.PREFS, Context.MODE_PRIVATE);
      String[] old = sp.getString(PREF_CANCELS, "").split(",");
      StringBuilder b = new StringBuilder();
      for (int i = Math.max(0, old.length - 9); i < old.length; i++) if (!old[i].isEmpty()) b.append(old[i]).append(',');
      sp.edit().putString(PREF_CANCELS, b.append(System.currentTimeMillis()).toString()).commit();
    } catch (Throwable e) {}
  }
  static org.json.JSONArray cancels(Context c) {
    org.json.JSONArray a = new org.json.JSONArray();
    try { for (String t : c.getSharedPreferences(ShakeService.PREFS, Context.MODE_PRIVATE).getString(PREF_CANCELS, "").split(",")) if (!t.isEmpty()) a.put(Long.parseLong(t)); } catch (Throwable e) {}
    return a;
  }

  /** Countdown length = the user's cancel window (5..15 s, default 10). Decision 9 Dec: no second window after it. */
  static int seconds(Context c) {
    try { return new SosCountdown(c.getSharedPreferences(ShakeService.PREFS, Context.MODE_PRIVATE).getInt(PREF_CD, SosCountdown.DEFAULT_SECONDS)).SECONDS; }
    catch (Throwable e) { return SosCountdown.DEFAULT_SECONDS; }
  }
  static boolean revealOn(Context c) { return pref(c, PREF_REVEAL); }

  /* On unless the web layer switched it off (before onboarding, or the user's own choice). */
  private static boolean pref(Context c, String k) {
    try { return c.getSharedPreferences(ShakeService.PREFS, Context.MODE_PRIVATE).getBoolean(k, true); }
    catch (Throwable e) { return false; }
  }

  /** he / en / ar: the app's language (sent by the web layer), else the phone's. */
  static String lang(Context c) {
    String l = null;
    try { l = c.getSharedPreferences(ShakeService.PREFS, Context.MODE_PRIVATE).getString(PREF_LANG, null); } catch (Throwable e) {}
    if (l == null) { try { l = java.util.Locale.getDefault().getLanguage(); } catch (Throwable e) { l = "en"; } }
    if ("iw".equals(l) || "he".equals(l)) return "he";
    if ("ar".equals(l)) return "ar";
    return "en";
  }

  static String t(Context c, String he, String en, String ar) {
    String l = lang(c);
    return "he".equals(l) ? he : "ar".equals(l) ? ar : en;
  }

  /** 203 (Play review): SHOMER no longer declares USE_FULL_SCREEN_INTENT (Play keeps it for calling and
   *  alarm-clock apps). A full-screen intent is attached only where the system says it may be used, so
   *  without the permission the notification is simply a high-priority heads-up with its actions. */
  static void fullScreen(Context c, NotificationCompat.Builder b, PendingIntent pi) {
    try {
      boolean ok;
      if (Build.VERSION.SDK_INT >= 34) {
        NotificationManager nm = (NotificationManager) c.getSystemService(Context.NOTIFICATION_SERVICE);
        ok = nm != null && nm.canUseFullScreenIntent();
      } else if (Build.VERSION.SDK_INT >= 29) {
        ok = c.checkSelfPermission("android.permission.USE_FULL_SCREEN_INTENT") == android.content.pm.PackageManager.PERMISSION_GRANTED;
      } else ok = true;
      if (ok) b.setFullScreenIntent(pi, true);
    } catch (Throwable e) {}
  }

  /** For a builder chain: {@code .extend(LockSos.fsExtender(c, pi))} in place of setFullScreenIntent. */
  static NotificationCompat.Extender fsExtender(final Context c, final PendingIntent pi) {
    return b -> { fullScreen(c, b, pi); return b; };
  }

  static void log(String m) { try { android.util.Log.i("ShomerLock", m); } catch (Throwable e) {} }

  /** v455: five presses seen by the accessibility route: open the countdown screen (the user's cancel
   *  window, huge Cancel), exactly as the lock-screen button does. An accessibility service may start an
   *  activity from the background; the activity shows over the lock screen. */
  static void openCountdown(Context c) {
    try {
      Intent i = new Intent(c, SosCountdownActivity.class);
      i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_SINGLE_TOP);
      c.startActivity(i);
      log("countdown opened by volume x5");
    } catch (Throwable e) {
      log("countdown open failed " + e.getClass().getSimpleName() + ", using the volume SOS path");
      ShakeService s = ShakeService.sInst;
      if (s != null) s.fireSos("volume");
    }
  }

  /** Opens the countdown. Immutable and aimed at our own non-exported activity. */
  static PendingIntent countdownIntent(Context c) {
    Intent i = new Intent(c, SosCountdownActivity.class);
    i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_SINGLE_TOP);
    return PendingIntent.getActivity(c, 54, i, PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
  }

  /** When the person last opened the phone (elapsedRealtime), 0 = locked or not known. ShakeService keeps it. */
  static volatile long sOpenSince = 0;
  /** In use: opened more than 3 s ago. With a swipe lock Android opens the phone itself when the notification is tapped, so
   *  "not locked" alone can't tell that tap from one by somebody who was already using the phone. */
  static boolean inUse(long now) { long t = sOpenSince; return t > 0 && now - t > 3000; }

  /** 270: a tap anywhere on the always-there notification. On a locked phone: the countdown, as before. On an unlocked
   *  phone it sits among other notifications and is easy to hit by mistake, so there it opens SHOMER with its SOS
   *  button (SosCountdownActivity decides when it opens). The "SOS" action on the notification always starts the countdown. */
  static PendingIntent bodyIntent(Context c) {
    Intent i = new Intent(c, SosCountdownActivity.class).putExtra(SosCountdownActivity.EXTRA_BODY, true);
    i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_SINGLE_TOP);
    return PendingIntent.getActivity(c, 55, i, PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
  }

  static NotificationCompat.Action sosAction(Context c) {
    NotificationCompat.Action.Builder b = new NotificationCompat.Action.Builder(0,
        t(c, "SOS לעזרה", "SOS", "SOS للمساعدة"), countdownIntent(c));
    try { b.setAuthenticationRequired(false); } catch (Throwable e) {}   // API 31+: works without unlocking
    return b.build();
  }

  /** The guarding notification's channel: on the lock screen, but no sound and no buzz. */
  static void guardChannel(Context c) {
    if (Build.VERSION.SDK_INT < 26) return;
    try {
      NotificationManager nm = (NotificationManager) c.getSystemService(Context.NOTIFICATION_SERVICE);
      NotificationChannel ch = new NotificationChannel(CH_GUARD, "SHOMER SOS", NotificationManager.IMPORTANCE_DEFAULT);
      ch.setSound(null, null);
      ch.enableVibration(false);
      ch.setShowBadge(false);
      ch.setLockscreenVisibility(Notification.VISIBILITY_PUBLIC);
      nm.createNotificationChannel(ch);
    } catch (Throwable e) {}
  }

  /* ── shake to reveal ── */
  private static volatile long lastReveal = 0;

  /** A shake was detected. Returns true if the notification was posted. */
  static boolean reveal(Context c) {
    long now = android.os.SystemClock.elapsedRealtime();   // monotonic: a clock change cannot open or jam the limit
    if (lastReveal != 0 && now - lastReveal < REVEAL_EVERY_MS) { log("reveal rate-limited"); return false; }
    lastReveal = now;
    try {
      NotificationManager nm = (NotificationManager) c.getSystemService(Context.NOTIFICATION_SERVICE);
      if (Build.VERSION.SDK_INT >= 26) {
        NotificationChannel ch = new NotificationChannel(CH_REVEAL, "SHOMER: shake for SOS", NotificationManager.IMPORTANCE_HIGH);
        ch.setLockscreenVisibility(Notification.VISIBILITY_PUBLIC);
        ch.enableVibration(true);
        ch.setVibrationPattern(new long[]{0, 180, 90, 180});
        ch.setSound(null, null);
        nm.createNotificationChannel(ch);
      }
      Notification n = new NotificationCompat.Builder(c, CH_REVEAL)
          .setSmallIcon(R.drawable.ic_stat_shomer)
          .setContentTitle(t(c, "צריכים עזרה? הקישו SOS", "Need help? Tap SOS", "تحتاجون مساعدة؟ اضغطوا SOS"))
          .setContentText(t(c, "יש " + seconds(c) + " שניות לבטל לפני שמשהו נשלח.", "You get " + seconds(c) + " seconds to cancel before anything is sent.",
              "لديكم " + seconds(c) + " ثوانٍ للإلغاء قبل إرسال أي شيء."))
          .addAction(sosAction(c))
          .setContentIntent(countdownIntent(c))
          .setVisibility(NotificationCompat.VISIBILITY_PUBLIC)
          .setPriority(NotificationCompat.PRIORITY_HIGH)
          .setCategory(NotificationCompat.CATEGORY_RECOMMENDATION)
          .setVibrate(new long[]{0, 180, 90, 180})
          .setTimeoutAfter(REVEAL_SHOW_MS)
          .setAutoCancel(true)
          .setOnlyAlertOnce(false)
          .build();
      nm.notify(REVEAL_ID, n);
    } catch (Throwable e) { log("reveal failed " + e.getClass().getSimpleName()); return false; }
    buzz(c, 200);
    log("reveal posted");
    return true;
  }

  static void clearReveal(Context c) {
    try { ((NotificationManager) c.getSystemService(Context.NOTIFICATION_SERVICE)).cancel(REVEAL_ID); } catch (Throwable e) {}
  }

  static void buzz(Context c, long ms) {
    try {
      Vibrator v = (Vibrator) c.getSystemService(Context.VIBRATOR_SERVICE);
      if (v == null) return;
      if (Build.VERSION.SDK_INT >= 26) v.vibrate(VibrationEffect.createOneShot(ms, 255));
      else v.vibrate(ms);
    } catch (Throwable e) {}
  }

  /** The countdown reached 0: broadcast now. Siren at once (this activity is in front, so the
   *  foreground service may start), the SOS handed to the web layer, the app brought up. */
  static void fire(Context c) { fire(c, "lock"); }

  /** v459: {@code reason} "button" when the in-app SOS button opened the countdown, otherwise "lock". */
  static void fire(Context c, String reason) {
    if (!"button".equals(reason)) reason = "lock";
    log("FIRE (" + reason + ")");
    try { ShakeService.markFired(); } catch (Throwable e) {}   // shake/volume re-fire guard
    try { VolumeSos.broadcastDone(); } catch (Throwable e) {}   // v455: no second SOS for 15 s
    try { SosTrackService.fired(c); } catch (Throwable e) {}   // 2 Jan 2027: the place goes on moving behind the lock. Never in the way of the siren
    try {
      if (!AlarmForegroundService.isPlaying() && !AlarmPlayer.isPlayingSos()) {
        Intent a = new Intent(c, AlarmForegroundService.class);
        if (Build.VERSION.SDK_INT >= 26) c.startForegroundService(a); else c.startService(a);
      }
    } catch (Throwable e) {
      AlarmForegroundService.note(e, "lock-start");
      try { AlarmPlayer.start(c, true); } catch (Throwable t) { AlarmForegroundService.note(t, "lock-fallback"); }
    }
    boolean fired = false;
    try { MainActivity a = MainActivity.sActive; if (a != null) fired = a.fireWebSos(reason); } catch (Throwable e) {}
    try {
      android.content.SharedPreferences sp = c.getSharedPreferences(ShakeService.PREFS, Context.MODE_PRIVATE);
      String k = sp.getString("sos_key", null);
      if (k == null) { k = java.util.UUID.randomUUID().toString(); sp.edit().putString("sos_key", k).commit(); }
      Intent open = new Intent(c, MainActivity.class);
      open.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_SINGLE_TOP | Intent.FLAG_ACTIVITY_CLEAR_TOP);
      open.putExtra("shomer_sos", reason);
      open.putExtra("shomer_sos_fired", fired);
      open.putExtra("shomer_sos_key", k);
      c.startActivity(open);
    } catch (Throwable e) {}
  }
}
