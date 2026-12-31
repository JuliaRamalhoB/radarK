import json
import runpy
from pathlib import Path

import httpx
import pytest
import respx

from radark import http
from radark.area import AREAS
from radark.http import SourceError, make_client
from radark.models import Level, Mode, Pay
from radark.sources.ats import (
    BOARD_URLS,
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
        '[[company]]\nname = "Palantir"\nats = "lever"\ntoken = "palantir"\nareas = ["tecnologia", "ciencias_exatas"]\n',
        encoding="utf-8",
    )
    cs = load_companies(p)
    assert cs == [
        Company("GitLab", "greenhouse", "gitlab", ["tecnologia"]),
        Company("Palantir", "lever", "palantir", ["tecnologia", "ciencias_exatas"]),
    ]


def test_shipped_companies_file_is_valid():
    cs = load_companies(Path(__file__).parents[1] / "config" / "companies.toml", strict=True)
    assert 100 <= len(cs) <= 150
    assert {c.ats for c in cs} == {"greenhouse", "lever", "ashby", "personio"}
    for area in AREAS:
        if area != "outras":
            assert sum(area in c.areas for c in cs) >= 5, area
    assert len({(c.ats, c.token) for c in cs}) == len(cs)  # no board listed twice


ATS_NAMES = ["greenhouse", "lever", "ashby", "personio"]


def _toml(tmp_path, ats="greenhouse", area="tecnologia"):
    p = tmp_path / "c.toml"
    p.write_text(f'[[company]]\nname = "Acme"\nats = "{ats}"\ntoken = "acme"\nareas = ["{area}"]\n', encoding="utf-8")
    return p


@pytest.mark.parametrize("ats", ATS_NAMES)
def test_load_companies_accepts_registered_ats(tmp_path, ats):
    assert load_companies(_toml(tmp_path, ats=ats))[0].ats == ats


def test_load_companies_rejects_unknown_ats(tmp_path):
    with pytest.raises(ValueError, match="Acme.*unknown ats 'workday'"):
        load_companies(_toml(tmp_path, ats="workday"), strict=True)


@pytest.mark.parametrize("area", ["ciencias", "biotecnologia"])
def test_load_companies_rejects_unknown_area(tmp_path, area):
    with pytest.raises(ValueError, match=f"Acme.*unknown area.*{area}"):
        load_companies(_toml(tmp_path, area=area), strict=True)


BAD_ENTRIES = {
    "unknown ats": 'name = "Bad"\nats = "workday"\ntoken = "bad"\nareas = ["tecnologia"]',
    "unknown area": 'name = "Bad"\nats = "lever"\ntoken = "bad"\nareas = ["ciencias"]',
    "missing key": 'name = "Bad"\nats = "lever"',
    "areas not a list": 'name = "Bad"\nats = "lever"\ntoken = "bad"\nareas = 5',
}
GOOD_ENTRY = 'name = "Good"\nats = "lever"\ntoken = "good"\nareas = ["direito"]'


def _with_bad_entry(path, bad):
    path.write_text(f"[[company]]\n{BAD_ENTRIES[bad]}\n\n[[company]]\n{GOOD_ENTRY}\n", encoding="utf-8")
    return path


@pytest.mark.parametrize("bad", BAD_ENTRIES)
def test_load_companies_skips_bad_entry_with_warning(tmp_path, caplog, bad):
    cs = load_companies(_with_bad_entry(tmp_path / "c.toml", bad))
    assert [c.name for c in cs] == ["Good"]
    assert "Bad" in caplog.text


@pytest.mark.parametrize("bad", BAD_ENTRIES)
def test_load_companies_strict_raises_on_bad_entry(tmp_path, bad):
    with pytest.raises(ValueError, match="Bad"):
        load_companies(_with_bad_entry(tmp_path / "c.toml", bad), strict=True)


