-- Kleine Tabelle nur für den Weckruf. Von aussen ist nur die Funktion aufrufbar, sie ändert nur den Zeitstempel.
create table if not exists public.wachhalten (id int primary key, zuletzt timestamptz not null default now());
insert into public.wachhalten (id) values (1) on conflict do nothing;
alter table public.wachhalten enable row level security;
revoke all on public.wachhalten from anon, authenticated;

create or replace function public.weckruf() returns timestamptz
language sql security definer set search_path = '' as
$$ update public.wachhalten set zuletzt = now() where id = 1 returning zuletzt $$;

revoke all on function public.weckruf() from public;
grant execute on function public.weckruf() to anon;
