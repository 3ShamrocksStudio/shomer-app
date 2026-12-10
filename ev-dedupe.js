/* SH✡MER · event alert dedupe (v461, Dave 10 Dec: "the same Kfar Ruth update keeps popping up").
   One rule for every event notification (in-app ping, native local notification, web push):
   - notify only when the event is NEW to this device, or its CONTENT really changed
     (type, status, severity, description, area, resolved). Timestamps, votes, refreshes and the
     key order a server sends do NOT count: the hash is taken over a canonical (sorted-key) copy.
   - never the same version twice, across app restarts (localStorage, memory fallback).
   - an event the user opened, swiped away or dismissed is acknowledged at that version.
   - more than 3 real updates in 30 minutes collapse into ONE "several updates" notification.
   - one stable tag per event ('evnear_<id>'), so a new version replaces the old one.
   Works in the page (window.EvDedupe), a service worker (self.EvDedupe) and node (tests).
   Stores only event ids + hashes + times on this device. © 2026 3Shamrocks Studio (Dave Markovich). All rights reserved. */
(function (root) {
  'use strict';
  var KEY = 'shomer_ev_alerts1', WIN = 30 * 60000, BURST = 3, MAX = 300;

  function canon(v) {
    if (v === null || v === undefined) return '';
    if (typeof v !== 'object') return String(v);
    if (Array.isArray(v)) return '[' + v.map(canon).join(',') + ']';
    return '{' + Object.keys(v).sort().map(function (k) { return k + ':' + canon(v[k]); }).join(',') + '}';
  }
  function djb(s) { var h = 5381; for (var i = 0; i < s.length; i++) h = ((h * 33) ^ s.charCodeAt(i)) >>> 0; return h.toString(36); }
  /* content only - what a reader would call "a new update" */
  function hash(e) {
    e = e || {};
    var st = String(e.status || '');
    return djb(canon({
      t: e.type || e.cat || '',
      s: st,
      v: e.severity != null ? e.severity : (e.sev != null ? e.sev : ''),
      d: e.sum != null ? e.sum : (e.desc != null ? e.desc : (e.description != null ? e.description : (e.note || ''))),
      a: e.area || '',
      r: !!(e.resolved || e.closed || /closed|resolved/i.test(st))
    }));
  }
  function tag(id) { return 'evnear_' + String(id); }
  /* stable native notification id per event (LocalNotifications needs a number) */
  function nid(id) { var h = 0, s = String(id); for (var i = 0; i < s.length; i++) h = (h * 31 + s.charCodeAt(i)) >>> 0; return 3000000 + (h % 1000000); }

  function memStore() { var m = {}; return { get: function (k) { return Object.prototype.hasOwnProperty.call(m, k) ? m[k] : null; }, set: function (k, v) { m[k] = v; } }; }
  function lsStore() {
    var mem = memStore();
    return {
      get: function (k) { try { var v = root.localStorage.getItem(k); if (v != null) return v; } catch (e) {} return mem.get(k); },
      set: function (k, v) { mem.set(k, v); try { root.localStorage.setItem(k, v); } catch (e) {} }
    };
  }

  function create(store) {
    store = store || lsStore();
    var S = null;
    function load() { if (S) return S; try { S = JSON.parse(store.get(KEY) || 'null'); } catch (e) { S = null; } if (!S || typeof S !== 'object') S = {}; return S; }
    function save() {
      var ks = Object.keys(S);
      if (ks.length > MAX) { ks.sort(function (a, b) { return (S[a].at || 0) - (S[b].at || 0); }); ks.slice(0, ks.length - MAX).forEach(function (k) { delete S[k]; }); }
      try { store.set(KEY, JSON.stringify(S)); } catch (e) {}
    }
    /* decide(id, event|hashString, now) -> {show, upd, collapsed, count, tag, nid, h} */
    function decide(id, e, now) {
      load(); now = now || Date.now(); id = String(id);
      var h = typeof e === 'string' ? e : hash(e), r = S[id];
      var out = { show: false, upd: false, collapsed: false, count: 0, tag: tag(id), nid: nid(id), h: h };
      if (r && r.h === h) return out;                       /* same version: shown, opened or dismissed already */
      if (!r) { S[id] = { h: h, at: now, u: [] }; save(); out.show = true; return out; }
      var u = (r.u || []).filter(function (t) { return now - t < WIN; }); u.push(now);
      r.h = h; r.at = now; r.u = u; out.upd = true; out.count = u.length;
      if (u.length <= BURST) out.show = true;
      else if (!r.c || now - r.c >= WIN) { r.c = now; out.show = true; out.collapsed = true; }   /* one "several updates" per 30 min */
      save(); return out;
    }
    /* the user saw this version some other way (opened the card, swiped / dismissed the notification) */
    function ack(id, e, now) { load(); id = String(id); var h = typeof e === 'string' ? e : hash(e), r = S[id];
      if (r) { r.h = h; r.at = now || Date.now(); } else S[id] = { h: h, at: now || Date.now(), u: [] }; save(); }
    /* take a version silently (first run after an upgrade: never re-announce what was announced before) */
    function prime(id, e, now) { load(); id = String(id); if (!S[id]) { S[id] = { h: typeof e === 'string' ? e : hash(e), at: now || Date.now(), u: [] }; save(); } }
    function known(id) { load(); return !!S[String(id)]; }
    function size() { return Object.keys(load()).length; }
    return { decide: decide, ack: ack, prime: prime, known: known, size: size };
  }

  var ONE = null;
  function shared() { return ONE || (ONE = create()); }   /* one store per page, so two callers never overwrite each other */
  var API = { hash: hash, canon: canon, tag: tag, nid: nid, create: create, shared: shared, memStore: memStore, KEY: KEY, WIN: WIN, BURST: BURST };
  if (typeof module !== 'undefined' && module.exports) module.exports = API;
  if (root) root.EvDedupe = API;
})(typeof window !== 'undefined' ? window : (typeof self !== 'undefined' ? self : (typeof globalThis !== 'undefined' ? globalThis : this)));
