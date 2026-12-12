package il.co.shomerapp;

import android.app.Activity;
import android.app.KeyguardManager;
import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.content.Context;
import android.content.Intent;
import android.graphics.Canvas;
import android.graphics.Paint;
import android.graphics.RectF;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.os.PowerManager;
import android.os.SystemClock;
import android.util.TypedValue;
import android.view.Gravity;
import android.view.View;
import android.view.WindowManager;
import android.widget.FrameLayout;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.TextView;

import androidx.core.app.NotificationCompat;

/**
 * The SOS countdown (the user's cancel window, default 10 s), shown over the lock screen without
 * unlocking (showWhenLocked / turnScreenOn, also in the manifest). One big Cancel: nothing is sent.
 * At 0, or on escalation (still pressing), the SOS goes out (LockSos.fire).
 * v459 (Dave, 10 Dec):
 *  - EVERY trigger opens this screen: the lock-screen button, the volume buttons (any route), escalation.
 *  - It cannot be missed in Mute: rising alarm-usage beep, alarm-usage vibration and a torch blink every
 *    second (CountdownAlarm), a pulsing red flash over the whole screen, the count spoken on the alarm
 *    stream (TTS).
 *  - A "Cancel, I'm OK" action on its own lock-screen notification as well.
 *  - The colour moves from brand green (--grn) through amber (--amb) to SOS red (--r4) as time runs out:
 *    background, glow, ring and the once-a-second flash.
 *  - SH✡MER's own look, the same as the in-app pre-alarm screen (shomer.html .sos-pre): navy with a red
 *    glow, the PNG logo, the red ring that drains each second around the number, the gold pill. Heebo.
 *    Text follows the APP language (he / en / ar; RTL for he and ar).
 * Cancel needs no code here, as in the app: the pre-broadcast countdown is the fast false-alarm escape
 * and nothing has been shared yet. Stopping an ACTIVE SOS asks for the cancel code in the app.
 * Back also cancels. Leaving the screen any other way (power key, home) lets the countdown finish.
 * (c) 2026 3Shamrocks Studio (Dave Markovich). All rights reserved. Heebo: SIL Open Font License.
 */
public class SosCountdownActivity extends Activity {
  /* shomer.html tokens */
  private static final int N0 = 0xFF060F1E, N1 = 0xFF0A1628, N3 = 0xFF162440, G2 = 0xFFC09020, G3 = 0xFFC9A84C,
      G4 = 0xFFF5C840, R3 = 0xFFCC1426, R4 = 0xFFE8182C, TX0 = 0xFFF0F4FF, TX1 = 0xFFC8D4E8, TX2 = 0xFF8898B8,
      GRN = 0xFF0E8840, AMB = 0xFFC07808;   // v459: --grn / --amb: safe, then warning, then --r4 SOS red
  static final String EXTRA_CANCEL = "shomer_cd_cancel";
  static final String EXTRA_TRIGGER = "shomer_cd_trigger";   // v459: "button" = the in-app SOS button
  private static final int NOTIF_ID = 12;
  private static final String CH = "shomer_countdown_v2";   // v459: default importance - no heads-up over this screen

  private SosCountdown cd;
  private String trigger = "lock";
  static volatile SosCountdownActivity sLive;   // v455: escalation reaches the open countdown
  private final Handler h = new Handler(Looper.getMainLooper());
  private TextView sub, cancel, hint, sendBtn;
  private Ring ring;
  private View flash;
  private long flashAt = -1;   // when the last once-a-second flash started
  private GradientDrawable fallD, glowD;
  private int cur = GRN;
  private int lastSaid = -1, step = 0;
  private PowerManager.WakeLock wl;
  private android.speech.tts.TextToSpeech tts;
  private boolean ttsReady;
  private String ttsPending;
  private Object backCb;
  private CountdownAlarm alarm;
  private long t0;
  private Typeface black, medium;

