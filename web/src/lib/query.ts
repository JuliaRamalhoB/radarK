import type { Filters } from "./filters";

export const PAGE_SIZE = 30;

/** Minimal chainable surface of the Supabase query builder used by the feed. */
export interface FeedQueryLike {
  eq(column: string, value: string): FeedQueryLike;
  in(column: string, values: string[]): FeedQueryLike;
  overlaps(column: string, values: string[]): FeedQueryLike;
  not(column: string, operator: string, value: unknown): FeedQueryLike;
  or(filters: string): FeedQueryLike;
  order(column: string, options: { ascending: boolean; nullsFirst?: boolean }): FeedQueryLike;
  range(from: number, to: number): FeedQueryLike;
}

const EVENT_KINDS = ["hackathon", "competition", "event"];
const JOB_KINDS = ["internship", "job_entry", "research"];

function escapeSearch(raw: string): string {
  return raw
    .replace(/[,()*"'`]/g, " ")
    .replace(/[\\%_]/g, (c) => `\\${c}`)
    .replace(/\s+/g, " ")
    .trim();
}

/**
 * Open rows whose deadline has not passed: the collector only closes them every few hours.
 * A later `.or()` (the search) is ANDed with this one by PostgREST.
 */
export function onlyOpen<Q>(q: Q, now: Date): Q {
  // cast em vez de constraint: os tipos do Supabase são demasiado fundos para o TypeScript comparar
  return (q as unknown as FeedQueryLike)
    .eq("status", "open")
    .or(`deadline.is.null,deadline.gte.${now.toISOString()}`) as unknown as Q;
}

export function buildFeedQuery<Q extends FeedQueryLike>(q: Q, f: Filters, now: Date = new Date()): Q {
  let cur: FeedQueryLike = onlyOpen(q, now);
  const events = f.tab === "eventos";
  cur = cur.in("kind", events ? EVENT_KINDS : JOB_KINDS);

  if (f.areas.length > 0) cur = cur.overlaps("areas", f.areas);

  if (f.mode === "remoto") cur = cur.eq("mode", "remote");
  else if (f.mode === "presencial") cur = cur.in("mode", ["onsite", "hybrid"]);
  else if (f.mode === "hibrido") cur = cur.eq("mode", "hybrid");

  // o coletor pode gravar o Reino Unido como "GB" ou "UK"
  if (f.country === "GB" || f.country === "UK") cur = cur.in("country", ["GB", "UK"]);
  else if (f.country) cur = cur.eq("country", f.country);

  if (f.paidOnly) {
    cur = events ? cur.not("prize", "is", null) : cur.eq("pay", "paid");
  }

  const term = escapeSearch(f.q);
  if (term) cur = cur.or(`title.ilike.*${term}*,organization.ilike.*${term}*`);

  cur =
    f.sort === "prazo"
      ? cur.order("deadline", { ascending: true, nullsFirst: false })
      : cur.order("first_seen_at", { ascending: false });
  // desempate estável: sem ele, "Carregar mais" pode repetir ou saltar linhas
  cur = cur.order("id", { ascending: true });

  cur = cur.range(0, f.page * PAGE_SIZE - 1);
  return cur as Q;
}
