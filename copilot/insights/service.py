"""Career analytics, rubric calibration (T-05) and course recommendations. Read-only SQL over local data.

Statistics are computed live from raw rows (no aggregate tables), following the project's data principle.
"""
from __future__ import annotations

import json
from pathlib import Path

import yaml

from copilot.matching import engine

COURSES_FILE = Path(__file__).with_name("courses.yaml")


def market(conn, min_score: float = 0) -> dict:
    """Demand among open, non-hard-failed jobs (optionally above a score)."""
    base = """FROM job j JOIN job_match m ON m.job_id=j.id
              WHERE j.closed_at IS NULL AND m.hard_fail IS NULL AND m.score >= ?"""
    total = conn.execute("SELECT COUNT(*) " + base, (min_score,)).fetchone()[0]
    skills = [dict(r) for r in conn.execute(
        f"""SELECT f.value AS skill, COUNT(DISTINCT j.id) AS jobs, SUM(f.fact_type='skill_required') AS required_in,
                   (SELECT level FROM user_skill u WHERE u.skill=f.value) AS my_level
            FROM job_fact f JOIN job j ON j.id=f.job_id JOIN job_match m ON m.job_id=j.id
            WHERE f.fact_type IN ('skill_required','skill_preferred') AND j.closed_at IS NULL
              AND m.hard_fail IS NULL AND m.score >= ?
            GROUP BY f.value ORDER BY jobs DESC LIMIT 30""", (min_score,))]
    for s in skills:
        s["share"] = round(100 * s["jobs"] / total, 1) if total else 0
    countries = [dict(r) for r in conn.execute(
        f"SELECT COALESCE(NULLIF(j.location,''),'(unknown)') AS location, COUNT(*) AS n {base} GROUP BY 1 ORDER BY n DESC LIMIT 12",
        (min_score,))]
    visa = [dict(r) for r in conn.execute(
        f"""SELECT COALESCE((SELECT value FROM job_fact f WHERE f.job_id=j.id AND f.fact_type='visa' LIMIT 1),'NOT_SPECIFIED') AS visa,
                   COUNT(*) AS n {base} GROUP BY 1 ORDER BY n DESC""", (min_score,))]
    buckets = [dict(r) for r in conn.execute(
        """SELECT CAST(m.score/10 AS INT)*10 AS bucket, COUNT(*) AS n FROM job_match m JOIN job j ON j.id=m.job_id
           WHERE j.closed_at IS NULL AND m.hard_fail IS NULL GROUP BY 1 ORDER BY 1""")]
    fails = [dict(r) for r in conn.execute(
        """SELECT CASE WHEN hard_fail LIKE 'location%' THEN '地點不符' WHEN hard_fail LIKE 'title excluded%' THEN '職稱排除'
                       WHEN hard_fail LIKE '%visa%' THEN '明確不擔保簽證' WHEN hard_fail LIKE 'company%' THEN '封鎖公司'
                       ELSE hard_fail END AS reason, COUNT(*) AS n
           FROM job_match m JOIN job j ON j.id=m.job_id WHERE j.closed_at IS NULL AND hard_fail IS NOT NULL
           GROUP BY 1 ORDER BY n DESC""")]
    companies = [dict(r) for r in conn.execute(
        f"SELECT j.company, COUNT(*) AS n, ROUND(MAX(m.score),1) AS best {base} GROUP BY j.company ORDER BY best DESC LIMIT 15",
        (min_score,))]
    return {"total": total, "skills": skills, "locations": countries, "visa": visa, "buckets": buckets,
            "hard_fails": fails, "companies": companies}


def gaps(conn, min_score: float = 50, limit: int = 10) -> list[dict]:
    """Skills most requested by reasonably-matching jobs that the user does not have (or only 'learning')."""
    m = market(conn, min_score)
    return [s for s in m["skills"] if s["my_level"] in (None, "learning")][:limit]


# ---------------------------------------------------------------- calibration (T-05)

