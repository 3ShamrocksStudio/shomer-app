// SH✡MER Command: what one board may see of the network feed.
// © 2026 3Shamrocks Studio (Dave Markovich). All rights reserved.
// Pure code, no network, so it can be tested on its own (test.mjs).
export const KEEP = 90 * 864e5 + 36e5; const ONLINE = 15e4;

export function km(aLat, aLng, bLat, bLng) {
  const r = (x) => x * Math.PI / 180, dLat = r(bLat - aLat), dLng = r(bLng - aLng);
  const h = Math.sin(dLat / 2) ** 2 + Math.cos(r(aLat)) * Math.cos(r(bLat)) * Math.sin(dLng / 2) ** 2;
  return 12742 * Math.asin(Math.sqrt(h));
}
const isPresence = (e) => e.type === 'presence';
const realPresence = (e) => /^(v2$|v2:|d1:)/.test(String(e.status || ''));
const IL = new Intl.DateTimeFormat('en-CA', { timeZone: 'Asia/Jerusalem', year: 'numeric', month: '2-digit', day: '2-digit' }), hours = new Map();
// A day in Israel, worked out once per hour of the calendar: formatting every row made a large list slow.
export function ilDay(ts) { const h = Math.floor(ts / 36e5); let d = hours.get(h); if (!d) { if (hours.size > 5000) hours.clear(); hours.set(h, d = IL.format(new Date(h * 36e5))); } return d; }

// The area comes ONLY from app_metadata, which a client can't edit. user_metadata is theirs to change.
export function areaOf(user, now = Date.now()) {
  const am = (user && user.app_metadata) || {}, c = am.command;
  if (am.approved !== true) return { error: 'not_approved' };
  if (!c) return { error: 'no_area' };
  if (c.until != null && !(Date.parse(c.until) > now)) return { error: 'ended' };
  if (c.all === true) return { all: true };
  const ok = (x, max) => typeof x === 'number' && isFinite(x) && Math.abs(x) <= max;
  if (!ok(c.lat, 90) || !ok(c.lng, 180)) return { error: 'bad_area' };
  return { lat: c.lat, lng: c.lng, km: ok(c.km, 18) && c.km > 0 ? c.km : 18, ...(typeof c.id === 'string' && /^[a-z0-9-]{2,40}$/.test(c.id) ? { id: c.id } : {}) };
}

// Inside the area: SOS and reports as they are, and the devices of today. Everything else is only counted, by day:
// days[day] = [inside and not sent as a row, outside only, outside and also inside], ev[day] = [inside and not sent, outside], on = online outside only.
const EDGE = 0.8; // a call's place is rounded, so its point can fall up to 0.75 km outside while the person is inside. Better one call too many than one nobody sees
export function forArea(feed, area, now = Date.now()) {
  const rows = {}, days = {}, ev = {}, today = ilDay(now), inn = {}, out = {}, sent = {}, onIn = new Set(), onOut = new Set();
  const add = (o, d, t) => (o[d] ||= new Set()).add(t), evDay = (ts, i) => { (ev[ilDay(ts)] ||= [0, 0])[i]++; };
  for (const [id, e] of Object.entries(feed || {})) {
    if (!e || typeof e.lat !== 'number' || typeof e.lng !== 'number' || typeof e.ts !== 'number' || now - e.ts > KEEP || e.ts > now + 864e5) continue;   // a broken time can't take the whole list down
    const pres = isPresence(e); if (pres && !realPresence(e)) continue;
    const far = area.all ? 0 : km(area.lat, area.lng, e.lat, e.lng) - area.km, inside = far <= (pres ? 0 : EDGE);
    if (!pres) { if (inside && now - e.ts <= 31 * 864e5) rows[id] = far > 0 ? { ...pick(e), far: 1 } : pick(e); else evDay(e.ts, inside ? 0 : 1); continue; }
    const daily = String(e.status).match(/^d1:[0-9a-f]+:(\d{4}-\d{2}-\d{2})$/), day = daily ? daily[1] : ilDay(e.ts), tag = tagOf(e, id), on = !daily && now - e.ts <= ONLINE;
    if (on) (inside ? onIn : onOut).add(tag);
    if (!inside) { add(out, day, tag); continue; }
    add(inn, day, tag); if (day === today || now - e.ts <= 21e5) { rows[id] = pick(e); add(sent, day, tag); }
  }
  for (const d of new Set([...Object.keys(inn), ...Object.keys(out)])) {
    const i = inn[d] || new Set(), o = [...(out[d] || [])], both = o.filter((t) => i.has(t)).length;
    days[d] = [i.size - (sent[d] ? sent[d].size : 0), o.length - both, both];
  }
  return { rows, days, ev, on: [...onOut].filter((t) => !onIn.has(t)).length, at: now };
}
const tagOf = (e, id) => (String(e.status || '').match(/^(?:v2|d1):([0-9a-f]{6,})/) || [])[1] || 'row:' + id;
const pick = (e) => ({ type: String(e.type), lat: e.lat, lng: e.lng, ts: e.ts, status: String(e.status || '') });

