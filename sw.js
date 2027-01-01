// SHâ¡MER Service Worker v2
// Offline support + Push notifications for emergency alerts
// By 3Shamrocks.Studio
//
// NOTE: github.io serves every project of an org from ONE shared origin
// (https://<org>.github.io). A service worker or CacheStorage left behind by
// another project on that origin can hijack navigations. This SW therefore
// (a) uses network-first for navigations so a stale shell can never trap the
// user, and (b) deletes every cache it does not own on activate.

const CACHE_NAME = 'shomer-ctapad-cache-v489';   // what connected people see is said plainly before joining
// Derived from CACHE_NAME so the two can never drift apart (a hard-coded 'v247' made every
// page load think its worker was stale and fire a self-heal reload mid-connect).
const SW_VERSION = CACHE_NAME.replace(/^.*-(v\d+)$/, '$1');
const urlsToCache = [
  './',
  'index.html',
  'shomer.html',
  'manifest.json',
  'logo-192.png',
  'logo-512.png',
  'sos-icon-96.png',
  'report-icon-96.png',
  '3shamrocks.png',
  'SHOMER_logo_big.png',
  'SHOMER-bg.jpg',
  'ev-dedupe.js?v=461',
  'council-share.js?v=1',   // exact place for my council, only with consent
  'danger-zones.js?v=452','zones/danger-zones.json',   // v452: danger-zone warning works offline
  // Emergency-guide topic illustrations â precached so the (offline-capable) guide shows
  // its pictograms with no network.
  'img/guide/cpr.jpg?p=1222','img/guide/choke.jpg?p=1222','img/guide/bleed.jpg?p=1222','img/guide/burn.jpg?p=1222',
  'img/guide/stroke.jpg?p=1222','img/guide/heart.jpg?p=1222','img/guide/allergy.jpg?p=1222','img/guide/seizure.jpg?p=1222',
  'img/guide/drown.jpg?p=1222','img/guide/shock.jpg?p=1222','img/guide/faint.jpg?p=1222','img/guide/bone.jpg?p=1222','img/guide/call.jpg?p=1222',
  'img/guide/ptsd.jpg?p=1222','img/guide/selfdef.jpg?p=1222',
  // v467: first-aid step pictures (approved style) work offline
  'cpr4f.js?v=469','fa-cards.js?v=471c',
  'sound/cd_he.mp3','sound/cd_en.mp3','sound/cd_ar.mp3',   // v471: the countdown's voice works offline
  'img/cpr/fa-a2.webp?p=1222','img/cpr/fa-a1.webp?p=1222','img/cpr/fa-a5.webp?p=1222','img/cpr/fa-s1.webp?p=1222','img/cpr/fa-s4.webp?p=1222','img/cpr/fa-s5.webp?p=1222','img/cpr/fa-sh3.webp?p=1222','img/cpr/fa-sh5.webp?p=1222','img/cpr/fa-sh6.webp?p=1222','img/cpr/fa-z4.webp?p=1222','img/cpr/fa-z6.webp?p=1222','img/cpr/fa-b7.webp?p=1222','img/cpr/fa-f3.webp?p=1222','img/cpr/fa-o1.webp?p=1222','img/cpr/fa-o2.webp?p=1222','img/cpr/fa-o5.webp?p=1222','img/cpr/fa-z2.webp?p=1222','img/cpr/fa-z3.webp?p=1222','img/cpr/fa-b2.webp?p=1222','img/cpr/fa-b3.webp?p=1222','img/cpr/fa-b4.webp?p=1222','img/cpr/fa-b6.webp?p=1222','img/cpr/fa-c1.webp?p=1222','img/cpr/fa-c2.webp?p=1222','img/cpr/fa-c3.webp?p=1222','img/cpr/fa-c6.webp?p=1222','img/cpr/fa-c8.webp?p=1222','img/cpr/fa-c9.webp?p=1222','img/cpr/fa-call.webp?p=1222','img/cpr/fa-d1.webp?p=1222','img/cpr/fa-d2.webp?p=1222','img/cpr/fa-f1.webp?p=1222','img/cpr/fa-f5.webp?p=1222','img/cpr/fa-h1.webp?p=1222','img/cpr/fa-h2.webp?p=1222','img/cpr/fa-h4.webp?p=1222','img/cpr/fa-h5.webp?p=1222','img/cpr/fa-k1.webp?p=1222','img/cpr/fa-k2.webp?p=1222','img/cpr/fa-k3.webp?p=1222','img/cpr/fa-k5.webp?p=1222','img/cpr/fa-legs.webp?p=1222','img/cpr/fa-o3.webp?p=1222','img/cpr/fa-o4.webp?p=1222','img/cpr/fa-rec.webp?p=1222','img/cpr/fa-s2.webp?p=1222','img/cpr/fa-s3.webp?p=1222','img/cpr/fa-u1.webp?p=1222','img/cpr/fa-u2.webp?p=1222','img/cpr/fa-u3.webp?p=1222','img/cpr/fa-u4.webp?p=1222','img/cpr/fa-z1.webp?p=1222','img/cpr/step4f-sprite.webp','img/cpr/step4f.webp'
];

