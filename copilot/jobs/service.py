"""Job pipeline: company watchlist → fetch (public ATS APIs) → normalize → dedup → upsert → parse → score.

Polite by design (JOB_SOURCE_EVALUATION): sequential, one request per company per run, generic UA,
raw JSON kept for re-parsing, collected data is never republished.
"""
from __future__ import annotations

import json
import sqlite3
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path

from copilot import settings as S
from copilot.jobs import normalize as N
from copilot.jobs import parse as P
from copilot.kb import store
from copilot.matching import engine

UA = "personal-job-research/0.1"
ENDPOINTS = {
    "greenhouse": "https://boards-api.greenhouse.io/v1/boards/{}/jobs?content=true",
    "lever": "https://api.lever.co/v0/postings/{}?mode=json",
    "ashby": "https://api.ashbyhq.com/posting-api/job-board/{}?includeCompensation=true",
}
SUPPORTED = set(ENDPOINTS)

try:  # Windows: use the OS certificate store (some sites fail with certifi/OpenSSL defaults)
    import truststore
    truststore.inject_into_ssl()
except Exception:  # noqa: BLE001
    pass


@dataclass
class FetchResult:
    company: str
    ats: str
    status: str
    fetched: int = 0
    new: int = 0
    closed: int = 0
    seconds: float = 0.0
    errors: list = field(default_factory=list)


def http_get_json(url: str, timeout: float = 30.0):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())


# ---------------- company watchlist ----------------

def load_companies_yaml(path: Path) -> list[dict]:
    import yaml
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    return data.get("companies", [])


def import_watchlist(conn, path: Path, only_verified: bool = True) -> int:
    n = 0
    for c in load_companies_yaml(path):
        if only_verified and c.get("status") != "verified":
            continue
        if c.get("ats") not in SUPPORTED or not c.get("token"):
            continue
        conn.execute("""INSERT INTO company(name, ats, board_token, status, notes) VALUES (?,?,?,?,?)
                        ON CONFLICT(name) DO UPDATE SET ats=excluded.ats, board_token=excluded.board_token""",
                     (c["name"], c["ats"], c["token"], "target", c.get("category")))
        n += 1
    return n


def companies(conn, status: str | None = None) -> list[dict]:
    sql = "SELECT c.*, (SELECT COUNT(*) FROM job j WHERE j.company=c.name AND j.closed_at IS NULL) AS open_jobs FROM company c"
    args = []
    if status:
        sql += " WHERE c.status=?"; args.append(status)
    return [dict(r) for r in conn.execute(sql + " ORDER BY c.name", args)]


# ---------------- fetch + score ----------------

def fetch_company(conn, company: dict, getter=http_get_json) -> FetchResult:
    t0 = time.time()
    res = FetchResult(company["name"], company["ats"], "ok")
    try:
        payload = getter(ENDPOINTS[company["ats"]].format(company["board_token"]))
    except urllib.error.HTTPError as e:
        res.status, res.errors = f"HTTP {e.code}", [str(e)]
        return res
    except Exception as e:  # noqa: BLE001
        res.status, res.errors = "error", [f"{type(e).__name__}: {e}"]
        return res
    jobs = N.NORMALIZERS[company["ats"]](payload, company["name"])
    for j in jobs:                                   # one name per company, so close/re-open bookkeeping matches
        j.company = company["name"]
    jobs, _dups = N.dedup(jobs)                      # within-source duplicates (Ashby repeats titles)
    res.fetched = len(jobs)
    before = {r[0] for r in conn.execute("SELECT source_job_id FROM job WHERE source=? AND company=?",
                                         (company["ats"], company["name"]))}
    conn.execute("BEGIN")
    try:
        N.upsert(conn, jobs)
        seen = {j.source_job_id for j in jobs}
        res.new = len(seen - before)
        # Postings that disappeared from the board are closed (kept for statistics).
        for sid in before - seen:
            conn.execute("UPDATE job SET closed_at=strftime('%Y-%m-%dT%H:%M:%SZ','now') WHERE source=? AND source_job_id=? AND closed_at IS NULL",
                         (company["ats"], sid))
            res.closed += 1
        if seen:  # a posting that reappears is re-opened
            conn.execute("UPDATE job SET closed_at=NULL WHERE source=? AND company=? AND source_job_id IN (%s)"
                         % ",".join("?" * len(seen)), (company["ats"], company["name"], *seen))
        conn.execute("COMMIT")
    except Exception:
        conn.execute("ROLLBACK")
        raise
    res.seconds = round(time.time() - t0, 2)
    return res


