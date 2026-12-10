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
 *  - a short RISING beep (2, 3, then 4 quicker, higher beeps in the last 3 seconds) on the ALARM usage (plays in silent / vibrate / mute ringer modes). Do Not
 *    Disturb is not overridden: if the user's DND blocks alarms, that choice stands;
 *  - a strong vibration with ALARM usage (VibrationAttributes on API 33+, AudioAttributes below), so it
 *    vibrates in mute too;
 *  - one torch blink if the phone has a flash (CameraManager.setTorchMode, no camera permission).
 * The alarm stream is raised to at least 80% for the countdown if it was lower, and put back after.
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

  CountdownAlarm(Context c) { this.c = c.getApplicationContext(); }

  AudioAttributes attrs() { return alarm; }

  void start() {
    try {
      AudioManager am = (AudioManager) c.getSystemService(Context.AUDIO_SERVICE);
      int max = am.getStreamMaxVolume(AudioManager.STREAM_ALARM), cur = am.getStreamVolume(AudioManager.STREAM_ALARM);
      if (cur < max * 0.8) {
        savedVol = cur;
        try { ShakeService.markSelfVolume(); } catch (Throwable e) {}   // our own write never counts as a press
        am.setStreamVolume(AudioManager.STREAM_ALARM, (int) Math.ceil(max * 0.8), 0);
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

  /** One second of the countdown: {@code step} counts up from 0, so the beep rises. In the last 3 seconds
   *  it rises faster and comes quicker: 2, 3, then 4 beeps in the second ({@code left} = seconds left). */
  void tick(int step, int left) {
    double f = 660 + 90 * Math.min(step, 14);
    if (left <= 3 && left > 0) {
      int beeps = 5 - left;                       // 3 -> 2, 2 -> 3, 1 -> 4
      long gap = 1000L / beeps;
      for (int i = 0; i < beeps; i++) {
        final double fi = f + 140 * (3 - left) + 60 * i;
        h.postDelayed(() -> beep(fi, 120), i * gap);
      }
    } else beep(f, 220);
    buzz();
    blink();
  }

  private void beep(double f0, int ms) {
    try {
      final int rate = 44100, n = rate * ms / 1000;
      short[] pcm = new short[n];
      for (int i = 0; i < n; i++) {
        double t = (double) i / rate, f = f0 * (1 + 0.25 * i / n);   // rising within the beep too
        double env = Math.min(1, Math.min(i, n - i) / (rate * 0.012));
        pcm[i] = (short) (Math.sin(2 * Math.PI * f * t) * 0.85 * 32767 * env);
      }
      final AudioTrack tr = new AudioTrack.Builder()
          .setAudioAttributes(alarm)
          .setAudioFormat(new AudioFormat.Builder().setEncoding(AudioFormat.ENCODING_PCM_16BIT).setSampleRate(rate)
              .setChannelMask(AudioFormat.CHANNEL_OUT_MONO).build())
          .setTransferMode(AudioTrack.MODE_STATIC).setBufferSizeInBytes(n * 2).build();
      tr.write(pcm, 0, n);
      tr.play();
      h.postDelayed(() -> { try { tr.stop(); } catch (Throwable e) {} try { tr.release(); } catch (Throwable e) {} }, 450);
    } catch (Throwable e) { LockSos.log("beep: " + e.getClass().getSimpleName()); }
  }

  private void buzz() {
    try {
      Vibrator v;
      if (Build.VERSION.SDK_INT >= 31) v = ((android.os.VibratorManager) c.getSystemService(Context.VIBRATOR_MANAGER_SERVICE)).getDefaultVibrator();
      else v = (Vibrator) c.getSystemService(Context.VIBRATOR_SERVICE);
      if (v == null) return;
      VibrationEffect e = VibrationEffect.createWaveform(new long[]{0, 320, 90, 320}, new int[]{0, 255, 0, 255}, -1);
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
  void stop(boolean restoreVolume) {
    h.removeCallbacksAndMessages(null);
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
