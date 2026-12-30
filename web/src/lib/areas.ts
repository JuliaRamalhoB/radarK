export const AREAS: readonly { slug: string; label: string }[] = [
  { slug: "tecnologia", label: "Tecnologia" },
  { slug: "ciencias_vida", label: "Ciências da vida e Biotecnologia" },
  { slug: "engenharia", label: "Engenharia" },
  { slug: "negocios", label: "Negócios e Finanças" },
  { slug: "marketing", label: "Marketing e Comunicação" },
  { slug: "direito", label: "Direito" },
  { slug: "design", label: "Design" },
  { slug: "saude", label: "Saúde" },
  { slug: "ciencias_exatas", label: "Ciências exatas e naturais" },
  { slug: "educacao_social", label: "Educação e Ciências sociais" },
  { slug: "outras", label: "Outras" },
];

export function areaLabel(slug: string): string {
  return AREAS.find((a) => a.slug === slug)?.label ?? slug;
}

export function summarizeAreas(slugs: string[]): string {
  if (slugs.length === 0) return "Todas as áreas";
  const labels = slugs.slice(0, 2).map(areaLabel).join(", ");
  return slugs.length > 2 ? `${labels} +${slugs.length - 2}` : labels;
}
