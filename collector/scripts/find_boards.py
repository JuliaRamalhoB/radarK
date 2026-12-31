"""Find which public ATS board a company uses, by trying slug guesses on every endpoint in BOARD_URLS.

Candidates are arguments or lines of a file (-f): "Company Name" or "Company Name|slug1,slug2".
Prints one line per board that answers 200 with at least one posting:
name, ats, slug, postings, European (or worldwide-remote) intern/entry openings.
A hit only says the slug exists: check that the board really belongs to that company before adding it.
"""
import argparse
import re
import sys
import time
import unicodedata
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from radark.classify import is_open_application  # noqa: E402
from radark.http import SourceError, make_client  # noqa: E402
from radark.sources.ats import (  # noqa: E402
    BOARD_URLS,
    AshbySource,
    Company,
    GreenhouseSource,
    LeverSource,
    PersonioSource,
)

SOURCES = {s.name: s for s in (GreenhouseSource, LeverSource, AshbySource, PersonioSource)}
PAUSE = 0.5  # between any two requests
HOST_PAUSE = 1.0  # between two requests to the same ATS (Lever asks for a 1 s crawl delay)


def parse_candidate(line: str) -> tuple[str, list[str]]:
    name, _, slugs = line.partition("|")
    name = name.strip()
    if slugs.strip():
        return name, [s.strip() for s in slugs.split(",") if s.strip()]
    ascii_name = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower()
    words = re.findall(r"[a-z0-9]+", ascii_name)
    return name, list(dict.fromkeys(["".join(words), "-".join(words)]))


def probe(client: httpx.Client, ats: str, slug: str) -> tuple[int, int] | None:
    """(postings, European intern/entry openings), or None if there is no readable, non-empty board."""
    source = SOURCES[ats]([])
    try:
        items = source._items(source._payload(client, BOARD_URLS[ats].format(token=slug)))
    except SourceError as e:
        if "HTTP 404" not in str(e) and "404 Not Found" not in str(e):
            print(f"no answer: {e}", file=sys.stderr)  # rate limit or outage, not proof of absence
        return None
    except (KeyError, ValueError, AttributeError, TypeError):
        return None
    if not items:
        return None
    company = Company(slug, ats, slug, [])
    wanted = 0
    for raw in items:
        try:
            opp = source._map(company, raw)
            wanted += opp is not None and not is_open_application(opp.title)
        except (KeyError, TypeError, ValueError, AttributeError, OverflowError, OSError):
            continue
    return len(items), wanted


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("candidates", nargs="*", help='"Name" or "Name|slug1,slug2"')
    parser.add_argument("-f", "--file", type=Path, help="one candidate per line; # starts a comment")
    parser.add_argument("--ats", default=",".join(BOARD_URLS), help="comma-separated subset to try")
    args = parser.parse_args(argv)

    lines = list(args.candidates)
    if args.file:
        lines += args.file.read_text(encoding="utf-8").splitlines()
    kinds = [a.strip() for a in args.ats.split(",") if a.strip()]
    if unknown := set(kinds) - set(BOARD_URLS):
        parser.error(f"unknown ats: {sorted(unknown)}")

    last: dict[str, float] = {}
    previous = 0.0
    with make_client() as client:
        for line in lines:
            if not line.strip() or line.lstrip().startswith("#"):
                continue
            name, slugs = parse_candidate(line)
            found = False
            for slug in slugs:
                for ats in kinds:
                    ready = max(previous + PAUSE, last.get(ats, 0.0) + HOST_PAUSE)
                    time.sleep(max(0.0, ready - time.monotonic()))
                    result = probe(client, ats, slug)
                    previous = last[ats] = time.monotonic()
                    if result:
                        found = True
                        print(f"{name}\t{ats}\t{slug}\t{result[0]}\t{result[1]}", flush=True)
                if found:
                    break
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