self.addEventListener('install', event => {
  event.waitUntil(
    caches.open(CACHE_NAME).then(cache => cache.addAll(urlsToCache.map(u => new Request(u, { cache: 'reload' })))).catch(() => {})
  );
  // Adopt a new build promptly so a device can't get stuck on a stale shell. This is
  // SAFE now: the page no longer reloads on controllerchange (that earlier reload loop
  // was removed), so skipWaiting takes over without reloading or killing the socket.
  self.skipWaiting();
});

self.addEventListener('activate', event => {
  event.waitUntil((async () => {
    // Purge ALL other caches on this (shared) origin â including any left by
    // sibling org projects â so nothing stale or foreign can be served.
    const keys = await caches.keys();
    await Promise.all(keys.filter(k => k !== CACHE_NAME && k !== EVD_CACHE).map(k => caches.delete(k)));   // v461: keep the event-alert memory
    await self.clients.claim();
  })());
});

// Lightweight instrumentation â the ?diag panel queries this ('swstats') so a real
// device can PROVE whether this SW ever intercepts a Firebase request (it must not).
let SW_STATS = { total: 0, fbBypassed: 0, handled: 0 };

self.addEventListener('fetch', event => {
  const req = event.request;
  const u = req.url;
  SW_STATS.total++;

  // âââ #1 FIRST-LINE FIREBASE / GOOGLE BYPASS (root-cause fix) âââââââââââââââââââ
  // ANY request to a Firebase / Google backend endpoint, or any RTDB transport path,
  // goes STRAIGHT to the network. The SW must NEVER intercept, cache, delay, or
  // respondWith the Realtime-DB handshake / long-poll (/.lp) / websocket negotiation
  // (/.ws) / .info, or the auth-token calls (identitytoolkit / securetoken). This is
  // checked FIRST and synchronously (no URL parsing) so the handler returns with
  // minimal work. Symptom it fixes: installed-PWA Android hung on "connecting" â raw
  // socket + auth OK, but the SDK session never completed while the SW was active
  // (works in incognito with no SW). Do NOT weaken this.
  if (
    u.indexOf('firebaseio.com') !== -1 ||
    u.indexOf('firebasedatabase.app') !== -1 ||
    u.indexOf('firebaseapp.com') !== -1 ||
    u.indexOf('googleapis.com') !== -1 ||            // identitytoolkit / securetoken / fcm token
    u.indexOf('google.com') !== -1 ||                // apis/accounts.google.com auth
    u.indexOf('gstatic.com') !== -1 ||               // the Firebase SDK bundles
    u.indexOf('/.lp') !== -1 || u.indexOf('/.ws') !== -1 || u.indexOf('/.info') !== -1
  ) {
    SW_STATS.fbBypassed++;
    return; // no respondWith â browser makes the request natively, fully untouched
  }

  if (req.method !== 'GET') return;

  // Belt-and-braces: any OTHER cross-origin request (map tiles, OSRM, fonts) also
  // goes straight to the network, untouched by the SW.
  let url;
  try { url = new URL(u); } catch (e) { return; }
  if (url.origin !== self.location.origin) return;

  // ESCAPE HATCH: never touch the reset page or any ?nosw / ?fresh request. Let
  // them go straight to the network so this SW can never trap a user who is
  // trying to force the latest build. (reset.html is also never cached.)
  if (/(^|\/)(reset|rtdb-test)\.html$/.test(url.pathname) || /(^|\/)(version|councils)\.json$/.test(url.pathname) || /[?&](nosw|fresh)\b/i.test(url.search)) {
    return; // straight to network (version.json must stay fresh for the auto-update check, councils.json so that a council that left is gone at once)
  }

  // Navigation requests: network-first, fall back to cached app shell.
  if (req.mode === 'navigate') {
    SW_STATS.handled++;
    event.respondWith(
      fetch(new Request(req, { cache: 'reload' }))   // bypass the HTTP/WebView cache so a new build is always fetched fresh
        .then(res => {
          const copy = res.clone();
          caches.open(CACHE_NAME).then(c => c.put(req, copy)).catch(() => {});
          return res;
        })
        .catch(() => caches.match(req).then(r => r || caches.match('shomer.html')))
    );
    return;
  }

  // Same-origin assets: cache-first, then network (offline-friendly).
  SW_STATS.handled++;
  event.respondWith(
    caches.match(req).then(cached => cached || fetch(req).then(res => {
      const copy = res.clone();
      caches.open(CACHE_NAME).then(c => c.put(req, copy)).catch(() => {});
      return res;
    }).catch(() => cached))
  );
});

