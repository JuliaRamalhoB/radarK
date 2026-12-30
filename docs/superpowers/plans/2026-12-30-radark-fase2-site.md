# RadarK Fase 2 — Site Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A public home page with the rotating black-and-white globe, plus a Google-login, invite-only feed and detail page over the collector's opportunities, with every opportunity classified into areas.

**Architecture:** The Python collector gains an area classifier, so every row carries `areas`. Supabase gains an invite list, an `is_allowed()` RLS gate and an anon-callable `radar_stats()` aggregate. A Next.js app in `web/` reads Supabase server-side with the user's session; filters live in URL params; pure logic sits in tested modules under `web/src/lib/`.

**Tech Stack:** Python 3.12 + pytest (collector); Postgres/Supabase SQL; Next.js (latest stable, App Router) + TypeScript + Tailwind CSS + `@supabase/ssr` + `@supabase/supabase-js` + `cobe` + Vitest.

**Spec:** `docs/superpowers/specs/2026-12-30-radark-fase2-site-design.md` (general design: `docs/superpowers/specs/2026-12-29-radark-design.md`; approved mockup: `docs/superpowers/specs/assets/2026-12-30-fase2-home-mockup.html`).

## Global Constraints

- Colors only: ink `#121212`, paper `#f4f1ea`, blue `#1d3fd6`, white `#ffffff` (text on blue), muted `#5b5a55`; grid lines `rgba(29,63,214,.13)` every 24px and `rgba(29,63,214,.24)` every 120px.
- Fonts: Young Serif (headings), IBM Plex Sans (body), IBM Plex Mono (dates, values, counts, tags) via `next/font/google`.
- Forbidden: gradients (other than the 1px-line grid background technique), any `box-shadow`/`drop-shadow`, `border-radius` > 0 on UI elements, glassmorphism/blur, decorative emoji, Inter/Roboto/Arial/system-ui, purple.
- Every button/link-button: `white-space: nowrap`, height 44–48px; on viewports < 640px the primary action is full width rather than wrapping.
- Pay badge copy: "REMUNERADO" (blue fill, white text; below it `pay_detail` or "valor não divulgado"), "NÃO REMUNERADO" (1.5px solid ink outline), "NÃO INFORMADO" (1.5px dashed muted outline). Hackathon/competition/event: "PRÊMIO" blue badge with `prize`, or no badge; never a pay badge.
- Primary CTA copy: "Ver vaga e candidatar-se ↗" (internship/job_entry/research), "Ver evento e inscrever-se ↗" (hackathon/competition/event); opens `url` in a new tab with `rel="noopener noreferrer"`.
- Area slugs exactly: `tecnologia, ciencias_vida, engenharia, negocios, marketing, direito, design, saude, ciencias_exatas, educacao_social, outras`; labels exactly as in spec §6.
- UI copy in Brazilian Portuguese.
- Only `status = 'open'` rows appear in the feed.
- Site env: only `NEXT_PUBLIC_SUPABASE_URL` and `NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY`. Never a service-role/secret key in `web/`. No secret or personal email committed anywhere.
- Every new table has RLS enabled and explicit `grant`s (new Supabase projects do not auto-grant).
- Description rendered as plain text with preserved line breaks; never `dangerouslySetInnerHTML`.
- `prefers-reduced-motion: reduce` → globe does not rotate.
- Collector commands run with `collector/.venv/Scripts/python` on Windows; existing 224 tests must stay green.

## Review Focus

1. A signed-in Google user whose email is NOT in `allowed_emails` → sees the "ainda não está na lista de convidados" message and gets zero opportunity rows (RLS, not just UI). Test: SQL policy uses `public.is_allowed()`; web access-state test for the not-allowed branch.
2. Search text containing `%`, `_`, `,` or `)` → treated literally, never breaks the PostgREST filter. Test in Task 4 (`buildFeedQuery` escapes).
3. Opportunity id contains `:` (e.g. `devpost:32026`) → detail URL round-trips. Test in Task 4 (`detailHref`/`parseDetailId`).
4. "Legal Intern" at a software company → `direito`, not `tecnologia`; generic "Intern" at a biotech board → `ciencias_vida`. Test in Task 1.
5. Unknown/garbage URL params (`?area=xyz&pay=banana&page=-3`) → ignored, defaults used, no crash. Test in Task 4.

---

### Task 1: Collector — area classification

