# RadarK — Design

Data: 2026-12-29
Status: rascunho para aprovação

## 1. Intenção e o porquê

A dona do projeto tem muita dificuldade de achar hackathons e estágios na internet e não tem muitos contatos que tragam essas oportunidades. Quer uma plataforma que **procure por ela** — mais a fundo do que ela conseguiria sozinha, em fontes reais — e mostre só o que é "feito pra ela", avisando quando surgir algo novo que encaixe.

Será usada por ela e por um pequeno grupo de amigos (≈5–15 pessoas), **morando na Europa**, de **áreas diferentes** (ex.: tecnologia e engenharia biológica).

## 2. Objetivos

1. **Agregar oportunidades reais e atuais** de várias fontes, de forma automática e recorrente:
   - Estágios / vagas de entrada (internship, trainee, working student, junior, research assistant).
   - Hackathons, competições, desafios e eventos (online e presenciais).
2. **Escopo geográfico:** mundo todo para o que é **remoto/online**; **Europa** para presencial. Brasil não é foco.
3. **Multi-área:** não só tecnologia — biotecnologia/eng. biológica, ciências, engenharia em geral, design, negócios etc.
4. **Perfil por pessoa**, com conhecimentos (skills), área(s), nível, idiomas, país de residência, disposição para viajar/mudar.
   - Preenchido manualmente **ou** automaticamente a partir do **upload do currículo (PDF)**, com revisão pela pessoa.
5. **Match explicável:** para cada oportunidade, extrair requisitos (obrigatórios vs. desejáveis) e mostrar, ex.: *"Você tem 4 de 5 requisitos. Falta: Python."* Ordenar por compatibilidade.
6. **Notificações** quando surgir algo novo acima de um limiar de compatibilidade (e-mail e/ou Telegram, escolha do usuário).
7. **Bonito e extremamente funcional:** interface moderna, rápida, boa no celular.
8. **Custo zero** de operação.

## 3. Não-objetivos

- Não é um site público aberto para qualquer pessoa (é para um grupo de amigos; cadastro por convite ou lista permitida).
- Não candidata automaticamente às vagas (só encontra, avalia e linka para a fonte original).
- Não substitui o LinkedIn como rede social; sem feed social, mensagens etc.
- Sem app nativo de celular na v1 (site responsivo basta; pode ser PWA).
- Não foca no mercado brasileiro.

## 4. Anti-objetivos (seria fracasso mesmo "funcionando")

- Mostrar dados de exemplo/falsos ou listas desatualizadas (oportunidades vencidas aparecendo como abertas).
- Encher de ruído: notificar coisas que não têm nada a ver com a pessoa, ou vagas sênior.
- Ser "só para devs": se a namorada de eng. biológica não encontrar nada útil, falhou.
- Exigir pagamento para continuar funcionando.
- Ser bloqueado pelas fontes por excesso de requisições (coleta deve ser respeitosa).

## 5. Restrições

- **Tudo gratuito**: só planos gratuitos (Vercel Hobby, Supabase Free, GitHub Actions, Gemini API free tier, Telegram Bot API, e-mail com plano gratuito ex. Resend).
- Supabase Free pausa após ~1 semana sem atividade → a coleta recorrente mantém o projeto ativo.
- Limites diários da IA gratuita → usar IA só onde precisa, com cache, e **fallback** para extração por dicionário quando a cota acabar.
- LinkedIn/Indeed bloqueiam scraping intensivo e seus termos o restringem → uso opcional e de baixo volume via JobSpy, desligável por configuração; nunca a fonte principal.
- Dados pessoais (currículos) de amigos: armazenamento privado, cada usuário só vê os próprios dados (Row Level Security no Supabase). Respeitar GDPR em espírito: o usuário pode apagar conta e currículo.

## 6. Abordagens consideradas

| Abordagem | Prós | Contras |
|---|---|---|
| **A. Site completo com contas** (Next.js na Vercel + Supabase + coletor Python no GitHub Actions + Gemini grátis) | Contas por pessoa, acesso de qualquer aparelho, notificações personalizadas, tudo grátis | Mais peças para montar; limites dos planos grátis |
| B. Site estático sem contas (coletor gera JSON → GitHub Pages) | Mais simples, zero banco | Perfil fica no navegador; notificações personalizadas ficam ruins |
| C. Servidor próprio (PC/Raspberry Pi) | Sem limites de plano | Máquina ligada 24h; acesso externo trabalhoso |

**Escolhida: A**, aprovada pela dona do projeto — é a única que atende "vários amigos + notificações + grátis".

## 7. Arquitetura (decidido)

