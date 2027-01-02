package il.co.shomerapp;

import android.Manifest;
import android.content.Context;
import android.content.Intent;
import android.net.Uri;
import android.os.Build;
import android.os.PowerManager;
import android.provider.Settings;

import com.getcapacitor.JSObject;
import com.getcapacitor.Plugin;
import com.getcapacitor.PluginCall;
import com.getcapacitor.PluginMethod;
import com.getcapacitor.annotation.CapacitorPlugin;
import com.getcapacitor.annotation.Permission;

/**
 * Bridge the web app (shomer.html) to SHOMER's native capabilities. The web app
 * feature-detects window.Capacitor and calls these; on a plain browser it falls back to the
 * existing Web-Audio alarm and in-app shake — so it's one codebase, additive only.
 */
@CapacitorPlugin(
  name = "ShomerNative",
  permissions = {
    @Permission(alias = "notifications", strings = { "android.permission.POST_NOTIFICATIONS" })
  }
)
public class ShomerNativePlugin extends Plugin {

  /* ── the place of a live SOS behind the lock (SosTrackService) ── */
  private static volatile ShomerNativePlugin sLive;
  @Override public void load() { sLive = this; }
  /* The service outlives the page (swiped away). Nothing may be said to a page that is gone: the old web part of Android 11 crashes on that */
  @Override protected void handleOnDestroy() { if (sLive == this) sLive = null; super.handleOnDestroy(); }
  private static void main(Runnable r) { new android.os.Handler(android.os.Looper.getMainLooper()).post(() -> { try { r.run(); } catch (Throwable e) {} }); }
  private void done(PluginCall call, JSObject r) { main(() -> { if (sLive == this) call.resolve(r); }); }
  /** A new place: only a nudge, without the place itself. The page asks sosTrackState for it. */
  static void placeChanged() { if (sLive != null) main(() -> { ShomerNativePlugin p = sLive; if (p != null) p.notifyListeners("sosPlace", new JSObject()); }); }

  /** {sid, t0, uid, chan, name, tag, council, rt, apiKey, db}: the page hands the live SOS over, and again whenever something in it changes.
   *  Resolves {on}: false = Android doesn't allow it now (SHOMER isn't on the screen). The SOS itself never waits for this. */
  @PluginMethod
  public void sosTrackStart(final PluginCall call) {
    final Context c = getContext().getApplicationContext();
    new Thread(() -> {
      JSObject r = new JSObject(); boolean on = false;
      try {
        org.json.JSONObject o = new org.json.JSONObject(call.getData().toString());
        BeatTask.creds(c, o); for (String k : new String[]{"rt", "apiKey", "db"}) o.remove(k);
        SosTrackService.handOver(c, o);
        for (int i = 0; i < 20 && !(on = SosTrackService.up()); i++) Thread.sleep(100);
      } catch (Throwable e) {}
      r.put("on", on); done(call, r);
    }).start();
  }
  /** The SOS is over. Resolves {late} once nothing is on its way any more: late = a place may have landed after the stop, the page clears it again. */
  @PluginMethod
  public void sosTrackStop(final PluginCall call) {
    final boolean late = SosTrackService.stop(getContext().getApplicationContext(), "by the app", call.getString("sid", ""));
    new Thread(() -> { SosTrackService.quiet(25000); JSObject r = new JSObject(); r.put("late", late); done(call, r); }).start();
  }
  @PluginMethod
  public void sosTrackState(PluginCall call) {
    try { call.resolve(JSObject.fromJSONObject(SosTrackService.state())); } catch (Throwable e) { call.resolve(new JSObject()); }
  }
  /** Resolves when no write that began before this call is on its way any more (the council's point is deleted after that). */
  @PluginMethod
  public void sosTrackQuiet(final PluginCall call) { new Thread(() -> { SosTrackService.quiet(25000); done(call, new JSObject()); }).start(); }

  @PluginMethod
  public void isNative(PluginCall call) {
    JSObject r = new JSObject();
    r.put("native", true);
    r.put("platform", "android");
    call.resolve(r);
  }

