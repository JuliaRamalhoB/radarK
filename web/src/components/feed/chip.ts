/** Filter chip: 44px tall, square, 1.5px ink outline; active = ink fill, paper text. */
export function chipClass(active: boolean): string {
  return `inline-flex h-11 max-w-full shrink-0 items-center gap-2 whitespace-nowrap border-[1.5px] border-ink px-3.5 text-[14px] ${
    active ? "bg-ink text-paper" : "bg-paper text-ink hover:bg-ink hover:text-paper"
  }`;
}

/** Popup panel under a chip (AreaMenu, CountryMenu). */
export const menuPanelClass =
  "absolute top-[52px] left-0 z-10 flex w-[320px] max-w-[calc(100vw-48px)] flex-col border-2 border-ink bg-paper px-4 py-3";

/** One option line inside the popup panel. */
export const menuOptionClass =
  "flex h-9 w-full cursor-pointer items-center gap-3 text-left text-[14px] whitespace-nowrap";
