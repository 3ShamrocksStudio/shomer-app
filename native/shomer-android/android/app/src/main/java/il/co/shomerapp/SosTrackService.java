package il.co.shomerapp;

import android.Manifest;
import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.app.Service;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.pm.PackageManager;
import android.content.pm.ServiceInfo;
import android.location.Location;
import android.location.LocationListener;
import android.location.LocationManager;
import android.net.ConnectivityManager;
import android.net.Network;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.HandlerThread;
import android.os.IBinder;
import android.os.PowerManager;
import android.os.SystemClock;

import androidx.core.app.NotificationCompat;

import org.json.JSONObject;

/**
 * THE PLACE OF A LIVE SOS, ALSO WITH THE PHONE LOCKED (Dave, 2 Jan 2027: people must be found even if they were moved
 * after they set off the alarm).
 *
 * Android lets an app go on reading the location behind the lock only from a location service that STARTED while the app
 * was on the screen. So this service comes up with the SOS countdown screen (over the lock screen too) and has these steps:
 *   ARMED   the countdown runs. The location is NOT read. Cancel = the service is gone.
 *   LIVE    the SOS went out. The location is read, and kept on the phone until the page hands the SOS over (handOver).
 *   handed  every new place goes to the two records the page itself writes: the SOS channel of my SHOMERs and sos/<me>.
 *           With the resident's yes also councilsos/<key>. No new reader, no new field.
 * It ends when the page stops the SOS (the cancel code is asked there, as before), when the server says that the SOS is over
 * or that another one has taken its place, when nobody hands an SOS over within 90 seconds, and after 24 hours at the latest.
 * Nothing on the notice stops it. It never starts by itself.
 *
 * Every start is a plain startService inside a try: if Android refuses, the SOS, the siren and the re-sends go on exactly
 * as without this class. Logcat tag "ShomerTrack": never a place, a name or an account.
 * (c) 2027 3Shamrocks Studio (Dave Markovich). All rights reserved.
 */
public class SosTrackService extends Service {
  static final int ID = 15;
  static final String CH = "shomer_sos_place";
  private static final String P = "shomer_track", K = "session";

  static final long HANDOVER_MS = 90_000L;      // the page has this long to say which SOS it is
  static final long CAP_MS = 24 * 3600_000L;    // never longer than this after the SOS started
  private static final int OFF = 0, ARMED = 1, LIVE = 2;

  /* What is wanted. Written by the callers, read by the service: a start that is refused leaves nothing behind. */
  private static final Object L = new Object();
  private static int want = OFF;
  private static long armedUntil, liveSince, waitUntil;   // waitUntil: until then somebody has to hand the SOS over
  private static JSONObject ses;                // the SOS as the page handed it over, null = not yet
  private static long sesAt;                    // elapsedRealtime of the first hand-over
  private static int epoch;                     // a new number with every stop: a write that began before it came too late
  private static int sending;                   // writes on their way
  private static long capAt;                    // elapsedRealtime at which it ends at the latest: a clock that somebody sets changes nothing
  private static long poked;                    // elapsedRealtime of the last start that was asked for while it was already up
  private static boolean firm;                  // started with SHOMER or the countdown on the screen: only then the location goes on behind the lock
  private static String ended;                  // an SOS that was stopped never starts again, whatever was still on its way
  private static volatile SosTrackService sInst;
  private static volatile boolean sUp;          // really in the foreground, with the location type

  /* The newest place and what became of it. All times here are on the phone's running clock (elapsedRealtime), which nobody can set */
  private static Location best;
  private static double sLat, sLng; private static float sAcc; private static long sentAt, sentFix;   // the last one that arrived: when, and when it was measured
  private static double cLat, cLng; private static long cAt;

  static void log(String m) { try { android.util.Log.i("ShomerTrack", m); } catch (Throwable e) {} }

  /* ── for the countdown, the SOS and the page ── */

