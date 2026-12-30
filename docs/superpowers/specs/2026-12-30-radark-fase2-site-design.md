# RadarK — Fase 2: o site — Design

Data: 2026-12-30
Status: aprovado pela dona do projeto (visual e escopo), documento escrito por Claude
Design geral: `docs/superpowers/specs/2026-12-29-radark-design.md` (vale tudo o que lá está, salvo o que este documento muda)
Mockup aprovado: `docs/superpowers/specs/assets/2026-12-30-fase2-home-mockup.html`

## 1. Intenção

A fase 1 já coleta ~270 oportunidades reais a cada 6 h para o Supabase. Falta um site onde a dona do projeto e os amigos (todos licenciatura, na Europa, **de qualquer área**) vejam essas oportunidades, filtrem pela sua área e cliquem para a vaga original. O link vai ser enviado a amigos de áreas diversas: tem de parecer feito à mão por alguém com gosto, não um template de IA.

## 2. Objetivos da fase 2

1. Página inicial pública com o globo preto e branco girando no centro, cidades com oportunidades marcadas em azul, e contagens reais (abertas, com remuneração confirmada).
2. Login com Google, restrito a uma **lista de convidados** (e-mails numa tabela).
3. Feed de oportunidades para convidados: abas **Estágios e vagas de entrada** / **Hackathons e competições**; filtros **área (escolha múltipla)**, **modalidade** (remoto / presencial na Europa / híbrido), **país**, **só remuneradas**, **busca por texto**, **ordenação** (mais recentes / prazo mais próximo); 30 por página com "Carregar mais".
4. Página de detalhe de cada oportunidade: descrição completa (idioma original), remuneração, prazo, local, modalidade, fonte, botão "Ver vaga e candidatar-se ↗" (ou "Ver evento e inscrever-se ↗" em hackathons).
5. **Todas as áreas**: o coletor classifica cada oportunidade em uma ou mais áreas.
6. Bom no celular. Hospedado grátis na Vercel.

## 3. Não-objetivos (ficam para depois)

- Perfil, currículo, match, tradução para PT, filtro rígido de idiomas, "Salvos", "Prazos" → fase 3.
- Notificações Telegram → fase 4.
- Novas fontes gerais (Adzuna, EURAXESS, Erasmus Intern) → **fase 2b, logo a seguir a esta** (antecipada da fase 5 por decisão da dona do projeto).
- Gestão da lista de convidados por interface: nesta fase, a dona adiciona e-mails no Table Editor do Supabase (README explica).

## 4. Anti-objetivos (fracasso mesmo funcionando)

- **Cara de IA.** Proibido, por pedido explícito: degradês; sombras (de qualquer cor); botões curtos com o texto partido em duas linhas; cantos arredondados "de app"; glassmorphism; emojis decorativos; ícones genéricos em círculos coloridos; fontes Inter/Roboto/Arial/system-ui; roxo.
- Mostrar oportunidade fechada como aberta.
- Expor dados a quem não está na lista de convidados (exceto as contagens agregadas e pontos do globo da página inicial).
- Qualquer custo.

## 5. Visual (decidido — mockup aprovado)

