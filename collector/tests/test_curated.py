from datetime import UTC, date, datetime

import pytest

from radark import run as run_mod
from radark.classify import is_open_application
from radark.models import Kind, Level, Mode, Pay
from radark.sources.curated import CuratedSource, load_programs
from radark.store import JsonStore

ENTRY = {
    "id": "embl",
    "title": "Estágios no EMBL",
    "organization": "EMBL",
    "url": "https://www.embl.org/careers/internships/",
    "kind": "internship",
    "areas": ["ciencias_vida", "saude"],
    "checked": "2026-12-31",
}


def toml(*entries: dict) -> str:
    def value(v):
        if isinstance(v, bool):
            return "true" if v else "false"
        if isinstance(v, list):
            return "[" + ", ".join(value(x) for x in v) + "]"
        return '"' + v + '"'

    return "\n".join(
        "[[program]]\n" + "".join(f"{k} = {value(v)}\n" for k, v in e.items()) for e in entries
    )


def write(tmp_path, *entries):
    path = tmp_path / "programs.toml"
    path.write_text(toml(*entries), encoding="utf-8")
    return path


@pytest.mark.parametrize(
    "change",
    [
        {"kind": "scholarship"},
        {"areas": ["biologia"]},
        {"areas": []},
        {"mode": "virtual"},
        {"pay": "sometimes"},
        {"url": "ftp://example.org/x"},
        {"url": "example.org"},
        {"deadline": "31/01/2027"},
        {"deadline": "2027-03-12T10:00:00"},
        {"starts_at": "2027-03-12T10:00:00+01:00"},
        {"starts_at": "soon"},
        {"checked": "yesterday"},
        {"active": "no"},
        {"title": ""},
        {"deadine": "2027-01-31"},
    ],
)
def test_schema_error_names_the_entry(tmp_path, change):
    with pytest.raises(ValueError, match="embl"):
        load_programs(write(tmp_path, {**ENTRY, **change}))


@pytest.mark.parametrize("field", ["title", "organization", "url", "kind", "areas", "checked"])
def test_missing_required_field_names_the_entry(tmp_path, field):
    entry = {k: v for k, v in ENTRY.items() if k != field}
    with pytest.raises(ValueError, match="embl"):
        load_programs(write(tmp_path, entry))


def test_duplicate_id_is_rejected(tmp_path):
    with pytest.raises(ValueError, match="embl"):
        load_programs(write(tmp_path, ENTRY, ENTRY))


def test_inactive_entry_is_not_emitted(tmp_path):
    path = write(tmp_path, ENTRY, {**ENTRY, "id": "closed", "active": False})
    assert [o.source_id for o in CuratedSource(path).fetch(None)] == ["embl"]


def test_emitted_opportunity_fields(tmp_path):
    path = write(
        tmp_path,
        {
            **ENTRY,
            "location": "Heidelberg, Germany",
            "mode": "onsite",
            "pay": "paid",
            "pay_detail": "bolsa mensal",
            "deadline": "2027-01-31",
            "starts_at": "2027-07-01",
            "description": "Estágios de curta duração.",
        },
    )
    (o,) = CuratedSource(path).fetch(None)
    assert o.id == "curated:embl"
    assert o.attribution == "curadoria RadarK"
    assert o.kind == Kind.internship and o.level == Level.internship
    assert o.areas == ["ciencias_vida", "saude"]
    assert (o.mode, o.pay, o.pay_detail) == (Mode.onsite, Pay.paid, "bolsa mensal")
    assert o.country == "DE"
    # the deadline day itself is still open
    assert o.deadline == datetime(2027, 1, 31, 23, 59, 59, tzinfo=UTC)
    assert o.starts_at == datetime(2027, 7, 1, tzinfo=UTC)
    assert o.description == "Estágios de curta duração."


def test_deadline_with_closing_hour_is_kept_to_the_minute(tmp_path):
    path = write(tmp_path, {**ENTRY, "deadline": "2027-03-12T10:00:00+01:00"})
    (o,) = CuratedSource(path).fetch(None)
    assert o.deadline == datetime(2027, 3, 12, 9, 0, tzinfo=UTC)
    store = JsonStore(tmp_path / "s.json")
    after = datetime(2027, 3, 12, 9, 1, tzinfo=UTC)
    store.upsert([o], after)
    assert store.close_expired(after) == 1


@pytest.mark.parametrize(
    "kind,level",
    [
        ("research", Level.internship),
        ("hackathon", Level.unknown),
        ("competition", Level.unknown),
        ("event", Level.unknown),
    ],
)
def test_level_follows_kind(tmp_path, kind, level):
    (o,) = CuratedSource(write(tmp_path, {**ENTRY, "kind": kind})).fetch(None)
    assert o.level == level


def test_past_deadline_is_emitted_then_closed_by_store(tmp_path):
    path = write(tmp_path, {**ENTRY, "deadline": "2026-11-30"})
    items = CuratedSource(path).fetch(None)
    store = JsonStore(tmp_path / "s.json")
    now = datetime(2026, 12, 31, tzinfo=UTC)
    store.upsert(items, now)
    assert store.close_expired(now) == 1
    assert store.rows()["curated:embl"]["status"] == "closed"


@pytest.mark.parametrize(
    "change, emitted",
    [
        ({"starts_at": "2027-03-11"}, False),
        ({"starts_at": "2027-03-12"}, True),  # starts today
        ({"starts_at": "2027-03-13"}, True),
        ({"starts_at": "2027-03-11", "deadline": "2027-04-01"}, True),
    ],
)
def test_started_entry_without_deadline_is_not_emitted(tmp_path, change, emitted):
    source = CuratedSource(write(tmp_path, {**ENTRY, **change}), today=date(2027, 3, 12))
    assert bool(source.fetch(None)) is emitted


def test_curated_runs_first():
    assert run_mod.SOURCE_ORDER[0] == "curated"


def test_shipped_programs_are_valid_and_survive_the_run_filters(tmp_path):
    entries = load_programs(run_mod.DEFAULT_PROGRAMS)
    active = [e for e in entries if e["active"]]
    assert len(active) >= 8
    assert not [e["id"] for e in entries if is_open_application(e["title"])]
    assert all(e["description"] and e["checked"] >= date(2026, 12, 31) for e in entries)
    store = JsonStore(tmp_path / "s.json")
    report = run_mod.run(
        [CuratedSource(run_mod.DEFAULT_PROGRAMS, today=date(2026, 12, 31))], store, datetime(2026, 12, 31, tzinfo=UTC), None
    )
    assert report.failed == {}
    assert report.saved == len(active)
    assert report.closed == 0
    covered = {a for e in active for a in e["areas"]}
    assert covered >= {"ciencias_vida", "engenharia", "ciencias_exatas", "educacao_social", "saude"}
