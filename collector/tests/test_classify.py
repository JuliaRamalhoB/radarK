import pytest

from radark.classify import (
    classify_level,
    detect_mode,
    guess_country,
    is_europe_or_worldwide,
    is_open_application,
)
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


def test_text_scan_does_not_override_senior_or_use_ambiguous_terms():
    assert classify_level("Senior Engineer", "We are a Series B company at this stage of growth with a placement team") == Level.senior
    assert classify_level("Senior Engineer", "Join our summer internship programme") == Level.senior
    assert classify_level("Data Analyst", "Join our summer internship programme") == Level.internship
    assert classify_level("Data Analyst", "at this stage with a placement team") == Level.unknown
    assert classify_level("Clinical-Stage Biotech Scientist") != Level.internship


@pytest.mark.parametrize("loc", ["Rhode Island", "Long Island, NY", "Holland, MI", "New England, USA",
                                 "New South Wales", "Paris, TX", "Berlin, NH", "Remote, USA"])
def test_non_european_lookalikes(loc):
    assert is_europe_or_worldwide(loc) is False
    assert guess_country(loc) is None


def test_paris_france_and_remote():
    assert is_europe_or_worldwide("Paris, France") is True
    assert guess_country("Paris, France") == "FR"
    assert guess_country("Rhode Island, USA") is None
    for loc in ("Remote", "Online", "Remote - Worldwide"):
        assert is_europe_or_worldwide(loc) is True


def test_mixed_region_lists_count_as_europe():
    assert is_europe_or_worldwide("USA, UK, Canada") is True
    assert is_europe_or_worldwide("Europe or USA") is True
    assert is_europe_or_worldwide("Paris, TX") is False
    assert is_europe_or_worldwide("USA") is False
    assert guess_country("USA, UK, Canada") == "GB"


@pytest.mark.parametrize("loc,country,ok", [
    ("Berlin, DE", "DE", True), ("Munich, DE", "DE", True), ("Remote, DE", "DE", True),
    ("Lisbon, PT", "PT", True), ("Austin, TX", None, False), ("Berlin, NH", None, False),
    ("Berlin, or remote", "DE", True),
])
def test_iso_codes_vs_us_states(loc, country, ok):
    assert is_europe_or_worldwide(loc) is ok
    assert guess_country(loc) == country


def test_associate_is_not_entry_level():
    assert classify_level("Associate Counsel") == Level.unknown
    assert classify_level("Associate Clinical Oncology Specialist") == Level.unknown
    assert classify_level("Junior Associate") == Level.entry


def test_us_state_codes_that_are_also_iso_codes():
    assert is_europe_or_worldwide("Billings, MT") is False
    assert is_europe_or_worldwide("Baltimore, MD") is False
    assert is_europe_or_worldwide("Berlin, DE") is True


@pytest.mark.parametrize("loc,ok", [
    ("Anywhere in Canada", False), ("Anywhere in USA", False), ("Anywhere in the US", False),
    ("Anywhere in Japan", False), ("Anywhere in Abidjan", False), ("Remote (US)", False),
    ("Remote - Canada", False), ("Remote - Japan", False), ("Remote, Saudi Arabia", False),
    ("Worldwide - USA only", False),
    ("Anywhere", True), ("Anywhere in the world", True), ("Anywhere in Europe", True),
    ("Anywhere in the European Union", True), ("Anywhere in France", True), ("Anywhere in Belgium", True),
    ("Remote EU", True), ("Remote - Germany", True), ("London / Singapore", True),
])
def test_qualified_remote_and_anywhere(loc, ok):
    assert is_europe_or_worldwide(loc) is ok


@pytest.mark.parametrize("title", [
    "Initiativbewerbung (m/w/d)",
    "INITIATIVBEWERBUNGEN",
    "Initiativbewerbungen Legal",
    "Initiativ-Bewerbung Praktikum",
    "INITIATIV - ALLE",
    "Initiativ  (m/w/d) ",
    "Initiative Bewerbung als Werkstudent",
    "Ergreife die In\u00ad\u00adi\u00adti\u00ada\u00adti\u00adve.",
    "Ergreife die Initia\u200btive",
    "Unsolicited application (d/f/m)",
    "Unsolicited\u00a0Applications",
    "Open application",
    "Open Application \u2013 QuantWare",
    "Spontaneous Application",
    "Speculative Application \u2013 Create your own dream job! (m/f/d)",
    "General Application - Internships",
    "Candidature spontan\u00e9e - Stage",
    "Candidature Spontane\u0301e",
    "Candidatura Espont\u00e1nea",
    "Candidatura spontanea (stage)",
    "Open sollicitatie",
    "Lawhive Talent Pool",
    "Join our Talent Community!",
    "Internship Talent-Pool 2027",
])
def test_open_applications_are_recognised(title):
    assert is_open_application(title)


@pytest.mark.parametrize("title", [
    "Software Engineering Intern",
    "Sustainability Initiative Intern",
    "Talent Acquisition Internship (m/w/d)",
    "Talent Community Coordinator Intern",
    "General Application Engineer",
    "Open Source Application Developer Intern",
    "Trainee Applications Engineer",
    "Werkstudent Bewerbermanagement",
])
def test_real_openings_are_not_open_applications(title):
    assert not is_open_application(title)


@pytest.mark.parametrize(
    "title, expected",
    [
        ("Head of Tax & Accounting (f/m/d)", Level.senior),
        ("Senior Data Analyst", Level.senior),
        ("Working Student Lead Generation", Level.internship),
        ("Intern to the Director", Level.internship),
        ("Data Team", Level.internship),
    ],
)
def test_senior_title_beats_structured_intern_type(title, expected):
    assert classify_level(title, job_types=["Intern", "internship"]) == expected


@pytest.mark.parametrize(
    "loc", ["Wilmington, DE", "Wilmington, DE, United States", "Newark, DE", "Austin, DE, USA"]
)
def test_delaware_is_not_germany(loc):
    assert guess_country(loc) is None
    assert not is_europe_or_worldwide(loc)


@pytest.mark.parametrize("loc", ["Freiburg, DE", "Berlin, DE", "Wilmington, DE / Berlin, DE"])
def test_german_iso_code_still_counts(loc):
    assert guess_country(loc) == "DE"
    assert is_europe_or_worldwide(loc)


def test_ukraine_is_europe():
    assert guess_country("Kyiv, Ukraine") == "UA"
    assert is_europe_or_worldwide("Kyiv, Ukraine")
