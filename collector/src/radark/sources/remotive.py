from datetime import UTC, datetime

import httpx

from radark.classify import classify_level, guess_country, is_europe_or_worldwide
from radark.http import get_json
from radark.models import Kind, Level, Mode, Opportunity
from radark.pay import detect_pay
from radark.text import html_to_text

API_URL = "https://remotive.com/api/remote-jobs"


class RemotiveSource:
    name = "remotive"

    def fetch(self, client: httpx.Client) -> list[Opportunity]:
        payload = get_json(client, API_URL)
        out: list[Opportunity] = []
        for raw in payload.get("jobs", []):
            try:
                opp = self._map(raw)
            except (KeyError, TypeError, ValueError, AttributeError):
                continue
            if opp:
                out.append(opp)
        return out

    def _map(self, raw: dict) -> Opportunity | None:
        location = raw.get("candidate_required_location")
        if not is_europe_or_worldwide(location):
            return None
        description = html_to_text(raw.get("description") or "")
        job_type = raw.get("job_type")
        level = classify_level(raw["title"], description, [job_type] if job_type else [])
        if level not in (Level.internship, Level.entry):
            return None
        salary = raw.get("salary") or None
        pay, pay_detail = detect_pay(description, salary)
        published = raw.get("publication_date")
        posted_at = datetime.fromisoformat(published).replace(tzinfo=UTC) if published else None
        return Opportunity.build(
            source=self.name,
            source_id=str(raw["id"]),
            kind=Kind.internship if level == Level.internship else Kind.job_entry,
            title=raw["title"],
            organization=raw.get("company_name"),
            description=description,
            url=raw["url"],
            location=location,
            country=guess_country(location),
            mode=Mode.remote,
            level=level,
            tags=([raw["category"]] if raw.get("category") else []) + (raw.get("tags") or []),
            salary=salary,
            pay=pay,
            pay_detail=pay_detail,
            posted_at=posted_at,
            attribution="via Remotive",
        )
