import json
from pathlib import Path

import httpx
import pytest
import respx

from radark import http
from radark.http import make_client
from radark.models import Kind, Mode, Pay
from radark.sources.devpost import DevpostSource, parse_devpost_dates

URL = "https://devpost.com/api/hackathons"
FIXTURE = json.loads((Path(__file__).parent / "fixtures" / "devpost.json").read_text(encoding="utf-8"))


@pytest.fixture(autouse=True)
def no_sleep(monkeypatch):
    monkeypatch.setattr(http.time, "sleep", lambda s: None)
    monkeypatch.setattr("radark.sources.devpost.time.sleep", lambda s: None)


def fetch(payload=FIXTURE):
    respx.get(URL).mock(return_value=httpx.Response(200, json=payload))
    with make_client() as client:
        return DevpostSource().fetch(client)


@pytest.mark.parametrize("s,start,end", [
    ("Nov 11, 2026 - Jan 11, 2027", (2026, 11, 11), (2027, 1, 11)),
    ("Dec 01 - 15, 2026", (2026, 12, 1), (2026, 12, 15)),
    ("Jan 05 - Feb 20, 2027", (2027, 1, 5), (2027, 2, 20)),
])
def test_parse_devpost_dates(s, start, end):
    a, b = parse_devpost_dates(s)
    assert (a.year, a.month, a.day) == start and (b.year, b.month, b.day) == end
    assert a.tzinfo is not None
    assert (b.hour, b.minute, b.second) == (23, 59, 59)


@pytest.mark.parametrize("s", ["", None, "Coming soon", "TBD", "Foo 99 - 100, 2026"])
def test_parse_devpost_dates_unparseable_returns_none(s):
    assert parse_devpost_dates(s) == (None, None)


@respx.mock
def test_devpost_maps_online_hackathon():
    items = fetch()
    h = next(i for i in items if i.title == "Open Agentic Web Challenge")
    assert h.kind == Kind.hackathon
    assert h.mode == Mode.remote
    assert h.prize == "$10,000"
    assert (h.pay, h.pay_detail) == (Pay.unknown, None)
    assert h.deadline == h.ends_at
    assert h.source_id == "32026"
    assert h.starts_at.month == 11
    assert "Temas:" in h.description


@respx.mock
def test_devpost_skips_invite_only():
    assert not any("Private Invite" in i.title for i in fetch())


@respx.mock
def test_devpost_drops_in_person_outside_europe():
    items = fetch()
    assert not any("SF Builders" in i.title for i in items)
    berlin = next(i for i in items if "Berlin" in i.title)
    assert berlin.mode == Mode.onsite
    assert berlin.country == "DE"


@respx.mock
def test_devpost_pagination_stops_at_total_count():
    def page(n):
        return {"hackathons": [{**FIXTURE["hackathons"][0], "id": n}], "meta": {"total_count": 3, "per_page": 2}}

    route = respx.get(URL).mock(side_effect=[
        httpx.Response(200, json=page(1)), httpx.Response(200, json=page(2)), httpx.Response(200, json=page(3)),
    ])
    with make_client() as client:
        items = DevpostSource().fetch(client)
    assert route.call_count == 2
    assert {i.source_id for i in items} == {"1", "2"}
    assert [r.request.url.params.get("page") for r in respx.calls] == ["1", "2"]
    assert respx.calls[0].request.url.params.get_list("status[]") == ["upcoming", "open"]


@respx.mock
def test_devpost_respects_max_pages(caplog):
    payload = {"hackathons": [], "meta": {"total_count": 1000, "per_page": 9}}
    route = respx.get(URL).mock(return_value=httpx.Response(200, json=payload))
    with make_client() as client:
        DevpostSource().fetch(client)
    assert DevpostSource.max_pages == 25
    assert route.call_count == 25
    assert any("max_pages" in r.message for r in caplog.records if r.levelname == "WARNING")


@respx.mock
def test_devpost_no_warning_when_fully_covered(caplog):
    fetch()
    assert not caplog.records


@respx.mock
@pytest.mark.parametrize("prize", ["$<span data-currency-value>0</span>", "0", "€0", ""])
def test_devpost_zero_prize_is_none(prize):
    items = fetch({"hackathons": [{**FIXTURE["hackathons"][0], "prize_amount": prize}], "meta": {"total_count": 1, "per_page": 9}})
    assert items[0].prize is None


@respx.mock
def test_devpost_description_without_org_or_themes():
    base = FIXTURE["hackathons"][0]
    items = fetch({"hackathons": [{**base, "organization_name": None, "themes": []}], "meta": {"total_count": 1, "per_page": 9}})
    assert items[0].description == f"{base['title']}."
    items = fetch({"hackathons": [{**base, "organization_name": None}], "meta": {"total_count": 1, "per_page": 9}})
    assert "None" not in items[0].description and "—" not in items[0].description
    assert "Temas:" in items[0].description


@respx.mock
def test_devpost_skips_malformed():
    good = FIXTURE["hackathons"][0]
    no_id = {k: v for k, v in good.items() if k != "id"}
    no_loc = {**good, "id": 7, "displayed_location": None}
    items = fetch({"hackathons": [no_id, no_loc], "meta": {"total_count": 2, "per_page": 9}})
    assert items == []


def _raw(location):
    return {
        "id": 1, "title": "T", "url": "https://x.devpost.com/",
        "displayed_location": {"location": location},
        "submission_period_dates": "", "organization_name": "Org", "themes": [],
    }


@pytest.mark.parametrize("loc,mode", [
    ("Online", Mode.remote),
    ("Global Online virtual online", Mode.remote),
    ("Santa Clara Convention Center + Online", Mode.hybrid),
    ("Hybrid: Las Vegas + Online (TBC)", Mode.hybrid),
    ("DigiPen Redmond + Online (hybrid)", Mode.hybrid),
    ("Berlin, Germany", Mode.onsite),
    ("San Francisco, CA", None),
])
def test_devpost_online_modes(loc, mode):
    opp = DevpostSource()._map(_raw(loc))
    assert (opp.mode if opp else None) == mode


@pytest.mark.parametrize("loc", ["", "  ", None])
def test_devpost_empty_location_is_unknown_mode(loc):
    opp = DevpostSource()._map(_raw(loc))
    assert opp.mode == Mode.unknown
    assert opp.location is None
