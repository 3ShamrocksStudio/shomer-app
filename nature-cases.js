/* © 2026 3Shamrocks Studio (Dave Markovich). All rights reserved.
   SH✡MER Nature: case lifecycle and metrics for the Nature dashboard view.
   Pure functions, no I/O, no DOM. Used by dashboard.html (Nature view) and the tests.
   Lifecycle: reported (store code 'open') -> en route ('enroute') -> handled -> closed with an outcome.
   Privacy (CLAUDE.md, 2026-10-28): a case carries type, layer, time, a location rounded to
   ~1 km, documentation flags and its status trail. Never a name, an account id or a precise point. */
(function (root, factory) {
  var api = factory();
  if (typeof module === 'object' && module.exports) module.exports = api;
  else root.NatureCases = api;
})(typeof self !== 'undefined' ? self : this, function () {
  'use strict';

  var STATUSES = ['open', 'enroute', 'handled', 'closed'];
  var RANK = { open: 0, enroute: 1, handled: 2, closed: 3 };
  /* How a case ended. Codes only; the dashboard holds the words (HE / AR / EN). */
  var OUTCOMES = ['animal_rescued', 'animal_vet', 'waste_removed', 'source_stopped',
    'fire_out', 'enforcement', 'no_finding', 'duplicate'];
  var TYPES = ['dumping', 'reserve_hazard', 'pollution', 'animal_injured', 'animal_abuse', 'wildfire'];

  function statusOf(state) {
    var s = state && state.status;
    return RANK.hasOwnProperty(s) ? s : 'open';
  }

  /* Can a case move from -> to? One step forward at a time, never skipped (Dave, 14 Dec 2026:
     "users cannot skip steps in event handling"). Closing needs an outcome. The one early close is a
     duplicate or a report with nothing found, and only with a written reason: the stages it passes
     are written to the trail as "not relevant" with that reason, so nothing is skipped silently.
     Reopening a closed case goes back to 'open', also only with a written reason. */
  var EARLY = ['duplicate', 'no_finding'], MIN_REASON = 10;
  function canMove(from, to, outcome, note) {
    from = RANK.hasOwnProperty(from) ? from : 'open';
    if (!RANK.hasOwnProperty(to)) return false;
    if (to === 'open') return from === 'closed' && String(note == null ? '' : note).trim().length >= MIN_REASON;   /* reopening needs a reason too */
    if (RANK[to] <= RANK[from]) return false;
    if (to === 'closed' && OUTCOMES.indexOf(outcome) < 0) return false;
    if (to === 'closed' && EARLY.indexOf(outcome) >= 0 && String(note == null ? '' : note).trim().length < MIN_REASON) return false;   /* a duplicate or nothing found always says why */
    if (RANK[to] === RANK[from] + 1) return true;
    return to === 'closed' && EARLY.indexOf(outcome) >= 0 && String(note == null ? '' : note).trim().length >= MIN_REASON;
  }

  /* Returns the new state, or null when the move is not allowed. The trail keeps every step. */
  function step(state, to, opts) {
    var o = opts || {};
    var from = statusOf(state);
    if (!canMove(from, to, o.outcome, o.note)) return null;
    var prev = state || {};
    var log = (Array.isArray(prev.log) ? prev.log : []).slice(-195);   /* the full trail of any real case fits */
    var ts = typeof o.ts === 'number' ? o.ts : Date.now();
    var note = String(o.note == null ? '' : o.note).slice(0, 300);
    for (var r = RANK[from] + 1; r < RANK[to]; r++) log.push({ ts: ts, st: STATUSES[r], na: true, note: note });
    log.push({ ts: ts, st: to, note: note, outcome: to === 'closed' ? o.outcome : undefined });
    return {
      status: to,
      note: to === 'closed' || note ? note : (prev.note || ''),
      outcome: to === 'closed' ? o.outcome : (to === 'open' ? undefined : prev.outcome),
      at: ts,
      log: log,
      resp: prev.resp
    };
  }

  /* Minutes from the report to the first time it was handled. An early close (duplicate / nothing found) was never
     handled, so it gives null and stays out of the median.
     null while it is still open or on its way. */
  function handleMinutes(reportTs, state) {
    var log = (state && Array.isArray(state.log)) ? state.log : [];
    for (var k = log.length - 1; k >= 0; k--) { if (log[k] && log[k].st === 'open') { if (typeof log[k].ts === 'number') reportTs = log[k].ts; log = log.slice(k + 1); break; } }   /* after a reopen, only the new round counts, from the reopen time */
    if (log.some(function (x) { return x && x.na; })) return null;
    for (var i = 0; i < log.length; i++) {
      if (log[i] && !log[i].na && (log[i].st === 'handled' || log[i].st === 'closed') && typeof log[i].ts === 'number') {
        return Math.max(0, Math.round((log[i].ts - reportTs) / 60000));
      }
    }
    return null;
  }

  function median(a) {
    if (!a.length) return null;
    var s = a.slice().sort(function (x, y) { return x - y; }), m = s.length >> 1;
    return s.length % 2 ? s[m] : Math.round((s[m - 1] + s[m]) / 2);
  }

  /* cases: [{id, type, ts, photo?, note?, state}]  ->  numbers for the KPI strip */
  function metrics(cases, opts) {
    var o = opts || {}, now = typeof o.now === 'number' ? o.now : Date.now();
    var since = now - (o.days || 30) * 864e5;
    var m = { total: 0, open: 0, enroute: 0, handled: 0, closed: 0, closedInPeriod: 0,
      medianHandleMin: null, documented: 0, documentedPct: null, byType: {} };
    var mins = [];
    (cases || []).forEach(function (c) {
      if (!c || typeof c.ts !== 'number') return;
      m.total++;
      var st = statusOf(c.state);
      m[st]++;
      m.byType[c.type] = (m.byType[c.type] || 0) + 1;
      if (c.photo || c.note) m.documented++;
      if (st === 'closed' && c.state && typeof c.state.at === 'number' && c.state.at >= since) m.closedInPeriod++;
      var h = handleMinutes(c.ts, c.state);
      if (h != null && c.ts >= since) mins.push(h);
    });
    m.medianHandleMin = median(mins);
    m.documentedPct = m.total ? Math.round(m.documented / m.total * 100) : null;
    return m;
  }

  /* Location shown on the dashboard: ~1 km (2 decimals), same as the public feed. */
  function coarse(lat, lng) {
    if (typeof lat !== 'number' || typeof lng !== 'number' || isNaN(lat) || isNaN(lng)) return null;
    return { lat: Math.round(lat * 100) / 100, lng: Math.round(lng * 100) / 100 };
  }

  function km(a, b, c, d) {
    var R = 6371, r = Math.PI / 180, x = (c - a) * r, y = (d - b) * r;
    var h = Math.sin(x / 2) * Math.sin(x / 2) + Math.cos(a * r) * Math.cos(c * r) * Math.sin(y / 2) * Math.sin(y / 2);
    return 2 * R * Math.asin(Math.min(1, Math.sqrt(h)));
  }
  /* The org's named field area nearest to the point (within its radius), or null. */
  function areaOf(lat, lng, areas) {
    var best = null, bd = Infinity;
    (areas || []).forEach(function (a) {
      var d = km(lat, lng, a.lat, a.lng);
      if (d <= (a.r || 5) && d < bd) { bd = d; best = a; }
    });
    return best ? best.id : null;
  }

  /* What the reporter sees about their own report: received, or handled. Nothing else. */
  function reporterStatus(status) {
    return (status === 'handled' || status === 'closed') ? 'handled' : 'received';
  }

  function filter(cases, f) {
    f = f || {};
    return (cases || []).filter(function (c) {
      if (f.type && f.type !== 'all' && c.type !== f.type) return false;
      if (f.area && f.area !== 'all' && c.area !== f.area) return false;
      if (f.status && f.status !== 'all') {
        var st = statusOf(c.state);
        if (f.status === 'active' ? (st === 'handled' || st === 'closed') : st !== f.status) return false;
      }
      return true;
    });
  }

  /* Nature cases from the public dashboard feed (dashfeed rows keyed by id). Pure: the caller passes
     layerOf (ShomerRouting.feedLayer) so the layer rule stays in one place. Only rows in the Nature
     layer ('nature' or 'both'), never presence rows, never older than opts.days (default 90), and
     inside the org's scope: its named areas when it has any, else within opts.km of opts.center.
     Location is rounded to ~1 km again here, whatever the row carries. */
  function fromFeed(rows, layerOf, opts) {
    var o = opts || {}, now = typeof o.now === 'number' ? o.now : Date.now();
    var since = now - (o.days || 90) * 864e5, out = [];
    var areas = Array.isArray(o.areas) ? o.areas.filter(function (a) { return a && typeof a.lat === 'number' && typeof a.lng === 'number'; }) : [];
    var ctr = o.center && typeof o.center.lat === 'number' && typeof o.center.lng === 'number' ? o.center : null;
    Object.keys(rows || {}).forEach(function (id) {
      var r = rows[id];
      if (!r || typeof r !== 'object' || r.type === 'presence' || typeof r.ts !== 'number' || r.ts < since || r.ts > now + 6e5) return;
      var l = layerOf ? layerOf(r) : r.layer;
      if (l !== 'nature' && l !== 'both') return;
      var p = coarse(+r.lat, +r.lng); if (!p) return;
      if (areas.length) { if (!areaOf(p.lat, p.lng, areas)) return; }
      else if (ctr) { if (km(p.lat, p.lng, ctr.lat, ctr.lng) > (o.km || 18)) return; }
      else return;
      out.push({ id: String(id), type: String(r.type), ts: r.ts, lat: p.lat, lng: p.lng, layer: l, ended: r.status === 'resolved' });
    });
    return out.sort(function (a, b) { return b.ts - a.ts; });
  }

  /* CSV cell: quotes, and a leading ' so a spreadsheet never runs text as a formula. */
  function csvCell(v) {
    var s = v == null ? '' : String(v);
    if (/^[=+\-@\t\r]/.test(s)) s = "'" + s;
    return /[",\n\r]/.test(s) ? '"' + s.replace(/"/g, '""') + '"' : s;
  }
  function toCSV(header, rows) {
    return [header].concat(rows || []).map(function (r) { return r.map(csvCell).join(','); }).join('\r\n');
  }

  return {
    STATUSES: STATUSES.slice(), OUTCOMES: OUTCOMES.slice(), EARLY: EARLY.slice(), MIN_REASON: MIN_REASON, TYPES: TYPES.slice(),
    statusOf: statusOf, canMove: canMove, step: step, handleMinutes: handleMinutes,
    metrics: metrics, coarse: coarse, areaOf: areaOf, reporterStatus: reporterStatus,
    filter: filter, toCSV: toCSV, csvCell: csvCell, median: median, fromFeed: fromFeed, km: km
  };
});
