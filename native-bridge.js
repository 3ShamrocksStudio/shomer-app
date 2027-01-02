/* ════════════════════════════════════════════════════════════════════════
   SH✡MER — NATIVE BRIDGE
   This file only does anything when SHOMER runs inside the Capacitor shell.
   In the browser it is inert, so the exact same shomer.html works as both a
   PWA and a native app. One codebase, two shells.

   What native buys us (and what the PWA fundamentally cannot do):
     • BACKGROUND LOCATION — during a live SOS only (v351). A web page can only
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
    if (watchdog) { clearInterval(watchdog); watchdog = null; }
    if (!watcherId) return;
    var id = watcherId; watcherId = null;
    try { BG.removeWatcher({ id: id }).catch(function () {}); } catch (e) {}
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
