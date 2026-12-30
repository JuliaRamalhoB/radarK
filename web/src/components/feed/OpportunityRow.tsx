import Link from "next/link";
import Button from "@/components/Button";
import { areaLabel } from "@/lib/areas";
import { ctaLabel, payBadge } from "@/lib/badges";
import { deadlinePt, relativePt } from "@/lib/dates";
import type { FeedRow } from "@/lib/feed";
import { COUNTRY_NAMES_PT } from "@/lib/geo";
import { detailHref, safeHref } from "@/lib/ids";
import type { Kind, WorkMode } from "@/lib/types";
import PayBadge from "./PayBadge";

const EVENT_KINDS: readonly Kind[] = ["hackathon", "competition", "event"];
const MODE_PT: Record<WorkMode, string | null> = {
  remote: "remoto",
  onsite: "presencial",
  hybrid: "híbrido",
  unknown: null,
};

/** "Paris, FR": the city part of the location plus the ISO code; country name when there is no city. */
function placeLabel(location: string | null, country: string | null): string | null {
  const city = location?.split(",")[0].trim();
  if (city) return country ? `${city}, ${country}` : city;
  return country ? (COUNTRY_NAMES_PT[country] ?? country) : null;
}

/** One notebook line: when/where | title, organization, areas | badge | CTA. */
export default function OpportunityRow({ row, now }: { row: FeedRow; now: Date }) {
  const isEvent = EVENT_KINDS.includes(row.kind);
  const when =
    isEvent && row.deadline ? deadlinePt(row.deadline, now) : relativePt(row.first_seen_at, now);
  const place = placeLabel(row.location, row.country);
  const mode = MODE_PT[row.mode];

  return (
    <li className="flex flex-col gap-4 border-b border-ink/25 py-6 min-[900px]:grid min-[900px]:grid-cols-[120px_1fr_200px_260px] min-[900px]:items-start min-[900px]:gap-6">
      <div className="font-mono text-[13px] text-muted">
        <span className="block font-medium text-ink">{when}</span>
        {place && <span className="block break-words">{place}</span>}
        {mode && <span className="block">{mode}</span>}
      </div>
      <div className="min-w-0">
        <Link
          href={detailHref(row.id)}
          className="text-[17px] font-semibold underline-offset-4 hover:text-blue hover:underline"
        >
          {row.title}
        </Link>
        {row.organization && <div className="text-muted">{row.organization}</div>}
        {row.areas.length > 0 && (
          <ul className="mt-2 flex flex-wrap gap-2">
            {row.areas.slice(0, 3).map((a) => (
              <li
                key={a}
                className="border border-ink/35 px-2 font-mono text-[12px] leading-[22px]"
              >
                {areaLabel(a)}
              </li>
            ))}
          </ul>
        )}
      </div>
      <PayBadge badge={payBadge(row)} />
      <div className="flex min-[900px]:justify-end">
        {safeHref(row.url) && (
          <Button variant="primary" href={safeHref(row.url)!} external>
            {ctaLabel(row.kind)}
          </Button>
        )}
      </div>
    </li>
  );
}
