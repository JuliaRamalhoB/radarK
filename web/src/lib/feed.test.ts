import { describe, expect, it } from "vitest";
import { countryOptions } from "./feed";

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
