package il.co.shomerapp;

import android.accessibilityservice.AccessibilityService;
import android.view.KeyEvent;
import android.view.accessibility.AccessibilityEvent;

/**
 * v455: "Volume SOS anywhere" (Dave, 9 Dec 2026). Opt-in accessibility service whose only job is to
 * see the volume keys when SHOMER is not in front, the screen is locked or off: the case the media
 * session route misses on many phones. Minimum scope (res/xml/shomer_a11y.xml): key-event filtering
 * only, no window content, no event types. Every key is passed on untouched (returns false), so the
 * volume still changes. Only VOLUME_UP / VOLUME_DOWN are looked at; every other key returns at once.
 * Presses go into the same counter as every other route (VolumeSos / VolumeSeq: 5+ within 5 s,
 * fire once, 15 s lockout, bounce under 60 ms and long presses ignored). Five presses open the
 * lock-screen SOS countdown (the user's cancel window), the same path as the lock-screen button.
 * Nothing is stored or sent. Logcat tag "ShomerVol" (no personal data).
 * (c) 2026 3Shamrocks Studio (Dave Markovich). All rights reserved.
 */
public class VolumeA11yService extends AccessibilityService {
  static volatile boolean sOn = false;

  @Override protected void onServiceConnected() {
    super.onServiceConnected();
    sOn = true;
    try { android.util.Log.i("ShomerVol", "a11y service on"); } catch (Throwable e) {}
  }

  @Override protected boolean onKeyEvent(KeyEvent ev) {
    try {
      int k = ev.getKeyCode();
      if (k != KeyEvent.KEYCODE_VOLUME_UP && k != KeyEvent.KEYCODE_VOLUME_DOWN) return false;
      if (ev.getAction() != KeyEvent.ACTION_DOWN) return false;
      boolean act = VolumeSos.active(this);
      try { android.util.Log.i("ShomerVol", "a11y key " + (k == KeyEvent.KEYCODE_VOLUME_UP ? "up" : "down") + (act ? "" : " (volume SOS off)")); } catch (Throwable t) {}
      if (act) VolumeSos.a11yPress(this, ev.getRepeatCount() > 0, k == KeyEvent.KEYCODE_VOLUME_UP);
    } catch (Throwable e) {}
    return false;   // never consume: the volume keys keep working
  }

  @Override public void onAccessibilityEvent(AccessibilityEvent e) {}
  @Override public void onInterrupt() {}

  @Override public boolean onUnbind(android.content.Intent i) {
    sOn = false;
    try { android.util.Log.i("ShomerVol", "a11y service off"); } catch (Throwable e) {}
    return super.onUnbind(i);
  }

  /** Is the service switched on in Android's accessibility settings? */
  static boolean enabled(android.content.Context c) {
    try {
      String s = android.provider.Settings.Secure.getString(c.getContentResolver(), android.provider.Settings.Secure.ENABLED_ACCESSIBILITY_SERVICES);
      return s != null && s.contains(c.getPackageName() + "/") && s.contains("VolumeA11yService");
    } catch (Throwable e) { return false; }
  }
}
