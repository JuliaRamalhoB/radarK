import { createServerSupabase } from "./supabase/server";
import type { RadarStats } from "./types";

/** Live counts and globe points from rpc radar_stats(); null on any failure. */
export async function getRadarStats(): Promise<RadarStats | null> {
  try {
    const supabase = await createServerSupabase();
    const { data, error } = await supabase.rpc("radar_stats");
    if (error || !data || typeof data.open !== "number") return null;
    return data as RadarStats;
  } catch {
    return null;
  }
}