**Files:**
- Create: `collector/src/radark/area.py`
- Modify: `collector/src/radark/models.py` (add `areas: list[str]`, computed in `Opportunity.build`)
- Create: `supabase/migrations/20261230000000_areas.sql`
- Test: `collector/tests/test_area.py`; adjust any existing tests that compare full dumps.

**Interfaces:**
- Produces: `AREAS: tuple[str, ...]` (the 11 slugs in spec order); `classify_areas(title: str, tags: list[str], description: str = "") -> list[str]` returning slugs in `AREAS` order, never empty (`["outras"]` fallback). `Opportunity.areas` filled by `build()` unless explicitly passed. DB column `areas text[] not null default '{outras}'`.

- [ ] **Step 1: Write failing tests** in `test_area.py`:

```python
from radark.area import AREAS, classify_areas

def test_slugs():
    assert AREAS == ("tecnologia","ciencias_vida","engenharia","negocios","marketing",
                     "direito","design","saude","ciencias_exatas","educacao_social","outras")

def test_title_beats_company_hint():
    assert classify_areas("2027 - Legal Intern, Dublin", ["tecnologia", "Legal & Risk Mgmt"]) == ["direito"]

def test_marketing():
    assert classify_areas("Brand Marketing Intern, France", ["tecnologia", "Intern"]) == ["marketing"]

def test_software():
    assert classify_areas("Software Engineer, Intern", ["tecnologia"]) == ["tecnologia"]

def test_biotech_research():
    assert "ciencias_vida" in classify_areas("Research Intern, Protein Engineering", ["biotecnologia"])

def test_german_business():
    assert classify_areas("Werkstudent Controlling (m/w/d)", []) == ["negocios"]

def test_generic_uses_company_hint():
    assert classify_areas("Summer Intern 2027", ["biotecnologia"]) == ["ciencias_vida"]
    assert classify_areas("Intern", ["tecnologia"]) == ["tecnologia"]

def test_fallback():
    assert classify_areas("Praktikum", []) == ["outras"]

def test_hackathon_themes():
    assert classify_areas("HackTitan", ["Beginner Friendly", "Databases", "DevOps"]) == ["tecnologia"]
    assert "saude" in classify_areas("MedHacks", ["Health"])

def test_description_only_when_title_silent():
    assert classify_areas("Intern", [], "You will support our clinical trials team") == ["saude"]
    assert classify_areas("Software Intern", [], "clinical data platform") == ["tecnologia"]
```

Plus `test_build_sets_areas` in the same file: `Opportunity.build(...)` with title "UX Design Intern" yields `areas == ["design"]`.

- [ ] **Step 2: Run** `collector/.venv/Scripts/python -m pytest collector/tests/test_area.py -q` → FAIL (module missing).
- [ ] **Step 3: Implement `area.py`.** Multilingual keyword dictionary (EN/PT/DE/FR/ES/NL/IT) per area, matched on word boundaries, case-insensitive. Order of evidence: (1) title + non-hint tags; if any area matches, return those; (2) else first 500 chars of description; (3) else company hint tag (`tecnologia` → tecnologia, `biotecnologia` → ciencias_vida); (4) else `["outras"]`. The hint tags `tecnologia`/`biotecnologia` are excluded from step 1. Return in `AREAS` order, deduplicated. Then in `Opportunity.build`, set `fields.setdefault("areas", classify_areas(title, tags, description))`.
- [ ] **Step 4: Migration** `20261230000000_areas.sql`: add column `areas text[] not null default '{outras}'`; check constraint `areas <@ array[...11 slugs...]::text[] and cardinality(areas) > 0`; GIN index on `areas`. Validate it parses: `collector/.venv/Scripts/python -c "import pglast,sys;pglast.parse_sql(open(sys.argv[1],encoding='utf-8').read())" supabase/migrations/20261230000000_areas.sql` (install `pglast` into the venv if missing).
- [ ] **Step 5: Run the full suite** `collector/.venv/Scripts/python -m pytest collector/tests -q` → all pass.
- [ ] **Step 6: Commit** `feat(collector): classify opportunities into areas`.

### Task 2: Supabase — invite list, access gate, public stats

**Files:**
- Create: `supabase/migrations/20261230000100_access.sql`

**Interfaces:**
- Produces: table `public.allowed_emails(email text primary key check (email = lower(email)), note text, added_at timestamptz not null default now())`, RLS on, no policies, no grants to anon/authenticated. `public.is_allowed() returns boolean` (security definer, stable, `set search_path = ''`, true iff `lower(auth.jwt()->>'email')` is in the table), executable by `authenticated`. `public.radar_stats() returns json` (security definer, stable, `set search_path = ''`), executable by `anon` and `authenticated`, shape:

