# RadarK — Fase 1: Coletor + Banco — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A Python collector that pulls real internships/entry-level jobs and hackathons from 4 free sources, normalizes them into one `Opportunity` shape, filters out senior roles, and saves them to Supabase (or a local JSON file), running every 6h on GitHub Actions.

**Architecture:** One connector per source behind a common `Source` protocol → pure normalization/classification functions → a `Store` (JSON for local dev, Supabase for prod). A runner isolates source failures so one broken source never blocks the others. Connectors are tested against trimmed real responses saved as fixtures (no network in tests).

**Tech Stack:** Python 3.12, httpx, pydantic v2, supabase-py v2, python-dotenv; pytest + respx (HTTP mocking); Supabase Postgres; GitHub Actions.

**Spec:** `docs/superpowers/specs/2026-12-29-radark-design.md` (sections 7.1, 7.2, 8.1, 9)

## Global Constraints

- Project root: `C:\Users\User\OneDrive\Área de Trabalho\radar-oportunidades` (git repo, will be **public** on GitHub — no personal data, no secrets committed; `.env` in `.gitignore`).
- Cost zero: only free endpoints (Arbeitnow, Remotive, Devpost, Greenhouse/Lever public boards) and Supabase Free.
- Collect every 6h: cron `0 */6 * * *`.
- Respectful collection: User-Agent `RadarK/0.1 (+https://github.com/<owner>/radark)`, timeout 20s, max 2 retries with backoff on 429/5xx, ≥1s between paginated requests to the same host.
- Attribution: Remotive requires linking back to its URL and naming it as the source → `url` = Remotive URL, `attribution = "via Remotive"`. Arbeitnow asks for a link back → `url` = Arbeitnow URL, `attribution = "via Arbeitnow"`.
- Every opportunity has a `url` pointing to the original posting (spec: "Ver vaga e candidatar-se").
- Seniority: jobs from job sources are kept **only** if classified `internship` or `entry` (anti-goal: no senior noise). Hackathons are always kept.
- Geography: remote/online worldwide + in-person Europe. Brazil is not a focus (no Brazil-specific sources).
- No Brazilian/US-only remote jobs: Remotive jobs whose `candidate_required_location` names only non-European regions (e.g. "USA", "Canada", "LATAM") are dropped.
- Translation, requirement extraction, matching, UI and notifications are **out of scope** for this phase (phases 2–4).

## Review Focus

1. **Escaped HTML in descriptions** (Arbeitnow and Greenhouse send `&lt;div&gt;…`) → stored description must be plain text with no tags and no entities. Test in Task 1.
2. **A source is down / times out / returns 429** → the other sources are still saved, and the failing source's existing rows are **not** marked closed. Test in Tasks 7 and 8.
3. **Devpost date strings vary** (`"Nov 11, 2026 - Jan 11, 2027"`, `"Dec 01 - 15, 2026"`, `"Jan 05 - Feb 20, 2027"`, empty) → parsed or `None`, never a crash. Test in Task 5.
4. **Words that look like "intern" but aren't** (`"Internal Tools Senior Engineer"`, `"International Sales Lead"`) must not become internships; European-language terms (`Werkstudent`, `Praktikum`, `Praktikant`, `stage`, `stagiaire`, `estágio`, `prácticas`, `becario`, `tirocinio`, `stagiair`) must. Test in Task 2.
5. **The same posting appears in two sources or twice in one run** → one row. Test in Task 7.

---

## File Structure

