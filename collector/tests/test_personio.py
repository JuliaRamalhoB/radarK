from pathlib import Path

import httpx
import pytest
import respx

from radark import http
from radark.http import SourceError, make_client
from radark.models import Kind, Level, Mode
from radark.run import SOURCE_ORDER, build_sources
from radark.sources.ats import BOARD_URLS, Company, PersonioSource

# Trimmed real response from Personio's own board (?language=en). Edited: one posting moved to New York.
FIXTURES = Path(__file__).parent / "fixtures"
BOARD = (FIXTURES / "personio_board.xml").read_text(encoding="utf-8")
PERSONIO = Company("Personio", "personio", "personio", ["negocios"])


@pytest.fixture(autouse=True)
def no_sleep(monkeypatch):
    monkeypatch.setattr(http.time, "sleep", lambda s: None)
    monkeypatch.setattr("radark.sources.ats.time.sleep", lambda s: None)


def _url(token):
    return BOARD_URLS["personio"].format(token=token)


def _route(token="personio", **params):
    return respx.get(_url(token), params=params or None)


def _fetch(text):
    _route().mock(return_value=httpx.Response(200, text=text))
    with make_client() as client:
        return PersonioSource([PERSONIO]).fetch(client)


def _feed(*positions):
    return f'<?xml version="1.0" encoding="UTF-8"?>\n<workzag-jobs>{"".join(positions)}</workzag-jobs>'


def _position(pid="1", name="Software Intern", body="<![CDATA[<p>Hi</p>]]>", extra="<office>Berlin</office>"):
    descs = f"<jobDescriptions><jobDescription><name>n</name><value>{body}</value></jobDescription></jobDescriptions>"
    return f"<position><id>{pid}</id><name>{name}</name>{descs if body else '<jobDescriptions/>'}{extra}</position>"


@respx.mock
def test_personio_emits_only_european_intern_and_entry():
    items = _fetch(BOARD)
    assert [i.source_id for i in items] == [
        "personio:2919693", "personio:2938426", "personio:2919732",
    ]  # "(Junior) Account Manager" and "(Senior) ..." are senior titles; one posting is in New York


@respx.mock
def test_personio_maps_fields():
    intern, working_student, associate = _fetch(BOARD)
    assert intern.source == "personio"
    assert intern.title == "Intern Account Management (d/f/m)"
    assert intern.organization == "Personio"
    assert intern.url == "https://personio.jobs.personio.de/job/2919693"
    assert intern.level == Level.internship
    assert intern.kind == Kind.internship
    assert intern.location == "Munich"
    assert intern.country == "DE"
    assert intern.mode == Mode.unknown
    assert intern.tags == ["negocios", "Go to Market"]
    assert intern.posted_at.isoformat() == "2026-12-03T10:48:35+00:00"
    assert working_student.level == Level.internship
    assert associate.level == Level.entry  # from seniority alone
    assert associate.location == "Munich, Dublin, Berlin"


@respx.mock
def test_personio_description_is_plain_text_from_all_sections():
    intern = _fetch(BOARD)[0]
    assert intern.description.startswith("You want to have a direct impact")
    assert "Supporting Account Managers" in intern.description
    assert "<" not in intern.description and "CDATA" not in intern.description


@respx.mock
@pytest.mark.parametrize("tag, level", [
    ("<employmentType>intern</employmentType>", Level.internship),
    ("<employmentType>trainee</employmentType>", Level.internship),
    ("<seniority>student</seniority>", Level.entry),
])
def test_personio_level_from_structured_fields(tag, level):
    [item] = _fetch(_feed(_position(name="Sales Associate", extra=f"<office>Berlin</office>{tag}")))
    assert item.level == level


@respx.mock
def test_personio_keeps_position_with_one_european_office():
    offices = "<office>Remote - US</office><additionalOffices><office>Berlin</office></additionalOffices>"
    [item] = _fetch(_feed(_position(extra=offices)))
    assert item.location == "Berlin"


