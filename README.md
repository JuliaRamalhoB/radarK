# RadarK

O RadarK junta, num só lugar, estágios e vagas de nível inicial de várias fontes abertas. Cada oportunidade guarda o link para a publicação original ("Ver vaga e candidatar-se"). Custo zero: só usa serviços gratuitos.

## O que já funciona

Um coletor em Python que corre de 6 em 6 horas e guarda tudo numa base de dados Supabase.

### Fontes

- **Curadoria RadarK:** programas, estágios, hackathons e competições escolhidos à mão (`collector/config/programs.toml`)
- **Greenhouse, Lever, Ashby e Personio:** quadros de vagas públicos de 144 empresas e organizações de várias áreas (`collector/config/companies.toml`)
- **Arbeitnow**

Uma recolha completa demorou cerca de 4 minutos e trouxe 681 itens (medido a 2026-12-31).

A lista de fontes é verificada quanto a **custo zero** e **cumprimento dos termos** (e do `robots.txt`) de cada uma. O registo, com a data da verificação e as fontes desligadas, está em [`docs/fontes.md`](docs/fontes.md).

### Sugerir uma empresa ou um programa

Abra uma [issue no GitHub](https://github.com/JuliaRamalhoB/radarK/issues) ou diga à dona do projeto. Basta o nome e o link da página de vagas ou do programa (a página oficial).

Cada vaga indica se é **remunerada, não remunerada ou desconhecida** (com o valor, quando o anúncio o diz).

**Áreas:** cada oportunidade recebe automaticamente uma ou mais áreas (Tecnologia, Direito, Saúde, Design e outras, 11 no total), e no site você escolhe as áreas que quer ver no filtro **Área**.

Das vagas de emprego, só ficam as de estágio ou nível inicial; a curadoria junta também hackathons, competições e programas de investigação. Vagas remotas do mundo todo e presenciais na Europa. O site (com o globo a girar, em preto, off-white e azul) é a fase 2, descrita abaixo.

## Como rodar localmente (Windows)

Precisa de Python 3.12. No PowerShell, na pasta do projeto:

```powershell
cd collector
python -m venv .venv
.venv\Scripts\python -m pip install -e ".[dev]"
.venv\Scripts\python -m pytest tests
.venv\Scripts\python -m radark.run --store json
```

Os comandos chamam o Python da `.venv` diretamente, por isso não é preciso "ativar" nada. (Se preferir usar `.venv\Scripts\activate` e o PowerShell disser que a execução de scripts está desativada, corra uma vez `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.)

O último comando grava os resultados em ficheiros JSON na pasta `collector/out`, sem precisar de conta nenhuma.

Para conferir se as empresas da lista ainda existem: `.venv\Scripts\python scripts/check_companies.py`.

Para gravar no Supabase a partir do seu computador, copie `collector/.env.example` para `collector/.env`, preencha os dois valores (ver abaixo) e corra `.venv\Scripts\python -m radark.run`. O `.env` nunca vai para o GitHub.

## Configuração única (online)

### 1. Supabase (base de dados grátis)

1. Crie uma conta em https://supabase.com e um projeto novo (plano Free). Em região, escolha **EU (Frankfurt)**.
2. No menu, abra **SQL Editor** e clique em **New query**.
3. Para cada ficheiro da pasta `supabase/migrations/`, por ordem (`20261229000000_opportunities.sql`, `20261229000100_pay.sql`, `20261229000200_grants.sql`, `20261230000000_areas.sql` e `20261230000100_access.sql`), copie todo o conteúdo, cole no editor e clique em **Run**.
4. Copie dois valores:
   - o **Project URL** (em **Project Settings → Data API**, ou no botão **Connect** no topo);
   - uma chave secreta, em **Project Settings → API Keys**. Nos painéis novos, use a **secret key** (começa por `sb_secret_…`; se não existir, clique em criar uma). A chave antiga **service_role** continua a funcionar e fica no separador **Legacy API keys**. Qualquer uma das duas serve como `SUPABASE_SERVICE_ROLE_KEY`.

### 2. GitHub (repositório público)

1. Crie um repositório **público** no GitHub (por exemplo `radark`) e envie o código para lá.
2. No repositório: **Settings → Secrets and variables → Actions → New repository secret**. Crie dois segredos:
   - `SUPABASE_URL`: o Project URL
   - `SUPABASE_SERVICE_ROLE_KEY`: a secret key (`sb_secret_…`) ou a chave service_role
3. Abra a aba **Actions**, escolha **collect** e clique em **Run workflow**. Se ficar verde, a coleta funcionou. Depois disso corre sozinho de 6 em 6 horas.
4. Confira no Supabase, em **Table Editor**, a tabela `opportunities`.

**Atenção:** em repositórios públicos, o GitHub desliga os workflows agendados depois de 60 dias sem atividade no repositório (sem commits, por exemplo). Se a coleta parar, abra **Actions → collect** e clique em **Enable workflow** (e depois em **Run workflow** para correr logo). Qualquer commit no repositório também reinicia a contagem.

## Site (Vercel)

O site fica na pasta `web/` (Next.js). O login é com Google e só entram pessoas cuja conta de email esteja na lista de convidados. Faça os passos pela ordem. Nos endereços abaixo, `<project-ref>` é o código do seu projeto Supabase e `<seu-site>.vercel.app` é o endereço que a Vercel lhe der.

### 1. Login com Google (Google Cloud + Supabase)

1. Em https://console.cloud.google.com crie um projeto novo chamado `radark`.
2. Menu **APIs e serviços → Ecrã de consentimento OAuth** (OAuth consent screen). Escolha **Externo** (External), nome da aplicação `RadarK`, o seu email como contacto, e guarde.
3. **Credenciais → Criar credenciais → ID de cliente OAuth** e escolha o tipo **Aplicação Web**. Em **URIs de redirecionamento autorizados** acrescente `https://<project-ref>.supabase.co/auth/v1/callback`. Clique em criar e copie o **Client ID** e o **Client Secret**.
4. Publique a aplicação, senão só você consegue entrar: no Google Cloud, em **Google Auth Platform → Audience** (Público-alvo), clique em **Publish app** (Publicar aplicação) e confirme. Como o RadarK só pede os dados básicos (email e perfil), não precisa de verificação da Google. Alternativa: deixar em modo **Testing** e acrescentar cada amigo em **Test users** (limite de 100 e o acesso expira ao fim de 7 dias).
5. No Supabase: **Authentication → Sign In / Providers → Google**. Ative, cole o Client ID e o Client Secret e guarde.

### 2. Publicar na Vercel (grátis)

1. Em https://vercel.com crie conta com **Continue with GitHub** (plano Hobby, grátis).
2. Clique em **Add New… → Project** e importe o repositório `radarK`.
3. Em **Root Directory** escolha `web`. A Vercel deteta sozinha que é Next.js.
4. Abra **Environment Variables** e crie duas variáveis:
   - `NEXT_PUBLIC_SUPABASE_URL`: o Project URL do Supabase (`https://<project-ref>.supabase.co`)
   - `NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY`: a chave publicável, em Supabase **Project Settings → API Keys** (começa por `sb_publishable_…`). Esta chave é pública por desenho; a secreta (`sb_secret_…`) **nunca** vai para a Vercel.
5. Clique em **Deploy**. No fim, copie o endereço do site (`https://<seu-site>.vercel.app`).

### 3. Dizer ao Supabase onde está o site

No Supabase: **Authentication → URL Configuration**.

- **Site URL**: `https://<seu-site>.vercel.app`
- **Redirect URLs**: acrescente `https://<seu-site>.vercel.app/auth/callback` e `http://localhost:3000/auth/callback`

### 4. Convidar amigos

Só entra quem estiver na lista. No Supabase: **Table Editor → `allowed_emails` → Insert → Insert row**, escreva o email em **minúsculas** e guarde. Para tirar o acesso, apague a linha.

### 5. Correr o site no seu computador

No PowerShell, na pasta do projeto:

```powershell
cd web
copy .env.example .env.local
```

Abra `.env.local` e preencha os dois valores (os mesmos da Vercel). Instale o Node.js (versão 22 ou mais recente, em https://nodejs.org). Depois:

```powershell
npm install
npm run dev
```

O site abre em http://localhost:3000. O `.env.local` nunca vai para o GitHub.

**Nota sobre o OneDrive:** se a pasta do projeto estiver dentro do OneDrive, ele pode restaurar ficheiros apagados e fazer reaparecer a pasta `web/public`. Ela não é usada: se aparecer, apague-a.

## Aviso importante

**Nunca** coloque a chave secreta (`sb_secret_…` ou `service_role`) no código, em ficheiros do repositório ou no site. Ela dá acesso total à base de dados. Guarde-a só nos Secrets do GitHub. O repositório é público, por isso qualquer coisa que entre nele fica visível a todos.

## Próximas fases

- Fase 2: site com feed, filtros e link para a vaga original; login com Google (ver "Site (Vercel)").
- Fase 3: perfil, CV, idiomas exigidos como filtro, tradução das vagas para português e match explicado.
- Fase 4: notificações no Telegram.
- Fase 5: mais fontes.
