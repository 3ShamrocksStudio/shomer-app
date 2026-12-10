package il.co.shomerapp;

import android.app.PendingIntent;
import android.content.Intent;
import android.graphics.drawable.Icon;
import android.os.Build;
import android.service.quicksettings.Tile;
import android.service.quicksettings.TileService;

/**
 * v460 (Dave, 10 Dec): a Quick Settings tile "SOS", reachable from the lock screen like the torch.
 * A tap opens the SAME countdown screen (SosCountdownActivity) over the lock screen, without unlocking:
 * the activity is showWhenLocked, so unlockAndRun is not used (and, when locked, neither is
 * startActivityAndCollapse, which brings up the PIN pad first). Nothing is sent from here; the countdown
 * decides, and Cancel stops it. Logcat tag "ShomerLock", no personal data.
 * (c) 2026 3Shamrocks Studio (Dave Markovich). All rights reserved.
 */
public class SosTileService extends TileService {
  @Override
  public void onStartListening() {
    try {
      Tile t = getQsTile();
      if (t == null) return;
      t.setLabel("SOS");
      if (Build.VERSION.SDK_INT >= 29) t.setSubtitle("SH✡MER");
      t.setIcon(Icon.createWithResource(this, R.drawable.ic_stat_shomer));
      t.setState(Tile.STATE_ACTIVE);
      t.setContentDescription(LockSos.t(this, "SOS של SH✡MER. פותח ספירה קצרה שאפשר לבטל.",
          "SH✡MER SOS. Opens a short countdown you can cancel.", "SOS من SH✡MER. يفتح عدًّا قصيرًا يمكن إلغاؤه."));
      t.updateTile();
    } catch (Throwable e) {}
  }

  @SuppressWarnings("deprecation")
  @Override
  public void onClick() {
    boolean locked = false;
    try { locked = isLocked(); } catch (Throwable e) {}
    LockSos.log("tile tapped, locked: " + locked);
    Intent i = new Intent(this, SosCountdownActivity.class).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_SINGLE_TOP);
    /* Locked: SystemUI's startActivityAndCollapse asks for the PIN first (emulator, Android 14). A tile
       service bound by the system may start an activity itself, and this one shows over the lock screen. */
    if (locked) {
      try { startActivity(i); LockSos.log("tile: countdown opened over the lock screen"); return; }
      catch (Throwable e) { LockSos.log("tile direct open failed " + e.getClass().getSimpleName()); }
    }
    try {
      if (Build.VERSION.SDK_INT >= 34)
        startActivityAndCollapse(PendingIntent.getActivity(this, 58, i, PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE));
      else startActivityAndCollapse(i);
    } catch (Throwable e) {
      LockSos.log("tile open failed " + e.getClass().getSimpleName() + ", opening directly");
      LockSos.openCountdown(this);
    }
  }
}
