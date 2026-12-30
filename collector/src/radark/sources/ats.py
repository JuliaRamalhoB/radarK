import logging
import re
import time
import tomllib
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal, get_args

import httpx

from radark.area import AREAS
from radark.classify import classify_level, detect_mode, guess_country, is_europe_or_worldwide
from radark.http import SourceError, get_json
from radark.models import Kind, Level, Opportunity
from radark.pay import detect_pay
from radark.text import html_to_text

log = logging.getLogger(__name__)

GREENHOUSE_URL = "https://boards-api.greenhouse.io/v1/boards/{token}/jobs?content=true"
BOARD_TIMEOUT = 60.0  # large Lever boards exceed the default 20s
LEVER_URL = "https://api.lever.co/v0/postings/{token}?mode=json"
ASHBY_URL = "https://api.ashbyhq.com/posting-api/job-board/{token}"
BOARD_URLS: dict[str, str] = {
    "greenhouse": GREENHOUSE_URL,
    "lever": LEVER_URL,
    "ashby": ASHBY_URL,
    "personio": "https://{token}.jobs.personio.de/xml",
    "recruitee": "https://{token}.recruitee.com/api/offers/",
}

Ats = Literal["greenhouse", "lever", "ashby", "personio", "recruitee"]


@dataclass
class Company:
    name: str
    ats: Ats
    token: str
    areas: list[str]


def load_companies(path: Path, strict: bool = False) -> list[Company]:
    """Read the board list. An invalid entry is skipped with a warning, or raises ValueError if strict."""
    data = tomllib.loads(Path(path).read_text(encoding="utf-8"))
    companies = []
    for entry in data.get("company", []):
        try:
            companies.append(_company(entry))
        except (KeyError, TypeError, ValueError) as e:
            name = entry.get("name") if isinstance(entry, dict) else None
            message = f"company {name or entry!r}: {f'missing key {e}' if isinstance(e, KeyError) else e}"
            if strict:
                raise ValueError(message) from e
            log.warning("skipped %s", message)
    return companies


def _company(entry: dict) -> Company:
    company = Company(entry["name"], entry["ats"], entry["token"], list(entry.get("areas", [])))
    if company.ats not in get_args(Ats):
        raise ValueError(f"unknown ats {company.ats!r} (expected one of {', '.join(get_args(Ats))})")
    unknown = [a for a in company.areas if a not in AREAS]
    if unknown:
        raise ValueError(f"unknown area(s) {', '.join(map(str, unknown))} (expected: {', '.join(AREAS)})")
    return company


