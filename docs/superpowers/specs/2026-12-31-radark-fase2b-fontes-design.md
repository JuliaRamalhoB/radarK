# RadarK — Fase 2b: fontes de todas as áreas — Design

Data: 2026-12-31
Status: abordagem A aprovada pela dona do projeto; documento escrito por Claude
Design geral: `docs/superpowers/specs/2026-12-29-radark-design.md`; fase 2: `docs/superpowers/specs/2026-12-30-radark-fase2-site-design.md`

## 1. Intenção

O site já funciona, mas quase todas as oportunidades são de tecnologia (48 empresas tech/biotech, Devpost, Arbeitnow). Os amigos da dona são de áreas diversas. A fase 2b traz oportunidades reais de **todas as áreas** na Europa, **sem nenhum custo e sem violar regras das fontes**.

## 2. O que mudou em relação ao plano anterior (pesquisa de 2026-12-31)

As três fontes previstas foram rejeitadas:
- **EURAXESS:** `robots.txt` proíbe `/jobs/*` e qualquer URL com parâmetros para robôs.
- **Erasmus Intern:** bloqueia acesso automático (HTTP 403 em todas as páginas, incluindo termos).
- **Adzuna:** o plano grátis é "para avaliação"; os termos exigem licença comercial (paga) para mostrar anúncios atrás de login ou usar descrições completas — o RadarK é atrás de login.
- Também rejeitado: o endpoint não oficial da Bundesagentur für Arbeit (sem termos publicados; pode mudar sem aviso).

## 3. Regra permanente de custo e conformidade (pedido explícito da dona)

Nenhuma fonte entra sem: (a) acesso grátis sem cartão e sem chave paga; (b) termos que permitam o nosso uso real (grupo pequeno, atrás de login, guardar título/empresa/local/link/descrição); (c) `robots.txt` que não proíba os caminhos usados; (d) registo em `docs/fontes.md` com: nome, como é acedida, link dos termos, data da verificação, custo = 0. Fonte que deixar de cumprir é desligada.

## 4. Abordagem escolhida (A)

1. **Mais sistemas de recrutamento (ATS) com feeds públicos por empresa**, documentados pelos fornecedores para publicar as vagas da própria empresa, sem chave:
   - **Ashby** — `GET https://api.ashbyhq.com/posting-api/job-board/{board}`; respeitar `isListed: false` (não mostrar); `employmentType` inclui `Intern`.
   - **Personio** — XML em `https://{empresa}.jobs.personio.de/xml` (ou `.com`); `employmentType` `intern`/`trainee`, `seniority` `entry-level`/`student`.
   - **SmartRecruiters** — `GET https://api.smartrecruiters.com/v1/companies/{id}/postings` (sem chave); `typeOfEmployment`, `experienceLevel`.
   - **Recruitee** — API pública do site de carreiras (`https://{empresa}.recruitee.com/api/offers/`).
   - Greenhouse e Lever continuam.
   - Mesmos filtros de hoje: nível estágio/entrada **e** Europa ou remoto mundial.
2. **Lista curada de empregadores europeus de todas as áreas**: crescer de 48 para **~100–150 quadros**, com cobertura mínima por área: farmacêuticas/biotech, saúde, consultoria, finanças/banca, engenharia/indústria/energia, marketing/agências/media, design/arquitetura, direito (escritórios internacionais com estágios), ONGs/organizações internacionais, ciências/investigação. Cada quadro verificado (HTTP 200 e formato válido) pelo `scripts/check_companies.py`, alargado aos novos ATS. A área da empresa no ficheiro passa a usar os **slugs** de área (ex.: `ciencias_vida`), servindo de desempate quando o título não diz nada.
3. **Programas fixos curados** em `collector/config/programs.toml`, mantidos à mão (fonte `curated`): estágios das instituições europeias (Comissão Europeia — Blue Book, Parlamento Europeu — Schuman, BCE, outras agências), EMBL, CERN (estudantes), ESA, e eventos/competições de biologia (iGEM, BioHackathon Europe) e de outras áreas quando existirem. Cada entrada: título, organização, URL oficial, tipo, áreas, local/modalidade, remuneração (só se a página oficial disser), prazo de candidatura (só se publicado; senão vazio). Nada inventado: cada URL verificado; prazos e remuneração só com fonte. Entradas com prazo passado fecham sozinhas (lógica existente `close_expired`).
4. **Ajustes pendentes da revisão da fase 2**: o coletor só aceita URLs `http`/`https` (descarta o resto, com aviso no log).

## 5. Não-objetivos

- Raspar páginas HTML de sites que não oferecem feed/API.
- Qualquer fonte paga, com chave paga, ou cujo plano grátis não cubra o uso atrás de login.
- Interface para os amigos sugerirem empresas (por agora pedem à dona/Claude).

## 6. Qualidade

- Testes por fonte nova com fixtures reais gravadas (como nas fontes existentes), incluindo: posting não listado (Ashby) ignorado; sénior ignorado; local fora da Europa ignorado; quadro mal formado não derruba a coleta.
- `programs.toml` validado por teste (campos obrigatórios, URLs http(s), tipos/áreas válidos, sem duplicados).
- Execução real completa antes de juntar: contagem por fonte e por área, conferida pelo controlador; nenhuma área relevante com zero sem explicação.
- Tempo total da coleta dentro do limite do GitHub Actions (20 min).

## 7. Decisões de Claude (sujeitas a correção)

- Escolha concreta das empresas da lista (equilíbrio por área e país europeu; preferência por quem publica estágios).
- `docs/fontes.md` como registo de conformidade, revisto a cada nova fonte.
- Programas curados começam com ~10–20 entradas verificadas.
- **Permissão das fontes ATS:** "feed público, documentado pelo próprio fornecedor, sem chave, e não proibido por termos/robots" basta — o mesmo critério já usado para Greenhouse/Lever na fase 1. Proibição explícita nos termos ou no robots exclui a fonte.
- **Programas recorrentes fora do período de candidatura:** só são emitidos quando o período está aberto ou tem datas publicadas; fora disso ficam no ficheiro com `active = false` (não aparecem no site). Evita mostrar oportunidade em que não dá para se candidatar.
- **Cobertura por área:** meta de pelo menos 5 quadros por área (contados em quadros, não em vagas abertas); área com zero vagas abertas é aceitável se explicada no relatório (ex.: direito publica poucos estágios via ATS).
- **Ordem de evidência das áreas mantém-se** (título → tags → descrição → área da empresa → outras); a área da empresa só passa a aceitar todos os slugs.

## 8. Resultado da execução

As secções acima são o plano original. Na execução, estas fontes ficaram de fora e **não são usadas** (detalhes e citações em `docs/fontes.md`, "Desligadas"):

| Fonte | Motivo |
| --- | --- |
| SmartRecruiters | O `robots.txt` da API só permite o caminho ao `LinkedInBot`. |
| Recruitee | O acesso sem chave acaba a 10 de fevereiro de 2027. |
| Devpost (fase 1) | Os termos de serviço proíbem o acesso automático. |
| Remotive (fase 1) | O `robots.txt` bloqueia a API e os termos proíbem o nosso uso (site com login). |

Fontes ativas: curadoria (`programs.toml`), Greenhouse, Lever, Ashby, Personio (144 quadros em `companies.toml`) e Arbeitnow.
