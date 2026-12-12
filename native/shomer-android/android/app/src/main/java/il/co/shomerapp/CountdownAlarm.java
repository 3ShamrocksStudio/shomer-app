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

  /** One second of the countdown: a soft two-note chime (Dave, 10 Dec: the old rising beep was too
   *  startling; this is an "attention" cue, not an alarm). In the last 3 seconds the two notes come a
   *  little closer together and a little higher ({@code left} = seconds left). */
  void tick(int step, int left) {
    int k = (left <= 3 && left > 0) ? 4 - left : 0;          // 0, then 1, 2, 3 in the last three seconds
    double lift = Math.pow(1.04, k);                          // +4% per step: slightly higher, never shrill
    /* Dave, 10 Dec: louder little by little, from ~30% of the alarm stream at the start to ~85% in the
       last second (smooth curve), the tone stays the same soft chime. */
    int total = Math.max(2, step + left);
    float p = Math.min(1f, (float) step / (total - 1));
    float gain = 0.30f + 0.55f * (p * p * (3 - 2 * p));       // smoothstep 0.30 -> 0.85
    LockSos.log(String.format(java.util.Locale.US, "chime %d s left, gain %.2f", left, gain));
    chime(622 * lift, 784 * lift, 190 - 20 * k, gain);        // D#5 then G5 (~600..800 Hz), notes 190..130 ms apart
    buzz();
    blink();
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

  void stop(boolean restoreVolume) {
    h.removeCallbacksAndMessages(null);
    /* 204 (Dave, 12 Dec): the chime stops the moment the user cancels: the note playing now is cut,
       not left to ring out, and the buzz stops with it. */
    AudioTrack t;
    synchronized (this) { stopped = true; t = cur; cur = null; }
    endTrack(t);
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
