import time
from datetime import UTC, datetime

import httpx

from radark.classify import classify_level, detect_mode, guess_country
from radark.http import get_json
from radark.models import Kind, Level, Opportunity
from radark.pay import detect_pay
from radark.text import html_to_text

API_URL = "https://www.arbeitnow.com/api/job-board-api"


class ArbeitnowSource:
    name = "arbeitnow"

    def __init__(self, max_pages: int = 5):
        self.max_pages = max_pages

    def fetch(self, client: httpx.Client) -> list[Opportunity]:
        out: list[Opportunity] = []
        url: str | None = API_URL
        for page in range(self.max_pages):
            if not url:
                break
            if page:
                time.sleep(1)
            payload = get_json(client, url)
            for raw in payload.get("data", []):
                try:
                    opp = self._map(raw)
                except (KeyError, TypeError, ValueError):
                    continue
                if opp:
                    out.append(opp)
            url = (payload.get("links") or {}).get("next")
        return out

    def _map(self, raw: dict) -> Opportunity | None:
        description = html_to_text(raw.get("description") or "")
        job_types = raw.get("job_types") or []
        location = raw.get("location")
        level = classify_level(raw["title"], description, job_types)
        if level not in (Level.internship, Level.entry):
            return None
        pay, pay_detail = detect_pay(description)
        created = raw.get("created_at")
        return Opportunity.build(
            source=self.name,
            source_id=raw["slug"],
            kind=Kind.internship if level == Level.internship else Kind.job_entry,
            title=raw["title"],
            organization=raw.get("company_name"),
            description=description,
            url=raw["url"],
            location=location,
            country=guess_country(location),
            mode=detect_mode(raw.get("remote"), location),
            level=level,
            tags=(raw.get("tags") or []) + job_types,
            posted_at=datetime.fromtimestamp(created, UTC) if created else None,
            pay=pay,
            pay_detail=pay_detail,
            attribution="via Arbeitnow",
        )
