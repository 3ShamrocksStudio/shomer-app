/* ════════════════════════════════════════════════════════════════════════
   SH✡MER — NATIVE BRIDGE
   This file only does anything when SHOMER runs inside the Capacitor shell.
   In the browser it is inert, so the exact same shomer.html works as both a
   PWA and a native app. One codebase, two shells.

   What native buys us (and what the PWA fundamentally cannot do):
     • BACKGROUND LOCATION — during a live SOS only (v351; from 2027 by SosTrackService, without the "Always" permission). A web page can only
       read GPS while visible; the native plugin keeps the SOS location going to
       that SOS's SHOMERs with the screen off, and stops when the SOS ends.
     • Real push notifications when the app is closed.
     • A foreground service notification (Android requires this for "always"
       location — and it is the honest thing to show the user anyway).
   ════════════════════════════════════════════════════════════════════════ */
(function () {
  var Cap = window.Capacitor;
  if (!Cap || !Cap.isNativePlatform || !Cap.isNativePlatform()) {
    window.SHOMER_NATIVE = false;
    return; // running as a normal web app — nothing to do
  }
  window.SHOMER_NATIVE = true;

  var BG = Cap.Plugins.BackgroundGeolocation;
  var Push = Cap.Plugins.PushNotifications;
  var LocalNotif = Cap.Plugins.LocalNotifications;

  var watcherId = null;

  /* v351 PRIVACY: background location runs ONLY while this phone has a live SOS, and only feeds
     that SOS's channel (read by the paired SHOMERs). It never runs at any other time, never feeds
     public presence, and stops the moment the SOS ends (hook from the app + a watchdog).
     The old code checked window.SS - SS is a script-level let, never on window - so it never
     started at all, and when it did it would have tracked 24/7. */
  function sosLive() {
    try { return typeof sosPhase !== 'undefined' && sosPhase === 'active' && !window._sosPractice &&
                 !(typeof isReviewAccount === 'function' && isReviewAccount()); } catch (e) { return false; }
  }
  function publish(loc) {
    try {
      if (!sosLive()) { stopBackground(); return; }        // SOS over → no more location, not even one tick
      if (typeof userLat !== 'undefined') { userLat = loc.latitude; userLng = loc.longitude; if (window.posFix) window.posFix(loc.time); }   // v493: with the time it was measured
      if (typeof sosMaybeResendPos === 'function') sosMaybeResendPos();   // the SOS channel only
      if (window.floorFix) window.floorFix(loc.latitude, loc.longitude, loc.accuracy, loc.time);   // how good this place is, for the floor
      if (window.councilFix) window.councilFix(loc.latitude, loc.longitude, loc.accuracy, loc.time);   // exact place for my council, with consent only
    } catch (e) { /* never let a location tick crash the app */ }
  }
  function bgLang(he, ar, en) { try { return currentLang === 'he' ? he : currentLang === 'ar' ? ar : en; } catch (e) { return en; } }

  function silent() { try { return !!window._sosSilent; } catch (e) { return false; } }
  var watchdog = null;
  function startBackground() {
    if (PL) { setTimeout(placeSync, 0); return; }         // this Android app follows a live SOS itself, also with the phone locked
    if (watcherId || !BG || !sosLive()) return;           // no live SOS → no tracking
    BG.addWatcher(
      {
        // Android shows this while tracking - a safety app never tracks invisibly.
        // Set once, when the SOS starts: so it may not say who got it (nobody may have). A silent SOS isn't named at all.
        backgroundMessage: silent() ? bgLang('המיקום פועל.', 'الموقع يعمل.', 'Location is on.') : bgLang('SOS פעיל. המיקום פועל עד סיום ה-SOS.', 'SOS نشط. الموقع يعمل حتى انتهاء SOS.', 'SOS active. Location is on until it ends.'),
        backgroundTitle: silent() ? 'SH\u2721MER' : 'SH\u2721MER - SOS',
        requestPermissions: true,
        stale: false,
        distanceFilter: (window.councilOn && window.councilOn()) ? 10 : 25   // metres - enough to follow a person, easy on the battery
      },
      function (location, error) {
        if (error) {
          if (error.code === 'NOT_AUTHORIZED' && !silent()) {
            /* never a blocking confirm() during an SOS - it froze the alert flow (v287) */
            try { if (typeof toast === 'function') toast(bgLang('כדי שהשומרים יראו אותך גם כשהמסך כבוי בזמן SOS - אשר/י מיקום "תמיד"', 'ليراك حُرّاسك والشاشة مطفأة أثناء SOS - اسمح بالموقع "دائماً"', 'To keep your SHOMERs updated with the screen off during an SOS, allow "Always" location'), 'amb', function () { try { BG.openSettings(); } catch (_) {} }); } catch (e) {}
          }
          return;
        }
        if (location) publish(location);
      }
    ).then(function (id) {
      watcherId = id;
      if (!sosLive()) { stopBackground(); return; }       // the SOS ended while we were starting
      if (!watchdog) watchdog = setInterval(function () { if (!sosLive()) stopBackground(); }, 15000);
    }).catch(function () {});
  }

  function stopBackground() {
    if (PL) { placeSync(); return; }   // pl.sid is known from the first moment of an SOS, see placeSync
    if (watchdog) { clearInterval(watchdog); watchdog = null; }
    if (!watcherId) return;
    var id = watcherId; watcherId = null;
    try { BG.removeWatcher({ id: id }).catch(function () {}); } catch (e) {}
  }

  /* 2 Jan 2027: THE PLACE OF A LIVE SOS BEHIND THE LOCK (SosTrackService.java, in Play files from 2027 on). The page only says which SOS is live
     and when it is over; the phone part reads the place and sends it to the same two records this page writes. It is asked here every 4 seconds
     what it should be doing, so nothing can keep it running: no live SOS on this phone = it stops. An older app doesn't have it: all as before. */
  var PL = (function () { var n = Cap.Plugins.ShomerNative; return n && typeof n.sosTrackStart === 'function' && typeof n.sosTrackState === 'function' && hasMethod('sosTrackStart') ? n : null; })();
  function hasMethod(m) { try { var h = Cap.PluginHeaders; if (!h) return true; return h.some(function (p) { return p.name === 'ShomerNative' && (p.methods || []).some(function (x) { return x.name === m; }); }); } catch (e) { return false; } }
  var pl = { sig: null, sid: null, on: false, at: 0, busy: false, lost: 0, chan: null };
  function placeSes() {   // the live SOS of this phone, in a practice too if a real one waits behind it
    try {
      var l = SS.sosLive; if (!l || !l.id || (typeof isReviewAccount === 'function' && isReviewAccount()) || !FB._authReady || !FB.uid) return null;
      var rt = (FB.authUser && FB.authUser.refreshToken) || ''; if (!rt) return null;
      var c = null; try { c = window.councilNative ? window.councilNative() : null; } catch (e) {}
      return { sid: String(l.id), t0: +((/^s(\d{13})$/.exec(String(l.id)) || [])[1]) || +l.ts || Date.now(),   /* the start of the SOS is in its own name */
        uid: FB.uid, chan: sosChan(FB.uid, sosSalt()), name: cut(invName() || (SS.user && SS.user.name) || '', 12), tag: uidTag(FB.uid),
        council: c, rt: rt, apiKey: (window.SHOMER_FB && window.SHOMER_FB.apiKey) || '', db: (window.SHOMER_FB && window.SHOMER_FB.databaseURL) || '' };
    } catch (e) { return null; }
  }
  function placeEnd() {
    var sid = pl.sid, chan = pl.chan; pl.sig = pl.sid = pl.chan = null; pl.on = false; pl.lost = 0;
    pl.ending = PL.sosTrackStop({ sid: sid || '' }).then(function (r) {   // a place that was on its way while Stop was pressed may have landed after it: taken back
      if (r && r.late && sid) try { if (!sosRealLive()) { sosStopAdd({ ids: [sid], ch: [chan] }); sosStopFlush(); } else sosReassert(); } catch (e) {}
    }, function () {});
    return pl.ending;
  }
  function placeSync() {
    try {
      var live = null; try { live = SS.sosLive && SS.sosLive.id; } catch (e) { return; }
      if (!live) {
        var practice = false; try { practice = sosPhase === 'active' && !!window._sosPractice; } catch (e) {}
        if (practice && !pl.sid) { if (pl.pr === curSosId) return; pl.pr = curSosId; }   // the countdown came from the phone, and the page made it a practice
        else if (!pl.sid) return;
        placeEnd(); return;
      }
      if (pl.busy) { pl.more = true; return; }
      if (!pl.sid) { pl.sid = String(live); try { pl.chan = sosChan(FB.uid, sosSalt()); } catch (e) {} }   // also for an SOS that isn't handed over (yet): the phone part may still follow it from before, and Stop must reach it
      var s = placeSes(); if (!s) { try { if (!FB._authReady && sosPhase === 'active' && !window._sosPractice) PL.sosTrackStart({ sid: String(live) }).catch(function () {}); } catch (e) {} return; }   // no connection to sign in yet: the phone part waits for the hand-over
      if (pl.of !== s.sid) { pl.of = s.sid; pl.t0 = s.t0; pl.on = false; } s.t0 = pl.t0;
      var sig = JSON.stringify(s), now = Date.now();
      try { if (!pl.on && (SOSBUS.hbOff || sosPhase !== 'active')) return; } catch (e) {}   // not back on the screen yet, or an old SOS that was reopened: it waits for "I still need help"
      if (sig === pl.sig && pl.on && now - pl.at < 20000) return;
      if (sig === pl.sig && !pl.on && document.hidden) return;   // Android allows a start only while SHOMER is on the screen
      pl.busy = true; pl.sid = s.sid; pl.chan = s.chan; pl.sig = sig; pl.at = now;
      var did = false, next = function (on) { if (did) return; did = true; clearTimeout(free); pl.busy = false; pl.on = on; var l = null; try { l = SS.sosLive; } catch (e) {}
        if ((!l || l.id !== s.sid) && !pl.sid) { pl.sid = s.sid; pl.chan = s.chan; }   // stopped while it was starting: stopped once more, for certain
        if (pl.more || (pl.sid === s.sid && (!l || l.id !== s.sid))) { pl.more = false; placeSync(); } };   // something changed meanwhile
      var free = setTimeout(function () { next(false); }, 6000);
      PL.sosTrackStart(s).then(function (r) { next(!!(r && r.on)); }, function () { next(false); });
    } catch (e) {}
  }
  /* The newest place the phone part has, taken over into the page when it is newer than the page's own. */
  function placeLatest() {
    if (!PL || !pl.sid) return Promise.resolve(null);
    return new Promise(function (ok) {
      var t = setTimeout(function () { ok(null); }, 1500);
      PL.sosTrackState().then(function (r) {
        clearTimeout(t); if (!r || !r.on || r.sid !== pl.sid) { pl.on = false; ok(null); return; } pl.on = true;
        try {
          if (typeof r.t === 'number' && typeof r.lat === 'number' && (r.t > posAt() || posAt() > Date.now() + 1000)) {
            userLat = r.lat; userLng = r.lng; window.posFix(r.t); try { moveUserDot(userLat, userLng); } catch (e) {}
            if (window.floorFix) window.floorFix(r.lat, r.lng, r.acc, r.t); if (window.councilFix) window.councilFix(r.lat, r.lng, r.acc, r.t);
          }
        } catch (e) {}
        ok(r);
      }, function () { clearTimeout(t); ok(null); });
    });
  }
  if (PL) {
    window.nativeSosLatest = placeLatest;
    window.nativeSosOlder = function (ts) { try { return pl.on && typeof ts === 'number' && ts < posAt() - 1500 && posAt() <= Date.now() + 1000; } catch (e) { return false; } };   // a place the page got late must not push the pin back; a clock that was set back must not freeze it
    window.nativeSosTracking = function () { if (!pl.sid) placeSync(); return !!pl.sid; };
    window.nativeSosQuiet = function () {   // first what changed is handed over (stopped, or no more consent), then whatever was on its way has landed
      if (!pl.sid && !pl.ending) return null; placeSync(); var n = 0;
      return Promise.resolve(pl.ending).then(function w() { return pl.busy && n++ < 60 ? new Promise(function (ok) { setTimeout(ok, 100); }).then(w) : PL.sosTrackQuiet(); }).catch(function () {}); };
    window.nativeSosSync = function () { pl.at = 0; placeSync(); };
    try { PL.addListener('sosPlace', function () { var n = Date.now(); if (pl.asked && n - pl.asked < 2500) return; pl.asked = n;
      placeLatest().then(function (r) { if (r && (FB._sosNeedsLoc || Date.now() - (r.sent || 0) > 45000)) try { sosMaybeResendPos(); } catch (e) {} }); }); } catch (e) {}   // the SOS began before this phone knew where it was: its record is written now. Or the phone part can't get through: the page tries its own way too
    setInterval(placeSync, 4000);
    document.addEventListener('visibilitychange', function () { if (!document.hidden) setTimeout(placeSync, 300); });
    /* after a reload: it still follows an SOS that this phone no longer knows = stop. Twice in a row, never in the first moments */
    setInterval(function () { try { if (pl.sid || !FB._authReady || (SS.sosLive && SS.sosLive.id)) { pl.lost = 0; return; } PL.sosTrackState().then(function (r) { if (r && r.on && r.sid && !pl.sid && !(SS.sosLive && SS.sosLive.id)) { if (++pl.lost >= 2) placeEnd(); } else pl.lost = 0; }); } catch (e) {} }, 10000);
  }

  /* The app calls these when an SOS goes live / ends. The older names (consent + ghost toggles)
     can only ever START tracking while an SOS is live, and ghost mode stops it. */
  window.nativeSosTrackStart = startBackground;
  window.nativeSosTrackStop  = stopBackground;
  window.nativeStartTracking = startBackground;
  window.nativeStopTracking  = stopBackground;

  /* Push notifications — SOS must reach a guardian whose phone is in their pocket. */
  function initPush() {
    if (!Push) return;
    Push.requestPermissions().then(function (r) {
      if (r.receive === 'granted') Push.register();
    }).catch(function () {});

    Push.addListener('registration', function (token) {
      // Store the FCM token against this user so the SOS path can target them.
      try {
        if (window.FB && FB.ready && FB.uid && typeof fbRestWrite === 'function') {
          fbRestWrite('PUT', 'presence/' + FB.uid + '/push', token.value);
        }
      } catch (e) {}
    });

    Push.addListener('pushNotificationReceived', function (n) {
      try {
        LocalNotif.schedule({
          notifications: [{
            id: Date.now() % 100000,
            title: n.title || 'SH\u2721MER',
            body: n.body || '',
            sound: 'default'
          }]
        });
      } catch (e) {}
    });
  }

  /* Boot */
  document.addEventListener('DOMContentLoaded', function () {
    initPush();
    // v351: no tracking at boot. A live SOS restored after a restart starts it (sosRestore → nativeSosTrackStart).
    setTimeout(function () { try { if (sosLive()) startBackground(); } catch (e) {} }, 2500);
  });

  /* INVITE DEEP LINKS - https://www.shomer-app.co.il/i/?g=<token>&c=<code> opens the
     installed app (Android App Links) instead of Chrome, so an existing user approves
     with THEIR account instead of being asked to sign up again in the browser. */
  function handleInviteUrl(url) {
    try {
      if (!url) return;
      var u = new URL(url), t = u.searchParams.get('g');
      if (!t) return;
      var c = (u.searchParams.get('c') || '').replace(/\D/g, '').slice(0, 4);
      var gb = (u.searchParams.get('gb') || '').replace(/[^a-z0-9.]/gi, '').slice(0, 200);   /* v280: group-invite spare slots */
      try { localStorage.setItem('shomer_pending_invite', JSON.stringify({ tok: t, code: c, gb: gb, ts: Date.now() })); } catch (e) {}
      /* Already inside the app: open the approve screen now. Otherwise the stash is
         picked up when the app finishes starting (gdCheckInviteParam). */
      setTimeout(function () {
        try { if (typeof SS !== 'undefined' && SS && SS.onboarded && typeof gdCheckInviteParam === 'function') gdCheckInviteParam(); } catch (e) {}   /* v293: SS is a script-level let, never on window */
      }, 600);
    } catch (e) {}
  }
  if (Cap.Plugins.App) {
    try { Cap.Plugins.App.addListener('appUrlOpen', function (d) { handleInviteUrl(d && d.url); }); } catch (e) {}
    try { if (Cap.Plugins.App.getLaunchUrl) Cap.Plugins.App.getLaunchUrl().then(function (r) { handleInviteUrl(r && r.url); }).catch(function () {}); } catch (e) {}
  }

  /* Keep publishing when the app returns to the foreground. */
  if (Cap.Plugins.App) {
    Cap.Plugins.App.addListener('appStateChange', function (s) {
      if (s.isActive) { try { if (typeof fbPublishPresence === 'function') fbPublishPresence(); } catch (e) {} }
    });
  }
})();
