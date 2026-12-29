import pytest

from radark.classify import classify_level, detect_mode, guess_country, is_europe_or_worldwide
from radark.models import Level, Mode


@pytest.mark.parametrize("title,expected", [
    ("Software Engineering Intern", Level.internship),
    ("Werkstudent Data Analytics (m/w/d)", Level.internship),
    ("Praktikum Biotechnologie", Level.internship),
    ("Stage - Ingénieur Bioprocédés", Level.internship),
    ("Estágio em Engenharia Biológica", Level.internship),
    ("Becario/a Prácticas Laboratorio", Level.internship),
    ("Internal Tools Senior Engineer", Level.senior),
    ("International Sales Lead", Level.senior),
    ("Senior Software Engineer, Backend Frameworks", Level.senior),
    ("Junior Data Scientist", Level.entry),
    ("Graduate Programme 2027 – Bioprocess", Level.entry),
    ("Account Executive, Netherlands Public Sector", Level.unknown),
    ("Early-Stage Investment Analyst", Level.unknown),
])
def test_classify_level(title, expected):
    assert classify_level(title) == expected


def test_early_stage_is_not_internship():
    assert classify_level("Early-Stage Investment Analyst") != Level.internship
    assert classify_level("Late Stage Biotech Analyst") != Level.internship
    assert classify_level("Multi-Stage Pipeline Engineer") != Level.internship


def test_job_types_internship_wins():
    assert classify_level("Data Team", job_types=["internship"]) == Level.internship


def test_job_types_entry_and_text_internship():
    assert classify_level("Data Team", job_types=["Graduate"]) == Level.entry
    assert classify_level("Data Team", text="Join our summer student program") == Level.internship
    assert classify_level("Data Team", text="x" * 600 + " internship") == Level.unknown


def test_detect_mode():
    assert detect_mode(None, "Singapore", "hybrid") == Mode.hybrid
    assert detect_mode(True, "Berlin") == Mode.remote
    assert detect_mode(False, "Remote, Netherlands") == Mode.remote
    assert detect_mode(False, "Berlin") == Mode.onsite
    assert detect_mode(None, None) == Mode.unknown
    assert detect_mode(None, "Hybrid - Paris") == Mode.hybrid


@pytest.mark.parametrize("loc,ok", [("Worldwide", True), ("Europe", True), ("Germany", True), ("", True),
    (None, True), ("USA", False), ("USA, Canada", False), ("LATAM", False), ("UK, Portugal", True)])
def test_is_europe_or_worldwide(loc, ok):
    assert is_europe_or_worldwide(loc) is ok


def test_guess_country():
    assert guess_country("Remote, Netherlands") == "NL"
    assert guess_country("Lisboa, Portugal") == "PT"
    assert guess_country("München") == "DE"
    assert guess_country("Online") is None
