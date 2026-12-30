import { describe, expect, it } from "vitest";
import { ctaLabel, payBadge } from "./badges";

describe("payBadge", () => {
  it("prize for hackathons", () => {
    expect(payBadge({ kind: "hackathon", pay: "unknown", pay_detail: null, prize: "$1,700" })).toEqual({
      label: "PRÊMIO", detail: "$1,700", style: "prize",
    });
  });
  it("no badge for events without prize, never a pay badge", () => {
    expect(payBadge({ kind: "event", pay: "paid", pay_detail: "x", prize: null })).toBeNull();
  });
  it("paid with and without detail", () => {
    expect(payBadge({ kind: "internship", pay: "paid", pay_detail: null, prize: null })!.detail).toBe("valor não divulgado");
    expect(payBadge({ kind: "internship", pay: "paid", pay_detail: "€1.200/mês", prize: null })).toEqual({
      label: "REMUNERADO", detail: "€1.200/mês", style: "paid",
    });
  });
  it("unpaid and unknown", () => {
    expect(payBadge({ kind: "job_entry", pay: "unpaid", pay_detail: null, prize: null })).toEqual({
      label: "NÃO REMUNERADO", detail: null, style: "unpaid",
    });
    expect(payBadge({ kind: "research", pay: "unknown", pay_detail: null, prize: null })).toEqual({
      label: "NÃO INFORMADO", detail: null, style: "unknown",
    });
  });
});

describe("ctaLabel", () => {
  it("by kind", () => {
    expect(ctaLabel("internship")).toBe("Ver vaga e candidatar-se ↗");
    expect(ctaLabel("job_entry")).toBe("Ver vaga e candidatar-se ↗");
    expect(ctaLabel("research")).toBe("Ver vaga e candidatar-se ↗");
    expect(ctaLabel("hackathon")).toBe("Ver evento e inscrever-se ↗");
    expect(ctaLabel("competition")).toBe("Ver evento e inscrever-se ↗");
    expect(ctaLabel("event")).toBe("Ver evento e inscrever-se ↗");
  });
});
