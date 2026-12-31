import re
import unicodedata

from radark.models import Level, Mode


def _norm(s: str | None) -> str:
    s = unicodedata.normalize("NFKD", s or "")
    return "".join(c for c in s if not unicodedata.combining(c)).lower()


# startup jargon: "early-stage", "late stage", "multi-stage" is not an internship
_STAGE_JARGON = re.compile(r"\b(?:early|late|multi|pre[- ]?clinical|clinical|growth|seed)[- ]stage\b")

_INTERN = re.compile(
    r"\b(?:interns?|internship|trainee|traineeship|working student|werkstudent(?:in)?|"
    r"praktikum|praktikant(?:in)?|stage|stagiaire|stagiair|estagio|estagiari[oa]|"
    r"practicas|becari[oa]|tirocinio|placement|summer student)\b"
)
_INTERN_TEXT = re.compile(  # description scan: ambiguous terms (stage, placement) excluded
    r"\b(?:interns?|internship|trainee|traineeship|working student|werkstudent(?:in)?|"
    r"praktikum|praktikant(?:in)?|stagiaire|stagiair|estagio|estagiari[oa]|"
    r"practicas|becari[oa]|tirocinio|summer student)\b"
)
_SENIOR = re.compile(
    r"\b(?:senior|sr|lead|principal|staff|head of|director|manager|vp|chief|architect)\b"
)
_ENTRY = re.compile(
    r"\b(?:junior|jr|graduate|entry[- ]level|new grad|apprentice|ausbildung|"
    r"einsteiger|absolvent)\b"
)
_JOB_TYPE_INTERN = re.compile(r"\b(?:internship|working student)\b")


def _has_intern(s: str) -> bool:
    return bool(_INTERN.search(_STAGE_JARGON.sub(" ", _norm(s))))


def classify_level(title: str, text: str = "", job_types: list[str] | None = None) -> Level:
    types = _norm(" | ".join(job_types or []))
    if _has_intern(title):
        return Level.internship
    t = _norm(title)
    # a senior title beats the structured type: some boards tag "Head of ..." as Intern
    if _SENIOR.search(t):
        return Level.senior
    if _JOB_TYPE_INTERN.search(types):
        return Level.internship
    if _INTERN_TEXT.search(_norm(text[:500])):
        return Level.internship
    if _ENTRY.search(t) or _ENTRY.search(types):
        return Level.entry
    return Level.unknown


_WORKPLACE = {"remote": Mode.remote, "hybrid": Mode.hybrid, "onsite": Mode.onsite, "on-site": Mode.onsite}
_REMOTE_LOC = re.compile(r"\b(?:remote|anywhere|worldwide|online)\b")


def detect_mode(remote_flag: bool | None, location: str | None, workplace_type: str | None = None) -> Mode:
    wt = _norm(workplace_type).strip()
    if wt in _WORKPLACE:
        return _WORKPLACE[wt]
    loc = _norm(location)
    if remote_flag is True or _REMOTE_LOC.search(loc):
        return Mode.remote
    if "hybrid" in loc:
        return Mode.hybrid
    if loc.strip():
        return Mode.onsite
    return Mode.unknown


def _countries(pairs: dict[str, list[str]]) -> dict[str, str]:
    return {_norm(name): iso for iso, names in pairs.items() for name in names}