```
radar-oportunidades/
  .gitignore                      # .env, .venv, __pycache__, collector/out/
  README.md                       # what RadarK is + setup steps (Supabase, secrets)
  .github/workflows/collect.yml   # cron every 6h → python -m radark.run --store supabase
  .github/workflows/tests.yml     # pytest on push/PR
  supabase/migrations/20261229000000_opportunities.sql
  collector/
    pyproject.toml
    .env.example                  # SUPABASE_URL=, SUPABASE_SERVICE_ROLE_KEY=
    config/companies.toml         # curated Greenhouse/Lever boards (tech + biotech)
    src/radark/
      models.py                   # Opportunity, Kind, Mode, Level
      text.py                     # html_to_text, content_hash
      classify.py                 # classify_level, detect_mode, is_europe_or_worldwide
      http.py                     # make_client, get_json
      sources/base.py             # Source protocol, SourceError
      sources/arbeitnow.py
      sources/remotive.py
      sources/devpost.py          # + parse_devpost_dates
      sources/ats.py              # GreenhouseSource, LeverSource, load_companies
      store.py                    # Store protocol, JsonStore, SupabaseStore, dedupe
      run.py                      # CLI runner
    tests/
      fixtures/{arbeitnow,remotive,devpost,greenhouse,lever}.json
      test_text.py test_classify.py test_arbeitnow.py test_remotive.py
      test_devpost.py test_ats.py test_store.py test_run.py
```

Fixtures: capture one real response per source with `curl` (URLs in each task), trim to 3–6 items that include at least one senior job and one intern/entry job, keep field names untouched.

---

### Task 1: Scaffold, models and text utilities

**Files:**
- Create: `.gitignore`, `collector/pyproject.toml`, `collector/.env.example`, `collector/src/radark/__init__.py`, `collector/src/radark/models.py`, `collector/src/radark/text.py`
- Test: `collector/tests/test_text.py`

**Interfaces:**
- Produces:
  - `class Kind(StrEnum)`: `internship, job_entry, hackathon, competition, event, research`
  - `class Mode(StrEnum)`: `remote, onsite, hybrid, unknown`
  - `class Level(StrEnum)`: `internship, entry, senior, unknown`
  - `class Opportunity(BaseModel)`: `id: str` (`f"{source}:{source_id}"`), `source: str`, `source_id: str`, `kind: Kind`, `title: str`, `organization: str | None`, `description: str` (plain text, truncated to 20000 chars), `url: str`, `location: str | None`, `country: str | None` (ISO-3166 alpha-2 when known), `mode: Mode`, `level: Level`, `tags: list[str] = []`, `posted_at: datetime | None`, `deadline: datetime | None`, `starts_at: datetime | None`, `ends_at: datetime | None`, `prize: str | None`, `salary: str | None`, `attribution: str | None`, `content_hash: str`. Constructor helper: `Opportunity.build(**fields)` computes `id` and `content_hash`.
  - `html_to_text(s: str | None) -> str`
  - `content_hash(title: str, organization: str | None, location: str | None) -> str` — sha256 hex of lowercased, whitespace-collapsed `title|organization|location`.

- [ ] **Step 1:** `git init` in the project root; create `.gitignore` (`.env`, `.venv/`, `__pycache__/`, `collector/out/`, `.pytest_cache/`); `pyproject.toml` with `requires-python = ">=3.12"`, deps `httpx>=0.27`, `pydantic>=2.7`, `supabase>=2.5`, `python-dotenv>=1.0`, optional `dev = ["pytest>=8", "respx>=0.21"]`, `[tool.pytest.ini_options] pythonpath = ["src"]`. Create venv: `python -m venv collector/.venv && collector/.venv/Scripts/pip install -e "collector[dev]"`.
- [ ] **Step 2: Write failing tests** in `test_text.py`:

```python
def test_html_to_text_unescapes_double_escaped_html():
    s = "&lt;div class=&quot;x&quot;&gt;&lt;h2&gt;About Wolt&lt;/h2&gt;&lt;p&gt;We&amp;rsquo;re hiring&lt;br&gt;now&lt;/p&gt;&lt;/div&gt;"
    out = html_to_text(s)
    assert "About Wolt" in out and "We’re hiring" in out and "now" in out
    assert "<" not in out and "&" not in out

def test_html_to_text_keeps_paragraph_breaks_and_handles_none():
    assert html_to_text("<p>a</p><p>b</p>") == "a\n\nb"
    assert html_to_text(None) == ""

def test_content_hash_ignores_case_and_spacing():
    assert content_hash("Data  Intern", "ACME", "Berlin") == content_hash("data intern", "acme", " berlin ")
    assert content_hash("Data Intern", "ACME", "Berlin") != content_hash("Data Intern", "ACME", "Paris")

def test_opportunity_build_sets_id_and_hash_and_truncates():
    o = Opportunity.build(source="x", source_id="1", kind=Kind.internship, title="T", organization="O",
                          description="a" * 30000, url="https://e.x", location=None, mode=Mode.remote, level=Level.internship)
    assert o.id == "x:1" and len(o.description) == 20000 and len(o.content_hash) == 64
```

