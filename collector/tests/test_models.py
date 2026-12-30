import logging

import pytest

from radark.models import Opportunity


def _build(url):
    return Opportunity.build(source="s", source_id="1", kind="internship", title="Intern", url=url)


@pytest.mark.parametrize("url", ["https://x", "http://x.example/a?b=1", "HTTPS://X.EXAMPLE/1"])
def test_build_accepts_http_urls(url):
    assert _build(url).url == url


@pytest.mark.parametrize("url", ["javascript:alert(1)", "data:text/html,x", "mailto:a@b.c", "ftp://x/1",
                                 "/relative/path", "//x.example/1", "https:", "https:///path", "", None])
def test_build_rejects_other_urls_with_warning(url, caplog):
    with caplog.at_level(logging.WARNING), pytest.raises(ValueError):
        _build(url)
    assert "s:1" in caplog.text