  /** The countdown is on the screen. Nothing is read yet. */
  static void arm(Context c, int seconds) {
    synchronized (L) {
      if (want == LIVE && sUp) return;          // an SOS is already running: leave it alone
      if (!allowed(c)) return;
      if (want != LIVE) want = ARMED;           // LIVE but refused before: this is a moment when Android allows it
      armedUntil = SystemClock.elapsedRealtime() + seconds * 1000L + 8000L;
    }
    poke(c, true);
  }

  /** SHOMER is on the screen. An SOS whose start came from behind the lock is asked for again now: Android 11 to 13 let it start there, but give it no location
   *  once the screen is off again. */
  static void seen(Context c) { synchronized (L) { if (want != LIVE || firm) return; } poke(c, true); }

  /** The countdown was cancelled: nothing was read, nothing was sent. */
  static void disarm(Context c) {
    synchronized (L) { if (want != ARMED) return; want = OFF; }
    log("cancelled before the SOS");
    down();
  }

  /** The countdown ran out: from now on the location is read. Sent only after handOver. */
  static void fired(Context c) {
    synchronized (L) {
      if (want == LIVE && ses == null) waitUntil = SystemClock.elapsedRealtime() + HANDOVER_MS;   // another one, before the last was handed over
      if ((want == LIVE && sUp) || !allowed(c)) return;
      if (want != LIVE) { want = LIVE; liveSince = SystemClock.elapsedRealtime(); waitUntil = liveSince + HANDOVER_MS; ses = null; clearPlace(); }
    }
    poke(c, BeatTask.webForeground);
  }

  /** The page says which SOS this is: {sid, t0, uid, chan, name, tag, council?}. Starts the service if it isn't up yet. */
  static void handOver(Context c, JSONObject s) {
    String sid = s.optString("sid", ""), uid = s.optString("uid", ""), chan = s.optString("chan", "");
    if (!sid.isEmpty() && uid.isEmpty()) {      // the page is there and has the SOS, but no connection to sign in yet: wait for it, a day at most
      synchronized (L) { long r = SystemClock.elapsedRealtime(); if (want == LIVE && ses == null && !sid.equals(ended)) waitUntil = Math.min(r + HANDOVER_MS, liveSince + CAP_MS); }
      return;
    }
    if (sid.isEmpty() || uid.isEmpty() || !chan.matches("sos_[A-Za-z0-9_-]{1,60}")) return;
    long t0 = s.optLong("t0", 0), now = System.currentTimeMillis();
    if (t0 <= 0 || t0 > now) { t0 = now; try { s.put("t0", t0); } catch (Throwable e) {} }
    if (now - t0 > CAP_MS) return;
    boolean start; long run = SystemClock.elapsedRealtime();
    synchronized (L) {
      if (sid.equals(ended)) return;
      boolean same = ses != null && sid.equals(ses.optString("sid"));
      if (!same) { epoch++; sesAt = run; capAt = run + CAP_MS - (now - t0); sentAt = 0; cAt = 0; }
      else if (!chan.equals(ses.optString("chan"))) { epoch++; sentAt = 0; }   // a SHOMER was removed: nothing more goes to the old channel
      ses = s;
      if (want != LIVE) { if (!allowed(c)) { ses = null; return; } want = LIVE; liveSince = SystemClock.elapsedRealtime(); clearPlace(); }
      start = sInst == null || !sUp;
      /* up, but no place comes: on some versions Android lets it start from behind the lock and gives it no location. Asked again while SHOMER is on the screen */
      if (!start && BeatTask.webForeground && run - Math.max(liveSince, best == null ? 0 : best.getElapsedRealtimeNanos() / 1_000_000L) > 20_000L && run - poked > 15_000L) { start = true; poked = run; }
      if (!same) log("SOS handed over");
      keep(c, s);
    }
    if (start) poke(c, BeatTask.webForeground); else { SosTrackService i = sInst; if (i != null) i.now(); }
  }

