import type { PayBadge as Badge } from "@/lib/badges";

const styles: Record<Badge["style"], string> = {
  paid: "bg-blue text-white",
  prize: "bg-blue text-white",
  unpaid: "border-[1.5px] border-ink",
  unknown: "border-[1.5px] border-dashed border-muted text-muted",
};

export default function PayBadge({ badge }: { badge: Badge | null }) {
  if (!badge) return null;
  return (
    <div>
      <span
        className={`inline-block px-2.5 font-mono text-[12px] leading-[26px] font-medium tracking-[0.5px] whitespace-nowrap ${styles[badge.style]}`}
      >
        {badge.label}
      </span>
      {badge.detail && (
        <span className="mt-1 block font-mono text-[13px]">{badge.detail}</span>
      )}
    </div>
  );
}
