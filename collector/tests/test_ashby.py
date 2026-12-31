import json
from pathlib import Path

import httpx
import pytest
import respx

from radark import http
from radark.http import SourceError, make_client
from radark.models import Kind, Level, Mode
from radark.run import build_sources
from radark.sources.ats import BOARD_URLS, AshbySource, Company

# Trimmed real response from Alan's board. Edited: one posting set to isListed false,
# one Toronto posting turned into an internship.
BOARD = json.loads((Path(__file__).parent / "fixtures" / "ashby_board.json").read_text(encoding="utf-8"))
ALAN = Company("Alan", "ashby", "alan", ["saude"])


@pytest.fixture(autouse=True)
def no_sleep(monkeypatch):
    monkeypatch.setattr(http.time, "sleep", lambda s: None)
    monkeypatch.setattr("radark.sources.ats.time.sleep", lambda s: None)


def _url(token):
    return BOARD_URLS["ashby"].format(token=token)


def _fetch(payload):
    respx.get(_url("alan")).mock(return_value=httpx.Response(200, json=payload))
    with make_client() as client:
        return AshbySource([ALAN]).fetch(client)


def _job(**fields):
    return {"id": "x", "title": "Software Intern", "location": "Berlin, Germany", "isListed": True,
            "jobUrl": "https://jobs.ashbyhq.com/a/x", **fields}


@respx.mock
def test_ashby_emits_only_listed_european_intern_and_entry():
    items = _fetch(BOARD)
    assert [i.title for i in items] == [
        "Insurance Graduate Program",
        "CEO Founder Associate - Internship",
        "General Secretary Associate intern",
        "Insurance graduate program 🇧🇪",
        "Security Associate - Internship",
    ]  # senior Madrid, unlisted Paris and Toronto intern are skipped


@respx.mock
def test_ashby_maps_fields():
    items = _fetch(BOARD)
    raw = BOARD["jobs"][1]
    item = items[1]
    assert item.source == "ashby"
    assert item.source_id == f"alan:{raw['id']}"
    assert item.url == raw["jobUrl"]
    assert item.organization == "Alan"
    assert item.level == Level.internship
    assert item.kind == Kind.internship
    assert item.location == "Paris, France"
    assert item.country == "FR"
    assert item.mode == Mode.hybrid
    assert item.tags == ["saude", "Associates"]
    assert item.posted_at.tzinfo is not None
    assert item.description and "<" not in item.description
    assert items[0].level == Level.entry
    assert items[0].kind == Kind.job_entry
    assert items[3].country == "BE"
    assert items[4].location == "Paris, France"  # "Paris" plus addressCountry


@respx.mock
def test_ashby_intern_employment_type_means_internship():
    [item] = _fetch({"jobs": [_job(title="Founder Associate", employmentType="Intern")]})
    assert item.level == Level.internship


@respx.mock
def test_ashby_uses_address_country_for_the_europe_filter():
    canada = _job(id="ca", location="London", address={"postalAddress": {"addressCountry": "Canada"}})
    swiss = _job(id="ch", location="Yverdon", address={"postalAddress": {"addressCountry": "Switzerland"}})
    assert [i.source_id for i in _fetch({"jobs": [canada, swiss]})] == ["alan:ch"]


@respx.mock
def test_ashby_falls_back_to_html_description_and_remote_flag():
    raw = _job(location="Europe", descriptionHtml="<p>Build <b>things</b></p>", isRemote=True)
    [item] = _fetch({"jobs": [raw]})
    assert item.description == "Build things"
    assert item.mode == Mode.remote


@respx.mock
def test_ashby_skips_malformed_posting():
    items = _fetch({"jobs": ["junk", {"title": "Software Intern"}, _job(address="junk"), _job(id="ok")]})
    assert [i.source_id for i in items] == ["alan:ok"]


@respx.mock
@pytest.mark.parametrize("response", [
    httpx.Response(200, json={}),
    httpx.Response(200, json={"jobs": None}),
    httpx.Response(200, json=["x"]),
    httpx.Response(200, text="<!DOCTYPE html><html></html>"),
])
def test_ashby_malformed_board_is_skipped(response):
    respx.get(_url("bad")).mock(return_value=response)
    respx.get(_url("alan")).mock(return_value=httpx.Response(200, json={"jobs": [_job()]}))
    with make_client() as client:
        items = AshbySource([Company("Bad", "ashby", "bad", []), ALAN]).fetch(client)
        with pytest.raises(SourceError):
            AshbySource([Company("Bad", "ashby", "bad", [])]).fetch(client)
    assert [i.source_id for i in items] == ["alan:x"]


@respx.mock
def test_build_sources_includes_ashby(tmp_path):
    cfg = tmp_path / "c.toml"
    cfg.write_text('[[company]]\nname = "Alan"\nats = "ashby"\ntoken = "alan"\n', encoding="utf-8")
    respx.get(_url("alan")).mock(return_value=httpx.Response(200, json={"jobs": [_job()]}))
    [source] = build_sources(["ashby"], cfg)
    with make_client() as client:
        assert [i.source_id for i in source.fetch(client)] == ["alan:x"]


@respx.mock
def test_ashby_uses_european_secondary_location_when_primary_is_not():
    def place(name, country):
        return {"location": name, "address": {"postalAddress": {"addressCountry": country}}}

    toronto = {"location": "Toronto", "address": {"postalAddress": {"addressCountry": "Canada"}}}
    kept = _job(id="kept", secondaryLocations=[place("Montréal", "Canada"), place("Paris", "France")], **toronto)
    dropped = _job(id="dropped", secondaryLocations=[place("Montréal", "Canada"), {"location": ""}], **toronto)
    [item] = _fetch({"jobs": [kept, dropped]})
    assert item.source_id == "alan:kept"
    assert item.location == "Paris, France"
    assert item.country == "FR"