  /** The SOS is over. At once, for certain, whatever runs. Returns true when a write is still on its way. */
  static boolean stop(Context c, String why, String sid) { return stop(c, why, sid, -1); }
  /** With an epoch: only if nothing has changed since then. What is known about the last SOS must never end the next one. */
  private static boolean stop(Context c, String why, String sid, int only) {
    boolean late;
    synchronized (L) {
      late = sending > 0;
      if (only >= 0 && only != epoch) return late;
      if (sid != null && !sid.isEmpty()) ended = sid;
      if (ses != null) ended = ses.optString("sid");
      if (want == OFF && ses == null) { forget(c); return late; }
      want = OFF; ses = null; epoch++; clearPlace(); forget(c);
    }
    log("stopped: " + why);
    down();
    return late;                                // a write is still on its way
  }

  /** So that it goes on if Android kills the app in the middle. Never a place on the disk: not the one measured, not the saved home or its floor. */
  private static void keep(Context c, JSONObject s) {
    try {
      JSONObject o = new JSONObject(s.toString()), k = o.optJSONObject("council");
      if (k != null) for (String x : new String[]{"lat", "lng", "fs", "fk"}) k.remove(x);
      c.getSharedPreferences(P, MODE_PRIVATE).edit().putString(K, o.toString()).apply();
    } catch (Throwable e) {}
  }

  /** After a stop: waits until no write is on its way any more. */
  static void quiet(long ms) {
    long end = SystemClock.elapsedRealtime() + ms;
    synchronized (L) { while (sending > 0) { long left = end - SystemClock.elapsedRealtime(); if (left <= 0) return; try { L.wait(left); } catch (InterruptedException e) { return; } } }
  }

  static boolean up() { return sUp && want == LIVE; }

  /** For the page: {on, sid, lat, lng, acc, t, sent, wait}. */
  static JSONObject state() {
    JSONObject o = new JSONObject();
    synchronized (L) {
      try {
        o.put("on", up()); if (ses != null) o.put("sid", ses.optString("sid"));
        if (want == LIVE && best != null) { o.put("lat", best.getLatitude()); o.put("lng", best.getLongitude()); o.put("t", measuredAt(best)); if (best.hasAccuracy()) o.put("acc", best.getAccuracy()); }
        o.put("sent", sentAt == 0 ? 0 : System.currentTimeMillis() - (SystemClock.elapsedRealtime() - sentAt));
      } catch (Throwable e) {}
    }
    return o;
  }

  private static void clearPlace() { best = null; sentAt = 0; sentFix = 0; sAcc = 0; cAt = 0; }
  private static void forget(Context c) { try { c.getSharedPreferences(P, MODE_PRIVATE).edit().clear().apply(); } catch (Throwable e) {} }

  static boolean allowed(Context c) {
    return c.checkSelfPermission(Manifest.permission.ACCESS_FINE_LOCATION) == PackageManager.PERMISSION_GRANTED
        || c.checkSelfPermission(Manifest.permission.ACCESS_COARSE_LOCATION) == PackageManager.PERMISSION_GRANTED;
  }

  /* Never startForegroundService: that one promises Android a notice within seconds and crashes the app when the location type is
     refused. In the middle of an SOS nothing may crash. */
  private static void poke(Context c, boolean visible) {
    synchronized (L) { if (visible || !sUp) firm = visible; }
    try { c.getApplicationContext().startService(new Intent(c.getApplicationContext(), SosTrackService.class)); }
    catch (Throwable e) { log("start refused: " + e.getClass().getSimpleName()); synchronized (L) { if (want == ARMED || ses == null) want = OFF; } }
  }
  private static void down() { SosTrackService i = sInst; if (i != null) i.end(); }

  /* ── the service ── */
  private HandlerThread th; private Handler h;
  private LocationManager lm; private boolean reading, said; private long every;
  private PowerManager.WakeLock wl;
  private ConnectivityManager cm; private ConnectivityManager.NetworkCallback net;
  private int fails; private long notBefore;

  @Override public void onCreate() {
    super.onCreate();
    sInst = this;
    th = new HandlerThread("shomer-track"); th.start(); h = new Handler(th.getLooper());
    lm = (LocationManager) getSystemService(Context.LOCATION_SERVICE);
  }

