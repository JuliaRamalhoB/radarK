import { describe, expect, it } from "vitest";
import type { Filters } from "./filters";
import { buildFeedQuery, PAGE_SIZE, type FeedQueryLike } from "./query";

type Call = [string, ...unknown[]];

function fake() {
  const calls: Call[] = [];
  const q: FeedQueryLike = new Proxy({} as FeedQueryLike, {
    get: (_t, name: string) => (...args: unknown[]) => {
      calls.push([name, ...args]);
      return q;
    },
  });
  return { q, calls };
}

const base: Filters = {
  tab: "estagios", areas: [], mode: null, country: null,
  paidOnly: false, q: "", sort: "recentes", page: 1,
};

function run(over: Partial<Filters>) {
  const { q, calls } = fake();
  buildFeedQuery(q, { ...base, ...over });
  return calls;
}

describe("buildFeedQuery", () => {
  it("applies defaults", () => {
    expect(run({})).toEqual([
      ["eq", "status", "open"],
      ["in", "kind", ["internship", "job_entry", "research"]],
      ["order", "first_seen_at", { ascending: false }],
      ["order", "id", { ascending: true }],
      ["range", 0, PAGE_SIZE - 1],
    ]);
  });
  it("orders by id after the main sort so pages stay stable", () => {
    const orders = run({ sort: "prazo" }).filter((c) => c[0] === "order");
    expect(orders).toEqual([
      ["order", "deadline", { ascending: true, nullsFirst: false }],
      ["order", "id", { ascending: true }],
    ]);
  });
  it("eventos tab, areas, country, paid", () => {
    const calls = run({ tab: "eventos", areas: ["design"], country: "FR", paidOnly: true, page: 2 });
    expect(calls).toContainEqual(["in", "kind", ["hackathon", "competition", "event"]]);
    expect(calls).toContainEqual(["overlaps", "areas", ["design"]]);
    expect(calls).toContainEqual(["eq", "country", "FR"]);
    expect(calls).toContainEqual(["not", "prize", "is", null]);
    expect(calls).toContainEqual(["range", 0, 2 * PAGE_SIZE - 1]);
  });
  it("country GB also matches the UK alias", () => {
    expect(run({ country: "GB" })).toContainEqual(["in", "country", ["GB", "UK"]]);
    expect(run({ country: "UK" })).toContainEqual(["in", "country", ["GB", "UK"]]);
  });
  it("paid on estagios", () => {
    expect(run({ paidOnly: true })).toContainEqual(["eq", "pay", "paid"]);
  });
  it("modes", () => {
    expect(run({ mode: "remoto" })).toContainEqual(["eq", "mode", "remote"]);
    expect(run({ mode: "presencial" })).toContainEqual(["in", "mode", ["onsite", "hybrid"]]);
    expect(run({ mode: "hibrido" })).toContainEqual(["eq", "mode", "hybrid"]);
  });
  it("sort prazo", () => {
    expect(run({ sort: "prazo" })).toContainEqual(["order", "deadline", { ascending: true, nullsFirst: false }]);
  });
  it("escapes search text", () => {
    const or = run({ q: "50%_off, (x)" }).find((c) => c[0] === "or")!;
    const s = or[1] as string;
    expect(s).toContain("50\\%\\_off");
    const inner = s.replace(/^title\.ilike\.\*/, "").replace(/\*,organization\.ilike\.\*.*$/, "");
    expect(inner).not.toMatch(/[,()]/);
    expect(s.startsWith("title.ilike.*")).toBe(true);
    expect(s).toContain(",organization.ilike.*");
  });
  it("skips or when search is empty after escaping", () => {
    expect(run({ q: ",()*" }).some((c) => c[0] === "or")).toBe(false);
  });
});
