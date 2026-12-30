const DAY_MS = 86_400_000;
const MONTHS = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"];

export function relativePt(iso: string, now: Date): string {
  const days = Math.max(0, Math.floor((now.getTime() - new Date(iso).getTime()) / DAY_MS));
  if (days === 0) return "hoje";
  if (days === 1) return "ontem";
  if (days < 14) return `há ${days} dias`;
  if (days < 60) return `há ${Math.floor(days / 7)} semanas`;
  return `há ${Math.floor(days / 30)} meses`;
}

export function deadlinePt(iso: string, now: Date): string {
  const d = new Date(iso);
  if (d.getTime() < now.getTime()) return "prazo encerrado";
  const base = `prazo ${d.getUTCDate()} ${MONTHS[d.getUTCMonth()]}`;
  return d.getUTCFullYear() === now.getUTCFullYear() ? base : `${base} ${d.getUTCFullYear()}`;
}

export function isClosed(o: { status: string; deadline: string | null }, now: Date): boolean {
  return o.status === "closed" || (o.deadline !== null && new Date(o.deadline) < now);
}

const LISBON = new Intl.DateTimeFormat("en-GB", {
  timeZone: "Europe/Lisbon",
  year: "numeric",
  month: "numeric",
  day: "numeric",
  hour: "2-digit",
  minute: "2-digit",
  hourCycle: "h23",
});

/** Full deadline for the detail page. Midnight and 23:59:59 UTC mean "no official hour". */
export function deadlineDetailPt(iso: string): string {
  const d = new Date(iso);
  const utc = d.toISOString().slice(11, 19);
  if (utc === "00:00:00" || utc === "23:59:59") {
    return `${d.getUTCDate()} ${MONTHS[d.getUTCMonth()]} ${d.getUTCFullYear()}`;
  }
  const p = Object.fromEntries(LISBON.formatToParts(d).map((x) => [x.type, x.value]));
  return `${Number(p.day)} ${MONTHS[Number(p.month) - 1]} ${p.year} às ${p.hour}:${p.minute} (hora de Lisboa)`;
}