```json
{"open": 273, "paid": 33, "jobs": 193, "events": 77,
 "points": [{"country": "FR", "city": "Paris", "count": 12}]}
```

  `jobs` = open internship+job_entry+research; `events` = open hackathon+competition+event; `points` = open rows with mode in (onsite, hybrid) grouped by `country` and city, where city is `location` cut at the first comma and trimmed; rows with null country excluded.
- Replaces policy `opportunities_select_authenticated` with `opportunities_select_allowed` (`to authenticated using (public.is_allowed())`).

- [ ] **Step 1: Write the migration** as above. Revoke execute on both functions from `public` before granting to the named roles.
- [ ] **Step 2: Validate it parses** with the same pglast one-liner as Task 1.
- [ ] **Step 3: Commit** `feat(db): invite list, is_allowed gate and radar_stats`.

(The controller applies Tasks 1–2 migrations to the live project and runs SQL checks; implementers do not have database credentials.)

### Task 3: Web scaffold, design tokens and CI

**Files:**
- Create: `web/` via `npx create-next-app@latest web --ts --tailwind --eslint --app --src-dir --import-alias "@/*" --use-npm --no-turbopack` (accept current defaults otherwise); remove the starter page content and images.
- Create/modify: `web/src/app/layout.tsx` (fonts, `lang="pt-BR"`, metadata title "RadarK"), `web/src/app/globals.css` (tokens, grid background, focus style), `web/src/components/Header.tsx`, `web/src/components/Button.tsx`, `web/vitest.config.ts`, `web/.env.example`, `web/src/app/page.tsx` (placeholder hero text only).
- Modify: `.github/workflows/tests.yml` (add job `web`: setup-node 22 with npm cache on `web/package-lock.json`, `npm ci`, `npm run lint`, `npx tsc --noEmit`, `npm test`, `npm run build`, working-directory `web`).
- Modify: `.gitignore` (`web/node_modules/`, `web/.next/`, `web/.env*.local`).

**Interfaces:**
- Produces: CSS variables `--ink --paper --blue --muted --grid --grid-strong`; Tailwind theme colors `ink paper blue muted` and font families `serif` (Young Serif), `sans` (Plex Sans), `mono` (Plex Mono); `<Button variant="primary"|"outline" href? onClick? external?>` enforcing nowrap/height; `<Header right={ReactNode}>` with wordmark "Radar" + blue "K". `npm test` runs Vitest once (`vitest run`).

- [ ] **Step 1: Scaffold** and add deps: `npm i @supabase/ssr @supabase/supabase-js cobe` and `npm i -D vitest`.
- [ ] **Step 2: Configure Vitest** with `passWithNoTests: true` (tests are pure-logic only; the first ones arrive in Task 4).
- [ ] **Step 3: Implement tokens/layout/header/button** per Global Constraints and the mockup (`docs/superpowers/specs/assets/2026-12-30-fase2-home-mockup.html` is the visual reference: copy its grid background, header, button and badge styles).
- [ ] **Step 4: Verify** from `web/`: `npm run lint && npx tsc --noEmit && npm test && npm run build` → all succeed. Grep check: `grep -rnE "shadow|rounded|gradient|Inter|Roboto" web/src` returns nothing except the grid background lines in `globals.css`.
- [ ] **Step 5: Commit** `feat(web): scaffold Next.js app with RadarK design tokens and CI`.

### Task 4: Web domain logic (pure, tested)

**Files:**
- Create: `web/src/lib/areas.ts`, `web/src/lib/filters.ts`, `web/src/lib/query.ts`, `web/src/lib/badges.ts`, `web/src/lib/dates.ts`, `web/src/lib/geo.ts`, `web/src/lib/ids.ts`, `web/src/lib/types.ts`, and a `*.test.ts` beside each.

