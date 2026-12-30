# Task 2 report
Implemented supabase/migrations/20261230000100_access.sql: allowed_emails (RLS on, no policies/grants), is_allowed(), radar_stats(), policy swap to opportunities_select_allowed. Revoke from public before grants. All names schema-qualified, search_path ''.
Test: pglast parse -> ok. Not run against a live DB (no credentials).
Notes: "paid" = open rows with pay='paid'; points ordered by count desc; empty points -> []; rows with null location but non-null country give city null.
