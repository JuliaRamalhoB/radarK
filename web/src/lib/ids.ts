export function detailHref(id: string): string {
  return `/vaga/${encodeURIComponent(id)}`;
}

export function parseDetailId(param: string): string {
  try {
    return decodeURIComponent(param);
  } catch {
    return param;
  }
}

/** Devolve o link só se for http(s); qualquer outro esquema (javascript:, data:, relativo) vira null. */
export function safeHref(url: string | null | undefined): string | null {
  if (!url) return null;
  try {
    const u = new URL(url);
    return u.protocol === "http:" || u.protocol === "https:" ? url : null;
  } catch {
    return null;
  }
}