EUROPE_COUNTRIES: dict[str, str] = _countries({
    "AL": ["Albania", "Shqiperia"],
    "AD": ["Andorra"],
    "AT": ["Austria", "Osterreich", "Oesterreich"],
    "BE": ["Belgium", "Belgique", "Belgie", "Belgien"],
    "BA": ["Bosnia and Herzegovina", "Bosnia", "Bosna i Hercegovina"],
    "BG": ["Bulgaria"],
    "HR": ["Croatia", "Hrvatska"],
    "CY": ["Cyprus"],
    "CZ": ["Czech Republic", "Czechia", "Cesko"],
    "DK": ["Denmark", "Danmark"],
    "EE": ["Estonia", "Eesti"],
    "FI": ["Finland", "Suomi"],
    "FR": ["France"],
    "DE": ["Germany", "Deutschland"],
    "GR": ["Greece", "Hellas"],
    "HU": ["Hungary", "Magyarorszag"],
    "IS": ["Iceland"],
    "IE": ["Ireland"],
    "IT": ["Italy", "Italia"],
    "XK": ["Kosovo"],
    "LV": ["Latvia", "Latvija"],
    "LI": ["Liechtenstein"],
    "LT": ["Lithuania", "Lietuva"],
    "LU": ["Luxembourg", "Luxemburg"],
    "MT": ["Malta"],
    "MD": ["Moldova"],
    "ME": ["Montenegro", "Crna Gora"],
    "NL": ["Netherlands", "The Netherlands", "Nederland"],
    "MK": ["North Macedonia", "Macedonia"],
    "NO": ["Norway", "Norge"],
    "PL": ["Poland", "Polska"],
    "PT": ["Portugal"],
    "RO": ["Romania"],
    "RS": ["Serbia", "Srbija"],
    "SK": ["Slovakia", "Slovensko"],
    "SI": ["Slovenia", "Slovenija"],
    "ES": ["Spain", "Espana"],
    "SE": ["Sweden", "Sverige"],
    "CH": ["Switzerland", "Schweiz", "Suisse", "Svizzera"],
    "UA": ["Ukraine"],
    "GB": ["United Kingdom", "UK", "Great Britain", "England", "Scotland", "Wales", "Northern Ireland"],
})

_CITIES: dict[str, str] = _countries({
    "DE": ["Berlin", "Munchen", "Munich", "Muenchen", "Hamburg", "Frankfurt", "Cologne", "Koln", "Koeln",
           "Stuttgart", "Dusseldorf", "Duesseldorf"],
    "FR": ["Paris", "Lyon"],
    "NL": ["Amsterdam", "Rotterdam", "Holland"],
    "PT": ["Lisboa", "Lisbon", "Porto"],
    "ES": ["Madrid", "Barcelona"],
    "IT": ["Milano", "Milan", "Roma", "Rome"],
    "IE": ["Dublin"],
    "GB": ["London"],
    "CH": ["Zurich", "Basel"],
    "AT": ["Wien", "Vienna"],
    "DK": ["Copenhagen"],
    "SE": ["Stockholm"],
    "NO": ["Oslo"],
    "FI": ["Helsinki"],
    "BE": ["Brussels"],
    "PL": ["Warsaw"],
    "CZ": ["Prague"],
})

_PLACES = {**_CITIES, **EUROPE_COUNTRIES}


def _alt(keys) -> str:
    return "|".join(re.escape(k) for k in sorted(keys, key=len, reverse=True))