def label(conn, job_id: int, value: str, reason: str = "") -> None:
    row = conn.execute("SELECT score, rubric_version FROM job_match WHERE job_id=?", (job_id,)).fetchone()
    conn.execute("""INSERT INTO job_label(job_id, label, reason, score_at_label, rubric_version) VALUES (?,?,?,?,?)
                    ON CONFLICT(job_id) DO UPDATE SET label=excluded.label, reason=excluded.reason,
                    score_at_label=excluded.score_at_label, rubric_version=excluded.rubric_version,
                    labeled_at=strftime('%Y-%m-%dT%H:%M:%SZ','now')""",
                 (job_id, value, reason.strip() or None, row["score"] if row else None, row["rubric_version"] if row else None))


def calibration(conn) -> dict:
    """How well does the current score agree with the user's labels?

    * pairwise: share of (good, bad) pairs where good scored higher (= ROC AUC). 0.5 = random.
    * best threshold: the cut that maximises accuracy of 'score >= t  ⇔  good'.
    """
    rows = [dict(r) for r in conn.execute(
        """SELECT l.job_id, l.label, l.reason, m.score, m.hard_fail, j.title, j.company FROM job_label l
           JOIN job_match m ON m.job_id=l.job_id JOIN job j ON j.id=l.job_id""")]
    good = [r["score"] for r in rows if r["label"] == "good"]
    bad = [r["score"] for r in rows if r["label"] == "bad"]
    out = {"n": len(rows), "good": len(good), "bad": len(bad), "maybe": sum(r["label"] == "maybe" for r in rows),
           "rubric": engine.RUBRIC_VERSION, "target": 50, "auc": None, "threshold": None, "accuracy": None,
           "disagreements": []}
    if good and bad:
        wins = sum((g > b) + 0.5 * (g == b) for g in good for b in bad)
        out["auc"] = round(wins / (len(good) * len(bad)), 3)
        best = (0, 0)
        for t in range(0, 101, 5):
            acc = (sum(g >= t for g in good) + sum(b < t for b in bad)) / (len(good) + len(bad))
            best = max(best, (acc, t))
        out["accuracy"], out["threshold"] = round(best[0], 3), best[1]
        out["disagreements"] = sorted(
            [r for r in rows if (r["label"] == "good" and r["score"] < best[1]) or (r["label"] == "bad" and r["score"] >= best[1])],
            key=lambda r: -abs(r["score"] - best[1]))[:15]
    # reason keywords help decide which rubric dimension to change
    out["reasons"] = {}
    for r in rows:
        for w in (r["reason"] or "").replace("，", ",").split(","):
            w = w.strip()
            if w:
                out["reasons"].setdefault(r["label"], {}).setdefault(w, 0)
                out["reasons"][r["label"]][w] += 1
    return out


def labeling_queue(conn, n: int = 20) -> list[dict]:
    """Jobs to label next: spread across the score range so calibration sees highs, mids and lows."""
    picked = []
    for lo, hi in ((75, 101), (60, 75), (45, 60), (0, 45)):
        picked += [dict(r) for r in conn.execute(
            """SELECT j.id, j.title, j.company, j.location, m.score FROM job j JOIN job_match m ON m.job_id=j.id
               LEFT JOIN job_label l ON l.job_id=j.id
               WHERE j.closed_at IS NULL AND m.hard_fail IS NULL AND l.job_id IS NULL AND m.score >= ? AND m.score < ?
               ORDER BY m.score DESC LIMIT ?""", (lo, hi, max(1, n // 4)))]
    return picked


# ---------------------------------------------------------------- courses

def catalog() -> dict:
    return yaml.safe_load(COURSES_FILE.read_text(encoding="utf-8"))["skills"]


def recommend_courses(conn, min_score: float = 50, limit: int = 6) -> list[dict]:
    cat = catalog()
    out = []
    for g in gaps(conn, min_score, limit=limit * 2):
        if g["skill"] in cat:
            out.append({**g, "courses": cat[g["skill"]]})
        if len(out) >= limit:
            break
    return out


def funnel_timeline(conn) -> list[dict]:
    return [dict(r) for r in conn.execute(
        """SELECT substr(occurred_at,1,7) AS month, to_status, COUNT(*) AS n FROM application_event
           GROUP BY 1,2 ORDER BY 1""")]


def dump(conn) -> str:
    return json.dumps(market(conn), ensure_ascii=False)
