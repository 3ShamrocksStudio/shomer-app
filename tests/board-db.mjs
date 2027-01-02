// The shared board's real SQL in an in-memory Postgres (PGlite), with Supabase's auth tables, auth.uid(), auth.jwt() and roles rebuilt.
import fs from 'node:fs'; import { createRequire } from 'node:module';
const { PGlite } = await import(createRequire(process.env.PGLITE_DIR + '/x.js').resolve('@electric-sql/pglite'));
export async function boardDb() {
  const db = await PGlite.create();
  await db.exec(`create role anon; create role authenticated; create role service_role bypassrls; create schema auth;
    create table auth.users (id uuid primary key, email text, raw_app_meta_data jsonb, raw_user_meta_data jsonb, banned_until timestamptz, deleted_at timestamptz);
    create table auth.sessions (id uuid primary key, user_id uuid);
    create function auth.jwt() returns jsonb language sql stable as $$ select coalesce(nullif(current_setting('request.jwt.claims', true), ''), '{}')::jsonb $$;
    create function auth.uid() returns uuid language sql stable as $$ select (auth.jwt() ->> 'sub')::uuid $$;
    grant usage on schema auth, public to anon, authenticated, service_role; grant execute on all functions in schema auth to anon, authenticated;
    alter default privileges in schema public grant all on tables to anon, authenticated, service_role; alter default privileges in schema public grant execute on functions to anon, authenticated, service_role;`);
  await db.exec(fs.readFileSync('supabase/migrations/20270101_command_board.sql', 'utf8'));
  let n = 0, q = Promise.resolve(); const uuid = () => '00000000-0000-4000-8000-' + String(++n).padStart(12, '0');
  const api = { db, uuid,
    async user(meta, um = {}) { const id = uuid(), s = uuid(); await db.query('insert into auth.users values ($1,$2,$3,$4)', [id, 'u' + n + '@t.test', JSON.stringify(meta), JSON.stringify(um)]); await db.query('insert into auth.sessions values ($1,$2)', [s, id]); return { sub: id, session_id: s, role: 'authenticated' }; },
    // one request, exactly as PostgREST does it: a transaction with the role and the claims of the token
    as(cl, sql, args = []) { const run = () => db.transaction(async (t) => { await t.query("select set_config('request.jwt.claims', $1, true)", [cl ? JSON.stringify(cl) : '']); await t.exec('set local role ' + (cl ? cl.role : 'anon')); return (await t.query(sql, args)).rows; }); return (q = q.then(run, run)); },
    get: (cl, since = 0) => api.as(cl, 'select public.command_board_get($1::bigint) j', [since]).then((r) => r[0].j),
    put: (cl, id, p) => api.as(cl, 'select public.command_board_put($1, $2::jsonb) j', [id, JSON.stringify(p)]).then((r) => { if (r[0].j.err) throw new Error(r[0].j.err); return r[0].j; }),
    raw: (cl, id, p) => api.as(cl, 'select public.command_board_put($1, $2::jsonb) j', [id, typeof p === 'string' ? p : JSON.stringify(p)]).then((r) => r[0].j) };
  return api;
}