@pytest.mark.parametrize("bad", BAD_ENTRIES)
def test_check_companies_fails_on_bad_entry(tmp_path, monkeypatch, capsys, bad):
    script = Path(__file__).parents[1] / "scripts" / "check_companies.py"
    main = runpy.run_path(str(script))["main"]
    (tmp_path / "config").mkdir()
    _with_bad_entry(tmp_path / "config" / "companies.toml", bad)
    monkeypatch.setitem(main.__globals__, "ROOT", tmp_path)
    assert main() == 1
    assert "Bad" in capsys.readouterr().out


def test_board_urls():
    assert {k: v.format(token="acme") for k, v in BOARD_URLS.items()} == {
        "greenhouse": "https://boards-api.greenhouse.io/v1/boards/acme/jobs?content=true",
        "lever": "https://api.lever.co/v0/postings/acme?mode=json",
        "ashby": "https://api.ashbyhq.com/posting-api/job-board/acme",
        "personio": "https://acme.jobs.personio.de/xml",
    }


@respx.mock
def test_get_text_retries_like_get_json():
    route = respx.get("https://x.example/xml").mock(
        side_effect=[httpx.Response(429), httpx.ConnectError("boom"), httpx.Response(200, text="<a/>")]
    )
    with make_client() as client:
        assert http.get_text(client, "https://x.example/xml") == "<a/>"
    assert route.call_count == 3


@respx.mock
@pytest.mark.parametrize("status,calls", [(404, 1), (500, 3)])
def test_get_text_raises_source_error(status, calls):
    route = respx.get("https://x.example/xml").mock(return_value=httpx.Response(status))
    with make_client() as client, pytest.raises(SourceError):
        http.get_text(client, "https://x.example/xml")
    assert route.call_count == calls


@respx.mock
def test_get_text_passes_timeout():
    route = respx.get("https://x.example/xml").mock(return_value=httpx.Response(200, text=""))
    with make_client() as client:
        http.get_text(client, "https://x.example/xml", timeout=60.0)
    assert route.calls[0].request.extensions["timeout"]["read"] == 60.0


@respx.mock
def test_posting_with_unsafe_url_is_dropped():
    bad = {**_gh("Software Intern", "Berlin, Germany", 1), "absolute_url": "javascript:alert(1)"}
    payload = {"jobs": [bad, _gh("Software Intern", "Berlin, Germany", 2)]}
    respx.get(GREENHOUSE_URL.format(token="a")).mock(return_value=httpx.Response(200, json=payload))
    with make_client() as client:
        items = GreenhouseSource([Company("A", "greenhouse", "a", [])]).fetch(client)
    assert [i.source_id for i in items] == ["a:2"]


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
    raw = next(j for j in GH["jobs"] if j["title"].startswith("Junior Backend"))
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


def _gh(title, loc, i):
    return {"id": i, "title": title, "absolute_url": f"https://x/{i}", "location": {"name": loc},
            "content": "", "departments": [], "company_name": "X"}


def _lv(title, loc, i):
    return {"id": str(i), "text": title, "hostedUrl": f"https://x/{i}", "categories": {"location": loc, "commitment": "Internship"},
            "descriptionPlain": "", "additionalPlain": "", "createdAt": 1778068078850}


@respx.mock
def test_ats_keeps_only_europe_or_worldwide():
    gh = {"jobs": [_gh("Junior Engineer", "Remote, United States", 1), _gh("Junior Engineer", "Remote", 2),
                   _gh("Software Intern", "Berlin, Germany", 3)]}
    lv = [_lv("Software Intern", "Remote, United States", 1), _lv("Software Intern", "Remote", 2),
          _lv("Software Intern", "Berlin, Germany", 3)]
    respx.get(GREENHOUSE_URL.format(token="a")).mock(return_value=httpx.Response(200, json=gh))
    respx.get(LEVER_URL.format(token="b")).mock(return_value=httpx.Response(200, json=lv))
    with make_client() as client:
        g = GreenhouseSource([Company("A", "greenhouse", "a", [])]).fetch(client)
        lev = LeverSource([Company("B", "lever", "b", [])]).fetch(client)
    assert sorted(i.source_id for i in g) == ["a:2", "a:3"]
    assert sorted(i.source_id for i in lev) == ["b:2", "b:3"]