- **Fundo papel quadriculado**: off-white `#f4f1ea`, linhas azuis finas a cada 24 px (`rgba(29,63,214,.13)`) e linha mais forte a cada 5 quadrados (`rgba(29,63,214,.24)`). Feito com `background-image` de linhas de 1 px (isto **não** é degradê visível; é a técnica CSS para desenhar a grelha). Espaçamentos e alturas em múltiplos de 12/24 px para alinhar à grelha.
- **Cores**: só preto `#121212`, off-white `#f4f1ea`, azul `#1d3fd6`, branco `#fff` (texto sobre azul) e um cinza de texto secundário `#5b5a55`.
- **Tipografia**: títulos em **Young Serif**; corpo em **IBM Plex Sans**; datas, valores, contagens e etiquetas em **IBM Plex Mono**. Via `next/font/google` (sem pedidos externos em runtime).
- **Formas**: bordas pretas sólidas (1,5–2 px), cantos retos, nenhuma sombra. Lista em "linhas de caderno" (linhas separadas por fio fino), não cartões flutuantes.
- **Botões**: altura 44–48 px, `white-space: nowrap`, largos o bastante para o texto numa linha. No celular, o botão principal ocupa a largura toda em vez de quebrar o texto.
- **Selos de remuneração** (texto em maiúsculas, mono):
  - `paid` → "REMUNERADO", fundo azul, texto branco; por baixo `pay_detail` se existir, senão "valor não divulgado".
  - `unpaid` → "NÃO REMUNERADO", contorno preto.
  - `unknown` → "NÃO INFORMADO", contorno tracejado cinza.
  - Hackathons/competições/eventos: selo "PRÊMIO" azul com o valor de `prize`, ou nada se não houver prêmio (nunca o selo de remuneração).
- **Globo**: biblioteca `cobe`, esfera branca com pontos pretos (`dark: 0`), marcadores azuis `#1d3fd6`, brilho da borda igual à cor do papel (sem halo visível), rotação lenta. Com `prefers-reduced-motion`, o globo fica parado.
- **Filtro de área**: botão "Área ▾" que abre uma lista de caixas de seleção (múltipla escolha), mostrando no botão as áreas marcadas.
- Estados vazios/erro no mesmo tom: texto simples, sem ilustrações.

## 6. Áreas

Slugs fixos (guardados na base) e rótulos (mostrados no site):

| slug | rótulo |
|---|---|
| `tecnologia` | Tecnologia |
| `ciencias_vida` | Ciências da vida e Biotecnologia |
| `engenharia` | Engenharia |
| `negocios` | Negócios e Finanças |
| `marketing` | Marketing e Comunicação |
| `direito` | Direito |
| `design` | Design |
| `saude` | Saúde |
| `ciencias_exatas` | Ciências exatas e naturais |
| `educacao_social` | Educação e Ciências sociais |
| `outras` | Outras |

- Nova coluna `areas text[] not null default '{outras}'` em `opportunities`, com índice GIN.
- O coletor calcula as áreas com um dicionário multilíngue (EN/PT/DE/FR/ES/NL/IT) sobre título + tags (departamento) + primeiros 500 caracteres da descrição. Pode dar mais de uma área. Sem correspondência → `["outras"]`. O título pesa mais que a descrição (um "Legal Intern" numa empresa de software é `direito`, não `tecnologia`).
- A área da empresa no `companies.toml` (`tecnologia` / `biotecnologia`) **não** é a área da vaga; serve só de desempate quando nada mais casa (ex.: "Intern" genérico numa biotech → `ciencias_vida`).
- Hackathons: temas do Devpost mapeados (ex.: "Machine Learning/AI" → `tecnologia`, "Health" → `saude`); a maioria cai em `tecnologia`.
- Preenchimento das linhas existentes: o coletor reescreve todas as oportunidades vivas a cada execução, por isso as áreas ficam preenchidas na primeira coleta após o deploy.

## 7. Arquitetura

- Pasta `web/`: **Next.js (App Router, versão estável atual) + TypeScript + Tailwind CSS**, componentes próprios (sem estilos padrão de bibliotecas de componentes), `@supabase/ssr`, `cobe`.
- **Supabase** (projeto existente `radarKProject`):
  - Auth: provedor Google.
  - Tabela `allowed_emails (email text primary key, note text, added_at timestamptz default now())`, RLS ligada **sem políticas** (só SQL editor / service role). E-mails guardados em minúsculas.
  - Função `public.is_allowed() returns boolean`, `security definer`, `stable`, `set search_path = ''`: verdadeiro se `lower(auth.jwt()->>'email')` está em `allowed_emails`.
  - Política de leitura de `opportunities` trocada para `to authenticated using (public.is_allowed())`.
  - Função `public.radar_stats() returns json`, `security definer`, executável por `anon`: devolve só agregados — total aberto, total aberto com `pay='paid'`, contagem por aba, e lista de pontos `{country, city, count}` das oportunidades abertas presenciais/híbridas. Nenhuma linha individual.
  - Migrações novas em `supabase/migrations/` (áreas; convidados + políticas + funções), com `grant` explícitos (projetos novos não concedem privilégios automaticamente).
