import { describe, expect, it } from "vitest";
import { filtersToSearch, parseFilters, type Filters } from "./filters";

const DEFAULTS: Filters = {
  tab: "estagios", areas: [], mode: null, country: null,
  paidOnly: false, q: "", sort: "recentes", page: 1,
};

describe("parseFilters", () => {
  it("returns defaults for empty and invalid input", () => {
    expect(parseFilters({})).toEqual(DEFAULTS);
    expect(parseFilters({ area: "xyz", pay: "banana", page: "-3" })).toEqual(DEFAULTS);
    expect(parseFilters(new URLSearchParams("tab=x&mode=y&country=fr&sort=z&page=abc"))).toEqual(DEFAULTS);
  });
  it("parses valid values", () => {
    const f = parseFilters({
      tab: "eventos", area: ["design", "tecnologia,bogus"], mode: "remoto",
      country: "FR", pay: "paid", q: "  ai ", sort: "prazo", page: "3",
    });
    expect(f).toEqual({
      tab: "eventos", areas: ["tecnologia", "design"], mode: "remoto", country: "FR",
      paidOnly: true, q: "ai", sort: "prazo", page: 3,
    });
  });
  it("clamps page to 1..50", () => {
    expect(parseFilters({ page: "999" }).page).toBe(50);
    expect(parseFilters({ page: "0" }).page).toBe(1);
  });
  it("accepts URLSearchParams with repeated areas", () => {
    expect(parseFilters(new URLSearchParams("area=design&area=saude")).areas).toEqual(["design", "saude"]);
  });
});

describe("filtersToSearch", () => {
  it("omits defaults", () => {
    expect(filtersToSearch(DEFAULTS)).toBe("");
  });
  it("is stable and round-trips", () => {
    const f: Filters = {
      tab: "eventos", areas: ["design", "tecnologia"], mode: "hibrido", country: "DE",
      paidOnly: true, q: "robótica", sort: "prazo", page: 2,
    };
    const s = filtersToSearch(f);
    expect(s.startsWith("tab=eventos&area=tecnologia%2Cdesign&mode=hibrido&country=DE&pay=paid&q=")).toBe(true);
    expect(s.endsWith("&sort=prazo&page=2")).toBe(true);
    expect(parseFilters(new URLSearchParams(s))).toEqual({ ...f, areas: ["tecnologia", "design"] });
  });
});
