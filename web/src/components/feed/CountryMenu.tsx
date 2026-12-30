"use client";

import { COUNTRY_NAMES_PT } from "@/lib/geo";
import { chipClass, menuOptionClass, menuPanelClass } from "./chip";
import { useDropdown } from "./useDropdown";

/** Single-choice country list; `countries` are ISO-2 codes found in open rows. */
export default function CountryMenu({
  countries,
  selected,
  onChange,
}: {
  countries: string[];
  selected: string | null;
  onChange: (country: string | null) => void;
}) {
  const { open, toggle, close, wrapRef, buttonRef, listRef, onListKeyDown } = useDropdown();
  const options: { code: string | null; label: string }[] = [
    { code: null, label: "Todos os países" },
    ...countries.map((c) => ({ code: c, label: COUNTRY_NAMES_PT[c] ?? c })),
  ];

  function pick(code: string | null) {
    onChange(code);
    close();
  }

  return (
    <div ref={wrapRef} className="relative max-w-full">
      <button
        ref={buttonRef}
        type="button"
        aria-haspopup="menu"
        aria-expanded={open}
        aria-controls="country-menu"
        onClick={toggle}
        className={chipClass(selected !== null)}
      >
        <span className="truncate">
          {selected ? `País: ${COUNTRY_NAMES_PT[selected] ?? selected}` : "País"}
        </span>
        <span className="font-mono text-[12px]">▾</span>
      </button>
      {open && (
        <div
          id="country-menu"
          ref={listRef}
          role="menu"
          aria-label="Países"
          onKeyDown={onListKeyDown}
          className={`${menuPanelClass} max-h-[396px] overflow-y-auto`}
        >
          {options.map((o) => {
            const on = o.code === selected;
            return (
              <button
                key={o.code ?? "all"}
                type="button"
                role="menuitemradio"
                aria-checked={on}
                data-option
                data-selected={on}
                onClick={() => pick(o.code)}
                className={`${menuOptionClass} ${on ? "font-semibold text-blue" : ""}`}
              >
                <span aria-hidden className="w-4 font-mono text-[12px]">
                  {on ? "●" : "○"}
                </span>
                {o.label}
              </button>
            );
          })}
        </div>
      )}
    </div>
  );
}
