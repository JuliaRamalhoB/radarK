import logging
import re
import time
from datetime import UTC, datetime

import httpx

from radark.classify import guess_country, is_europe_or_worldwide
from radark.http import get_json
from radark.models import Kind, Level, Mode, Opportunity
from radark.text import html_to_text

API_URL = "https://devpost.com/api/hackathons"
logger = logging.getLogger(__name__)

_MON = r"([A-Za-z]{3,9})\.?"
_FULL = re.compile(rf"^{_MON}\s+(\d{{1,2}}),\s*(\d{{4}})\s*[-–]\s*{_MON}\s+(\d{{1,2}}),\s*(\d{{4}})$")
_SAME_MONTH = re.compile(rf"^{_MON}\s+(\d{{1,2}})\s*[-–]\s*(\d{{1,2}}),\s*(\d{{4}})$")
_CROSS_MONTH = re.compile(rf"^{_MON}\s+(\d{{1,2}})\s*[-–]\s*{_MON}\s+(\d{{1,2}}),\s*(\d{{4}})$")


def _day(month: str, day: str, year: str, end: bool) -> datetime:
    d = datetime.strptime(f"{month[:3].title()} {day} {year}", "%b %d %Y")
    if end:
        d = d.replace(hour=23, minute=59, second=59)
    return d.replace(tzinfo=UTC)


def parse_devpost_dates(s: str | None) -> tuple[datetime | None, datetime | None]:
    text = (s or "").strip()
    try:
        if m := _FULL.match(text):
            m1, d1, y1, m2, d2, y2 = m.groups()
        elif m := _SAME_MONTH.match(text):
            m1, d1, d2, y1 = m.groups()
            m2, y2 = m1, y1
        elif m := _CROSS_MONTH.match(text):
            m1, d1, m2, d2, y2 = m.groups()
            y1 = y2
            if _day(m1, d1, y2, False) > _day(m2, d2, y2, False):  # e.g. "Dec 20 - Jan 10, 2027"
                y1 = str(int(y2) - 1)
        else:
            return None, None
        return _day(m1, d1, y1, False), _day(m2, d2, y2, True)
    except ValueError:
        return None, None


_ONLINE_FILLER = re.compile(r"\b(?:online|virtual|global|worldwide|remote|hybrid|tbc|tba)\b")


def _online_mode(location: str) -> Mode | None:
    """remote if only online words, hybrid if online plus a physical place, None if no online."""
    low = location.lower()
    if not re.search(r"\bonline\b", low):
        return None
    return Mode.hybrid if re.search(r"[a-z]", _ONLINE_FILLER.sub(" ", low)) else Mode.remote


class DevpostSource:
    name = "devpost"
    max_pages: int = 25

    def fetch(self, client: httpx.Client) -> list[Opportunity]:
        out: list[Opportunity] = []
        for page in range(1, self.max_pages + 1):
            if page > 1:
                time.sleep(1)
            params = [("status[]", "upcoming"), ("status[]", "open"), ("page", str(page))]
            payload = get_json(client, API_URL, params=params)
            for raw in payload.get("hackathons", []):
                try:
                    opp = self._map(raw)
                except (KeyError, TypeError, ValueError):
                    continue
                if opp:
                    out.append(opp)
            meta = payload.get("meta") or {}
            per_page = meta.get("per_page") or 0
            total = meta.get("total_count") or 0
            if not per_page or page * per_page >= total:
                break
            if page == self.max_pages:
                logger.warning(
                    "devpost: stopped at max_pages=%d (%d of %d hackathons covered)",
                    self.max_pages, page * per_page, total,
                )
        return out

    def _map(self, raw: dict) -> Opportunity | None:
        if raw.get("invite_only"):
            return None
        location = (raw["displayed_location"]["location"] or "").strip()
        online_mode = _online_mode(location)
        if online_mode is None and not (is_europe_or_worldwide(location) or guess_country(location)):
            return None
        title = raw["title"]
        org = raw.get("organization_name")
        tags = [t["name"] for t in raw.get("themes") or []]
        starts_at, ends_at = parse_devpost_dates(raw.get("submission_period_dates"))
        prize = html_to_text(raw["prize_amount"]) if raw.get("prize_amount") else None
        if prize and not re.search(r"[1-9]", prize):
            prize = None
        description = f"{title} — {org}." if org else f"{title}."
        if tags:
            description += f" Temas: {', '.join(tags)}."
        return Opportunity.build(
            source=self.name,
            source_id=str(raw["id"]),
            kind=Kind.hackathon,
            title=title,
            organization=org,
            description=description,
            url=raw["url"],
            location=location or None,
            country=guess_country(location),
            mode=online_mode or (Mode.onsite if location else Mode.unknown),
            level=Level.unknown,
            tags=tags,
            starts_at=starts_at,
            ends_at=ends_at,
            deadline=ends_at,
            prize=prize or None,
        )
