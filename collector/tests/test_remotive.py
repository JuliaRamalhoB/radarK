import json
from pathlib import Path

import httpx
import respx

from radark.http import make_client
from radark.models import Level, Mode, Pay
from radark.sources.remotive import RemotiveSource

URL = "https://remotive.com/api/remote-jobs"
FIXTURE = json.loads((Path(__file__).parent / "fixtures" / "remotive.json").read_text(encoding="utf-8"))


def fetch(payload=FIXTURE):
    respx.get(URL).mock(return_value=httpx.Response(200, json=payload))
    with make_client() as client:
        return RemotiveSource().fetch(client)


@respx.mock
def test_remotive_drops_us_only():
    items = fetch()
    assert items
    assert not any(i.location == "USA" for i in items)
    assert not any("Payments" in i.title for i in items)


@respx.mock
def test_remotive_drops_senior():
    items = fetch()
    assert not any("Senior" in i.title for i in items)
    assert all(i.level in {Level.internship, Level.entry} for i in items)


@respx.mock
def test_remotive_maps_attribution_and_mode():
    items = fetch()
    assert {i.title for i in items} == {"Software Engineering Intern", "Junior Sales Associate"}
    intern = next(i for i in items if i.kind == "internship")
    assert intern.attribution == "via Remotive"
    assert intern.mode == Mode.remote
    assert intern.url.startswith("https://remotive.com/")
    assert intern.id == f"remotive:{intern.source_id}"
    assert intern.posted_at.tzinfo is not None
    assert "<" not in intern.description
    assert intern.country is None or isinstance(intern.country, str)


@respx.mock
def test_remotive_skips_malformed_and_null_description():
    good = next(x for x in FIXTURE["jobs"] if x["title"] == "Software Engineering Intern")
    no_id = {k: v for k, v in good.items() if k != "id"}
    no_title = {k: v for k, v in good.items() if k != "title"}
    no_url = {k: v for k, v in good.items() if k != "url"}
    null_desc = {**good, "id": 1, "description": None, "salary": ""}
    items = fetch({"jobs": [no_id, no_title, no_url, null_desc]})
    assert [i.source_id for i in items] == ["1"]
    assert items[0].description == ""
    assert items[0].salary is None


@respx.mock
def test_remotive_skips_non_dict_items():
    good = next(x for x in FIXTURE["jobs"] if x["title"] == "Software Engineering Intern")
    items = fetch({"jobs": ["oops", 42, None, good]})
    assert [i.title for i in items] == ["Software Engineering Intern"]


@respx.mock
def test_remotive_pay_from_salary_field():
    items = fetch()
    assert all(i.pay == Pay.paid for i in items if i.salary)
    with_salary = next(i for i in items if i.salary)
    assert with_salary.pay_detail == with_salary.salary


@respx.mock
def test_remotive_pay_unknown_without_signal():
    good = next(x for x in FIXTURE["jobs"] if x["title"] == "Software Engineering Intern")
    items = fetch({"jobs": [{**good, "salary": "", "description": "<p>Join our team</p>"}]})
    assert (items[0].pay, items[0].pay_detail) == (Pay.unknown, None)