- **Coordenadas do globo**: tabela estática no site (centróides dos países europeus + ~80 cidades europeias frequentes). Local sem coordenada conhecida → centróide do país; sem país → não aparece. Tamanho do marcador proporcional (com teto) à contagem.
- **Rotas**:
  - `/` pública: hero (texto à esquerda, globo ao centro, contagens à direita; no celular empilhado) + botão "Entrar com Google". Convidado com sessão vê o feed logo abaixo do hero.
  - `/auth/callback`: troca do código OAuth pela sessão.
  - `/vaga/[id]`: detalhe (só convidados). O `id` (`fonte:id`) vai codificado na URL.
  - Utilizador com sessão mas fora da lista: mensagem "Seu e-mail ainda não está na lista de convidados. Peça acesso a quem te enviou o link." e botão "Sair".
- **Feed**: lido no servidor com a sessão do utilizador (RLS faz a barreira). Filtros guardados nos parâmetros da URL (partilháveis, botão voltar funciona). Busca de texto em `title` e `organization` (ilike, termo escapado). Só `status = 'open'`. Abas: `internship`+`job_entry` | `hackathon`+`competition`+`event`. `research` entra na aba de estágios. Ordenação: recentes = `first_seen_at desc`; prazo = `deadline asc nulls last`.
- **Detalhe**: descrição é texto simples (o coletor já converte HTML); mostrar com quebras de linha preservadas, nunca como HTML. Oportunidade fechada mostra aviso "Esta oportunidade já não está aberta" e mantém o link.
- Chaves no site: só `NEXT_PUBLIC_SUPABASE_URL` e a chave **publishable** (pública por natureza). Nada de service role no site.

## 8. Qualidade

- Testes unitários (Vitest) para: leitura/escrita de filtros na URL, construção da consulta, rótulos de área, selo de remuneração/prêmio, formatação de datas relativas em PT, mapeamento local → coordenada.
- Testes do coletor (pytest) para a classificação de áreas, incluindo casos reais: "Legal Intern" → direito; "Brand Marketing Intern" → marketing; "Software Engineer, Intern" → tecnologia; "Research Intern, Protein Engineering" numa biotech → ciências da vida; "Werkstudent Controlling" → negócios; título genérico sem pistas → outras.
- CI (`tests.yml`): novo job `web` com instalação, lint, verificação de tipos, testes e build.
- Acessibilidade: contraste AA, foco visível (contorno azul 2 px), navegação por teclado no menu de áreas, `alt`/`aria-label` no globo.
- Desempenho: globo carregado só no cliente; página inicial sem bloquear em dados do feed.

## 9. Passos da dona do projeto (guiados por Claude)

1. Criar o cliente OAuth no Google Cloud (grátis) e colar no Supabase → Authentication → Google.
2. Criar conta Vercel com o GitHub, importar o repositório `radarK`, raiz `web/`, colar as duas variáveis públicas.
3. Pôr a URL da Vercel nas "Redirect URLs" do Supabase e nas origens do cliente Google.
4. Adicionar e-mails convidados em `allowed_emails`.

## 10. Decisões de Claude (sujeitas a correção)

- Página inicial pública com contagens agregadas; feed só para convidados.
- Tailwind com tokens próprios em vez de shadcn/ui (os estilos padrão do shadcn têm "cara de template").
- Lista de convidados gerida no Table Editor nesta fase.
- Textos da interface em português do Brasil (como a dona escreve).
- Cidades do globo por tabela estática, sem serviço de geocodificação.
- Busca por `ilike` em título/empresa (suficiente para centenas/milhares de linhas).
