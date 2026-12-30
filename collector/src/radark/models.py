import logging
from datetime import datetime
from enum import StrEnum
from urllib.parse import urlsplit

from pydantic import BaseModel

from radark.area import classify_areas
from radark.text import content_hash, strip_control

MAX_DESCRIPTION = 20000

log = logging.getLogger(__name__)


def _is_web_url(url: object) -> bool:
    if not isinstance(url, str):
        return False
    parts = urlsplit(url)
    return parts.scheme in ("http", "https") and bool(parts.netloc)


class Kind(StrEnum):
    internship = "internship"
    job_entry = "job_entry"
    hackathon = "hackathon"
    competition = "competition"
    event = "event"
    research = "research"


class Mode(StrEnum):
    remote = "remote"
    onsite = "onsite"
    hybrid = "hybrid"
    unknown = "unknown"


class Level(StrEnum):
    internship = "internship"
    entry = "entry"
    senior = "senior"
    unknown = "unknown"


class Pay(StrEnum):
    paid = "paid"
    unpaid = "unpaid"
    unknown = "unknown"


class Opportunity(BaseModel):
    id: str
    source: str
    source_id: str
    kind: Kind
    title: str
    organization: str | None = None
    description: str = ""
    url: str
    location: str | None = None
    country: str | None = None
    mode: Mode = Mode.unknown
    level: Level = Level.unknown
    tags: list[str] = []
    areas: list[str] = ["outras"]
    posted_at: datetime | None = None
    deadline: datetime | None = None
    starts_at: datetime | None = None
    ends_at: datetime | None = None
    prize: str | None = None
    salary: str | None = None
    pay: Pay = Pay.unknown
    pay_detail: str | None = None
    attribution: str | None = None
    content_hash: str

    @classmethod
    def build(cls, **fields) -> "Opportunity":
        fields["id"] = f"{fields['source']}:{fields['source_id']}"
        url = fields.get("url")
        if not _is_web_url(url):
            log.warning("%s dropped: url is not http(s): %.200r", fields["id"], url)
            raise ValueError(f"url is not http(s): {url!r:.200}")
        for name in ("title", "organization", "location"):
            if name in fields:
                fields[name] = strip_control(fields[name])
        fields["description"] = (strip_control(fields.get("description")) or "")[:MAX_DESCRIPTION]
        fields["content_hash"] = content_hash(
            fields["title"], fields.get("organization"), fields.get("location")
        )
        fields.setdefault(
            "areas",
            classify_areas(fields["title"], fields.get("tags") or [], fields["description"]),
        )
        return cls(**fields)
