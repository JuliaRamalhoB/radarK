import importlib.util
from pathlib import Path

import httpx
import pytest

SPEC = importlib.util.spec_from_file_location(
    "check_companies", Path(__file__).resolve().parents[1] / "scripts" / "check_companies.py"
)
check_companies = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(check_companies)


def test_personio_positions_are_counted():
    resp = httpx.Response(200, text="<workzag-jobs><position/><position/></workzag-jobs>")
    assert check_companies.count_postings("personio", resp) == 2


def test_personio_doctype_is_rejected():
    text = '<!DOCTYPE x [<!ENTITY a "b">]><workzag-jobs><position/></workzag-jobs>'
    with pytest.raises(ValueError, match="DOCTYPE"):
        check_companies.count_postings("personio", httpx.Response(200, text=text))