  @PluginMethod
  public void startAlarm(PluginCall call) {
    Intent i = new Intent(getContext(), AlarmForegroundService.class);
    try {
      if (Build.VERSION.SDK_INT >= 26) getContext().startForegroundService(i);
      else getContext().startService(i);
    } catch (Exception e) {
      // Locked / backgrounded phone: Android won't start a new foreground service here.
      // ShakeService is already running in the foreground - sound the alarm from it.
      AlarmPlayer.start(getContext(), true);   // v375: this fallback IS the user's own SOS siren
    }
    call.resolve();
  }

  @PluginMethod
  public void stopAlarm(PluginCall call) {
    ShakeService.cancelNativeAlarm(getContext());   // v342: the web cancel must kill the native countdown too
    AlarmForegroundService.stopAlarm(getContext());
    AlarmPlayer.stop(getContext());
    try { ((android.app.NotificationManager) getContext().getSystemService(Context.NOTIFICATION_SERVICE)).cancel(7); } catch (Throwable e) {}   // the shake pre-alarm notice
    call.resolve();
  }

  /** v382: cancel ONLY the native pre-alarm countdown. stopAlarm also stops AlarmPlayer, which
   *  carries a linked SHOMER's alert - so the web layer cannot use it to clean up after a shake
   *  it refused without risking silencing someone else's live emergency. */
  /** v401: why the siren did not sound. Every failure in the alarm path used to be swallowed in
   *  silence, so a phone that never screamed could not be told from one that was never asked to.
   *  The web layer can read the last few back off a tester's own device. */
  @PluginMethod
  public void getAlarmFaults(PluginCall call) {
    JSObject r = new JSObject();
    try {
      com.getcapacitor.JSArray a = new com.getcapacitor.JSArray();
      synchronized (AlarmForegroundService.FAULTS) {
        for (String s : AlarmForegroundService.FAULTS) a.put(s);
      }
      r.put("faults", a);
    } catch (Throwable e) { r.put("faults", new com.getcapacitor.JSArray()); }
    try { r.put("playing", AlarmForegroundService.isPlaying() || AlarmPlayer.isPlaying()); } catch (Throwable e) {}
    call.resolve(r);
  }

  @PluginMethod
  public void cancelPreAlarm(PluginCall call) {
    try { ShakeService.cancelNativeAlarm(getContext()); } catch (Throwable e) {}
    try { ((android.app.NotificationManager) getContext().getSystemService(Context.NOTIFICATION_SERVICE)).cancel(7); } catch (Throwable e) {}
    /* v448: a refused trigger also stops the pre-alarm buzz - unless a siren is sounding, whose
       own vibration must stay. */
    try {
      if (!AlarmForegroundService.isPlaying() && !AlarmPlayer.isPlaying()) {
        android.os.Vibrator v = (android.os.Vibrator) getContext().getSystemService(Context.VIBRATOR_SERVICE);
        if (v != null) v.cancel();
      }
    } catch (Throwable e) {}
    call.resolve();
  }

  @PluginMethod
  public void enableBackgroundShake(PluginCall call) {
    Intent i = new Intent(getContext(), ShakeService.class);
    if (Build.VERSION.SDK_INT >= 26) getContext().startForegroundService(i);
    else getContext().startService(i);
    call.resolve();
  }

  /** Dashboard heartbeat settings from the web app (see BeatTask). */
  @PluginMethod
  public void beat(PluginCall call) {
    try { BeatTask.configure(getContext(), new org.json.JSONObject(call.getData().toString())); } catch (Throwable e) {}
    call.resolve();
  }

  /** A linked SHOMER's Alert / Alarm: loud on the ALARM stream (ignores silent mode). No notification
   *  STOP button - it stops only through the web layer after the cancel code, or the sender's remote stop. */
  @PluginMethod
  public void startGuardAlarm(PluginCall call) {
    try { AlarmPlayer.start(getContext()); } catch (Throwable e) {}
    call.resolve();
  }
  @PluginMethod
  public void gaHandled(PluginCall call) {
    try { BeatTask.markHandled(getContext(), call.getString("id", "")); } catch (Throwable e) {}
    call.resolve();
  }
  @PluginMethod
  public void stopGuardAlarm(PluginCall call) {
    try { BeatTask.clearGuardAlert(getContext()); } catch (Throwable e) {}
    call.resolve();
  }

