// SH✡MER Command: the only door to the network feed for a signed-in board.
// © 2026 3Shamrocks Studio (Dave Markovich). All rights reserved.
// NOT deployed. The feed has been closed since 30 Dec 2026, 15:06, so this is the only way a board can read it (README.md).
import { createClient } from 'npm:@supabase/supabase-js@2.45.4';
import { areaOf, exactFor, expired, expiredExact, forArea, KEEP } from './filter.mjs';
import { BORDERS } from './borders.mjs';

const ORIGINS = ['https://www.shomer-app.co.il', 'https://shomer-app.co.il']; // the live board answers on www
const FEED = 'https://shomergency-default-rtdb.firebaseio.com/dashfeed.json', EXACT = FEED.replace('dashfeed', 'councilsos');
const base = { 'Access-Control-Allow-Headers': 'authorization, apikey', 'Access-Control-Allow-Methods': 'GET, OPTIONS', 'Vary': 'Origin', 'Cache-Control': 'no-store', 'Content-Type': 'application/json' };

// The door's own reader: one Firebase sign-in, made by this function itself, that the database rules let read this list and
// nothing more. No Google service key exists anywhere. Its token stays in command_reader, a table no account can open, and is
// never logged or returned. Taking its id out of the rules shuts it at once.
class NoReader extends Error {}
const WEB = 'AIzaSyAfevYysNLWMtXluY5lZSM_VY0eyDwZ6KQ'; // the app's public web key, the same one every phone has
const google = (url: string, body: unknown) => fetch(url + '?key=' + WEB, { method: 'POST', signal: AbortSignal.timeout(8000), headers: { 'Content-Type': 'application/json', Referer: ORIGINS[0] + '/' }, body: JSON.stringify(body) });
// Supabase is moving from the old key names to the new ones: take whichever this project has.
const named = (now: string, old: string) => { try { const k = JSON.parse(Deno.env.get(now) || ''); return String(k.default || Object.values(k)[0]); } catch { return Deno.env.get(old) || ''; } };
// Every call to our own server ends after 8 seconds: a board must hear "no" and say so, never wait in silence.
const soon = { global: { fetch: (u: any, o: any = {}) => fetch(u, { ...o, signal: AbortSignal.timeout(8000) }) } };
const store = () => createClient(Deno.env.get('SUPABASE_URL')!, named('SUPABASE_SECRET_KEYS', 'SUPABASE_SERVICE_ROLE_KEY'), { auth: { persistSession: false }, ...soon }).from('command_reader');
let refresh = '', tok = { v: '', exp: 0 }, making: Promise<void> | null = null, wait = 0;
async function load() {
  const { data, error } = await store().select('refresh_token').eq('id', 1).maybeSingle(); if (error) throw new Error('store'); refresh = data?.refresh_token || '';
}
// Runs once in the life of the project: with an empty table, make the reader and keep it. Two at once: the first row wins.
async function setup() {
  await load(); if (refresh) return; if (Date.now() < wait) throw new NoReader(); wait = Date.now() + 6e5;
  const r = await google('https://identitytoolkit.googleapis.com/v1/accounts:signUp', { returnSecureToken: true }); if (!r.ok) throw new NoReader();
  const j = await r.json(); const { error } = await store().insert({ id: 1, uid: j.localId, refresh_token: j.refreshToken });
  if (error && error.code !== '23505') throw new Error('store'); await load();
}
async function token(): Promise<string> {
  if (tok.exp > Date.now() + 60000) return tok.v;
  if (!refresh) await (making ||= setup().finally(() => { making = null; }));
  const r = await google('https://securetoken.googleapis.com/v1/token', { grant_type: 'refresh_token', refresh_token: refresh });
  if (r.status === 400 || r.status === 403) throw new NoReader(); // the reader was removed or switched off at Google
  if (!r.ok) throw new Error('token'); const j = await r.json();
  tok = { v: j.id_token, exp: Date.now() + Number(j.expires_in) * 1000 }; return tok.v;
}

