# Fontes do RadarK

Registo das fontes que o coletor lê. Todas são sem chave e gratuitas (custo: 0). Cada fonte nova entra aqui antes de ser ligada.

| Fonte | Padrão de acesso | Documentação / termos | Verificado em | Custo |
| --- | --- | --- | --- | --- |
| Ashby | `https://api.ashbyhq.com/posting-api/job-board/{empresa}` | [Job Postings API](https://developers.ashbyhq.com/docs/public-job-posting-api), [termos](https://www.ashbyhq.com/resources/terms) | 2026-12-31 | custo: 0 |
| Arbeitnow | `https://www.arbeitnow.com/api/job-board-api` | [documentação](https://www.arbeitnow.com/blog/job-board-api), [termos](https://www.arbeitnow.com/terms) | 2026-12-31 | custo: 0 |
| Greenhouse | `https://boards-api.greenhouse.io/v1/boards/{empresa}/jobs?content=true` | [Job Board API](https://developers.greenhouse.io/job-board.html) | 2026-12-31 | custo: 0 |
| Lever | `https://api.lever.co/v0/postings/{empresa}?mode=json` | [Postings API](https://github.com/lever/postings-api) | 2026-12-31 | custo: 0 |

## Notas

- **Arbeitnow:** API pública sem chave. Os termos pedem um link de volta para Arbeitnow.com; cada vaga mostra "via Arbeitnow" e liga para o anúncio original. O `robots.txt` não bloqueia a API.
- **Greenhouse:** API pública dos quadros de vagas; só lemos (GET). O `robots.txt` de `boards-api.greenhouse.io` só bloqueia `/embed/`, que não usamos (revisto em 2026-12-31).
- **Lever:** API pública de vagas publicadas; só lemos (GET). O `robots.txt` de `api.lever.co` permite tudo (`Allow: /`), com `Crawl-delay: 1` (esperamos 1 s entre empresas; revisto em 2026-12-31).
- **Ashby:** API pública das vagas publicadas, sem chave; só lemos (GET) e não mostramos vagas com `isListed: false`. `api.ashbyhq.com/robots.txt` responde HTTP 401, ou seja, não há regras (RFC 9309: um 4xx não proíbe). Não encontrámos proibição de leitura por terceiros nem na documentação nem nos [termos](https://www.ashbyhq.com/resources/terms), que regem os clientes da Ashby. Ressalva: a documentação apresenta a API para a página de carreiras da própria empresa e há um [feed para parceiros](https://developers.ashbyhq.com/docs/dedicated-partner-job-feeds), por candidatura.

As empresas lidas no Greenhouse, no Lever e no Ashby estão em `collector/config/companies.toml`; `collector/scripts/check_companies.py` confirma que os quadros respondem e quantas vagas cada um tem.

## Desligadas

Regra: nunca usar uma fonte cujos termos ou `robots.txt` proíbam o nosso uso. Não há código destas fontes no coletor (o que existia continua no histórico do git). Verificado em 2026-12-31.

| Fonte | Motivo | Texto |
| --- | --- | --- |
| Devpost (`https://devpost.com/api/hackathons`) | Os [termos de serviço](https://info.devpost.com/legal/devpost/terms-of-service) proíbem o acesso automático. | "Uses manual or automated software, devices, scripts robots, or other means or processes to access, “scrape,” “crawl” or “spider” the Site, User Content (including User Profiles and Team Pages), or any related data or information" |
| Remotive (`https://remotive.com/api/remote-jobs`) | O [`robots.txt`](https://remotive.com/robots.txt) bloqueia o caminho e os [termos da API](https://github.com/remotive-com/remote-jobs-api) proíbem mostrar as vagas para recolher registos (o nosso site pede login). | `Disallow: /api/*` e "Displaying our jobs in order to collect signups/email addresses to show a listing constitutes a breach of our terms of services." |
| SmartRecruiters (`https://api.smartrecruiters.com/v1/companies/{empresa}/postings`) | O [`robots.txt`](https://api.smartrecruiters.com/robots.txt) só permite o caminho ao `LinkedInBot` e bloqueia todos os outros. | `User-agent: LinkedInBot` `Allow: /v1/companies/` `User-agent: *` `Disallow: /` |
