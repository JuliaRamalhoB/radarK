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
    r"\b(?:unpaid|non-paid|not paid|unbezahlt\w*|unverguetet|unvergutet|ohne verg[uü]tung"
    r"|nao remunerad[oa]s?|sem remuneracao|non remunere\w*|no remunerad[oa]s?|sin remuneracion"
    r"|non retribuit[oa]|onbetaald\w*|volunteer position)\b"
)
_LEAVE_BEFORE = re.compile(
    r"(?:sabbatical|leave|time off|vacation|holiday|urlaub|sonderurlaub|elternzeit|licenca|conge"
    r"|overtime|breaks?)\W[^.\n]{0,40}$"
)
_LEAVE_AFTER = re.compile(
    r"^\W{0,3}(?:leave|time off|vacation|holidays?|urlaub|elternzeit|licenca|conge|overtime|breaks?)\b"
)
_NEGATION = re.compile(r"\b(?:not|no|never)\s+(?:an?\s+)?$")

_NOT_AN_OFFER = re.compile(
    r"\b(?:salary|salaries|compensation) (?:expectations?|requirements?|history)\b"
    r"|\bexpected salary\b|\bgehaltsvorstellung\w*|\bgehaltswunsch\w*"
    r"|\bpretensao salarial\b|\bpretensoes salariais\b"
)
_PAY_WORDS = re.compile(
    r"\b(?:paid (?:internship|intern|position|role|traineeship|stage)s?|salary|salaries|stipend\w*"
    r"|compensation|competitive pay|remuneracao|remunerad[oa]s?|bolsa|vergutung\w*|vergutet\w*"
    r"|gehalt\w*|remunere\w*|remuneration|gratificacion|retribuit[oa]|salario\w*)\b"
)
_NEAR_PAY = re.compile(r"pay|salary|stipend|compensation|gehalt|vergutung|remunera|bolsa|salario|wage")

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


def _unpaid(norm: str) -> bool:
    for m in _UNPAID.finditer(norm):
        before, after = norm[max(0, m.start() - 60) : m.start()], norm[m.end() :]
        if _NEGATION.search(before) or _LEAVE_BEFORE.search(before) or _LEAVE_AFTER.match(after):
            continue
        return True
    return False


def _amount(text: str) -> str | None:
    best: str | None = None
    for m in _AMOUNT.finditer(text):
        if _BIG_SUFFIX.match(text, m.end()):
            continue
        around = _norm(text[max(0, m.start() - 50) : m.end() + 30])
        if _NOT_PAY_CONTEXT.search(around):
            continue
        snippet = _clip(m.group())
        if _NEAR_PAY.search(_norm(text[max(0, m.start() - 40) : m.end() + 40])):
            return snippet
        best = best or snippet
    return best


def detect_pay(text: str | None, salary: str | None = None) -> tuple[Pay, str | None]:
    text = text or ""
    norm = _norm(text)
    # A structured salary field outranks free text ("Week 0: Unpaid" training in a paid job).
    if salary and salary.strip():
        return Pay.paid, _clip(salary)
    if _unpaid(norm):
        return Pay.unpaid, None
    amount = _amount(text)
    if amount:
        return Pay.paid, amount
    if _PAY_WORDS.search(_NOT_AN_OFFER.sub(" ", norm)):
        return Pay.paid, None
    return Pay.unknown, None
