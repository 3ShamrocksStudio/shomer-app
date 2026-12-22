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
 *    second (CountdownAlarm), a pulsing red flash (205: rising from the bottom edge), the count spoken on the alarm
 *    stream (TTS).
 *  - A "Cancel, I'm OK" action on its own lock-screen notification as well.
 *  - 205 (Dave, 12 Dec: 204's green ground and gold pill were off-brand): the approved mock. Navy radial
 *    ground that warms with an SOS-red glow from the bottom as time runs out, the PNG badge, a dial with a
 *    platinum-ticked navy bezel and a red arc that drains each second, the numeral in Frank Ruhl Libre,
 *    and the app's gold CTA button for Cancel (the whole button is the target; 206). "Send now" is a quiet link.
 *    Edge-to-edge with system-bar insets. Text follows the APP language (he / en / ar; RTL for he and ar).
 * Cancel needs no code here, as in the app: the pre-broadcast countdown is the fast false-alarm escape
 * and nothing has been shared yet. Stopping an ACTIVE SOS asks for the cancel code in the app.
 * Back also cancels. Leaving the screen any other way (power key, home) lets the countdown finish.
 * (c) 2026 3Shamrocks Studio (Dave Markovich). All rights reserved. Heebo, Frank Ruhl Libre: SIL Open Font License.
 */
public class SosCountdownActivity extends Activity {
  /* shomer.html tokens */
  private static final int CTA_TX = 0xFF23170A;   // the app's CTA text colour (.nudge-cta, .sh-x)
  private static final int N0 = 0xFF060F1E, N1 = 0xFF0A1628, N4 = 0xFF1C2C4E, N6 = 0xFF2E4070, G3 = 0xFFE0A828,
      P1 = 0xFF5C6B82, P2 = 0xFF8392AB, P3 = 0xFFB6C2D6, P4 = 0xFFE6ECF6, R1 = 0xFF8A0E1A, R4 = 0xFFE8182C,
      TX0 = 0xFFF0F4FF, TX1 = 0xFFC8D4E8;   // 205: BRAND.md tokens only, no green
  static final String EXTRA_CANCEL = "shomer_cd_cancel";
  static final String EXTRA_TRIGGER = "shomer_cd_trigger";   // v459: "button" = the in-app SOS button
  private static final int NOTIF_ID = 12;
  private static final String CH = "shomer_countdown_v2";   // v459: default importance - no heads-up over this screen

  private SosCountdown cd;
  private String trigger = "lock";
  static volatile SosCountdownActivity sLive;   // v455: escalation reaches the open countdown
  private final Handler h = new Handler(Looper.getMainLooper());
  private TextView sub, sendLabel;
  private View sendBtn, plate;
  private Dial dial;
  private Backdrop backdrop;
  private View flash;
  private long flashAt = -1;   // when the last once-a-second flash started
  private int lastSaid = -1, step = 0;
  private PowerManager.WakeLock wl;
  private android.speech.tts.TextToSpeech tts;
  private boolean ttsReady;
  private String ttsPending;
  private Object backCb;
  private CountdownAlarm alarm;
  private long t0, shownAt;
  static volatile long sOpenedAt;   // 256: the last time this screen opened, also after it closed
  private Typeface black, medium, semi, xbold, frank;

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
    sLive = this; sOpenedAt = SystemClock.elapsedRealtime();
    try { black = androidx.core.content.res.ResourcesCompat.getFont(this, R.font.shomer_heebo_black); } catch (Throwable e) { black = Typeface.DEFAULT_BOLD; }
    try { medium = androidx.core.content.res.ResourcesCompat.getFont(this, R.font.shomer_heebo_medium); } catch (Throwable e) { medium = Typeface.DEFAULT; }
    try { semi = androidx.core.content.res.ResourcesCompat.getFont(this, R.font.shomer_heebo_semibold); } catch (Throwable e) { semi = medium; }
    try { xbold = androidx.core.content.res.ResourcesCompat.getFont(this, R.font.shomer_heebo_extrabold); } catch (Throwable e) { xbold = black; }
    try { frank = androidx.core.content.res.ResourcesCompat.getFont(this, R.font.shomer_frank_black); } catch (Throwable e) { frank = Typeface.create(Typeface.SERIF, Typeface.BOLD); }
    try { buildUi(); }
    catch (Throwable e) {   // 207: a UI bug must never kill the SOS path: fall back to the notification countdown
      LockSos.log("countdown screen failed: " + e);
      if (sLive == this) sLive = null;
      try { NotifCountdown.start(getApplicationContext()); } catch (Throwable e2) { LockSos.log("notification countdown fallback: " + e2); }
      finish();
      return;
    }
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
    shownAt = SystemClock.elapsedRealtime();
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
        dial.set(left, cd.SECONDS);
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
    dial.set(0, cd.SECONDS);
    sub.setText(LockSos.t(this, "ה-SOS יוצא עכשיו", "Your SOS is going out now", "يُرسل SOS الآن"));
    if (plate != null) plate.setVisibility(View.INVISIBLE); if (sendBtn != null) sendBtn.setVisibility(View.GONE);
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

  /* ── UI ── 205 (Dave, 12 Dec): the approved mock. Navy ground, the badge, the dial, the app's gold
     CTA button for Cancel (206). Brand tokens only (BRAND.md): navy base, gold accent, red for SOS, platinum metal. */
  private float dp(float v) { return TypedValue.applyDimension(TypedValue.COMPLEX_UNIT_DIP, v, getResources().getDisplayMetrics()); }
  private float sp(float v) { return TypedValue.applyDimension(TypedValue.COMPLEX_UNIT_SP, v, getResources().getDisplayMetrics()); }

  private TextView text(String s, float sp, int color, Typeface tf) {
    TextView t = new TextView(this);
    t.setText(s); t.setTextSize(TypedValue.COMPLEX_UNIT_SP, sp); t.setTextColor(color); t.setTypeface(tf);
    t.setGravity(Gravity.CENTER); t.setIncludeFontPadding(false);
    return t;
  }

  private static int alpha(int col, float a) { return ((int) (Math.max(0f, Math.min(1f, a)) * 255) << 24) | (col & 0x00FFFFFF); }

  /** {@code p} 0 = start, 1 = time is up: the red glow rises from the bottom edge (heat 0 to 0.6). */
  private void paint(float p) {
    try { if (backdrop != null) backdrop.setHeat(0.6f * Math.max(0f, Math.min(1f, p))); } catch (Throwable e) {}
  }

  /** One flash with each second, in SOS red, rising from the bottom edge like the heat (under the dial
   *  and the plate), so the top of the screen stays navy. */
  private void pulse() { flashAt = SystemClock.elapsedRealtime(); }

  /** v459: about 30 frames a second from the countdown's own clock, NOT a ValueAnimator: with Android's
   *  "Remove animations" (or animator scale 0) an animator jumps straight to its end. Heat rises over the
   *  window; the flash goes 0.42 -> 0 over 700 ms from each second's start. */
  private final Runnable frame = new Runnable() {
    @Override public void run() {
      if (cd == null || cd.state() != SosCountdown.RUNNING) return;
      long now = SystemClock.elapsedRealtime();
      paint(Math.min(1f, (now - t0) / (cd.SECONDS * 1000f)));
      long f = flashAt < 0 ? 9999 : now - flashAt;
      flash.setAlpha(f >= 700 ? 0f : 0.42f * (1f - f / 700f));
      h.postDelayed(this, 33);
    }
  };

  private void buildUi() {
    String l = LockSos.lang(this);
    // 205: draw behind the status and navigation bars, and pad the content by their insets, so the
    // plate's sub-line is never under the navigation bar (Android 15+ forces edge-to-edge).
    try {
      androidx.core.view.WindowCompat.setDecorFitsSystemWindows(getWindow(), false);
      getWindow().setStatusBarColor(0); getWindow().setNavigationBarColor(0);
      if (Build.VERSION.SDK_INT >= 29) { getWindow().setNavigationBarContrastEnforced(false); getWindow().setStatusBarContrastEnforced(false); }
      if (Build.VERSION.SDK_INT >= 28) getWindow().getAttributes().layoutInDisplayCutoutMode = WindowManager.LayoutParams.LAYOUT_IN_DISPLAY_CUTOUT_MODE_SHORT_EDGES;
      androidx.core.view.WindowInsetsControllerCompat ic = androidx.core.view.WindowCompat.getInsetsController(getWindow(), getWindow().getDecorView());
      ic.setAppearanceLightStatusBars(false); ic.setAppearanceLightNavigationBars(false);
    } catch (Throwable e) {}

    FrameLayout root = new FrameLayout(this);
    root.setLayoutDirection("en".equals(l) ? View.LAYOUT_DIRECTION_LTR : View.LAYOUT_DIRECTION_RTL);
    root.setBackgroundColor(N0);
    backdrop = new Backdrop(this);
    root.addView(backdrop, new FrameLayout.LayoutParams(-1, -1));
    flash = new View(this);
    flash.setBackground(new android.graphics.drawable.GradientDrawable(android.graphics.drawable.GradientDrawable.Orientation.BOTTOM_TOP,
        new int[]{R4, alpha(R1, 0.5f), 0x008A0E1A}));
    flash.setAlpha(0f);
    root.addView(flash, new FrameLayout.LayoutParams(-1, -1));

    LinearLayout page = new LinearLayout(this);
    page.setOrientation(LinearLayout.VERTICAL);
    root.addView(page, new FrameLayout.LayoutParams(-1, -1));
    root.setClipChildren(false); page.setClipChildren(false); page.setClipToPadding(false);
    androidx.core.view.ViewCompat.setOnApplyWindowInsetsListener(page, (v, wi) -> {
      androidx.core.graphics.Insets in = wi.getInsets(androidx.core.view.WindowInsetsCompat.Type.systemBars() | androidx.core.view.WindowInsetsCompat.Type.displayCutout());
      v.setPadding(in.left, in.top, in.right, in.bottom);
      return androidx.core.view.WindowInsetsCompat.CONSUMED;
    });

    /* Top: badge, title, dial, "nothing sent yet". The dial is 250 dp, smaller only on short screens. */
    final LinearLayout col = new LinearLayout(this);
    col.setOrientation(LinearLayout.VERTICAL);
    col.setGravity(Gravity.CENTER_HORIZONTAL);
    page.addView(col, new LinearLayout.LayoutParams(-1, 0, 58f));
    col.setClipChildren(false); col.setClipToPadding(false);

    FrameLayout top = new FrameLayout(this);
    top.setPadding(0, (int) dp(22), 0, 0);
    col.addView(top, new LinearLayout.LayoutParams(-1, -2));
    ImageView logo = new ImageView(this);
    logo.setImageResource(R.drawable.shomer_logo_big);   // the real badge, never redrawn
    logo.setScaleType(ImageView.ScaleType.FIT_CENTER);   // whole logo, never cropped
    logo.setAdjustViewBounds(true);
    logo.setContentDescription("SH✡MER");
    logo.setElevation(dp(4));
    top.addView(logo, new FrameLayout.LayoutParams((int) dp(64), (int) dp(64), Gravity.CENTER_HORIZONTAL));

    // "Send now": a quiet underlined platinum link in the top corner, far from the thumb. Same action as before.
    LinearLayout send = new LinearLayout(this);
    send.setOrientation(LinearLayout.VERTICAL);
    send.setGravity(Gravity.CENTER);
    send.setPadding((int) dp(8), (int) dp(12), (int) dp(8), (int) dp(12));   // a 48 dp touch target
    sendLabel = text(LockSos.t(this, "שלחו עכשיו", "Send now", "أرسلوا الآن"), 15, P3, semi);
    send.addView(sendLabel, new LinearLayout.LayoutParams(-2, -2));
    View ul = new View(this);
    ul.setBackgroundColor(P1);
    LinearLayout.LayoutParams ulp = new LinearLayout.LayoutParams(-1, Math.max(1, (int) dp(1)));
    ulp.topMargin = (int) dp(4);
    send.addView(ul, ulp);
    send.setClickable(true); send.setFocusable(true);
    send.setContentDescription(sendLabel.getText());
    send.setOnClickListener(v -> { LockSos.log("send now tapped on the countdown screen"); sendNow(); });
    FrameLayout.LayoutParams np = new FrameLayout.LayoutParams(-2, -2, Gravity.END | Gravity.CENTER_VERTICAL);
    np.setMarginEnd((int) dp(12));
    top.addView(send, np);
    sendBtn = send;

    TextView title = text(LockSos.t(this, "שולחים SOS בעוד", "Sending SOS in", "إرسال SOS خلال"), 26, TX0, xbold);
    LinearLayout.LayoutParams tp = new LinearLayout.LayoutParams(-1, -2);
    tp.topMargin = (int) dp(22);
    col.addView(title, tp);

    dial = new Dial(this);
    final int maxDial = (int) dp(250);
    LinearLayout.LayoutParams dlp = new LinearLayout.LayoutParams(maxDial, maxDial);
    dlp.topMargin = (int) dp(22);
    col.addView(dial, dlp);
    dial.set(cd.SECONDS, cd.SECONDS);

    sub = text(LockSos.t(this, "עוד לא נשלח כלום", "Nothing has been sent yet", "لم يُرسل شيء بعد"), 17, TX1, medium);
    LinearLayout.LayoutParams subp = new LinearLayout.LayoutParams(-1, -2);
    subp.topMargin = (int) dp(16);
    col.addView(sub, subp);
    col.addView(new View(this), new LinearLayout.LayoutParams(1, 0, 1f));
    // Short screens: shrink the dial to what is left, never under the title or into the plate.
    col.addOnLayoutChangeListener((v, a, b2, c2, d2, e, f, g, hh) -> {
      int used = col.getPaddingTop() + col.getPaddingBottom();
      for (int i = 0; i < col.getChildCount(); i++) {
        View ch = col.getChildAt(i);
        LinearLayout.LayoutParams lp = (LinearLayout.LayoutParams) ch.getLayoutParams();
        if (ch == dial) { used += lp.topMargin + lp.bottomMargin; continue; }
        if (lp.weight > 0) continue;
        used += ch.getHeight() + lp.topMargin + lp.bottomMargin;
      }
      int s = Math.max((int) dp(120), Math.min(maxDial, Math.min(col.getHeight() - used - (int) dp(8), col.getWidth() - (int) dp(32))));
      if (col.getHeight() > 0 && Math.abs(s - dlp.width) > 1) { dlp.width = s; dlp.height = s; col.post(dial::requestLayout); }
    });

    /* Bottom 42%: the app's own gold CTA button (206, Dave 12 Dec: existing brand UI only, no new assets).
       Same as .ob-cta / .nudge-cta in shomer.html: gold gradient, 12 px corners, dark text, gold glow.
       The WHOLE button is the Cancel target. */
    FrameLayout plateBox = new FrameLayout(this);
    plateBox.setClipChildren(false); plateBox.setClipToPadding(false);
    page.addView(plateBox, new LinearLayout.LayoutParams(-1, 0, 42f));
    LinearLayout face = new LinearLayout(this);
    face.setOrientation(LinearLayout.VERTICAL);
    face.setGravity(Gravity.CENTER);
    int inner = (int) dp(30);
    face.setPadding(inner, inner, inner, inner);
    final float rad = dp(12);
    face.setBackground(new CtaDrawable());
    face.setOutlineProvider(new android.view.ViewOutlineProvider() {
      @Override public void getOutline(View v, android.graphics.Outline o) { o.setRoundRect(0, 0, v.getWidth(), v.getHeight(), rad); }
    });
    face.setElevation(dp(12));
    if (Build.VERSION.SDK_INT >= 28) { face.setOutlineSpotShadowColor(G3); face.setOutlineAmbientShadowColor(G3); }
    FrameLayout.LayoutParams fp = new FrameLayout.LayoutParams(-1, -1);
    int m = (int) dp(14);
    fp.setMargins(m, 0, m, m);
    plateBox.addView(face, fp);

    TextView label = text(LockSos.t(this, "ביטול, אני בסדר", "Cancel, I'm OK", "إلغاء، أنا بخير"), 46, CTA_TX, xbold);
    label.setMaxLines(1);
    label.setLetterSpacing(-0.011f);
    try { androidx.core.widget.TextViewCompat.setAutoSizeTextTypeUniformWithConfiguration(label, 24, 46, 1, TypedValue.COMPLEX_UNIT_SP); } catch (Throwable e) {}
    LinearLayout.LayoutParams lbp = new LinearLayout.LayoutParams(-1, (int) (sp(46) * 1.25f));
    face.addView(label, lbp);
    TextView hint = text(LockSos.t(this, "נגיעה אחת לעצירה", "Tap to stop", "انقروا للإيقاف"), 17, alpha(CTA_TX, 0.72f), semi);
    LinearLayout.LayoutParams hp = new LinearLayout.LayoutParams(-1, -2);
    hp.topMargin = (int) dp(10);
    face.addView(hint, hp);

    face.setClickable(true); face.setFocusable(true);
    face.setContentDescription(label.getText());
    face.setOnClickListener(v -> userCancel());
    /* 256: Cancel counts from the moment the finger lands. A click only comes after the finger lifts, so a
       press in the last second (or a slow one) could lose to the end of the countdown and still send.
       The click stays for screen readers and switches. */
    face.setOnTouchListener((v, e) -> {
      if (e.getActionMasked() != android.view.MotionEvent.ACTION_DOWN) return false;
      long now = SystemClock.elapsedRealtime();
      if (now - shownAt < 1500 && cd.left(now) > 2) return false;   // the hand may still be shaking: here only a real tap (the click) cancels
      userCancel();
      return true;
    });
    plate = face;

    paint(0f);
    setContentView(root);
  }

  /** The ground: a navy radial (#13244A centre, --n1, --n0) and the SOS-red glow that rises from the bottom
   *  edge as the time runs out (heat 0 to 0.6: --r4 then --r1). */
  private final class Backdrop extends View {
    private final Paint navy = new Paint(), heatP = new Paint();
    private final android.graphics.Matrix mx = new android.graphics.Matrix();
    private android.graphics.RadialGradient navyG;
    private float heat = -1f;
    Backdrop(Context c) { super(c); }
    void setHeat(float v) { if (Math.abs(v - heat) < 0.002f) return; heat = v; invalidate(); }
    @Override protected void onSizeChanged(int w, int hh, int ow, int oh) {
      navyG = new android.graphics.RadialGradient(0, 0, 1f, new int[]{0xFF13244A, N1, N0}, new float[]{0f, 0.55f, 1f}, android.graphics.Shader.TileMode.CLAMP);
      mx.reset(); mx.setScale(0.9f * w, 0.55f * hh); mx.postTranslate(0.5f * w, 0.30f * hh);
      navyG.setLocalMatrix(mx); navy.setShader(navyG);
    }
    @Override protected void onDraw(Canvas c) {
      float w = getWidth(), hh = getHeight();
      c.drawRect(0, 0, w, hh, navy);
      if (heat <= 0f) return;
      android.graphics.RadialGradient g = new android.graphics.RadialGradient(0, 0, 1f,
          new int[]{alpha(R4, heat), alpha(R1, heat * 0.8f), 0x008A0E1A}, new float[]{0f, 0.35f, 0.7f}, android.graphics.Shader.TileMode.CLAMP);
      android.graphics.Matrix hm = new android.graphics.Matrix();
      hm.setScale(1.2f * w, 0.6f * hh); hm.postTranslate(0.5f * w, 1.18f * hh);
      g.setLocalMatrix(hm); heatP.setShader(g);
      c.drawRect(0, 0, w, hh, heatP);
    }
  }

  /** The dial: a navy track with 8 engraved platinum ticks (a watch bezel), the red arc that drains each
   *  second with a soft red glow, an inner navy disc with a hairline, the numeral in Frank Ruhl Libre 900. */
  private final class Dial extends View {
    private final Paint track = new Paint(Paint.ANTI_ALIAS_FLAG), tick = new Paint(Paint.ANTI_ALIAS_FLAG), bar = new Paint(Paint.ANTI_ALIAS_FLAG),
        disc = new Paint(Paint.ANTI_ALIAS_FLAG), hair = new Paint(Paint.ANTI_ALIAS_FLAG), num = new Paint(Paint.ANTI_ALIAS_FLAG), numBack = new Paint(Paint.ANTI_ALIAS_FLAG);
    private int left = 10, total = 10;
    Dial(Context c) {
      super(c);
      track.setStyle(Paint.Style.STROKE); track.setColor(N4);
      tick.setStyle(Paint.Style.STROKE); tick.setColor(P2);
      bar.setStyle(Paint.Style.STROKE); bar.setColor(R4); bar.setStrokeCap(Paint.Cap.ROUND);
      disc.setColor(N1);
      hair.setStyle(Paint.Style.STROKE); hair.setColor(N6);
      num.setColor(TX0); num.setTextAlign(Paint.Align.CENTER); num.setTypeface(frank);
      numBack.setColor(0xFF000000); numBack.setTextAlign(Paint.Align.CENTER); numBack.setTypeface(frank);
      setLayerType(View.LAYER_TYPE_SOFTWARE, null);   // the glow on the arc and the numeral
    }
    void set(int l, int t) { left = l; total = Math.max(1, t); invalidate(); }
    @Override protected void onDraw(Canvas c) {
      float w = getWidth(), hgt = getHeight(), cx = w / 2, cy = hgt / 2, k = Math.min(w, hgt) / 250f;   // the mock's 250-unit dial
      track.setStrokeWidth(10 * k); bar.setStrokeWidth(10 * k); tick.setStrokeWidth(Math.max(1f, 2 * k));
      bar.setShadowLayer(8 * k, 0, 0, 0xB3E8182C);
      hair.setStrokeWidth(Math.max(1f, 1.5f * k));
      float r = 112 * k;
      RectF o = new RectF(cx - r, cy - r, cx + r, cy + r);
      c.drawCircle(cx, cy, r, track);
      for (int i = 0; i < 8; i++) {
        double a = Math.PI / 4 * i;
        float sx = (float) Math.sin(a), sy = (float) -Math.cos(a);
        c.drawLine(cx + sx * 107 * k, cy + sy * 107 * k, cx + sx * 119 * k, cy + sy * 119 * k, tick);
      }
      if (left > 0) c.drawArc(o, -90, 360f * left / total, false, bar);
      c.drawCircle(cx, cy, 92 * k, disc);
      c.drawCircle(cx, cy, 92 * k, hair);
      float ts = sp(118) * k / dp(1);   // 118 sp at the full 250 dp dial
      num.setTextSize(ts); numBack.setTextSize(ts);
      num.setShadowLayer(30 * k, 0, 0, 0x59E8182C);
      Paint.FontMetrics fm = num.getFontMetrics();
      float by = cy - (fm.ascent + fm.descent) / 2;
      String s = String.valueOf(left);
      c.drawText(s, cx, by + 2 * k, numBack);
      c.drawText(s, cx, by, num);
    }
  }

  /** The app's gold CTA (BRAND.md): linear-gradient(135deg, --g2 #C09020, #E0A828 60%, --g4 #F5C840), 12 dp corners. */
  private final class CtaDrawable extends android.graphics.drawable.Drawable {
    private final Paint fill = new Paint(Paint.ANTI_ALIAS_FLAG);
    @Override public void draw(Canvas c) {
      android.graphics.Rect b = getBounds();
      float w = b.width(), hh = b.height(), R = dp(12);
      if (w <= 0 || hh <= 0) return;
      // CSS 135deg: from the top-left corner direction to the bottom-right, through the centre
      double a = Math.toRadians(135);
      float dx = (float) Math.sin(a), dy = (float) -Math.cos(a), len = (float) (Math.abs(w * Math.sin(a)) + Math.abs(hh * Math.cos(a))) / 2f;
      float cx = b.left + w / 2, cy = b.top + hh / 2;
      fill.setShader(new android.graphics.LinearGradient(cx - dx * len, cy - dy * len, cx + dx * len, cy + dy * len,
          new int[]{0xFFC09020, 0xFFE0A828, 0xFFF5C840}, new float[]{0f, 0.6f, 1f}, android.graphics.Shader.TileMode.CLAMP));
      c.drawRoundRect(new RectF(b.left, b.top, b.right, b.bottom), R, R, fill);
    }
    @Override public void setAlpha(int a) {}
    @Override public void setColorFilter(android.graphics.ColorFilter cf) {}
    @Override public int getOpacity() { return android.graphics.PixelFormat.TRANSLUCENT; }
  }
}
