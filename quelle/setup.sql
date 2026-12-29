-- Vor dem Ausführen: familie@example.com durch eure Login-Adresse ersetzen (2x)
create table public.visits (
  id uuid primary key default gen_random_uuid(),
  date date not null,
  area text not null check (area in ('holzegg','brunni','ybrig')),
  people text[] not null
);
create table public.passes (
  season text primary key,
  mami numeric not null default 0,
  daedi numeric not null default 0,
  nina numeric not null default 0,
  rates jsonb
);

alter table public.visits enable row level security;
alter table public.passes enable row level security;

revoke all on public.visits, public.passes from anon;
grant select, insert, update, delete on public.visits, public.passes to authenticated;

create policy familie on public.visits for all to authenticated
  using (lower(auth.jwt() ->> 'email') = lower('familie@example.com'))
  with check (lower(auth.jwt() ->> 'email') = lower('familie@example.com'));
create policy familie on public.passes for all to authenticated
  using (lower(auth.jwt() ->> 'email') = lower('familie@example.com'))
  with check (lower(auth.jwt() ->> 'email') = lower('familie@example.com'));

-- Bereits erfasste Jahreskartenpreise übernehmen
insert into public.passes values ('2026-27', 807, 807, 410);
