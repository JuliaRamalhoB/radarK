import { describe, expect, it } from "vitest";
import { deadlineDetailPt, deadlinePt, isClosed, relativePt } from "./dates";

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

describe("deadlineDetailPt", () => {
  it("shows the official closing hour in Lisbon time", () => {
    expect(deadlineDetailPt("2027-03-12T09:00:00+00:00")).toBe("12 mar 2027 às 09:00 (hora de Lisboa)");
    expect(deadlineDetailPt("2027-07-01T23:30:00+00:00")).toBe("2 jul 2027 às 00:30 (hora de Lisboa)");
  });
  it("shows only the date when there is no official hour", () => {
    expect(deadlineDetailPt("2027-03-12T00:00:00+00:00")).toBe("12 mar 2027");
    expect(deadlineDetailPt("2027-07-31T23:59:59+00:00")).toBe("31 jul 2027");
  });
});

describe("isClosed", () => {
  it("is closed by status or by a passed deadline", () => {
    expect(isClosed({ status: "closed", deadline: null }, now)).toBe(true);
    expect(isClosed({ status: "open", deadline: "2027-01-20T11:00:00Z" }, now)).toBe(true);
    expect(isClosed({ status: "open", deadline: "2027-01-20T13:00:00Z" }, now)).toBe(false);
    expect(isClosed({ status: "open", deadline: null }, now)).toBe(false);
  });
});
