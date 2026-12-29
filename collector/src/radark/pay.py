"""Paid / unpaid detection for job postings. Never guesses: no signal means unknown."""

import re
import unicodedata

from radark.models import Pay

MAX_DETAIL = 80


def _norm(s: str) -> str:
    """Lowercase and strip accents so patterns are accent-insensitive."""
    decomposed = unicodedata.normalize("NFKD", s.lower())
    return "".join(c for c in decomposed if not unicodedata.combining(c))


_UNPAID = re.compile(
    r"\b(?:unpaid|non[\s-]paid|unbezahlt\w*|unvergu\w*|onbetaald\w*|volunteer position"
    r"|nao[\s-]+(?:e\s+)?remunerad[oa]s?|non[\s-]remunere\w*|no[\s-]remunerad[oa]s?"
    r"|non[\s-]retribuit[oa])\b"
)
_PAY_WORD = (
    r"(?:paid|salary|stipend\w*|compensation|vergutet\w*|vergutung\w*|gehalt\w*|bezahlt\w*"
    r"|remunerad[oa]s?|remunere\w*|remuneracao|remuneracion|bezahlung|retribuit[oa]|salario\w*|bolsa|gratificacion)"
)
_NEGATED_PAY = re.compile(
    r"\b(?:not|isn't|isnt|no|nicht|kein\w*|ohne|sem|nao|non|senza|sin|geen)[\s-]+"
    rf"(?:(?:an?|eine?|e|is|ist)\s+)?{_PAY_WORD}\b"
)
_ROLE_WORD = re.compile(
    r"\b(?:internship|intern|position|role|job|praktikum|stelle|estagio|vaga|stage|stagiaire"
    r"|practicas|tirocinio)\b"
)
_CLAUSE_END = re.compile(r"^\s*(?:[.,;\n]|$)")
_LEAVE_WORDS = (
    r"sabbatical|leave|time off|vacation|holidays?|urlaub|sonderurlaub|elternzeit|licenca|conge"
    r"|overtime|breaks?"
)
_LEAVE_BEFORE = re.compile(rf"(?:{_LEAVE_WORDS})\b[^.,;\n]{{0,40}}$")
_LEAVE_AFTER = re.compile(rf"^\W{{0,3}}(?:{_LEAVE_WORDS})\b")
_LEAVE_ANNOTATION = re.compile(rf"(?:{_LEAVE_WORDS})\b[^.;\n]{{0,100}}\(\s*$")
_NEGATION = re.compile(r"\b(?:not|no|never)\s+(?:an?\s+)?$")

_NOT_AN_OFFER = re.compile(
    r"\b(?:salary|salaries|compensation) (?:expectations?|requirements?|history)\b"
    r"|\bexpected salary\b|\bgehaltsvorstellung\w*|\bgehaltswunsch\w*"
    r"|\bpretensao salarial\b|\bpretensoes salariais\b"
)
_STRONG_PAY = re.compile(
    r"\b(?:paid (?:internship|intern|position|role|traineeship|stage)s?|stipend\w*"
    r"|competitive (?:salary|pay|compensation)|monthly allowance|remunerad[oa]s?|vergutet\w*"
    r"|vergutung nach|remunere\w*|retribuit[oa]|bolsa mensal|gratificacion)\b"
)
_NEAR_PAY = re.compile(
    r"\bpay\b|\bpaid\b|salary|salaries|stipend|compensation|gehalt|vergutung|remunera|\bbolsa\b|salario"
    r"|retribuzione|brutto|gross|\bwage|per (?:month|hour|year)|/ ?(?:month|hour|year|monat|jahr|stunde)"
)

_CUR_BEFORE = r"(?:€|£|\$|\b(?:EUR|USD|GBP|CHF)\b)"
_CUR_AFTER = r"(?:€|£|\$|\b(?:EUR|USD|GBP|CHF|euros?)\b)"
_NUM = r"(?:\d{1,3}(?:[.,'’]\d{3})+(?:[.,]\d{1,2})?|\d+(?:[.,]\d+)?)(?:\s?[kK]\b)?"
_AMT = rf"(?:{_CUR_BEFORE}\s?{_NUM}|{_NUM}\s?{_CUR_AFTER})"
_RANGE = rf"(?:\s*[-–—]\s*|\s+(?:to|bis|até)\s+)(?:{_AMT}|{_NUM})"
_PERIOD = (
    r"(?:\s?/\s?|\s(?:per|a|pro|por|par)\s)"
    r"(?:hour|hr|h|month|mo|year|yr|week|day|monat|jahr|stunde|woche|tag|mês|mes|ano|hora|mois|an|annum)\b"
)
_AMOUNT = re.compile(rf"{_AMT}(?:{_RANGE})?(?:{_PERIOD})?", re.I)

