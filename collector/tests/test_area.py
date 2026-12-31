import pytest

from radark.area import AREAS, classify_areas
from radark.models import Opportunity


def test_slugs():
    assert AREAS == ("tecnologia","ciencias_vida","engenharia","negocios","marketing",
                     "direito","design","saude","ciencias_exatas","educacao_social","outras")


def test_title_beats_company_hint():
    assert classify_areas("2027 - Legal Intern, Dublin", ["tecnologia", "Legal & Risk Mgmt"]) == ["direito"]


def test_marketing():
    assert classify_areas("Brand Marketing Intern, France", ["tecnologia", "Intern"]) == ["marketing"]


def test_software():
    assert classify_areas("Software Engineer, Intern", ["tecnologia"]) == ["tecnologia"]


def test_biotech_research():
    assert "ciencias_vida" in classify_areas("Research Intern, Protein Engineering", ["biotecnologia"])


def test_german_business():
    assert classify_areas("Werkstudent Controlling (m/w/d)", []) == ["negocios"]


def test_generic_uses_company_hint():
    assert classify_areas("Summer Intern 2027", ["biotecnologia"]) == ["ciencias_vida"]
    assert classify_areas("Intern", ["tecnologia"]) == ["tecnologia"]


def test_fallback():
    assert classify_areas("Praktikum", []) == ["outras"]


def test_hackathon_themes():
    assert classify_areas("HackTitan", ["Beginner Friendly", "Databases", "DevOps"]) == ["tecnologia"]
    assert "saude" in classify_areas("MedHacks", ["Health"])


def test_description_only_when_title_silent():
    assert classify_areas("Intern", [], "You will support our clinical trials team") == ["saude"]
    assert classify_areas("Software Intern", [], "clinical data platform") == ["tecnologia"]


def test_description_limited_to_500_chars():
    assert classify_areas("Intern", [], "x " * 300 + "clinical") == ["outras"]


def test_multiple_areas_in_spec_order():
    assert classify_areas("Legal and Marketing Intern", []) == ["marketing", "direito"]


def test_other_languages():
    assert classify_areas("Estagiário de Direito", []) == ["direito"]
    assert classify_areas("Stage Comptabilité", []) == ["negocios"]
    assert classify_areas("Prácticas de Diseño gráfico", []) == ["design"]


def test_build_sets_areas():
    o = Opportunity.build(source="s", source_id="1", kind="internship",
                          title="UX Design Intern", url="https://x.example/1")
    assert o.areas == ["design"]


def test_build_keeps_explicit_areas():
    o = Opportunity.build(source="s", source_id="1", kind="internship",
                          title="UX Design Intern", url="https://x.example/1", areas=["saude"])
    assert o.areas == ["saude"]


def test_recruiting_tag_does_not_add_areas():
    assert classify_areas("Software Engineering Intern (2027 Start) - Belgrade",
                          ["tecnologia", "University Recruiting - Engineering"]) == ["tecnologia"]


def test_strategist_is_not_design():
    assert "design" not in classify_areas("Deployment Strategist, Internship", ["tecnologia", "Echo"])


def test_information_security_is_tech():
    assert classify_areas("Informationssicherheit - Junior (m/w/d)", ["Remote", "IT Security"]) == ["tecnologia"]


def test_sap_consulting():
    got = classify_areas("Werkstudent - SAP Beratung (m/w/d)", ["Operate", "Mid", "fulltime permanent"])
    assert set(got) <= {"negocios", "tecnologia"} and got


def test_customer_success_not_law():
    assert "direito" not in classify_areas("Junior Technical Customer Success", ["Others", "Full Time"])


def test_fintech_event():
    got = classify_areas("NUS FinTech Summit 2027", ["Fintech"])
    assert got and "outras" not in got


def test_tags_only_when_title_silent():
    assert classify_areas("Intern", ["Legal"]) == ["direito"]


def test_scientist_and_architect_not_other_areas():
    assert classify_areas("Data Scientist Intern", []) == ["tecnologia"]
    assert "ciencias_exatas" not in classify_areas("ML Research Scientist", [])
    assert classify_areas("Cloud Solutions Architect", ["tecnologia"]) == ["tecnologia"]


def test_biotech_lab_postings():
    for title in ["Laborant (m/w/d)", "Assay Development Intern", "Cell Culture Intern",
                  "Molecular Biology Intern", "Bioinformatics Intern", "Biologie Praktikum"]:
        assert "ciencias_vida" in classify_areas(title, ["biotecnologia"]), title
    assert "ciencias_vida" in classify_areas("Chemistry Lab Intern", [])


@pytest.mark.parametrize("slug", AREAS)
def test_every_area_slug_works_as_company_hint(slug):
    assert classify_areas("Trainee", [slug]) == [slug]


def test_legacy_biotech_hint_maps_to_life_sciences():
    assert classify_areas("Intern", ["biotecnologia"]) == ["ciencias_vida"]


def test_capitalised_department_is_evidence_not_company_hint():
    assert classify_areas("Intern", ["tecnologia", "Design"]) == ["design"]
    assert classify_areas("Intern", ["tecnologia", "Marketing"]) == ["marketing"]
