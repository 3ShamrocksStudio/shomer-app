-- The door's own reader sign-in. One row. Only the server role can open it.
create table public.command_reader (
  id smallint primary key check (id = 1),
  uid text not null,
  refresh_token text not null,
  created_at timestamptz not null default now(),
  cleaned timestamptz not null default '2000-01-01'   -- when old points were last cleaned with no screen open
);
alter table public.command_reader enable row level security;
alter table public.command_reader force row level security;
revoke all on public.command_reader from public, anon, authenticated, service_role;
grant select, insert, update (cleaned) on public.command_reader to service_role;
-- way back: drop table public.command_reader;
