import json
from pathlib import Path

import httpx
import pytest
import respx

from radark import http
from radark.http import SourceError, make_client
from radark.models import Level, Mode
from radark.sources.ats import (
    GREENHOUSE_URL,
    LEVER_URL,
    Company,
    GreenhouseSource,
    LeverSource,
    load_companies,
)

FIX = Path(__file__).parent / "fixtures"
GH = json.loads((FIX / "greenhouse.json").read_text(encoding="utf-8"))
LV = json.loads((FIX / "lever.json").read_text(encoding="utf-8"))


@pytest.fixture(autouse=True)
def no_sleep(monkeypatch):
    monkeypatch.setattr(http.time, "sleep", lambda s: None)
    monkeypatch.setattr("radark.sources.ats.time.sleep", lambda s: None)


def test_load_companies(tmp_path):
    p = tmp_path / "c.toml"
    p.write_text(
        '[[company]]\nname = "GitLab"\nats = "greenhouse"\ntoken = "gitlab"\nareas = ["tecnologia"]\n\n'
        '[[company]]\nname = "Palantir"\nats = "lever"\ntoken = "palantir"\nareas = ["tecnologia", "ciencias"]\n',
        encoding="utf-8",
    )
    cs = load_companies(p)
    assert cs == [
        Company("GitLab", "greenhouse", "gitlab", ["tecnologia"]),
        Company("Palantir", "lever", "palantir", ["tecnologia", "ciencias"]),
    ]


def test_shipped_companies_file_is_valid():
    cs = load_companies(Path(__file__).parents[1] / "config" / "companies.toml")
    assert len(cs) >= 30
    assert {c.ats for c in cs} == {"greenhouse", "lever"}
    assert sum("biotecnologia" in c.areas for c in cs) >= 10


@respx.mock
def test_greenhouse_maps_and_filters():
    respx.get(GREENHOUSE_URL.format(token="gitlab")).mock(return_value=httpx.Response(200, json=GH))
    respx.get(GREENHOUSE_URL.format(token="gone")).mock(return_value=httpx.Response(404))
    cos = [Company("GitLab", "greenhouse", "gitlab", ["tecnologia"]), Company("Gone", "greenhouse", "gone", ["tecnologia"])]
    with make_client() as client:
        items = GreenhouseSource(cos).fetch(client)
    assert items
    assert len(items) < len(GH["jobs"])
    assert all(i.level in {Level.internship, Level.entry} for i in items)
    assert not any("Senior" in i.title for i in items)
    assert all(i.source == "greenhouse" and i.source_id.startswith("gitlab:") for i in items)
    assert all("<" not in i.description and "&lt;" not in i.description for i in items)
    raw = next(j for j in GH["jobs"] if j["title"].startswith("Associate Backend"))
    item = next(i for i in items if i.source_id == f"gitlab:{raw['id']}")
    assert item.url == raw["absolute_url"]
    assert item.location == "Remote, United Kingdom"
    assert item.mode == Mode.remote
    assert item.tags[0] == "tecnologia"
    assert item.posted_at is not None


@respx.mock
def test_lever_maps_epoch_ms_and_workplace_type():
    respx.get(LEVER_URL.format(token="palantir")).mock(return_value=httpx.Response(200, json=LV))
    with make_client() as client:
        items = LeverSource([Company("Palantir", "lever", "palantir", ["tecnologia"])]).fetch(client)
    assert items
    assert all(i.posted_at.tzinfo is not None for i in items)
    assert all(i.level in {Level.internship, Level.entry} for i in items)
    assert not any("Denver" in (i.location or "") for i in items)  # non-European onsite dropped
    assert not any("Senior" in i.title for i in items)
    grad = next(i for i in items if i.title == "Software Engineer, New Grad")
    assert grad.mode == Mode.hybrid
    assert grad.country == "GB"
    paris = next(i for i in items if "Paris" in (i.location or ""))
    assert paris.mode == Mode.onsite
    assert paris.url.startswith("https://jobs.lever.co/")
    assert paris.posted_at.year == 2026
    assert "tecnologia" in paris.tags


@respx.mock
def test_ats_raises_when_all_boards_fail():
    respx.get(url__startswith="https://boards-api.greenhouse.io/").mock(return_value=httpx.Response(404))
    respx.get(url__startswith="https://api.lever.co/").mock(return_value=httpx.Response(500))
    with make_client() as client:
        with pytest.raises(SourceError):
            GreenhouseSource([Company("A", "greenhouse", "a", [])]).fetch(client)
        with pytest.raises(SourceError):
            LeverSource([Company("B", "lever", "b", [])]).fetch(client)
