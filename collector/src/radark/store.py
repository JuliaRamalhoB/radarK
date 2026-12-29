import json
from datetime import datetime
from pathlib import Path
from typing import Protocol

from radark.models import Opportunity

BATCH = 500
TABLE = "opportunities"


def dedupe(items: list[Opportunity]) -> list[Opportunity]:
    """Keep the first occurrence per id and per content_hash."""
    seen_ids: set[str] = set()
    seen_hashes: set[str] = set()
    out = []
    for o in items:
        if o.id in seen_ids or o.content_hash in seen_hashes:
            continue
        seen_ids.add(o.id)
        seen_hashes.add(o.content_hash)
        out.append(o)
    return out


def to_row(o: Opportunity) -> dict:
    """JSON-safe dict: datetimes as ISO-8601 strings, enums as values."""
    return o.model_dump(mode="json")


def plan_upsert(
    existing_rows_by_id: dict[str, dict],
    hash_owner_by_hash: dict[str, str],
    items: list[Opportunity],
    seen_at: datetime,
) -> list[dict]:
    """Rows to write. Shared by every store so the rules live in one place.

    hash_owner_by_hash is updated in place with the hashes claimed by planned rows.
    """
    seen = seen_at.isoformat()
    out = []
    for o in dedupe(items):
        owner = hash_owner_by_hash.get(o.content_hash)
        if owner is not None and owner != o.id:
            continue  # same posting already stored under another id
        row = to_row(o)
        existing = existing_rows_by_id.get(o.id)
        row["first_seen_at"] = existing["first_seen_at"] if existing else seen
        row["last_seen_at"] = seen
        row["status"] = "open"
        hash_owner_by_hash[o.content_hash] = o.id
        out.append(row)
    return out


def is_stale(row: dict, sources: list[str], older_than: datetime) -> bool:
    return (
        row["status"] == "open"
        and row["source"] in sources
        and datetime.fromisoformat(row["last_seen_at"]) < older_than
    )


def is_expired(row: dict, now: datetime) -> bool:
    return (
        row["status"] == "open"
        and row.get("deadline") is not None
        and datetime.fromisoformat(row["deadline"]) < now
    )


def _require_aware(value: datetime, name: str) -> None:
    if value.tzinfo is None:
        raise ValueError(f"{name} must be timezone-aware (got a naive datetime)")


class Store(Protocol):
    def upsert(self, items: list[Opportunity], seen_at: datetime) -> int: ...
    def close_stale(self, sources: list[str], older_than: datetime) -> int: ...
    def close_expired(self, now: datetime) -> int: ...


class JsonStore:
    def __init__(self, path: Path):
        self.path = Path(path)

    def rows(self) -> dict[str, dict]:
        if not self.path.exists():
            return {}
        return json.loads(self.path.read_text(encoding="utf-8"))

    def _save(self, rows: dict[str, dict]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(
            json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8"
        )

    def upsert(self, items: list[Opportunity], seen_at: datetime) -> int:
        rows = self.rows()
        owners = {r["content_hash"]: i for i, r in rows.items()}
        planned = plan_upsert(rows, owners, items, seen_at)
        for r in planned:
            rows[r["id"]] = r
        self._save(rows)
        return len(planned)

    def _close(self, predicate) -> int:
        rows = self.rows()
        n = 0
        for r in rows.values():
            if predicate(r):
                r["status"] = "closed"
                n += 1
        if n:
            self._save(rows)
        return n

    def close_stale(self, sources: list[str], older_than: datetime) -> int:
        _require_aware(older_than, "older_than")
        return self._close(lambda r: is_stale(r, sources, older_than))

    def close_expired(self, now: datetime) -> int:
        _require_aware(now, "now")
        return self._close(lambda r: is_expired(r, now))


def _chunks(seq: list, size: int = BATCH):
    for i in range(0, len(seq), size):
        yield seq[i : i + size]


class SupabaseStore:
    def __init__(self, url: str, key: str, client=None):
        if client is None:
            from supabase import create_client

            client = create_client(url, key)
        self.client = client

    def _select_in(self, column: str, values: list[str]) -> list[dict]:
        found = []
        for chunk in _chunks(values):
            res = (
                self.client.table(TABLE)
                .select("id, content_hash, first_seen_at")
                .in_(column, chunk)
                .execute()
            )
            found.extend(res.data)
        return found

    def upsert(self, items: list[Opportunity], seen_at: datetime) -> int:
        if not items:
            return 0
        existing = {r["id"]: r for r in self._select_in("id", [o.id for o in items])}
        by_hash = self._select_in("content_hash", [o.content_hash for o in items])
        owners = {r["content_hash"]: r["id"] for r in by_hash}
        planned = plan_upsert(existing, owners, items, seen_at)
        for chunk in _chunks(planned):
            self.client.table(TABLE).upsert(chunk, on_conflict="id").execute()
        return len(planned)

    def close_stale(self, sources: list[str], older_than: datetime) -> int:
        _require_aware(older_than, "older_than")
        if not sources:
            return 0
        res = (
            self.client.table(TABLE)
            .update({"status": "closed"})
            .in_("source", sources)
            .eq("status", "open")
            .lt("last_seen_at", older_than.isoformat())
            .execute()
        )
        return len(res.data)

    def close_expired(self, now: datetime) -> int:
        _require_aware(now, "now")
        res = (
            self.client.table(TABLE)
            .update({"status": "closed"})
            .eq("status", "open")
            .lt("deadline", now.isoformat())
            .execute()
        )
        return len(res.data)
