package il.co.shomerapp;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.content.Context;
import android.content.Intent;
import android.os.Build;
import android.os.Handler;
import android.os.Looper;
import android.os.SystemClock;

import androidx.core.app.NotificationCompat;

/**
 * v461: the SOS countdown as a heads-up notification, for when Android will not let SHOMER open its
 * countdown screen from the background (Android 10+ background-start rules; the power + shake trigger
 * fires from the foreground service). Same countdown length, the same soft rising chime on the alarm
 * stream, gentle vibration and torch (CountdownAlarm), big "Cancel, I'm OK" and "Send now" actions that
 * work without unlocking, and a tap opens the countdown screen, which takes over the time left.
 * 204 (Dave, 12 Dec: "a clear, undeniable, on screen option for shut down"): the notification carries a
 * full-screen intent (USE_FULL_SCREEN_INTENT, CATEGORY_ALARM, IMPORTANCE_HIGH channel), so on a locked or
 * sleeping phone Android opens the countdown screen with its huge Cancel at once. Where Android 14+ does
 * not allow full screen (canUseFullScreenIntent false) it stays a heads-up with "Cancel" as its first button.
 * (c) 2026 3Shamrocks Studio (Dave Markovich). All rights reserved.
 */
final class NotifCountdown {
  static final int ID = 13;
  static final String CH = "shomer_sos_countdown_alert";
  static final String ACT_CANCEL = "il.co.shomerapp.CD_CANCEL", ACT_NOW = "il.co.shomerapp.CD_NOW";
  private static final Handler H = new Handler(Looper.getMainLooper());
  private static SosCountdown cd;
  private static CountdownAlarm alarm;
  private static long t0;
  private static int step, lastLeft;
  private static Context app;

  private NotifCountdown() {}

  static synchronized boolean running() { return cd != null && cd.state() == SosCountdown.RUNNING; }

  static synchronized void start(Context c) {
    if (running()) return;
    app = c.getApplicationContext();
    cd = new SosCountdown(LockSos.seconds(app));
    alarm = new CountdownAlarm(app);
    alarm.start();
    t0 = SystemClock.elapsedRealtime(); step = 0; lastLeft = -1;
    cd.start(t0);
    LockSos.log("notification countdown start (" + cd.SECONDS + " s, " + LockSos.lang(app) + ")");
    H.post(TICK);
  }

  private static final Runnable TICK = new Runnable() {
    @Override public void run() {
      synchronized (NotifCountdown.class) {
        if (cd == null) return;
        long now = SystemClock.elapsedRealtime();
        if (cd.tick(now)) { done(); return; }
        if (cd.state() != SosCountdown.RUNNING) return;
        int left = cd.left(now);
        if (left != lastLeft && left > 0) {
          if (lastLeft < 0) post(left);   // posted ONCE: the system counts down itself (chronometer). Re-posting every
          lastLeft = left;                // second collapsed the expanded card under the user's finger (Cancel missed).
          alarm.tick(step++, left);
        }
        long ms = (cd.SECONDS * 1000L - (now - t0)) % 1000L;
        H.postDelayed(this, ms <= 0 ? 1000 : Math.min(ms, 1000));
      }
    }
  };