def _parse_iso(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        dt = datetime.fromisoformat(value)
    except ValueError:
        return None
    return dt if dt.tzinfo else dt.replace(tzinfo=UTC)


def _wanted(level: Level, location: str | None) -> bool:
    if level not in (Level.internship, Level.entry):
        return False
    return is_europe_or_worldwide(location)


class _BoardSource:
    name: str
    url_template: str

    def __init__(self, companies: list[Company]):
        self.companies = companies

    def _items(self, payload) -> list[dict]:
        raise NotImplementedError

    def _map(self, company: Company, raw: dict) -> Opportunity | None:
        raise NotImplementedError

    def fetch(self, client: httpx.Client) -> list[Opportunity]:
        out: list[Opportunity] = []
        failed = 0
        for i, company in enumerate(self.companies):
            if i:
                time.sleep(1)
            try:
                payload = get_json(client, self.url_template.format(token=company.token), timeout=BOARD_TIMEOUT)
                raws = self._items(payload)
            except (SourceError, KeyError, ValueError, AttributeError, TypeError) as e:
                failed += 1
                log.warning("%s board %s skipped: %s", self.name, company.token, e)
                continue
            for raw in raws:
                try:
                    opp = self._map(company, raw)
                except (KeyError, TypeError, ValueError, AttributeError, OverflowError, OSError) as e:
                    log.debug("%s: skipped malformed posting from %s: %r", self.name, company.token, e)
                    continue
                if opp:
                    out.append(opp)
        if self.companies and failed == len(self.companies):
            raise SourceError(f"{self.name}: all {failed} boards failed")
        return out


def _kind(level: Level) -> Kind:
    return Kind.internship if level == Level.internship else Kind.job_entry


class GreenhouseSource(_BoardSource):
    name = "greenhouse"
    url_template = GREENHOUSE_URL

    def _items(self, payload) -> list[dict]:
        return payload["jobs"]

    def _map(self, company: Company, raw: dict) -> Opportunity | None:
        title = raw["title"]
        description = html_to_text(raw.get("content") or "")
        level = classify_level(title, description)
        location = (raw.get("location") or {}).get("name")
        mode = detect_mode(None, location)
        if not _wanted(level, location):
            return None
        pay, pay_detail = detect_pay(description)
        return Opportunity.build(
            source=self.name,
            source_id=f"{company.token}:{raw['id']}",
            kind=_kind(level),
            title=title,
            organization=raw.get("company_name") or company.name,
            description=description,
            url=raw["absolute_url"],
            location=location,
            country=guess_country(location),
            mode=mode,
            level=level,
            tags=company.areas + [d["name"] for d in raw.get("departments") or [] if d.get("name")],
            posted_at=_parse_iso(raw.get("first_published")),
            deadline=_parse_iso(raw.get("application_deadline")),
            pay=pay,
            pay_detail=pay_detail,
        )


class LeverSource(_BoardSource):
    name = "lever"
    url_template = LEVER_URL

    def _items(self, payload) -> list[dict]:
        if not isinstance(payload, list):
            raise TypeError("unexpected Lever payload")
        return payload

    def _map(self, company: Company, raw: dict) -> Opportunity | None:
        title = raw["text"]
        cats = raw.get("categories") or {}
        description = "\n\n".join(
            p for p in (raw.get("descriptionPlain"), raw.get("additionalPlain")) if p
        )
        commitment = cats.get("commitment")
        level = classify_level(title, description, [commitment] if commitment else None)
        location = cats.get("location")
        mode = detect_mode(None, location, raw.get("workplaceType"))
        if not _wanted(level, location):
            return None
        pay, pay_detail = detect_pay(description)
        created = raw.get("createdAt")
        team = cats.get("team")
        return Opportunity.build(
            source=self.name,
            source_id=f"{company.token}:{raw['id']}",
            kind=_kind(level),
            title=title,
            organization=company.name,
            description=description,
            url=raw["hostedUrl"],
            location=location,
            country=raw.get("country") or guess_country(location),
            mode=mode,
            level=level,
            tags=company.areas + ([team] if team else []),
            posted_at=datetime.fromtimestamp(created / 1000, UTC) if created else None,
            pay=pay,
            pay_detail=pay_detail,
        )


def _ashby_location(entry: dict) -> str | None:
    """Location text of a primary or secondary entry, with its country appended."""
    location = entry.get("location")
    address = entry.get("address") or {}
    country = (address.get("postalAddress") or address).get("addressCountry")
    # the location is often just a city, so the Europe filter also needs the country
    if country and not re.search(rf"\b{re.escape(country)}\b", location or "", re.IGNORECASE):
        return f"{location}, {country}" if location else country
    return location


class AshbySource(_BoardSource):
    name = "ashby"
    url_template = ASHBY_URL

    def _items(self, payload) -> list[dict]:
        jobs = payload["jobs"]
        if not isinstance(jobs, list):
            raise TypeError("unexpected Ashby payload")
        return jobs

    def _map(self, company: Company, raw: dict) -> Opportunity | None:
        if raw.get("isListed") is False:
            return None
        title = raw["title"]
        description = raw.get("descriptionPlain") or html_to_text(raw.get("descriptionHtml"))
        job_types = ["internship"] if raw.get("employmentType") == "Intern" else None
        level = classify_level(title, description, job_types)
        location = _ashby_location(raw)
        if not is_europe_or_worldwide(location):
            others = (_ashby_location(s) for s in raw.get("secondaryLocations") or [])
            location = next((o for o in others if o and is_europe_or_worldwide(o)), location)
        mode = detect_mode(raw.get("isRemote"), location, raw.get("workplaceType"))
        if not _wanted(level, location):
            return None
        pay, pay_detail = detect_pay(description)
        department = raw.get("department")
        return Opportunity.build(
            source=self.name,
            source_id=f"{company.token}:{raw['id']}",
            kind=_kind(level),
            title=title,
            organization=company.name,
            description=description,
            url=raw["jobUrl"],
            location=location,
            country=guess_country(location),
            mode=mode,
            level=level,
            tags=company.areas + ([department] if department else []),
            posted_at=_parse_iso(raw.get("publishedAt")),
            pay=pay,
            pay_detail=pay_detail,
        )
