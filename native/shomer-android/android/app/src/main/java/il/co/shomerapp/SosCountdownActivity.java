package il.co.shomerapp;

import android.app.Activity;
import android.content.Context;
import android.content.Intent;
import android.graphics.Color;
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
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.TextView;

/**
 * v454: the countdown (the user's cancel window, default 10 s) opened by the lock-screen "SOS" button (LockSos). Shown over the
 * lock screen without unlocking (showWhenLocked / turnScreenOn, also set in the manifest so the
 * notification tap does not ask for the PIN). One huge Cancel: nothing is sent. At 0 the normal SOS
 * path runs (LockSos.fire, the same as 5 volume presses). A buzz and the spoken number every second.
 * Back also cancels. Leaving the screen any other way (power key, home) lets the countdown finish.
 * (c) 2026 3Shamrocks Studio (Dave Markovich). All rights reserved.
 */
public class SosCountdownActivity extends Activity {
  private static final int NAVY = 0xFF0A1628, GOLD = 0xFFE0A828, MIST = 0xFFC8D4E8;

  private SosCountdown cd;
  static volatile SosCountdownActivity sLive;   // v455: escalation reaches the open countdown
  private final Handler h = new Handler(Looper.getMainLooper());
  private TextView num, sub;
  private Button cancel;
  private int lastSaid = -1;
  private PowerManager.WakeLock wl;
  private android.speech.tts.TextToSpeech tts;
  private boolean ttsReady;
  private String ttsPending;
  private Object backCb;