@respx.mock
def test_personio_fills_missing_descriptions_from_english_feed():
    english = _route(language="en").mock(return_value=httpx.Response(200, text=_feed(
        _position("1", body="<![CDATA[<p>English text</p>]]>"), _position("2", body="Other"))))
    items = _fetch(_feed(_position("1", body=""), _position("2", body="Deutscher Text")))
    assert english.call_count == 1
    assert [i.description for i in items] == ["English text", "Deutscher Text"]


@respx.mock
@pytest.mark.parametrize("response", [httpx.Response(404), httpx.Response(200, text="not xml")])
def test_personio_keeps_board_when_english_feed_fails(response):
    _route(language="en").mock(return_value=response)
    [item] = _fetch(_feed(_position(body="")))
    assert item.description == ""


@respx.mock
def test_personio_skips_malformed_position():
    items = _fetch(_feed("<position/>", "<position><id>9</id></position>",
                         "<position><name>Software Intern</name></position>", _position("ok")))
    assert [i.source_id for i in items] == ["personio:ok"]


@respx.mock
@pytest.mark.parametrize("text", [
    '<?xml version="1.0"?><!DOCTYPE x [<!ENTITY a "aaaa">]><workzag-jobs/>',
    '<!DOCTYPE html><html></html>',
    '<workzag-jobs><!ENTITY a "b"></workzag-jobs>',
    "<workzag-jobs><position>",
    "<rss/>",
    "",
])
def test_personio_bad_feed_is_skipped(text):
    _route("bad").mock(return_value=httpx.Response(200, text=text))
    _route().mock(return_value=httpx.Response(200, text=_feed(_position())))
    with make_client() as client:
        items = PersonioSource([Company("Bad", "personio", "bad", []), PERSONIO]).fetch(client)
        with pytest.raises(SourceError):
            PersonioSource([Company("Bad", "personio", "bad", [])]).fetch(client)
    assert [i.source_id for i in items] == ["personio:1"]


@respx.mock
@pytest.mark.parametrize("body", [
    "<![CDATA[<!DOCTYPE html><p>Pasted</p><!ENTITY x>]]>",
    "<![CDATA[<p>a <!-- b</p>]]>",
])
def test_personio_accepts_declarations_inside_text(body):
    [item] = _fetch(_feed(_position(body=body)))
    assert item.source_id == "personio:1"


@respx.mock
@pytest.mark.parametrize("prolog", ["<!-- <a> -->", "<!--<![CDATA[-->", "<?pi <!-- ?>"])
def test_personio_rejects_doctype_hidden_behind_prolog_markup(prolog):
    with pytest.raises(SourceError):
        _fetch(f'{prolog}<!DOCTYPE workzag-jobs [<!ENTITY a "b">]><workzag-jobs><!-- ]]> --></workzag-jobs>')


@respx.mock
def test_personio_position_without_office_is_kept():
    [item] = _fetch(_feed(_position(extra="")))
    assert (item.location, item.country, item.mode) == (None, None, Mode.unknown)


@respx.mock
@pytest.mark.parametrize("office", ["Frankfurt", "Köln", "Cologne", "Stuttgart", "Düsseldorf"])
def test_personio_keeps_german_city_offices(office):
    [item] = _fetch(_feed(_position(extra=f"<office>{office}</office>")))
    assert item.country == "DE"


@respx.mock
def test_build_sources_includes_personio_after_ashby(tmp_path):
    assert SOURCE_ORDER == ["curated", "greenhouse", "lever", "ashby", "personio", "arbeitnow"]
    cfg = tmp_path / "c.toml"
    cfg.write_text('[[company]]\nname = "Personio"\nats = "personio"\ntoken = "personio"\n', encoding="utf-8")
    _route().mock(return_value=httpx.Response(200, text=_feed(_position())))
    [source] = build_sources(["personio"], cfg)
    with make_client() as client:
        assert [i.source_id for i in source.fetch(client)] == ["personio:1"]
