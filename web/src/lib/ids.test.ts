import { describe, expect, it } from "vitest";
import { detailHref, parseDetailId, safeHref } from "./ids";

describe("ids", () => {
  it("round-trips ids with colons", () => {
    expect(detailHref("devpost:32026")).toBe("/vaga/devpost%3A32026");
    expect(parseDetailId(detailHref("devpost:32026").split("/").pop()!)).toBe("devpost:32026");
  });
  it("does not throw on malformed input", () => {
    expect(parseDetailId("%E0%A4%A")).toBe("%E0%A4%A");
  });

  it("safeHref keeps only http(s) urls", () => {
    expect(safeHref("https://a.com/x?y=1")).toBe("https://a.com/x?y=1");
    expect(safeHref("http://a.com")).toBe("http://a.com");
    expect(safeHref("javascript:alert(1)")).toBeNull();
    expect(safeHref(" JavaScript:alert(1)")).toBeNull();
    expect(safeHref("data:text/html,hi")).toBeNull();
    expect(safeHref("/vaga/1")).toBeNull();
    expect(safeHref("")).toBeNull();
    expect(safeHref(null)).toBeNull();
  });
});
