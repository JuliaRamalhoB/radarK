"use client";

import { useRouter } from "next/navigation";
import { useEffect, useOptimistic, useRef, useState, useTransition } from "react";
import { filtersToSearch, type Filters, type ModeFilter } from "@/lib/filters";
import AreaMenu from "./AreaMenu";
import { chipClass } from "./chip";
import CountryMenu from "./CountryMenu";

const MODES: { value: ModeFilter; label: string }[] = [
  { value: "remoto", label: "Remoto" },
  { value: "presencial", label: "Presencial na Europa" },
  { value: "hibrido", label: "Híbrido" },
];

const SEARCH_DELAY_MS = 300;

/** Filter chips, search and sort. Every change replaces the URL (page goes back to 1). */
export default function FilterBar({
  filters,
  countries,
}: {
  filters: Filters;
  countries: string[];
}) {
  const router = useRouter();
  const [, startTransition] = useTransition();
  const [view, setView] = useOptimistic(filters);
  // filtros pedidos mais recentes: dois cliques seguidos não se anulam
  const latest = useRef(filters);
  useEffect(() => {
    latest.current = filters;
  }, [filters]);

  function apply(patch: Partial<Filters>) {
    const next: Filters = { ...latest.current, page: 1, ...patch };
    latest.current = next;
    const qs = filtersToSearch(next);
    startTransition(() => {
      setView(next);
      router.replace(qs ? `/?${qs}` : "/", { scroll: false });
    });
  }

  // busca com atraso de 300 ms; o texto local só segue a URL quando ela muda por fora
  const [text, setText] = useState(filters.q);
  const [seenQ, setSeenQ] = useState(filters.q);
  if (filters.q !== seenQ) {
    setSeenQ(filters.q);
    if (filters.q !== text.trim()) setText(filters.q);
  }
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null);
  useEffect(() => () => {
    if (timer.current) clearTimeout(timer.current);
  }, []);

  function onSearch(value: string) {
    setText(value);
    if (timer.current) clearTimeout(timer.current);
    timer.current = setTimeout(() => {
      if (value.trim() !== latest.current.q) apply({ q: value.trim() });
    }, SEARCH_DELAY_MS);
  }

  const events = view.tab === "eventos";

  return (
    <div className="flex flex-wrap items-center gap-3 py-6">
      <button
        type="button"
        aria-pressed={view.paidOnly}
        onClick={() => apply({ paidOnly: !view.paidOnly })}
        className={chipClass(view.paidOnly)}
      >
        {events ? "Só com prêmio" : "Só remuneradas"}
        {view.paidOnly && <span aria-hidden className="font-mono text-[12px]">×</span>}
      </button>

      {MODES.map((m) => {
        const on = view.mode === m.value;
        return (
          <button
            key={m.value}
            type="button"
            aria-pressed={on}
            onClick={() => apply({ mode: on ? null : m.value })}
            className={chipClass(on)}
          >
            {m.label}
            {on && <span aria-hidden className="font-mono text-[12px]">×</span>}
          </button>
        );
      })}

      <AreaMenu selected={view.areas} onChange={(areas) => apply({ areas })} />
      <CountryMenu
        countries={countries}
        selected={view.country}
        onChange={(country) => apply({ country })}
      />

      <input
        type="search"
        value={text}
        onChange={(e) => onSearch(e.target.value)}
        placeholder="Buscar por cargo, empresa ou palavra"
        aria-label="Buscar por cargo, empresa ou palavra"
        className="h-11 min-w-[240px] flex-1 basis-full border-0 border-b-[1.5px] border-ink bg-transparent px-1 text-[15px] placeholder:text-muted focus-visible:outline-offset-0 sm:basis-auto"
      />

      <div role="group" aria-label="Ordenar" className="flex">
        {(
          [
            ["recentes", "Mais recentes"],
            ["prazo", "Prazo mais próximo"],
          ] as const
        ).map(([value, label], i) => {
          const on = view.sort === value;
          return (
            <button
              key={value}
              type="button"
              aria-pressed={on}
              onClick={() => !on && apply({ sort: value })}
              className={`${chipClass(on)} ${i > 0 ? "-ml-[1.5px]" : ""}`}
            >
              {label}
            </button>
          );
        })}
      </div>
    </div>
  );
}
