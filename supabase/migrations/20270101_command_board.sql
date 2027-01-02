-- SH✡MER Command: one shared board per place. NOT run anywhere yet (needs Dave's yes). © 2026 3Shamrocks Studio (Dave Markovich).
-- Both tables are closed: no account can open them. The only way in is command_board_get and command_board_put, and both take the
-- place from the account's own server-side record at that moment. A place is never something the caller can say.
create table if not exists public.command_board_place (
  place text primary key, ver bigint not null default 0,      -- goes up by one with every change of this place
  base bigint not null default 0,                             -- a screen that is behind this number takes the whole list again
  n int not null default 0, nat timestamptz not null default now(), fn int not null default 0, cleaned timestamptz not null default now());
create table if not exists public.command_board (
  place text not null references public.command_board_place(place) on delete cascade, id text not null,
  ver bigint not null, sv bigint not null default 0,          -- sv: the change that last touched the status
  call jsonb, rev jsonb not null default '{"status":"open"}', flow jsonb not null default '{}', resp jsonb not null default '[]', hist jsonb not null default '[]',
  gone boolean not null default false, sz int not null default 0,   -- sz: how much text it holds
  made timestamptz not null default now(), at timestamptz not null default now(), primary key (place, id));
create index if not exists command_board_ver on public.command_board (place, ver);
create index if not exists command_board_gone on public.command_board (place, at) where gone;
alter table public.command_board_place enable row level security; alter table public.command_board enable row level security;
alter table public.command_board_place force row level security; alter table public.command_board force row level security;
revoke all on public.command_board_place, public.command_board from public, anon, authenticated;

-- Whose board is this? Read from the account itself every time, so a removed member, an ended pilot or a closed session is out at once.
create or replace function public.command_board_who() returns text language plpgsql stable security definer set search_path = '' as $$
declare m jsonb; c jsonb; s text := (select auth.jwt() ->> 'session_id'); u uuid := (select auth.uid());
begin
  if u is null then raise exception 'sign_in'; end if;
  select raw_app_meta_data into m from auth.users where id = u and deleted_at is null and (banned_until is null or banned_until < now());
  if m is null or s is null or not exists (select 1 from auth.sessions x where x.id::text = s and x.user_id = u) then raise exception 'sign_in'; end if;
  if (m -> 'approved') is distinct from 'true'::jsonb then raise exception 'not_approved'; end if;
  c := m -> 'command';
  if jsonb_typeof(c) is distinct from 'object' or jsonb_typeof(c -> 'id') is distinct from 'string' or (c ->> 'id') !~ '^[a-z0-9-]{2,40}$' then raise exception 'no_place'; end if;
  if c ? 'until' and c ->> 'until' is not null then
    begin if (c ->> 'until')::timestamptz <= now() then raise exception 'ended'; end if;
    exception when invalid_datetime_format or datetime_field_overflow then raise exception 'ended'; end;
  end if;
  return c ->> 'id';
end $$;

create or replace function public.command_board_str(p jsonb, k text, n int) returns text language sql immutable set search_path = '' as $$
  select case when jsonb_typeof(p -> k) = 'string' then left(regexp_replace(p ->> k, '[<>\u0001-\u001f]', ' ', 'g'), n) else '' end $$;
create or replace function public.command_board_num(p jsonb, k text) returns numeric language sql immutable set search_path = '' as $$
  select case when jsonb_typeof(p -> k) = 'number' then (p ->> k)::numeric end $$;
-- a list grows only: what is already in it stays, in order, up to the cap (the newest)
create or replace function public.command_board_add(a jsonb, b jsonb, cap int) returns jsonb language sql immutable set search_path = '' as $$
  select coalesce(jsonb_agg(x order by o), '[]'::jsonb) from (select x, o from (select x, min(o) o from (
    select x, o from jsonb_array_elements(a) with ordinality t(x, o) union all select x, 1000000 + o from jsonb_array_elements(b) with ordinality t(x, o)) u group by x) v order by o desc limit cap) w $$;
create or replace function public.command_board_row(r public.command_board) returns jsonb language sql stable set search_path = '' as $$
  select case when r.gone then jsonb_build_object('id', r.id, 'v', r.ver, 'gone', true)
    else jsonb_build_object('id', r.id, 'v', r.ver, 'sv', r.sv, 'call', r.call, 'rev', r.rev, 'flow', r.flow, 'resp', r.resp, 'hist', r.hist, 'at', floor(extract(epoch from r.at) * 1000)) end $$;

-- Thirty days after the last update: a closed event, and every event from the app, is deleted. A phone call nobody closed stays,
-- without who called and the number. The free words stay with it. A deleted call leaves an empty mark for two days, so every screen drops it.
create or replace function public.command_board_clean_place(p text) returns void language plpgsql set search_path = '' as $$
declare k int; g int; v bigint; r record;
begin
  select ver into v from public.command_board_place where place = p for update; if not found then return; end if;
  delete from public.command_board where place = p and ((gone and at < now() - interval '2 days') or (not gone and at < now() - interval '30 days' and (call is null or rev ->> 'status' = 'closed')));
  get diagnostics k = row_count;
  for r in select id from public.command_board where place = p and not gone and at < now() - interval '30 days' and flow ?| array['who', 'cb'] loop
    v := v + 1; update public.command_board set flow = flow - 'who' - 'cb', ver = v where place = p and id = r.id; end loop;
  if k > 0 then v := v + 1; end if;
  update public.command_board_place set ver = v, base = case when k > 0 then v else base end, cleaned = now() where place = p;
end $$;
create or replace function public.command_board_clean() returns void language plpgsql security definer set search_path = '' as $$
declare r record; begin for r in select place from public.command_board_place order by cleaned limit 500 loop perform public.command_board_clean_place(r.place); end loop; end $$;

-- What changed since this screen last looked.
create or replace function public.command_board_get(p_since bigint default 0) returns jsonb language plpgsql security definer set search_path = '' as $$
declare pl text := public.command_board_who(); p public.command_board_place; s bigint := greatest(coalesce(p_since, 0), 0); f boolean := false; j jsonb;
begin
  select * into p from public.command_board_place where place = pl;
  if not found or p.ver = 0 then return jsonb_build_object('place', pl, 'ver', 0, 'full', true, 'now', floor(extract(epoch from clock_timestamp()) * 1000), 'rows', '[]'::jsonb); end if;
  if p.cleaned < now() - interval '2 hours' then perform public.command_board_clean_place(pl); select * into p from public.command_board_place where place = pl; end if;
  if s = 0 or s < p.base or s > p.ver then f := true; s := 0;
    update public.command_board_place set fn = case when nat < now() - interval '1 minute' then 1 else fn + 1 end, n = case when nat < now() - interval '1 minute' then 0 else n end, nat = case when nat < now() - interval '1 minute' then now() else nat end where place = pl returning * into p;
    if p.fn > 120 then raise exception 'busy'; end if;   /* the whole list, again and again */
  end if;
  select coalesce(jsonb_agg(public.command_board_row(b) order by b.ver), '[]'::jsonb) into j from public.command_board b where b.place = pl and b.ver > s and not (f and b.gone);
  return jsonb_build_object('place', pl, 'ver', p.ver, 'full', f, 'now', floor(extract(epoch from clock_timestamp()) * 1000), 'rows', j);
end $$;

-- One event, one change: only the parts that were sent are touched. Two screens can fill two steps of the same event at once.
-- The status, the call's own details and each step are taken only from a screen that saw their last change (sv, cv, and rv inside a step).
-- What was refused comes back in 'clash' together with the newest version: an old screen can never reopen an event or wipe a newer step.
-- p.place is what the screen believes it is; it chooses nothing. When it isn't the account's own place, nothing is written.
create or replace function public.command_board_put(p_id text, p jsonb) returns jsonb language plpgsql security definer set search_path = '' as $$
declare pl text := public.command_board_who(); z public.command_board_place; e text;
begin
  if (p ->> 'place') is distinct from pl then raise exception 'moved'; end if;
  insert into public.command_board_place (place) values (pl) on conflict do nothing;
  select * into z from public.command_board_place where place = pl for update;   -- one change of a place at a time
  if z.nat < now() - interval '1 minute' then z.n := 0; z.fn := 0; z.nat := now(); end if; z.n := z.n + 1; if z.n > 300 then raise exception 'busy'; end if;
  update public.command_board_place set n = z.n, fn = z.fn, nat = z.nat where place = pl;
  -- a refused change is answered, not thrown, so it counts too
  begin return public.command_board_put_one(pl, z.ver, p_id, p);
  exception when others then e := sqlerrm; return jsonb_build_object('id', p_id, 'err', case when e in ('bad', 'too_big', 'full', 'team') then e else 'bad' end); end;
end $$;

create or replace function public.command_board_name_ok(k text) returns boolean language sql immutable set search_path = '' as $$   -- names a browser gives a meaning of its own
  select k !~ '^__' and k not in ('constructor', 'prototype', 'hasOwnProperty', 'isPrototypeOf', 'propertyIsEnumerable', 'toLocaleString', 'toString', 'valueOf') $$;

create or replace function public.command_board_put_one(pl text, v0 bigint, p_id text, p jsonb) returns jsonb language plpgsql set search_path = '' as $$
declare v bigint := v0; o public.command_board; r public.command_board; c jsonb; k text; e jsonb; a jsonb; x text; fresh boolean; clash jsonb := '[]'; cut boolean := false; i int; n int; t bigint; ms numeric := extract(epoch from now()) * 1000;
begin
  if p_id is null or p_id !~ '^[A-Za-z0-9_.:-]{1,80}$' or not public.command_board_name_ok(p_id) or jsonb_typeof(p) is distinct from 'object' then raise exception 'bad'; end if;
  if octet_length(p::text) > 60000 then raise exception 'too_big'; end if;
  select * into o from public.command_board where place = pl and id = p_id; fresh := not found;
  if not fresh and o.gone then return public.command_board_row(o); end if;       -- deleted is deleted
  if p -> 'del' = 'true'::jsonb then
    if fresh then return jsonb_build_object('id', p_id, 'gone', true); end if;
    if o.call is null then raise exception 'bad'; end if;
    if o.rev ->> 'status' <> 'closed' and jsonb_typeof(o.flow #> '{team,v}') = 'array' and jsonb_array_length(o.flow #> '{team,v}') > 0 then raise exception 'team'; end if;
    v := v + 1; delete from public.command_board d where d.place = pl and d.gone and d.id in (select q.id from public.command_board q where q.place = pl and q.gone order by q.at desc offset 300); get diagnostics i = row_count;
    update public.command_board set gone = true, call = null, rev = '{}', flow = '{}', resp = '[]', hist = '[]', sz = 0, ver = v, at = now() where place = pl and id = p_id returning * into r;
    update public.command_board_place set ver = v, base = case when i > 0 then v else base end where place = pl;
    return public.command_board_row(r);
  end if;
  if fresh then o.place := pl; o.id := p_id; o.sv := 0; o.call := null; o.rev := '{"status":"open"}'; o.flow := '{}'; o.resp := '[]'; o.hist := '[]'; o.gone := false; o.sz := 0; o.made := now(); end if;
  r := o; c := p -> 'call';
  if jsonb_typeof(c) = 'object' and o.call is not null and coalesce(public.command_board_num(p, 'cv'), 0) <> coalesce(public.command_board_num(o.call, 'rv'), 0) then clash := clash || '"call"'::jsonb;
  elsif jsonb_typeof(c) = 'object' then
    if p_id !~ '^ph_' or c ->> 'k' is null or c ->> 'k' !~ '^[a-z]{2,12}$' or not public.command_board_name_ok(c ->> 'k') or public.command_board_num(c, 'lat') is null or public.command_board_num(c, 'lng') is null or abs(public.command_board_num(c, 'lat')) > 90 or abs(public.command_board_num(c, 'lng')) > 180
      or public.command_board_num(c, 'ts') is null or public.command_board_num(c, 'ts') < ms - 400 * 864e5 or public.command_board_num(c, 'ts') > ms + 864e5 then raise exception 'bad'; end if;
    -- a computer whose clock is ahead: the call is not later than now
    r.call := jsonb_build_object('k', c ->> 'k', 'w', public.command_board_str(c, 'w', 80), 'pl', public.command_board_str(c, 'pl', 80), 'lat', round(public.command_board_num(c, 'lat'), 6), 'lng', round(public.command_board_num(c, 'lng'), 6),
      'ap', case when public.command_board_num(c, 'ap') = 1 then 1 else 0 end, 'ts', round(least(public.command_board_num(c, 'ts'), ms)), 'at', round(greatest(ms - 400 * 864e5, least(coalesce(public.command_board_num(c, 'at'), ms), ms))));
  end if;
  if p_id ~ '^ph_' and r.call is null then raise exception 'bad'; end if;
  c := p -> 'rev';
  if jsonb_typeof(c) = 'object' then
    if coalesce(public.command_board_num(p, 'sv'), 0) <> o.sv then clash := clash || '"rev"'::jsonb;
    else
      if c ->> 'status' is null or c ->> 'status' not in ('open', 'inprog', 'handled', 'closed') then raise exception 'bad'; end if;
      select coalesce(jsonb_agg(left(regexp_replace(q.x #>> '{}', '[<>]', ' ', 'g'), 40)), '[]'::jsonb) into a from (select y.x from jsonb_array_elements(case when jsonb_typeof(c -> 'to') = 'array' then c -> 'to' else '[]' end) y(x) where jsonb_typeof(y.x) = 'string' limit 10) q;
      r.rev := jsonb_build_object('status', c ->> 'status', 'note', public.command_board_str(c, 'note', 300), 'out', public.command_board_str(c, 'out', 40), 'who', public.command_board_str(c, 'who', 60), 'ref', public.command_board_str(c, 'ref', 120), 'to', a);
    end if;
  end if;
  if jsonb_typeof(p -> 'flow') = 'object' then
    if (select count(*) from (select 1 from jsonb_object_keys(p -> 'flow') limit 61) q) > 60 then raise exception 'too_big'; end if;
    for k, e in select * from jsonb_each(p -> 'flow') loop
      if k !~ '^[a-z0-9_]{1,16}$' or not public.command_board_name_ok(k) then raise exception 'bad'; end if;
      if r.flow ? k and coalesce(public.command_board_num(p -> 'fv', k), 0) <> coalesce(public.command_board_num(r.flow -> k, 'rv'), 0) then clash := clash || jsonb_build_array(k); continue; end if;
      if jsonb_typeof(e) = 'null' then r.flow := r.flow - k; continue; end if;
      if jsonb_typeof(e) <> 'object' or octet_length(e::text) > 12000 then raise exception 'bad'; end if;
      if k in ('danger', 'notify') and e ? 'v' and jsonb_typeof(e -> 'v') <> 'null' and (jsonb_typeof(e -> 'v') <> 'array' or exists (select 1 from jsonb_array_elements(case when jsonb_typeof(e -> 'v') = 'array' then e -> 'v' else '[]' end) y(x) where jsonb_typeof(y.x) <> 'string' or y.x #>> '{}' !~ '^[a-z0-9]{1,16}$')) then raise exception 'bad'; end if;
      e := regexp_replace(e::text, '[<>]', ' ', 'g')::jsonb - 'rv'; if e = (r.flow -> k) - 'rv' then continue; end if;
      r.flow := r.flow || jsonb_build_object(k, e || jsonb_build_object('rv', v + 1));
    end loop;
    if (select count(*) from jsonb_object_keys(r.flow)) > 60 then raise exception 'too_big'; end if;
  end if;
  if jsonb_typeof(p -> 'resp') = 'array' then
    select coalesce(jsonb_agg(left(regexp_replace(q.x #>> '{}', '[<>]', ' ', 'g'), 400)), '[]'::jsonb) into a from (select y.x from jsonb_array_elements(p -> 'resp') y(x) where jsonb_typeof(y.x) = 'string' limit 60) q; r.resp := public.command_board_add(r.resp, a, 120); end if;
  if jsonb_typeof(p -> 'hist') = 'array' then
    select coalesce(jsonb_agg(jsonb_build_object('ts', round(greatest(0, least(public.command_board_num(q.x, 'ts'), ms + 864e5))), 'st', public.command_board_str(q.x, 'st', 10), 'note', public.command_board_str(q.x, 'note', 300))), '[]'::jsonb) into a
      from (select y.x from jsonb_array_elements(p -> 'hist') y(x) where jsonb_typeof(y.x) = 'object' and public.command_board_num(y.x, 'ts') is not null limit 60) q; r.hist := public.command_board_add(r.hist, a, 80); end if;
  r.sz := octet_length(coalesce(r.call::text, '')) + octet_length(r.rev::text) + octet_length(r.flow::text) + octet_length(r.resp::text) + octet_length(r.hist::text);
  if r.sz > 90000 then raise exception 'too_big'; end if;
  if not fresh and (r.call - 'rv') is not distinct from (o.call - 'rv') and r.rev = o.rev and r.flow = o.flow and r.resp = o.resp and r.hist = o.hist then return public.command_board_row(o) || jsonb_build_object('clash', clash); end if;   -- nothing new: the thirty days don't start again
  -- a full board: a new call matters more than the oldest closed event. With nothing closed left, it is refused and the screen says so.
  if fresh or r.sz > o.sz then for i in 1..200 loop
    select count(*), coalesce(sum(b.sz), 0) into n, t from public.command_board b where b.place = pl and not b.gone and b.id <> p_id; exit when n < 1000 and t + r.sz <= 2000000;
    delete from public.command_board d where d.place = pl and d.id = (select b.id from public.command_board b where b.place = pl and not b.gone and b.id <> p_id and b.rev ->> 'status' = 'closed' order by b.at limit 1); if not found then raise exception 'full'; end if; cut := true; end loop; end if;
  if r.call is not null and (r.call - 'rv') is distinct from (o.call - 'rv') then r.call := r.call || jsonb_build_object('rv', v + 1); elsif o.call is not null then r.call := o.call; end if;
  v := v + 1; r.ver := v; if r.rev <> o.rev or fresh then r.sv := v; end if; r.at := now();
  update public.command_board_place set ver = v, base = case when cut then v else base end where place = pl;
  insert into public.command_board select r.* on conflict (place, id) do update set ver = excluded.ver, sv = excluded.sv, call = excluded.call, rev = excluded.rev, flow = excluded.flow, resp = excluded.resp, hist = excluded.hist, sz = excluded.sz, at = excluded.at;
  return public.command_board_row(r) || jsonb_build_object('clash', clash);
end $$;

revoke all on function public.command_board_who(), public.command_board_str(jsonb, text, int), public.command_board_num(jsonb, text), public.command_board_add(jsonb, jsonb, int), public.command_board_row(public.command_board), public.command_board_clean_place(text), public.command_board_clean(), public.command_board_get(bigint), public.command_board_put(text, jsonb), public.command_board_put_one(text, bigint, text, jsonb), public.command_board_name_ok(text) from public, anon, authenticated;
grant execute on function public.command_board_get(bigint), public.command_board_put(text, jsonb) to authenticated;
-- every hour, also when nobody opens a board (pg_cron is already on in this project)
do $$ begin if exists (select 1 from pg_extension where extname = 'pg_cron') then perform cron.schedule('command-board-clean', '17 * * * *', 'select public.command_board_clean()'); end if; end $$;
-- way back: select cron.unschedule('command-board-clean'); drop function public.command_board_get(bigint), public.command_board_put(text, jsonb), public.command_board_put_one(text, bigint, text, jsonb), public.command_board_name_ok(text), public.command_board_clean(), public.command_board_clean_place(text), public.command_board_who(), public.command_board_row(public.command_board), public.command_board_add(jsonb, jsonb, int), public.command_board_num(jsonb, text), public.command_board_str(jsonb, text, int); drop table public.command_board, public.command_board_place;
