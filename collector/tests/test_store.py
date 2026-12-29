from datetime import datetime, timedelta, timezone

from radark.models import Kind, Opportunity
from radark.store import JsonStore, SupabaseStore, dedupe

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

    def update(self, values):
        self.op, self.payload = "update", values
        return self

    def in_(self, col, values):
        assert len(values) <= 500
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
        if self.op == "update":
            for r in hit:
                r.update(self.payload)
        return type("R", (), {"data": [dict(r) for r in hit]})()


class FakeClient:
    def __init__(self):
        self.tables, self.upsert_sizes = {}, []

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
    import pytest

    naive = datetime(2026, 12, 2)
    for s in (JsonStore(tmp_path / "s.json"), SupabaseStore("u", "k", client=FakeClient())):
        with pytest.raises(ValueError, match="timezone-aware"):
            s.close_stale(["x"], naive)
        with pytest.raises(ValueError, match="timezone-aware"):
            s.close_expired(naive)
