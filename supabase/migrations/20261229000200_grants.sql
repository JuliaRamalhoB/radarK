-- Newer Supabase projects do not grant table privileges to the API roles
-- automatically. The collector writes with service_role; signed-in users
-- only read (RLS policy "opportunities readable by signed-in users").
grant select, insert, update, delete on table public.opportunities to service_role;
grant select on table public.opportunities to authenticated;
