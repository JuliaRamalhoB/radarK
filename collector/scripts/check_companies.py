"""Check that every board in config/companies.toml answers HTTP 200. Exit 1 otherwise."""
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from radark.http import make_client  # noqa: E402
from radark.sources.ats import GREENHOUSE_URL, LEVER_URL, load_companies  # noqa: E402


def main() -> int:
    companies = load_companies(ROOT / "config" / "companies.toml")
    bad = 0
    with make_client() as client:
        for c in companies:
            url = (GREENHOUSE_URL if c.ats == "greenhouse" else LEVER_URL).format(token=c.token)
            try:
                status = client.get(url, timeout=60.0).status_code
            except Exception as e:  # network errors count as failures
                status = f"ERR {e}"
            print(f"{status}\t{c.ats}\t{c.token}\t{c.name}")
            if status != 200:
                bad += 1
            time.sleep(0.5)
    print(f"{len(companies) - bad}/{len(companies)} OK")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
