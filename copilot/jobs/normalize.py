"""Normalize public ATS job-board payloads into one `Job` shape, and dedup across sources.

Formats are taken from the public job-board APIs (see docs/research/JOB_SOURCE_EVALUATION.md):
  Greenhouse: GET https://boards-api.greenhouse.io/v1/boards/{token}/jobs?content=true
  Lever:      GET https://api.lever.co/v0/postings/{company}?mode=json
  Ashby:      GET https://api.ashbyhq.com/posting-api/job-board/{name}?includeCompensation=true
"""
from __future__ import annotations

import hashlib
import html
import json
import re
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone


@dataclass
class Job:
    source: str
    source_job_id: str
    company: str
    title: str
    location: str = ""
    workplace: str = "unknown"          # remote | hybrid | onsite | unknown
    employment_type: str = ""
    url: str = ""
    description: str = ""               # plain text — UNTRUSTED
    posted_at: str = ""
    salary_min: float | None = None
    salary_max: float | None = None
    salary_currency: str = ""
    raw: dict = field(default_factory=dict, repr=False)

    @property
    def fingerprint(self) -> str:
        return fingerprint(self.company, self.title, self.location)

    def to_row(self) -> dict:
        d = asdict(self)
        d["raw"] = json.dumps(self.raw, ensure_ascii=False)
        d["fingerprint"] = self.fingerprint
        return d


# ---------------- text helpers ----------------

_TAG = re.compile(r"<[^>]+>")
_BLOCK = re.compile(r"</?(?:p|div|br|li|ul|ol|h[1-6]|tr)[^>]*>", re.I)


def html_to_text(s: str) -> str:
    """Greenhouse double-escapes HTML (&lt;p&gt;), so unescape until stable, then strip tags."""
    if not s:
        return ""
    prev = None
    while prev != s:
        prev, s = s, html.unescape(s)
    s = _BLOCK.sub("\n", s)
    s = _TAG.sub("", s)
    s = re.sub(r"[ \t ]+", " ", s)
    s = re.sub(r"\n\s*\n+", "\n\n", s)
    return s.strip()


_TITLE_NOISE = re.compile(r"\b(?:sr\.?|snr)\b", re.I)


def _norm(s: str) -> str:
    s = (s or "").lower()
    s = _TITLE_NOISE.sub("senior", s)
    s = re.sub(r"\(.*?\)", " ", s)
    s = re.sub(r"[^a-z0-9]+", " ", s)
    return " ".join(s.split())


def fingerprint(company: str, title: str, location: str) -> str:
    """Cross-source dedup key. Same role re-posted on two boards → same fingerprint."""
    key = "|".join([_norm(company), _norm(title), _norm(location.split(",")[0] if location else "")])
    return hashlib.sha1(key.encode()).hexdigest()[:16]


def _workplace(*texts: str) -> str:
    t = " ".join(x for x in texts if x).lower()
    if "hybrid" in t:
        return "hybrid"
    if "remote" in t:
        return "remote"
    if any(k in t for k in ("on-site", "onsite", "in office", "in-office")):
        return "onsite"
    return "unknown"


