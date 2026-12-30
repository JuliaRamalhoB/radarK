import Link from "next/link";
import { filtersToSearch, type Filters, type Tab } from "@/lib/filters";

const TABS: { tab: Tab; label: string }[] = [
  { tab: "estagios", label: "Estágios e vagas de entrada" },
  { tab: "eventos", label: "Hackathons e competições" },
];

const fmt = new Intl.NumberFormat("pt-BR");

/** The two feed tabs with their open counts; switching keeps the other filters. */
export default function FeedTabs({
  filters,
  counts,
}: {
  filters: Filters;
  counts: Record<Tab, number>;
}) {
  return (
    <nav
      aria-label="Tipo de oportunidade"
      className="mt-6 flex flex-col border-2 border-ink sm:flex-row sm:border-0 sm:border-b-2"
    >
      {TABS.map(({ tab, label }) => {
        const on = filters.tab === tab;
        const qs = filtersToSearch({ ...filters, tab, page: 1 });
        return (
          <Link
            key={tab}
            href={qs ? `/?${qs}` : "/"}
            replace
            scroll={false}
            aria-current={on ? "page" : undefined}
            className={`flex h-12 items-center justify-between gap-3 px-6 font-semibold whitespace-nowrap sm:-mb-[2px] sm:justify-start sm:border-2 sm:border-b-0 ${
              on
                ? "bg-ink text-paper sm:border-ink sm:bg-paper sm:text-ink"
                : "hover:text-blue sm:border-transparent"
            }`}
          >
            {label}
            <span
              className={`font-mono text-[13px] font-normal ${on ? "text-paper sm:text-muted" : "text-muted"}`}
            >
              {fmt.format(counts[tab])}
            </span>
          </Link>
        );
      })}
    </nav>
  );
}
