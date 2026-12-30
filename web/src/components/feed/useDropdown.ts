import { useEffect, useRef, useState, type KeyboardEvent } from "react";

/**
 * Popup list behaviour shared by AreaMenu and CountryMenu: closes on Escape or
 * outside click, keeps focus inside the list while open (Tab cycles) and lets
 * the arrow keys move between options.
 */
export function useDropdown() {
  const [open, setOpen] = useState(false);
  const wrapRef = useRef<HTMLDivElement>(null);
  const buttonRef = useRef<HTMLButtonElement>(null);
  const listRef = useRef<HTMLDivElement>(null);

  function options(): HTMLElement[] {
    return Array.from(
      listRef.current?.querySelectorAll<HTMLElement>("[data-option]") ?? [],
    );
  }

  useEffect(() => {
    if (!open) return;
    // no celular a lista pode passar da borda direita: puxa-a para dentro
    const panel = listRef.current;
    if (panel) {
      const overflow = panel.getBoundingClientRect().right - (document.documentElement.clientWidth - 24);
      if (overflow > 0) panel.style.left = `${-overflow}px`;
    }
    const items = Array.from(
      listRef.current?.querySelectorAll<HTMLElement>("[data-option]") ?? [],
    );
    (items.find((el) => el.dataset.selected === "true") ?? items[0])?.focus();

    function onPointerDown(e: PointerEvent) {
      if (!wrapRef.current?.contains(e.target as Node)) setOpen(false);
    }
    document.addEventListener("pointerdown", onPointerDown);
    return () => document.removeEventListener("pointerdown", onPointerDown);
  }, [open]);

  function onListKeyDown(e: KeyboardEvent) {
    const items = options();
    const i = items.indexOf(document.activeElement as HTMLElement);
    const focusAt = (n: number) => items[(n + items.length) % items.length]?.focus();

    if (e.key === "Escape") {
      e.preventDefault();
      setOpen(false);
      buttonRef.current?.focus();
    } else if (e.key === "ArrowDown") {
      e.preventDefault();
      focusAt(i + 1);
    } else if (e.key === "ArrowUp") {
      e.preventDefault();
      focusAt(i - 1);
    } else if (e.key === "Home") {
      e.preventDefault();
      focusAt(0);
    } else if (e.key === "End") {
      e.preventDefault();
      focusAt(items.length - 1);
    } else if (e.key === "Tab") {
      e.preventDefault();
      focusAt(e.shiftKey ? i - 1 : i + 1);
    }
  }

  return {
    open,
    toggle: () => setOpen((o) => !o),
    /** close and hand focus back to the chip */
    close: () => {
      setOpen(false);
      buttonRef.current?.focus();
    },
    wrapRef,
    buttonRef,
    listRef,
    onListKeyDown,
  };
}