- [ ] **Step 3:** Run `collector/.venv/Scripts/pytest collector/tests/test_text.py -v` → FAIL (import error).
- [ ] **Step 4:** Implement. `html_to_text`: unescape with `html.unescape` until stable (max 3 passes), convert `<br>` → `\n`, `</p>|</div>|</li>|</h\d>` → `\n\n` (li → `\n- ` prefix), strip remaining tags with stdlib `html.parser`, unescape once more, collapse 3+ newlines to 2 and runs of spaces to one, strip.
- [ ] **Step 5:** Run tests → PASS.
- [ ] **Step 6: Commit** `feat(collector): scaffold, Opportunity model and text utils`

---

### Task 2: Classification

**Files:** Create `collector/src/radark/classify.py`; Test `collector/tests/test_classify.py`

**Interfaces:**
- Consumes: `Level`, `Mode` from Task 1.
- Produces:
  - `classify_level(title: str, text: str = "", job_types: list[str] | None = None) -> Level`
  - `detect_mode(remote_flag: bool | None, location: str | None, workplace_type: str | None = None) -> Mode`
  - `is_europe_or_worldwide(location: str | None) -> bool`
  - `EUROPE_COUNTRIES: dict[str, str]` (lowercase English name and common native names → ISO2, EU/EEA + UK + CH + Balkans) and `guess_country(location: str | None) -> str | None`.

Rules (title first, then `job_types`, then first 500 chars of `text` only for internship terms):
- **internship** if any word-bounded match (case-insensitive, accents tolerated): `intern`, `interns`, `internship`, `trainee`, `traineeship`, `working student`, `werkstudent(in)?`, `praktikum`, `praktikant(in)?`, `stage`, `stagiaire`, `stagiair`, `estágio`, `estagiário`, `prácticas`, `becario`, `tirocinio`, `placement`, `summer student`, or `job_types` contains `internship`/`working student`.
- else **senior** if title matches `senior|sr\.?|lead|principal|staff|head of|director|manager|vp|chief|architect` (word-bounded).
- else **entry** if title or job_types match `junior|jr\.?|graduate|entry[- ]level|new grad|associate|apprentice|ausbildung|einsteiger|absolvent`.
- else **unknown**.
- `detect_mode`: `workplace_type` (`remote|hybrid|onsite|on-site`) wins; else `remote_flag True` → remote; location containing `remote|anywhere|worldwide|online` → remote; `hybrid` → hybrid; non-empty location → onsite; else unknown.
- `is_europe_or_worldwide`: True for empty/None, `worldwide|anywhere|global|europe|emea|eu|cet|cest`, or any `EUROPE_COUNTRIES` key; False otherwise (e.g. `"USA"`, `"Canada"`, `"LATAM"`, `"USA, Canada"`).

- [ ] **Step 1: Write failing tests:**

