"use client";

import { AREAS, summarizeAreas } from "@/lib/areas";
import { chipClass, menuOptionClass, menuPanelClass } from "./chip";
import { useDropdown } from "./useDropdown";

const boxClass = "h-4 w-4 shrink-0 accent-blue";

export default function AreaMenu({
  selected,
  onChange,
}: {
  selected: string[];
  onChange: (areas: string[]) => void;
}) {
  const { open, toggle, wrapRef, buttonRef, listRef, onListKeyDown } = useDropdown();
  const none = selected.length === 0;

  function flip(slug: string) {
    onChange(
      selected.includes(slug) ? selected.filter((s) => s !== slug) : [...selected, slug],
    );
  }

  return (
    <div ref={wrapRef} className="relative max-w-full">
      <button
        ref={buttonRef}
        type="button"
        aria-haspopup="true"
        aria-expanded={open}
        aria-controls="area-menu"
        onClick={toggle}
        className={chipClass(!none)}
      >
        <span className="truncate">{none ? "Área" : `Área: ${summarizeAreas(selected)}`}</span>
        <span className="font-mono text-[12px]">▾</span>
      </button>
      {open && (
        <div
          id="area-menu"
          ref={listRef}
          role="group"
          aria-label="Áreas"
          onKeyDown={onListKeyDown}
          className={menuPanelClass}
        >
          <label className={menuOptionClass}>
            <input
              type="checkbox"
              data-option
              data-selected={none}
              checked={none}
              onChange={() => onChange([])}
              className={boxClass}
            />
            Todas as áreas
          </label>
          {AREAS.map((a) => {
            const on = selected.includes(a.slug);
            return (
              <label key={a.slug} className={menuOptionClass}>
                <input
                  type="checkbox"
                  data-option
                  data-selected={on}
                  checked={on}
                  onChange={() => flip(a.slug)}
                  className={boxClass}
                />
                {a.label}
              </label>
            );
          })}
        </div>
      )}
    </div>
  );
}