```
┌──────────────────────┐   cron a cada 6h    ┌──────────────────────────┐
│ GitHub Actions       │────────────────────▶│ Coletor (Python)          │
│ (agendador gratuito) │                     │ conectores por fonte      │
└──────────────────────┘                     │ → normaliza → deduplica   │
                                             │ → extrai requisitos (IA/  │
                                             │   dicionário) → grava     │
                                             └────────────┬─────────────┘
                                                          ▼
┌──────────────────────┐   lê/escreve        ┌──────────────────────────┐
│ Site Next.js (Vercel)│◀───────────────────▶│ Supabase (Postgres, Auth, │
│ busca, filtros, perfil│                    │ Storage p/ currículos)    │
│ upload de CV, alertas │                    └────────────┬─────────────┘
└──────────────────────┘                                  ▼
                                             ┌──────────────────────────┐
                                             │ Matcher + Notificador     │
                                             │ (roda após cada coleta)   │
                                             │ → e-mail / Telegram       │
                                             └──────────────────────────┘
```

### 7.1 Fontes (v1)

Cada fonte é um **conector** independente (mesma interface: `fetch() → lista de oportunidades normalizadas`), para poder adicionar/remover fontes sem mexer no resto.

**Estágios / vagas:**
- Arbeitnow API (Europa, gratuita, sem chave)
- Remotive API (remoto)
- Adzuna API (chave grátis; vários países europeus)
- Quadros públicos Greenhouse e Lever de uma **lista curada de empresas** (tech + biotech/pharma/medtech), configurável em arquivo
- EURAXESS (pesquisa/ciência)
- Estágios oficiais da UE (Blue Book da Comissão Europeia, EPSO/agências) e Erasmus Intern
- (Opcional, desligado por padrão) JobSpy para LinkedIn/Indeed/Glassdoor, baixo volume

**Hackathons / competições / eventos:**
- Devpost, MLH, Devfolio, DoraHacks (via endpoints públicos ou projeto aberto `open-hackathons-api`)
- Kaggle (competições)
- Fontes de bio/ciência: iGEM, BioHackathon Europe, EIT Health / EIT programas, e uma lista curada de páginas para leitura com Crawl4AI

**Busca profunda:** Crawl4AI para ler páginas sem API (páginas de carreira, sites de eventos), convertendo em texto limpo para a extração.

### 7.2 Modelo de dados (essencial)

- `opportunity`: id, tipo (internship | job_entry | hackathon | competition | event), título, organização, descrição, url, fonte, local (país/cidade), modalidade (remoto | presencial | híbrido), datas (publicação, prazo de inscrição, início/fim do evento), área(s), nível, idioma(s), remuneração/prêmio (se houver), `hash` para deduplicação, `first_seen_at`, `status` (aberta | encerrada).
- `requirement`: opportunity_id, skill (normalizada), obrigatória/desejável.
- `profile`: user_id, áreas, nível (estudante graduação/mestrado/recém-formado), idiomas, país, aceita presencial em (lista de países / "Europa toda"), tipos de interesse, limiar de notificação, canal de notificação.
- `profile_skill`: user_id, skill normalizada, nível (opcional).
- `match`: user_id, opportunity_id, score, requisitos atendidos/faltantes, notificado_em.
- `saved` / `hidden`: favoritos e "não me mostre mais" por usuário.

### 7.3 Skills normalizadas (multi-área)

- Vocabulário base: **ESCO** (taxonomia oficial e gratuita da UE de profissões e skills, multilíngue, cobre todas as áreas) + lista complementar de tecnologias específicas (linguagens, frameworks, técnicas de laboratório).
- Extração em duas camadas:
  1. **Dicionário/sinônimos** (rápido, grátis, sem limite).
  2. **IA (Gemini free tier)** para textos complexos e currículos, devolvendo JSON estruturado mapeado no vocabulário. Resultado cacheado por oportunidade (cada vaga é processada uma vez).

### 7.4 Match

- Score = combinação de: % de requisitos obrigatórios atendidos (peso maior), desejáveis atendidos, área compatível, nível compatível (filtra sênior), local/modalidade compatível com o perfil, prazo ainda aberto.
- Sempre **explicável** na interface: requisitos atendidos ✓, faltantes ✗.

### 7.5 Interface (telas)

1. **Login** (Supabase Auth: link mágico por e-mail e/ou Google), cadastro restrito a e-mails convidados.
2. **Onboarding do perfil**: enviar CV (PDF) → sistema sugere skills/áreas/idiomas → pessoa revisa e confirma; ou preencher manualmente.
3. **Feed "Pra você"**: oportunidades ordenadas por compatibilidade, com abas Estágios | Hackathons & competições, filtros (tipo, área, remoto/presencial, país, prazo, idioma) e busca por texto.
4. **Detalhe da oportunidade**: descrição, requisitos atendidos/faltantes, prazo, link para candidatar-se, salvar/ocultar.
5. **Salvos** e **calendário de prazos**.
6. **Configurações de alertas**: canal (e-mail/Telegram), limiar, frequência (imediato ou resumo diário).