```python
import pytest
@pytest.mark.parametrize("title,expected", [
    ("Software Engineering Intern", Level.internship),
    ("Werkstudent Data Analytics (m/w/d)", Level.internship),
    ("Praktikum Biotechnologie", Level.internship),
    ("Stage - Ingénieur Bioprocédés", Level.internship),
    ("Estágio em Engenharia Biológica", Level.internship),
    ("Becario/a Prácticas Laboratorio", Level.internship),
    ("Internal Tools Senior Engineer", Level.senior),
    ("International Sales Lead", Level.senior),
    ("Senior Software Engineer, Backend Frameworks", Level.senior),
    ("Junior Data Scientist", Level.entry),
    ("Graduate Programme 2027 – Bioprocess", Level.entry),
    ("Account Executive, Netherlands Public Sector", Level.unknown),
])
def test_classify_level(title, expected):
    assert classify_level(title) == expected

def test_job_types_internship_wins():
    assert classify_level("Data Team", job_types=["internship"]) == Level.internship

def test_detect_mode():
    assert detect_mode(None, "Singapore", "hybrid") == Mode.hybrid
    assert detect_mode(True, "Berlin") == Mode.remote
    assert detect_mode(False, "Remote, Netherlands") == Mode.remote
    assert detect_mode(False, "Berlin") == Mode.onsite
    assert detect_mode(None, None) == Mode.unknown

@pytest.mark.parametrize("loc,ok", [("Worldwide", True), ("Europe", True), ("Germany", True), ("", True),
    (None, True), ("USA", False), ("USA, Canada", False), ("LATAM", False), ("UK, Portugal", True)])
def test_is_europe_or_worldwide(loc, ok):
    assert is_europe_or_worldwide(loc) is ok

def test_guess_country():
    assert guess_country("Remote, Netherlands") == "NL"
    assert guess_country("Lisboa, Portugal") == "PT"
    assert guess_country("München") == "DE"
    assert guess_country("Online") is None
```

- [ ] **Step 2:** Run `pytest collector/tests/test_classify.py -v` → FAIL.
- [ ] **Step 3:** Implement per rules above (precompile regexes; normalize accents with `unicodedata` for matching). `guess_country` also maps major European cities (Berlin, München/Munich, Hamburg, Paris, Lyon, Amsterdam, Rotterdam, Lisboa/Lisbon, Porto, Madrid, Barcelona, Milano/Milan, Roma, Dublin, London, Zürich/Zurich, Basel, Wien/Vienna, Copenhagen, Stockholm, Oslo, Helsinki, Brussels, Warsaw, Prague) → ISO2.
- [ ] **Step 4:** Run → PASS.
- [ ] **Step 5: Commit** `feat(collector): seniority, mode and Europe classification`

---

### Task 3: HTTP helper, Source protocol and Arbeitnow

**Files:** Create `collector/src/radark/http.py`, `collector/src/radark/sources/__init__.py`, `collector/src/radark/sources/base.py`, `collector/src/radark/sources/arbeitnow.py`, `collector/tests/fixtures/arbeitnow.json`; Test `collector/tests/test_arbeitnow.py`

**Interfaces:**
- Consumes: Task 1, Task 2.
- Produces:
  - `make_client() -> httpx.Client` (UA, 20s timeout, follow redirects)
  - `get_json(client: httpx.Client, url: str, params: dict | None = None) -> Any` — retries 2× on 429/5xx/timeouts with backoff 2s, 6s (honor `Retry-After` up to 30s); raises `SourceError` after that.
  - `class SourceError(Exception)`
  - `class Source(Protocol): name: str; def fetch(self, client: httpx.Client) -> list[Opportunity]: ...`
  - `class ArbeitnowSource: name = "arbeitnow"; max_pages: int = 5`

Mapping: `source_id = slug`, `title`, `organization = company_name`, `description = html_to_text(description)`, `url`, `location`, `country = guess_country(location)`, `mode = detect_mode(remote, location)`, `level = classify_level(title, description, job_types)`, `kind = internship if level==internship else job_entry`, `tags = tags + job_types`, `posted_at = datetime.fromtimestamp(created_at, UTC)`, `attribution = "via Arbeitnow"`. Keep only `level in {internship, entry}`. Follow `links.next` up to `max_pages`, sleeping 1s between pages.

Fixture: `curl -s "https://www.arbeitnow.com/api/job-board-api" > raw.json`, trim `data` to 4–6 items (include ≥1 senior and craft/keep ≥1 intern or Werkstudent), set `links.next` to `null`.

