import { describe, expect, it } from "vitest";
import { CITY_COORDS, COUNTRY_COORDS, COUNTRY_NAMES_PT, toMarkers } from "./geo";

describe("geo tables", () => {
  it("has enough cities and 41 countries (+ UK alias) with names", () => {
    expect(Object.keys(CITY_COORDS).length).toBeGreaterThanOrEqual(80);
    expect(Object.keys(COUNTRY_COORDS)).toHaveLength(42);
    expect(Object.keys(COUNTRY_NAMES_PT).sort()).toEqual(Object.keys(COUNTRY_COORDS).sort());
  });
  it("Portuguese names", () => {
    expect(COUNTRY_NAMES_PT.FR).toBe("França");
    expect(COUNTRY_NAMES_PT.GB).toBe("Reino Unido");
    expect(COUNTRY_NAMES_PT.DE).toBe("Alemanha");
  });
  it("UK is an alias of GB (the collector can emit either)", () => {
    expect(COUNTRY_COORDS.UK).toEqual(COUNTRY_COORDS.GB);
    expect(COUNTRY_NAMES_PT.UK).toBe("Reino Unido");
    const m = toMarkers([{ country: "UK", city: null, count: 1 }]);
    expect(m).toHaveLength(1);
    expect(m[0].location).toEqual(COUNTRY_COORDS.GB);
  });
  it("city keys are lowercase", () => {
    for (const k of Object.keys(CITY_COORDS)) expect(k).toBe(k.toLowerCase());
  });
});

describe("toMarkers", () => {
  it("merges the same city regardless of whitespace/case", () => {
    const m = toMarkers([
      { country: "FR", city: "Paris", count: 4 },
      { country: "FR", city: "Paris ", count: 1 },
    ]);
    expect(m).toHaveLength(1);
    expect(m[0].location).toEqual(CITY_COORDS.paris);
    expect(m[0].size).toBeCloseTo(0.02 + 0.004 * Math.sqrt(5));
  });
  it("falls back to country centroid, drops unknown", () => {
    const m = toMarkers([
      { country: "PT", city: null, count: 1 },
      { country: "PT", city: "Nowhereville", count: 1 },
      { country: "ZZ", city: null, count: 3 },
    ]);
    expect(m).toHaveLength(1);
    expect(m[0].location).toEqual(COUNTRY_COORDS.PT);
    expect(m[0].size).toBeCloseTo(0.02 + 0.004 * Math.sqrt(2));
  });
  it("keeps sizes between 0.02 and 0.05 so nearby cities stay distinct", () => {
    expect(toMarkers([{ country: "GB", city: "London", count: 10000 }])[0].size).toBe(0.05);
    const one = toMarkers([{ country: "FR", city: "Paris", count: 1 }])[0].size;
    expect(one).toBeGreaterThanOrEqual(0.02);
    expect(one).toBeLessThan(0.03);
  });
});