def fetch_all(conn, getter=http_get_json, pause: float = 1.0) -> list[FetchResult]:
    out = []
    for c in companies(conn, "target"):
        if c["ats"] in SUPPORTED and c["board_token"]:
            out.append(fetch_company(conn, c, getter))
            time.sleep(pause)
    return out


def parse_and_score(conn, job_ids: list[int] | None = None, only_unscored: bool = False) -> int:
    prefs = S.get(conn, "preferences")
    prof = S.get(conn, "profile")
    profile = store.matching_profile(conn, prof.get("total_years"), prof.get("years_evidence"))
    sql = "SELECT * FROM job WHERE closed_at IS NULL"
    args: list = []
    if job_ids:
        sql += " AND id IN (%s)" % ",".join("?" * len(job_ids)); args += job_ids
    if only_unscored:
        sql += " AND id NOT IN (SELECT job_id FROM job_match WHERE rubric_version=?)"; args.append(engine.RUBRIC_VERSION)
    n = 0
    rows = conn.execute(sql, args).fetchall()
    conn.execute("BEGIN")
    try:
        for j in rows:
            facts = P.parse_job(j["title"], j["description"] or "")
            conn.execute("DELETE FROM job_fact WHERE job_id=? AND extractor LIKE 'rules:%'", (j["id"],))
            conn.executemany("INSERT INTO job_fact(job_id, fact_type, value, evidence, extractor) VALUES (?,?,?,?,?)",
                             [(j["id"], f.fact_type, f.value, f.evidence, f.extractor) for f in facts])
            rep = engine.match(dict(j), facts, profile, prefs)
            conn.execute("""INSERT INTO job_match(job_id, rubric_version, score, hard_fail, report) VALUES (?,?,?,?,?)
                            ON CONFLICT(job_id) DO UPDATE SET rubric_version=excluded.rubric_version, score=excluded.score,
                            hard_fail=excluded.hard_fail, report=excluded.report, computed_at=strftime('%Y-%m-%dT%H:%M:%SZ','now')""",
                         (j["id"], rep.rubric_version, rep.score, rep.hard_fail, json.dumps(rep.to_dict(), ensure_ascii=False)))
            n += 1
        conn.execute("COMMIT")
    except Exception:
        conn.execute("ROLLBACK")
        raise
    return n


def list_jobs(conn, *, min_score: float | None = None, include_hard_fail: bool = False, triage: str | None = None,
              q: str | None = None, visa: str | None = None, limit: int = 200) -> list[dict]:
    sql, args = "SELECT * FROM v_job_list WHERE 1=1", []
    if not include_hard_fail:
        sql += " AND hard_fail IS NULL"
    if min_score is not None:
        sql += " AND score >= ?"; args.append(min_score)
    if triage:
        sql += " AND triage = ?"; args.append(triage)
    else:
        sql += " AND triage != 'ignored'"
    if visa:
        sql += " AND visa = ?"; args.append(visa)
    if q:
        sql += " AND (title LIKE ? OR company LIKE ? OR location LIKE ?)"; args += [f"%{q}%"] * 3
    sql += " ORDER BY score DESC NULLS LAST, first_seen_at DESC LIMIT ?"
    args.append(limit)
    return [dict(r) for r in conn.execute(sql, args)]


def job_detail(conn, job_id: int) -> dict | None:
    j = conn.execute("SELECT * FROM job WHERE id=?", (job_id,)).fetchone()
    if not j:
        return None
    m = conn.execute("SELECT * FROM job_match WHERE job_id=?", (job_id,)).fetchone()
    facts = [dict(r) for r in conn.execute("SELECT * FROM job_fact WHERE job_id=? ORDER BY fact_type, value", (job_id,))]
    return {"job": dict(j), "match": json.loads(m["report"]) if m else None,
            "score": m["score"] if m else None, "hard_fail": m["hard_fail"] if m else None, "facts": facts}


def add_manual_job(conn, company: str, title: str, location: str, url: str, description: str) -> int:
    job = N.Job(source="manual", source_job_id=N.fingerprint(company, title, location) + "-" + str(int(time.time())),
                company=company, title=title, location=location, workplace=N._workplace(location, title),
                url=url, description=description)
    N.upsert(conn, [job])
    jid = conn.execute("SELECT id FROM job WHERE source='manual' AND source_job_id=?", (job.source_job_id,)).fetchone()[0]
    parse_and_score(conn, [jid])
    return jid
