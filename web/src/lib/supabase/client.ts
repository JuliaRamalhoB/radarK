import { createBrowserClient } from "@supabase/ssr";
import type { SupabaseClient } from "@supabase/supabase-js";
import { supabaseEnv } from "./env";

export function createBrowserSupabase(): SupabaseClient {
  const { url, key } = supabaseEnv();
  return createBrowserClient(url, key);
}
