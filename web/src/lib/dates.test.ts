import { describe, expect, it } from "vitest";
import { deadlinePt, relativePt } from "./dates";

const now = new Date("2027-01-20T12:00:00Z");
const ago = (d: number) => new Date(now.getTime() - d * 86_400_000).toISOString();

describe("relativePt", () => {
  it("buckets", () => {
    expect(relativePt(ago(0), now)).toBe("hoje");
    expect(relativePt(ago(1), now)).toBe("ontem");
    expect(relativePt(ago(5), now)).toBe("há 5 dias");
    expect(relativePt(ago(13), now)).toBe("há 13 dias");
    expect(relativePt(ago(14), now)).toBe("há 2 semanas");
    expect(relativePt(ago(59), now)).toBe("há 8 semanas");
    expect(relativePt(ago(60), now)).toBe("há 2 meses");
    expect(relativePt(ago(200), now)).toBe("há 6 meses");
  });
  it("future dates read as hoje", () => {
    expect(relativePt(ago(-3), now)).toBe("hoje");
  });
});

describe("deadlinePt", () => {
  it("same year, other year, past", () => {
    expect(deadlinePt("2027-03-18T10:00:00Z", now)).toBe("prazo 18 mar");
    expect(deadlinePt("2028-01-18T10:00:00Z", now)).toBe("prazo 18 jan 2028");
    expect(deadlinePt("2027-01-10T10:00:00Z", now)).toBe("prazo encerrado");
  });
});
