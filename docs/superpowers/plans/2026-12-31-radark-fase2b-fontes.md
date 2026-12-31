# RadarK Fase 2b — Fontes de todas as áreas — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Real internship/entry opportunities from every field in Europe, at zero cost and within every source's rules, via four more public ATS feeds, a curated employer list of ~100–150 boards across all areas, and a hand-curated programmes file.

**Architecture:** Extend `collector/src/radark/sources/ats.py`'s `_BoardSource` pattern with Ashby, SmartRecruiters, Personio (XML) and Recruitee sources; companies come from `collector/config/companies.toml`. A new `CuratedSource` emits entries of `collector/config/programs.toml`. `docs/fontes.md` records each source's access method, terms link, check date and cost.

**Tech Stack:** Python 3.12, httpx, pydantic v2, pytest + respx, stdlib `xml.etree.ElementTree`, rejecting any XML containing `<!DOCTYPE` or `<!ENTITY` (no new dependency).

**Spec:** `docs/superpowers/specs/2026-12-31-radark-fase2b-fontes-design.md`

## Global Constraints

- Zero cost: every source keyless or free without card, terms allowing our real use (small invited group, behind login, storing title/company/location/link/description), robots.txt not disallowing the paths used. Each source listed in `docs/fontes.md` with: name, access URL pattern, terms/docs link, date checked (2026-12-31 or later), "custo: 0".
- No HTML scraping of sites without a feed/API.
- Keep filters: level internship/entry only, and Europe or worldwide-remote only (`is_europe_or_worldwide`).
- Ashby postings with `isListed: false` are never emitted.
- URLs emitted must be `http`/`https`; anything else is dropped with a warning.
- Company `areas` in `companies.toml` use the area slugs: `tecnologia, ciencias_vida, engenharia, negocios, marketing, direito, design, saude, ciencias_exatas, educacao_social, outras`.
- Curated programmes: nothing invented — every URL verified to answer HTTP 200 at the time of adding; deadline and pay only when the official page states them; `active = false` entries are never emitted.
- One bad board/entry never stops a run; a whole source failing never stops other sources.
- User-Agent stays `RadarK/0.1 (+https://github.com/JuliaRamalhoB/radarK)`; ≥1s between boards of the same source.
- Run commands with `collector/.venv/Scripts/python` (Windows). Repo root: `C:\Users\User\Projetos\radar-oportunidades`. Existing 248 collector tests stay green.

## Review Focus

1. A board returns 200 with an empty/unexpected payload (HTML error page, `{}`, XML with no positions) → that board is skipped with a warning; other boards continue. Test per new source.
2. A posting dated far in the past or with no location → location-less postings are treated like the existing sources (not emitted unless remote/worldwide markers); never crash. Test per new source.
3. Personio XML with odd characters / CDATA HTML description → parsed to plain text via `html_to_text`; no entity-expansion surprises. Test in Task 3.
4. A programme whose deadline has passed → closed by the existing `close_expired`; an `active = false` programme → never emitted. Test in Task 5.
5. Total run time with ~150 boards fits GitHub Actions' 20-minute limit. Measured in Task 6.

---

### Task 1: Groundwork — URL check, area hints, ATS registry, sources register

**Files:**
- Modify: `collector/src/radark/models.py` (`Opportunity.build` rejects non-http(s) `url` with `ValueError`)
- Modify: `collector/src/radark/area.py` (company hints accept every area slug; legacy `biotecnologia` still maps to `ciencias_vida`)
- Modify: `collector/src/radark/http.py` (add `get_text(client, url, timeout=None) -> str` with the same retry/backoff/SourceError behaviour as `get_json`)
- Modify: `collector/src/radark/sources/ats.py` (`Company.ats` accepts `greenhouse|lever|ashby|smartrecruiters|personio|recruitee`; `BOARD_URLS: dict[str, str]` mapping each ats to its URL template; `load_companies` rejects unknown ats/area values with a clear error)
- Modify: `collector/config/companies.toml` (areas → slugs: `biotecnologia` → `ciencias_vida`)
- Modify: `collector/scripts/check_companies.py` (uses `BOARD_URLS`; also reports how many postings each board returned)
- Create: `docs/fontes.md` (existing sources: Devpost, Arbeitnow, Remotive, Greenhouse, Lever — each with access pattern, docs/terms link, check date, custo 0)
- Tests: `collector/tests/test_models.py` (new), `test_area.py`, `test_ats.py`

**Interfaces:**
- Produces: `get_text`; `BOARD_URLS` keys `greenhouse, lever, ashby, smartrecruiters, personio, recruitee` with `{token}` placeholder (Ashby `https://api.ashbyhq.com/posting-api/job-board/{token}`, SmartRecruiters `https://api.smartrecruiters.com/v1/companies/{token}/postings`, Personio `https://{token}.jobs.personio.de/xml`, Recruitee `https://{token}.recruitee.com/api/offers/`); `area.COMPANY_HINTS` covers all slugs.