  /** v337: the user's Shake-to-SOS switch and level, from the web app. The background service re-reads them. */
  @PluginMethod
  public void setShakeConfig(PluginCall call) {
    Context c = getContext();
    Boolean on = call.getBoolean("enabled", false);
    String sens = call.getString("sens", "medium");
    if (!"low".equals(sens) && !"high".equals(sens)) sens = "medium";
    /* v381: the gate is a rule now, not a setting - ShakeService.btnGate() ignores this pref
       entirely. The value is still written so an older web layer sees a consistent answer back,
       but nothing reads it to decide whether to gate. */
    Boolean gate = Boolean.TRUE;
    c.getSharedPreferences(ShakeService.PREFS, Context.MODE_PRIVATE).edit()
        .putBoolean("shake_enabled", on != null && on).putString("shake_sens", sens)
        .putBoolean("shake_btn_gate", gate != null && gate).commit();
    JSObject r = new JSObject(); r.put("ok", true); r.put("version", 470); r.put("btnGate", gate != null && gate);   // v448: plus SOS by pressing volume 5 times
    /* v366: is the detector really running? v446: the sensor now sleeps until a volume press arms
       it, so this reports sReady - an accelerometer that registerListener accepted, armed on demand. */
    r.put("listening", ShakeService.sReady);
    r.put("gateArmed", ShakeService.sGateArmed);   // v370: and is the button signal really registered?
    call.resolve(r);
  }

  /** v448: SOS by pressing volume 5 times. {enabled, test} from the web layer. enabled is sent true only
   *  once onboarding is done. test (max 90 s) reports the live count to the page and never fires.
   *  v454: also {lock, reveal, lang}: the lock-screen SOS button, shake to reveal it, and the app
   *  language for their labels. Absent keys leave the stored value as it is (an older web layer).
   *  Answers {version, notif (notifications allowed), session (the screen-off key route is up)}. */
  @PluginMethod
  public void setVolSosConfig(PluginCall call) {
    Context c = getContext();
    Boolean on = call.getBoolean("enabled", false);
    Boolean test = call.getBoolean("test", false);
    android.content.SharedPreferences.Editor ed = c.getSharedPreferences(ShakeService.PREFS, Context.MODE_PRIVATE).edit()
        .putBoolean(VolumeSos.PREF, on != null && on);
    if (call.getData().has("lock")) ed.putBoolean(LockSos.PREF_LOCK, Boolean.TRUE.equals(call.getBoolean("lock", false)));
    if (call.getData().has("reveal")) ed.putBoolean(LockSos.PREF_REVEAL, Boolean.TRUE.equals(call.getBoolean("reveal", false)));
    if (call.getData().has("pwr")) ed.putBoolean(ShakeService.PREF_PWR, Boolean.TRUE.equals(call.getBoolean("pwr", false)));   // v461
    if (call.getData().has("pwrTest")) {
      boolean pt = Boolean.TRUE.equals(call.getBoolean("pwrTest", false));
      ed.putLong(ShakeService.PREF_PWR_TEST, pt ? android.os.SystemClock.elapsedRealtime() + 180000L : 0L);
      if (pt) ed.putInt(ShakeService.PREF_PWR_HITS, 0);
    }
    if (call.getData().has("cd")) { Integer cdS = call.getInt("cd"); if (cdS != null) ed.putInt(LockSos.PREF_CD, Math.max(5, Math.min(15, cdS))); }   // v454: lock countdown = cancel window
    String lang = call.getString("lang", null);
    if ("he".equals(lang) || "en".equals(lang) || "ar".equals(lang)) ed.putString(LockSos.PREF_LANG, lang);
    ed.commit();
    VolumeSos.testUntil = (test != null && test) ? android.os.SystemClock.elapsedRealtime() + 90000L : 0L;
    VolumeSos.reset();
    // (Re)start the service so it opens or closes the volume route; it re-reads the switch. Not
    // started just to say "off" (before onboarding nothing should appear in the status bar).
    try {
      boolean want = (on != null && on) || (test != null && test) || ShakeService.sInst != null
          || Boolean.TRUE.equals(call.getBoolean("lock", false)) || Boolean.TRUE.equals(call.getBoolean("reveal", false))   // v454
          || Boolean.TRUE.equals(call.getBoolean("pwr", false)) || Boolean.TRUE.equals(call.getBoolean("pwrTest", false));   // v461
      Intent i = new Intent(c, ShakeService.class);
      if (want) {
        if (Build.VERSION.SDK_INT >= 26) c.startForegroundService(i); else c.startService(i);
      }
    } catch (Throwable e) {}
    JSObject r = new JSObject();
    r.put("ok", true); r.put("version", 470);   // 270: power + shake needs a shake that goes on, and is off until practised. 253: practice ends by itself and never survives a restart; cancelled countdowns are reported. 252: 209 plus the 17 Dec siren service type (Android 15). 209: power + shake also takes firm natural shakes (StrokeShake: gravity removed, hand turns counted), follows the shake sensitivity and the sensor range, clear double buzz when the press is heard. 208: power + shake listens to display AND screen broadcasts, lock press never blocks, easier shake, tick on arm. 207: lock then one press + shake fires; countdown UI failure falls back to the notification. 206: Cancel = the app gold CTA. 205: on-brand countdown. 204: full-screen countdown, no volume SOS
    r.put("fsi", true); r.put("fsiAllowed", fsiAllowed(c));
    boolean notif = false;
    try { notif = androidx.core.app.NotificationManagerCompat.from(c).areNotificationsEnabled(); } catch (Throwable e) {}
    r.put("notif", notif);
    r.put("session", ShakeService.volSessionLive());
    r.put("lock", LockSos.lockOn(c)); r.put("reveal", LockSos.revealOn(c));   // v454
    r.put("tile", true); r.put("tileAsk", Build.VERSION.SDK_INT >= 33);                  // v460: Quick Settings tile
    r.put("samsung", "samsung".equalsIgnoreCase(Build.MANUFACTURER));                     // v460: lock-screen shortcut help
    r.put("cancels", LockSos.cancels(c));   // 253
    r.put("pwr", true); r.put("pwrOn", ShakeService.pwrOn(c));                              // v461: power + shake
    call.resolve(r);
  }