  @Override public int onStartCommand(Intent intent, int flags, int startId) {
    if (intent == null) restored();             // Android brought the service back after it was killed
    int w; synchronized (L) { w = want; }
    if (w == OFF) { end(); return START_NOT_STICKY; }
    if (!sUp || BeatTask.webForeground) {       // already up: only tells Android once more that it runs, now with SHOMER on the screen
      try {
        Notification n = notice(w == LIVE);
        if (Build.VERSION.SDK_INT >= 29) startForeground(ID, n, ServiceInfo.FOREGROUND_SERVICE_TYPE_LOCATION);
        else startForeground(ID, n);
        if (sUp) { log("asked again"); h.post(() -> every = 0); } else { sUp = true; log("up, " + (w == ARMED ? "waiting for the countdown" : "live")); }
      } catch (Throwable e) {
        if (sUp) { synchronized (L) { firm = false; } h.post(this::step); return START_STICKY; }   // it goes on as it was
        /* No visible screen (Android 14+ says so here), or the location is off limits. The SOS goes on without us; the page asks
           again the moment SHOMER is on the screen. */
        log("not allowed now: " + e.getClass().getSimpleName());
        synchronized (L) { want = OFF; ses = null; epoch++; clearPlace(); }   // never tried again by itself
        forget(this); end(); return START_NOT_STICKY;
      }
    }
    h.post(this::step);
    return START_STICKY;
  }

  private void restored() {
    synchronized (L) {
      if (want != OFF) return;
      try {
        JSONObject s = new JSONObject(getSharedPreferences(P, MODE_PRIVATE).getString(K, ""));
        if (ended != null && ended.equals(s.optString("sid"))) { forget(this); return; }
        long old = Math.max(0, System.currentTimeMillis() - s.optLong("t0", 0)); if (old > CAP_MS) { forget(this); return; }
        ses = s; want = LIVE; firm = false; liveSince = sesAt = SystemClock.elapsedRealtime(); capAt = sesAt + CAP_MS - old; log("brought back by Android");
      } catch (Throwable e) {}
    }
  }

  void now() { Handler x = h; if (x != null) x.post(this::step); }

  /** Runs on its own thread, every 5 seconds while it is up and with every new place. */
  private final Runnable again = this::step;
  private void step() {
    Handler x = h; if (x == null) return;
    x.removeCallbacks(again);
    String over = null; int w, e; JSONObject s; long now = SystemClock.elapsedRealtime();
    synchronized (L) {
      w = want; s = ses; e = epoch;
      if (w == ARMED && now > armedUntil) over = "the countdown never ended";
      else if (w == LIVE && s == null && now > waitUntil) over = "nobody handed an SOS over";
      else if (w == LIVE && s != null && now > capAt) over = "24 hours";
    }
    if (over != null) { stop(this, over, null, e); return; }
    if (w == OFF) { end(); return; }
    if (w == LIVE) {
      synchronized (this) { if (!live()) return; awake(); read(); }   // end() waits for this and then takes everything back: nothing can be switched on after it
      if (s != null) try { send(s); } catch (Throwable t) { log("send: " + t.getClass().getSimpleName()); }
    }
    if (h == x) x.postDelayed(again, 5000);
  }

  /* ── reading ── */
  private void read() {
    long e = SystemClock.elapsedRealtime() - liveSince > 30 * 60_000L ? 15_000L : 5_000L;   // after half an hour: easier on the battery, still a street corner
    if (reading && every == e) return;
    if (lm == null) return;
    if (!said) { said = true; try { ((NotificationManager) getSystemService(Context.NOTIFICATION_SERVICE)).notify(ID, notice(true)); } catch (Throwable t) {} }   // before the first reading
    if (reading) try { lm.removeUpdates(ear); } catch (Throwable t) {}
    reading = false; every = e;
    java.util.List<String> have; try { have = lm.getAllProviders(); } catch (Throwable t) { return; }
    for (String p : new String[]{"fused", LocationManager.GPS_PROVIDER, LocationManager.NETWORK_PROVIDER}) {
      if (!have.contains(p) || ("fused".equals(p) && Build.VERSION.SDK_INT < 31)) continue;
      try { lm.requestLocationUpdates(p, e, 0f, ear, h.getLooper()); reading = true; } catch (Throwable t) { log(p + " refused: " + t.getClass().getSimpleName()); }
    }
    log("reading the place: " + reading + ", every " + e / 1000 + " s");
  }

