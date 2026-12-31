import importlib.util
from pathlib import Path

import httpx

SPEC = importlib.util.spec_from_file_location(
    "find_boards", Path(__file__).resolve().parents[1] / "scripts" / "find_boards.py"
)
find_boards = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(find_boards)


def client_for(routes):
    def handler(request):
        body = routes.get(str(request.url))
        return httpx.Response(404) if body is None else httpx.Response(200, **body)

    return httpx.Client(transport=httpx.MockTransport(handler))


def test_parse_candidate_splits_name_and_slugs():
    assert find_boards.parse_candidate("Acme Labs|acme, acmelabs") == ("Acme Labs", ["acme", "acmelabs"])
    assert find_boards.parse_candidate("Acme Labs") == ("Acme Labs", ["acmelabs", "acme-labs"])


def test_probe_counts_postings_and_european_openings():
    jobs = [
        {"id": 1, "title": "Marketing Intern", "absolute_url": "https://x.test/1", "location": {"name": "Paris, France"}},
        {"id": 2, "title": "Senior Manager", "absolute_url": "https://x.test/2", "location": {"name": "Paris, France"}},
    ]
    url = "https://boards-api.greenhouse.io/v1/boards/acme/jobs?content=true"
    with client_for({url: {"json": {"jobs": jobs}}}) as client:
        assert find_boards.probe(client, "greenhouse", "acme") == (2, 1)


def test_probe_rejects_missing_empty_and_unparseable_boards():
    routes = {
        "https://api.lever.co/v0/postings/empty?mode=json": {"json": []},
        "https://html.jobs.personio.de/xml": {"text": "<html></html>"},
    }
    with client_for(routes) as client:
        assert find_boards.probe(client, "lever", "empty") is None
        assert find_boards.probe(client, "ashby", "nobody") is None
        assert find_boards.probe(client, "personio", "html") is None


def test_probe_parses_personio_xml():
    feed = (
        "<workzag-jobs><position><id>1</id><name>Intern</name><office>Berlin</office>"
        "<jobDescriptions><jobDescription><value>Hi</value></jobDescription></jobDescriptions>"
        "</position></workzag-jobs>"
    )
    with client_for({"https://acme.jobs.personio.de/xml": {"text": feed}}) as client:
        assert find_boards.probe(client, "personio", "acme") == (1, 1)