  @Override
  protected void onCreate(Bundle b) {
    super.onCreate(b);
    try {
      if (Build.VERSION.SDK_INT >= 27) { setShowWhenLocked(true); setTurnScreenOn(true); }
      else getWindow().addFlags(WindowManager.LayoutParams.FLAG_SHOW_WHEN_LOCKED | WindowManager.LayoutParams.FLAG_TURN_SCREEN_ON);
      getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
      KeyguardManager km = (KeyguardManager) getSystemService(Context.KEYGUARD_SERVICE);
      LockSos.log("countdown over the lock screen: " + (km != null && km.isKeyguardLocked()));
    } catch (Throwable e) {}
    if (cancelIntent(getIntent())) { finish(); return; }   // a stale cancel tap with nothing running
    LockSos.clearReveal(this);
    try { if ("button".equals(getIntent().getStringExtra(EXTRA_TRIGGER))) trigger = "button"; } catch (Throwable e) {}
    cd = new SosCountdown(LockSos.seconds(this));
    sLive = this;
    try { black = androidx.core.content.res.ResourcesCompat.getFont(this, R.font.shomer_heebo_black); } catch (Throwable e) { black = Typeface.DEFAULT_BOLD; }
    try { medium = androidx.core.content.res.ResourcesCompat.getFont(this, R.font.shomer_heebo_medium); } catch (Throwable e) { medium = Typeface.DEFAULT; }
    buildUi();
    long fromNotif = NotifCountdown.takeOver();   // v461: opened from the notification countdown: keep its time (204: before our chime starts)
    alarm = new CountdownAlarm(this);
    alarm.start();
    try {
      PowerManager pm = (PowerManager) getSystemService(Context.POWER_SERVICE);
      wl = pm.newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "shomer:lockcd");
      wl.setReferenceCounted(false);
      wl.acquire(cd.SECONDS * 1000L + 4000);
    } catch (Throwable e) {}
    try {
      tts = new android.speech.tts.TextToSpeech(getApplicationContext(), st -> {
        ttsReady = st == android.speech.tts.TextToSpeech.SUCCESS;
        if (ttsReady) {
          try { tts.setAudioAttributes(alarm.attrs()); } catch (Throwable e) {}   // spoken on the alarm stream: heard in Mute
          setLang(); if (ttsPending != null) { say(ttsPending); ttsPending = null; }
        }
      });
    } catch (Throwable e) {}
    if (Build.VERSION.SDK_INT >= 33) {
      try {
        android.window.OnBackInvokedCallback cb = this::userCancel;
        getOnBackInvokedDispatcher().registerOnBackInvokedCallback(android.window.OnBackInvokedDispatcher.PRIORITY_DEFAULT, cb);
        backCb = cb;
      } catch (Throwable e) {}
    }
    postNotification();
    t0 = SystemClock.elapsedRealtime();
    if (fromNotif > 0 && t0 - fromNotif < cd.SECONDS * 1000L) t0 = fromNotif;
    cd.start(t0);
    h.post(frame);   // colour and flash run on the countdown's own clock
    LockSos.log("countdown start (" + cd.SECONDS + " s, " + LockSos.lang(this) + ", " + trigger + ")");
    tick.run();
  }

  private boolean cancelIntent(Intent i) { return i != null && i.getBooleanExtra(EXTRA_CANCEL, false); }

  @Override protected void onNewIntent(Intent i) {
    super.onNewIntent(i);
    if (cancelIntent(i)) { LockSos.log("cancel from the notification"); userCancel(); return; }
    LockSos.log("tap ignored: countdown already open");
  }

  private final Runnable tick = new Runnable() {
    @Override public void run() {
      long now = SystemClock.elapsedRealtime();
      if (cd.tick(now)) { fireUi(); return; }
      if (cd.state() != SosCountdown.RUNNING) return;
      int left = cd.left(now);
      if (left != lastSaid && left > 0) {
        lastSaid = left;
        ring.set(left, cd.SECONDS);
        alarm.tick(step++, left);
        pulse();
        say(left == cd.SECONDS
            ? LockSos.t(SosCountdownActivity.this, "שולחים SOS בעוד " + left + " שניות", "Sending SOS in " + left + " seconds", "إرسال SOS خلال " + left + " ثوانٍ")
            : String.valueOf(left));
      }
      long ms = (cd.SECONDS * 1000L - (now - t0)) % 1000L;
      h.postDelayed(this, ms <= 0 ? 1000 : Math.min(ms, 1000));
    }
  };

  private void fireUi() {
    h.removeCallbacks(tick);
    h.removeCallbacks(frame); flash.setAlpha(0f);
    paint(1f);
    ring.set(0, cd.SECONDS);
    sub.setText(LockSos.t(this, "ה-SOS יוצא עכשיו", "Your SOS is going out now", "يُرسل SOS الآن"));
    cancel.setVisibility(View.GONE); hint.setVisibility(View.GONE); if (sendBtn != null) sendBtn.setVisibility(View.GONE);
    try { if (tts != null) tts.stop(); } catch (Throwable e) {}
    alarm.stop(false);   // the siren takes the alarm stream from here
    clearNotification();
    LockSos.log("countdown done at " + (SystemClock.elapsedRealtime() - t0) + " ms");
    try { LockSos.fire(this, trigger); } catch (Throwable e) { LockSos.log("fire failed " + e.getClass().getSimpleName()); }
    h.postDelayed(this::finish, 1500);   // the SOS screen comes up over this one
  }

  /** v455: escalation. Returns true if a running countdown was ended here. */
  boolean sendNow() {
    if (!cd.fireNow()) return false;
    LockSos.log("countdown escalated at " + (SystemClock.elapsedRealtime() - t0) + " ms: still pressing, broadcast now");
    runOnUiThread(this::fireUi);
    return true;
  }

  void cancelFromNotification() { LockSos.log("cancel from the notification"); userCancel(); }

  private void userCancel() {
    h.removeCallbacks(tick);
    if (alarm != null) alarm.stop(true);   // 204: silence first, the moment Cancel is tapped
    try { if (tts != null) tts.stop(); } catch (Throwable e) {}
    if (cd != null && cd.cancel()) { LockSos.log("countdown cancelled at " + (SystemClock.elapsedRealtime() - t0) + " ms, nothing sent"); try { VolumeSos.unlock(); } catch (Throwable e) {} }
    clearNotification();
    finish();
  }

  @SuppressWarnings("deprecation")
  @Override public void onBackPressed() { userCancel(); }

  @Override
  protected void onDestroy() {
    h.removeCallbacksAndMessages(null);
    if (sLive == this) sLive = null;
    if (alarm != null && cd != null && cd.state() != SosCountdown.FIRED) alarm.stop(true);
    clearNotification();
    try { if (Build.VERSION.SDK_INT >= 33 && backCb != null) getOnBackInvokedDispatcher().unregisterOnBackInvokedCallback((android.window.OnBackInvokedCallback) backCb); } catch (Throwable e) {}
    try { if (tts != null) { tts.stop(); tts.shutdown(); } } catch (Throwable e) {}
    try { if (wl != null && wl.isHeld()) wl.release(); } catch (Throwable e) {}
    super.onDestroy();
  }

  /* ── the lock-screen notification with "Cancel, I'm OK" ── */
  private void postNotification() {
    try {
      NotificationManager nm = (NotificationManager) getSystemService(Context.NOTIFICATION_SERVICE);
      if (Build.VERSION.SDK_INT >= 26) {
        NotificationChannel ch = new NotificationChannel(CH, "SHOMER SOS countdown", NotificationManager.IMPORTANCE_DEFAULT);
        ch.setSound(null, null); ch.enableVibration(false);   // this screen beeps and buzzes itself
        ch.setLockscreenVisibility(Notification.VISIBILITY_PUBLIC);
        nm.createNotificationChannel(ch);
      }
      Intent open = new Intent(this, SosCountdownActivity.class).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_SINGLE_TOP);
      Intent stop = new Intent(this, CountdownCancelReceiver.class);   // a broadcast: no keyguard, no new screen
      PendingIntent piOpen = PendingIntent.getActivity(this, 56, open, PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
      PendingIntent piStop = PendingIntent.getBroadcast(this, 57, stop, PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
      NotificationCompat.Action.Builder ab = new NotificationCompat.Action.Builder(0, LockSos.t(this, "ביטול, אני בסדר", "Cancel, I'm OK", "إلغاء، أنا بخير"), piStop);
      try { ab.setAuthenticationRequired(false); } catch (Throwable e) {}
      Notification n = new NotificationCompat.Builder(this, CH)
          .setSmallIcon(R.drawable.ic_stat_shomer)
          .setContentTitle(LockSos.t(this, "שולחים SOS בעוד " + cd.SECONDS + " שניות", "Sending SOS in " + cd.SECONDS + " seconds", "إرسال SOS خلال " + cd.SECONDS + " ثوانٍ"))
          .setContentText(LockSos.t(this, "עוד לא נשלח כלום", "Nothing has been sent yet", "لم يُرسل شيء بعد"))
          .setVisibility(NotificationCompat.VISIBILITY_PUBLIC)
          .setPriority(NotificationCompat.PRIORITY_DEFAULT)
          .setCategory(NotificationCompat.CATEGORY_ALARM)
          .setOngoing(false).setOnlyAlertOnce(true).setAutoCancel(true)   // v459: never sticks after Cancel or send
          .setContentIntent(piOpen)
          .addAction(ab.build())
          .setTimeoutAfter(cd.SECONDS * 1000L + 5000)
          .build();
      nm.notify(NOTIF_ID, n);
    } catch (Throwable e) { LockSos.log("countdown notification: " + e.getClass().getSimpleName()); }
  }

  private void clearNotification() {
    try { ((NotificationManager) getSystemService(Context.NOTIFICATION_SERVICE)).cancel(NOTIF_ID); } catch (Throwable e) {}
  }

  private void setLang() {
    try {
      String l = LockSos.lang(this);
      java.util.Locale loc = "he".equals(l) ? new java.util.Locale("iw", "IL") : "ar".equals(l) ? new java.util.Locale("ar") : java.util.Locale.US;
      int ok = tts.setLanguage(loc);
      if ((ok == android.speech.tts.TextToSpeech.LANG_MISSING_DATA || ok == android.speech.tts.TextToSpeech.LANG_NOT_SUPPORTED) && "he".equals(l))
        tts.setLanguage(new java.util.Locale("he", "IL"));
    } catch (Throwable e) {}
  }

  private void say(String s) {
    try {
      if (tts == null) return;
      if (!ttsReady) { ttsPending = s; return; }
      tts.speak(s, android.speech.tts.TextToSpeech.QUEUE_FLUSH, null, "shomer-cd");
    } catch (Throwable e) {}
  }

  /* ── UI ── */
  private float dp(float v) { return TypedValue.applyDimension(TypedValue.COMPLEX_UNIT_DIP, v, getResources().getDisplayMetrics()); }

  private TextView text(String s, float sp, int color, Typeface tf) {
    TextView t = new TextView(this);
    t.setText(s); t.setTextSize(TypedValue.COMPLEX_UNIT_SP, sp); t.setTextColor(color); t.setTypeface(tf);
    t.setGravity(Gravity.CENTER); t.setIncludeFontPadding(false);
    return t;
  }

  private static int mix(int a, int b, float t) {
    t = Math.max(0f, Math.min(1f, t));
    int ar = (a >> 16) & 255, ag = (a >> 8) & 255, ab = a & 255, br = (b >> 16) & 255, bg = (b >> 8) & 255, bb = b & 255;
    return 0xFF000000 | ((int) (ar + (br - ar) * t) << 16) | ((int) (ag + (bg - ag) * t) << 8) | (int) (ab + (bb - ab) * t);
  }

  /** v459 (Dave, 10 Dec): the colour says how much time is left. {@code p} 0 = start (green), 0.5 amber, 1 = SOS red.
   *  The whole background is that colour deepened into navy; the glow, ring and flash are the colour itself. */
  private void paint(float p) {
    cur = p < 0.5f ? mix(GRN, AMB, p * 2f) : mix(AMB, R4, (p - 0.5f) * 2f);
    try {
      if (fallD != null) fallD.setColors(new int[]{mix(cur, N1, 0.45f), mix(cur, N0, 0.78f)});
      if (glowD != null) glowD.setColors(new int[]{(cur & 0x00FFFFFF) | 0x80000000, cur & 0x00FFFFFF});
      if (ring != null) ring.tint(cur);
    } catch (Throwable e) {}
  }

  /** One flash over the whole screen with each second, in the current colour. */
  private void pulse() { flashAt = SystemClock.elapsedRealtime(); flash.setBackgroundColor(cur); }

  /** v459: about 30 frames a second from the countdown's own clock, NOT a ValueAnimator: with Android's
   *  "Remove animations" (or animator scale 0) an animator jumps straight to its end, which showed red from
   *  the first second and no flash at all. Colour: green -> amber -> red over the window. Flash: 0.42 -> 0
   *  over 700 ms from each second's start, in the current colour. */
  private final Runnable frame = new Runnable() {
    @Override public void run() {
      if (cd == null || cd.state() != SosCountdown.RUNNING) return;
      long now = SystemClock.elapsedRealtime();
      paint(Math.min(1f, (now - t0) / (cd.SECONDS * 1000f)));
      long f = flashAt < 0 ? 9999 : now - flashAt;
      flash.setAlpha(f >= 700 ? 0f : 0.42f * (1f - f / 700f));
      float b = 1f + 0.02f * (float) (0.5 - 0.5 * Math.cos(now % 2000L / 2000.0 * 2 * Math.PI));   // the pill breathes
      cancel.setScaleX(b); cancel.setScaleY(b);
      h.postDelayed(this, 33);
    }
  };

  private void buildUi() {
    String l = LockSos.lang(this);
    FrameLayout root = new FrameLayout(this);
    root.setLayoutDirection("en".equals(l) ? View.LAYOUT_DIRECTION_LTR : View.LAYOUT_DIRECTION_RTL);
    // .sos-pre background: a red glow over the navy fall
    GradientDrawable fall = new GradientDrawable(GradientDrawable.Orientation.TOP_BOTTOM, new int[]{N1, N0});
    root.setBackground(fall);
    fallD = fall;
    View glow = new View(this);
    GradientDrawable g = new GradientDrawable();
    g.setGradientType(GradientDrawable.RADIAL_GRADIENT);
    g.setColors(new int[]{0x66CC1426, 0x00CC1426});
    g.setGradientRadius(getResources().getDisplayMetrics().widthPixels * 0.9f);
    g.setGradientCenter(0.5f, 0.42f);
    glow.setBackground(g);
    glowD = g;
    root.addView(glow, new FrameLayout.LayoutParams(-1, -1));
    flash = new View(this);
    flash.setBackgroundColor(GRN);
    flash.setAlpha(0f);
    root.addView(flash, new FrameLayout.LayoutParams(-1, -1));

    /* 204 (Dave, 12 Dec: "a clear, undeniable, on screen option for shut down"): the screen is split in
       two. Top 58%: logo, title, ring, "nothing sent yet". Bottom 42%: ONE huge Cancel, edge to edge,
       gold on navy, under the thumb. "Send now" is small and kept apart in the top corner. */
    LinearLayout page = new LinearLayout(this);
    page.setOrientation(LinearLayout.VERTICAL);
    root.addView(page, new FrameLayout.LayoutParams(-1, -1));
    root.setClipChildren(false); page.setClipChildren(false);

    LinearLayout col = new LinearLayout(this);
    col.setOrientation(LinearLayout.VERTICAL);
    col.setGravity(Gravity.CENTER_HORIZONTAL);
    int pad = (int) dp(22);
    col.setPadding(pad, (int) dp(28), pad, (int) dp(8));
    page.addView(col, new LinearLayout.LayoutParams(-1, 0, 58f));
    col.setClipChildren(false); col.setClipToPadding(false);

    ImageView logo = new ImageView(this);
    logo.setImageResource(R.drawable.shomer_logo_big);
    logo.setScaleType(ImageView.ScaleType.FIT_CENTER);   // whole logo, never cropped
    logo.setAdjustViewBounds(true);
    logo.setContentDescription("SH\u2721MER");
    col.addView(logo, new LinearLayout.LayoutParams((int) dp(56), (int) dp(56)));

    col.addView(new View(this), new LinearLayout.LayoutParams(1, 0, 1f));
    col.addView(text(LockSos.t(this, "שולחים SOS בעוד", "Sending SOS in", "إرسال SOS خلال"), 24, TX0, black),
        new LinearLayout.LayoutParams(-1, -2));

    ring = new Ring(this);
    android.util.DisplayMetrics dm = getResources().getDisplayMetrics();
    int rs = (int) Math.min(Math.min(dp(220), dm.widthPixels * 0.56f), dm.heightPixels * 0.58f * 0.42f);
    LinearLayout.LayoutParams rp = new LinearLayout.LayoutParams(rs, rs);
    rp.topMargin = (int) dp(10); rp.bottomMargin = (int) dp(8);
    col.addView(ring, rp);
    ring.set(cd.SECONDS, cd.SECONDS);

    sub = text(LockSos.t(this, "עוד לא נשלח כלום", "Nothing has been sent yet", "لم يُرسل شيء بعد"), 17, TX1, medium);
    col.addView(sub, new LinearLayout.LayoutParams(-1, -2));
    col.addView(new View(this), new LinearLayout.LayoutParams(1, 0, 1f));

    // The huge Cancel: the whole lower 42%, high contrast (navy on gold), the label in the app language.
    FrameLayout cancelBox = new FrameLayout(this);
    cancelBox.setPadding((int) dp(12), (int) dp(6), (int) dp(12), (int) dp(14));
    cancelBox.setClipChildren(false); cancelBox.setClipToPadding(false);
    page.addView(cancelBox, new LinearLayout.LayoutParams(-1, 0, 42f));
    cancel = text(LockSos.t(this, "ביטול, אני בסדר", "Cancel, I'm OK", "إلغاء، أنا بخير"), 38, N0, black);
    GradientDrawable pill = new GradientDrawable(GradientDrawable.Orientation.TL_BR, new int[]{G2, G3, G4});
    pill.setCornerRadius(dp(36));
    pill.setStroke((int) dp(3), TX0);
    cancel.setBackground(pill);
    cancel.setElevation(dp(10));
    cancel.setPadding((int) dp(16), (int) dp(16), (int) dp(16), (int) dp(16));
    cancel.setClickable(true); cancel.setFocusable(true);
    cancel.setContentDescription(cancel.getText());
    cancel.setOnClickListener(v -> userCancel());
    cancelBox.addView(cancel, new FrameLayout.LayoutParams(-1, -1));

    hint = text(LockSos.t(this, "לחצו כדי לעצור", "Tap to stop", "انقروا للإيقاف"), 16, N1, medium);
    hint.setClickable(false);
    FrameLayout.LayoutParams hp = new FrameLayout.LayoutParams(-1, -2, Gravity.BOTTOM);
    hp.bottomMargin = (int) dp(34);
    cancelBox.addView(hint, hp);
    hint.setElevation(dp(11));   // drawn over the button face, taps go to the button

    // "Send now": small, outlined, in the top corner, far from the thumb.
    sendBtn = text(LockSos.t(this, "שלחו עכשיו", "Send now", "أرسلوا الآن"), 14, TX1, medium);
    GradientDrawable ob = new GradientDrawable();
    ob.setCornerRadius(dp(999)); ob.setStroke((int) dp(1), TX2); ob.setColor(0x33060F1E);
    sendBtn.setBackground(ob);
    sendBtn.setPadding((int) dp(14), (int) dp(8), (int) dp(14), (int) dp(8));
    sendBtn.setClickable(true); sendBtn.setFocusable(true);
    sendBtn.setContentDescription(sendBtn.getText());
    sendBtn.setOnClickListener(v -> { LockSos.log("send now tapped on the countdown screen"); sendNow(); });
    FrameLayout.LayoutParams np = new FrameLayout.LayoutParams(-2, -2, Gravity.TOP | Gravity.END);
    np.topMargin = (int) dp(30); np.setMarginEnd((int) dp(16));
    root.addView(sendBtn, np);

    paint(0f);
    setContentView(root);
  }

  /** The red ring from the app's pre-alarm screen: a track, a red bar that drains each second, an inner
   *  disc and the number; plus the SOS button's pulsing outer ring. */
  private final class Ring extends View {
    private final Paint track = new Paint(Paint.ANTI_ALIAS_FLAG), bar = new Paint(Paint.ANTI_ALIAS_FLAG),
        disc = new Paint(Paint.ANTI_ALIAS_FLAG), num = new Paint(Paint.ANTI_ALIAS_FLAG), halo = new Paint(Paint.ANTI_ALIAS_FLAG);
    private int left = 10, total = 10;
    private float haloT = 0f;
    Ring(Context c) {
      super(c);
      track.setStyle(Paint.Style.STROKE); track.setColor(0x33FFFFFF); track.setStrokeWidth(dp(8));
      bar.setStyle(Paint.Style.STROKE); bar.setColor(R4); bar.setStrokeWidth(dp(8)); bar.setStrokeCap(Paint.Cap.ROUND);
      bar.setShadowLayer(dp(8), 0, 0, 0xCCCC1426);
      disc.setColor(N3);
      num.setColor(TX0); num.setTextAlign(Paint.Align.CENTER); num.setTypeface(black);
      num.setShadowLayer(dp(14), 0, dp(2), 0x8CCC1426);
      halo.setStyle(Paint.Style.STROKE); halo.setColor(R3); halo.setStrokeWidth(dp(2));
      setLayerType(View.LAYER_TYPE_SOFTWARE, null);   // shadows on the arc and the number
    }
    void set(int l, int t) { left = l; total = Math.max(1, t); invalidate(); }
    void tint(int col) {
      bar.setColor(col); bar.setShadowLayer(dp(8), 0, 0, (col & 0x00FFFFFF) | 0xCC000000);
      halo.setColor(col); num.setShadowLayer(dp(14), 0, dp(2), (col & 0x00FFFFFF) | 0x8C000000);
      invalidate();
    }
    @Override protected void onDraw(Canvas c) {
      float w = getWidth(), hgt = getHeight(), cx = w / 2, cy = hgt / 2, r = Math.min(w, hgt) / 2 - dp(14);
      haloT = (SystemClock.elapsedRealtime() % 1100L) / 1100f;   // redrawn every frame by tint()
      halo.setAlpha((int) (150 * (1 - haloT)));
      c.drawCircle(cx, cy, r + dp(4) + dp(10) * haloT, halo);
      RectF o = new RectF(cx - r, cy - r, cx + r, cy + r);
      c.drawArc(o, 0, 360, false, track);
      c.drawArc(o, -90, 360f * left / total, false, bar);
      c.drawCircle(cx, cy, r * 0.80f, disc);
      num.setTextSize(r * 0.95f);
      Paint.FontMetrics fm = num.getFontMetrics();
      c.drawText(String.valueOf(left), cx, cy - (fm.ascent + fm.descent) / 2, num);
    }
  }
}
