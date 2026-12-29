package il.co.shomerapp;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.app.Service;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.media.AudioManager;
import android.content.Intent;
import android.content.IntentFilter;
import android.database.ContentObserver;
import android.provider.Settings;
import android.hardware.Sensor;
import android.hardware.SensorEvent;
import android.hardware.SensorEventListener;
import android.hardware.SensorManager;
import android.os.Build;
import android.os.IBinder;
import android.os.PowerManager;
import android.os.VibrationEffect;
import android.os.Vibrator;

import androidx.core.app.NotificationCompat;

/**
 * v337: detection = ShakeDetector (deliberate back-and-forth jerks, gait rejected; same code as the web).
 * Runs only while the user's switch is on (prefs shomer_native/shake_enabled, set by the web app through
 * setShakeConfig). A detection never sounds the siren: it buzzes for the pre-alarm (PRE_ALARM_MS), shows a notification
 * with "ביטול – אני בסדר", and hands the web app the trigger, which runs the cancellable countdown.
 *
 * BACKGROUND SHAKE-TO-SOS — the capability a pure PWA cannot have.
 * A foreground service with a live accelerometer listener, so 5 hard shakes trigger the SOS
 * even when the app is backgrounded (and, on most devices, when swiped away — START_STICKY).
 * On trigger it sounds the un-silenceable alarm immediately AND launches the app with an
 * "shomer_sos=shake" intent so the web app completes the real SOS broadcast over REST/SSE.
 * Same gravity-compensated 5-shake algorithm as the web build.
 */
public class ShakeService extends Service implements SensorEventListener {
  private static final String CH = "shomer_shake";
  private SensorManager sm;
  private Sensor acc;
  private PowerManager.WakeLock wl;
  private static volatile long sLastFire;   // v370: static, so cancelNativeAlarm can clear it
  private ShakeDetector det;
  /* ── v342: NATIVE pre-alarm countdown ────────────────────────────────────────────────────
   * The siren and the 8-second countdown used to live entirely in the WebView's JavaScript
   * (sosPreStart -> setInterval -> sosPreEnd -> startSosAlarm). On a locked phone Android
   * suspends that WebView's timers, so the countdown never finished, the siren never sounded
   * and nothing was ever broadcast - a shake produced a vibration and nothing else.
   * This service is a foreground service and keeps running with the screen off, so the
   * countdown belongs here. The web layer still runs its own countdown and cancel UI when it
   * is awake; whichever cancel happens first stops this one too. */
  static final long PRE_ALARM_MS = 10000;   // v378: must match SOS_PRE_S (10) in shomer.html
  private static final android.os.Handler PRE = new android.os.Handler(android.os.Looper.getMainLooper());
  /* v371: volatile. These are written on the main looper (the sensor callback) and read from the
     Capacitor task thread (stopAlarm). A stale preTask read means removeCallbacks is skipped and
     the siren starts 8 s AFTER a cancel - the one thing the cancel exists to prevent. */
  private static volatile Runnable preTask;

  /** v370: a Handler delay runs on uptimeMillis, which does NOT advance while the CPU is in deep
   *  sleep and does not wake it. On a phone with a wake-up accelerometer nothing else holds a wake
   *  lock across these 8 seconds - the sensor wakes the CPU for onSensorChanged and it can suspend
   *  again the moment that returns. So the siren could arrive late or not at all on a locked phone:
   *  the very case v342 moved this countdown out of the WebView to fix. Hold the CPU for the
   *  countdown, with a timeout so the OS reclaims it even if this process dies. */
  private static volatile PowerManager.WakeLock preWl;   // v371: volatile, same race as preTask

  /** v371: drop a pending countdown and its wake lock. NOT the same thing as a user cancel - see
   *  cancelNativeAlarm, which also clears the re-fire stamp. Arming must not clear that stamp:
   *  armNativeAlarm used to call cancelNativeAlarm, so every fire wiped its own dedupe and a user
   *  who kept shaking pushed the native countdown back 8 s at a time - on a locked phone, where
   *  that countdown is the only siren, indefinitely. */
  /* v372: synchronized, together with armNativeAlarm. volatile fixed the stale READ; this fixes
     the lost UPDATE. A cancel landing inside the microseconds of a fresh arm could read the old
     task, have it replaced underneath, then null the field - orphaning a posted countdown that no
     later cancel could reach. The siren would start 8 s after the user said they were fine. */
  private static synchronized void clearPending() {
    try { if (preTask != null) { PRE.removeCallbacks(preTask); preTask = null; } } catch (Throwable e) {}
    try { if (preWl != null && preWl.isHeld()) preWl.release(); } catch (Throwable e) {}
    preWl = null;
  }

