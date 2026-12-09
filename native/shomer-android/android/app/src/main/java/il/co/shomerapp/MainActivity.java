package il.co.shomerapp;

import android.os.Build;
import android.os.Bundle;
import android.view.WindowManager;
import android.content.Intent;
import android.Manifest;
import android.content.pm.PackageManager;
import androidx.core.app.ActivityCompat;
import androidx.core.content.ContextCompat;

import com.getcapacitor.BridgeActivity;

public class MainActivity extends BridgeActivity {
  @Override
  public void onCreate(Bundle savedInstanceState) {
    // Register SHOMER's native bridge BEFORE the web layer loads.
    registerPlugin(ShomerNativePlugin.class);
    super.onCreate(savedInstanceState);
    sActive = this;
    ensureCameraPermission();
    dispatchShakeSos(getIntent());
  }

  /** The live activity (and its WebView bridge) while it exists - ShakeService uses it to fire
   *  the SOS straight into the running web app, even with the screen off and the phone locked. */
  static volatile MainActivity sActive;

  /* v447: the volume KEY itself, while SHOMER is on screen. The service only heard about a press
     through VOLUME_CHANGED_ACTION, which Android sends only when the level actually moves: at
     full volume "up" (or at zero "down") nothing is sent, so button + shake did nothing at all.
     A key event reaching this activity is always a real press, whatever the level. It is passed
     on unchanged, so the volume still moves as usual. */
  @Override
  public boolean dispatchKeyEvent(android.view.KeyEvent ev) {
    try {
      int k = ev.getKeyCode();
      boolean vol = (k == android.view.KeyEvent.KEYCODE_VOLUME_UP || k == android.view.KeyEvent.KEYCODE_VOLUME_DOWN);
      /* v448: SOS by pressing volume 5 times. A held key arrives as repeats (v450: ignored, never resets).
         v449: the key is only counted, never consumed: it falls through to super below, so the
         volume still moves as usual. */
      if (vol && ev.getAction() == android.view.KeyEvent.ACTION_DOWN) {   // v458: test evidence (no personal data)
        try { android.util.Log.i("ShomerVol", "activity key " + (k == android.view.KeyEvent.KEYCODE_VOLUME_UP ? "up" : "down") + (VolumeSos.active(this) ? "" : " (volume SOS off)")); } catch (Throwable t) {}
      }
      if (vol && VolumeSos.active(this)) {
        if (ev.getAction() == android.view.KeyEvent.ACTION_DOWN) VolumeSos.activityPress(this, ev.getRepeatCount() > 0, k == android.view.KeyEvent.KEYCODE_VOLUME_UP);
      }
      if (vol && ev.getAction() == android.view.KeyEvent.ACTION_DOWN && ev.getRepeatCount() == 0) {
        ShakeService.volumeKey();
      }
    } catch (Throwable e) {}
    return super.dispatchKeyEvent(ev);
  }

  /** v447: tell the web layer the button window opened (the shake test shows "now shake"). */
  void notifyShakeArmed() {
    runOnUiThread(() -> {
      try { if (getBridge() != null) getBridge().eval("(typeof window.__shomerShakeArmed==='function')&&window.__shomerShakeArmed()", null); } catch (Throwable e) {}
    });
  }

  /** v448: the volume-SOS test shows the live press count (0..5). */
  void notifyVolCount(final int n) {
    runOnUiThread(() -> {
      try { if (getBridge() != null) getBridge().eval("(typeof window.__shomerVolCount==='function')&&window.__shomerVolCount(" + n + ")", null); } catch (Throwable e) {}
    });
  }

  @Override
  public void onResume() { super.onResume(); BeatTask.webForeground = true; }

  @Override
  public void onPause() { BeatTask.webForeground = false; super.onPause(); }

  @Override
  public void onDestroy() {
    if (sActive == this) sActive = null;
    super.onDestroy();
  }

  /** Hand the SOS to the web app and KEEP TRYING until the web app confirms it took it
   *  (the page may still be loading or reloading). Returns false if there is no bridge at all. */
  boolean fireWebSos(final String reason) {
    if (getBridge() == null) return false;
    deliverSos(reason.replace("'", ""), 0);
    return true;
  }

  /** v455: escalation (still pressing during the countdown): the web layer ends its countdown now.
   *  Retried until the page answers, like the SOS itself. */
  void sendWebNow() { deliverNow(0); }

  private void deliverNow(final int attempt) {
    runOnUiThread(() -> {
      try {
        if (getBridge() == null) return;
        getBridge().eval("(typeof window.__shomerNativeSendNow==='function')?window.__shomerNativeSendNow():'wait'", (v) -> {
          if (v != null && v.contains("ok")) { try { android.util.Log.i("ShomerVol", "web sent now"); } catch (Throwable t) {} return; }
          if (attempt < 20) getWindow().getDecorView().postDelayed(() -> deliverNow(attempt + 1), 500);
        });
      } catch (Exception e) { if (attempt < 20) getWindow().getDecorView().postDelayed(() -> deliverNow(attempt + 1), 500); }
    });
  }

