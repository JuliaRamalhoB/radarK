-- RadarK phase 1: opportunities table written by the collector (service-role key).

create table public.opportunities (
  id            text primary key,
  source        text not null,
  source_id     text not null,
  kind          text not null
    check (kind in ('internship','job_entry','hackathon','competition','event','research')),
  title         text not null,
  organization  text,
  description   text not null default '',
  url           text not null,
  location      text,
  country       text,
  mode          text not null default 'unknown'
    check (mode in ('remote','onsite','hybrid','unknown')),
  level         text not null default 'unknown'
    check (level in ('internship','entry','senior','unknown')),
  tags          text[] not null default '{}',
  posted_at     timestamptz,
  deadline      timestamptz,
  starts_at     timestamptz,
  ends_at       timestamptz,
  prize         text,
  salary        text,
  attribution   text,
  content_hash  text not null,
  first_seen_at timestamptz not null,
  last_seen_at  timestamptz not null,
  status        text not null default 'open' check (status in ('open','closed')),
  unique (content_hash)
);

create index opportunities_status_kind_idx on public.opportunities (status, kind);
create index opportunities_first_seen_idx on public.opportunities (first_seen_at desc);
create index opportunities_deadline_idx on public.opportunities (deadline);

alter table public.opportunities enable row level security;

create policy "opportunities_select_authenticated"
  on public.opportunities
  for select
  to authenticated
  using (true);

-- No insert/update/delete policies: the collector uses the service-role key, which bypasses RLS.
