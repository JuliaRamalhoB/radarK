import { createServerSupabase } from "./supabase/server";

export type Access =
  | { state: "anon" }
  | { state: "not_allowed"; email: string }
  | { state: "allowed"; email: string };

export function resolveAccess(
  user: { email?: string } | null,
  isAllowed: boolean,
): Access {
  if (!user) return { state: "anon" };
  const email = user.email ?? "";
  return isAllowed ? { state: "allowed", email } : { state: "not_allowed", email };
}

export async function getAccess(): Promise<Access> {
  const supabase = await createServerSupabase();
  const { data } = await supabase.auth.getUser();
  if (!data.user) return resolveAccess(null, false);
  const { data: allowed } = await supabase.rpc("is_allowed");
  return resolveAccess(data.user, allowed === true);
}