**Interfaces:**
- `types.ts`: `Opportunity` row type mirroring the DB columns used by the site (`id, kind, title, organization, description, url, location, country, mode, tags, areas, posted_at, deadline, prize, pay, pay_detail, attribution, first_seen_at, status, source`); `RadarStats` matching Task 2's JSON.
- `areas.ts`: `AREAS: readonly {slug, label}[]` (11, spec order); `areaLabel(slug): string`; `summarizeAreas(slugs: string[]): string` → `"Todas as áreas"` when empty, the labels joined by ", " up to 2, then `"Tecnologia, Design +2"`.
- `filters.ts`: `type Tab = "estagios" | "eventos"`; `type Filters = {tab, areas: string[], mode: "remoto"|"presencial"|"hibrido"|null, country: string|null, paidOnly: boolean, q: string, sort: "recentes"|"prazo", page: number}`; `parseFilters(sp: URLSearchParams | Record<string,string|string[]|undefined>): Filters` (defaults: estagios, [], null, null, false, "", recentes, 1; invalid values dropped; page clamped to 1..50; country must match `/^[A-Z]{2}$/`); `filtersToSearch(f: Filters): string` (omits defaults; stable order).
- `query.ts`: `PAGE_SIZE = 30`; `buildFeedQuery<Q extends FeedQueryLike>(q: Q, f: Filters): Q` applying: `eq("status","open")`; tab → `in("kind", [...])`; areas → `overlaps("areas", f.areas)`; mode remoto → `eq("mode","remote")`, presencial → `in("mode",["onsite","hybrid"])`, hibrido → `eq("mode","hybrid")`; country → `eq("country", ...)`; paidOnly → `eq("pay","paid")` on estagios, `not("prize","is",null)` on eventos; q → `or("title.ilike.*x*,organization.ilike.*x*")` with `x` escaped (backslash-escape `%`, `_`, `\`; strip `,()*` and quotes) and skipped if empty after escaping; sort recentes → `order("first_seen_at",{ascending:false})`, prazo → `order("deadline",{ascending:true,nullsFirst:false})`; `range(0, f.page*PAGE_SIZE - 1)`. `FeedQueryLike` is the minimal chainable interface those calls need, so tests use a recording fake.
- `badges.ts`: `payBadge(o: Pick<Opportunity,"kind"|"pay"|"pay_detail"|"prize">): {label: string, detail: string|null, style: "paid"|"unpaid"|"unknown"|"prize"} | null` per Global Constraints; `ctaLabel(kind): string`.
- `dates.ts`: `relativePt(iso: string, now: Date): string` → "hoje", "ontem", "há N dias", "há N semanas" (≥14 days), "há N meses" (≥60 days); `deadlinePt(iso: string, now: Date): string` → "prazo 18 jan" (same year) / "prazo 18 jan 2028", "prazo encerrado" if past.
- `geo.ts`: `CITY_COORDS` (≥80 European cities, key lowercased city name, value `[lat, lon]`), `COUNTRY_COORDS` (all `EUROPE_COUNTRIES` from the collector's `classify.py`, ISO-2 → centroid); `toMarkers(points: RadarStats["points"]): {location:[number,number], size:number}[]` → city coord, else country centroid, else dropped; points at the same coordinate merged; `size = min(0.1, 0.03 + 0.01*Math.sqrt(count))`.
- `ids.ts`: `detailHref(id: string): string` → `/vaga/${encodeURIComponent(id)}`; `parseDetailId(param: string): string` → `decodeURIComponent(param)`.

- [ ] **Step 1: Write the failing tests** for each module, including the Review Focus cases: `parseFilters({area:"xyz",pay:"banana",page:"-3"})` equals defaults; `buildFeedQuery` with `q: "50%_off, (x)"` records an `or` call whose string contains `50\\%\\_off` and no `,`/`(`/`)` from the input; `parseDetailId(detailHref("devpost:32026").split("/").pop()!) === "devpost:32026"`; `payBadge({kind:"hackathon",pay:"unknown",pay_detail:null,prize:"$1,700"})` → `{label:"PRÊMIO",detail:"$1,700",style:"prize"}`; `payBadge({kind:"internship",pay:"paid",pay_detail:null,prize:null})!.detail === "valor não divulgado"`; `toMarkers([{country:"FR",city:"Paris",count:4},{country:"FR",city:"Paris ",count:1}])` has one marker.
- [ ] **Step 2: Run** `npm test` in `web/` → FAIL.
- [ ] **Step 3: Implement** the modules.
- [ ] **Step 4: Run** `npm test && npx tsc --noEmit` → PASS.
- [ ] **Step 5: Commit** `feat(web): filters, query builder, badges, dates and globe markers`.

### Task 5: Supabase clients, Google login and access state

**Files:**
- Create: `web/src/lib/supabase/server.ts`, `web/src/lib/supabase/client.ts`, the session-refresh file required by the installed Next.js version (`src/middleware.ts` or `src/proxy.ts` — follow the `@supabase/ssr` docs for that version), `web/src/app/auth/callback/route.ts`, `web/src/components/AuthButtons.tsx` (client: "Entrar com Google" → `signInWithOAuth({provider:"google", options:{redirectTo: `${location.origin}/auth/callback`}})`; "Sair" → `signOut()` then refresh), `web/src/lib/access.ts` + `access.test.ts`.

**Interfaces:**
- `createServerSupabase(): Promise<SupabaseClient>` (cookies-based, reads env lazily, throws a clear error naming the missing variable); `createBrowserSupabase(): SupabaseClient`.
- `type Access = {state:"anon"} | {state:"not_allowed", email:string} | {state:"allowed", email:string}`; `resolveAccess(user: {email?:string}|null, isAllowed: boolean): Access` (pure, tested); `getAccess(): Promise<Access>` (server: `auth.getUser()`, then `rpc("is_allowed")` only when signed in).
- Callback: exchanges `code` for a session, redirects to `/`; on error redirects to `/?erro=login`.

- [ ] **Step 1: Write failing test** `access.test.ts` covering all three states (null user → anon; user + false → not_allowed with email; user + true → allowed).
- [ ] **Step 2: Implement**; run `npm test && npx tsc --noEmit && npm run build` (build must succeed with no env vars present).
- [ ] **Step 3: Commit** `feat(web): Supabase session, Google login and invite access state`.

### Task 6: Home hero and globe

**Files:**
- Create: `web/src/components/Globe.tsx` (client), `web/src/components/Hero.tsx`, `web/src/lib/stats.ts` (`getRadarStats(): Promise<RadarStats | null>` via `rpc("radar_stats")`, returns null on error).
- Modify: `web/src/app/page.tsx`.

**Interfaces:**
- `<Globe markers={Marker[]} />`: `cobe` with `dark: 0`, `baseColor [1,1,1]`, `markerColor` = blue in 0–1 RGB, `glowColor` = paper in 0–1 RGB, `mapSamples 18000`, `theta 0.25`, phi increment `0.0035`/frame unless reduced motion; destroys the globe on unmount; canvas has `role="img"` and `aria-label="Globo com as cidades onde há oportunidades"`; sized responsively (480px desktop, full width ≤ 360px on mobile) with devicePixelRatio ≤ 2.
- `<Hero stats access />`: layout from the mockup — headline "Estágios e hackathons que *encaixam* em você." (the word "encaixam" in blue), subline "Procuramos em empresas, universidades e plataformas de eventos a cada 6 horas. Você só vê o que serve.", globe center, stats right ("oportunidades abertas agora", "com remuneração confirmada"), note "pontos azuis = onde há oportunidades"; stacked on < 900px. When stats is null, the numbers show "—".
- Page header right side: anon → `Entrar com Google`; signed in → email (mono, truncated) + `Sair`. `?erro=login` shows a one-line notice "Não foi possível entrar. Tente de novo."

- [ ] **Step 1: Implement** the components and page.
- [ ] **Step 2: Verify** `npm run lint && npx tsc --noEmit && npm test && npm run build`. Then run `npm run dev` with the controller-provided `web/.env.local` and check `/` renders the globe with markers and real counts (screenshot or HTML fetch showing the counts).
- [ ] **Step 3: Commit** `feat(web): home hero with rotating globe and live counts`.

### Task 7: Feed — tabs, filters, list, load more

**Files:**
- Create: `web/src/components/feed/Feed.tsx` (server), `FeedTabs.tsx`, `FilterBar.tsx` (client; updates the URL via `router.replace` with `filtersToSearch`), `AreaMenu.tsx` (client), `CountryMenu.tsx` (client), `OpportunityRow.tsx`, `PayBadge.tsx`, `LoadMore.tsx`, `web/src/lib/feed.ts` (`getFeed(f: Filters): Promise<{rows: Opportunity[], hasMore: boolean, counts: {estagios:number, eventos:number}} | {error: true}>`).
- Modify: `web/src/app/page.tsx` (render `<Feed>` below the hero when access is `allowed`; when `not_allowed` render the message "Seu e-mail ainda não está na lista de convidados. Peça acesso a quem te enviou o link." with `Sair`; when anon render nothing below the hero).

**Interfaces / behavior:**
- Tabs "Estágios e vagas de entrada" / "Hackathons e competições", each with its open count (mono).
- Filter chips in this order: "Só remuneradas" (eventos tab: "Só com prêmio"), modalidade (Remoto / Presencial na Europa / Híbrido — single choice, click again clears), "Área ▾" (AreaMenu), "País ▾" (CountryMenu listing countries that occur in open rows, label in PT, e.g. "França"), search input "Buscar por cargo, empresa ou palavra" (debounced 300ms), sort toggle "Mais recentes" / "Prazo mais próximo". Active chip = ink fill, paper text.
- AreaMenu: checkbox list of the 11 areas + "Todas as áreas" (clears); button shows `summarizeAreas`; opens on click/Enter/Space, closes on Escape/outside click, focus trapped to the list while open, arrow keys move between options.
- Row (grid like the mockup: when/where | title+org+tags | badge | CTA): "when" = `relativePt(first_seen_at)` for jobs, `deadlinePt(deadline)` for events when a deadline exists; city + mode in PT ("remoto", "presencial", "híbrido"); title links to `detailHref(id)`; tags = up to 3 area labels; CTA per Global Constraints. Mobile: stacked, CTA full width.
- "Carregar mais" increments `page` in the URL; hidden when `hasMore` is false.
- Empty: "Nada encontrado com esses filtros." + "Limpar filtros" link. Error: "Não foi possível carregar as oportunidades agora. Tente recarregar a página."

- [ ] **Step 1: Implement** `getFeed` using `buildFeedQuery` and the components.
- [ ] **Step 2: Verify** `npm run lint && npx tsc --noEmit && npm test && npm run build`; then with `npm run dev`, signed in as an allowed test session supplied by the controller (or, if unavailable, by temporarily rendering `<Feed>` for the controller's verification only — never committed), confirm: filters change the URL, back button restores, area filter narrows results, "Só remuneradas" shows only REMUNERADO badges, load more appends.
- [ ] **Step 3: Commit** `feat(web): opportunity feed with tabs, filters and load more`.

### Task 8: Detail page

**Files:**
- Create: `web/src/app/vaga/[id]/page.tsx`, `web/src/app/vaga/[id]/not-found.tsx`.

**Behavior:** Requires access `allowed` (anon → redirect to `/`; not_allowed → same message as the feed). Fetches the row by `parseDetailId(params.id)` (any status). Shows: back link "← Voltar" (to `/` preserving no state is acceptable), title (Young Serif), organization, badge, CTA, facts list in mono (Local, Modalidade, Prazo, Publicado/Visto pela primeira vez, Áreas, Fonte = `attribution` or source), then the description in a `whitespace-pre-line` block with max width ~70ch. Closed rows show a notice "Esta oportunidade já não está aberta." above the CTA. Unknown id → not-found page "Oportunidade não encontrada." with a link back. Page `<title>` = `${title} — RadarK`.

- [ ] **Step 1: Implement.**
- [ ] **Step 2: Verify** `npm run lint && npx tsc --noEmit && npm test && npm run build`; with dev server, open one internship and one hackathon detail; open `/vaga/nao-existe` → not-found.
- [ ] **Step 3: Commit** `feat(web): opportunity detail page`.

### Task 9: README — site setup for the owner

**Files:**
- Modify: `README.md` (Portuguese, same voice as the existing file).

**Content:** a new section "Site (Vercel)" with numbered click-by-click steps: (1) Google Cloud → create project "radark" → OAuth consent screen (External, app name RadarK) → Credentials → OAuth client ID (Web) with authorized redirect URI `https://<project-ref>.supabase.co/auth/v1/callback` → copy Client ID/Secret into Supabase → Authentication → Sign In / Providers → Google; (2) Vercel → sign up with GitHub → Add New Project → import `radarK` → Root Directory `web` → env vars `NEXT_PUBLIC_SUPABASE_URL`, `NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY` (where to find the publishable key) → Deploy; (3) Supabase → Authentication → URL Configuration: Site URL = Vercel URL, Redirect URLs add `https://<vercel-url>/auth/callback` and `http://localhost:3000/auth/callback`; (4) inviting friends: Table Editor → `allowed_emails` → Insert row → email in lowercase; (5) running locally: `cd web`, copy `.env.example` to `.env.local`, `npm install`, `npm run dev`. Also list all migrations in order (now five) in the Supabase section.

- [ ] **Step 1: Write the section.**
- [ ] **Step 2: Verify** every file path and migration name mentioned exists (`ls`), and no key, token or personal email appears (`grep -nE "sb_secret|sbp_|@gmail" README.md` → nothing).
- [ ] **Step 3: Commit** `docs: site setup steps (Google login, Vercel, invites)`.
