import Link from "next/link";
import Header from "@/components/Header";

export default function NotFound() {
  return (
    <div className="mx-auto max-w-[1152px] px-6 sm:px-12">
      <Header />
      <main className="flex flex-col items-start gap-4 py-12">
        <p className="font-serif text-[28px]">Oportunidade não encontrada.</p>
        <Link href="/" className="text-blue underline underline-offset-4">
          ← Voltar para as oportunidades
        </Link>
      </main>
    </div>
  );
}