  private final LocationListener ear = new LocationListener() {
    @Override public void onLocationChanged(Location l) { if (take(l)) { SosTrackService.this.step(); ShomerNativePlugin.placeChanged(); } }
    @Override public void onStatusChanged(String p, int s, Bundle b) {}   // Android 9 and older call these three
    @Override public void onProviderEnabled(String p) {}
    @Override public void onProviderDisabled(String p) {}
  };

  /** The time a place was measured comes from the phone's running clock, which nobody can set. */
  static long measuredAt(Location l) {
    long age = Math.max(0, (SystemClock.elapsedRealtimeNanos() - l.getElapsedRealtimeNanos()) / 1_000_000L);
    return System.currentTimeMillis() - age;
  }

  private static boolean take(Location l) {
    if (l == null || Double.isNaN(l.getLatitude()) || Double.isNaN(l.getLongitude())) return false;
    synchronized (L) {
      if (want != LIVE) return false;
      if (!SosPlaceRule.better(best == null ? -1 : best.getElapsedRealtimeNanos() / 1_000_000L, best != null && best.hasAccuracy() ? best.getAccuracy() : -1,
          l.getElapsedRealtimeNanos() / 1_000_000L, l.hasAccuracy() ? l.getAccuracy() : -1)) return false;
      best = l; return true;
    }
  }

  /* ── sending ── */
  private void send(JSONObject s) {
    long run = SystemClock.elapsedRealtime();
    Location l; long fix; int mine;
    synchronized (L) {
      if (want != LIVE || ses != s) return;
      l = best; mine = epoch;
      if (l == null || run < notBefore) return;
      fix = l.getElapsedRealtimeNanos() / 1_000_000L;
      float[] d = new float[1]; if (sentAt != 0) Location.distanceBetween(sLat, sLng, l.getLatitude(), l.getLongitude(), d);
      if (!SosPlaceRule.due(run, run - sesAt, sentAt, fix > sentFix + 500, d[0], l.hasAccuracy() ? l.getAccuracy() : 0, sAcc)) return;
      sending++;
    }
    boolean ok = false; String over = null;
    try {
      String uid = s.getString("uid");
      String t = BeatTask.tokenFor(this, uid);
      if (t != null) {
        Object[] r = http("GET", "sos/" + uid, null, t);
        if (code(r) == 401) { BeatTask.dropToken(); t = BeatTask.tokenFor(this, uid); r = t == null ? r : http("GET", "sos/" + uid, null, t); }
        if (code(r) / 100 == 2 && t != null) {
          JSONObject rec = null; String b = (String) r[1]; if (b != null && b.trim().startsWith("{")) rec = new JSONObject(b);
          int v = rec == null || !uid.equals(rec.optString("uid")) ? 0 : SosPlaceRule.verdict(s.getString("sid"), s.optLong("t0", 0), rec.optString("id"), rec.optLong("ts", 0), rec.optBoolean("resolved", false));
          if (v < 0) over = v == -1 ? "the SOS was stopped" : "a newer SOS";
          else if (current(mine)) {
            double la = l.getLatitude(), ln = l.getLongitude(); long now = System.currentTimeMillis();
            long age = Math.min(999999, Math.max(0, Math.round((SystemClock.elapsedRealtime() - fix) / 1000.0)));
            JSONObject o = new JSONObject().put("fromUid", uid).put("ts", now).put("name", SosPlaceRule.pack(s.optString("name"), la, ln, s.optString("tag"), age));
            ok = code(http("PUT", "invites/" + s.getString("chan"), o.toString(), t)) / 100 == 2;
            if (!current(mine)) takeBack(s, now, t);
            if (v == 1 && current(mine)) ok = code(http("PATCH", "sos/" + uid, new JSONObject().put("lat", la).put("lng", ln).put("la", age).put("ts", now).toString(), t)) / 100 == 2 && ok;
            if (v == 1 && ok && current(mine)) council(s, l, fix, t);
            if (ok) synchronized (L) { if (epoch == mine) { sLat = la; sLng = ln; sAcc = l.hasAccuracy() ? l.getAccuracy() : 0; sentAt = SystemClock.elapsedRealtime(); sentFix = fix; } }
          }
        }
      }
    } catch (Throwable e) { log("send: " + e.getClass().getSimpleName()); }
    finally { synchronized (L) { sending--; L.notifyAll(); } }
    if (over != null) { stop(this, over, null, mine); return; }
    if (ok) { if (fails > 0) log("the connection is back"); fails = 0; notBefore = 0; }
    else { fails++; notBefore = SystemClock.elapsedRealtime() + Math.min(30_000L, 5_000L * fails); if (fails == 1) log("not sent, trying again"); }
  }