Idioma da interface: português, com descrições das oportunidades no idioma original (normalmente inglês).

### 7.6 Notificações

- Após cada coleta: para cada usuário, novas oportunidades com score ≥ limiar → envia.
- Telegram (bot gratuito, usuário conecta via `/start`) e e-mail (plano gratuito do Resend ou similar).
- Modo resumo diário para evitar excesso.

### 7.7 Ferramentas de construção (skills/plugins)

- Design: `frontend-design` (Anthropic, já instalado), **UI/UX Pro Max** (nextlevelbuilder/ui-ux-pro-max-skill) e/ou **Taste Skill** — verificar estrelas/licença no GitHub antes de instalar.
- UI: shadcn/ui + Tailwind CSS.
- Coleta: Crawl4AI, JobSpy (opcional).
- Processo: superpowers (planos, TDD, revisão).

## 8. Fica a critério do construtor

- Estrutura exata das pastas, nomes de tabelas/colunas, bibliotecas auxiliares.
- Pesos exatos do score (calibrar com dados reais).
- Estilo visual concreto (paleta, tipografia), seguindo as skills de design — com mockup para a dona aprovar antes de implementar todas as telas.
- Lista curada inicial de empresas Greenhouse/Lever e páginas de eventos bio/ciência.
- Como dividir o volume de chamadas à IA para caber no free tier.

## 8.1 Respostas da dona do projeto (revisão)

- **Currículos e IA:** pode usar o Gemini free tier para ler currículos, **com um aviso de consentimento** que cada pessoa aceita antes do upload (explicando que o Google pode usar o conteúdo no plano gratuito). Sem aceite → leitura local (extração de texto do PDF + dicionário).
- **Login e alertas (sem domínio próprio):** login com **Google** (Supabase Auth OAuth); alertas via **bot do Telegram**. E-mail fica como extensão futura caso se registre um domínio.
- **Áreas:** a plataforma deve funcionar para **qualquer área** (ESCO + fontes gerais como Adzuna/Arbeitnow/EURAXESS já cobrem todas). As **fontes especializadas curadas** começam por **tecnologia** (dona do projeto — área presumida por Claude a partir de "Java/SQL") e **engenharia biológica/biotecnologia** (namorada); outras áreas recebem fontes curadas depois.
- **Nível:** ambas em **licenciatura** (graduação). Filtro padrão: estágios, trainee, working student, summer schools, vagas de entrada. Sênior é excluído.
- **Pesquisa/academia como opção:** no perfil, uma opção "também me interessa pesquisa" (estágios de investigação em laboratórios/universidades, bolsas de iniciação, programas de verão de pesquisa; futuramente mestrado/doutoramento). Adiciona o tipo `research` ao modelo de oportunidade.
- **Tradução para português:** título, resumo, requisitos e descrição de cada oportunidade aparecem **traduzidos para PT**, com botão "ver original". Tradução feita pela IA gratuita (Gemini) junto com a extração de requisitos (mesma chamada), cacheada por oportunidade; fallback: tradução sob demanda ao abrir o detalhe (ex.: DeepL API Free, 500 mil caracteres/mês). *(Mecanismo: decisão de Claude.)*
- **Link para a vaga original:** todo card e todo detalhe têm botão **"Ver vaga e candidatar-se"** que abre a página onde foi publicada (nova aba). A candidatura acontece sempre no site original.
- **Idiomas são filtro rígido:** a extração marca idiomas **exigidos** (ex.: "fluent English and Portuguese required"). Se o perfil não tiver **todos** os idiomas exigidos, a oportunidade **não aparece** para essa pessoa nem gera notificação. Idiomas apenas "desejáveis" só reduzem o score. Idiomas no perfil com nível (A1–C2/nativo); exigência de nível (ex.: C1) respeitada quando o texto disser.
- **Visual:** paleta **preto, off-white e azul**. No centro da página inicial, um **globo preto e branco girando** (WebGL, ex.: biblioteca `cobe` ou three.js), podendo marcar em azul os pontos onde há oportunidades para o usuário. Mockup para aprovação antes de construir todas as telas.
- **Repositório público no GitHub** (Actions sem limite de minutos). Nenhum dado pessoal no repositório; segredos em GitHub Secrets.

## 9. Decisões tomadas por mim (Claude), sujeitas a correção

- Planejamento por fases: um plano detalhado para a fase 1 (coletor + banco + 3–4 fontes); fases seguintes planejadas quando a anterior estiver pronta.

- Nome: **RadarK** (escolhido pela dona do projeto).
- Frequência de coleta: a cada 6h.
- Login por convite (lista de e-mails permitidos).
- Interface em português.
- JobSpy/LinkedIn desligado por padrão.
- Ordem de entrega: (1) coletor + banco com 3–4 fontes, (2) site com feed/filtros, (3) perfil + CV + match, (4) notificações, (5) mais fontes e busca profunda.