// Allow the page to tell the SW to activate immediately after an update,
// and to ASK which version is actually controlling the page (so the diagnostic
// panel can show "are we on the latest build, or a stale cached SW?").
self.addEventListener('message', event => {
  if (event.data === 'skipWaiting') self.skipWaiting();
  if (event.data === 'version' && event.ports && event.ports[0]) {
    event.ports[0].postMessage(SW_VERSION);
  }
  // Diagnostics: report fetch stats so ?diag can PROVE the SW never intercepted a
  // Firebase request (fbBypassed should be > 0 and NONE handled/cached).
  if (event.data === 'swstats' && event.ports && event.ports[0]) {
    event.ports[0].postMessage(JSON.stringify(SW_STATS));
  }
});

/* v461 (Dave, 10 Dec): an EVENT push (data.ev) is shown once per real version - never the same
   one twice, also after a restart (state kept in its own small cache, ids + hashes only).
   SOS and every other push pass untouched. */
try { importScripts('ev-dedupe.js?v=461'); } catch (e) {}
const EVD_CACHE = 'shomer-evdedupe';
async function evSwGate(d, n) {
  if (!d || !d.ev || !self.EvDedupe) return { show: true };
  const mem = {};
  try { const c = await caches.open(EVD_CACHE); const r = await c.match('ev-state'); if (r) mem[self.EvDedupe.KEY] = await r.text(); } catch (e) {}
  const D = self.EvDedupe.create({ get: k => (k in mem ? mem[k] : null), set: (k, v) => { mem[k] = v; } });
  const res = D.decide('push:' + d.ev, d.evh ? String(d.evh) : { type: d.type || '', status: d.status || '', sum: (n && n.body) || d.body || '', area: d.area || '' });
  try { const c = await caches.open(EVD_CACHE); await c.put('ev-state', new Response(mem[self.EvDedupe.KEY] || '{}')); } catch (e) {}
  return res;
}

// Push notification handler (for SOS / emergency alerts)
self.addEventListener('push', event => {
  let data = {};
  try { data = event.data ? event.data.json() : {}; } catch (e) { data = {}; }
  /* v468: an FCM push carries its text in data.notification (and its tag in data.data); this
     handler read only top-level fields, so every SOS push showed the generic line - and that
     fallback title was double-encoded and showed as garbage characters. */
  const fn = (data && data.notification) || {}, fd = (data && data.data) || {};
  const title = data.title || fn.title || '🚨 SH✡MER Emergency Alert';
  if (!data.tag && fd.tag) data.tag = fd.tag;
  const options = {
    body: data.body || fn.body || 'Immediate help needed nearby. Tap to open map.',
    icon: 'logo-192.png',
    badge: 'logo-192.png',
    vibrate: [200, 100, 200],
    tag: (data.ev && self.EvDedupe) ? self.EvDedupe.tag(data.ev) : (data.tag || 'shomer-emergency'),   // v461: one stable tag per event
    requireInteraction: true,
    actions: [
      { action: 'open-map', title: 'Open Map' },
      { action: 'call-100', title: 'Call 100' }
    ]
  };

  event.waitUntil(evSwGate(data, data).then(g => g.show ? self.registration.showNotification(title, options) : null));
});

self.addEventListener('notificationclick', event => {
  /* v337: "Stop - I'm OK" / "Cancel - I'm OK" on the SOS notification. Tell the open app; if it is closed,
     open it with ?sosstop=1 so it stops the SOS as soon as it has restored it. */
  if (event.action === 'sos-stop') {
    event.notification.close();
    event.waitUntil(clients.matchAll({ type: 'window', includeUncontrolled: true }).then(function (wins) {
      for (const w of wins) { try { w.postMessage({ type: 'shomer-sos-stop' }); } catch (e) {} }
      if (wins.length && 'focus' in wins[0]) return wins[0].focus();
      return clients.openWindow('shomer.html?sosstop=1');
    }));
    return;
  }
  event.notification.close();
  if (event.action === 'call-100') {
    clients.openWindow('tel:100');
  } else {
    clients.openWindow('shomer.html');
  }
});


// Allow the page to activate a new SW immediately (used by forceFreshReload).
self.addEventListener('message', function(e){
  if(e.data && e.data.type === 'SKIP_WAITING'){ self.skipWaiting(); }
});