  /** Stopped, or moved to another channel, while this write was on its way: it is taken back here too, in case the page is gone by now. Only if it is
   *  still that very write: the mark from the server makes sure that nothing of a new SOS is ever touched. */
  private void takeBack(JSONObject s, long ts, String t) {
    for (int i = 0; i < 3; i++) try {
      synchronized (L) { if (want == LIVE && ses != null && s.getString("chan").equals(ses.optString("chan"))) return; }   // a new SOS speaks there now
      String p = "invites/" + s.getString("chan"); Object[] r = BeatTask.call(this, "GET", p, null, t, "?");
      if (code(r) / 100 == 2) {
        String b = (String) r[1], mark = (String) r[2]; if (b == null || !b.trim().startsWith("{") || mark == null) return;
        JSONObject v = new JSONObject(b); if (v.optLong("ts") != ts || !v.optString("name").startsWith("1|")) return;
        int c = code(BeatTask.call(this, "PUT", p, new JSONObject().put("fromUid", s.getString("uid")).put("ts", System.currentTimeMillis()).put("name", "0||||" + s.optString("tag")).toString(), t, mark));
        if (c / 100 == 2) log("a late place was taken back"); if (c / 100 == 2 || c == 412) return;
      }
      Thread.sleep(2000);
    } catch (Throwable e) {}
  }

  private static boolean live() { synchronized (L) { return want == LIVE; } }
  private static boolean current(int e) { synchronized (L) { return epoch == e && want == LIVE; } }

  /** Exact place for my council: only with the consent the page handed over, and only while the page itself isn't on the screen (then it does it). */
  private void council(JSONObject s, Location l, long fix, String t) {
    JSONObject c = s.optJSONObject("council"); if (c == null || BeatTask.webForeground) return;
    String k = c.optString("k"); if (!k.matches("sf_[0-9a-f]{16}")) return;
    long now = SystemClock.elapsedRealtime(); float[] d = new float[1];
    if (cAt != 0) Location.distanceBetween(cLat, cLng, l.getLatitude(), l.getLongitude(), d);
    if (cAt != 0 && d[0] < 10 && now - cAt < 30_000L) return;
    try {
      JSONObject o = new JSONObject().put("c", c.getString("c")).put("lat", Math.round(l.getLatitude() * 1e6) / 1e6).put("lng", Math.round(l.getLongitude() * 1e6) / 1e6)
          .put("age", Math.min(86400, Math.max(0, (now - fix) / 1000))).put("type", c.optString("type", "sos")).put("t0", c.optLong("t0", System.currentTimeMillis())).put("ts", new JSONObject().put(".sv", "timestamp"));
      if (l.hasAccuracy()) o.put("acc", Math.min(100000, Math.max(1, Math.round(l.getAccuracy()))));
      if (c.has("fs") && c.has("lat")) { Location.distanceBetween(c.getDouble("lat"), c.getDouble("lng"), l.getLatitude(), l.getLongitude(), d); if (d[0] < 60) { o.put("fs", c.getString("fs")); o.put("fk", c.optString("fk")); } }   // the saved floor only while still there
      if (code(http("PUT", "councilsos/" + k, o.toString(), t)) / 100 == 2) { cLat = l.getLatitude(); cLng = l.getLongitude(); cAt = now; }
    } catch (Throwable e) {}
  }