- [ ] **Step 1: Write failing tests** (use `respx` to mock `https://www.arbeitnow.com/api/job-board-api`):
  - `test_arbeitnow_keeps_only_intern_and_entry` — every returned item has `level in {internship, entry}` and no title contains "Senior".
  - `test_arbeitnow_maps_fields` — for the intern fixture item: `id == "arbeitnow:<slug>"`, `url` starts with `https://www.arbeitnow.com/`, `attribution == "via Arbeitnow"`, `"<" not in description`, `posted_at.tzinfo is not None`.
  - `test_arbeitnow_follows_next_up_to_max_pages` — page 1 has `links.next` → page 2; with `max_pages=2` exactly 2 requests are made.
  - `test_get_json_retries_then_raises` — route returns 429 three times → `SourceError`; route returns 503 then 200 → returns JSON (patch `time.sleep` to no-op).
- [ ] **Step 2:** Run `pytest collector/tests/test_arbeitnow.py -v` → FAIL.
- [ ] **Step 3:** Implement `http.py`, `base.py`, `arbeitnow.py`.
- [ ] **Step 4:** Run → PASS.
- [ ] **Step 5: Commit** `feat(collector): http helper and Arbeitnow source`

---

### Task 4: Remotive

**Files:** Create `collector/src/radark/sources/remotive.py`, `collector/tests/fixtures/remotive.json`; Test `collector/tests/test_remotive.py`

**Interfaces:**
- Consumes: Tasks 1–3.
- Produces: `class RemotiveSource: name = "remotive"` — one request to `https://remotive.com/api/remote-jobs` (no params; the API returns all current jobs).

Mapping: `source_id = str(id)`, `organization = company_name`, `url` (Remotive URL), `location = candidate_required_location`, `country = guess_country(location)`, `mode = remote`, `level = classify_level(title, description, [job_type])` (`job_type` values like `internship`, `full_time`), `tags = [category] + tags`, `salary = salary or None`, `posted_at = publication_date` (naive → UTC), `attribution = "via Remotive"`. Keep only `level in {internship, entry}` **and** `is_europe_or_worldwide(location)`.

Fixture: `curl -s "https://remotive.com/api/remote-jobs?limit=50"`, trim `jobs` to 5 items: one entry/intern "Worldwide", one entry "USA", one senior "Europe", plus any two.

- [ ] **Step 1: Write failing tests:** `test_remotive_drops_us_only` (no item with location "USA"), `test_remotive_drops_senior`, `test_remotive_maps_attribution_and_mode` (`attribution == "via Remotive"`, `mode == Mode.remote`, `url` startswith `https://remotive.com/`).
- [ ] **Step 2:** Run → FAIL. **Step 3:** Implement. **Step 4:** Run → PASS.
- [ ] **Step 5: Commit** `feat(collector): Remotive source`

---

### Task 5: Devpost hackathons

**Files:** Create `collector/src/radark/sources/devpost.py`, `collector/tests/fixtures/devpost.json`; Test `collector/tests/test_devpost.py`

**Interfaces:**
- Consumes: Tasks 1–3.
- Produces:
  - `parse_devpost_dates(s: str | None) -> tuple[datetime | None, datetime | None]` (UTC; end = 23:59:59 of end day)
  - `class DevpostSource: name = "devpost"; max_pages: int = 10` — `GET https://devpost.com/api/hackathons` with params `status[]=upcoming&status[]=open&page=N`; stop when `page * meta.per_page >= meta.total_count` or `max_pages`.

Mapping: `source_id = str(id)`, `kind = hackathon`, `level = unknown`, `organization = organization_name`, `url`, `location = displayed_location.location`, `mode = remote if location == "Online" else onsite`, `country = guess_country(location)`, `tags = [t.name for t in themes]`, `prize = html_to_text(prize_amount)` (e.g. `"$10,000"`), `(starts_at, ends_at) = parse_devpost_dates(submission_period_dates)`, `deadline = ends_at`, `description = f"{title} — {organization_name}. Temas: {', '.join(tags)}."` (Devpost list API has no description; detail scraping is phase 5). Skip items with `invite_only == True`. Keep in-person hackathons only if `is_europe_or_worldwide(location)` or `guess_country(location)` is European; online always kept.

- [ ] **Step 1: Write failing tests:**