_PLACE_RE = re.compile(r"\b(" + _alt(_PLACES) + r")\b")
_COUNTRY_RE = re.compile(r"\b(" + _alt(EUROPE_COUNTRIES) + r")\b")
# naming a European region always counts
_STRONG_RE = re.compile(
    r"\b(?:europe|european|emea|eu|eea|cet|cest|nordics|scandinavia|dach|benelux|baltics|balkans)\b"
)
# these count only when no non-European place qualifies them
_REMOTE_RE = re.compile(r"\b(?:remote|online|worldwide|anywhere|global)\b")
# "anywhere in <X>" is limited to X, so X has to qualify by itself
_ANYWHERE_IN_RE = re.compile(r"\banywhere in (?!(?:the )?world\b)(?:the )?")
# kept apart from _NON_EUROPE_RE so city lists such as "London / Singapore" still count
_ELSEWHERE_RE = re.compile(
    r"\b(?:japan|china|hong kong|taiwan|korea|singapore|malaysia|indonesia|philippines|thailand|vietnam|"
    r"pakistan|bangladesh|sri lanka|new zealand|mexico|argentina|chile|colombia|peru|uruguay|costa rica|"
    r"israel|saudi arabia|united arab emirates|uae|qatar|middle east|mena|africa|egypt|morocco|tunisia|"
    r"nigeria|kenya|ghana|senegal|ivory coast)\b"
)
# US state codes only count when uppercase after a comma (", NY") and are not also a European ISO code
_EU_ISO = set(
    "ad at ba be bg by ch cy cz de dk ee es fi fr gb ie is it li lt lu lv mk nl no pl pt "
    "ro rs se si sk ua uk xk".split()
)
_US_STATES = [
    c for c in (
        "al ak az ar ca co ct de fl ga hi id il in ia ks ky la me md ma mi mn ms mo mt ne nv nh nj nm ny "
        "nc nd oh ok or pa ri sc sd tn tx ut vt va wa wv wi wy dc"
    ).split() if c not in _EU_ISO
]
_STATE_RE = re.compile(r",\s*(?:" + "|".join(c.upper() for c in _US_STATES) + r")\b")
_ISO_RE = re.compile(r",\s*(" + "|".join(c.upper() for c in sorted(_EU_ISO)) + r")\b")
# DE is both Germany and Delaware: a Delaware town, or a US country after it, means the state
_DELAWARE_RE = re.compile(
    r"\b(?:wilmington|dover|newark|middletown)\s*,\s*de\b"
    r"|,\s*de\b(?=\s*,\s*(?:usa|us|united states)\b)",
    re.IGNORECASE,
)
# lookalikes that contain European country words ("england", "wales")
_LOOKALIKE_RE = re.compile(r"\b(?:new england|new south wales|rhode island|long island)\b")
_NON_EUROPE_RE = re.compile(
    r"\b(?:usa|us|united states|canada|australia|latam|latin america|brazil|india|apac|asia|"
    r"americas|north america)\b|\bu\.s\b"
)


def _split(location: str | None) -> tuple[str, bool]:
    """Normalized location without lookalikes, and whether a non-European marker is present."""
    loc, delaware = _DELAWARE_RE.subn(" ", _norm(location))
    flagged = delaware > 0 or bool(_LOOKALIKE_RE.search(loc))
    loc = _LOOKALIKE_RE.sub(" ", loc)
    return loc, flagged or bool(_NON_EUROPE_RE.search(loc)) or bool(_STATE_RE.search(location or ""))


def _iso(location: str | None) -> str | None:
    m = _ISO_RE.search(_DELAWARE_RE.sub(" ", location or ""))
    if not m:
        return None
    code = m.group(1)
    return "GB" if code == "UK" else code


def guess_country(location: str | None) -> str | None:
    loc, non_eu = _split(location)
    iso = _iso(location)
    m = (_COUNTRY_RE if non_eu else _PLACE_RE).search(loc)
    return _PLACES[m.group(1)] if m else iso


def is_europe_or_worldwide(location: str | None) -> bool:
    if not _norm(location).strip():
        return True
    loc, non_eu = _split(location)
    loc = _ANYWHERE_IN_RE.sub("", loc)
    # region words and European country names win, so lists like "USA, UK, Canada" count
    if _STRONG_RE.search(loc) or _COUNTRY_RE.search(loc) or _iso(location):
        return True
    if non_eu:
        return False
    if _PLACE_RE.search(loc):
        return True
    return bool(_REMOTE_RE.search(loc)) and not _ELSEWHERE_RE.search(loc)


# Invitations to send a CV without a vacancy behind them.
_OPEN_APPLICATION = re.compile(
    r"\binitiativ\b|\binitiativbewerbung|\binitiative bewerbung|\bergreife die initiative\b"
    r"|\b(?:unsolicited|spontaneous|speculative|open) applications?\b"
    r"|\bgeneral applications?\b(?! (?:engineer|developer))"
    r"|\bcandidature spontanée\b|\bcandidatura (?:spontanea|espontánea|espontânea)\b|\bopen sollicitatie\b"
    r"|\btalent[ -]?(?:pool|community)\b(?! (?:manager|coordinator|specialist|associate|lead)\b)"
)
_INVISIBLE = re.compile("[\u00ad\u200b-\u200f\u2060\ufeff]")  # soft hyphen and zero-width characters


def is_open_application(title: str) -> bool:
    text = unicodedata.normalize("NFC", _INVISIBLE.sub("", title or ""))
    return bool(_OPEN_APPLICATION.search(" ".join(text.casefold().split())))
