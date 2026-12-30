import { MAX_PAGE, type Filters } from "./filters";
import { COUNTRY_NAMES_PT } from "./geo";
import { buildFeedQuery, onlyOpen, type FeedQueryLike } from "./query";
import { createServerSupabase } from "./supabase/server";
import type { Opportunity } from "./types";

/** Colunas que a lista mostra (a descrição fica para a página de detalhe). */
export type FeedRow = Pick<
  Opportunity,
  | "id" | "kind" | "title" | "organization" | "url" | "location" | "country"
  | "mode" | "areas" | "deadline" | "prize" | "pay" | "pay_detail" | "first_seen_at"
>;

export type FeedResult =
  | {
      rows: FeedRow[];
      hasMore: boolean;
      counts: { estagios: number; eventos: number };
      /** países (ISO-2) presentes nas linhas abertas, em ordem alfabética do nome em PT */
      countries: string[];
    }
  | { error: true };

const FEED_COLUMNS =
  "id,kind,title,organization,url,location,country,mode,areas,deadline,prize,pay,pay_detail,first_seen_at";
const JOB_KINDS = ["internship", "job_entry", "research"];
const EVENT_KINDS = ["hackathon", "competition", "event"];

/** Dedupe, keep only known countries ("UK" folds into "GB"), sort by PT name. */
export function countryOptions(codes: (string | null)[]): string[] {
  const set = new Set<string>();
  for (const c of codes) {
    if (!c) continue;
    const code = c === "UK" ? "GB" : c;
    if (COUNTRY_NAMES_PT[code]) set.add(code);
  }
  return [...set].sort((a, b) =>
    COUNTRY_NAMES_PT[a].localeCompare(COUNTRY_NAMES_PT[b], "pt"),
  );
}

/** Feed rows, tab counts and country list, read with the visitor's session (RLS gates access). */
export async function getFeed(f: Filters): Promise<FeedResult> {
  try {
    const supabase = await createServerSupabase();
    const table = () => supabase.from("opportunities");
    const now = new Date();
    const openCount = (kinds: string[]) =>
      onlyOpen(table().select("id", { count: "exact", head: true }), now).in("kind", kinds);

    const feedQuery = buildFeedQuery(
      table().select(FEED_COLUMNS, { count: "exact" }) as unknown as FeedQueryLike,
      f,
      now,
    ) as unknown as PromiseLike<{ data: FeedRow[] | null; count: number | null; error: unknown }>;

    const [feed, jobs, events, countries] = await Promise.all([
      feedQuery,
      openCount(JOB_KINDS),
      openCount(EVENT_KINDS),
      // o PostgREST corta em 1000 linhas; pedimos o máximo de forma explícita (ver fase 2b: mover para um rpc)
      onlyOpen(table().select("country"), now).not("country", "is", null).range(0, 999),
    ]);

    if (feed.error || jobs.error || events.error || countries.error || !feed.data) {
      return { error: true };
    }
    const rows = feed.data;
    return {
      rows,
      hasMore: (feed.count ?? 0) > rows.length && f.page < MAX_PAGE,
      counts: { estagios: jobs.count ?? 0, eventos: events.count ?? 0 },
      countries: countryOptions(
        (countries.data as { country: string | null }[]).map((r) => r.country),
      ),
    };
  } catch {
    return { error: true };
  }
}
