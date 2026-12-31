"""Hand-checked programmes, hackathons and competitions from config/programs.toml.

Only facts stated on the official page go in the file; `active = false` keeps a closed
programme on record without showing it.
"""

import tomllib
from datetime import UTC, date, datetime, time
from pathlib import Path

import httpx

from radark.area import AREAS
from radark.classify import guess_country
from radark.models import Kind, Level, Mode, Opportunity, Pay

REQUIRED = ("id", "title", "organization", "url", "kind", "areas", "checked")
OPTIONAL = ("location", "mode", "pay", "pay_detail", "deadline", "starts_at", "active", "description")


def _date(value: object, name: str) -> date:
    if type(value) is date:  # unquoted TOML date
        return value
    if isinstance(value, str):
        return date.fromisoformat(value)
    raise ValueError(f"{name} is not an ISO date: {value!r}")


def _deadline(value: object) -> date | datetime:
    """A date, or a date with the official closing hour and its UTC offset."""
    if isinstance(value, str) and "T" in value:
        value = datetime.fromisoformat(value)
    if isinstance(value, datetime):
        if value.utcoffset() is None:
            raise ValueError(f"deadline has an hour but no UTC offset: {value}")
        return value
    return _date(value, "deadline")


def _validate(raw: dict) -> dict:
    missing = [k for k in REQUIRED if not raw.get(k)]
    if missing:
        raise ValueError(f"missing {missing}")
    unknown = sorted(set(raw) - set(REQUIRED) - set(OPTIONAL))
    if unknown:
        raise ValueError(f"unknown fields {unknown}")
    entry = {"mode": "unknown", "pay": "unknown", "active": True, "description": "", **raw}
    entry["kind"] = Kind(entry["kind"])
    entry["mode"] = Mode(entry["mode"])
    entry["pay"] = Pay(entry["pay"])
    bad_areas = [a for a in entry["areas"] if a not in AREAS]
    if bad_areas:
        raise ValueError(f"unknown areas {bad_areas}")
    if not str(entry["url"]).startswith(("http://", "https://")):
        raise ValueError(f"url is not http(s): {entry['url']!r}")
    if not isinstance(entry["active"], bool):
        raise ValueError("active must be true or false")
    for name in ("checked", "starts_at"):
        entry[name] = _date(entry[name], name) if name in entry else None
    entry["deadline"] = _deadline(entry["deadline"]) if "deadline" in entry else None
    return entry


def load_programs(path: Path) -> list[dict]:
    with open(path, "rb") as f:
        data = tomllib.load(f)
    out: list[dict] = []
    seen: set[str] = set()
    for number, raw in enumerate(data.get("program", []), start=1):
        name = raw.get("id") or f"#{number}"
        try:
            entry = _validate(raw)
            if entry["id"] in seen:
                raise ValueError("duplicate id")
        except (ValueError, TypeError) as e:
            raise ValueError(f"program {name!r}: {e}") from e
        seen.add(entry["id"])
        out.append(entry)
    return out


def _closes_at(deadline: date | datetime | None) -> datetime | None:
    if isinstance(deadline, datetime):
        return deadline.astimezone(UTC)
    # no official hour: a programme stays open on its deadline date
    return _at(deadline, time(23, 59, 59))


def _at(day: date | None, moment: time) -> datetime | None:
    return datetime.combine(day, moment, UTC) if day else None


class CuratedSource:
    name = "curated"

    def __init__(self, path: Path, today: date | None = None):
        self.path = path
        self.today = today

    def fetch(self, client: httpx.Client) -> list[Opportunity]:
        today = self.today or datetime.now(UTC).date()
        return [
            self._map(e)
            for e in load_programs(self.path)
            # with no deadline, only the start date tells that it is too late; stale-close removes it
            if e["active"] and not (e["deadline"] is None and e["starts_at"] and e["starts_at"] < today)
        ]

    def _map(self, entry: dict) -> Opportunity:
        internship = entry["kind"] in (Kind.internship, Kind.research)
        return Opportunity.build(
            source=self.name,
            source_id=entry["id"],
            kind=entry["kind"],
            title=entry["title"],
            organization=entry["organization"],
            description=entry["description"],
            url=entry["url"],
            location=entry.get("location"),
            country=guess_country(entry.get("location")),
            mode=entry["mode"],
            level=Level.internship if internship else Level.unknown,
            areas=entry["areas"],
            deadline=_closes_at(entry["deadline"]),
            starts_at=_at(entry["starts_at"], time()),
            pay=entry["pay"],
            pay_detail=entry.get("pay_detail"),
            attribution="curadoria RadarK",
        )
