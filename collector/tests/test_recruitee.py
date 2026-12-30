import json
from pathlib import Path

import httpx
import pytest
import respx

from radark import http
from radark.http import SourceError, make_client
from radark.models import Kind, Level, Mode
from radark.run import SOURCE_ORDER, build_sources
from radark.sources.ats import BOARD_URLS, Company, RecruiteeSource

# Trimmed real offers from Vandebron's board plus one of bunq's listed in Istanbul and Sofia.
# Edited: one Vandebron offer turned into an internship.
BOARD = json.loads((Path(__file__).parent / "fixtures" / "recruitee_offers.json").read_text(encoding="utf-8"))
VANDEBRON = Company("Vandebron", "recruitee", "vandebron", ["engenharia"])


@pytest.fixture(autouse=True)
def no_sleep(monkeypatch):
    monkeypatch.setattr(http.time, "sleep", lambda s: None)
    monkeypatch.setattr("radark.sources.ats.time.sleep", lambda s: None)


def _url(token):
    return BOARD_URLS["recruitee"].format(token=token)


def _fetch(payload):
    respx.get(_url("vandebron")).mock(return_value=httpx.Response(200, json=payload))
    with make_client() as client:
        return RecruiteeSource([VANDEBRON]).fetch(client)


def _offer(**fields):
    return {"id": 1, "title": "Software Intern", "location": "Berlin, Germany",
            "careers_url": "https://a.recruitee.com/o/x", **fields}


@respx.mock
def test_recruitee_emits_only_european_intern_and_entry():
    items = _fetch(BOARD)
    assert [i.source_id for i in items] == [
        "vandebron:2847950", "vandebron:2117052", "vandebron:979624", "vandebron:2759220",
    ]  # the experienced offer is skipped


@respx.mock
def test_recruitee_maps_fields():
    entry, student, intern, abroad = _fetch(BOARD)
    raw = BOARD["offers"][0]
    assert entry.source == "recruitee"
    assert entry.title == "Producer Operations Specialist"
    assert entry.organization == "Vandebron"
    assert entry.url == raw["careers_url"]
    assert entry.level == Level.entry
    assert entry.kind == Kind.job_entry
    assert entry.location == "Amsterdam, Noord-Holland, Nederland"
    assert entry.country == "NL"
    assert entry.mode == Mode.hybrid
    assert entry.tags == ["engenharia", "Producer"]
    assert entry.posted_at.isoformat() == "2026-12-01T13:20:09+00:00"
    assert entry.description and "<" not in entry.description
    assert student.level == Level.entry  # experience_code student_school
    assert intern.level == Level.internship
    assert intern.kind == Kind.internship
    assert (abroad.location, abroad.country) == ("Sofia, Bulgaria", "BG")


@respx.mock
def test_recruitee_joins_description_and_requirements():
    [item] = _fetch({"offers": [_offer(description="<p>Do things</p>", requirements="<ul><li>Python</li></ul>")]})
    assert item.description == "Do things\n\n- Python"


@respx.mock
def test_recruitee_builds_location_from_city_country_and_remote():
    offers = [
        _offer(id=1, location=None, city="Lisbon", country="Portugal", on_site=True),
        _offer(id=2, location=None, remote=True),
    ]
    city, remote = _fetch({"offers": offers})
    assert (city.location, city.mode) == ("Lisbon, Portugal", Mode.onsite)
    assert (remote.location, remote.mode) == ("Remote", Mode.remote)


@respx.mock
def test_recruitee_uses_european_secondary_location_when_primary_is_not():
    toronto = {"location": "Toronto, Ontario, Canada"}
    places = [{"city": "Toronto", "country": "Canada"}, {"city": "Paris", "country": "France"}]
    offers = [_offer(id=1, locations=places, **toronto), _offer(id=2, locations=places[:1], **toronto)]
    [item] = _fetch({"offers": offers})
    assert (item.source_id, item.location, item.country) == ("vandebron:1", "Paris, France", "FR")


@respx.mock
def test_recruitee_skips_malformed_posting():
    items = _fetch({"offers": ["junk", {"title": "Software Intern"}, _offer(locations="x", location="USA"),
                               _offer(id=2)]})
    assert [i.source_id for i in items] == ["vandebron:2"]


@respx.mock
@pytest.mark.parametrize("response", [
    httpx.Response(200, json={}),
    httpx.Response(200, json={"offers": None}),
    httpx.Response(200, json=["x"]),
    httpx.Response(200, text="<!DOCTYPE html><html></html>"),
])
def test_recruitee_malformed_board_is_skipped(response):
    respx.get(_url("bad")).mock(return_value=response)
    respx.get(_url("vandebron")).mock(return_value=httpx.Response(200, json={"offers": [_offer()]}))
    with make_client() as client:
        items = RecruiteeSource([Company("Bad", "recruitee", "bad", []), VANDEBRON]).fetch(client)
        with pytest.raises(SourceError):
            RecruiteeSource([Company("Bad", "recruitee", "bad", [])]).fetch(client)
    assert [i.source_id for i in items] == ["vandebron:1"]


@respx.mock
def test_build_sources_includes_recruitee_after_personio(tmp_path):
    assert SOURCE_ORDER == ["greenhouse", "lever", "ashby", "personio", "recruitee", "arbeitnow"]
    cfg = tmp_path / "c.toml"
    cfg.write_text('[[company]]\nname = "V"\nats = "recruitee"\ntoken = "vandebron"\n', encoding="utf-8")
    respx.get(_url("vandebron")).mock(return_value=httpx.Response(200, json={"offers": [_offer()]}))
    [source] = build_sources(["recruitee"], cfg)
    with make_client() as client:
        assert [i.source_id for i in source.fetch(client)] == ["vandebron:1"]
