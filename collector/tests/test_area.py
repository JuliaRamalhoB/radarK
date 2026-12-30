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
