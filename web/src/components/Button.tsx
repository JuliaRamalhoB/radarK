import Link from "next/link";
import type { ReactNode } from "react";

type ButtonProps = {
  variant?: "primary" | "outline";
  href?: string;
  onClick?: () => void;
  external?: boolean;
  fullWidthOnMobile?: boolean;
  children: ReactNode;
};

const base =
  "inline-flex h-12 items-center justify-center gap-2.5 whitespace-nowrap border-2 px-6 text-[15px] font-semibold";

const variants = {
  // primário: largo (100%) em telas < 640px, nunca quebra o texto em duas linhas
  primary:
    "border-blue bg-blue text-white hover:border-ink hover:bg-ink",
  outline: "border-ink bg-paper text-ink hover:bg-ink hover:text-paper",
};

export default function Button({
  variant = "outline",
  href,
  onClick,
  external,
  fullWidthOnMobile = true,
  children,
}: ButtonProps) {
  const wide =
    variant === "primary" && fullWidthOnMobile ? "w-full sm:w-auto " : "";
  const className = `${base} ${wide}${variants[variant]}`;

  if (href && external) {
    return (
      <a
        href={href}
        target="_blank"
        rel="noopener noreferrer"
        className={className}
      >
        {children}
      </a>
    );
  }
  if (href) {
    return (
      <Link href={href} className={className}>
        {children}
      </Link>
    );
  }
  return (
    <button type="button" onClick={onClick} className={className}>
      {children}
    </button>
  );
}
