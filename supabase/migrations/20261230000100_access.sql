-- RadarK phase 2: invite list, access gate and public stats.
--
-- To invite someone: in the Supabase dashboard open Table Editor ->
-- allowed_emails -> Insert row, and type their Google e-mail in lowercase
-- (the check constraint rejects uppercase). To revoke, delete the row.

create table public.allowed_emails (
  email    text primary key check (email = lower(email)),
  note     text,
  added_at timestamptz not null default now()
);

-- RLS on with no policies and no grants to anon/authenticated: the table is
-- only reachable through is_allowed() (security definer) and the dashboard.
alter table public.allowed_emails enable row level security;

create function public.is_allowed()
returns boolean
language sql
stable
security definer
set search_path = ''
as $$
  select exists (
    select 1
    from public.allowed_emails a
    where a.email = lower(auth.jwt() ->> 'email')
  );
$$;

revoke execute on function public.is_allowed() from public;
grant execute on function public.is_allowed() to authenticated;

create function public.radar_stats()
returns json
language sql
stable
security definer
set search_path = ''
as $$
  select json_build_object(
    'open',   count(*),
    'paid',   count(*) filter (where o.pay = 'paid'),
    'jobs',   count(*) filter (where o.kind in ('internship', 'job_entry', 'research')),
    'events', count(*) filter (where o.kind in ('hackathon', 'competition', 'event')),
    'points', coalesce((
      select json_agg(json_build_object('country', p.country, 'city', p.city, 'count', p.n)
                      order by p.n desc, p.country, p.city)
      from (
        select q.country,
               btrim(split_part(q.location, ',', 1)) as city,
               count(*) as n
        from public.opportunities q
        where q.status = 'open'
          and q.mode in ('onsite', 'hybrid')
          and q.country is not null
        group by q.country, btrim(split_part(q.location, ',', 1))
      ) p
    ), '[]'::json)
  )
  from public.opportunities o
  where o.status = 'open';
$$;

revoke execute on function public.radar_stats() from public;
grant execute on function public.radar_stats() to anon, authenticated;

drop policy "opportunities_select_authenticated" on public.opportunities;

create policy "opportunities_select_allowed"
  on public.opportunities
  for select
  to authenticated
  using (public.is_allowed());