  /** v337: the notification STOP reached the live web app: run "Stop - I'm OK" there. */
  boolean stopWeb() {
    if (getBridge() == null) return false;
    deliverStop(0);
    return true;
  }

  private void deliverStop(final int attempt) {
    runOnUiThread(() -> {
      try {
        if (getBridge() == null) return;
        getBridge().eval("(typeof window.__shomerNativeStop==='function')?window.__shomerNativeStop():'wait'", (v) -> {
          if (v != null && v.contains("ok")) return;
          if (attempt < 40) getWindow().getDecorView().postDelayed(() -> deliverStop(attempt + 1), 750);
        });
      } catch (Exception e) {
        if (attempt < 40) getWindow().getDecorView().postDelayed(() -> deliverStop(attempt + 1), 750);
      }
    });
  }

  private void deliverSos(final String reason, final int attempt) {
    runOnUiThread(() -> {
      try {
        // v340: the bridge may not exist yet on a cold start. Retry instead of dropping the
        // SOS on the floor - this used to return silently and the trigger was lost for good.
        if (getBridge() == null) {
          if (attempt < 60) getWindow().getDecorView().postDelayed(() -> deliverSos(reason, attempt + 1), 750);
          return;
        }
        // v340: use what the web layer ACTUALLY returns. This used to hard-code 'ok', so a
        // shake arriving before the settings had loaded was reported as delivered and the
        // retry loop stopped - the phone opened on the map and no SOS ever started.
        getBridge().eval("(typeof window.__shomerNativeSOS==='function')?(window.__shomerNativeSOS('" + reason + "')||'wait'):'wait'", (v) -> {
          if (v != null && v.contains("ok")) { try { android.util.Log.i("ShomerLock", "web took SOS: " + reason); } catch (Throwable t) {} return; }   // v454: test evidence, no personal data
          if (attempt < 60) getWindow().getDecorView().postDelayed(() -> deliverSos(reason, attempt + 1), 750);
        });
      } catch (Exception e) {
        if (attempt < 60) getWindow().getDecorView().postDelayed(() -> deliverSos(reason, attempt + 1), 750);
      }
    });
  }

  // Once the SOS screen is no longer on top, stop showing SHOMER over the lock screen.
  @Override
  public void onStop() {
    try {
      if (Build.VERSION.SDK_INT >= 27) { setShowWhenLocked(false); setTurnScreenOn(false); }
      else { getWindow().clearFlags(WindowManager.LayoutParams.FLAG_SHOW_WHEN_LOCKED | WindowManager.LayoutParams.FLAG_TURN_SCREEN_ON); }
      getWindow().clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
    } catch (Exception e) {}
    super.onStop();
  }

  /** A shake SOS must be visible over the lock screen and wake the display. */
  private void showOverLock() {
    try {
      if (Build.VERSION.SDK_INT >= 27) { setShowWhenLocked(true); setTurnScreenOn(true); }
      else { getWindow().addFlags(WindowManager.LayoutParams.FLAG_SHOW_WHEN_LOCKED | WindowManager.LayoutParams.FLAG_TURN_SCREEN_ON); }
      getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
    } catch (Exception e) {}
  }

  // Handle a shake that arrives while the app is ALREADY running (warm start).
  @Override
  protected void onNewIntent(Intent intent) {
    super.onNewIntent(intent);
    setIntent(intent);
    dispatchShakeSos(intent);
  }

  // Tell the web app to run its CANCELLABLE SOS countdown. The web layer owns the
  // grace period + cancel UI + alarm; native only signals the trigger.
  private void dispatchShakeSos(Intent intent) {
    String sos = intent != null ? intent.getStringExtra("shomer_sos") : null;
    if (sos == null) return;
    // Reopened from recents / restored after a kill: the old trigger must not start a new SOS.
    if ((intent.getFlags() & Intent.FLAG_ACTIVITY_LAUNCHED_FROM_HISTORY) != 0) return;
    // Only SHOMER's own shake service may start an SOS this way (the activity is exported).
    try {
      String k = getSharedPreferences("shomer_native", MODE_PRIVATE).getString("sos_key", null);
      if (k == null || !k.equals(intent.getStringExtra("shomer_sos_key"))) return;
    } catch (Exception e) { return; }
    intent.removeExtra("shomer_sos");
    showOverLock();
    // ShakeService already fired the SOS into the live web app; this launch only brings the
    // screen up. Don't fire twice (a second trigger during the countdown would cancel it).
    if (intent.getBooleanExtra("shomer_sos_fired", false)) return;
    // Not fired yet (app was closed): deliver once the web app is ready - retried, not a fixed wait.
    deliverSos(sos.replace("'", ""), 0);
  }

  // Theft-protection selfie needs the front camera. Capacitor grants the WebView's
  // getUserMedia request only when the OS CAMERA permission is already held, so ask once.
  private void ensureCameraPermission() {
    try {
      if (ContextCompat.checkSelfPermission(this, Manifest.permission.CAMERA) != PackageManager.PERMISSION_GRANTED) {
        ActivityCompat.requestPermissions(this, new String[]{Manifest.permission.CAMERA}, 7021);
      }
    } catch (Exception e) {}
  }
}
