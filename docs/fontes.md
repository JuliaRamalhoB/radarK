# Fontes do RadarK

Registo das fontes que o coletor lê. Todas são sem chave e gratuitas (custo: 0). Cada fonte nova entra aqui antes de ser ligada.

| Fonte | Padrão de acesso | Documentação / termos | Verificado em | Custo |
| --- | --- | --- | --- | --- |
| Devpost | `https://devpost.com/api/hackathons` | [termos](https://info.devpost.com/legal/devpost/terms-of-service), [robots.txt](https://devpost.com/robots.txt) | 2026-12-31 | custo: 0 |
| Arbeitnow | `https://www.arbeitnow.com/api/job-board-api` | [documentação](https://www.arbeitnow.com/blog/job-board-api), [termos](https://www.arbeitnow.com/terms) | 2026-12-31 | custo: 0 |
| Remotive | `https://remotive.com/api/remote-jobs` | [documentação e termos](https://github.com/remotive-com/remote-jobs-api), [robots.txt](https://remotive.com/robots.txt) | 2026-12-31 | custo: 0 |
| Greenhouse | `https://boards-api.greenhouse.io/v1/boards/{empresa}/jobs?content=true` | [Job Board API](https://developers.greenhouse.io/job-board.html) | 2026-12-31 | custo: 0 |
| Lever | `https://api.lever.co/v0/postings/{empresa}?mode=json` | [Postings API](https://github.com/lever/postings-api) | 2026-12-31 | custo: 0 |

## Notas

- **Devpost:** o endereço é um JSON público, sem documentação oficial. O `robots.txt` não bloqueia o caminho, mas os termos de serviço (secção "Code of Conduct") proíbem o acesso ao site por programas automáticos. **Por decidir:** manter ou desligar esta fonte.
- **Arbeitnow:** API pública sem chave. Os termos pedem um link de volta para Arbeitnow.com; cada vaga mostra "via Arbeitnow" e liga para o anúncio original.
- **Remotive:** pede link para o URL no Remotive e a menção "via Remotive" (fazemos as duas coisas), no máximo 4 pedidos por dia (corremos de 6 em 6 horas), e não permite reenviar as vagas a outros agregadores. **Por decidir:** os termos também proíbem mostrar as vagas para recolher registos ou e-mails (o nosso site pede login, só por convite), e o `robots.txt` tem `Disallow: /api/*`, apesar de a própria API ser divulgada para programadores.
- **Greenhouse:** API pública dos quadros de vagas; só lemos (GET). O `robots.txt` só bloqueia `/embed/`.
- **Lever:** API pública de vagas publicadas; só lemos (GET). O `robots.txt` permite tudo, com `Crawl-delay: 1` (esperamos 1 s entre empresas).

As empresas lidas no Greenhouse e no Lever estão em `collector/config/companies.toml`; `collector/scripts/check_companies.py` confirma que os quadros respondem e quantas vagas cada um tem.
