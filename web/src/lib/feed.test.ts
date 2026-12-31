import { createClient } from "@supabase/supabase-js";
import { describe, expect, it, vi } from "vitest";
import { countryOptions, getFeed } from "./feed";

const urls: URL[] = [];
vi.mock("./supabase/server", () => ({
  createServerSupabase: async () =>
    createClient("http://localhost", "anon", {
      global: {
        fetch: async (input: RequestInfo | URL) => {
          urls.push(new URL(String(input)));
          return new Response("[]", { headers: { "content-range": "*/0" } });
        },
      },
    }),
}));

describe("getFeed", () => {
  it("hides past deadlines from rows, tab counts and country list", async () => {
    const result = await getFeed({
      tab: "estagios", areas: [], mode: null, country: null,
      paidOnly: false, q: "", sort: "recentes", page: 1,
    });
    expect("error" in result).toBe(false);
    expect(urls).toHaveLength(4);
    for (const url of urls) {
      expect(url.searchParams.getAll("or")[0]).toMatch(/^\(deadline\.is\.null,deadline\.gte\.\d{4}-.*Z\)$/);
    }
  });
});

describe("countryOptions", () => {
  it("dedupes, drops null/unknown codes and sorts by Portuguese name", () => {
    expect(countryOptions(["FR", null, "DE", "FR", "ZZ", "ES", "AT"])).toEqual([
      "DE", // Alemanha
      "AT", // Áustria
      "ES", // Espanha
      "FR", // França
    ]);
  });
  it("folds the UK alias into GB", () => {
    expect(countryOptions(["UK", "GB", "IE"])).toEqual(["IE", "GB"]);
  });
});
