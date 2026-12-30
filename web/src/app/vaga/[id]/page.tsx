import type { Metadata } from "next";
import Link from "next/link";
import { cache } from "react";
import { notFound, redirect } from "next/navigation";
import AuthButtons from "@/components/AuthButtons";
import Button from "@/components/Button";
import PayBadge from "@/components/feed/PayBadge";
import Header from "@/components/Header";
import NotInvited from "@/components/NotInvited";
import { getAccess } from "@/lib/access";
import { areaLabel } from "@/lib/areas";
import { ctaLabel, payBadge } from "@/lib/badges";
import { deadlineDetailPt, isClosed } from "@/lib/dates";
import { parseDetailId, safeHref } from "@/lib/ids";
import { tidyDescription } from "@/lib/text";
import { createServerSupabase } from "@/lib/supabase/server";
import type { Opportunity, WorkMode } from "@/lib/types";

const MODE_PT: Record<WorkMode, string | null> = {
  remote: "remoto",
  onsite: "presencial",
  hybrid: "híbrido",
  unknown: null,
};
const MONTHS = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"];

function datePt(iso: string): string {
  const d = new Date(iso);
  return `${d.getUTCDate()} ${MONTHS[d.getUTCMonth()]} ${d.getUTCFullYear()}`;
}

const getOpportunity = cache(async (rawId: string): Promise<Opportunity | null> => {
  const supabase = await createServerSupabase();
  const { data } = await supabase
    .from("opportunities")
    .select("*")
    .eq("id", parseDetailId(rawId))
    .maybeSingle();
  return (data as Opportunity | null) ?? null;
});

export async function generateMetadata({
  params,
}: {
  params: Promise<{ id: string }>;
}): Promise<Metadata> {
  const { id } = await params;
  const access = await getAccess();
  if (access.state !== "allowed") return { title: "RadarK" };
  const o = await getOpportunity(id);
  return { title: o ? `${o.title} — RadarK` : "RadarK" };
}

export default async function DetailPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const access = await getAccess();
  if (access.state === "anon") redirect("/");

  const header = <Header right={<AuthButtons email={access.email} />} />;
  if (access.state === "not_allowed") {
    return (
      <div className="mx-auto max-w-[1152px] px-6 sm:px-12">
        {header}
        <main>
          <NotInvited email={access.email} />
        </main>
      </div>
    );
  }

  const o = await getOpportunity(id);
  if (!o) notFound();

  const mode = MODE_PT[o.mode];
  const place = o.location ?? o.country;
  const facts: [string, string][] = [];
  if (place) facts.push(["Local", place]);
  if (mode) facts.push(["Modalidade", mode]);
  if (o.deadline) facts.push(["Prazo", deadlineDetailPt(o.deadline)]);
  facts.push(
    o.posted_at
      ? ["Publicado", datePt(o.posted_at)]
      : ["Visto pela primeira vez", datePt(o.first_seen_at)],
  );
  if (o.areas.length > 0) facts.push(["Áreas", o.areas.map(areaLabel).join(", ")]);
  facts.push(["Fonte", o.attribution || o.source]);

  return (
    <div className="mx-auto max-w-[1152px] px-6 sm:px-12">
      {header}
      <main className="py-8">
        <Link href="/" className="font-mono text-[13px] underline-offset-4 hover:text-blue hover:underline">
          ← Voltar
        </Link>
        <h1 className="mt-6 max-w-[24ch] font-serif text-[34px] leading-[1.1] sm:text-[48px]">
          {o.title}
        </h1>
        {o.organization && <p className="mt-2 text-[17px] text-muted">{o.organization}</p>}
        <div className="mt-6">
          <PayBadge badge={payBadge(o)} />
        </div>
        {isClosed(o, new Date()) && (
          <p className="mt-6 border-[1.5px] border-ink px-4 py-3">
            Esta oportunidade já não está aberta.
          </p>
        )}
        {safeHref(o.url) && (
          <div className="mt-6">
            <Button variant="primary" href={safeHref(o.url)!} external>
              {ctaLabel(o.kind)}
            </Button>
          </div>
        )}
        <dl className="mt-10 grid max-w-[70ch] grid-cols-[max-content_1fr] gap-x-6 gap-y-2 border-t-2 border-ink pt-6 font-mono text-[13px]">
          {facts.map(([k, v]) => (
            <div key={k} className="contents">
              <dt className="text-muted">{k}</dt>
              <dd className="break-words">{v}</dd>
            </div>
          ))}
        </dl>
        <div className="mt-10 max-w-[70ch] border-t-[1.5px] border-ink pt-6 whitespace-pre-line">
          {tidyDescription(o.description)}
        </div>
      </main>
    </div>
  );
}
