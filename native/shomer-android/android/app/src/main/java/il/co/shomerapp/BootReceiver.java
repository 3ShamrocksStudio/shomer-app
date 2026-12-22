package il.co.shomerapp;

import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.os.Build;

/**
 * A safety app that stops guarding after a phone reboot is not a safety app.
 * On BOOT_COMPLETED (and on the OEM quick-boot variants) this restarts the
 * background shake-to-SOS service so protection resumes without the user having
 * to remember to open SHOMER.
 */
public class BootReceiver extends BroadcastReceiver {
  @Override
  public void onReceive(Context ctx, Intent intent) {
    if (intent == null || intent.getAction() == null) return;
    String a = intent.getAction();
    if (!Intent.ACTION_BOOT_COMPLETED.equals(a)
        && !"android.intent.action.QUICKBOOT_POWERON".equals(a)
        && !"com.htc.intent.action.QUICKBOOT_POWERON".equals(a)
        && !Intent.ACTION_MY_PACKAGE_REPLACED.equals(a)) return;   // 206: an app update stops the service; restart it
    try { LockSos.log("service restart after " + a); } catch (Throwable e) {}
    try { ctx.getSharedPreferences(ShakeService.PREFS, Context.MODE_PRIVATE).edit().putLong(ShakeService.PREF_PWR_TEST, 0L).commit(); } catch (Throwable e) {}   // 253: no practice survives a restart or an update
    // v337: the service starts either way (it also carries locked-phone SHOMER alerts); it listens to the
    // accelerometer only if the user's Shake-to-SOS switch is on.
    try {
      Intent svc = new Intent(ctx, ShakeService.class);
      if (Build.VERSION.SDK_INT >= 26) ctx.startForegroundService(svc);
      else ctx.startService(svc);
    } catch (Exception ignored) {}
  }
}
