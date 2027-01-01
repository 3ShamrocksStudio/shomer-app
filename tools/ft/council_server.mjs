// The council's server on the test machine: the real command-feed function and the real SQL of the shared list, reading the database emulator. Used by council.py.
// PGLITE_DIR=… node --no-warnings tools/ft/council_server.mjs [port]   Sign-ins are made up: token desk1, desk2 (kfar-test), other (the next village).
// (c) 2027 3Shamrocks Studio (Dave Markovich). All rights reserved.
import fs from 'node:fs'; import os from 'node:os'; import path from 'node:path'; import http from 'node:http'; import { stripTypeScriptTypes } from 'node:module'; import { pathToFileURL } from 'node:url';
import { boardDb } from '../../tests/board-db.mjs';
const PORT = +(process.argv[2] || 8871), EMU = process.env.EMU || 'http://127.0.0.1:9000/', DIR = 'supabase/functions/command-feed/', READER = 'councilreaderxxxxxxxxxxxxxxx';
const b = (o) => Buffer.from(JSON.stringify(o)).toString('base64url'), T = () => Math.floor(Date.now() / 1000), tok = () => b({ alg: 'none', typ: 'JWT' }) + '.' + b({ sub: READER, user_id: READER, iat: T(), auth_time: T(), exp: T() + 3600, aud: 'shomergency', iss: 'https://securetoken.google.com/shomergency', firebase: { sign_in_provider: 'anonymous' } }) + '.';
const place = (id, lat) => ({ approved: true, command: { id, name: id === 'kfar-test' ? 'כפר הבדיקה' : 'היישוב השכן', lat, lng: 35.01, km: 10 } }), um = (o) => ({ org: o, territory: o });
const D = await boardDb(), acct = {}, users = {};
for (const [k, m] of [['desk1', place('kfar-test', 31.91)], ['desk2', place('kfar-test', 31.91)], ['other', place('next-door', 31.93)]]) { acct[k] = await D.user(m, um('x')); users[k] = { id: acct[k].sub, email: k + '@t.test', app_metadata: m, user_metadata: um(m.command.name) }; }
let H; const real = fetch, env = { SUPABASE_URL: 'x', SUPABASE_ANON_KEY: 'y', SUPABASE_SERVICE_ROLE_KEY: 's' };
globalThis.__createClient = () => ({ from: () => ({ select: () => ({ eq: () => ({ maybeSingle: async () => ({ data: { refresh_token: 'r' } }) }) }), insert: async () => ({}) }), auth: { getUser: async (j) => users[j] ? { data: { user: users[j] } } : { data: { user: null }, error: {} } } });
globalThis.Deno = { env: { get: (k) => env[k] }, serve: (h) => { H = h; } };
globalThis.fetch = (u, o) => { u = String(u); if (/securetoken/.test(u)) return Promise.resolve(new Response(JSON.stringify({ id_token: tok(), expires_in: '3600' }))); if (/firebaseio\.com/.test(u)) return real(u.replace(/^https:\/\/[^/]+\//, EMU), o); return Promise.reject(new Error('the test server calls nobody else: ' + u.slice(0, 60))); };
const d = fs.mkdtempSync(path.join(os.tmpdir(), 'cs-')); for (const f of ['filter.mjs', 'borders.mjs']) fs.copyFileSync(DIR + f, path.join(d, f));
fs.writeFileSync(path.join(d, 'i.mjs'), stripTypeScriptTypes(fs.readFileSync(DIR + 'index.ts', 'utf8'), { mode: 'transform' }).replace(/import \{ createClient \}.*\n/, 'const createClient = globalThis.__createClient;\n')); await import(pathToFileURL(path.join(d, 'i.mjs')));
const C = { 'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Headers': '*', 'Content-Type': 'application/json' };
http.createServer(async (q, s) => { const out = (c, v) => { s.writeHead(c, C); s.end(v === undefined ? '' : JSON.stringify(v)); }; try {
  let x = ''; for await (const c of q) x += c; if (q.method === 'OPTIONS') return out(204); const u = new URL(q.url, 'http://x'), who = (q.headers.authorization || '').replace('Bearer ', '');
  if (u.pathname === '/user') return users[u.searchParams.get('t')] ? out(200, users[u.searchParams.get('t')]) : out(404, {});
  if (u.pathname === '/functions/v1/command-feed') { const r = await H(new Request('https://s' + q.url, { headers: who ? { Authorization: 'Bearer ' + who } : {} })); s.writeHead(r.status, C); return s.end(await r.text()); }
  const f = (u.pathname.match(/^\/rest\/v1\/rpc\/command_board_(get|put)$/) || [])[1]; if (!f) return out(404, {}); if (!acct[who]) return out(401, { message: 'no sign-in' });
  const a = JSON.parse(x); return out(200, f === 'get' ? await D.get(acct[who], a.p_since) : await D.put(acct[who], a.p_id, a.p)); } catch (e) { out(400, { message: e.message }); } }).listen(PORT, '127.0.0.1', () => console.log('council server ready on ' + PORT));
