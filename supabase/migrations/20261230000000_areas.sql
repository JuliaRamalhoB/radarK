alter table public.opportunities
  add column areas text[] not null default '{outras}';

alter table public.opportunities
  add constraint opportunities_areas_valid check (
    cardinality(areas) > 0
    and areas <@ array[
      'tecnologia','ciencias_vida','engenharia','negocios','marketing',
      'direito','design','saude','ciencias_exatas','educacao_social','outras'
    ]::text[]
  );

create index opportunities_areas_idx on public.opportunities using gin (areas);