```python
@pytest.mark.parametrize("s,start,end", [
    ("Nov 11, 2026 - Jan 11, 2027", (2026,11,11), (2027,1,11)),
    ("Dec 01 - 15, 2026", (2026,12,1), (2026,12,15)),
    ("Jan 05 - Feb 20, 2027", (2027,1,5), (2027,2,20)),
])
def test_parse_devpost_dates(s, start, end):
    a, b = parse_devpost_dates(s)
    assert (a.year, a.month, a.day) == start and (b.year, b.month, b.day) == end

@pytest.mark.parametrize("s", ["", None, "Coming soon", "TBD"])
def test_parse_devpost_dates_unparseable_returns_none(s):
    assert parse_devpost_dates(s) == (None, None)
```
  plus `test_devpost_maps_online_hackathon` (`kind == Kind.hackathon`, `mode == Mode.remote`, `prize == "$10,000"`, `deadline` == `ends_at`), `test_devpost_skips_invite_only`, `test_devpost_drops_in_person_outside_europe` (fixture item with location "San Francisco, CA" absent), `test_devpost_pagination_stops_at_total_count`.
- [ ] **Step 2:** Run → FAIL. **Step 3:** Implement (regexes for the three formats; any `ValueError` → `(None, None)`). **Step 4:** Run → PASS.
- [ ] **Step 5: Commit** `feat(collector): Devpost hackathon source`

---

### Task 6: Greenhouse and Lever company boards (tech + biotech)

**Files:** Create `collector/src/radark/sources/ats.py`, `collector/config/companies.toml`, `collector/scripts/check_companies.py`, fixtures `greenhouse.json`, `lever.json`; Test `collector/tests/test_ats.py`

**Interfaces:**
- Consumes: Tasks 1–3.
- Produces:
  - `@dataclass Company: name: str; ats: Literal["greenhouse","lever"]; token: str; areas: list[str]`
  - `load_companies(path: Path) -> list[Company]` (TOML `[[company]]` tables)
  - `class GreenhouseSource: name = "greenhouse"; __init__(self, companies: list[Company])` — `GET https://boards-api.greenhouse.io/v1/boards/{token}/jobs?content=true`
  - `class LeverSource: name = "lever"; __init__(self, companies: list[Company])` — `GET https://api.lever.co/v0/postings/{token}?mode=json`
  - A company whose board 404s or errors is logged and skipped; the source raises `SourceError` only if **all** its companies fail.

Greenhouse mapping: `source_id = f"{token}:{id}"`, `title`, `organization = company_name or Company.name`, `description = html_to_text(content)`, `url = absolute_url`, `location = location.name`, `posted_at = first_published`, `deadline = application_deadline`, `level = classify_level(title, description)`, `tags = Company.areas + [d.name for d in departments]`.
Lever mapping: `source_id = f"{token}:{id}"`, `title = text`, `description = descriptionPlain + "\n\n" + additionalPlain`, `url = hostedUrl`, `location = categories.location`, `country = country or guess_country(location)`, `mode = detect_mode(None, location, workplaceType)`, `posted_at = createdAt / 1000`, `level = classify_level(text, description, [categories.commitment])`, `tags = Company.areas + [categories.team]`.
Both: keep only `level in {internship, entry}` and (`mode == remote` or location European per `guess_country`/`is_europe_or_worldwide`).

`companies.toml`: curate ~30–60 boards, about half tech and half biotech/pharma/medtech/life-sciences with European presence. Every entry must pass `scripts/check_companies.py` (prints status per board; exit 1 if any returns non-200). Example shape:

```toml
[[company]]
name = "GitLab"
ats = "greenhouse"
token = "gitlab"
areas = ["tecnologia"]
```

- [ ] **Step 1: Write failing tests:** `test_load_companies` (parses 2-entry temp TOML), `test_greenhouse_maps_and_filters` (mock 2 boards: one 200 fixture, one 404 → results only from the 200 board, all `internship|entry`, `"<" not in description`), `test_lever_maps_epoch_ms_and_workplace_type` (`posted_at.year >= 2024`, `mode` from `workplaceType`), `test_ats_raises_when_all_boards_fail`.
- [ ] **Step 2:** Run → FAIL. **Step 3:** Implement and curate `companies.toml`; run `collector/.venv/Scripts/python collector/scripts/check_companies.py` → all 200. **Step 4:** Run tests → PASS.
- [ ] **Step 5: Commit** `feat(collector): Greenhouse/Lever company boards with curated list`