- [ ] **Step 1: Failing tests:** `Opportunity.build(... url="javascript:alert(1)")` raises `ValueError`; `url="https://x"` ok; `classify_areas("Trainee", ["direito"]) == ["direito"]`; `classify_areas("Intern", ["biotecnologia"]) == ["ciencias_vida"]`; `load_companies` on a toml with `ats="workday"` raises `ValueError`; `get_text` retries like `get_json` (respx).
- [ ] **Step 2: Run** → FAIL. **Step 3: Implement.** Sources already skip a posting whose `_map` raises `ValueError`; confirm Arbeitnow/Remotive/Devpost catch it too (they do: `ValueError` is in each except tuple) and log at warning for the URL case.
- [ ] **Step 4: Full suite** green; `collector/.venv/Scripts/python collector/scripts/check_companies.py` → all 48 still 200.
- [ ] **Step 5: Commit** `feat(collector): http(s)-only URLs, all-area company hints, ATS registry, sources register`.

### Task 2: Ashby and SmartRecruiters sources

**Files:**
- Modify: `collector/src/radark/sources/ats.py` (`AshbySource`, `SmartRecruitersSource` on `_BoardSource`)
- Modify: `collector/src/radark/run.py` (`build_sources` + `SOURCE_ORDER` include `ashby`, `smartrecruiters` after `lever`)
- Create: `collector/tests/fixtures/ashby_board.json`, `collector/tests/fixtures/smartrecruiters_postings.json` — trimmed REAL responses recorded from one real European company board each (keep ≤8 postings, include at least one intern/entry posting in Europe, one senior, one outside Europe, and for Ashby one `isListed: false`; edit values only to create missing cases and say so in the report)
- Tests: `collector/tests/test_ats.py` (or `test_ashby.py` / `test_smartrecruiters.py`)
- Modify: `docs/fontes.md`

**Interfaces:**
- Ashby: items = `payload["jobs"]`; title `title`; location `location` (+ `address.postalAddress.addressCountry`, `isRemote`/`workplaceType`); description `descriptionPlain` (else `html_to_text(descriptionHtml)`); level from `classify_level(title, description, [employmentType])` (`Intern` ⇒ internship); url `jobUrl`; posted `publishedAt`; source_id `{token}:{id}`; skip `isListed is False`.
- SmartRecruiters: items = `payload["content"]`; title `name`; location from `location.city`/`location.country` (+ `location.remote`); level from title + `experienceLevel.label` + `typeOfEmployment.label` (`Internship` ⇒ internship, `Entry Level` ⇒ entry); url `https://jobs.smartrecruiters.com/{token}/{id}` unless the payload carries a public posting URL; description: the list endpoint has none → `""` (do not fetch per-posting details); posted `releasedDate`.
- Both: tags = `company.areas` + department/function name when present; organization = `company.name`.

- [ ] **Step 1: Record fixtures** with a one-off script outside the repo (scratchpad), then write failing tests: emits only the intern/entry European posting(s); senior, non-Europe and unlisted skipped; malformed board (`{}` and HTML string) → board skipped, no crash; `build_sources(["ashby","smartrecruiters"], path)` returns both.
- [ ] **Step 2: Run** → FAIL. **Step 3: Implement.** **Step 4: Full suite** green.
- [ ] **Step 5: Commit** `feat(collector): Ashby and SmartRecruiters sources`.

### Task 3: Personio (XML) and Recruitee sources

**Files:**
- Modify: `collector/src/radark/sources/ats.py` (`PersonioSource` overriding the payload fetch to use `get_text` + XML parsing; `RecruiteeSource`)
- Modify: `collector/src/radark/run.py` (`personio`, `recruitee` after `smartrecruiters`)
- Create: `collector/tests/fixtures/personio_board.xml`, `collector/tests/fixtures/recruitee_offers.json` (trimmed REAL responses, same rules as Task 2)
- Tests: new test cases; Modify: `docs/fontes.md`

**Interfaces:**
- `_BoardSource` gains `def _payload(self, client, url) -> Any` defaulting to `get_json(client, url, timeout=BOARD_TIMEOUT)`; Personio overrides with `get_text` + `ElementTree.fromstring` (reject DOCTYPE/entities: if the text contains `<!DOCTYPE` or `<!ENTITY`, raise `ValueError` → board skipped).
- Personio: items = `<position>` elements; title `name`; location `office` (+ `additionalOffices`); level from title + `employmentType` (`intern`/`trainee` ⇒ internship) + `seniority` (`entry-level`/`student` ⇒ entry or internship as classify_level decides); description = `html_to_text` of all `jobDescription/value` joined; url `https://{token}.jobs.personio.de/job/{id}`; posted `createdAt`; tags = company areas + `department`.
- Recruitee: items = `payload["offers"]`; title `title`; location `location` / `city`+`country` (+ `remote`); level from title + `employment_type_code`/`experience_code` (`internship` ⇒ internship, `entry_level`/`student` ⇒ entry); description `html_to_text(description + requirements)`; url `careers_url`; posted `published_at`; tags = company areas + `department`.

