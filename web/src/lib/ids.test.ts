import { describe, expect, it } from "vitest";
import { detailHref, parseDetailId } from "./ids";

describe("ids", () => {
  it("round-trips ids with colons", () => {
    expect(detailHref("devpost:32026")).toBe("/vaga/devpost%3A32026");
    expect(parseDetailId(detailHref("devpost:32026").split("/").pop()!)).toBe("devpost:32026");
  });
  it("does not throw on malformed input", () => {
    expect(parseDetailId("%E0%A4%A")).toBe("%E0%A4%A");
  });
});