@respx.mock
def test_ats_requests_use_60s_timeout():
    gh = respx.get(GREENHOUSE_URL.format(token="a")).mock(return_value=httpx.Response(200, json={"jobs": []}))
    lv = respx.get(LEVER_URL.format(token="b")).mock(return_value=httpx.Response(200, json=[]))
    with make_client() as client:
        GreenhouseSource([Company("A", "greenhouse", "a", [])]).fetch(client)
        LeverSource([Company("B", "lever", "b", [])]).fetch(client)
    assert gh.calls[0].request.extensions["timeout"]["read"] == 60.0
    assert lv.calls[0].request.extensions["timeout"]["read"] == 60.0


@respx.mock
def test_ats_skips_malformed_board_and_posting():
    respx.get(GREENHOUSE_URL.format(token="bad")).mock(return_value=httpx.Response(200, json={"error": "x"}))
    respx.get(GREENHOUSE_URL.format(token="ok")).mock(
        return_value=httpx.Response(200, json={"jobs": [_gh("Software Intern", "Berlin, Germany", 1)]})
    )
    bad_ts = {**_lv("Software Intern", "Berlin, Germany", 1), "createdAt": 10**20}
    respx.get(LEVER_URL.format(token="b")).mock(
        return_value=httpx.Response(200, json=[bad_ts, _lv("Software Intern", "Berlin, Germany", 2)])
    )
    with make_client() as client:
        g = GreenhouseSource([Company("Bad", "greenhouse", "bad", []), Company("Ok", "greenhouse", "ok", [])]).fetch(client)
        lev = LeverSource([Company("B", "lever", "b", [])]).fetch(client)
    assert [i.source_id for i in g] == ["ok:1"]
    assert [i.source_id for i in lev] == ["b:2"]


@respx.mock
def test_lever_remote_with_non_european_country_code_is_kept():
    lv = [{**_lv("Software Intern", "Remote", 1), "country": "US"},
          {**_lv("Software Intern", "Denver, CO", 2), "country": "US"}]
    respx.get(LEVER_URL.format(token="b")).mock(return_value=httpx.Response(200, json=lv))
    with make_client() as client:
        lev = LeverSource([Company("B", "lever", "b", [])]).fetch(client)
    assert [i.source_id for i in lev] == ["b:1"]
    assert lev[0].mode == Mode.remote


@respx.mock
def test_greenhouse_sets_pay_from_description():
    raw = next(j for j in GH["jobs"] if j["title"].startswith("Junior Backend"))
    payload = {"jobs": [{**raw, "content": "&lt;p&gt;Paid internship: you get &euro;1,200 per month&lt;/p&gt;"}]}
    respx.get(GREENHOUSE_URL.format(token="gitlab")).mock(return_value=httpx.Response(200, json=payload))
    with make_client() as client:
        items = GreenhouseSource([Company("GitLab", "greenhouse", "gitlab", [])]).fetch(client)
    assert items[0].pay == Pay.paid
    assert "1,200" in items[0].pay_detail


@respx.mock
def test_lever_sets_pay_from_description_and_additional():
    london = next(j for j in LV if j["text"] == "Software Engineer, New Grad")
    postings = [
        {**london, "id": "a", "descriptionPlain": "Great role", "additionalPlain": "Salary: $10,500/month. Benefits."},
        {**london, "id": "b", "descriptionPlain": "Great role", "additionalPlain": ""},
    ]
    respx.get(LEVER_URL.format(token="palantir")).mock(return_value=httpx.Response(200, json=postings))
    with make_client() as client:
        items = LeverSource([Company("Palantir", "lever", "palantir", [])]).fetch(client)
    by_id = {i.source_id: i for i in items}
    assert by_id["palantir:a"].pay == Pay.paid
    assert "$10,500/month" in by_id["palantir:a"].pay_detail
    assert (by_id["palantir:b"].pay, by_id["palantir:b"].pay_detail) == (Pay.unknown, None)