// One read serves every board for 8 seconds (boards ask every 12). Three sizes, so the list can grow: the last 15 minutes each
// time (a phone that got its line back late still shows at once); the last 25 hours once a minute (closed SOS, deleted rows, phones with a slow clock); all 90 days every 15 minutes.
// A long read that fails never holds up an SOS: the short one answers. With no long picture for 2 hours the answer says `short`,
// and the screen shows the calls but no trends.
type Rows = Record<string, Record<string, unknown>>;
let rows: Rows = {}, lastAt = 0, dayAt = 0, fullAt = 0, fullTry = 0, cleaned = 0, knocked = 0, short = false, busy: Promise<void> | null = null; const answers = new Map<string, unknown>();
async function feed(): Promise<Rows> {
  if (Date.now() - lastAt >= 8000) await (busy ||= read().finally(() => { busy = null; })); return rows;
}
async function part(from: number, auth: string, ms: number): Promise<Rows> {
  const r = await fetch(FEED + '?orderBy=%22ts%22&startAt=' + from + auth, { signal: AbortSignal.timeout(ms) });
  if (!r.ok) { if (r.status === 401) tok = { v: '', exp: 0 }; throw new Error('feed'); } // 401 is also what the rules say until they name the reader
  return (await r.json()) || {};
}
const swap = (from: number, fresh: Rows) => { for (const k in rows) if (!(Number(rows[k].ts) < from)) delete rows[k]; Object.assign(rows, fresh); };
async function read(): Promise<void> {
  const auth = '&auth=' + await token(), now = Date.now(), win = now - KEEP;
  const wantFull = now - fullAt > 9e5 && now - fullTry > 6e4, day = now - 9e7, wantDay = now - dayAt > 6e4 || now - lastAt > 12e4;
  const full = wantFull ? (fullTry = now, part(win, auth, 6000).catch(() => null)) : null;
  const near = await part(wantDay ? day : lastAt - 9e5, auth, 6000), all = await full;
  if (all && Object.keys(all).length) { rows = all; fullAt = now; }
  short = now - fullAt > 72e5; if (short && !Object.keys(near).length) throw new Error('empty'); // nothing at all: say so, never "all quiet"
  if (wantDay) { swap(day, near); dayAt = now; } else Object.assign(rows, near);
  lastAt = now; answers.clear();
  if (fullAt && now - cleaned > 36e5) { cleaned = now; later(Deno.env.get('COMMAND_CLEAN') === 'on' ? clean(auth, win) : count(auth, win)); }
}
async function knock() {
  if (Date.now() - knocked < 36e5) return; knocked = Date.now();
  const { data } = await store().update({ cleaned: new Date().toISOString() }).eq('id', 1).lt('cleaned', new Date(Date.now() - 72e6).toISOString()).select('id');
  if (data?.length) { cleaned = 0; lastAt = Math.min(lastAt, Date.now() - 8000); await feed(); }
}
const later = (w: Promise<unknown>) => { w = w.catch(() => {}); (globalThis as any).EdgeRuntime?.waitUntil?.(w); };
const past = (auth: string, win: number, n: number): Promise<Rows> => fetch(FEED + '?orderBy=%22ts%22&limitToFirst=' + n + '&endAt=' + win + auth, { signal: AbortSignal.timeout(8000) }).then(async (x) => { if (!x.ok) throw new Error('feed'); return (await x.json()) || {}; });
// The clean-up deletes rows past the time the privacy page promises (2 days for online points, 90 for the rest), and rows of very
// old versions that still carry an account id. The rules already let any signed-in phone do exactly this and nothing more.
// Off until COMMAND_CLEAN is "on" (its own yes). It runs after the answer, until nothing old is left.
async function clean(auth: string, win: number) {
  let gone = 0;
  for (let n = 0; n < 20; n++) {
    const ids = expired({ ...rows, ...await past(auth, win, 300) }).slice(0, 300); let ok = 0; if (!ids.length) break;
    while (ids.length) await Promise.all(ids.splice(0, 10).map((id) => fetch(FEED.replace('.json', '/' + encodeURIComponent(id) + '.json?') + auth.slice(1), { method: 'DELETE', signal: AbortSignal.timeout(5000) }).then((x) => { if (x.ok) { ok++; delete rows[id]; } }).catch(() => {})));
    gone += ok; if (!ok) break;
  }
  console.log('clean-up: deleted ' + gone);
}
// While it is off: the same choice, only counted, so the number can be looked at before anything is deleted. Numbers only, no places.
async function count(auth: string, win: number) {
  const list = { ...rows, ...await past(auth, win, 5000) }, ids = expired(list), is = (f: (e: Record<string, unknown>) => boolean) => ids.filter((id) => f(list[id])).length;
  console.log('clean-up is off. It would delete ' + ids.length + ' of ' + Object.keys(list).length + ': online points ' + is((e) => e.type === 'presence' && e.by == null) + ', calls ' + is((e) => e.type !== 'presence' && e.by == null) + ', with an account id ' + is((e) => e.by != null));
}

