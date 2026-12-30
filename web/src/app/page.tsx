import AuthButtons from "@/components/AuthButtons";
import Header from "@/components/Header";
import Hero from "@/components/Hero";
import { getAccess } from "@/lib/access";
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
      </main>
    </div>
  );
}
