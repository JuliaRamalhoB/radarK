import pytest

from radark.models import Pay
from radark.pay import detect_pay


@pytest.mark.parametrize(
    "text",
    [
        "This is an unpaid internship",
        "Pflichtpraktikum, unvergütet",
        "Estágio não remunerado",
        "Estagio nao remunerado",
        "Praktikum ohne Vergütung",
        "Stage non rémunéré",
        "Prácticas sin remuneración",
        "Tirocinio non retribuito",
        "Stage onbetaald",
        "This is a volunteer position",
        "The role is not paid",
        "Unbezahltes Praktikum, unbezahlt",
    ],
)
def test_unpaid(text):
    assert detect_pay(text) == (Pay.unpaid, None)


def test_negated_unpaid_is_paid():
    pay, detail = detect_pay("This is not an unpaid internship; you get €1,200 per month")
    assert pay == Pay.paid
    assert "€1,200 per month" in detail


def test_no_unpaid_without_amount_is_paid_hint():
    assert detect_pay("There is no unpaid work here, we pay a stipend") == (Pay.paid, None)


def test_salary_argument():
    assert detect_pay("...", salary="$75k - $95k") == (Pay.paid, "$75k - $95k")


def test_salary_argument_outranks_unpaid_text():
    assert detect_pay("Week 0: Unpaid training", salary="$25k - $35k") == (Pay.paid, "$25k - $35k")


def test_salary_argument_trimmed_to_80():
    pay, detail = detect_pay("", salary="  " + "x" * 120 + "  ")
    assert pay == Pay.paid
    assert detail == "x" * 80


def test_blank_salary_argument_ignored():
    assert detect_pay("Join our team", salary="   ") == (Pay.unknown, None)


@pytest.mark.parametrize(
    "text,expected",
    [
        ("Vergütung: 1.500 EUR/Monat", "1.500 EUR"),
        ("The pay range for this role is €40,000 - €50,000 per year", "€40,000 - €50,000"),
        ("Pay: 1.200 € pro Monat", "1.200 €"),
        ("Salary EUR 1200", "EUR 1200"),
        ("We pay £25,000", "£25,000"),
        ("Compensation of $75k", "$75k"),
        ("Gehalt: CHF 4'000", "CHF 4'000"),
        ("Pay is $20–25/hour", "$20–25/hour"),
        ("The estimated salary is $10,500/month. Total compensation may vary.", "$10,500/month"),
    ],
)
def test_amounts(text, expected):
    pay, detail = detect_pay(text)
    assert pay == Pay.paid
    assert expected in detail
    assert len(detail) <= 80


def test_detail_is_capped():
    pay, detail = detect_pay("Salary " + "€1,000 - €2,000 " * 1 + "per month")
    assert pay == Pay.paid and len(detail) <= 80


def test_prefers_amount_near_pay_words():
    text = "Our office is 5000 € away from the station and the parking is very convenient for everyone. The monthly salary is €1,800 per month."
    pay, detail = detect_pay(text)
    assert pay == Pay.paid
    assert "€1,800" in detail


@pytest.mark.parametrize(
    "text",
    [
        "Win $10,000 in prizes at the hackathon",
        "The company raised €2 million in funding",
        "We raised $50M in Series B funding",
    ],
)
def test_non_pay_amounts_ignored(text):
    assert detect_pay(text) == (Pay.unknown, None)


@pytest.mark.parametrize(
    "text",
    [
        "We offer a competitive stipend",
        "Vergütung nach Vereinbarung, vergütet",
        "Estágio remunerado",
        "Bolsa mensal de estágio",
        "A paid internship in Berlin",
        "Competitive salary for interns",
        "Monthly allowance provided",
        "Stage rémunéré",
    ],
)
def test_pay_words_without_amount(text):
    assert detect_pay(text) == (Pay.paid, None)


@pytest.mark.parametrize(
    "text",
    [
        "Please include your salary expectations",
        "Bitte Gehaltsvorstellung angeben",
        "Indique a sua pretensão salarial",
        "Join our team in Berlin",
        "",
    ],
)
def test_unknown(text):
    assert detect_pay(text) == (Pay.unknown, None)


def test_none_text_is_unknown():
    assert detect_pay(None) == (Pay.unknown, None)


@pytest.mark.parametrize(
    "text",
    [
        "Benefits: Sabbatical (unpaid) after 3 years",
        "unpaid leave available",
        "Unpaid vacation days are possible",
        "Unbezahlter Urlaub moeglich",
    ],
)
def test_unpaid_leave_is_not_unpaid_job(text):
    assert detect_pay(text) == (Pay.unknown, None)


def test_equal_bound_range_collapses():
    assert detect_pay("Pay Range €25.000—€25.000 EUR") == (Pay.paid, "€25.000")
    assert detect_pay("Salary $25,000 - $25,000/year") == (Pay.paid, "$25,000/year")
    assert detect_pay("Salary €25.000—€30.000") == (Pay.paid, "€25.000—€30.000")


@pytest.mark.parametrize(
    "text",
    [
        "Estágio não-remunerado",
        "Estágio não é remunerado",
        "This is not a paid internship",
        "Nicht vergütet",
        "Keine Vergütung",
        "Stage non-rémunéré",
        "We offer no salary",
        "Praktikum ohne Gehalt",
        "30 days vacation, this is an unpaid internship",
    ],
)
def test_negations_are_unpaid(text):
    assert detect_pay(text) == (Pay.unpaid, None)


@pytest.mark.parametrize(
    "text",
    [
        "We offer a €500 learning allowance",
        "€2,000 relocation bonus",
        "Salary: to be discussed",
        "Workers compensation insurance",
        "Wir bieten eine faire Vergütung",
        "Bolsa de estágio",
        "Competitive benefits and Gehalt",
        "No paid vacation",
    ],
)
def test_weak_signals_are_unknown(text):
    assert detect_pay(text) == (Pay.unknown, None)


def test_paid_still_detected_after_safer_rules():
    assert detect_pay("Vergütung: 1.500 EUR/Monat")[0] == Pay.paid
    assert detect_pay("We offer a competitive stipend") == (Pay.paid, None)


@pytest.mark.parametrize(
    "text",
    [
        "Sabbatical: after two years, enjoy up to three months away (unpaid) to rest",
        "The company will not pay fees for unsolicited CVs",
    ],
)
def test_benefit_notes_and_agency_fees_are_unknown(text):
    assert detect_pay(text) == (Pay.unknown, None)


@pytest.mark.parametrize(
    "text",
    [
        "No compensation for unsolicited CVs",
        "no salary cap",
        "Not paid by the hour, salary 3000 EUR/month",
        "Keine Vergütung für Überstunden, Gehalt 3000 EUR/Monat",
        "Sem remuneração extra, bolsa mensal",
        "Not a paid role? Yes: Salary 50k EUR",
    ],
)
def test_negated_pay_not_about_role_or_contradicted_is_unknown(text):
    assert detect_pay(text) == (Pay.unknown, None)


@pytest.mark.parametrize(
    "text",
    [
        "This is not a paid internship",
        "Praktikum ohne Gehalt",
        "Estágio não é remunerado",
        "Nicht vergütet",
        "Keine Vergütung.",
        "We offer no salary",
    ],
)
def test_negated_pay_about_role_is_unpaid(text):
    assert detect_pay(text) == (Pay.unpaid, None)
