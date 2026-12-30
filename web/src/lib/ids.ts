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