  private static void post(int left) {
    try {
      NotificationManager nm = (NotificationManager) app.getSystemService(Context.NOTIFICATION_SERVICE);
      if (Build.VERSION.SDK_INT >= 26 && nm.getNotificationChannel(CH) == null) {
        NotificationChannel ch = new NotificationChannel(CH, "SHOMER SOS countdown (alert)", NotificationManager.IMPORTANCE_HIGH);
        ch.setSound(null, null); ch.enableVibration(false);   // CountdownAlarm chimes and vibrates itself
        ch.setLockscreenVisibility(Notification.VISIBILITY_PUBLIC);
        ch.setBypassDnd(false);
        nm.createNotificationChannel(ch);
      }
      Intent open = new Intent(app, SosCountdownActivity.class).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_SINGLE_TOP);
      PendingIntent piOpen = PendingIntent.getActivity(app, 61, open, PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
      PendingIntent piCancel = PendingIntent.getBroadcast(app, 62, new Intent(app, CountdownCancelReceiver.class).setAction(ACT_CANCEL), PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
      PendingIntent piNow = PendingIntent.getBroadcast(app, 63, new Intent(app, CountdownCancelReceiver.class).setAction(ACT_NOW), PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
      NotificationCompat.Action.Builder ac = new NotificationCompat.Action.Builder(0, LockSos.t(app, "ביטול, אני בסדר", "Cancel, I'm OK", "إلغاء، أنا بخير"), piCancel);
      NotificationCompat.Action.Builder an = new NotificationCompat.Action.Builder(0, LockSos.t(app, "שלחו עכשיו", "Send now", "أرسلوا الآن"), piNow);
      try { ac.setAuthenticationRequired(false); an.setAuthenticationRequired(false); } catch (Throwable e) {}
      Notification n = new NotificationCompat.Builder(app, CH)
          .setSmallIcon(R.drawable.ic_stat_shomer)
          .setColor(0xFFE8182C)
          .setContentTitle(LockSos.t(app, "שולחים SOS בעוד", "Sending SOS in", "إرسال SOS خلال"))
          .setContentText(LockSos.t(app, "עוד לא נשלח כלום", "Nothing has been sent yet", "لم يُرسل شيء بعد"))
          .setShowWhen(true).setWhen(System.currentTimeMillis() + left * 1000L)
          .setUsesChronometer(true).setChronometerCountDown(true)
          .setVisibility(NotificationCompat.VISIBILITY_PUBLIC)
          .setPriority(NotificationCompat.PRIORITY_MAX)
          .setCategory(NotificationCompat.CATEGORY_ALARM)
          .setOngoing(true).setOnlyAlertOnce(true).setAutoCancel(false)
          .setContentIntent(piOpen)                // a tap on the body opens the countdown screen too
          .setFullScreenIntent(piOpen, true)       // 204: the big Cancel screen on a locked or sleeping phone
          .addAction(ac.build()).addAction(an.build())   // Cancel FIRST: the heads-up when full screen is not allowed
          .setTimeoutAfter(cd.SECONDS * 1000L + 5000)
          .build();
      nm.notify(ID, n);
    } catch (Throwable e) { LockSos.log("notification countdown: " + e.getClass().getSimpleName()); }
  }

  private static void clear() {
    H.removeCallbacks(TICK);
    try { ((NotificationManager) app.getSystemService(Context.NOTIFICATION_SERVICE)).cancel(ID); } catch (Throwable e) {}
  }

  private static void done() {
    clear();
    if (alarm != null) alarm.stop(false);   // the siren takes the alarm stream
    LockSos.log("notification countdown done at " + (SystemClock.elapsedRealtime() - t0) + " ms");
    Context c = app; cd = null;
    try { LockSos.fire(c, "lock"); } catch (Throwable e) { LockSos.log("fire failed " + e.getClass().getSimpleName()); }
  }

  static synchronized void cancel() {
    if (cd == null || !cd.cancel()) return;
    clear();
    if (alarm != null) alarm.stop(true);
    LockSos.log("notification countdown cancelled at " + (SystemClock.elapsedRealtime() - t0) + " ms, nothing sent");
    LockSos.noteCancel(app);
    try { VolumeSos.unlock(); } catch (Throwable e) {}
    cd = null;
  }

  static synchronized void sendNow() {
    if (cd == null || !cd.fireNow()) return;
    LockSos.log("notification countdown: send now at " + (SystemClock.elapsedRealtime() - t0) + " ms");
    done();
  }

  /** The countdown screen opened (tap on the notification): it takes over. Returns when this countdown
   *  started (elapsedRealtime), or -1 if none was running. The chime and notification stop here. */
  static synchronized long takeOver() {
    if (!running()) return -1;
    long s = t0;
    cd.cancel(); clear();
    if (alarm != null) alarm.stop(true);   // 204: hand the alarm volume back; the screen's own chime takes over
    cd = null;
    LockSos.log("notification countdown handed to the screen");
    return s;
  }
}
