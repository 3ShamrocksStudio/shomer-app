package il.co.shomerapp;

import android.content.Context;
import android.hardware.camera2.CameraCharacteristics;
import android.hardware.camera2.CameraManager;
import android.media.AudioAttributes;
import android.media.AudioFormat;
import android.media.AudioManager;
import android.media.AudioTrack;
import android.os.Build;
import android.os.Handler;
import android.os.Looper;
import android.os.VibrationEffect;
import android.os.Vibrator;

/**
 * v459 (Dave, 10 Dec: his Samsung was on Mute; the countdown gave no sound, no buzz, nothing on screen).
 * What the SOS countdown does each second so it cannot be missed, whatever the ringer mode:
 *  - v460 (Dave, 10 Dec: the beep was too startling): a soft two-note chime, warm sine, getting louder (~30% to ~85%),
 *    a little closer and higher in the last 3 seconds, rising smoothly from ~30% to ~85% loudness, on the ALARM usage (plays in silent / vibrate / mute ringer modes). Do Not
 *    Disturb is not overridden: if the user's DND blocks alarms, that choice stands;
 *  - two short, gentle vibration pulses with ALARM usage (VibrationAttributes on API 33+, AudioAttributes below), so it
 *    vibrates in mute too;
 *  - one torch blink if the phone has a flash (CameraManager.setTorchMode, no camera permission).
 *  - calm version (Dave, 22 Dec: "increasingly louder and faster sound is stressful ... should be less urgent and
 *    perhaps stating words"): the chime no longer rises or speeds up. One soft falling pair, the same every time,
 *    every second second, and a spoken line that says what the sound is, how long is left and how to stop it. The
 *    line never says the SOS has gone out. The buzz, the torch blink and the screen still mark every second, for
 *    people who can't hear it. No voice on the phone for the app's language: the chime alone, as before.
 * The alarm stream is raised to at least 50% for the countdown if it was lower, and put back after.
 * Logcat tag "ShomerLock" (no personal data). (c) 2026 3Shamrocks Studio (Dave Markovich). All rights reserved.
 */
final class CountdownAlarm {
  private final Context c;
  private final Handler h = new Handler(Looper.getMainLooper());
  private final AudioAttributes alarm = new AudioAttributes.Builder()
      .setUsage(AudioAttributes.USAGE_ALARM).setContentType(AudioAttributes.CONTENT_TYPE_SONIFICATION).build();
  private int savedVol = -1;
  private String torchId;
  private boolean torchOn;
  private AudioTrack cur;   // 204: the chime playing now, so a cancel silences it at once
  private boolean stopped;
  static final float CALM_GAIN = 0.45f;      // the same loudness from the first second to the last
  static final int SAY_MIN_LEFT = 4;         // too late for a whole sentence: the chime alone
  private android.speech.tts.TextToSpeech tts;
  private volatile boolean speaking;
  private volatile int leftNow = -1;
  private static volatile long lastLineAt = -100000;   // the notification handing over to the screen: said once, not twice

  CountdownAlarm(Context c) { this.c = c.getApplicationContext(); }

  AudioAttributes attrs() { return alarm; }

  void start() {
    try {
      AudioManager am = (AudioManager) c.getSystemService(Context.AUDIO_SERVICE);
      int max = am.getStreamMaxVolume(AudioManager.STREAM_ALARM), cur = am.getStreamVolume(AudioManager.STREAM_ALARM);
      if (cur < max * 0.5) {
        savedVol = cur;
        try { ShakeService.markSelfVolume(); } catch (Throwable e) {}   // our own write never counts as a press
        am.setStreamVolume(AudioManager.STREAM_ALARM, (int) Math.ceil(max * 0.5), 0);
      }
      LockSos.log("countdown alarm: ringer mode " + am.getRingerMode() + ", alarm volume " + am.getStreamVolume(AudioManager.STREAM_ALARM) + "/" + max);
    } catch (Throwable e) { LockSos.log("alarm volume: " + e.getClass().getSimpleName()); }
    try {
      CameraManager cm = (CameraManager) c.getSystemService(Context.CAMERA_SERVICE);
      for (String id : cm.getCameraIdList()) {
        Boolean f = cm.getCameraCharacteristics(id).get(CameraCharacteristics.FLASH_INFO_AVAILABLE);
        if (f != null && f) { torchId = id; break; }
      }
    } catch (Throwable e) { torchId = null; }
  }