  static synchronized void armNativeAlarm(Context c) {
    final Context app = c.getApplicationContext();
    clearPending();
    try {
      PowerManager pm = (PowerManager) app.getSystemService(Context.POWER_SERVICE);
      preWl = pm.newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "shomer:prealarm");
      preWl.setReferenceCounted(false);
      preWl.acquire(PRE_ALARM_MS + 4000);
    } catch (Throwable e) {}
    preTask = new Runnable() {
      @Override public void run() {
        /* v373: claim this countdown under the same lock the cancel uses, or lose the last race
           in this path: the old code nulled preTask first, so a cancel arriving in the next few
           microseconds found nothing pending, stopped a siren that had not started, and then this
           runnable started it - an alarm sounding AFTER the user said they were fine, with the
           notification STOP the only way out. Exactly the thing a cancel exists to prevent. */
        /* v374: the START goes inside the monitor too. Claiming alone left a window where a
           cancel that arrived a moment later found nothing to cancel and stopped a siren that had
           not begun - and then this started it. Holding the lock across the start forces that
           cancel to queue behind it, so its stop lands after the siren exists and works. Only the
           main looper waits here, and only on itself, so there is no new way to hang. */
        /* v375: hold OUR wake lock by value. Read from the field later it could already belong
           to a newer countdown, and releasing that one would leave the fresh countdown running
           with nothing holding the CPU awake. */
        PowerManager.WakeLock mine;
        synchronized (ShakeService.class) {
          if (preTask != this) return;   // a cancel got here first - this countdown is void
          preTask = null;
          mine = preWl;
          try {
            /* The web layer's own siren may already be up. On a locked phone that siren IS
               AlarmPlayer - but AlarmPlayer also carries a linked SHOMER's alert, and treating
               someone else's alert as "already sounding" would end this user's own countdown in
               silence. Only an SOS cause counts. */
            if (!AlarmForegroundService.isPlaying() && !AlarmPlayer.isPlayingSos()) {
              Intent a = new Intent(app, AlarmForegroundService.class);
              if (Build.VERSION.SDK_INT >= 26) app.startForegroundService(a);
              else app.startService(a);
            }
          } catch (Throwable e) {
            /* v405: this was a bare swallow - the ONE siren start in the whole app without a
               fallback. On Android 12+ a backgrounded process gets
               ForegroundServiceStartNotAllowedException here, and a locked phone is exactly the
               case this native countdown exists to rescue: the user got ten seconds of pocket
               buzz, a notification, and then silence. Every other start site already falls back
               to AlarmPlayer, which runs inside THIS service and is therefore always startable.
               Now so does this one, and the throw is recorded instead of vanishing. */
            AlarmForegroundService.note(e, "prealarm-start");
            try { AlarmPlayer.start(app, true); } catch (Throwable t) { AlarmForegroundService.note(t, "prealarm-fallback"); }
          }
        }
        /* v371: the siren holds its own wake lock from here, so hand ours back instead of sitting
           on the CPU until the acquire timeout runs out. v375: ours by value, and also on the
           already-sounding path, which used to leave it held until the acquire timeout. */
        try { if (mine != null && mine.isHeld()) mine.release(); } catch (Throwable e) {}
        synchronized (ShakeService.class) { if (preWl == mine) preWl = null; }
        try { VolumeSos.broadcastDone(); } catch (Throwable e) {}   // v455: the countdown is over
      }
    };
    PRE.postDelayed(preTask, PRE_ALARM_MS);
  }

  /** Any cancel - the notification STOP, or "ביטול - אני בסדר" in the app - must kill this too,
   *  or a cancelled SOS would still start screaming 8 seconds later. */
  static synchronized void cancelNativeAlarm(Context c) {
    clearPending();
    try { TorchMorse.stop(); } catch (Throwable e) {}   /* v409: the light goes out with the alarm */
    /* v370: a cancel means the user decided this one was false. The 8 s re-fire guard must not
       then swallow a DELIBERATE second shake - the situation can turn real between the cancel and
       the next shake, and before this the phone answered that shake with nothing at all. */
    sLastFire = 0;
    try { VolumeSos.unlock(); } catch (Throwable e) {}   // v453: a deliberate 5 presses may fire again at once
    btnMs = 0;   // v382: a cancel closes the button window too
    /* v446: ...and stops listening. Posted to the main looper, where every arm happens; the task
       re-checks btnMs there, so a press that lands between this line and the post is kept. */
    final ShakeService s = sInst;
    if (s != null) PRE.post(s.disarmTask);
  }

  static final String PREFS = "shomer_native";
  /** v454: the lock-screen SOS fired (it broadcasts at once, so the native pre-alarm is not used): a
   *  volume or shake trigger in the next seconds must not start a second one. */
  static void markFired() { sLastFire = System.currentTimeMillis(); }

  /** v455: escalation on the volume path: the native pre-alarm ends now (its task claims itself under
   *  the lock, as at the normal end) and the web layer is told to send now. */
  static void escalateNow(Context c) {
    final Runnable t;
    synchronized (ShakeService.class) { t = preTask; }
    if (t != null) { PRE.removeCallbacks(t); PRE.post(t); }
    try { MainActivity a = MainActivity.sActive; if (a != null) a.sendWebNow(); } catch (Throwable e) {}
  }
  static boolean enabled(Context c) { return c.getSharedPreferences(PREFS, MODE_PRIVATE).getBoolean("shake_enabled", false); }
  static String sens(Context c) { String s = c.getSharedPreferences(PREFS, MODE_PRIVATE).getString("shake_sens", "medium"); return ("low".equals(s) || "high".equals(s)) ? s : "medium"; }

  @Override
  public int onStartCommand(Intent intent, int flags, int startId) {
    boolean on = enabled(this);
    sInst = this;   // v448: always - the volume SOS fires through this instance, shake on or off
    Notification n = buildNotification(VolumeSos.enabled(this));
    if (Build.VERSION.SDK_INT >= 34) {
      startForeground(2, n, android.content.pm.ServiceInfo.FOREGROUND_SERVICE_TYPE_SPECIAL_USE);
    } else {
      startForeground(2, n);
    }
    // v337: this service also hosts BeatTask (locked-phone alerts from my SHOMERs + dashboard presence),
    // so it keeps running; only the accelerometer follows the user's Shake-to-SOS switch.
    if (on) listen(); else unlisten();
    volSessionSync();   // v448: SOS by pressing volume 5 times
    revealSync();       // v454: shake to reveal the lock-screen SOS button
    pwrSync();          // v461: one power press + a hard shake, screen off or locked
    watchOpen();         // 270: since when the phone is open, for a tap on the notification
    try { BeatTask.start(this); } catch (Throwable e) {}   // keep this phone visible on the dashboard while the app is off-screen
    return START_STICKY;
  }

  /* ── v446: BATTERY. Listen only while the button window is open ─────────────────────────
   * Since v381 a shake counts only within BTN_WINDOW_MS of a volume press, yet the accelerometer
   * ran at ~50 Hz around the clock - a wake-up sensor or a partial wake lock, so the CPU never
   * slept and testers' batteries drained. Every one of those samples outside the window was
   * thrown away by the gate. Now the button watch runs all the time (it costs nothing), and a
   * genuine press ARMS the sensor for the window; armShake/disarmShake run on the main looper only.
   * sListening = the sensor is registered right now. sReady = the path works: an accelerometer
   * exists and registerListener accepted it (probed once here, v367's rule). The plugin reports
   * sReady as "listening", so the web layer keeps trusting the native shake path while idle. */
  static volatile boolean sReady = false;
  static volatile ShakeService sInst;   // so the static cancel can disarm (v448: and VolumeSos can fire)
  private boolean accWake;                      // the wake-up accelerometer needs no wake lock
  final Runnable disarmTask = new Runnable() {
    @Override public void run() {
      long age = System.currentTimeMillis() - btnMs;
      // a later press extended the window: wait for the rest of it
      if (btnMs != 0 && age >= 0 && age < BTN_WINDOW_MS + 2000) { PRE.postDelayed(this, BTN_WINDOW_MS + 2000 - age); return; }
      disarmShake();
    }
  };

  /** v447: a volume KEY seen by MainActivity (main thread). Always a human press - the key
   *  event exists only when someone pushed the button - so no self-write check is needed, and it
   *  works at full or zero volume, where VOLUME_CHANGED_ACTION is never sent. */
  static void volumeKey() {
    final ShakeService s = sInst;
    if (s == null) return;
    btnMs = System.currentTimeMillis();
    s.armShake();
  }

  private void armShake() {
    try {
      if (det == null || !sReady || sm == null || acc == null) return;   // switch off, or no sensor
      try { MainActivity a = MainActivity.sActive; if (a != null) a.notifyShakeArmed(); } catch (Throwable e) {}   // v447
      PRE.removeCallbacks(disarmTask);
      PRE.postDelayed(disarmTask, BTN_WINDOW_MS + 2000);
      if (!accWake) {
        // the plain accelerometer stops with the CPU: hold it for this window only, with a
        // timeout so the OS takes it back even if the disarm never runs
        if (wl == null) {
          PowerManager pm = (PowerManager) getSystemService(Context.POWER_SERVICE);
          wl = pm.newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "shomer:shake");
          wl.setReferenceCounted(false);
        }
        wl.acquire(BTN_WINDOW_MS + 4000);
      }
      if (sListening) return;   // already armed: the window was just extended
      resetDet();
      sListening = sm.registerListener(this, acc, SensorManager.SENSOR_DELAY_GAME);
      if (!sListening) { sReady = false; disarmShake(); }   // v367: believe the answer
    } catch (Throwable e) {}
  }

  private void disarmShake() {
    PRE.removeCallbacks(disarmTask);
    sListening = false;
    try { if (sm != null) sm.unregisterListener(this); } catch (Throwable e) {}
    try { if (wl != null && wl.isHeld()) wl.release(); } catch (Throwable e) {}
    resetDet();
  }

  private void resetDet() {
    if (det != null) det = new ShakeDetector(cLv);
    cInit = false; cCount = 0; cFirst = 0; cLast = 0;
  }

  private void listen() {
    cLv = sens(this); det = new ShakeDetector(cLv);   // (re)read the level on every start / config change
    sInst = this;
    startButtonWatch();   // v381: the gate is unconditional, so the button watch always runs
    // v368: ...and only skip the setup if the path is actually READY. A registerListener that
    // returned false left sm and acc non-null, so every later start returned here without trying
    // again - background shake dead for the life of the service, which is exactly the locked-screen
    // case this service exists for.
    if (sReady && sm != null && acc != null) return;
    sm = (SensorManager) getSystemService(Context.SENSOR_SERVICE);
    if (sm == null) return;
    // With the screen off the CPU sleeps and an ordinary accelerometer stops reporting -
    // that is why shake did nothing on a locked phone. Use the WAKE-UP accelerometer where
    // the phone has one (it wakes the CPU itself); otherwise armShake holds a partial wake lock
    // for the button window only (v446).
    acc = sm.getDefaultSensor(Sensor.TYPE_ACCELEROMETER, true);
    accWake = acc != null;
    if (acc == null) acc = sm.getDefaultSensor(Sensor.TYPE_ACCELEROMETER);
    // v367: believe registerListener's ANSWER. Taking acc != null as liveness meant a failed
    // registration still claimed the detector was running - and with the button gate on, the web
    // layer stands its own detector down on that claim. The one place this design could fail
    // CLOSED instead of open. v446: probe it once, then let go until a volume press arms it.
    sReady = (acc != null) && sm.registerListener(this, acc, SensorManager.SENSOR_DELAY_GAME);
    if (sReady && !sListening) { try { sm.unregisterListener(this); } catch (Throwable e) {} }
  }

  private void unlisten() {
    PRE.removeCallbacks(disarmTask);   // v446
    sReady = false;                    // v446
    sListening = false;   // v366
    det = null;
    stopButtonWatch();   // v359
    try { if (sm != null) sm.unregisterListener(this); } catch (Exception e) {}
    sm = null; acc = null;
    try { if (wl != null && wl.isHeld()) wl.release(); } catch (Exception e) {}
    wl = null;
  }

  @Override
  public void onSensorChanged(SensorEvent e) {
    /* v446: the window is long gone (a late disarm, a cancel, a sample after the probe): stop
       listening. The gate below would refuse this sample anyway. */
    long open = System.currentTimeMillis() - btnMs;
    if (open < 0 || open > BTN_WINDOW_MS + 2000) { disarmShake(); return; }
    ShakeDetector d = det; if (d == null) return;
    long t = e.timestamp / 1000000L;   // sensor clock, ms
    boolean hit = d.push(t, e.values[0], e.values[1], e.values[2]);
    // v347: the classic detector that worked until 16 Nov runs next to the new one (same as the web):
    // 8 strong peaks (gravity removed) within 1.5 s, at least 120 ms apart. Either one fires; the 8 s
    // countdown still guards every false start.
    float a = 0.9f;
    if (!cInit) { cgx = e.values[0]; cgy = e.values[1]; cgz = e.values[2]; cInit = true; }
    else {
      cgx = a * cgx + (1 - a) * e.values[0]; cgy = a * cgy + (1 - a) * e.values[1]; cgz = a * cgz + (1 - a) * e.values[2];
      double dx = e.values[0] - cgx, dy = e.values[1] - cgy, dz = e.values[2] - cgz;
      double mag = Math.sqrt(dx * dx + dy * dy + dz * dz);
      String lv = cLv;
      double thr = "low".equals(lv) ? 20.0 : ("high".equals(lv) ? 16.0 : 18.0);
      long now = System.currentTimeMillis();
      if (mag > thr && now - cLast > 120) {
        if (cFirst == 0 || now - cFirst > 1500) { cFirst = now; cCount = 0; }
        cCount++; cLast = now;
        if (cCount >= 8) { cCount = 0; cFirst = 0; hit = true; }
      }
    }
    if (!hit) return;
    // v359: with the button gate on, a shake only counts if a hardware button was pressed in
    // the last few seconds. Reset the counters so the gated shake does not leave a primed
    // detector that fires on the next stray jolt.
    /* v385: and a NEGATIVE age is refused too. currentTimeMillis is wall-clock, so an NTP or
       timezone correction after a press could leave the difference negative - permanently inside
       the window, which is the gate wide open. */
    long age = System.currentTimeMillis() - btnMs;
    if (age < 0 || age > BTN_WINDOW_MS) {   // v381: always - see btnGate
      cCount = 0; cFirst = 0;
      return;
    }
    fireSos("shake");
  }
  private float cgx, cgy, cgz; private boolean cInit; private int cCount; private long cFirst, cLast; private String cLv = "medium";

  /* ── v359: BUTTON + SHAKE gate ──────────────────────────────────────────────────────────
   * When the user switches this on, a shake alone does nothing: they must press a hardware
   * button (volume up/down or power) and shake within BTN_WINDOW_MS. That is what stops a
   * pocket, a jog or a dance floor from starting an SOS.
   * Both signals reach us with the screen off because this is a foreground service:
   *   - v384: no power/screen signal at all. ACTION_SCREEN_ON fires on lift-to-wake and on a
   *     notification waking the display, neither of which is a button press.
   *   - volume -> VOLUME_CHANGED_ACTION, plus a ContentObserver on the volume_* keys only
   * Default OFF: with the gate on, a two-handed gesture is impossible for someone whose arm
   * is held or whose phone is in a coat pocket, which is the case shake exists for. */
  /** v366: true while the accelerometer is actually registered (v446: only inside a button window;
   *  the plugin now reports sReady instead). Read by the plugin so the web
   *  layer can tell "the app is enforcing the gate" from "the plugin merely exists". A process
   *  death resets it to false, which is the safe direction - the web detector then stays on. */
  static volatile boolean sListening = false;
  /** v370: is at least one button signal actually registered? The accelerometer being live says
   *  nothing about the gate's INPUT. If both the receiver and the observers failed, btnMs would
   *  never update, every shake would be refused forever, and the web layer - which stands its own
   *  detector down on a healthy report - would leave nothing watching at all. */
  static volatile boolean sGateArmed = false;
  /** v386: when WE last wrote the alarm volume. Refusing the alarm stream outright closed the
   *  self-priming hole but also made the gesture unusable in the case it matters most: while a
   *  linked SHOMER's alert is ringing, Android routes the volume keys to the alarm stream, so a
   *  real press was refused and the user could not start their own SOS. Our own writes are
   *  stamped here, so an alarm-stream change that is not ours still counts as a press. */
  static volatile long sSelfVolMs = 0;
  static void markSelfVolume() { sSelfVolMs = System.currentTimeMillis(); }
  static final long BTN_WINDOW_MS = 10000;
  /* v382: static, so a cancel can close it. A cancel already clears the re-fire stamp; it must
     also close the button window, or "I'm fine" leaves ten seconds in which a bare shake starts
     a fresh SOS - and the volume restore that the cancel itself triggers used to prime it. */
  private static volatile long btnMs = 0;
  private BroadcastReceiver btnRx;
  private ContentObserver volObs;

  /** v381: UNCONDITIONAL. This used to read a preference, and that was the last hole: a web layer
   *  older than v378 wrote shake_btn_gate=false into every install that existed, so the service
   *  ran ungated until the web layer next configured it - which does not happen before a cold
   *  start, mid-onboarding, or after a reboot, when BootReceiver starts the service with no web
   *  layer involved at all. A bare shake was then detected and handed up, and the web layer had
   *  no way to know the gate had not been applied to THAT detection. A shake alone must never
   *  start an SOS, so the rule lives here, below any preference, any stale write and any ordering.
   *  If it ever becomes a user choice again, this is the one line to change. */
  static boolean btnGate(Context c) { return true; }

  private void startButtonWatch() {
    if (btnRx == null) {
      btnRx = new BroadcastReceiver() {
        @Override public void onReceive(Context c, Intent i) {
          /* v382: NOT the alarm stream. VOLUME_CHANGED_ACTION is broadcast for programmatic
             setStreamVolume too, and SHOMER raises the alarm stream to maximum whenever a siren
             starts and restores it whenever one stops - so the app was priming its own gate.
             After a cancel, or while a linked SHOMER's alert rang, a bare shake was inside the
             window and started a real SOS. The gate must only ever open for a human. */
          /* v385: an ALLOWLIST, not a denylist - a stream we cannot identify is refused, so an
             OEM that omits the extra cannot let our own siren prime the gate.
             v386: and the alarm stream is refused only when the change was OURS. Android routes
             the volume keys to the alarm stream while any alarm audio plays, so a blanket refusal
             made the gesture impossible exactly when a linked SHOMER's alert was ringing - the
             case where the user most needs to start their own SOS. */
          try {
            String act = i == null ? null : i.getAction();
            if ("android.media.VOLUME_CHANGED_ACTION".equals(act)) {   // v386: the only action in the filter
              int st = i.getIntExtra("android.media.EXTRA_VOLUME_STREAM_TYPE", -1);
              if (st < 0) return;                                   // cannot identify it: refuse
              /* v408: OUR OWN volume writes never count as a button press, whichever stream they
                 land on. This check used to sit inside the alarm branch only. v407 taught the
                 siren to borrow STREAM_MUSIC when Do-Not-Disturb pins the alarm stream at 0, and
                 that write - and the restore on stop - fell straight through to btnMs, re-opening
                 the gate with nobody touching the phone. Worse, the restore runs AFTER the cancel
                 has zeroed btnMs, so for ten seconds after cancelling a rerouted siren a bare
                 shake could start a real SOS. That is the v382 failure, reproduced on a new
                 stream, and it is exactly what the button gate exists to prevent. */
              if (System.currentTimeMillis() - sSelfVolMs < 2000) return;   // that one was ours
              if (st == AudioManager.STREAM_ALARM) {
                /* v387: an alarm-stream change counts as a press ONLY while alarm audio is
                   actually sounding, which is the only state in which Android routes the volume
                   keys there. Otherwise a Bedtime or Do-Not-Disturb schedule, an OEM profile or
                   any clock app muting alarms would open the gate with nobody near the phone. */
                boolean sounding = false;
                try { sounding = AlarmForegroundService.isPlaying() || AlarmPlayer.isPlaying(); } catch (Throwable e) {}
                if (!sounding) return;
                if (System.currentTimeMillis() - sSelfVolMs < 2000) return;   // that one was ours
              }
            }
          } catch (Throwable e) { return; }   /* v384: a malformed intent must not prime the gate */
          btnMs = System.currentTimeMillis();
          armShake();   // v446: listen for this window only
        }
      };
      IntentFilter f = new IntentFilter();
      /* v382: volume keys only. ACTION_SCREEN_ON fires on lift-to-wake, on an incoming
         notification waking the display and on always-on-display transitions - none of which is
         a button press, and each of which opened the gate for ten seconds. Screen-off was
         already excluded because a screen timeout fires it. So the gesture is a volume key, and
         the copy says exactly that. */
      f.addAction("android.media.VOLUME_CHANGED_ACTION");          // volume key, every recent Android
      try {
        // Android 13+ demands an export flag on a runtime receiver. These are system broadcasts,
        // so NOT_EXPORTED still receives them and nothing else can forge one.
        if (Build.VERSION.SDK_INT >= 33) registerReceiver(btnRx, f, Context.RECEIVER_NOT_EXPORTED);
        else registerReceiver(btnRx, f);
      } catch (Throwable e) { btnRx = null; }
    }
    if (volObs == null) {
      try {
        volObs = new ContentObserver(new android.os.Handler(android.os.Looper.getMainLooper())) {
          @Override public void onChange(boolean self) {
            /* v408: the observer had no self-check whatsoever, so SHOMER's own volume writes
               primed the gate through this path even when the broadcast above refused them. */
            if (System.currentTimeMillis() - sSelfVolMs < 2000) return;
            btnMs = System.currentTimeMillis();
            armShake();   // v446
          }
        };
        // ONE URI PER STREAM, notifyForDescendants = false. Observing Settings.System as a whole
        // fires on any system write - on a phone with adaptive brightness, screen_brightness is
        // rewritten as the light changes, which would hold the 10 s window permanently open and
        // make the gate block nothing at all.
        /* v383: NOT volume_alarm. The receiver above already refuses alarm-stream broadcasts,
           but a programmatic setStreamVolume writes this settings key too - so the observer was
           still priming the gate from SHOMER's own siren start and stop. Nothing a user presses
           before an SOS lands on the alarm stream, so dropping it costs nothing. */
        /* v385: and fewer keys. volume_notification, volume_system and volume_voice_call are
           rewritten by Do-Not-Disturb schedules and other apps, each of which opened a ten-second
           window with nobody touching the phone. The broadcast above is the real signal; these
           two are the fallback for devices that do not send it. */
        /* v447: Android 5+ stores the level per output device ("volume_music_speaker"...), so the
           bare keys are no longer written on current phones and this fallback never fired. Watch
           the per-device names too; same two streams, so no new source of false presses. */
        String[] keys = { "volume_music", "volume_ring", "volume_music_speaker", "volume_music_headset",
                          "volume_music_bt_a2dp", "volume_ring_speaker" };
        boolean obsOk = false;
        for (String k : keys) {
          try { getContentResolver().registerContentObserver(Settings.System.getUriFor(k), false, volObs); obsOk = true; }
          catch (Throwable e) {}
        }
        /* v371: a constructed observer is not a registered one. Claiming it would report the gate
           as armed with nothing feeding btnMs - every shake refused, and the web layer standing
           its own detector down on the strength of that report. */
        if (!obsOk) volObs = null;
      } catch (Throwable e) { volObs = null; }
    }
    sGateArmed = (btnRx != null || volObs != null);   // v370
  }

  private void stopButtonWatch() {
    sGateArmed = false;   // v370
    try { if (btnRx != null) unregisterReceiver(btnRx); } catch (Throwable e) {}
    btnRx = null;
    try { if (volObs != null) getContentResolver().unregisterContentObserver(volObs); } catch (Throwable e) {}
    volObs = null;
  }

  /* v448: reason = "shake" (dormant) or "volume" (5 presses, VolumeSos). */
  void fireSos(String reason) {
    disarmShake();   // v446: detected - stop listening until the next press
    long now = System.currentTimeMillis();
    /* v378: the guard must OUTLAST the countdown. At 8 s each (now 10) it expired exactly when the siren
       was due, so a shake a moment later re-armed a fresh countdown and pushed the siren back. */
    if (sLastFire != 0 && now - sLastFire < PRE_ALARM_MS + 2000) return;   // still shaking after it fired
    sLastFire = now;
    // The pre-alarm, felt in the pocket: a strong buzz every second, no sound. Cancel (web or
    // notification) stops it through AlarmPlayer.stop(), which cancels the vibrator.
    try {
      Vibrator v = (Vibrator) getSystemService(Context.VIBRATOR_SERVICE);
      if (v != null) {
        /* v379: derived from PRE_ALARM_MS. Hard-coded at 8 s it stopped two seconds before the
           siren once the countdown became 10 s - in a pocket that reads as "it cancelled". */
        int beats = (int) (PRE_ALARM_MS / 1000);
        long[] pat = new long[beats * 2 + 1]; pat[0] = 0;
        for (int i = 1; i < pat.length - 1; i += 2) { pat[i] = 450; pat[i + 1] = 550; }
        if (Build.VERSION.SDK_INT >= 26) v.vibrate(VibrationEffect.createWaveform(pat, -1));
        else v.vibrate(pat, -1);
      }
    } catch (Throwable e) {}
    // v342: start the NATIVE countdown immediately. This is what actually makes the siren sound
    // on a locked phone - everything below depends on the WebView waking up, which on most
    // devices it does not.
    armNativeAlarm(this);
    // 1) The app is running (screen off / locked / in the background): fire the SOS straight
    //    into the live web app - no need to wait for the screen to come up.
    boolean fired = false;
    try { MainActivity a = MainActivity.sActive; if (a != null) fired = a.fireWebSos(reason); } catch (Throwable e) {}
    fireSosLaunch(fired, reason);
  }

  // 2) Bring the SOS screen up over the lock screen (and start the app if it was closed).
  private void fireSosLaunch(boolean alreadyFired, String reason) {
    // Do NOT sound the alarm here. Bring up the app so the web layer runs the
    // CANCELLABLE countdown (a few seconds to abort a false alarm before anything is
    // broadcast or the loud alarm sounds). An accidental shake must never fire an
    // un-cancellable alarm.
    //
    // Android 10+ BLOCKS a background service from calling startActivity() directly, so
    // a screen-off shake used to do nothing until the user manually opened the app. The
    // fix is a FULL-SCREEN-INTENT notification — the same mechanism alarm clocks and
    // incoming calls use to surface UI over a locked/off screen from the background.
    Intent open = new Intent(this, MainActivity.class);
    open.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_SINGLE_TOP | Intent.FLAG_ACTIVITY_CLEAR_TOP);
    open.putExtra("shomer_sos", reason);
    open.putExtra("shomer_sos_fired", alreadyFired);
    try {
      android.content.SharedPreferences sp = getSharedPreferences("shomer_native", MODE_PRIVATE);
      String k = sp.getString("sos_key", null);
      if (k == null) { k = java.util.UUID.randomUUID().toString(); sp.edit().putString("sos_key", k).commit(); }
      open.putExtra("shomer_sos_key", k);
    } catch (Exception e) {}
    PendingIntent pi = PendingIntent.getActivity(this, 1, open,
        PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);

    NotificationManager nm = (NotificationManager) getSystemService(Context.NOTIFICATION_SERVICE);
    if (Build.VERSION.SDK_INT >= 26) {
      NotificationChannel fch = new NotificationChannel("shomer_shake_fire", "SHOMER SOS trigger", NotificationManager.IMPORTANCE_HIGH);
      fch.setDescription("Opens the SOS screen when you shake with the screen off");
      try { fch.setBypassDnd(true); } catch (Exception e) {}
      nm.createNotificationChannel(fch);
    }
    Notification fire = new NotificationCompat.Builder(this, "shomer_shake_fire")
        .setContentTitle("volume".equals(reason) ? "SH\u2721MER: שני כפתורי העוצמה, שוב ושוב"
            : "lock".equals(reason) ? "SH\u2721MER: SOS ממסך הנעילה" : "SH\u2721MER – זוהה ניעור")   // v454
        .setContentText("SOS יישלח בעוד " + (PRE_ALARM_MS / 1000) + " שניות. לא צריך? הקישו ביטול.")   // v379: derived, never a hard-coded number that drifts
        .setSmallIcon(R.drawable.ic_stat_shomer)
        .addAction(0, "ביטול – אני בסדר", AlarmForegroundService.stopIntent(this))
        .setTimeoutAfter(10 * 60 * 1000L)
        .setPriority(NotificationCompat.PRIORITY_MAX)
        .setCategory(NotificationCompat.CATEGORY_ALARM)
        .extend(LockSos.fsExtender(this, pi))   // 203: only where allowed (no USE_FULL_SCREEN_INTENT)
        .setContentIntent(pi)
        .setAutoCancel(true)
        .setOngoing(false)
        .build();
    try { nm.notify(7, fire); } catch (Exception e) {}

    // Fallback for the cases where a direct launch IS permitted (app recently foregrounded).
    try { startActivity(open); } catch (Exception e) {}
  }

  @Override public void onAccuracyChanged(Sensor sensor, int accuracy) {}

  /** v460 (Dave, 10 Dec): what a tap on the lock-screen entry does, in plain words. */
  private String lockBody() {
    return LockSos.t(this, "נפתחת ספירה קצרה, ואז השומרים שלכם מקבלים התראה עם המיקום. אפשר לבטל בלחיצה.",
        "A short countdown starts, then your SHOMERs get an alert with your location. One tap cancels.",
        "يبدأ عدّ قصير، ثم يتلقى حُرّاسكم تنبيهًا بموقعكم. نقرة واحدة تلغي.");
  }

  /* v448: on = SOS by pressing volume 5 times is on (shake is dormant and no longer named here).
     v454: on the lock screen (public, its own non-silent channel without sound) with one "SOS" action
     that opens the countdown (LockSos), unless the user switched the lock-screen SOS off. */
  private Notification buildNotification(boolean on) {
    LockSos.guardChannel(this);
    Intent open = new Intent(this, MainActivity.class);
    open.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
    PendingIntent pi = PendingIntent.getActivity(this, 0, open, PendingIntent.FLAG_IMMUTABLE);
    NotificationCompat.Builder b = new NotificationCompat.Builder(this, LockSos.CH_GUARD)
        .setVisibility(NotificationCompat.VISIBILITY_PUBLIC)
        .setGroup("shomer_sos_guard")   // its own group: Android otherwise folds it under SHOMER's other notifications on the lock screen (seen in the emulator test: "app updated" hid it)
        .setOnlyAlertOnce(true);   // the channel has no sound and no buzz; not setSilent, which files it as "silent" and many lock screens hide those
    /* v454: a lock screen shows this notification COLLAPSED, and a collapsed notification hides its
       action buttons (emulator test, Android 14). So the notification itself is the button: one tap
       anywhere on it opens the countdown, and its title says so. The action stays for the
       expanded view. */
    boolean lock = LockSos.lockOn(this);
    if (lock) b.addAction(LockSos.sosAction(this));
    return b
        .setContentTitle(lock ? LockSos.t(this, "צריכים עזרה? הקישו כאן", "Need help? Tap here", "تحتاجون مساعدة؟ انقروا هنا")   // v460 (Dave, 10 Dec)
            : on ? "SH\u2721MER – SOS בכפתור העוצמה פעיל" : "SH\u2721MER פועל ברקע")
        /* v379: this is the one line visible the entire time shake is armed, and it still promised
             the old behaviour - that a shake on its own opens the countdown. Someone who believed
             it would shake without pressing anything in a real emergency and nothing would
             happen. */
        .setContentText(lock ? lockBody()
            : on ? LockSos.t(this, "לחיצות חוזרות על שני כפתורי העוצמה פותחות ספירה של " + (PRE_ALARM_MS / 1000) + " שניות לביטול.",
                "Pressing both volume buttons, again and again, starts a " + (PRE_ALARM_MS / 1000) + "-second cancel countdown.",
                "الضغط المتكرر على زرّي الصوت يبدأ عدًّا من " + (PRE_ALARM_MS / 1000) + " ثوانٍ للإلغاء.")
                           : "כדי שהתראות מהשומרים שלך יגיעו גם כשהטלפון נעול")
        .setSmallIcon(R.drawable.ic_stat_shomer)
        .setStyle(lock ? new NotificationCompat.BigTextStyle().bigText(lockBody()) : null)   // v460: the whole sentence when expanded
        .setOngoing(true)
        .setContentIntent(lock ? LockSos.bodyIntent(this) : pi)
        .setPriority(NotificationCompat.PRIORITY_DEFAULT)
        .build();
  }

  /* ── v454: SHAKE TO REVEAL ──────────────────────────────────────────────────────────────
   * A strong shake (ShakeReveal: 3 peaks over 2.7 g inside 1.5 s, gait and drops rejected) posts the
   * "Need help? Tap SOS" notification. It never fires an SOS. Its own listener, so the dormant
   * button+shake path above (listen/armShake/disarmShake, which unregister `this`) cannot touch it.
   * Battery: the wake-up accelerometer is batched (REVEAL_LATENCY_US), so the CPU wakes about once a
   * second instead of 50 times; without a wake-up sensor it works while the CPU is awake. */
  static final int REVEAL_LATENCY_US = 1000000;
  private SensorManager rsm;
  private final ShakeReveal reveal = new ShakeReveal();
  private final SensorEventListener revealL = new SensorEventListener() {
    @Override public void onSensorChanged(SensorEvent e) {
      try {
        if (!reveal.push(e.timestamp / 1000000L, e.values[0], e.values[1], e.values[2])) return;
        LockSos.log("shake detected");
        if (BeatTask.webForeground && !locked()) { LockSos.log("reveal skipped: SHOMER on screen"); return; }
        if (android.os.SystemClock.elapsedRealtime() - pwrArmedAt < 9000) { LockSos.log("reveal skipped: power + shake window"); return; }   // v461   // behind the lock screen it is not on screen
        /* 270: only over a lock screen. On an unlocked phone the banner dropped over whatever app was in use, under the
           thumb, and one stray tap on it started the countdown. SOS there: the app, its notification or the tile. */
        if (!locked()) { LockSos.log("reveal skipped: phone is unlocked"); return; }
        if (AlarmForegroundService.isPlaying() || AlarmPlayer.isPlaying()) return;   // an SOS or an alert is already sounding
        LockSos.reveal(ShakeService.this);
      } catch (Throwable t) {}
    }
    @Override public void onAccuracyChanged(Sensor s, int a) {}
  };

  private boolean locked() {
    try { android.app.KeyguardManager k = (android.app.KeyguardManager) getSystemService(Context.KEYGUARD_SERVICE); return k != null && k.isKeyguardLocked(); }
    catch (Throwable e) { return true; }
  }

  private void revealSync() {
    if (!LockSos.revealOn(this)) { stopReveal(); return; }
    if (rsm != null) return;
    try {
      SensorManager m = (SensorManager) getSystemService(Context.SENSOR_SERVICE);
      if (m == null) return;
      Sensor a = m.getDefaultSensor(Sensor.TYPE_ACCELEROMETER, true);
      if (a == null) a = m.getDefaultSensor(Sensor.TYPE_ACCELEROMETER);
      if (a == null) { LockSos.log("no accelerometer"); return; }
      reveal.reset();
      boolean ok = m.registerListener(revealL, a, 20000, REVEAL_LATENCY_US);
      LockSos.log("reveal listening=" + ok + " wakeup=" + a.isWakeUpSensor());
      if (ok) rsm = m;
    } catch (Throwable e) { LockSos.log("reveal start failed"); }
  }

  private void stopReveal() {
    try { if (rsm != null) rsm.unregisterListener(revealL); } catch (Throwable e) {}
    rsm = null;
  }


  /* ── v461: POWER + SHAKE (Dave, 10 Dec) ─────────────────────────────────────────────────────────
   * Phone in a pocket: one press of the power button (the display turns on), then a hard shake within
   * 5 s opens the SOS countdown. PowerShake holds the rule (several presses within 2 s never count, so
   * Samsung's and Android's own multi-press SOS stay theirs). The accelerometer runs ONLY inside the 5 s
   * window, at game rate and not batched; the rest of the time this costs nothing but a broadcast.
   * Android may refuse to open the countdown screen from the background: then the countdown runs as a
   * heads-up notification (NotifCountdown) with Cancel and Send now. */
  static final String PREF_PWR = "pwr_shake_enabled", PREF_PWR_TEST = "pwr_test_until", PREF_PWR_HITS = "pwr_test_hits";
  private final PowerShake pwr = new PowerShake();
  private BroadcastReceiver pwrRx;
  private SensorManager psm;
  private volatile long pwrArmedAt = -100000;
  private final android.os.Handler pwrH = new android.os.Handler(android.os.Looper.getMainLooper());
  private final Runnable pwrPoll = () -> pwrResult(pwr.poll(android.os.SystemClock.elapsedRealtime()), "timer");
  private final SensorEventListener pwrL = new SensorEventListener() {
    @Override public void onSensorChanged(SensorEvent e) {
      long now = android.os.SystemClock.elapsedRealtime(), t = e.timestamp / 1000000L;
      if (Math.abs(t - now) > 10000) t = now;   // a sensor on another clock: use arrival time
      pwrResult(pwr.sample(t, e.values[0], e.values[1], e.values[2]), "shake");
    }
    @Override public void onAccuracyChanged(Sensor s, int a) {}
  };

  static boolean pwrOn(Context c) {
    try { return c.getSharedPreferences(PREFS, Context.MODE_PRIVATE).getBoolean(PREF_PWR, false); }   /* 270: off until the app says the user practised it */ catch (Throwable e) { return false; }
  }
  private boolean pwrTesting() {
    try { long left = getSharedPreferences(PREFS, Context.MODE_PRIVATE).getLong(PREF_PWR_TEST, 0) - android.os.SystemClock.elapsedRealtime(); return left > 0 && left <= 180000L; } catch (Throwable e) { return false; }   // 253: elapsedRealtime restarts at boot, so a value from before a restart must never keep practice on and swallow a real SOS
  }

  /* The display's own state changes are the presses: they arrive at once and one per change, where
     SCREEN_ON/OFF broadcasts come late and quick on-off-on flips can be merged into one (emulator test:
     3 quick presses looked like 1). The broadcasts are the fallback when no display listener can be added. */
  private android.hardware.display.DisplayManager pwrDm;
  private final WakeRule wake = new WakeRule();   // 261: a press, or only the phone leaving the ear?
  private final android.hardware.display.DisplayManager.DisplayListener pwrDl = new android.hardware.display.DisplayManager.DisplayListener() {
    @Override public void onDisplayAdded(int id) {}
    @Override public void onDisplayRemoved(int id) {}
    @Override public void onDisplayChanged(int id) {
      if (id != android.view.Display.DEFAULT_DISPLAY || pwrDm == null) return;
      android.view.Display d = pwrDm.getDisplay(id); if (d == null) return;
      boolean on = d.getState() == android.view.Display.STATE_ON || d.getState() == android.view.Display.STATE_VR;
      boolean awake = false;
      try { PowerManager pm = (PowerManager) getSystemService(Context.POWER_SERVICE); awake = pm != null && pm.isInteractive(); } catch (Throwable e) {}
      pwrWake(wake.display(on, awake), on);
    }
  };
  /* 261: only while the screen is dark in a call: is the phone still at the ear? */
  private SensorManager proxSm;
  private final SensorEventListener proxL = new SensorEventListener() {
    @Override public void onSensorChanged(SensorEvent e) { wake.proximity(e.values[0] < Math.min(e.sensor.getMaximumRange(), 5f)); }
    @Override public void onAccuracyChanged(Sensor s, int a) {}
  };
  private void proxOn() {
    if (proxSm != null) return;
    try {
      SensorManager m = (SensorManager) getSystemService(Context.SENSOR_SERVICE);
      Sensor p = m == null ? null : m.getDefaultSensor(Sensor.TYPE_PROXIMITY);
      if (p != null && m.registerListener(proxL, p, SensorManager.SENSOR_DELAY_NORMAL)) proxSm = m;
    } catch (Throwable e) {}   // no answer: the next screen-on counts as a press, as before
  }
  private void proxOff() {
    try { if (proxSm != null) proxSm.unregisterListener(proxL); } catch (Throwable e) {}
    proxSm = null;
  }
  private void pwrWake(int w, boolean on) {
    if (wake.dark()) proxOn(); else proxOff();
    if (w == WakeRule.PRESS_ON) pwrPress(true);
    else if (w == WakeRule.PRESS_OFF) pwrPress(false);
    else if (w == WakeRule.DARK) LockSos.log("screen dark, phone awake (near the ear): not a press");
  }

  /** v466: display listener AND screen on/off broadcast both feed this; whichever arrives first counts,
   *  the other is the same state and is dropped in WakeRule (some Samsungs report display changes late or merged). */
  private void pwrPress(boolean on) {
    if (on) pwrStrokeConfig();   // v467: the shake sensitivity and the sensor's range, before the window opens
    int r = pwr.press(android.os.SystemClock.elapsedRealtime(), on);
    LockSos.log("power press, screen " + (on ? "on" : "off") + (r == PowerShake.ARM ? ": window open 6 s" : r == PowerShake.DISARM ? ": window closed (another press)" : ""));
    if (r == PowerShake.ARM) pwrArm(); else if (r == PowerShake.DISARM) pwrSensorOff();
  }

  /** v467: the window's stroke rule follows the user's shake sensitivity, and never asks more than the
   *  accelerometer can read (some phones read only up to 2 g). */
  private void pwrStrokeConfig() {
    double range = 0;
    try {
      SensorManager m = (SensorManager) getSystemService(Context.SENSOR_SERVICE);
      Sensor a = m == null ? null : m.getDefaultSensor(Sensor.TYPE_ACCELEROMETER);
      if (a != null) range = a.getMaximumRange();
    } catch (Throwable e) {}
    double g = StrokeShake.thrFor(sens(this));
    pwr.setStroke(g, range);
  }

  private void pwrSync() {
    if (!pwrOn(this) && !pwrTesting()) { stopPwr(); return; }
    if (pwrRx != null || pwrDm != null) return;
    try {
      android.hardware.display.DisplayManager dm = (android.hardware.display.DisplayManager) getSystemService(Context.DISPLAY_SERVICE);
      android.view.Display d = dm.getDisplay(android.view.Display.DEFAULT_DISPLAY);
      wake.start(d != null && d.getState() == android.view.Display.STATE_ON);
      dm.registerDisplayListener(pwrDl, new android.os.Handler(android.os.Looper.getMainLooper()));
      pwrDm = dm;
      LockSos.log("power + shake listening (display)");
    } catch (Throwable e) { pwrDm = null; }
    pwrRx = new BroadcastReceiver() {
      @Override public void onReceive(Context c, Intent i) { boolean on = Intent.ACTION_SCREEN_ON.equals(i.getAction()); pwrWake(wake.broadcast(on), on); }
    };
    IntentFilter f = new IntentFilter(Intent.ACTION_SCREEN_ON);
    f.addAction(Intent.ACTION_SCREEN_OFF);
    try { registerReceiver(pwrRx, f); LockSos.log("power + shake listening (broadcast)"); } catch (Throwable e) { pwrRx = null; }
  }

  private BroadcastReceiver openRx = null;
  /** Keeps LockSos.sOpenSince, with power + shake on or off. Unknown stays 0, and then a tap on the notification is an SOS. */
  private void watchOpen() {
    if (openRx != null) return;
    LockSos.sOpenSince = 0;
    openRx = new BroadcastReceiver() {
      @Override public void onReceive(Context c, Intent i) {
        LockSos.sOpenSince = Intent.ACTION_USER_PRESENT.equals(i.getAction()) ? android.os.SystemClock.elapsedRealtime() : 0;
      }
    };
    IntentFilter f = new IntentFilter(Intent.ACTION_USER_PRESENT);
    f.addAction(Intent.ACTION_SCREEN_OFF);
    try {
      registerReceiver(openRx, f);
      android.app.KeyguardManager km = (android.app.KeyguardManager) getSystemService(Context.KEYGUARD_SERVICE);
      PowerManager pm = (PowerManager) getSystemService(Context.POWER_SERVICE);
      if (km != null && !km.isKeyguardLocked() && pm != null && pm.isInteractive()) LockSos.sOpenSince = android.os.SystemClock.elapsedRealtime();
    } catch (Throwable e) { openRx = null; }
  }

  private void stopPwr() {
    try { if (pwrRx != null) unregisterReceiver(pwrRx); } catch (Throwable e) {}
    pwrRx = null;
    try { if (pwrDm != null) pwrDm.unregisterDisplayListener(pwrDl); } catch (Throwable e) {}
    pwrDm = null;
    proxOff();
    pwrSensorOff();
  }

  private void pwrArm() {
    pwrArmedAt = android.os.SystemClock.elapsedRealtime();
    // v467: one short buzz you can feel = "press heard, shake now" (the 25 ms tick of v466 was too faint,
    // so a locked phone gave no sign that the press counted). Kept single: every screen-on opens a window.
    try { LockSos.buzz(this, 50); } catch (Throwable e) {}
    try {
      SensorManager m = (SensorManager) getSystemService(Context.SENSOR_SERVICE);
      Sensor a = m == null ? null : m.getDefaultSensor(Sensor.TYPE_ACCELEROMETER);
      if (a != null && m.registerListener(pwrL, a, SensorManager.SENSOR_DELAY_GAME)) psm = m;
    } catch (Throwable e) { LockSos.log("power window: no accelerometer"); }
    pwrH.removeCallbacks(pwrPoll);
    pwrH.postDelayed(pwrPoll, PowerShake.MULTI_MS + 30);
    pwrH.postDelayed(pwrPoll, PowerShake.WINDOW_MS + 60);
    pwrH.postDelayed(pwrPoll, PowerShake.WINDOW_MS + KeepShaking.UNTIL_MS + 60);   // 270: a shake seen at the very end, then nothing
  }

  private void pwrSensorOff() {
    pwrH.removeCallbacks(pwrPoll);
    try { if (psm != null) psm.unregisterListener(pwrL); } catch (Throwable e) {}
    psm = null;
  }

  private void pwrResult(int r, String why) {
    if (r == PowerShake.DISARM) { pwrSensorOff(); LockSos.log("power window closed, no shake"); }
    else if (r == PowerShake.FIRE) { pwrSensorOff(); pwrFire(); }
    else if (r == PowerShake.SHORT) {   // 270: pressed and shaken, but it stopped at once: no alarm, a buzz and the one-tap button instead
      LockSos.log("power + shake: the shake stopped, no countdown");
      if (pwr.armed()) { pwrH.postDelayed(pwrPoll, PowerShake.WINDOW_MS + 60); pwrH.postDelayed(pwrPoll, PowerShake.WINDOW_MS + KeepShaking.UNTIL_MS + 60); }   // still listening: they may shake again
      else pwrSensorOff();
      if (pwrTesting() || !pwrOn(this) || !LockSos.revealOn(this)) return;
      if (AlarmForegroundService.isPlaying() || AlarmPlayer.isPlaying() || SosCountdownActivity.sLive != null || NotifCountdown.running()) return;
      LockSos.reveal(this);
    }
  }

  private void pwrFire() {
    long dt = android.os.SystemClock.elapsedRealtime() - pwrArmedAt;
    if (pwrTesting()) {   // practice: nothing is sent
      try { android.content.SharedPreferences sp = getSharedPreferences(PREFS, Context.MODE_PRIVATE); int hits = sp.getInt(PREF_PWR_HITS, 0) + 1; android.content.SharedPreferences.Editor ed = sp.edit().putInt(PREF_PWR_HITS, hits); if (hits >= 3) ed.putLong(PREF_PWR_TEST, 0L); ed.commit(); } catch (Throwable e) {}   // 253: three tries done = practice over at once, also while the phone stays locked
      LockSos.log("power + shake (practice) detected " + dt + " ms after the press, nothing sent");
      LockSos.buzz(this, 120); pwrH.postDelayed(() -> LockSos.buzz(this, 120), 220);
      pwrPracticeNote();
      return;
    }
    if (!pwrOn(this)) return;
    if (AlarmForegroundService.isPlaying() || AlarmPlayer.isPlayingSos() || SosCountdownActivity.sLive != null || NotifCountdown.running()) { LockSos.log("power + shake ignored: an SOS is already running"); return; }
    LockSos.log("power + shake: FIRE " + dt + " ms after the press");
    final long asked = android.os.SystemClock.elapsedRealtime();
    try {
      Intent i = new Intent(this, SosCountdownActivity.class).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_SINGLE_TOP);
      startActivity(i);
    } catch (Throwable e) { LockSos.log("countdown screen start threw " + e.getClass().getSimpleName()); }
    pwrH.postDelayed(() -> {
      // 256: opened and already cancelled counts as opened too, so a fast Cancel never starts a second countdown
      if (SosCountdownActivity.sLive != null || SosCountdownActivity.sOpenedAt >= asked) { LockSos.log("power + shake: countdown screen opened"); return; }
      LockSos.log("power + shake: countdown screen blocked in the background, notification countdown instead");
      NotifCountdown.start(this);
    }, 350);   // a blocked start never throws: look whether the screen came up
  }

  private void pwrPracticeNote() {
    try {
      NotificationManager nm = (NotificationManager) getSystemService(Context.NOTIFICATION_SERVICE);
      LockSos.guardChannel(this);
      Notification n = new NotificationCompat.Builder(this, LockSos.CH_GUARD)
          .setSmallIcon(R.drawable.ic_stat_shomer)
          .setContentTitle(LockSos.t(this, "תרגול: זה עבד", "Practice: that worked", "تمرين: نجح ذلك"))
          .setContentText(LockSos.t(this, "כאן הייתה נפתחת ספירת ה-SOS. לא נשלח כלום.", "This is where the SOS countdown would open. Nothing was sent.", "هنا كان سيبدأ عدّ SOS. لم يُرسل شيء."))
          .setVisibility(NotificationCompat.VISIBILITY_PUBLIC)
          .setTimeoutAfter(10000).setAutoCancel(true)
          .build();
      nm.notify(14, n);
    } catch (Throwable e) {}
  }

  /* 204 (Dave, 12 Dec): the volume SOS is removed. No remote-volume media session, no volume level
   * watch and no volume forwarding: SHOMER never takes the volume keys or touches the volume for it. */
  private void volSessionSync() {}

  static boolean volSessionLive() { return false; }

  /** 253: the app was swiped away in the middle of a practice: power + shake is real again at once. */
  @Override
  public void onTaskRemoved(Intent rootIntent) {
    try { getSharedPreferences(PREFS, Context.MODE_PRIVATE).edit().putLong(PREF_PWR_TEST, 0L).apply(); } catch (Throwable e) {}
    super.onTaskRemoved(rootIntent);
  }

  @Override
  public void onDestroy() {
    stopReveal();          // v454
    stopPwr();             // v461
    try { if (openRx != null) unregisterReceiver(openRx); } catch (Throwable e) {}
    openRx = null; LockSos.sOpenSince = 0;
    unlisten();
    if (sInst == this) sInst = null;   // v446
    // v366: NEVER silence a sounding alarm on the way out. On a locked phone AlarmPlayer IS the
    // siren (startForegroundService throws there, so the plugin falls back to it), and this
    // service is torn down by disableBackgroundShake - which the web layer now calls on every
    // return to the app. Stopping the player here silenced a live emergency.
    /* v376: this is CLEANUP, not a silencer - AlarmPlayer.stop also cancels the STOP notification,
       the pre-alarm vibration and restores the alarm volume. The condition reads inverted on
       purpose: only run it when nothing is sounding. Do not "simplify" it into an unconditional
       stop; that silences a live siren on the way out of the service. */
    try { if (!AlarmPlayer.isPlaying() && !AlarmForegroundService.isPlaying()) AlarmPlayer.stop(this); } catch (Exception e) {}
    try { BeatTask.stop(); } catch (Throwable e) {}
    super.onDestroy();
  }

  @Override public IBinder onBind(Intent intent) { return null; }
}