_BIG_SUFFIX = re.compile(r"\s?(?:m|mm|mn|bn|b|million\w*|billion\w*|mio|mrd)\b", re.I)
_NOT_PAY_CONTEXT = re.compile(
    r"prize|preis|funding|funded|raised|revenue|\barr\b|valuation|invest|series [a-f]\b"
    r"|turnover|umsatz|finanzierung|budget"
)


_EQUAL_RANGE = re.compile(rf"^({_AMT})\s*[-–—]\s*\1(.*)$", re.I)


def _clip(s: str) -> str:
    s = _EQUAL_RANGE.sub(r"\1\2", s.strip())
    return re.sub(r"\s+", " ", s).strip()[:MAX_DETAIL]


def _skip_as_leave(norm: str, m: re.Match) -> bool:
    before, after = norm[max(0, m.start() - 60) : m.start()], norm[m.end() :]
    if m.group().lower() == "unpaid" and after.lstrip().startswith(")") and _LEAVE_ANNOTATION.search(
        norm[max(0, m.start() - 120) : m.start()]
    ):
        return True  # "Sabbatical: up to 3 months away (unpaid)" is a benefit note
    return bool(_LEAVE_BEFORE.search(before) or _LEAVE_AFTER.match(after))


def _about_role(norm: str, m: re.Match) -> bool:
    if _CLAUSE_END.match(norm[m.end() :]):
        return True
    start = max(norm.rfind(c, 0, m.start()) for c in ".,;\n") + 1
    ends = [i for i in (norm.find(c, m.end()) for c in ".,;\n") if i != -1]
    clause = norm[start : min(ends) if ends else len(norm)]
    return bool(_ROLE_WORD.search(clause))


def _unpaid(norm: str) -> tuple[bool, bool, bool, list[tuple[int, int]]]:
    """Return (explicit unpaid term, negated pay word about the role, any negated, negated spans)."""
    spans: list[tuple[int, int]] = []
    explicit = False
    about_role = False
    any_negated = False
    for m in _UNPAID.finditer(norm):
        if _NEGATION.search(norm[max(0, m.start() - 60) : m.start()]) or _skip_as_leave(norm, m):
            continue
        explicit = True
    for m in _NEGATED_PAY.finditer(norm):
        if _skip_as_leave(norm, m):
            continue
        any_negated = True
        spans.append(m.span())
        about_role = about_role or _about_role(norm, m)
    return explicit, about_role, any_negated, spans


def _amount(text: str) -> str | None:
    for m in _AMOUNT.finditer(text):
        if _BIG_SUFFIX.match(text, m.end()):
            continue
        around = _norm(text[max(0, m.start() - 50) : m.end() + 30])
        if _NOT_PAY_CONTEXT.search(around):
            continue
        if _NEAR_PAY.search(_norm(text[max(0, m.start() - 60) : m.end() + 60])):
            return _clip(m.group())
    return None


def detect_pay(text: str | None, salary: str | None = None) -> tuple[Pay, str | None]:
    text = text or ""
    # A structured salary field outranks free text ("Week 0: Unpaid" training in a paid job).
    if salary and salary.strip():
        return Pay.paid, _clip(salary)
    norm = _NOT_AN_OFFER.sub(" ", _norm(text))
    explicit, about_role, any_negated, spans = _unpaid(norm)
    if explicit:
        return Pay.unpaid, None
    amount = _amount(text)
    strong = any(
        not any(a < m.end() and m.start() < b for a, b in spans) for m in _STRONG_PAY.finditer(norm)
    )
    if any_negated and (amount or strong):
        return Pay.unknown, None  # contradictory signals: do not guess
    if about_role:
        return Pay.unpaid, None
    if amount:
        return Pay.paid, amount
    if strong:
        return Pay.paid, None
    return Pay.unknown, None
