import type { Kind, Opportunity } from "./types";

export type PayBadge = {
  label: string;
  detail: string | null;
  style: "paid" | "unpaid" | "unknown" | "prize";
};

const EVENT_KINDS: readonly Kind[] = ["hackathon", "competition", "event"];

export function payBadge(
  o: Pick<Opportunity, "kind" | "pay" | "pay_detail" | "prize">,
): PayBadge | null {
  if (EVENT_KINDS.includes(o.kind)) {
    return o.prize ? { label: "PRÊMIO", detail: o.prize, style: "prize" } : null;
  }
  if (o.pay === "paid") {
    return {
      label: "REMUNERADO",
      detail: o.pay_detail || "valor não divulgado",
      style: "paid",
    };
  }
  if (o.pay === "unpaid") {
    return { label: "NÃO REMUNERADO", detail: null, style: "unpaid" };
  }
  return { label: "NÃO INFORMADO", detail: null, style: "unknown" };
}

export function ctaLabel(kind: Kind): string {
  return EVENT_KINDS.includes(kind)
    ? "Ver evento e inscrever-se ↗"
    : "Ver vaga e candidatar-se ↗";
}
