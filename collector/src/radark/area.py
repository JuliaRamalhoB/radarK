"""Classify an opportunity into areas using a multilingual keyword dictionary.

Evidence order: title alone, then department tags (only when the title is silent), then the first 500 chars of the
description, then the company area hint, then the "outras" fallback.
A keyword ending in "*" matches any word starting with it; others match whole words.
"""

import re

AREAS = ("tecnologia", "ciencias_vida", "engenharia", "negocios", "marketing",
         "direito", "design", "saude", "ciencias_exatas", "educacao_social", "outras")

DESCRIPTION_CHARS = 500

# Company-level hints written into tags by the sources; they are not the job's area.
# Matched case-sensitively: a department called "Design" or "Marketing" is evidence, not a company hint.
COMPANY_HINTS = {**{a: a for a in AREAS}, "biotecnologia": "ciencias_vida"}

KEYWORDS: dict[str, tuple[str, ...]] = {
    "tecnologia": (
        "sap", "sicherheit*", "informationssicherheit", "information security", "it security", "infosec", "fintech*",
        "software", "developer*", "programm*", "programador*", "entwickler*", "développeur*",
        "desarrollador*", "ontwikkelaar*", "sviluppator*", "frontend", "front-end", "backend",
        "back-end", "fullstack", "full-stack", "devops", "sre", "cloud", "data scien*",
        "data engineer*", "data analy*", "machine learning", "deep learning", "ai", "ki",
        "artificial intelligence", "inteligência artificial", "inteligencia artificial",
        "künstliche intelligenz", "intelligence artificielle", "cybersecurity", "security engineer*",
        "cibersegurança", "ciberseguridad", "informatik*", "informática", "informatica",
        "informatique", "computer science", "ciência da computação", "computing", "database*",
        "databases", "api", "web", "mobile", "ios", "android", "blockchain", "robotics",
        "bioinformatic*", "bioinformática", "platform engineer*", "qa engineer*", "sysadmin",
        "developer", "coding", "hardware", "firmware", "embedded", "iot", "game dev*", "ux engineer*",
    ),
    "ciencias_vida": (
        "lab", "labs", "assay*", "laborant*", "labortechnik*", "biologie", "chemistry lab*", "wet lab", "bioanalytic*", "bioprocess*", "chromatograph*", "sequencing", "pcr", "elisa", "cell culture", "zellkultur*", "fermentation", "oncolog*", "immuno*",
        "biolog*", "biotech*", "biotecnolog*", "biochem*", "bioquímica", "bioquimica",
        "biochimie", "molecular", "genetic*", "genomic*", "genética", "genetica", "génétique",
        "genetik", "protein*", "proteína*", "proteine*", "cell", "cells", "celular*", "zelle*",
        "cellule*", "microbiolog*", "immunolog*", "neuroscience*", "neurociência*", "neurowissenschaft*",
        "life science*", "ciências da vida", "ciencias de la vida", "lebenswissenschaft*",
        "sciences de la vie", "pharma*", "farmácia", "farmacia", "farmacêutic*", "bioprocess*",
        "biomanufacturing", "crispr", "antibod*", "anticorp*", "vaccine*", "vacina*", "impfstoff*",
        "laboratório", "laboratory", "laborant*", "laboratoire", "laboratorio",
        "ecolog*", "agricultur*", "veterin*", "biomedic*", "biomédic*", "bioinformatics",
    ),
    "engenharia": (
        "mechanical", "mecânic*", "mechanic*", "maschinenbau", "mécanique", "mecánic*",
        "electrical", "elétric*", "electric*", "elektro*", "électrique", "civil engineer*",
        "engenharia civil", "ingeniería civil", "bauingenieur*", "manufacturing", "produção",
        "production engineer*", "fertigung", "process engineer*", "industrial engineer*",
        "aerospace", "aeroespacial", "aerospatiale", "automotive", "automotivo", "chemical engineer*",
        "engenharia química", "mechatronic*", "mecatrônica", "mechatronik", "structural",
        "hardware engineer*", "ingénieur*", "ingeniero*", "ingegner*", "ingenieur*",
        "test engineer*", "field engineer*", "quality engineer*", "systems engineer*",
        "construction", "construção", 
    ),
    "negocios": (
        "beratung", "berater*", "strategist*", "customer success", "fintech*", "finteck",
        "finance", "financial", "finanças", "financeiro*", "finanz*", "finanzas", "financier*",
        "accounting", "accountant*", "contabil*", "contabilidade", "buchhaltung", "comptabilité",
        "contabilidad", "boekhoud*", "controlling", "controller", "audit*", "tax", "steuer*",
        "impôt*", "fiscal*", "banking", "bank", "investment*", "investimento*", "treasury",
        "business", "negócios", "negocios", "wirtschaft*", "betriebswirtschaft*", "bwl",
        "commercial", "comercial", "kaufmann", "kauffrau", "sales", "vendas", "ventas", "vertrieb",
        "ventes", "operations", "operações", "supply chain", "logistics", "logística", "logistik",
        "procurement", "purchasing", "einkauf", "human resources", "recursos humanos", "hr",
        "ressources humaines", "recruit*", "recrutamento", "talent acquisition",
        "consulting", "consultoria", "unternehmensberatung", "strategy", "estratégia", "strategie",
        "economics", "economia", "economist*", "ökonom*", "économi*", 
        "gestão", "administração", "administración", "verwaltung", "project manag*",
        "product manag*", "account manag*", "business analy*", "analista de negócios",
    ),
    "marketing": (
        "marketing", "mercadotecnia", "brand", "branding", "comunicação", "comunicacao",
        "communications", "communication", "kommunikation", "comunicación", "comunicacion",
        "communicatie", "comunicazione", "public relations", "relações públicas", 
        "social media", "redes sociais", "redes sociales", 
        "copywrit*", "seo", "publicidade", "advertising", "werbung",
        "publicité", "publicidad", "pubblicità", "journalis*", "jornalis*", "journalist*",
        "imprensa", "pressearbeit", "event marketing", "community manag*",
        "influencer*", "campaign*", "campanha*", "kampagne*", "campagne*",
    ),
    "direito": (
        "legal", "law", "lawyer*", "attorney*", "paralegal*", "counsel", "compliance",
        "direito", "advogad*", "jurídic*", "juridic*", "jurist*", "rechtsanwalt*",
        "anwalt*", "juridique", "droit", "avocat*", "derecho", "abogad*", "jurídico",
        "recht", "advocaat*", "diritto", "avvocat*", "legislation", "regulatory", "contracts",
        "contratos", "intellectual property", "propriedade intelectual", "patent*",
        "patente*", "privacy", "privacidade", "datenschutz", "data protection", "gdpr",
    ),
    "design": (
        "design", "designer*", "ux", "ui", "user experience", "user interface", "ux/ui",
        "product design*", "graphic*", "gráfic*", "grafik*", "graphique*", "gráfico*",
        "diseño", "diseñador*", "conception", "ilustra*", "illustrat*", 
        "creative", "criativ*", "kreativ*", "créatif*", "creativ*", "art director*",
        "animation", "animação", "animação", "visual*", "typograph*", "fotograf*",
        "photograph*", "arquitet*", "architekt*", "arquitect*",
    ),
    "saude": (
        "nurse*", "nursing", "clinical research", "clinical trial*", "klinische*",
        "health", "healthcare", "saúde", "saude", "gesundheit*", "santé", "salud", "salute",
        "gezondheid*", "clinical", "clínic*", "clinic*", "klinisch*", "clinique*", "medical",
        "medicine", "medicina", "médic*", "medizin*", "médecin*", "médical*", "medic*",
        "enfermagem", "enfermería", "pflege*", "infirmier*", "patient*", "paciente*",
        "hospital*", "krankenhaus", "hôpital", "therap*", "terapia", "psycholog*", "psicolog*",
        "psychologie", "nutrition*", "nutrição", "ernährung", "dental", "odontolog*", "dentist*",
        "physio*", "fisioterapia", "public health", "saúde pública", "epidemiolog*", "medtech",
        "healthtech", "wellbeing", "bem-estar", "pharmacist*", "farmacêutic*",
    ),
    "ciencias_exatas": (
        "physics", "physicist*", "física", "fisica", "physik*", "physique", "mathematic*",
        "mathematik*", "mathématique*", "matemática*", "matematica*", "math", "maths", "statistic*",
        "estatística", "estadística", "statistik", "statistique*", "chemistry", "chemist*",
        "química", "quimica", "chemie", "chimie", "geology", "geolog*", "geologia", "geologie",
        "astronom*", "astrophysic*", "astrofísica", "quantum", "quântic*", "quanten*", "quantique",
        "materials science", "materials scientist*", "ciência dos materiais", "materialwissenschaft*",
        "natural science*", "ciências naturais", "naturwissenschaft*", "environmental",
        "ambiental", "umwelt*", "environnement", "climate", "clima", "klima*", "climat",
        "meteorolog*", "oceanograph*", "physicien*", "mathematician*", "matemático*",
        "cientista*", "wissenschaftler*",
    ),
    "educacao_social": (
        "education", "educação", "educacao", "educación", "bildung*", "éducation", "onderwijs",
        "teaching", "teacher*", "professor*", "tutor*", "lehr*", "enseign*", "docente*",
        "ensino", "schulung*", "formation", "social work*",
        "assistente social", "sozialarbeit*", "travail social", "trabajo social",
        "sociolog*", "soziolog*", "anthropolog*", "antropolog*", "political science*",
        "ciência política", "politikwissenschaft*", "política", "politik",
        "public policy", "políticas públicas", "ngo", "ong", "nonprofit", "non-profit",
        "sem fins lucrativos", "volunteer*", "voluntári*", "freiwillig*", "bénévol*",
        "humanitarian", "humanitári*", "humanitär*", "humanitaire", "development cooperation",
        "cooperação", "international relations", "relações internacionais", "linguistic*",
        "linguística", "idiomas", "sprach*", "historian*", "história",
        "philosoph*", "filosofia", "psychology", "pedagog*", "pädagog*", 
        
    ),
}


def _compile(words: tuple[str, ...]) -> re.Pattern[str]:
    parts = []
    for w in dict.fromkeys(words):
        stem = w.endswith("*")
        body = re.escape(w.rstrip("*"))
        parts.append(body + (r"\w*" if stem else ""))
    return re.compile(r"(?<!\w)(?:" + "|".join(parts) + r")(?!\w)", re.IGNORECASE)


_PATTERNS = {area: _compile(words) for area, words in KEYWORDS.items()}


def _match(text: str) -> list[str]:
    return [a for a in AREAS if a in _PATTERNS and _PATTERNS[a].search(text)]


def classify_areas(title: str, tags: list[str], description: str = "") -> list[str]:
    hints = [COMPANY_HINTS[t] for t in tags if t in COMPANY_HINTS]
    other_tags = [t for t in tags if t not in COMPANY_HINTS]
    found = _match(title or "")
    if not found:
        found = _match(" ; ".join(other_tags))
    if not found:
        found = _match((description or "")[:DESCRIPTION_CHARS])
    if not found:
        found = [a for a in AREAS if a in hints]
    return found or ["outras"]
