package exp.probe;
import android.app.*; import android.content.*; import android.media.*; import android.media.session.*; import android.os.*;
/** Modes: none = only listen for VOLUME_CHANGED; silent = + a silent AudioTrack (USAGE_MEDIA, no focus);
 *  session = silent + a LOCAL MediaSession set to PLAYING; remote = the build-193 design (remote VolumeProvider, no audio). */
public class Svc extends Service {
  AudioTrack track; MediaSession sess; Thread writer; volatile boolean run;
  BroadcastReceiver rx = new BroadcastReceiver() { @Override public void onReceive(Context c, Intent i) {
    android.util.Log.i("EXP", "VOLUME_CHANGED stream=" + i.getIntExtra("android.media.EXTRA_VOLUME_STREAM_TYPE", -1)
      + " " + i.getIntExtra("android.media.EXTRA_PREV_VOLUME_STREAM_VALUE", -1) + "->" + i.getIntExtra("android.media.EXTRA_VOLUME_STREAM_VALUE", -1)
      + " interactive=" + interactive(c)); } };
  static boolean interactive(Context c) { return ((PowerManager) c.getSystemService(POWER_SERVICE)).isInteractive(); }
  @Override public IBinder onBind(Intent i) { return null; }
  @Override public int onStartCommand(Intent i, int f, int id) {
    NotificationManager nm = getSystemService(NotificationManager.class);
    nm.createNotificationChannel(new NotificationChannel("p", "probe", NotificationManager.IMPORTANCE_LOW));
    Notification n = new Notification.Builder(this, "p").setSmallIcon(android.R.drawable.ic_lock_idle_alarm).setContentTitle("probe").build();
    if (Build.VERSION.SDK_INT >= 29) startForeground(1, n, android.content.pm.ServiceInfo.FOREGROUND_SERVICE_TYPE_MEDIA_PLAYBACK); else startForeground(1, n);
    teardown();
    String mode = i == null ? "none" : i.getStringExtra("mode");
    registerReceiver(rx, new IntentFilter("android.media.VOLUME_CHANGED_ACTION"), Build.VERSION.SDK_INT >= 33 ? Context.RECEIVER_EXPORTED : 0);
    if ("silent".equals(mode) || "session".equals(mode)) startSilent();
    if ("session".equals(mode)) {
      sess = new MediaSession(this, "probe-local");
      sess.setPlaybackToLocal(new AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_MEDIA).build());
      sess.setCallback(new MediaSession.Callback() { @Override public boolean onMediaButtonEvent(Intent e) { android.util.Log.i("EXP", "session media button " + e); return true; } });
      sess.setPlaybackState(new PlaybackState.Builder().setState(PlaybackState.STATE_PLAYING, 0, 1f).build());
      sess.setActive(true);
    }
    if ("remote".equals(mode)) {
      sess = new MediaSession(this, "probe-remote");
      sess.setPlaybackToRemote(new VolumeProvider(VolumeProvider.VOLUME_CONTROL_RELATIVE, 100, 50) {
        @Override public void onAdjustVolume(int d) { android.util.Log.i("EXP", "REMOTE onAdjustVolume " + d + " interactive=" + interactive(Svc.this)); } });
      sess.setPlaybackState(new PlaybackState.Builder().setState(PlaybackState.STATE_PLAYING, 0, 1f).build());
      sess.setActive(true);
    }
    android.util.Log.i("EXP", "mode " + mode + " started");
    return START_NOT_STICKY;
  }
  void startSilent() {
    int rate = 8000, buf = Math.max(AudioTrack.getMinBufferSize(rate, AudioFormat.CHANNEL_OUT_MONO, AudioFormat.ENCODING_PCM_16BIT), 4096);
    track = new AudioTrack.Builder()
      .setAudioAttributes(new AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_MEDIA).setContentType(AudioAttributes.CONTENT_TYPE_MUSIC).build())
      .setAudioFormat(new AudioFormat.Builder().setSampleRate(rate).setEncoding(AudioFormat.ENCODING_PCM_16BIT).setChannelMask(AudioFormat.CHANNEL_OUT_MONO).build())
      .setBufferSizeInBytes(buf).setTransferMode(AudioTrack.MODE_STREAM).build();
    track.play(); run = true;
    final byte[] z = new byte[buf];
    writer = new Thread(() -> { while (run) track.write(z, 0, z.length); }); writer.start();
  }
  void teardown() {
    try { unregisterReceiver(rx); } catch (Throwable e) {}
    run = false; try { if (track != null) { track.stop(); track.release(); } } catch (Throwable e) {} track = null;
    try { if (sess != null) { sess.setActive(false); sess.release(); } } catch (Throwable e) {} sess = null;
  }
  @Override public void onDestroy() { teardown(); android.util.Log.i("EXP", "stopped"); }
}