  private static int code(Object[] r) { return (Integer) r[0]; }
  private Object[] http(String m, String path, String json, String tok) { return BeatTask.call(this, m, path, json, tok); }

  /* ── staying awake, and giving everything back ── */
  private void awake() {
    try {
      if (wl == null) { wl = ((PowerManager) getSystemService(Context.POWER_SERVICE)).newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "shomer:track"); wl.setReferenceCounted(false); }
      wl.acquire(200_000L);                     // renewed every 5 seconds, and longer than the slowest send: if this service ever hangs, the phone sleeps again
    } catch (Throwable e) {}
    if (net == null) try {
      cm = (ConnectivityManager) getSystemService(Context.CONNECTIVITY_SERVICE);
      net = new ConnectivityManager.NetworkCallback() { @Override public void onAvailable(Network n) { Handler x = h; if (x != null) x.post(() -> { notBefore = 0; step(); }); } };
      cm.registerDefaultNetworkCallback(net);
    } catch (Throwable e) {}
  }

  private synchronized void end() {
    if (reading) { reading = false; try { lm.removeUpdates(ear); } catch (Throwable e) {} }
    if (net != null) { try { cm.unregisterNetworkCallback(net); } catch (Throwable e) {} net = null; }
    try { if (wl != null && wl.isHeld()) wl.release(); } catch (Throwable e) {}
    Handler x = h; if (x != null) x.removeCallbacksAndMessages(null);
    said = false;
    if (sUp) { sUp = false; try { stopForeground(true); } catch (Throwable e) {} log("down"); }
    try { stopSelf(); } catch (Throwable e) {}
  }

  @Override public void onDestroy() {
    end();
    if (sInst == this) sInst = null;
    try { ((NotificationManager) getSystemService(Context.NOTIFICATION_SERVICE)).cancel(ID); } catch (Throwable e) {}
    Handler x = h; h = null; if (x != null) try { th.quitSafely(); } catch (Throwable e) {}
    boolean again; synchronized (L) { again = want != OFF; }
    if (again) poke(this, BeatTask.webForeground);   // a new SOS was wanted while the last one was being put away
    super.onDestroy();
  }

  @Override public IBinder onBind(Intent i) { return null; }

  /** Android asks for a notice. Quiet: no sound, no buzz, not on a locked screen, and no word about an SOS: somebody else may be holding
   *  the phone. Honest: it says that the location is on. A tap opens SHOMER, where Stop asks for the cancel code. */
  private Notification notice(boolean live) {
    if (Build.VERSION.SDK_INT >= 26) {
      NotificationChannel ch = new NotificationChannel(CH, LockSos.t(this, "מיקום", "Location", "الموقع"), NotificationManager.IMPORTANCE_LOW);
      ch.setSound(null, null); ch.enableVibration(false); ch.setShowBadge(false); ch.setLockscreenVisibility(Notification.VISIBILITY_SECRET);
      ((NotificationManager) getSystemService(Context.NOTIFICATION_SERVICE)).createNotificationChannel(ch);
    }
    PendingIntent pi = PendingIntent.getActivity(this, 15, new Intent(this, MainActivity.class).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_SINGLE_TOP), PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
    return new NotificationCompat.Builder(this, CH)
        .setSmallIcon(R.drawable.ic_stat_shomer)
        .setContentTitle("SH\u2721MER")
        .setContentText(live ? LockSos.t(this, "המיקום פועל.", "Location is on.", "الموقع يعمل.")
            : LockSos.t(this, "עוד לא נשלח כלום", "Nothing has been sent yet", "لم يُرسل شيء بعد"))   // the words of the countdown
        .setVisibility(NotificationCompat.VISIBILITY_SECRET)
        .setPriority(NotificationCompat.PRIORITY_LOW)
        .setOngoing(true).setSilent(true).setShowWhen(false)
        .setContentIntent(pi)
        .build();
  }
}