---

### Task 7: Storage (JSON + Supabase) and dedupe

**Files:** Create `supabase/migrations/20261229000000_opportunities.sql`, `collector/src/radark/store.py`; Test `collector/tests/test_store.py`

**Interfaces:**
- Consumes: `Opportunity` (Task 1).
- Produces:
  - `dedupe(items: list[Opportunity]) -> list[Opportunity]` — by `id`, then by `content_hash` (first occurrence wins; source order is the runner's order).
  - `class Store(Protocol)`: `upsert(items: list[Opportunity], seen_at: datetime) -> int`; `close_stale(sources: list[str], older_than: datetime) -> int`; `close_expired(now: datetime) -> int`
  - `class JsonStore(path: Path)` — dict keyed by `id` in one JSON file (for local dev/tests).
  - `class SupabaseStore(url: str, key: str)` — table `opportunities`, upsert `on_conflict="id"` in batches of 500.

Behavior (both stores):
- `upsert`: new rows get `first_seen_at = seen_at`, `status = "open"`; existing rows keep `first_seen_at`, update content, set `last_seen_at = seen_at`, `status = "open"`. Rows whose `content_hash` already belongs to a **different** `id` are skipped (cross-source dedupe).
- `close_stale(sources, older_than)`: set `status = "closed"` only for rows whose `source` is in `sources` and `last_seen_at < older_than`.
- `close_expired(now)`: `status = "closed"` where `deadline < now`.

Migration (table `public.opportunities`): columns mirror `Opportunity` (`tags text[]`, timestamps `timestamptz`), plus `first_seen_at timestamptz not null`, `last_seen_at timestamptz not null`, `status text not null default 'open' check (status in ('open','closed'))`; `primary key (id)`; `unique (content_hash)`; indexes on `(status, kind)`, `(first_seen_at desc)`, `deadline`. Enable RLS; policy `select` for role `authenticated` where `true`; no insert/update policies (collector uses the service-role key, which bypasses RLS).

- [ ] **Step 1: Write failing tests** (against `JsonStore` in `tmp_path`):
  - `test_dedupe_by_id_and_hash` — `[a(id=1,h=X), a(id=1,h=X), b(id=2,h=X), c(id=3,h=Y)]` → ids `[1, 3]`.
  - `test_upsert_preserves_first_seen` — upsert at t1 then t2 → `first_seen_at == t1`, `last_seen_at == t2`.
  - `test_upsert_skips_hash_owned_by_other_id`.
  - `test_close_stale_only_for_given_sources` — rows from `arbeitnow` and `devpost` both old; `close_stale(["arbeitnow"], ...)` closes only arbeitnow (Review Focus 2).
  - `test_close_expired_by_deadline`.
  - `test_reopen_when_seen_again` — closed row upserted again → `status == "open"`.
- [ ] **Step 2:** Run → FAIL. **Step 3:** Implement `dedupe`, `JsonStore`, `SupabaseStore` (Supabase: fetch existing `id, content_hash, first_seen_at` for the batch's ids/hashes with `.in_()`, apply the same rules, then upsert; `close_*` via `.update().in_().lt()`). **Step 4:** Run → PASS.
- [ ] **Step 5: Commit** `feat(collector): JSON and Supabase stores with dedupe and closing`

---

### Task 8: Runner CLI

**Files:** Create `collector/src/radark/run.py`; Test `collector/tests/test_run.py`

**Interfaces:**
- Consumes: all sources (Tasks 3–6), `dedupe` and stores (Task 7).
- Produces: `run(sources: list[Source], store: Store, now: datetime, client: httpx.Client) -> RunReport` and `main(argv: list[str] | None = None) -> int`.
  - `@dataclass RunReport: per_source: dict[str, int]; failed: dict[str, str]; saved: int; closed: int`
  - CLI: `python -m radark.run --store {json,supabase} [--out collector/out/opportunities.json] [--sources arbeitnow,remotive,devpost,greenhouse,lever]`. Supabase creds from env `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY` (loaded via python-dotenv from `collector/.env` when present).

Behavior: fetch each source in order `devpost, greenhouse, lever, arbeitnow, remotive` (direct sources before aggregators so dedupe keeps the original); a source raising **any** exception is recorded in `failed` and skipped; `dedupe` all results; `store.upsert(..., now)`; `close_stale(succeeded_sources, now - 3 days)`; `close_expired(now)`; print a one-line summary per source. Exit code: `0` if at least one source succeeded, `1` if all failed.

- [ ] **Step 1: Write failing tests** with fake sources:
  - `test_run_isolates_failing_source` — sources `[ok(2 items), boom(raises SourceError)]` → `saved == 2`, `"boom" in failed`, `close_stale` called with `["ok"]` only.
  - `test_main_exit_code_1_when_all_fail`.
  - `test_main_json_store_writes_file` (fake sources injected via monkeypatching the source registry).
- [ ] **Step 2:** Run → FAIL. **Step 3:** Implement. **Step 4:** Run full suite `collector/.venv/Scripts/pytest collector/tests -v` → all PASS.
- [ ] **Step 5: Live check:** `cd collector && .venv/Scripts/python -m radark.run --store json` → summary shows >0 items for ≥3 sources; open `collector/out/opportunities.json`, confirm at least one internship and one hackathon with real, clickable `url`s, and no "Senior" titles.
- [ ] **Step 6: Commit** `feat(collector): runner CLI with failure isolation`

---

### Task 9: Supabase project, GitHub Actions and README

**Files:** Create `.github/workflows/collect.yml`, `.github/workflows/tests.yml`, `README.md`

**Interfaces:** Consumes `python -m radark.run --store supabase` (Task 8) and the migration (Task 7).

- `tests.yml`: on push/PR → setup-python 3.12 → `pip install -e "collector[dev]"` → `pytest collector/tests`.
- `collect.yml`: `on: schedule: - cron: "0 */6 * * *"` + `workflow_dispatch`; env from secrets `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY`; `timeout-minutes: 20`; runs `python -m radark.run --store supabase` in `collector/`.
- `README.md` (Portuguese): what RadarK is; how to run locally (venv, `--store json`); one-time setup: create free Supabase project (region EU, e.g. Frankfurt), run the migration in the SQL editor, copy URL + service-role key into GitHub repo Secrets; create public GitHub repo and push; trigger `collect` manually once.

- [ ] **Step 1:** Write the three files. Validate YAML with `python -c "import yaml,sys;[yaml.safe_load(open(f)) for f in sys.argv[1:]]" .github/workflows/*.yml` (install `pyyaml` in the venv if missing) → no error.
- [ ] **Step 2: Manual setup with the user** (needs their accounts — guide them step by step): create Supabase project, apply migration, create GitHub repo, add secrets, push, run `collect` via "Run workflow".
- [ ] **Step 3: Verify:** Actions run is green; in Supabase table editor `select kind, count(*) from opportunities where status='open' group by kind;` returns rows for `internship`/`job_entry` and `hackathon`.
- [ ] **Step 4: Commit** `ci: scheduled collector and tests; docs: setup README`

---

## Fora desta fase (próximos planos)

- Fase 2: site Next.js (globo preto e branco girando, paleta preto/off-white/azul, feed, filtros, link "Ver vaga e candidatar-se"), login Google.
- Fase 3: perfil, upload de CV com consentimento, extração de requisitos + idiomas exigidos (filtro rígido) + tradução PT via Gemini, match explicável, opção pesquisa.
- Fase 4: notificações Telegram.
- Fase 5: mais fontes (Adzuna, EURAXESS, UE Blue Book, Erasmus Intern, MLH, Devfolio, DoraHacks, Kaggle, iGEM, BioHackathon Europe), Crawl4AI, JobSpy opcional.
