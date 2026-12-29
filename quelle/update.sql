-- Nur nötig, wenn setup.sql schon früher ausgeführt wurde
alter table public.passes add column if not exists rates jsonb;
