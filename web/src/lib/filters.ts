import { AREAS } from "./areas";

export type Tab = "estagios" | "eventos";
export type ModeFilter = "remoto" | "presencial" | "hibrido";
export type Sort = "recentes" | "prazo";

export type Filters = {
  tab: Tab;
  areas: string[];
  mode: ModeFilter | null;
  country: string | null;
  paidOnly: boolean;
  q: string;
  sort: Sort;
  page: number;
};

type SearchInput = URLSearchParams | Record<string, string | string[] | undefined>;

const MODES: readonly ModeFilter[] = ["remoto", "presencial", "hibrido"];
// 33 páginas x 30 linhas = 990: o PostgREST devolve no máximo 1000 linhas por pedido
export const MAX_PAGE = 33;

function all(sp: SearchInput, key: string): string[] {
  if (sp instanceof URLSearchParams) return sp.getAll(key);
  const v = sp[key];
  if (v === undefined) return [];
  return Array.isArray(v) ? v : [v];
}

function first(sp: SearchInput, key: string): string | undefined {
  return all(sp, key)[0];
}

export function parseFilters(sp: SearchInput): Filters {
  const tab: Tab = first(sp, "tab") === "eventos" ? "eventos" : "estagios";

  const wanted = new Set(
    all(sp, "area").flatMap((v) => v.split(",").map((s) => s.trim())),
  );
  const areas = AREAS.map((a) => a.slug).filter((s) => wanted.has(s));

  const modeRaw = first(sp, "mode");
  const mode = MODES.find((m) => m === modeRaw) ?? null;

  const countryRaw = first(sp, "country");
  const country = countryRaw && /^[A-Z]{2}$/.test(countryRaw) ? countryRaw : null;

  const sort: Sort = first(sp, "sort") === "prazo" ? "prazo" : "recentes";

  const pageRaw = first(sp, "page");
  const parsed = pageRaw && /^-?\d+$/.test(pageRaw) ? parseInt(pageRaw, 10) : 1;
  const page = Math.min(MAX_PAGE, Math.max(1, parsed));

  return {
    tab,
    areas,
    mode,
    country,
    paidOnly: first(sp, "pay") === "paid",
    q: (first(sp, "q") ?? "").trim(),
    sort,
    page,
  };
}

export function filtersToSearch(f: Filters): string {
  const p = new URLSearchParams();
  if (f.tab !== "estagios") p.set("tab", f.tab);
  if (f.areas.length > 0) {
    const ordered = AREAS.map((a) => a.slug).filter((s) => f.areas.includes(s));
    p.set("area", ordered.join(","));
  }
  if (f.mode) p.set("mode", f.mode);
  if (f.country) p.set("country", f.country);
  if (f.paidOnly) p.set("pay", "paid");
  if (f.q) p.set("q", f.q);
  if (f.sort !== "recentes") p.set("sort", f.sort);
  if (f.page > 1) p.set("page", String(f.page));
  return p.toString();
}
