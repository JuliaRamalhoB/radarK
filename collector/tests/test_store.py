from datetime import datetime, timedelta, timezone

import hashlib

import pytest
from postgrest import SyncPostgrestClient
from postgrest.types import CountMethod, ReturnMethod

from radark.models import Kind, Opportunity
from radark.store import LOOKUP_BATCH, JsonStore, SupabaseStore, dedupe

T1 = datetime(2026, 12, 1, tzinfo=timezone.utc)
T2 = T1 + timedelta(days=1)


def opp(source_id, title=None, source="arbeitnow", deadline=None, **kw):
    o = Opportunity.build(
        source=source, source_id=source_id, kind=Kind.internship,
        title=title or f"Intern {source_id}", organization="Org", location="Berlin",
        url=f"https://x/{source_id}", deadline=deadline, **kw,
    )
    return o


def with_hash(o, h):
    return o.model_copy(update={"content_hash": h})


def test_dedupe_by_id_and_hash():
    a = with_hash(opp("1"), "X")
    b = with_hash(opp("2"), "X")
    c = with_hash(opp("3"), "Y")
    assert [o.source_id for o in dedupe([a, a, b, c])] == ["1", "3"]


def test_upsert_preserves_first_seen(tmp_path):
    s = JsonStore(tmp_path / "s.json")
    o = opp("1")
    assert s.upsert([o], T1) == 1
    s.upsert([o.model_copy(update={"description": "new"})], T2)
    row = JsonStore(tmp_path / "s.json").rows()[o.id]
    assert row["first_seen_at"] == T1.isoformat()
    assert row["last_seen_at"] == T2.isoformat()
    assert row["description"] == "new"
    assert row["status"] == "open"
    assert row["kind"] == "internship"


def test_upsert_skips_hash_owned_by_other_id(tmp_path):
    s = JsonStore(tmp_path / "s.json")
    a = with_hash(opp("1"), "H")
    b = with_hash(opp("2", source="remotive"), "H")
    assert s.upsert([a], T1) == 1
    assert s.upsert([b], T2) == 0
    assert list(s.rows()) == [a.id]


def test_close_stale_only_for_given_sources(tmp_path):
    s = JsonStore(tmp_path / "s.json")
    a = opp("1")
    d = opp("2", source="devpost")
    s.upsert([a, d], T1)
    assert s.close_stale(["arbeitnow"], T2) == 1
    rows = s.rows()
    assert rows[a.id]["status"] == "closed"
    assert rows[d.id]["status"] == "open"
    assert s.close_stale([], T2) == 0


def test_close_expired_by_deadline(tmp_path):
    s = JsonStore(tmp_path / "s.json")
    a = opp("1", deadline=T1)
    b = opp("2", deadline=T2 + timedelta(days=30))
    c = opp("3")
    s.upsert([a, b, c], T1)
    assert s.close_expired(T2) == 1
    rows = s.rows()
    assert [rows[o.id]["status"] for o in (a, b, c)] == ["closed", "open", "open"]


def test_reopen_when_seen_again(tmp_path):
    s = JsonStore(tmp_path / "s.json")
    o = opp("1")
    s.upsert([o], T1)
    s.close_stale(["arbeitnow"], T2)
    assert s.rows()[o.id]["status"] == "closed"
    s.upsert([o], T2)
    assert s.rows()[o.id]["status"] == "open"


class FakeQuery:
    def __init__(self, client, name):
        self.c, self.name = client, name
        self.op, self.filters, self.payload = None, [], None

    def select(self, cols):
        self.op = "select"
        return self

    def upsert(self, rows, on_conflict=None):
        assert on_conflict == "id"
        self.op, self.payload = "upsert", rows
        return self

    def update(self, values, count=None, returning=ReturnMethod.representation):
        self.op, self.payload = "update", values
        self.count, self.returning = count, returning
        self.c.updates.append((values, count, returning))
        return self

    def in_(self, col, values):
        assert len(values) <= 100
        self.c.in_sizes.append((col, len(values)))
        self.filters.append(lambda r: r.get(col) in values)
        return self

    def eq(self, col, v):
        self.filters.append(lambda r: r.get(col) == v)
        return self

    def lt(self, col, v):
        self.filters.append(lambda r: r.get(col) is not None and r[col] < v)
        return self

    def execute(self):
        t = self.c.tables.setdefault(self.name, {})
        if self.op == "upsert":
            self.c.upsert_sizes.append(len(self.payload))
            for r in self.payload:
                t[r["id"]] = {**t.get(r["id"], {}), **r}
            return type("R", (), {"data": self.payload})()
        hit = [r for r in t.values() if all(f(r) for f in self.filters)]
        count = None
        if self.op == "update":
            for r in hit:
                r.update(self.payload)
            count = len(hit) if self.count == CountMethod.exact else None
            if self.returning == ReturnMethod.minimal:
                hit = []
        return type("R", (), {"data": [dict(r) for r in hit], "count": count})()


class FakeClient:
    def __init__(self):
        self.tables, self.upsert_sizes = {}, []
        self.in_sizes, self.updates = [], []

    def table(self, name):
        return FakeQuery(self, name)


