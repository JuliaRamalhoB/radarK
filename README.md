# RadarK

O RadarK junta, num só lugar, estágios, vagas de nível inicial e hackathons de várias fontes abertas. Cada oportunidade guarda o link para a publicação original ("Ver vaga e candidatar-se"). Custo zero: só usa serviços gratuitos.

## O que já funciona (fase 1)

Um coletor em Python que corre de 6 em 6 horas e guarda tudo numa base de dados Supabase. Fontes:

- Devpost (hackathons)
- Greenhouse e Lever (quadros públicos de 48 empresas, lista em `collector/config/companies.toml`)
- Arbeitnow
- Remotive

Cada vaga indica se é **remunerada, não remunerada ou desconhecida** (com o valor, quando o anúncio o diz). Hackathons mostram o prêmio.

Só ficam vagas de estágio ou nível inicial. Hackathons ficam sempre. Vagas remotas do mundo todo e presenciais na Europa. O site (com o globo a girar, em preto, off-white e azul) vem na fase 2.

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
3. Para cada ficheiro da pasta `supabase/migrations/`, por ordem (`20261229000000_opportunities.sql`, depois `20261229000100_pay.sql`, depois `20261229000200_grants.sql`), copie todo o conteúdo, cole no editor e clique em **Run**.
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

## Aviso importante

**Nunca** coloque a chave secreta (`sb_secret_…` ou `service_role`) no código, em ficheiros do repositório ou no site. Ela dá acesso total à base de dados. Guarde-a só nos Secrets do GitHub. O repositório é público, por isso qualquer coisa que entre nele fica visível a todos.

## Próximas fases

- Fase 2: site com feed, filtros e link para a vaga original; login com Google.
- Fase 3: perfil, CV, idiomas exigidos como filtro, tradução das vagas para português e match explicado.
- Fase 4: notificações no Telegram.
- Fase 5: mais fontes.