// Exact points of residents who agreed to one council by name. Only the reader may open them, and only a board whose account
// carries that council's id ever causes a read. One read serves every board for 2.5 seconds. If a read fails, the last one is
// used for up to a minute (every point carries its own age), then the board falls back to the area. Never logged.
let live: Rows = {}, liveAt = 0, liveTry: Promise<void> | null = null, swept = 0;
async function points(ms = 3000): Promise<void> {
  const r = await fetch(EXACT + '?auth=' + await token(), { signal: AbortSignal.timeout(ms) }); if (!r.ok) throw new Error('exact');
  live = (await r.json()) || {}; liveAt = Date.now();
}
async function exact(): Promise<'on' | 'down'> {
  if (Date.now() - liveAt >= 2500) await (liveTry ||= points().catch(() => {}).finally(() => { liveTry = null; }));
  if (Date.now() - liveAt > 6e4) { live = {}; return 'down'; } return 'on';
}
// The phone deletes its point when the SOS ends. This deletes what a dead or offline phone left: SOS closed, or 23 hours old.
// The rules let the reader delete exactly those and nothing else. Every 10 minutes at most, while a board is open or when asked.
async function sweep(): Promise<void> {
  if (Date.now() - swept < 6e5) return; swept = Date.now(); const list = await feed().catch(() => ({})), auth = '?auth=' + await token(); await points(6000);
  const ids = expiredExact(live, list).slice(0, 300);
  while (ids.length) await Promise.all(ids.splice(0, 10).map((id) => fetch(EXACT.replace('.json', '/' + encodeURIComponent(id) + '.json') + auth, { method: 'DELETE', signal: AbortSignal.timeout(5000) }).catch(() => {})));
}

(making ||= setup().finally(() => { making = null; })).catch(() => {}); // the first start makes the reader, so its id can go into the rules

Deno.serve(async (req) => {
  const from = req.headers.get('Origin') || '', head = { ...base, 'Access-Control-Allow-Origin': ORIGINS.includes(from) ? from : ORIGINS[0] };
  const out = (status: number, body: unknown) => new Response(JSON.stringify(body), { status, headers: head });
  if (req.method === 'OPTIONS') return new Response(null, { headers: head });
  if (req.method !== 'GET') return out(405, { error: 'method' });
  // Once a day our own database knocks here, so old rows go also when no screen is open. It gets no data. Anyone may knock, so the
  // table says when the last one was: one clean-up read in 20 hours for everybody together, however many copies of this function run.
  if (new URL(req.url).searchParams.has('clean')) { later(knock()); return new Response(null, { status: 204, headers: head }); }
  const jwt = (req.headers.get('Authorization') || '').replace(/^Bearer\s+/i, '');
  if (new URL(req.url).searchParams.get('sweep')) { await sweep().catch(() => { swept = Date.now() - 54e4; }); return new Response(null, { status: 204, headers: head }); } // our own timer, once an hour. Says nothing, reads nothing out
  if (!jwt) return out(401, { error: 'sign_in' });
  const sb = createClient(Deno.env.get('SUPABASE_URL')!, named('SUPABASE_PUBLISHABLE_KEYS', 'SUPABASE_ANON_KEY') || req.headers.get('apikey') || '', soon);
  const { data, error } = await sb.auth.getUser(jwt);
  if (error && (error.name === 'AuthRetryableFetchError' || Number(error.status) >= 500)) return out(502, { error: 'auth' }); // our own service is slow: not a reason to ask anyone to sign in again
  if (error || !data.user) return out(401, { error: 'sign_in' });
  let area = areaOf(data.user); if ('error' in area) return out(403, area);
  if (area.all) { const q = new URL(req.url).searchParams, lat = parseFloat(q.get('lat') || ''), lng = parseFloat(q.get('lng') || ''); if (Math.abs(lat) <= 90 && Math.abs(lng) <= 180) area = { lat, lng, km: 18 }; } // our own account: the place on its screen
  const own = 'id' in area && area.id ? exact().catch(() => 'down' as const) : null; // asked together with the list, so it never makes an SOS late by itself
  try { const list = await feed(), k = JSON.stringify(area); if (!answers.has(k)) answers.set(k, { ...forArea(list, area), ...(short ? { short: 1 } : {}) }); const body = answers.get(k) as { rows: Rows };
    if (!own || !('id' in area) || !area.id) return out(200, { ...body, srv: Date.now() });
    let x: string = await Promise.race([own, new Promise<string>((y) => setTimeout(y, 800, 'late'))]), more = {}; if (x === 'late') x = Date.now() - liveAt > 6e4 ? 'down' : 'on'; // a slow private path never holds up the alarm: the last points are used
     try { more = exactFor(live, list, area, (BORDERS as Record<string, unknown>)[area.id]); } catch { x = 'down'; } // whatever goes wrong with a point, the area view stands
    (globalThis as any).EdgeRuntime?.waitUntil?.(sweep().catch(() => {}));
    return out(200, { ...body, rows: { ...body.rows, ...more }, exact: x, srv: Date.now() }); } catch (e) { return e instanceof NoReader ? out(503, { error: 'no_reader' }) : out(502, { error: 'feed' }); }
});
