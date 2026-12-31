# Fontes do RadarK

Registo das fontes que o coletor lê. Todas são sem chave e gratuitas (custo: 0). Cada fonte nova entra aqui antes de ser ligada.

| Fonte | Padrão de acesso | Documentação / termos | Verificado em | Custo |
| --- | --- | --- | --- | --- |
| Ashby | `https://api.ashbyhq.com/posting-api/job-board/{empresa}` | [Job Postings API](https://developers.ashbyhq.com/docs/public-job-posting-api), [termos](https://www.ashbyhq.com/resources/terms) | 2026-12-31 | custo: 0 |
| Arbeitnow | `https://www.arbeitnow.com/api/job-board-api` | [documentação](https://www.arbeitnow.com/blog/job-board-api), [termos](https://www.arbeitnow.com/terms) | 2026-12-31 | custo: 0 |
| Curadoria RadarK | `collector/config/programs.toml` (curadoria manual, links oficiais; o coletor não acede a estes sites) | páginas oficiais de cada programa | 2026-12-31 | custo: 0 |
| Greenhouse | `https://boards-api.greenhouse.io/v1/boards/{empresa}/jobs?content=true` | [Job Board API](https://developers.greenhouse.io/job-board.html) | 2026-12-31 | custo: 0 |
| Lever | `https://api.lever.co/v0/postings/{empresa}?mode=json` | [Postings API](https://github.com/lever/postings-api) | 2026-12-31 | custo: 0 |
| Personio | `https://{empresa}.jobs.personio.de/xml` (e `?language=en`) | [feed XML de vagas](https://developer.personio.de/docs/retrieving-open-job-positions) | 2026-12-31 | custo: 0 |

## Notas

- **Curadoria RadarK:** programas, hackathons e competições escolhidos à mão. Cada endereço respondeu HTTP 200 quando foi adicionado; prazo e remuneração só quando a página oficial os indica; as entradas com `active = false` ficam no ficheiro e não aparecem. Cada vaga mostra "curadoria RadarK". Sites que recusaram os nossos pedidos automáticos (por exemplo Parlamento Europeu, Conselho da UE, OCDE, Conselho da Europa, James Dyson Award) ficaram de fora. A lista precisa de revisão periódica.
- **Arbeitnow:** API pública sem chave. Os termos pedem um link de volta para Arbeitnow.com; cada vaga mostra "via Arbeitnow" e liga para o anúncio original. O `robots.txt` não bloqueia a API.
- **Greenhouse:** API pública dos quadros de vagas; só lemos (GET). O `robots.txt` de `boards-api.greenhouse.io` só bloqueia `/embed/`, que não usamos (revisto em 2026-12-31).
- **Lever:** API pública de vagas publicadas; só lemos (GET). O `robots.txt` de `api.lever.co` permite tudo (`Allow: /`), com `Crawl-delay: 1` (esperamos 1 s entre empresas; revisto em 2026-12-31).
- **Ashby:** API pública das vagas publicadas, sem chave; só lemos (GET) e não mostramos vagas com `isListed: false`. `api.ashbyhq.com/robots.txt` responde HTTP 401, ou seja, não há regras (RFC 9309: um 4xx não proíbe). Não encontrámos proibição de leitura por terceiros nem na documentação nem nos [termos](https://www.ashbyhq.com/resources/terms), que regem os clientes da Ashby. Ressalva: a documentação apresenta a API para a página de carreiras da própria empresa e há um [feed para parceiros](https://developers.ashbyhq.com/docs/dedicated-partner-job-feeds), por candidatura.
- **Personio:** feed XML público das vagas abertas, sem chave; só lemos (GET). O `robots.txt` de `{empresa}.jobs.personio.de` permite tudo (`Allow: /`). O feed por omissão só traz os textos na língua principal da empresa; quando falta alguma descrição, pedimos também `?language=en` (parâmetro que a página de documentação citada não descreve). A documentação apresenta o feed para a página de carreiras da própria empresa ("Integrate open positions into your jobsite") e não refere restrições nem terceiros. Página de termos inacessível em 2026-12-31: os [termos](https://www.personio.com/terms/) e o [PDF no `hr.personio.de`](https://hr.personio.de/hubfs/EN_Downloads/EN_Personio_Website_GTC.pdf) recusaram os nossos pedidos automáticos; a documentação apresenta o feed XML como público.

As empresas lidas no Greenhouse, no Lever, no Ashby e no Personio estão em `collector/config/companies.toml`; `collector/scripts/check_companies.py` confirma que os quadros respondem e quantas vagas cada um tem.

## Cobertura por área

Quadros em `collector/config/companies.toml` em 2026-12-30: 144. Um quadro pode contar em mais de uma área, por isso a soma passa de 144. As vagas são as que o coletor emitiu numa corrida completa (666 no total, incluindo Arbeitnow); a área de cada vaga vem do título, departamento ou descrição, não só da empresa. Candidaturas espontâneas ("Initiativbewerbung", "open application", "talent pool" e semelhantes) não contam como vagas: são descartadas em todas as fontes.

| Área | Quadros | Vagas emitidas |
| --- | ---: | ---: |
| `tecnologia` | 58 | 216 |
| `negocios` | 32 | 302 |
| `ciencias_exatas` | 21 | 20 |
| `ciencias_vida` | 19 | 18 |
| `engenharia` | 19 | 26 |
| `marketing` | 18 | 94 |
| `design` | 8 | 45 |
| `direito` | 8 | 62 |
| `educacao_social` | 7 | 9 |
| `saude` | 7 | 24 |
| `outras` | 0 | 7 |

Zonas fracas: `educacao_social` emite poucas vagas (a maioria das ONG e organizações internacionais não usa estes quatro sistemas); em `design`, só a Zaha Hadid Architects é um ateliê de arquitetura; muitos dos quadros de `ciencias_vida` são de empresas dos EUA, que raramente publicam vagas na Europa; os escritórios de advogados são quase todos alemães (Personio).

Para procurar o quadro de uma empresa: `collector/scripts/find_boards.py "Nome|slug"`. Um resultado só diz que o endereço existe; confirmar sempre que o quadro é mesmo dessa empresa.

## Desligadas

Regra: nunca usar uma fonte cujos termos ou `robots.txt` proíbam o nosso uso. Não há código destas fontes no coletor (o que existia continua no histórico do git). Verificado em 2026-12-31.

| Fonte | Motivo | Texto |
| --- | --- | --- |
| Devpost (`https://devpost.com/api/hackathons`) | Os [termos de serviço](https://info.devpost.com/legal/devpost/terms-of-service) proíbem o acesso automático. | "Uses manual or automated software, devices, scripts robots, or other means or processes to access, “scrape,” “crawl” or “spider” the Site, User Content (including User Profiles and Team Pages), or any related data or information" |
| Remotive (`https://remotive.com/api/remote-jobs`) | O [`robots.txt`](https://remotive.com/robots.txt) bloqueia o caminho e os [termos da API](https://github.com/remotive-com/remote-jobs-api) proíbem mostrar as vagas para recolher registos (o nosso site pede login). | `Disallow: /api/*` e "Displaying our jobs in order to collect signups/email addresses to show a listing constitutes a breach of our terms of services." |
| SmartRecruiters (`https://api.smartrecruiters.com/v1/companies/{empresa}/postings`) | O [`robots.txt`](https://api.smartrecruiters.com/robots.txt) só permite o caminho ao `LinkedInBot` e bloqueia todos os outros. | `User-agent: LinkedInBot` `Allow: /v1/companies/` `User-agent: *` `Disallow: /` |
| Recruitee (`https://{empresa}.recruitee.com/api/offers/`) | O acesso sem chave acaba a 10 de fevereiro de 2027 e o token só é gerado por um utilizador de cada empresa ([Authentication](https://docs.recruitee.com/reference/authentication-1)), por isso deixámos já de a usar. Verificado em 2026-12-31. | "Deadline for introducing the token to calls is **10 February 2027**" e "Calls without the authorization header will return the `401 Unauthorized` error" |
