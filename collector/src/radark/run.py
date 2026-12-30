import argparse
import logging
import os
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from pathlib import Path

import httpx
from dotenv import load_dotenv

from radark.classify import is_open_application
from radark.http import make_client
from radark.sources.arbeitnow import ArbeitnowSource
from radark.sources.ats import (
    AshbySource,
    GreenhouseSource,
    LeverSource,
    PersonioSource,
    load_companies,
)
from radark.sources.base import Source
from radark.sources.curated import CuratedSource
from radark.store import JsonStore, Store, SupabaseStore, dedupe

log = logging.getLogger("radark")

COLLECTOR_DIR = Path(__file__).resolve().parents[2]
DEFAULT_COMPANIES = COLLECTOR_DIR / "config" / "companies.toml"
DEFAULT_PROGRAMS = COLLECTOR_DIR / "config" / "programs.toml"
DEFAULT_OUT = COLLECTOR_DIR / "out" / "opportunities.json"
# Direct sources first so dedupe keeps the original over aggregator copies.
SOURCE_ORDER = ["curated", "greenhouse", "lever", "ashby", "personio", "arbeitnow"]
STALE_AFTER = timedelta(days=3)
# Switched off for terms/robots reasons (docs/fontes.md): close what they left behind.
RETIRED_SOURCES = ["devpost", "remotive"]


@dataclass
class RunReport:
    per_source: dict[str, int] = field(default_factory=dict)
    failed: dict[str, str] = field(default_factory=dict)
    saved: int = 0
    closed: int = 0


def build_sources(names: list[str], companies_path: Path) -> list[Source]:
    companies = load_companies(companies_path)
    factories = {
        "curated": lambda: CuratedSource(DEFAULT_PROGRAMS),
        "greenhouse": lambda: GreenhouseSource([c for c in companies if c.ats == "greenhouse"]),
        "lever": lambda: LeverSource([c for c in companies if c.ats == "lever"]),
        "ashby": lambda: AshbySource([c for c in companies if c.ats == "ashby"]),
        "personio": lambda: PersonioSource([c for c in companies if c.ats == "personio"]),
        "arbeitnow": lambda: ArbeitnowSource(),
    }
    return [factories[n]() for n in SOURCE_ORDER if n in names]


def run(sources: list[Source], store: Store, now: datetime, client: httpx.Client) -> RunReport:
    report = RunReport()
    items = []
    for source in sources:
        try:
            fetched = [o for o in source.fetch(client) if not is_open_application(o.title)]
        except Exception as e:  # isolate every failure: one bad source must not stop the run
            report.failed[source.name] = f"{type(e).__name__}: {e}"
            log.error("%s: FAILED (%s)", source.name, report.failed[source.name])
            continue
        report.per_source[source.name] = len(fetched)
        items.extend(fetched)
        log.info("%s: %d items", source.name, len(fetched))
    report.saved = store.upsert(dedupe(items), now)
    # Only sources that succeeded may close their stale rows.
    report.closed = store.close_stale(list(report.per_source), now - STALE_AFTER)
    report.closed += store.close_stale(RETIRED_SOURCES, now)
    report.closed += store.close_expired(now)
    log.info(
        "saved=%d closed=%d failed=%s", report.saved, report.closed, sorted(report.failed) or "none"
    )
    return report


def main(argv: list[str] | None = None) -> int:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    parser = argparse.ArgumentParser(prog="radark.run")
    parser.add_argument("--store", choices=["json", "supabase"], required=True)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--sources", default=",".join(SOURCE_ORDER))
    args = parser.parse_args(argv)

    names = [n.strip() for n in args.sources.split(",") if n.strip()]
    unknown = set(names) - set(SOURCE_ORDER)
    if unknown:
        parser.error(f"unknown sources: {sorted(unknown)}")

    if args.store == "supabase":
        load_dotenv(COLLECTOR_DIR / ".env")
        url, key = os.environ.get("SUPABASE_URL"), os.environ.get("SUPABASE_SERVICE_ROLE_KEY")
        if not url or not key:
            parser.error("SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY are required")
        store: Store = SupabaseStore(url, key)
    else:
        store = JsonStore(args.out)

    with make_client() as client:
        report = run(build_sources(names, DEFAULT_COMPANIES), store, datetime.now(UTC), client)
    return 0 if report.per_source else 1


if __name__ == "__main__":
    raise SystemExit(main())
