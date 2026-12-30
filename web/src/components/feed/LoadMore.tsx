"use client";

import { useRouter } from "next/navigation";
import { useTransition } from "react";
import { filtersToSearch, type Filters } from "@/lib/filters";

/** "Carregar mais": bumps `page` in the URL; the server returns the longer list. */
export default function LoadMore({ filters }: { filters: Filters }) {
  const router = useRouter();
  const [pending, startTransition] = useTransition();

  function more() {
    const qs = filtersToSearch({ ...filters, page: filters.page + 1 });
    startTransition(() => router.replace(`/?${qs}`, { scroll: false }));
  }

  return (
    <div className="flex justify-center py-12">
      <button
        type="button"
        onClick={more}
        disabled={pending}
        aria-busy={pending}
        className="inline-flex h-12 w-full items-center justify-center border-2 border-ink bg-paper px-6 text-[15px] font-semibold whitespace-nowrap text-ink hover:bg-ink hover:text-paper disabled:cursor-wait sm:w-auto"
      >
        {pending ? "Carregando…" : "Carregar mais"}
      </button>
    </div>
  );
}
