package il.co.shomerapp;

import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;

/**
 * v459: "Cancel, I'm OK" on the countdown notification. A broadcast, not an activity launch, so a
 * tap on the lock screen never involves the keyguard and never opens a countdown by itself. Not
 * exported: only SHOMER's own immutable PendingIntent reaches it. Nothing is sent.
 * (c) 2026 3Shamrocks Studio (Dave Markovich). All rights reserved.
 */
public class CountdownCancelReceiver extends BroadcastReceiver {
  @Override public void onReceive(Context c, Intent i) {
    SosCountdownActivity a = SosCountdownActivity.sLive;
    if (a != null) a.runOnUiThread(a::cancelFromNotification);
    else { try { ((android.app.NotificationManager) c.getSystemService(Context.NOTIFICATION_SERVICE)).cancel(12); } catch (Throwable e) {} }
  }
}