def test_supabase_upsert_rules_and_batches():
    client = FakeClient()
    s = SupabaseStore("u", "k", client=client)
    items = [opp(str(i)) for i in range(1200)]
    assert s.upsert(items, T1) == 1200
    assert client.upsert_sizes == [500, 500, 200]
    rows = client.tables["opportunities"]
    first = items[0]
    s.upsert([first.model_copy(update={"title": first.title})], T2)
    assert rows[first.id]["first_seen_at"] == T1.isoformat()
    assert rows[first.id]["last_seen_at"] == T2.isoformat()
    other = with_hash(opp("zzz", source="remotive"), first.content_hash)
    assert s.upsert([other], T2) == 0
    assert other.id not in rows


def test_supabase_close_stale_and_expired():
    client = FakeClient()
    s = SupabaseStore("u", "k", client=client)
    a, d = opp("1", deadline=T1), opp("2", source="devpost")
    s.upsert([a, d], T1)
    assert s.close_expired(T2) == 1
    assert s.close_stale(["devpost"], T2) == 1
    assert s.close_stale(["arbeitnow"], T2) == 0  # already closed by expiry
    rows = client.tables["opportunities"]
    assert {r["status"] for r in rows.values()} == {"closed"}


def test_json_upsert_same_id_twice_writes_one_row(tmp_path):
    s = JsonStore(tmp_path / "s.json")
    a = opp("1")
    assert s.upsert([a, a], T1) == 1
    assert len(s.rows()) == 1


def test_supabase_upsert_same_id_twice_writes_one_row():
    client = FakeClient()
    s = SupabaseStore("u", "k", client=client)
    a = opp("1")
    assert s.upsert([a, a], T1) == 1
    assert client.upsert_sizes == [1]


def test_close_rejects_naive_datetime(tmp_path):
    naive = datetime(2026, 12, 2)
    for s in (JsonStore(tmp_path / "s.json"), SupabaseStore("u", "k", client=FakeClient())):
        with pytest.raises(ValueError, match="timezone-aware"):
            s.close_stale(["x"], naive)
        with pytest.raises(ValueError, match="timezone-aware"):
            s.close_expired(naive)


def test_upsert_rejects_naive_seen_at(tmp_path):
    naive = datetime(2026, 12, 2)
    for s in (JsonStore(tmp_path / "s.json"), SupabaseStore("u", "k", client=FakeClient())):
        with pytest.raises(ValueError, match="timezone-aware"):
            s.upsert([opp("1")], naive)
        with pytest.raises(ValueError, match="timezone-aware"):
            s.upsert([], naive)


def test_supabase_lookups_use_batches_of_100():
    client = FakeClient()
    s = SupabaseStore("u", "k", client=client)
    assert s.upsert([opp(str(i)) for i in range(250)], T1) == 250
    assert LOOKUP_BATCH == 100
    assert client.in_sizes == [("id", 100), ("id", 100), ("id", 50),
                               ("content_hash", 100), ("content_hash", 100), ("content_hash", 50)]
    assert client.upsert_sizes == [250]


def test_in_filter_for_100_hashes_fits_in_url():
    hashes = [hashlib.sha256(str(i).encode()).hexdigest() for i in range(LOOKUP_BATCH)]
    q = (
        SyncPostgrestClient("https://abc.supabase.co/rest/v1")
        .from_("opportunities")
        .select("id, content_hash, first_seen_at, status")
        .in_("content_hash", hashes)
    )
    encoded = str(q.request.params)
    assert "content_hash=in.%28" in encoded
    assert len(encoded) < 8000


def test_supabase_close_uses_exact_count_and_minimal_return():
    client = FakeClient()
    s = SupabaseStore("u", "k", client=client)
    s.upsert([opp("1", deadline=T1), opp("2"), opp("3", source="devpost")], T1)
    client.updates.clear()
    assert s.close_expired(T2) == 1
    assert s.close_stale(["arbeitnow", "devpost"], T2) == 2
    assert s.close_stale(["arbeitnow"], T2) == 0
    assert [(c, r) for _, c, r in client.updates] == [(CountMethod.exact, ReturnMethod.minimal)] * 3


def _store_cases(tmp_path):
    client = FakeClient()
    return [
        (JsonStore(tmp_path / "s.json"), lambda s: s.rows()),
        (SupabaseStore("u", "k", client=client), lambda s: client.tables["opportunities"]),
    ]


def test_hash_owned_by_closed_row_is_released(tmp_path):
    for store, rows in _store_cases(tmp_path):
        old = with_hash(opp("1"), "H")
        new = with_hash(opp("2"), "H")
        store.upsert([old], T1)
        store.close_stale(["arbeitnow"], T2)
        assert store.upsert([new], T2) == 1
        r = rows(store)
        assert r[new.id]["content_hash"] == "H" and r[new.id]["status"] == "open"
        assert r[old.id]["content_hash"] == f"H:{old.id}"
        assert r[old.id]["status"] == "closed"


def test_hash_owned_by_open_row_is_skipped(tmp_path):
    for store, rows in _store_cases(tmp_path):
        old = with_hash(opp("1"), "H")
        new = with_hash(opp("2"), "H")
        store.upsert([old], T1)
        assert store.upsert([new], T2) == 0
        r = rows(store)
        assert new.id not in r
        assert r[old.id]["content_hash"] == "H"


def test_same_id_with_changed_hash_is_updated(tmp_path):
    for store, rows in _store_cases(tmp_path):
        o = with_hash(opp("1"), "H")
        store.upsert([o], T1)
        assert store.upsert([with_hash(o, "H2")], T2) == 1
        r = rows(store)
        assert r[o.id]["content_hash"] == "H2"
        assert r[o.id]["first_seen_at"] == T1.isoformat()