def _iso_from_ms(ms) -> str:
    try:
        return datetime.fromtimestamp(int(ms) / 1000, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    except (TypeError, ValueError):
        return ""


# ---------------- per-ATS normalizers ----------------

def from_greenhouse(payload: dict, company: str) -> list[Job]:
    jobs = []
    for j in payload.get("jobs", []):
        loc = (j.get("location") or {}).get("name", "")
        jobs.append(Job(
            source="greenhouse", source_job_id=str(j.get("id")),
            company=j.get("company_name") or company, title=j.get("title", "").strip(),
            location=loc, workplace=_workplace(loc, j.get("title", "")),
            url=j.get("absolute_url", ""), description=html_to_text(j.get("content", "")),
            posted_at=j.get("first_published") or j.get("updated_at", ""), raw=j))
    return jobs


def from_lever(payload: list, company: str) -> list[Job]:
    jobs = []
    for j in payload:
        cats = j.get("categories") or {}
        parts = [j.get("descriptionPlain") or html_to_text(j.get("description", ""))]
        for lst in j.get("lists", []) or []:
            parts.append(lst.get("text", ""))
            parts.append(html_to_text(lst.get("content", "")))
        parts.append(j.get("additionalPlain") or html_to_text(j.get("additional", "")))
        sal = j.get("salaryRange") or {}
        wt = (j.get("workplaceType") or "").lower()
        jobs.append(Job(
            source="lever", source_job_id=str(j.get("id")), company=company,
            title=j.get("text", "").strip(), location=cats.get("location", ""),
            workplace=wt if wt in ("remote", "hybrid", "onsite") else _workplace(cats.get("location", "")),
            employment_type=cats.get("commitment", ""), url=j.get("hostedUrl", ""),
            description="\n\n".join(p for p in parts if p).strip(),
            posted_at=_iso_from_ms(j.get("createdAt")),
            salary_min=sal.get("min"), salary_max=sal.get("max"), salary_currency=sal.get("currency", ""),
            raw=j))
    return jobs


def from_ashby(payload: dict, company: str) -> list[Job]:
    jobs = []
    for j in payload.get("jobs", []):
        wt = (j.get("workplaceType") or "").lower().replace("-", "")
        workplace = {"remote": "remote", "hybrid": "hybrid", "onsite": "onsite"}.get(wt) or (
            "remote" if j.get("isRemote") else _workplace(j.get("location", "")))
        smin = smax = None
        cur = ""
        comp = j.get("compensation") or {}
        for tier in comp.get("summaryComponents", []) or []:
            if tier.get("compensationType") == "Salary":
                smin, smax, cur = tier.get("minValue"), tier.get("maxValue"), tier.get("currencyCode", "")
                break
        jobs.append(Job(
            source="ashby", source_job_id=str(j.get("id") or j.get("jobUrl", "")), company=company,
            title=j.get("title", "").strip(), location=j.get("location", ""), workplace=workplace,
            employment_type=j.get("employmentType", ""), url=j.get("jobUrl", ""),
            description=j.get("descriptionPlain") or html_to_text(j.get("descriptionHtml", "")),
            posted_at=j.get("publishedAt", ""), salary_min=smin, salary_max=smax, salary_currency=cur,
            raw=j))
    return jobs


NORMALIZERS = {"greenhouse": from_greenhouse, "lever": from_lever, "ashby": from_ashby}


def dedup(jobs: list[Job]) -> tuple[list[Job], list[tuple[Job, Job]]]:
    """Keep the first job per fingerprint; return (unique, [(kept, dropped)])."""
    seen: dict[str, Job] = {}
    dropped = []
    for j in jobs:
        fp = j.fingerprint
        if fp in seen:
            dropped.append((seen[fp], j))
        else:
            seen[fp] = j
    return list(seen.values()), dropped


def upsert(conn, jobs: list[Job]) -> int:
    """Insert or refresh jobs; re-running the same fetch is idempotent (UNIQUE(source, source_job_id))."""
    n = 0
    for j in jobs:
        r = j.to_row()
        conn.execute(
            """INSERT INTO job(source, source_job_id, fingerprint, company, title, location, workplace,
                               employment_type, salary_min, salary_max, salary_currency, url, description,
                               posted_at, raw)
               VALUES (:source,:source_job_id,:fingerprint,:company,:title,:location,:workplace,
                       :employment_type,:salary_min,:salary_max,:salary_currency,:url,:description,:posted_at,:raw)
               ON CONFLICT(source, source_job_id) DO UPDATE SET
                   title=excluded.title, description=excluded.description, location=excluded.location,
                   last_seen_at=strftime('%Y-%m-%dT%H:%M:%SZ','now'), raw=excluded.raw""", r)
        n += 1
    return n