// The privacy promise the phones keep today (session rows 2 days, everything else 90). Phones can't do it once the feed is closed.
export function expired(feed, now = Date.now()) {
  return Object.entries(feed || {}).filter(([, e]) => e && typeof e === 'object' && (e.by != null || typeof e.ts !== 'number' || now - e.ts > KEEP
    || (isPresence(e) && !String(e.status || '').startsWith('d1:') && now - e.ts > 2 * 864e5 + 36e5))).map(([id]) => id);
}

// ── Exact place (30 Dec 2026) ──
// live = councilsos: points of residents in a live SOS who agreed to ONE council by name. A board gets a point only when
// its own account id is that council, the point is inside its area (or its border, when we hold one), and the SOS is still open.
export const XKEEP = 22 * 36e5; // the resident was promised 24 hours at most, and the sweep runs every hour
const inRing = (x, y, r) => { let on = false; for (let i = 0, j = r.length - 1; i < r.length; j = i++) if ((r[i][1] > y) !== (r[j][1] > y) && x < (r[j][0] - r[i][0]) * (y - r[i][1]) / (r[j][1] - r[i][1]) + r[i][0]) on = !on; return on; };
const shape = (b) => !b || typeof b !== 'object' ? null : b.type === 'Feature' ? shape(b.geometry) : b.type === 'FeatureCollection' ? shape((b.features || [])[0]) : /^(Multi)?Polygon$/.test(b.type) && Array.isArray(b.coordinates) ? b : null;
export function insideBorder(border, lat, lng) { // GeoJSON Polygon or MultiPolygon
  const polys = !border ? [] : border.type === 'Polygon' ? [border.coordinates] : border.type === 'MultiPolygon' ? border.coordinates : [];
  return polys.some((p) => inRing(lng, lat, p[0]) && !p.slice(1).some((h) => inRing(lng, lat, h)));
}
// Floor: what the resident saved (fs, for home or work), and apart from it a guess from the air pressure (fe, give or take fr).
const FS_OK = new RegExp('^(f:@(\\|a:@)?|a:@)$'.replace(/@/g, '[0-9A-Za-z\\u0590-\\u05ff\\u0600-\\u06ff .,\\-/]{1,6}')); // letters, digits, space and . , - / only: no hidden direction marks
const floorOf = (r) => ({ ...(typeof r.fs === 'string' && r.fs.length <= 20 && FS_OK.test(r.fs) && !/[A-Za-z]\.[A-Za-z]/.test(r.fs) ? { fs: r.fs, fk: r.fk === 'work' ? 'work' : 'home' } : {}), ...(Number.isInteger(r.fe) && r.fe >= -9 && r.fe <= 60 && (r.fr === 1 || r.fr === 2) ? { fe: r.fe, fr: r.fr } : {}) });
// A point right at the line stays exact: the phone's own error, 250 m at least and 500 m at most, never flips it between exact and area.
const edgeKm = (r) => Math.min(500, Math.max(250, typeof r.acc === 'number' && r.acc > 0 ? r.acc : 250)) / 1000;
const nearBorder = (b, lat, lng, d) => [0, 45, 90, 135, 180, 225, 270, 315].some((a) => insideBorder(b, lat + d / 111.2 * Math.cos(a * Math.PI / 180), lng + d / (111.2 * Math.cos(lat * Math.PI / 180)) * Math.sin(a * Math.PI / 180)));
export function exactFor(live, feed, area, border, now = Date.now()) {
  const rows = {}, id0 = area && !area.all && area.id; if (!id0) return rows; border = shape(border); // a broken border: the area circle decides
  const num = (v, a, b) => typeof v === 'number' && isFinite(v) && v >= a && v <= b;
  for (const [id, r] of Object.entries(live || {})) {
    if (!r || r.c !== id0 || !num(r.lat, -90, 90) || !num(r.lng, -180, 180) || !num(r.ts, now - XKEEP, now + 6e5)) continue;
    const f = (feed || {})[id]; if (f && f.status !== 'active') continue; // the SOS ended
    if (border ? !insideBorder(border, r.lat, r.lng) && !nearBorder(border, r.lat, r.lng, edgeKm(r)) : km(area.lat, area.lng, r.lat, r.lng) > area.km + edgeKm(r)) continue;
    rows[id] = { type: String((f && f.type) || r.type || 'sos'), lat: r.lat, lng: r.lng, ts: (f && f.ts) || r.t0 || r.ts, status: 'active',
      x: 1, at: r.ts - (num(r.age, 0, 86400) ? r.age * 1000 : 0), ...(num(r.acc, 1, 100000) ? { acc: r.acc } : {}), ...floorOf(r) };
  }
  return rows;
}
// The phone deletes its point when the SOS ends. This removes what a dead phone left behind.
export function expiredExact(live, feed, now = Date.now()) {
  return Object.entries(live || {}).filter(([id, r]) => !r || typeof r.ts !== 'number' || now - r.ts > XKEEP || ((feed || {})[id] && feed[id].status === 'resolved')).map(([id]) => id);
}