  @Override
  protected void onCreate(Bundle b) {
    super.onCreate(b);
    try {
      if (Build.VERSION.SDK_INT >= 27) { setShowWhenLocked(true); setTurnScreenOn(true); }
      else getWindow().addFlags(WindowManager.LayoutParams.FLAG_SHOW_WHEN_LOCKED | WindowManager.LayoutParams.FLAG_TURN_SCREEN_ON);
      getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
    } catch (Throwable e) {}
    LockSos.clearReveal(this);
    cd = new SosCountdown(LockSos.seconds(this));
    sLive = this;
    buildUi();
    // The CPU must not sleep under the countdown if the screen is switched off mid-way.
    try {
      PowerManager pm = (PowerManager) getSystemService(Context.POWER_SERVICE);
      wl = pm.newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "shomer:lockcd");
      wl.setReferenceCounted(false);
      wl.acquire(cd.SECONDS * 1000L + 4000);
    } catch (Throwable e) {}
    try {
      tts = new android.speech.tts.TextToSpeech(getApplicationContext(), st -> {
        ttsReady = st == android.speech.tts.TextToSpeech.SUCCESS;
        if (ttsReady) { setLang(); if (ttsPending != null) { say(ttsPending); ttsPending = null; } }
      });
    } catch (Throwable e) {}
    if (Build.VERSION.SDK_INT >= 33) {
      try {
        android.window.OnBackInvokedCallback cb = this::userCancel;
        getOnBackInvokedDispatcher().registerOnBackInvokedCallback(android.window.OnBackInvokedDispatcher.PRIORITY_DEFAULT, cb);
        backCb = cb;
      } catch (Throwable e) {}
    }
    t0 = SystemClock.elapsedRealtime();
    cd.start(t0);
    LockSos.log("countdown start");
    tick.run();
  }

  /* A second tap on the lock-screen button while this is open changes nothing. */
  @Override protected void onNewIntent(Intent i) { super.onNewIntent(i); LockSos.log("tap ignored: countdown already open"); }

  private final Runnable tick = new Runnable() {
    @Override public void run() {
      long now = SystemClock.elapsedRealtime();
      if (cd.tick(now)) { fire(); return; }
      if (cd.state() != SosCountdown.RUNNING) return;
      int left = cd.left(now);
      if (left != lastSaid && left > 0) {
        lastSaid = left;
        num.setText(String.valueOf(left));
        LockSos.buzz(SosCountdownActivity.this, 220);
        say(left == cd.SECONDS
            ? LockSos.t(SosCountdownActivity.this, "SOS בעוד " + left + " שניות", "SOS in " + left + " seconds", "SOS خلال " + left + " ثوانٍ")
            : String.valueOf(left));
      }
      // wake on the next whole second
      long ms = (cd.SECONDS * 1000L - (now - t0)) % 1000L;
      h.postDelayed(this, ms <= 0 ? 1000 : Math.min(ms, 1000));
    }
  };

  private long t0;

  private void fire() { fireUi(); }

  private void fireUi() {
    h.removeCallbacks(tick);
    num.setText("0");
    sub.setText(LockSos.t(this, "ה-SOS יוצא עכשיו", "Starting your SOS now", "يبدأ نداء الاستغاثة الآن"));
    cancel.setVisibility(View.GONE);
    try { if (tts != null) tts.stop(); } catch (Throwable e) {}
    LockSos.log("countdown done at " + (SystemClock.elapsedRealtime() - t0) + " ms");
    try { LockSos.fire(this); } catch (Throwable e) { LockSos.log("fire failed " + e.getClass().getSimpleName()); }
    h.postDelayed(this::finish, 1500);   // the SOS screen comes up over this one
  }

  /** v455: escalation. Returns true if a running countdown was ended here. */
  boolean sendNow() {
    if (!cd.fireNow()) return false;
    LockSos.log("countdown escalated at " + (SystemClock.elapsedRealtime() - t0) + " ms: still pressing, broadcast now");
    runOnUiThread(() -> { h.removeCallbacks(tick); fireUi(); });
    return true;
  }

  private void userCancel() {
    if (cd.cancel()) { LockSos.log("countdown cancelled at " + (SystemClock.elapsedRealtime() - t0) + " ms, nothing sent"); try { VolumeSos.unlock(); } catch (Throwable e) {} }
    h.removeCallbacks(tick);
    try { if (tts != null) tts.stop(); } catch (Throwable e) {}
    finish();
  }

  @SuppressWarnings("deprecation")
  @Override public void onBackPressed() { userCancel(); }

  @Override
  protected void onDestroy() {
    h.removeCallbacksAndMessages(null);
    if (sLive == this) sLive = null;
    try { if (Build.VERSION.SDK_INT >= 33 && backCb != null) getOnBackInvokedDispatcher().unregisterOnBackInvokedCallback((android.window.OnBackInvokedCallback) backCb); } catch (Throwable e) {}
    try { if (tts != null) { tts.stop(); tts.shutdown(); } } catch (Throwable e) {}
    try { if (wl != null && wl.isHeld()) wl.release(); } catch (Throwable e) {}
    super.onDestroy();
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

  private float dp(float v) { return TypedValue.applyDimension(TypedValue.COMPLEX_UNIT_DIP, v, getResources().getDisplayMetrics()); }

  private void buildUi() {
    String l = LockSos.lang(this);
    LinearLayout root = new LinearLayout(this);
    root.setOrientation(LinearLayout.VERTICAL);
    root.setBackgroundColor(NAVY);
    root.setGravity(Gravity.CENTER_HORIZONTAL);
    int pad = (int) dp(24);
    root.setPadding(pad, (int) dp(48), pad, pad);
    root.setLayoutDirection("en".equals(l) ? View.LAYOUT_DIRECTION_LTR : View.LAYOUT_DIRECTION_RTL);

    TextView title = new TextView(this);
    title.setText(LockSos.t(this, "שולח SOS בעוד", "Sending SOS in", "إرسال SOS خلال"));
    title.setTextColor(MIST);
    title.setTextSize(TypedValue.COMPLEX_UNIT_SP, 24);
    title.setTypeface(Typeface.DEFAULT_BOLD);
    title.setGravity(Gravity.CENTER);
    root.addView(title, new LinearLayout.LayoutParams(-1, -2));

    num = new TextView(this);
    num.setText(String.valueOf(cd.SECONDS));
    num.setTextColor(GOLD);
    num.setTextSize(TypedValue.COMPLEX_UNIT_SP, 140);
    num.setTypeface(Typeface.DEFAULT_BOLD);
    num.setGravity(Gravity.CENTER);
    num.setContentDescription(LockSos.t(this, "שניות שנותרו", "seconds left", "الثواني المتبقية"));
    root.addView(num, new LinearLayout.LayoutParams(-1, 0, 1f));

    sub = new TextView(this);
    sub.setText(LockSos.t(this, "שום דבר עוד לא נשלח.", "Nothing has been sent yet.", "لم يُرسل شيء بعد."));
    sub.setTextColor(MIST);
    sub.setTextSize(TypedValue.COMPLEX_UNIT_SP, 18);
    sub.setGravity(Gravity.CENTER);
    LinearLayout.LayoutParams sp = new LinearLayout.LayoutParams(-1, -2);
    sp.bottomMargin = (int) dp(20);
    root.addView(sub, sp);

    cancel = new Button(this);
    cancel.setAllCaps(false);
    cancel.setText(LockSos.t(this, "ביטול, אני בסדר", "Cancel, I'm OK", "إلغاء، أنا بخير"));
    cancel.setTextColor(NAVY);
    cancel.setTextSize(TypedValue.COMPLEX_UNIT_SP, 34);
    cancel.setTypeface(Typeface.DEFAULT_BOLD);
    GradientDrawable bg = new GradientDrawable();
    bg.setColor(Color.WHITE);
    bg.setCornerRadius(dp(28));
    cancel.setBackground(bg);
    cancel.setOnClickListener(v -> userCancel());
    root.addView(cancel, new LinearLayout.LayoutParams(-1, 0, 1.1f));

    setContentView(root);
  }
}