  /** One second of the countdown. The chime plays every second second and rests while the line is spoken;
   *  the buzz and the blink come every second. */
  void tick(int step, int left) {
    leftNow = left;
    if (step == 0) voice();
    boolean sound = step % 2 == 0 && !speaking;
    LockSos.log("countdown " + left + " s left" + (sound ? ", chime" : speaking ? ", speaking" : ""));
    if (sound) chime(659, 523, 230, CALM_GAIN);               // E5 then C5: falling, like an announcement
    buzz();
    blink();
  }

  /** The spoken line, with the phone's own voice, on the alarm stream. Words: the ones SHOMER already uses. */
  static String line(Context c, int n) {
    return LockSos.t(c, "אזעקת שומר. שולחים SOS בעוד " + n + " שניות. לחצו ביטול כדי לעצור.",
        "SHOMER alarm. Sending SOS in " + n + " seconds. Tap Cancel to stop.",
        "إنذار شومر. إرسال SOS خلال " + n + (n <= 10 ? " ثوانٍ" : " ثانية") + ". اضغطوا إلغاء للإيقاف.");
  }

  private void voice() {
    if (android.os.SystemClock.elapsedRealtime() - lastLineAt < 15000) return;
    try {
      tts = new android.speech.tts.TextToSpeech(c, st -> h.post(() -> {
        synchronized (CountdownAlarm.this) { if (stopped || tts == null) return; }
        if (st != android.speech.tts.TextToSpeech.SUCCESS) { LockSos.log("voice: no engine"); return; }
        try {
          String l = LockSos.lang(c);
          int ok = tts.setLanguage("he".equals(l) ? new java.util.Locale("iw", "IL") : "ar".equals(l) ? new java.util.Locale("ar") : java.util.Locale.US);
          if (ok < 0 && "he".equals(l)) ok = tts.setLanguage(new java.util.Locale("he", "IL"));
          if (ok < 0) { LockSos.log("voice: none for " + l + ", chime only"); return; }
          int n = leftNow;
          if (n < SAY_MIN_LEFT) return;
          tts.setAudioAttributes(alarm); tts.setSpeechRate(0.95f);
          tts.setOnUtteranceProgressListener(new android.speech.tts.UtteranceProgressListener() {
            @Override public void onStart(String id) { speaking = true; lastLineAt = android.os.SystemClock.elapsedRealtime(); LockSos.log("voice: started, " + leftNow + " s left"); }
            @Override public void onDone(String id) { speaking = false; LockSos.log("voice: done, " + leftNow + " s left"); }
            @Override public void onError(String id) { speaking = false; LockSos.log("voice: error"); }
          });
          tts.speak(line(c, n), android.speech.tts.TextToSpeech.QUEUE_FLUSH, null, "shomer-cd");
        } catch (Throwable e) { speaking = false; LockSos.log("voice: " + e.getClass().getSimpleName()); }
      }));
    } catch (Throwable e) { LockSos.log("voice: " + e.getClass().getSimpleName()); }
  }

  /** Two warm sine notes (a touch of 2nd harmonic, no square or saw), 8 ms attack and a soft exponential
   *  decay, mixed into one short buffer at {@code gain} of full scale. */
  private void chime(double f1, double f2, int gapMs, float gain) {
    try {
      final int rate = 44100, noteN = rate * 340 / 1000, gap = rate * gapMs / 1000, n = gap + noteN;
      float[] mix = new float[n];
      double[][] notes = {{f1, 0}, {f2, gap}};
      for (double[] nt : notes) {
        int off = (int) nt[1];
        for (int i = 0; i < noteN; i++) {
          double t = (double) i / rate;
          double env = Math.min(1.0, t / 0.008) * Math.exp(-t / 0.11);
          mix[off + i] += (float) ((Math.sin(2 * Math.PI * nt[0] * t) + 0.12 * Math.sin(4 * Math.PI * nt[0] * t)) * env);
        }
      }
      short[] pcm = new short[n];
      for (int i = 0; i < n; i++) pcm[i] = (short) (Math.max(-1f, Math.min(1f, mix[i] * gain / 1.12f)) * 32767);
      final AudioTrack tr = new AudioTrack.Builder()
          .setAudioAttributes(alarm)
          .setAudioFormat(new AudioFormat.Builder().setEncoding(AudioFormat.ENCODING_PCM_16BIT).setSampleRate(rate)
              .setChannelMask(AudioFormat.CHANNEL_OUT_MONO).build())
          .setTransferMode(AudioTrack.MODE_STATIC).setBufferSizeInBytes(n * 2).build();
      tr.write(pcm, 0, n);
      synchronized (this) {
        if (stopped) { try { tr.release(); } catch (Throwable e) {} return; }
        endTrack(cur); cur = tr;
      }
      tr.play();
      h.postDelayed(() -> { synchronized (CountdownAlarm.this) { if (cur == tr) cur = null; } endTrack(tr); }, gapMs + 500);
    } catch (Throwable e) { LockSos.log("chime: " + e.getClass().getSimpleName()); }
  }

