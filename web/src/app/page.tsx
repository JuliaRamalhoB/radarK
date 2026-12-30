import { Suspense } from "react";
import AuthButtons from "@/components/AuthButtons";
import Feed from "@/components/feed/Feed";
import Header from "@/components/Header";
import Hero from "@/components/Hero";
import { getAccess } from "@/lib/access";
import { parseFilters } from "@/lib/filters";
import { getRadarStats } from "@/lib/stats";

export default async function Home({
  searchParams,
}: {
  searchParams: Promise<{ [key: string]: string | string[] | undefined }>;
}) {
  const [access, stats, params] = await Promise.all([
    getAccess(),
    getRadarStats(),
    searchParams,
  ]);
  const email = access.state === "anon" ? null : access.email;

  return (
    <div className="mx-auto max-w-[1152px] px-6 sm:px-12">
      <Header right={<AuthButtons email={email} />} />
      {params.erro === "login" && (
        <p role="alert" className="border-b-[1.5px] border-ink py-3">
          Não foi possível entrar. Tente de novo.
        </p>
      )}
      <main>
        <Hero stats={stats} />
        {access.state === "allowed" && (
          <Suspense
            fallback={
              <p className="border-t-2 border-ink py-12 font-mono text-[13px] text-muted">
                carregando oportunidades…
              </p>
            }
          >
            <Feed filters={parseFilters(params)} />
          </Suspense>
        )}
        {access.state === "not_allowed" && (
          <section className="flex flex-col items-start gap-6 border-t-2 border-ink py-12">
            <p>
              Seu e-mail ainda não está na lista de convidados. Peça acesso a quem te
              enviou o link.
            </p>
            <AuthButtons email={access.email} />
          </section>
        )}
      </main>
    </div>
  );
}
