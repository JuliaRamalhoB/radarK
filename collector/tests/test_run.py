import json
from datetime import UTC, datetime, timedelta

import httpx
import pytest

from radark import run as run_mod
from radark.http import SourceError
from radark.models import Kind, Level, Mode, Opportunity
from radark.store import JsonStore

NOW = datetime(2026, 12, 29, 12, 0, tzinfo=UTC)


def make_opp(i: int, source: str = "ok") -> Opportunity:
    return Opportunity.build(
        source=source,
        source_id=str(i),
        kind=Kind.internship,
        level=Level.internship,
        title=f"Intern {source} {i}",
        organization=f"Co{source}{i}",
        url=f"https://example.com/{source}/{i}",
        mode=Mode.remote,
    )


class FakeSource:
    def __init__(self, name, items=None, exc=None):
        self.name = name
        self.items = items or []
        self.exc = exc

    def fetch(self, client):
        if self.exc:
            raise self.exc
        return self.items


class FakeStore:
    def __init__(self):
        self.upserted = []
        self.stale_calls = []
        self.expired_calls = []

    def upsert(self, items, seen_at):
        self.upserted = list(items)
        return len(items)

    def close_stale(self, sources, older_than):
        self.stale_calls.append((sources, older_than))
        return 0

    def close_expired(self, now):
        self.expired_calls.append(now)
        return 0


def test_run_isolates_failing_source():
    store = FakeStore()
    ok = FakeSource("ok", [make_opp(1), make_opp(2)])
    boom = FakeSource("boom", exc=SourceError("down"))
    report = run_mod.run([ok, boom], store, NOW, httpx.Client())
    assert report.saved == 2
    assert "boom" in report.failed
    assert report.per_source == {"ok": 2}
    assert store.stale_calls == [
        (["ok"], NOW - timedelta(days=3)),
        (["devpost", "remotive"], NOW),
    ]
    assert store.expired_calls == [NOW]


def test_run_isolates_unexpected_exception():
    store = FakeStore()
    report = run_mod.run(
        [FakeSource("bug", exc=KeyError("x")), FakeSource("ok", [make_opp(1)])],
        store, NOW, httpx.Client(),
    )
    assert "bug" in report.failed and report.saved == 1


def test_main_exit_code_1_when_all_fail(monkeypatch, tmp_path):
    monkeypatch.setattr(
        run_mod, "build_sources", lambda names, path: [FakeSource("a", exc=SourceError("x"))]
    )
    assert run_mod.main(["--store", "json", "--out", str(tmp_path / "o.json")]) == 1


def test_main_json_store_writes_file(monkeypatch, tmp_path):
    monkeypatch.setattr(
        run_mod, "build_sources", lambda names, path: [FakeSource("ok", [make_opp(1)])]
    )
    out = tmp_path / "sub" / "o.json"
    assert run_mod.main(["--store", "json", "--out", str(out)]) == 0
    rows = json.loads(out.read_text(encoding="utf-8"))
    assert list(rows) == ["ok:1"]


def test_build_sources_order_and_filter(tmp_path):
    cfg = tmp_path / "c.toml"
    cfg.write_text("", encoding="utf-8")
    names = [s.name for s in run_mod.build_sources(["arbeitnow", "ashby", "lever", "greenhouse"], cfg)]
    assert names == ["greenhouse", "lever", "ashby", "arbeitnow"]
    assert [s.name for s in run_mod.build_sources(["lever"], cfg)] == ["lever"]


@pytest.mark.parametrize("name", ["devpost", "remotive"])
def test_disabled_sources_are_unavailable(name, tmp_path):
    assert name not in run_mod.SOURCE_ORDER
    with pytest.raises(SystemExit):
        run_mod.main(["--store", "json", "--out", str(tmp_path / "o.json"), "--sources", name])


def test_build_sources_survives_bad_company_entry(tmp_path):
    cfg = tmp_path / "c.toml"
    cfg.write_text(
        '[[company]]\nname = "Bad"\nats = "workday"\ntoken = "bad"\n\n'
        '[[company]]\nname = "Good"\nats = "lever"\ntoken = "good"\n',
        encoding="utf-8",
    )
    sources = run_mod.build_sources(run_mod.SOURCE_ORDER, cfg)
    assert [s.name for s in sources] == run_mod.SOURCE_ORDER
    assert [c.name for c in sources[2].companies] == ["Good"]


@pytest.mark.parametrize("source", run_mod.SOURCE_ORDER)
def test_run_drops_open_applications_from_every_source(source):
    real = make_opp(1, source)
    speculative = make_opp(2, source).model_copy(update={"title": "Initiativbewerbung (m/w/d)"})
    store = FakeStore()
    report = run_mod.run([FakeSource(source, [real, speculative])], store, NOW, None)
    assert store.upserted == [real]
    assert report.per_source == {source: 1}


def test_rows_of_retired_sources_are_closed(tmp_path):
    store = JsonStore(tmp_path / "s.json")
    store.upsert([make_opp(1, "devpost"), make_opp(2, "remotive")], NOW - timedelta(hours=6))
    report = run_mod.run([], store, NOW, httpx.Client())
    assert report.closed == 2
    assert {r["status"] for r in store.rows().values()} == {"closed"}
