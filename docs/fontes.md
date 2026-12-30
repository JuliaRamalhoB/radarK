# Fontes do RadarK

Registo das fontes que o coletor lê. Todas são sem chave e gratuitas (custo: 0). Cada fonte nova entra aqui antes de ser ligada.

| Fonte | Padrão de acesso | Documentação / termos | Verificado em | Custo |
| --- | --- | --- | --- | --- |
| Arbeitnow | `https://www.arbeitnow.com/api/job-board-api` | [documentação](https://www.arbeitnow.com/blog/job-board-api), [termos](https://www.arbeitnow.com/terms) | 2026-12-31 | custo: 0 |
| Greenhouse | `https://boards-api.greenhouse.io/v1/boards/{empresa}/jobs?content=true` | [Job Board API](https://developers.greenhouse.io/job-board.html) | 2026-12-31 | custo: 0 |
| Lever | `https://api.lever.co/v0/postings/{empresa}?mode=json` | [Postings API](https://github.com/lever/postings-api) | 2026-12-31 | custo: 0 |

## Notas

- **Arbeitnow:** API pública sem chave. Os termos pedem um link de volta para Arbeitnow.com; cada vaga mostra "via Arbeitnow" e liga para o anúncio original. O `robots.txt` não bloqueia a API.
- **Greenhouse:** API pública dos quadros de vagas; só lemos (GET). O `robots.txt` só bloqueia `/embed/`.
- **Lever:** API pública de vagas publicadas; só lemos (GET). O `robots.txt` permite tudo, com `Crawl-delay: 1` (esperamos 1 s entre empresas).

As empresas lidas no Greenhouse e no Lever estão em `collector/config/companies.toml`; `collector/scripts/check_companies.py` confirma que os quadros respondem e quantas vagas cada um tem.

## Desligadas

Regra: nunca usar uma fonte cujos termos ou `robots.txt` proíbam o nosso uso. O código destas fontes foi removido (continua no histórico do git). Verificado em 2026-12-31.

| Fonte | Motivo | Texto |
| --- | --- | --- |
| Devpost (`https://devpost.com/api/hackathons`) | Os [termos de serviço](https://info.devpost.com/legal/devpost/terms-of-service) proíbem o acesso automático. | "Uses manual or automated software, devices, scripts robots, or other means or processes to access, “scrape,” “crawl” or “spider” the Site, User Content (including User Profiles and Team Pages), or any related data or information" |
| Remotive (`https://remotive.com/api/remote-jobs`) | O [`robots.txt`](https://remotive.com/robots.txt) bloqueia o caminho e os [termos da API](https://github.com/remotive-com/remote-jobs-api) proíbem mostrar as vagas para recolher registos (o nosso site pede login). | `Disallow: /api/*` e "Displaying our jobs in order to collect signups/email addresses to show a listing constitutes a breach of our terms of services." |
