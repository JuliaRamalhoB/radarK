import Link from "next/link";
import type { ReactNode } from "react";

export default function Header({ right }: { right?: ReactNode }) {
  return (
    <header className="flex h-[72px] items-center justify-between border-b-2 border-ink">
      <Link href="/" className="font-serif text-[28px] tracking-[-0.5px]">
        Radar<span className="text-blue">K</span>
      </Link>
      <nav className="flex items-center gap-8">{right}</nav>
    </header>
  );
}