  private void buzz() {
    try {
      Vibrator v;
      if (Build.VERSION.SDK_INT >= 31) v = ((android.os.VibratorManager) c.getSystemService(Context.VIBRATOR_MANAGER_SERVICE)).getDefaultVibrator();
      else v = (Vibrator) c.getSystemService(Context.VIBRATOR_SERVICE);
      if (v == null) return;
      VibrationEffect e = VibrationEffect.createWaveform(new long[]{0, 60, 110, 60}, new int[]{0, 170, 0, 170}, -1);   // two short, gentle pulses
      if (Build.VERSION.SDK_INT >= 33) v.vibrate(e, android.os.VibrationAttributes.createForUsage(android.os.VibrationAttributes.USAGE_ALARM));
      else v.vibrate(e, alarm);
    } catch (Throwable e) { LockSos.log("buzz: " + e.getClass().getSimpleName()); }
  }

  private void blink() {
    if (torchId == null) return;
    try {
      final CameraManager cm = (CameraManager) c.getSystemService(Context.CAMERA_SERVICE);
      cm.setTorchMode(torchId, true); torchOn = true;
      h.postDelayed(() -> { try { cm.setTorchMode(torchId, false); } catch (Throwable e) {} torchOn = false; }, 160);
    } catch (Throwable e) { torchId = null; }   // torch busy (camera in use): stop trying
  }

  /** {@code restoreVolume} false when the SOS fired: the siren takes over the alarm stream and must
   *  not be turned down by our restore. */
  private static void endTrack(AudioTrack t) {
    if (t == null) return;
    try { t.pause(); t.flush(); } catch (Throwable e) {}
    try { t.stop(); } catch (Throwable e) {}
    try { t.release(); } catch (Throwable e) {}
  }

  void stop(boolean restoreVolume) { stop(restoreVolume, false); }

  /** {@code handOver} true when the countdown screen takes over from the notification: the line is not said twice. */
  void stop(boolean restoreVolume, boolean handOver) {
    h.removeCallbacksAndMessages(null);
    /* 204 (Dave, 12 Dec): the chime stops the moment the user cancels: the note playing now is cut,
       not left to ring out, and the buzz stops with it. */
    AudioTrack t;
    android.speech.tts.TextToSpeech v0;
    synchronized (this) { stopped = true; t = cur; cur = null; v0 = tts; tts = null; }
    endTrack(t);
    speaking = false;
    if (v0 != null) { try { v0.stop(); v0.shutdown(); } catch (Throwable e) {} }   // Cancel cuts the line mid-word too
    if (restoreVolume) lastLineAt = handOver ? lastLineAt : -100000;
    try {
      Vibrator v = Build.VERSION.SDK_INT >= 31
          ? ((android.os.VibratorManager) c.getSystemService(Context.VIBRATOR_MANAGER_SERVICE)).getDefaultVibrator()
          : (Vibrator) c.getSystemService(Context.VIBRATOR_SERVICE);
      if (v != null && restoreVolume) v.cancel();
    } catch (Throwable e) {}
    if (!restoreVolume) savedVol = -1;
    if (torchOn && torchId != null) {
      try { ((CameraManager) c.getSystemService(Context.CAMERA_SERVICE)).setTorchMode(torchId, false); } catch (Throwable e) {}
      torchOn = false;
    }
    if (savedVol >= 0) {
      try {
        try { ShakeService.markSelfVolume(); } catch (Throwable e) {}
        ((AudioManager) c.getSystemService(Context.AUDIO_SERVICE)).setStreamVolume(AudioManager.STREAM_ALARM, savedVol, 0);
      } catch (Throwable e) {}
      savedVol = -1;
    }
  }
}
