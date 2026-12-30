import Globe from "./Globe";
import { toMarkers } from "@/lib/geo";
import type { RadarStats } from "@/lib/types";

const fmt = new Intl.NumberFormat("pt-BR");

function Stat({ value, label }: { value: number | undefined; label: string }) {
  return (
    <div className="font-mono">
      <span className="block font-serif text-[64px] leading-[72px] text-ink">
        {value === undefined ? "—" : fmt.format(value)}
      </span>
      <span className="block text-[13px] text-muted">{label}</span>
    </div>
  );
}

export default function Hero({ stats }: { stats: RadarStats | null }) {
  const markers = toMarkers(stats?.points ?? []);
  return (
    <section className="relative flex flex-col gap-12 py-12 min-[900px]:grid min-[900px]:h-[576px] min-[900px]:grid-cols-[1fr_480px_1fr] min-[900px]:items-center min-[900px]:gap-0 min-[900px]:py-0">
      <div className="min-[900px]:self-start min-[900px]:pt-[72px]">
        <h1 className="font-serif text-[44px] leading-[48px] font-normal tracking-[-1px]">
          Estágios e hackathons
          <br />
          que <em className="text-blue not-italic">encaixam</em>
          <br />
          em você.
        </h1>
        <p className="mt-6 max-w-[300px] text-muted">
          Procuramos em empresas, universidades e plataformas de eventos a cada 6
          horas. Você só vê o que serve.
        </p>
      </div>

      <div className="flex w-full flex-col items-center gap-3">
        <Globe markers={markers} />
        <span className="font-mono text-[12px] text-blue min-[900px]:hidden">
          pontos azuis = onde há oportunidades
        </span>
      </div>

      <div className="flex flex-col gap-6 min-[900px]:self-end min-[900px]:justify-self-end min-[900px]:pb-[72px] min-[900px]:text-right">
        <Stat value={stats?.open} label="oportunidades abertas agora" />
        <Stat value={stats?.paid} label="com remuneração confirmada" />
      </div>

      {/* nota à mão, ligada ao globo por um traço (só no desktop) */}
      <span className="absolute top-[120px] left-[calc(50%+150px)] hidden font-mono text-[12px] text-blue before:absolute before:top-3 before:-left-14 before:w-12 before:border-t-[1.5px] before:border-blue before:content-[''] min-[900px]:inline">
        pontos azuis = onde há oportunidades
      </span>
    </section>
  );
}