  /** v455: "Volume SOS anywhere" (VolumeA11yService). {on: switched on in Android settings, live: bound now} */
  @PluginMethod
  public void a11yStatus(PluginCall call) {
    JSObject r = new JSObject();
    r.put("on", VolumeA11yService.enabled(getContext()));
    boolean avail = true;   // v458: the play-safe build has no such service in its manifest
    try { getContext().getPackageManager().getServiceInfo(new android.content.ComponentName(getContext(), VolumeA11yService.class), 0); }
    catch (Throwable e) { avail = false; }
    r.put("available", avail);
    r.put("live", VolumeA11yService.sOn);
    call.resolve(r);
  }

  /** v459 (Dave, 10 Dec): the in-app SOS button opens the same native countdown screen as every other
   *  trigger. Nothing is sent from here: the screen hands the SOS to the web layer only when it runs out. */
  @PluginMethod
  public void openSosCountdown(PluginCall call) {
    try {
      Intent i = new Intent(getContext(), SosCountdownActivity.class);
      i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_SINGLE_TOP);
      i.putExtra(SosCountdownActivity.EXTRA_TRIGGER, "button");
      getContext().startActivity(i);
      LockSos.log("countdown opened by the in-app SOS button");
      call.resolve();
    } catch (Throwable e) { call.reject("countdown open failed"); }
  }

  /** v461: practice of power + shake: how many were detected since the practice started (nothing is sent). */
  @PluginMethod
  public void pwrTestStatus(PluginCall call) {
    android.content.SharedPreferences sp = getContext().getSharedPreferences(ShakeService.PREFS, Context.MODE_PRIVATE);
    JSObject r = new JSObject();
    r.put("hits", sp.getInt(ShakeService.PREF_PWR_HITS, 0));
    long left = sp.getLong(ShakeService.PREF_PWR_TEST, 0) - android.os.SystemClock.elapsedRealtime();
    r.put("on", left > 0 && left <= 180000L);
    call.resolve(r);
  }

  /** v460: ask the system to add the "SOS" Quick Settings tile (Android 13+: one system prompt).
   *  Resolves {result}: "added", "already", "not_added", or "unsupported" below Android 13. */
  @PluginMethod
  public void requestAddTile(final PluginCall call) {
    if (Build.VERSION.SDK_INT < 33) { JSObject r = new JSObject(); r.put("result", "unsupported"); call.resolve(r); return; }
    try {
      android.app.StatusBarManager sbm = getContext().getSystemService(android.app.StatusBarManager.class);
      sbm.requestAddTileService(new android.content.ComponentName(getContext(), SosTileService.class), "SOS",
          android.graphics.drawable.Icon.createWithResource(getContext(), R.drawable.ic_stat_shomer),
          getContext().getMainExecutor(), code -> {
            JSObject r = new JSObject();
            r.put("result", code == android.app.StatusBarManager.TILE_ADD_REQUEST_RESULT_TILE_ADDED ? "added"
                : code == android.app.StatusBarManager.TILE_ADD_REQUEST_RESULT_TILE_ALREADY_ADDED ? "already"
                : code == android.app.StatusBarManager.TILE_ADD_REQUEST_RESULT_TILE_NOT_ADDED ? "not_added" : "error_" + code);
            LockSos.log("tile request: " + r.getString("result"));
            call.resolve(r);
          });
    } catch (Throwable e) { call.reject("tile request failed"); }
  }

  /** v460: Samsung lets the user put any app on the lock screen as a corner shortcut, but no app may set
   *  it. Open the closest settings screen that exists on this phone: One UI's lock-screen screens first,
   *  then the security settings, then Settings. Resolves {opened}. */
  @PluginMethod
  public void openLockShortcuts(PluginCall call) {
    Context c = getContext();
    Intent[] tries = {
        new Intent().setClassName("com.android.settings", "com.samsung.android.settings.lockscreen.LockScreenShortcutActivity"),
        new Intent().setClassName("com.android.settings", "com.android.settings.Settings$LockScreenSettingsActivity"),
        new Intent().setClassName("com.android.settings", "com.android.settings.Settings$LockscreenMenuActivity"),
        new Intent(Settings.ACTION_SECURITY_SETTINGS),
        new Intent(Settings.ACTION_SETTINGS) };
    String opened = "none";
    for (Intent i : tries) {
      try {
        if (i.resolveActivity(c.getPackageManager()) == null) continue;
        i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
        c.startActivity(i);
        opened = i.getComponent() != null ? i.getComponent().getShortClassName() : i.getAction();
        break;
      } catch (Throwable e) {}
    }
    LockSos.log("lock shortcuts settings: " + opened);
    JSObject r = new JSObject(); r.put("opened", opened); call.resolve(r);
  }

  /** v455: opens Android's accessibility settings (the web layer shows the disclosure first). */
  @PluginMethod
  public void openA11ySettings(PluginCall call) {
    try {
      Intent i = new Intent(Settings.ACTION_ACCESSIBILITY_SETTINGS);
      i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
      getContext().startActivity(i);
    } catch (Throwable e) {}
    call.resolve();
  }

  /** v337: a STOP tapped in the notification while the web app was not running. Returns {ts} once, then clears it. */
  @PluginMethod
  public void takeStopPending(PluginCall call) {
    android.content.SharedPreferences sp = getContext().getSharedPreferences(ShakeService.PREFS, Context.MODE_PRIVATE);
    long ts = sp.getLong("stop_pending", 0L);
    sp.edit().putLong("stop_pending", 0L).apply();
    JSObject r = new JSObject(); r.put("ts", ts);
    call.resolve(r);
  }

  @PluginMethod
  public void disableBackgroundShake(PluginCall call) {
    getContext().stopService(new Intent(getContext(), ShakeService.class));
    call.resolve();
  }

  /**
   * Ask Android to exempt SHOMER from battery optimisation. Without this, Doze and the
   * aggressive OEM battery managers (Xiaomi, Samsung, Huawei, Oppo) suspend the process
   * after the screen has been off for a while, and an incoming SOS never arrives.
   * Resolves {granted:true} if already exempt, otherwise opens the system dialog.
   */
  @PluginMethod
  public void requestBatteryExemption(PluginCall call) {
    JSObject r = new JSObject();
    try {
      if (Build.VERSION.SDK_INT < 23) { r.put("granted", true); call.resolve(r); return; }
      Context ctx = getContext();
      PowerManager pm = (PowerManager) ctx.getSystemService(Context.POWER_SERVICE);
      String pkg = ctx.getPackageName();
      if (pm != null && pm.isIgnoringBatteryOptimizations(pkg)) {
        r.put("granted", true); call.resolve(r); return;
      }
      Intent i = new Intent(Settings.ACTION_REQUEST_IGNORE_BATTERY_OPTIMIZATIONS);
      i.setData(Uri.parse("package:" + pkg));
      i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
      ctx.startActivity(i);
      r.put("granted", false); r.put("prompted", true);
      call.resolve(r);
    } catch (Exception e) {
      r.put("granted", false); r.put("error", String.valueOf(e.getMessage()));
      call.resolve(r);
    }
  }

  /** Android 14+: may this app show its SOS screen over the lock screen? */
  @PluginMethod
  public void canFullScreen(PluginCall call) {
    JSObject r = new JSObject();
    boolean ok = true;
    try {
      if (Build.VERSION.SDK_INT >= 34) {
        android.app.NotificationManager nm = (android.app.NotificationManager) getContext().getSystemService(Context.NOTIFICATION_SERVICE);
        ok = nm != null && nm.canUseFullScreenIntent();
      }
    } catch (Exception e) { ok = false; }
    r.put("granted", ok);
    call.resolve(r);
  }

  /** 204: may the countdown open full screen (the big Cancel on the lock screen)? Android 14+ asks the user;
   *  below 14 the declared permission is enough. */
  static boolean fsiAllowed(Context c) {
    try {
      if (Build.VERSION.SDK_INT >= 34) {
        android.app.NotificationManager nm = (android.app.NotificationManager) c.getSystemService(Context.NOTIFICATION_SERVICE);
        return nm != null && nm.canUseFullScreenIntent();
      }
      return true;
    } catch (Throwable e) { return false; }
  }

  /** 204: the one setup step for the full-screen countdown: Android 14+'s "full-screen notifications" page
   *  for SHOMER, else SHOMER's notification settings. Resolves {ok, fsiAllowed}. */
  @PluginMethod
  public void openFsiSettings(PluginCall call) {
    Context c = getContext();
    boolean ok = false;
    if (Build.VERSION.SDK_INT >= 34) {
      try {
        Intent i = new Intent(Settings.ACTION_MANAGE_APP_USE_FULL_SCREEN_INTENT);
        i.setData(Uri.parse("package:" + c.getPackageName()));
        i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
        c.startActivity(i); ok = true;
      } catch (Throwable e) {}
    }
    if (!ok) {
      try {
        Intent i = new Intent(Settings.ACTION_APP_NOTIFICATION_SETTINGS);
        i.putExtra(Settings.EXTRA_APP_PACKAGE, c.getPackageName());
        i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
        c.startActivity(i); ok = true;
      } catch (Throwable e) {}
    }
    JSObject r = new JSObject(); r.put("ok", ok); r.put("fsiAllowed", fsiAllowed(c));
    call.resolve(r);
  }

  /** Opens the system page where the user allows SHOMER to show the SOS over the lock screen. */
  @PluginMethod
  public void openFullScreenSettings(PluginCall call) {
    try {
      Intent i;
      if (Build.VERSION.SDK_INT >= 34) {
        i = new Intent(Settings.ACTION_MANAGE_APP_USE_FULL_SCREEN_INTENT);
        i.setData(Uri.parse("package:" + getContext().getPackageName()));
      } else {
        i = new Intent(Settings.ACTION_APP_NOTIFICATION_SETTINGS);
        i.putExtra(Settings.EXTRA_APP_PACKAGE, getContext().getPackageName());
      }
      i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
      getContext().startActivity(i);
    } catch (Exception e) {}
    call.resolve();
  }

  /** v355: one barometer reading for the floor estimate at SOS time. Always resolves:
   *  {ok:true, hPa, n} or {ok:false, reason} - never rejects, so a phone with no sensor just sends no floor. */
  @PluginMethod
  public void pressure(final PluginCall call) {
    try {
      PressureReader.read(getContext(), 2500L, new PressureReader.Result() {
        @Override public void done(boolean ok, double hPa, int samples, String reason) {
          JSObject r = new JSObject();
          r.put("ok", ok);
          if (ok) { r.put("hPa", hPa); r.put("n", samples); } else { r.put("reason", reason); }
          call.resolve(r);
        }
      });
    } catch (Throwable e) {
      JSObject r = new JSObject();
      r.put("ok", false);
      r.put("reason", "error");
      call.resolve(r);
    }
  }

  @PluginMethod
  public void requestNotifications(PluginCall call) {
    if (Build.VERSION.SDK_INT >= 33 && getPermissionState("notifications") != com.getcapacitor.PermissionState.GRANTED) {
      requestPermissionForAlias("notifications", call, "notifPermCallback");
    } else {
      call.resolve();
    }
  }

  /* v453: requestNotifications named this callback but it never existed, so Capacitor could not
     answer the call after the dialog. {granted}. */
  @com.getcapacitor.annotation.PermissionCallback
  private void notifPermCallback(PluginCall call) {
    JSObject r = new JSObject();
    r.put("granted", getPermissionState("notifications") == com.getcapacitor.PermissionState.GRANTED);
    call.resolve(r);
  }

  /* v453: the practice screen speaks its instruction in the user's language (he / en / ar). The
     WebView has no speech synthesis on most phones, so it is done here. {text, lang}. */
  private android.speech.tts.TextToSpeech tts;
  private boolean ttsReady;
  private String ttsPendingText, ttsPendingLang;

  @PluginMethod
  public void speak(PluginCall call) {
    final String text = call.getString("text", "");
    final String lang = call.getString("lang", "en");
    if (text == null || text.isEmpty()) { call.resolve(); return; }
    try {
      if (tts == null) {
        ttsPendingText = text; ttsPendingLang = lang;
        tts = new android.speech.tts.TextToSpeech(getContext().getApplicationContext(), status -> {
          ttsReady = status == android.speech.tts.TextToSpeech.SUCCESS;
          if (ttsReady && ttsPendingText != null) { say(ttsPendingText, ttsPendingLang); ttsPendingText = null; }
        });
      } else if (ttsReady) say(text, lang);
      else { ttsPendingText = text; ttsPendingLang = lang; }
    } catch (Throwable e) {}
    JSObject r = new JSObject(); r.put("ok", true); call.resolve(r);
  }

  private void say(String text, String lang) {
    try {
      java.util.Locale loc = "he".equals(lang) ? new java.util.Locale("iw", "IL")
          : "ar".equals(lang) ? new java.util.Locale("ar") : java.util.Locale.US;
      int ok = tts.setLanguage(loc);
      if (ok == android.speech.tts.TextToSpeech.LANG_MISSING_DATA || ok == android.speech.tts.TextToSpeech.LANG_NOT_SUPPORTED) {
        if ("he".equals(lang)) tts.setLanguage(new java.util.Locale("he", "IL"));
      }
      tts.setSpeechRate(0.95f);
      tts.speak(text, android.speech.tts.TextToSpeech.QUEUE_FLUSH, null, "shomer-vp");
    } catch (Throwable e) {}
  }

  @Override
  protected void handleOnDestroy() {
    try { if (tts != null) { tts.stop(); tts.shutdown(); } } catch (Throwable e) {}
    tts = null; ttsReady = false;
    super.handleOnDestroy();
  }
}