- [ ] **Step 1: Record fixtures, failing tests** (as Task 2, plus: Personio CDATA HTML description → plain text; XML with `<!DOCTYPE` → board skipped).
- [ ] **Step 2–4:** FAIL → implement → full suite green.
- [ ] **Step 5: Commit** `feat(collector): Personio and Recruitee sources`.

### Task 4: Curated employer list across all areas

**Files:**
- Modify: `collector/config/companies.toml` (grow to ~100–150 boards)
- Create: `collector/scripts/find_boards.py` (given candidate company names and slug guesses, tries each ATS endpoint in `BOARD_URLS` and prints which answer 200 with ≥1 posting; polite: ≥0.5s between requests)
- Modify: `docs/fontes.md` (coverage table: boards per area)

**Behavior:** Pick real employers with a European presence that publish internships/graduate roles, balanced across areas, ≥5 boards per area where achievable: ciencias_vida (pharma/biotech), saude, negocios (consulting, banking, finance), engenharia (industry, energy, automotive, aerospace), marketing (agencies, media, consumer brands), design (design/architecture studios, product design), direito (international law firms / legal-tech), educacao_social (NGOs, international organisations, education), ciencias_exatas (research institutes, data/science companies), tecnologia (keep existing). Each added board must pass `check_companies.py` (HTTP 200, parseable). Prefer boards that currently show ≥1 European intern/entry posting when run through the collector; boards with none are still allowed if the employer historically posts internships (say so in a toml comment). Remove any existing board that now fails.

- [ ] **Step 1: Build candidates** (web search allowed for discovering which ATS a company uses; never scrape career pages), run `find_boards.py`, add verified boards with slug areas.
- [ ] **Step 2: Verify** `check_companies.py` → all OK; run the collector with `--store json --out` a scratch file and report per-source and per-area counts of emitted opportunities.
- [ ] **Step 3: Full suite** green. **Step 4: Commit** `feat(collector): curated employers across all areas`.

### Task 5: Curated programmes

**Files:**
- Create: `collector/config/programs.toml`, `collector/src/radark/sources/curated.py` (`CuratedSource`, name `curated`)
- Modify: `collector/src/radark/run.py` (`curated` first in `SOURCE_ORDER`)
- Tests: `collector/tests/test_curated.py`; Modify: `docs/fontes.md`

**Interfaces:**
- toml schema per `[[program]]`: `id` (slug, unique), `title`, `organization`, `url` (http/https), `kind` (one of `Kind`), `areas` (slugs), `location` (optional), `mode` (`remote|onsite|hybrid|unknown`), `pay` (`paid|unpaid|unknown`), `pay_detail` (optional), `deadline` (optional ISO date), `starts_at` (optional), `active` (bool, default true), `description` (short PT/EN text, optional), `checked` (ISO date when the URL and facts were verified).
- `load_programs(path) -> list[dict]` validates schema (unknown kind/area/mode/pay, duplicate id, non-http URL → `ValueError` naming the entry). `CuratedSource.fetch` emits `Opportunity` for `active` entries only; `source_id = id`; `attribution = "curadoria RadarK"`; level `internship` for internship/research kinds, `unknown` otherwise.
- Initial content: ~10–20 entries, each URL fetched and confirmed 200 (official pages only): EU institutions traineeships (European Commission Blue Book, European Parliament Schuman, ECB traineeships, other EU agencies), EMBL, CERN student programmes, ESA, iGEM, BioHackathon Europe, plus at least two non-science programmes (e.g. international organisations' internship programmes). Fill deadline/pay only from the official page; if the application window is closed and the next is unknown, `active = false`.

- [ ] **Step 1: Failing tests:** schema errors raise with entry id; `active=false` not emitted; emitted opportunity carries `attribution`, areas, kind; a past `deadline` entry is emitted and then closed by `close_expired` (use existing store test helpers).
- [ ] **Step 2–3:** FAIL → implement + write `programs.toml` with verified entries (record the check date per entry).
- [ ] **Step 4: Full suite** green. **Step 5: Commit** `feat(collector): curated programmes source`.

### Task 6: End-to-end run, timing and docs

**Files:**
- Modify: `README.md` (sources section: list of sources now, link to `docs/fontes.md`, how to suggest a company/programme)
- Modify: `.github/workflows/collect.yml` only if timing requires (e.g. timeout 30 min)

- [ ] **Step 1: Run** `collector/.venv/Scripts/python -m radark.run --store json --out <scratchpad>/opps.json` and time it; report per-source counts, per-area counts, failures.
- [ ] **Step 2:** If >15 min, reduce per-board sleep to 0.5s or raise the workflow timeout (both free) and re-measure.
- [ ] **Step 3: Update README**; verify no secrets/emails (`grep -nE "sbp_|sb_secret_[A-Za-z0-9]|@gmail" README.md docs/fontes.md` → none).
- [ ] **Step 4: Commit** `docs: sources overview and run timing`.
