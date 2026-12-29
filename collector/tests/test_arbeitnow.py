import json
from pathlib import Path

import httpx
import pytest
import respx

from radark import http
from radark.http import SourceError, get_json, make_client
from radark.models import Level, Pay
from radark.sources.arbeitnow import ArbeitnowSource

URL = "https://www.arbeitnow.com/api/job-board-api"
FIXTURE = json.loads((Path(__file__).parent / "fixtures" / "arbeitnow.json").read_text(encoding="utf-8"))


@pytest.fixture(autouse=True)
def no_sleep(monkeypatch):
    monkeypatch.setattr(http.time, "sleep", lambda s: None)
    monkeypatch.setattr("radark.sources.arbeitnow.time.sleep", lambda s: None)


@respx.mock
def test_arbeitnow_keeps_only_intern_and_entry():
    respx.get(URL).mock(return_value=httpx.Response(200, json=FIXTURE))
    with make_client() as client:
        items = ArbeitnowSource().fetch(client)
    assert items
    assert len(items) < len(FIXTURE["data"])
    assert all(i.level in {Level.internship, Level.entry} for i in items)
    assert not any("Senior" in i.title for i in items)


@respx.mock
def test_arbeitnow_maps_fields():
    respx.get(URL).mock(return_value=httpx.Response(200, json=FIXTURE))
    with make_client() as client:
        items = ArbeitnowSource().fetch(client)
    raw = next(x for x in FIXTURE["data"] if "Internship" in x["title"])
    item = next(i for i in items if i.source_id == raw["slug"])
    assert item.id == f"arbeitnow:{raw['slug']}"
    assert item.url.startswith("https://www.arbeitnow.com/")
    assert item.attribution == "via Arbeitnow"
    assert "<" not in item.description
    assert item.posted_at.tzinfo is not None
    assert item.kind == "internship"


@respx.mock
def test_arbeitnow_follows_next_up_to_max_pages():
    page1 = {**FIXTURE, "links": {"next": URL + "?page=2"}}
    page2 = {**FIXTURE, "links": {"next": URL + "?page=3"}}
    route = respx.get(url__startswith=URL).mock(
        side_effect=[httpx.Response(200, json=page1), httpx.Response(200, json=page2)]
    )
    with make_client() as client:
        ArbeitnowSource(max_pages=2).fetch(client)
    assert route.call_count == 2


@respx.mock
def test_get_json_retries_then_raises():
    route = respx.get(URL).mock(return_value=httpx.Response(429))
    with make_client() as client, pytest.raises(SourceError):
        get_json(client, URL)
    assert route.call_count == 3


@respx.mock
def test_get_json_recovers_after_503():
    respx.get(URL).mock(side_effect=[httpx.Response(503), httpx.Response(200, json={"ok": 1})])
    with make_client() as client:
        assert get_json(client, URL) == {"ok": 1}


@respx.mock
def test_get_json_retries_timeouts():
    route = respx.get(URL).mock(side_effect=httpx.ReadTimeout("slow"))
    with make_client() as client, pytest.raises(SourceError):
        get_json(client, URL)
    assert route.call_count == 3


@respx.mock
def test_arbeitnow_no_replacement_chars():
    respx.get(URL).mock(return_value=httpx.Response(200, json=FIXTURE))
    with make_client() as client:
        items = ArbeitnowSource().fetch(client)
    assert items
    assert all("\ufffd" not in i.title + i.description + (i.organization or "") for i in items)


@respx.mock
def test_arbeitnow_skips_malformed_and_null_description():
    good = next(x for x in FIXTURE["data"] if "Internship" in x["title"])
    no_slug = {k: v for k, v in good.items() if k != "slug"}
    no_title = {k: v for k, v in good.items() if k != "title"}
    null_desc = {**good, "slug": "null-desc", "description": None}
    payload = {**FIXTURE, "data": [no_slug, no_title, null_desc]}
    respx.get(URL).mock(return_value=httpx.Response(200, json=payload))
    with make_client() as client:
        items = ArbeitnowSource().fetch(client)
    assert [i.source_id for i in items] == ["null-desc"]
    assert items[0].description == ""


@pytest.mark.parametrize("value,expected", [
    ("-5", 0.0), ("nan", 2), ("inf", 2), ("-inf", 2), ("3", 3.0), ("999", http.MAX_RETRY_AFTER), ("soon", 2),
])
def test_retry_after_clamps_and_ignores_non_finite(value, expected):
    resp = httpx.Response(429, headers={"Retry-After": value})
    assert http._retry_after(resp, 2) == expected


@respx.mock
def test_get_json_negative_retry_after_does_not_crash(monkeypatch):
    slept = []
    monkeypatch.setattr(http.time, "sleep", slept.append)
    respx.get(URL).mock(side_effect=[httpx.Response(503, headers={"Retry-After": "-1"}),
                                     httpx.Response(200, json={"ok": 1})])
    with make_client() as client:
        assert get_json(client, URL) == {"ok": 1}
    assert slept == [0.0]


@respx.mock
def test_arbeitnow_sets_pay_from_description():
    respx.get(URL).mock(return_value=httpx.Response(200, json=FIXTURE))
    with make_client() as client:
        items = ArbeitnowSource().fetch(client)
    unpaid = next(i for i in items if i.title.startswith("Unpaid Internship"))
    assert unpaid.pay == Pay.unpaid
    assert unpaid.pay_detail is None
    assert all(isinstance(i.pay, Pay) for i in items)
