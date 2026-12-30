import Link from "next/link";
import { getFeed } from "@/lib/feed";
import { filtersToSearch, type Filters } from "@/lib/filters";
import FeedTabs from "./FeedTabs";
import FilterBar from "./FilterBar";
import LoadMore from "./LoadMore";
import OpportunityRow from "./OpportunityRow";

/** Invited visitors' feed: tabs, filters, notebook-line list and "Carregar mais". */
export default async function Feed({ filters }: { filters: Filters }) {
  const feed = await getFeed(filters);

  if ("error" in feed) {
    return (
      <section className="border-t-2 border-ink py-12">
        <p role="alert">
          Não foi possível carregar as oportunidades agora. Tente recarregar a página.
        </p>
      </section>
    );
  }

  const now = new Date();
  // "Limpar filtros" mantém só a aba atual
  const cleared = filtersToSearch({
    ...filters,
    areas: [],
    mode: null,
    country: null,
    paidOnly: false,
    q: "",
    sort: "recentes",
    page: 1,
  });

  return (
    <section aria-label="Oportunidades" className="pb-12">
      <FeedTabs filters={filters} counts={feed.counts} />
      <FilterBar filters={filters} countries={feed.countries} />
      {feed.rows.length === 0 ? (
        <div className="border-t-[1.5px] border-ink bg-paper py-12">
          <p>Nada encontrado com esses filtros.</p>
          <Link
            href={cleared ? `/?${cleared}` : "/"}
            replace
            scroll={false}
            className="mt-2 inline-block text-blue underline underline-offset-4"
          >
            Limpar filtros
          </Link>
        </div>
      ) : (
        <>
          <ul className="border-t-[1.5px] border-ink bg-paper">
            {feed.rows.map((row) => (
              <OpportunityRow key={row.id} row={row} now={now} />
            ))}
          </ul>
          {feed.hasMore && <LoadMore filters={filters} />}
        </>
      )}
    </section>
  );
}
