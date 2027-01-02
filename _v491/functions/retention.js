/* SH✡MER privacy retention (NOT DEPLOYED, needs Dave's OK). Deploy notes are kept outside the public repository.
   Policy (CLAUDE.md, 2026-10-28): nothing is kept longer than 90 days.
   1. Closed person alerts (palerts, status 'resolved') whose close time is older than 90 days are
      deleted, with their private owner record dashown/<id>. Close time = resolvedTs, or the alert
      time ts for old alerts that never got a resolvedTs.
   2. AED records written before the ownership change still carry the creator's account id in `by`.
      The id is moved to the private dashown/aed_<id> record and removed from the shared record.
   Open (active) alerts are never touched.
   3./4. Rate stamps, public feed rows, last SOS records, positions, pings, events, invites (audit 1210/1212). */
const DAY = 24 * 60 * 60 * 1000;
const KEEP = 90 * DAY;

async function runRetention(db, now = Date.now()) {
  const out = {palertsDeleted: 0, aedsStripped: 0};
  const updates = {};
  const pa = (await db.ref('palerts').get()).val() || {};
  Object.keys(pa).forEach((id) => {
    const a = pa[id];
    if (!a || a.status !== 'resolved') return;
    const closed = typeof a.resolvedTs === 'number' ? a.resolvedTs : (typeof a.ts === 'number' ? a.ts : 0);
    if (now - closed <= KEEP) return;
    updates['palerts/' + id] = null;
    updates['dashown/' + id] = null;
    out.palertsDeleted++;
  });
  const aeds = (await db.ref('aeds').get()).val() || {};
  Object.keys(aeds).forEach((id) => {
    const a = aeds[id];
    if (!a || typeof a.by !== 'string' || !a.by) return;
    updates['dashown/aed_' + id] = a.by;
    updates['aeds/' + id + '/by'] = null;
    out.aedsStripped++;
  });
  // 3. audit 1210: per-account rate stamps (rl/<uid>) untouched for 90 days are removed.
  const rl = (await db.ref('rl').get()).val() || {};
  out.rlDeleted = 0;
  Object.keys(rl).forEach((uid) => {
    const latest = JSON.stringify(rl[uid] || {}).match(/[0-9]{12,}/g);
    const last = latest ? Math.max.apply(null, latest.map(Number)) : 0;
    if (now - last <= KEEP) return;
    updates['rl/' + uid] = null;
    out.rlDeleted++;
  });
  // 4. audit 1212: the rest of the 2 / 90-day policy, server-side, so it no longer depends on
  //    users opening the app. Public feed rows (backstop for the in-app purge), last SOS records
  //    and live positions, pings, private event records and expired invites / inbox notes.
  const old = (ts) => typeof ts !== 'number' || now - ts > KEEP;
  // scale 1214: read the feed in pages of 5,000 rows ordered by ts. One whole-tree read grows with
  // daily users x 90 days and fails past the database's single-read size limit.
  const feed = await readPaged(db.ref('dashfeed'), 5000);
  out.feedDeleted = 0;
  Object.keys(feed).forEach((id) => {
    const r = feed[id];
    if (!r || typeof r !== 'object') return;
    const marker = typeof r.status === 'string' && r.status.indexOf('d1:') === 0;
    const session = r.type === 'presence' && !marker;
    if (r.by != null || old(r.ts) || (session && now - r.ts > 2 * DAY)) { updates['dashfeed/' + id] = null; out.feedDeleted++; }
  });
  out.sosDeleted = 0; out.presenceDeleted = 0; out.eventsDeleted = 0; out.pingsDeleted = 0; out.invitesDeleted = 0;
  const sos = (await db.ref('sos').get()).val() || {};
  Object.keys(sos).forEach((uid) => { const r = sos[uid]; if (r && old(r.resolvedTs || r.ts)) { updates['sos/' + uid] = null; out.sosDeleted++; } });
  const pres = (await db.ref('presence').get()).val() || {};
  Object.keys(pres).forEach((uid) => { const r = pres[uid]; if (r && old(r.ts)) { updates['presence/' + uid] = null; out.presenceDeleted++; } });
  const ev = (await db.ref('events').get()).val() || {};
  Object.keys(ev).forEach((id) => { const r = ev[id]; if (r && old(r.ts)) { updates['events/' + id] = null; out.eventsDeleted++; } });
  const ping = (await db.ref('ping').get()).val() || {};
  Object.keys(ping).forEach((to) => Object.keys(ping[to] || {}).forEach((from) => {
    const r = ping[to][from]; if (r && old(r.ts)) { updates['ping/' + to + '/' + from] = null; out.pingsDeleted++; }
  }));
  // Live SOS / salt / pair-signal channels (sos_, salt_, rp_, rs_) keep their last state: they are
  // overwritten on use and cleared on resolve. Everything else (invite links, inbox notes,
  // stand-down requests) goes after 90 days.
  const inv = (await db.ref('invites').get()).val() || {};
  Object.keys(inv).forEach((k) => {
    if (/^(sos|salt|rp|rs)_/.test(k)) return;
    const r = inv[k]; if (r && old(r.ts)) { updates['invites/' + k] = null; out.invitesDeleted++; }
  });
  if (Object.keys(updates).length) await db.ref().update(updates);
  return out;
}

/* Pages through a path ordered by child 'ts' (indexed in the rules). Rows without a numeric ts sort
   first in Firebase order and arrive in the first page. Falls back to one read where the reference
   has no query support (old SDKs, simple fakes). */
async function readPaged(ref, size) {
  if (typeof ref.orderByChild !== 'function') return (await ref.get()).val() || {};
  const out = {};
  let startTs = null, startKey = null;
  for (let guard = 0; guard < 100000; guard++) {
    let q = ref.orderByChild('ts');
    if (startKey !== null) q = q.startAt(startTs, startKey);
    const snap = await q.limitToFirst(size + 1).get();
    let n = 0, fresh = 0, lastKey = null, lastTs = null;
    snap.forEach((c) => {   // forEach keeps query order; val() does not promise it
      const v = c.val(); n++;
      if (!(c.key in out)) { out[c.key] = v; fresh++; }
      lastKey = c.key; lastTs = v && v.ts !== undefined ? v.ts : null;
    });
    if (n <= size || !fresh) break;
    startTs = lastTs; startKey = lastKey;
  }
  return out;
}

module.exports = {runRetention, KEEP, readPaged};
