/** Junta 3 ou mais quebras de linha seguidas (mesmo com espaços entre elas) numa única linha em branco. */
export function tidyDescription(text: string): string {
  return text.replace(/\n[ \t]*(\n[ \t]*){2,}/g, "\n\n").trim();
}
