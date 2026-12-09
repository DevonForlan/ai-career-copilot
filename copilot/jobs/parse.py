"""Rule-based JD parsing. Every extracted fact carries the verbatim JD span that justifies it.

Rules first (deterministic, free, testable); an LLM extractor may add facts later, but it must
return evidence spans that are verified to exist in the JD text — otherwise the fact is dropped.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

# Canonical skill -> aliases (regex fragments, matched case-insensitively on word boundaries).
SKILLS: dict[str, list[str]] = {
    "MongoDB": [r"mongo\s?db", r"mongo"],
    "MongoDB Atlas": [r"atlas"],
    "Replica Sets / HA": [r"replica\s?sets?", r"high[- ]availability", r"highly[- ]available", r"replication"],
    "Sharding": [r"sharding", r"sharded"],
    "PostgreSQL": [r"postgres(?:ql)?"],
    "MySQL": [r"mysql"],
    "SQL": [r"sql"],
    "Redis": [r"redis"],
    "Elasticsearch": [r"elastic\s?search", r"opensearch"],
    "Cassandra": [r"cassandra"],
    "Kafka": [r"kafka"],
    "CDC": [r"change data capture", r"cdc", r"debezium"],
    "Spark": [r"spark", r"pyspark"],
    "Flink": [r"flink"],
    "Airflow": [r"airflow"],
    "dbt": [r"dbt"],
    "Snowflake": [r"snowflake"],
    "Databricks": [r"databricks"],
    "Data Pipelines / ETL": [r"etl", r"elt", r"(?:data|feature|ingestion|streaming|batch) pipelines?"],
    "Python": [r"python"],
    "Java": [r"java(?!script)"],
    # "Go" only as the capitalised language name inside a list ("Python or Go", "Go, Java") — never the verb.
    "Go": [r"golang", r"(?-i:Go)(?=\s*(?:,|/|\)|or\b|and\b))", r"(?<=, )(?-i:Go)", r"(?<=/)(?-i:Go)",
           r"(?<=\()(?-i:Go)", r"(?<=or )(?-i:Go)", r"(?<=and )(?-i:Go)"],
    "Linux": [r"linux", r"unix"],
    "Bash/Shell": [r"bash", r"shell scripting"],
    "Kubernetes": [r"kubernetes", r"k8s"],
    "Docker": [r"docker", r"containers?"],
    "Terraform": [r"terraform"],
    "AWS": [r"aws", r"amazon web services"],
    "GCP": [r"gcp", r"google cloud"],
    "Azure": [r"azure"],
    "Observability": [r"prometheus", r"grafana", r"datadog", r"observability"],
    "LLM": [r"llms?", r"large language models?", r"llms?-[a-z]+(?:-[a-z]+)*"],   # LLM-powered, LLM-as-a-Judge
    "RAG": [r"rag", r"retrieval[- ]augmented"],
    "Vector Search": [r"vector (?:search|databases?|stores?)", r"embeddings?"],
    "Generative AI": [r"generative ai", r"genai", r"gen ai"],
    "Troubleshooting": [r"troubleshoot(?:ing)?", r"root[- ]causes?", r"debug(?:ging)?"],
    # v2: a bare "customers"/"clients" matched company boilerplate ("trusted by 10,000 customers") in most JDs.
    "Customer-facing": [r"customer[- ]facing", r"client[- ]facing",
                        r"(?:with|to|alongside|advise|advising|support|supporting|help|helping|engage|engaging)"
                        r" (?:our |your |the |external |enterprise |strategic |key )?(?:customers|clients)",
                        r"customer (?:engagements?|meetings?|calls?|escalations?|success|issues|tickets|interactions?)",
                        r"pre-?sales", r"external (?:developers|customers|clients|stakeholders)"],
    "Technical Writing": [r"technical writing", r"documentation", r"whitepapers?", r"reference architectures?",
                          r"technical (?:content|collateral|design documents?|guides?|blogs?)",
                          r"(?:migration|how-to) guides?", r"architecture decision records?", r"runbooks?",
                          r"knowledge base articles?"],
}

# ASCII-only word boundaries so terms embedded in CJK text still match ("AWS、Azure、Google Cloudなど").
_SKILL_RX = {k: re.compile(r"(?<![A-Za-z0-9_-])(?:" + "|".join(v) + r")(?![A-Za-z0-9_-])", re.I)
             for k, v in SKILLS.items()}

# Section headings that mark preferred (nice-to-have) vs required content.
_PREFERRED_HDR = re.compile(r"(nice to have|preferred|bonus|plus|desirable|good to have|(?:may|might) also have)", re.I)
_REQUIRED_HDR = re.compile(r"(requirements?|qualifications|must have|what you.ll need|you have|about you|what we.re looking for"
                           r"|you will have|you.ll have|you.ll bring|ideal candidate)", re.I)
# v2: company boilerplate / benefits / "what you will learn" sections — tech named there is not asked of the
# candidate (dev-set FPs: "available across AWS, Google Cloud and Azure" under "About MongoDB").
_IGNORE_HDR = re.compile(r"^\W*(?:about (?!you\b|the (?:role|team|job|position|opportunity)\b|this (?:role|job|position)\b)"
                         r"|who we are|our (?:mission|story|values)|meet (?!the team)|why (?:join|work)|what we offer"
                         r"|perks|benefits|equal opportunity|what you.?(?:ll| will) learn|learn more|life at\b)", re.I)
# A role-content heading ends an ignored section ("MEET DEEPL" … "YOUR RESPONSIBILITIES").
_ROLE_HDR = re.compile(r"(responsibilit|overview|summary|job description|you will|you.ll|what you.?(?:ll| will)? ?do|in this role|the role|your role|the team|duties"
                       r"|day[- ]to[- ]day|impact|skills|experience|look(?:ing)? for|you are|you.re|mission of the role)", re.I)

_YEARS = re.compile(r"(\d{1,2})\s*\+?\s*(?:-|to)?\s*(?:\d{1,2}\s*)?\+?\s*years?(?:'|’)?\s+(?:of\s+)?(?:[\w/\-]+\s+){0,6}?experience", re.I)
_YEARS_JA = re.compile(r"(\d{1,2})\s*年以上")                    # "3年以上の経験" (Japan is a target country)
_SOFT_YEARS = re.compile(r"\b(?:ideally|preferred|preferably|nice to have|a plus|bonus)\b", re.I)

# Visa sponsorship & relocation — explicit statements only. Order matters: negatives first.
VISA_NEG = re.compile(
    r"(?:(?:not|unable to|cannot|can't|won't|will not|do not|don't)\s+(?:\w+\s+){0,3}(?:sponsor|provide (?:visa|work permit)|offer (?:visa )?sponsorship)"
    r"|no (?:visa )?sponsorship|sponsorship (?:is )?not (?:available|provided|offered)"
    r"|must (?:already )?(?:have|hold|possess) (?:the )?(?:right|authori[sz]ation|eligibility) to work"
    r"|without (?:the need for )?(?:current or future )?(?:visa )?sponsorship(?! for an? export))", re.I)  # not export-licence text
VISA_POS = re.compile(
    r"(?:visa sponsorship (?:is )?(?:available|provided|offered)|(?:we|will|can|able to)\s+(?:\w+\s+){0,2}sponsor"
    r"|sponsorship (?:is )?available|offer(?:s)? visa sponsorship|support (?:your )?(?:visa|work permit) application)", re.I)
RELO_NEG = re.compile(r"(?:no relocation|relocation (?:assistance |support )?(?:is )?not (?:available|provided|offered)|(?:not|unable to|cannot)\s+(?:\w+\s+){0,2}(?:offer|provide) relocation)", re.I)
RELO_POS = re.compile(r"(?:relocation (?:assistance|support|package|bonus)(?: is)? (?:available|provided|offered)?|(?:offer|provide|cover)s? relocation|help (?:you )?relocate)", re.I)

SENIORITY = [("principal", r"\bprincipal\b"), ("staff", r"\bstaff\b"), ("lead", r"\blead\b"),
             ("senior", r"\b(?:senior|sr\.?)\b"),
             ("junior", r"\b(?:junior|jr\.?|entry[- ]level|graduate|intern(?:ship)?|new grad)\b")]

# v2 (2026-12-09): calibrated against the AI-assisted annotation set (tests/fixtures/jd_annotations.json,
# docs/research/JD_ANNOTATION_REPORT.md) — dev split only.
EXTRACTOR = "rules:v2"


@dataclass
class Fact:
    fact_type: str
    value: str
    evidence: str | None
    extractor: str = EXTRACTOR


def _sentence(text: str, start: int, end: int) -> str:
    """Return the sentence/line containing [start:end] — the evidence span shown to the user."""
    left = max(text.rfind("\n", 0, start), text.rfind(". ", 0, start))
    right_candidates = [i for i in (text.find("\n", end), text.find(". ", end)) if i != -1]
    right = min(right_candidates) if right_candidates else len(text)
    return text[left + 1:right + 1].strip()


def _sections(text: str) -> list[tuple[str, int, int]]:
    """Split JD into (kind, start, end) where kind ∈ {required, preferred, ignore, other} by headings."""
    lines = text.splitlines(keepends=True)
    out, pos, kind, start = [], 0, "other", 0
    for line in lines:
        stripped = line.strip()
        is_heading = 0 < len(stripped) <= 60 and not stripped.endswith(".")
        new_kind = None
        if is_heading and _PREFERRED_HDR.search(stripped):
            new_kind = "preferred"
        elif is_heading and _REQUIRED_HDR.search(stripped):
            new_kind = "required"
        elif is_heading and _IGNORE_HDR.search(stripped):
            new_kind = "ignore"
        elif is_heading and kind == "ignore" and _ROLE_HDR.search(stripped):
            new_kind = "other"
        if new_kind:
            out.append((kind, start, pos))
            kind, start = new_kind, pos
        pos += len(line)
    out.append((kind, start, len(text)))
    return [s for s in out if s[2] > s[1]]


def extract_skills(text: str) -> list[Fact]:
    facts: dict[str, Fact] = {}
    for kind, s, e in _sections(text):
        if kind == "ignore":
            continue
        chunk = text[s:e]
        for skill, rx in _SKILL_RX.items():
            m = rx.search(chunk)
            if not m:
                continue
            line = _sentence(text, s + m.start(), s + m.end())
            ftype = "skill_preferred" if (kind == "preferred" or _PREFERRED_HDR.search(line)) else "skill_required"
            prev = facts.get(skill)
            # required wins over preferred if the skill appears in both
            if prev is None or (prev.fact_type == "skill_preferred" and ftype == "skill_required"):
                facts[skill] = Fact(ftype, skill, line)
    return list(facts.values())


def classify_visa(text: str) -> Fact:
    """CONFIRMED_AVAILABLE | CONFIRMED_UNAVAILABLE | NOT_SPECIFIED. Never inferred from company size etc."""
    for rx, value in ((VISA_NEG, "CONFIRMED_UNAVAILABLE"), (VISA_POS, "CONFIRMED_AVAILABLE")):
        m = rx.search(text)
        if m:
            return Fact("visa", value, _sentence(text, m.start(), m.end()))
    return Fact("visa", "NOT_SPECIFIED", None)


def classify_relocation(text: str) -> Fact:
    for rx, value in ((RELO_NEG, "CONFIRMED_UNAVAILABLE"), (RELO_POS, "CONFIRMED_AVAILABLE")):
        m = rx.search(text)
        if m:
            return Fact("relocation", value, _sentence(text, m.start(), m.end()))
    return Fact("relocation", "NOT_SPECIFIED", None)


def extract_min_years(text: str) -> Fact | None:
    """Largest required years figure. v2: figures in preferred/boilerplate sections or soft sentences
    ("Ideally, 12+ years ...") are not requirements."""
    years = []
    for kind, s, e in _sections(text):
        if kind in ("preferred", "ignore"):
            continue
        for rx in (_YEARS, _YEARS_JA):
            for m in rx.finditer(text, s, e):
                y = int(m.group(1))
                line = _sentence(text, m.start(), m.end())
                # clause before this figure, back to the previous "years" ("Ideally, 12+ years …, minimum 7 years")
                prefix = re.split(r"years?", line[:max(0, line.find(m.group(0)))], flags=re.I)[-1]
                if y <= 25 and not _SOFT_YEARS.search(prefix):
                    years.append((y, m))
    if not years:
        return None
    y, m = max(years, key=lambda t: t[0])
    return Fact("min_years", str(y), _sentence(text, m.start(), m.end()))


def extract_seniority(title: str) -> Fact:
    for level, rx in SENIORITY:
        if re.search(rx, title, re.I):
            return Fact("seniority", level, title)
    return Fact("seniority", "mid_or_unspecified", title)


def parse_job(title: str, description: str) -> list[Fact]:
    facts = extract_skills(description)
    facts.append(classify_visa(description))
    facts.append(classify_relocation(description))
    facts.append(extract_seniority(title))
    yrs = extract_min_years(description)
    if yrs:
        facts.append(yrs)
    return facts


def verify_evidence(facts: list[Fact], description: str, title: str = "") -> list[Fact]:
    """Guard for LLM-produced facts: drop any fact whose evidence span is not literally in the source."""
    hay = (title + "\n" + description).lower()
    norm = lambda s: " ".join(s.lower().split())
    hay_n = norm(hay)
    return [f for f in facts if f.evidence is None and f.value in ("NOT_SPECIFIED", "UNKNOWN")
            or (f.evidence and norm(f.evidence) in hay_n)]
