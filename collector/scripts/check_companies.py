"""Check that every board in config/companies.toml answers HTTP 200 and report its posting count. Exit 1 otherwise."""
import sys
import time
import xml.etree.ElementTree as ET
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from radark.http import make_client  # noqa: E402
from radark.sources.ats import BOARD_URLS, load_companies  # noqa: E402


def count_postings(ats: str, resp: httpx.Response) -> int:
    if ats == "personio":
        return len(ET.fromstring(resp.content).findall("position"))
    payload = resp.json()
    if ats == "lever":
        if not isinstance(payload, list):
            raise TypeError("unexpected Lever payload")
        return len(payload)
    if ats == "smartrecruiters":  # paginated: the list only holds the first page
        return payload["totalFound"]
    if ats == "recruitee":
        return len(payload["offers"])
    return len(payload["jobs"])  # greenhouse, ashby


def main() -> int:
    try:
        companies = load_companies(ROOT / "config" / "companies.toml", strict=True)
    except ValueError as e:  # also covers a file that is not valid TOML
        print(f"invalid companies.toml: {e}")
        return 1
    bad = 0
    with make_client() as client:
        for c in companies:
            postings = "-"
            try:
                resp = client.get(BOARD_URLS[c.ats].format(token=c.token), timeout=60.0)
                status = resp.status_code
                if status == 200:
                    postings = count_postings(c.ats, resp)
            except Exception as e:  # network and unreadable payloads count as failures
                status = f"ERR {e}"
            print(f"{status}\t{postings}\t{c.ats}\t{c.token}\t{c.name}")
            if status != 200:
                bad += 1
            time.sleep(1)
    print(f"{len(companies) - bad}/{len(companies)} OK")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
