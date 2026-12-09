"""Knowledge-base CRUD and master-resume assembly. All SQL is hand-written."""
from __future__ import annotations

import json
import sqlite3

KINDS = ["profile", "goal", "education", "experience", "achievement", "project", "skill", "certification",
         "language", "story", "writing_sample", "note", "learning"]
LEVELS = ["public", "personal", "private", "confidential", "secret"]
VERIFICATION = ["verified", "self_reported", "unverified"]


def _row(r: sqlite3.Row) -> dict:
    d = dict(r)
    d["body"] = json.loads(d.get("body") or "{}")
    return d


def list_items(conn, kind: str | None = None, q: str | None = None, verification: str | None = None,
               confidentiality: str | None = None, parent_id: int | None = None,
               include_merged: bool = False) -> list[dict]:
    sql, args = "SELECT * FROM kb_item WHERE 1=1", []
    if not include_merged:
        sql += " AND merged_into IS NULL"          # merged duplicates are hidden, never deleted (migration 005)
    if kind:
        sql += " AND kind=?"; args.append(kind)
    if verification:
        sql += " AND verification=?"; args.append(verification)
    if confidentiality:
        sql += " AND confidentiality=?"; args.append(confidentiality)
    if parent_id is not None:
        sql += " AND parent_id=?"; args.append(parent_id)
    if q:
        sql += " AND (title LIKE ? OR body LIKE ?)"; args += [f"%{q}%", f"%{q}%"]
    sql += " ORDER BY kind, COALESCE(json_extract(body,'$.start'),'') DESC, id"
    return [_row(r) for r in conn.execute(sql, args)]


def get_item(conn, item_id: int) -> dict | None:
    r = conn.execute("SELECT * FROM kb_item WHERE id=?", (item_id,)).fetchone()
    return _row(r) if r else None


def save_item(conn, *, item_id: int | None = None, kind: str, title: str, body: dict | None = None,
              parent_id: int | None = None, evidence_source: str | None = None, verification: str = "unverified",
              confidentiality: str = "private", allowed_for_resume: bool = False, allowed_for_public: bool = False,
              allowed_for_llm: bool = False, external_key: str | None = None) -> int:
    if kind not in KINDS:
        raise ValueError(f"unknown kind {kind}")
    if confidentiality in ("confidential", "secret"):
        # Mirror the DB CHECK so the UI gets a friendly result instead of an IntegrityError.
        allowed_for_resume = allowed_for_public = allowed_for_llm = False
    vals = (kind, title.strip(), json.dumps(body or {}, ensure_ascii=False), parent_id, evidence_source,
            verification, confidentiality, int(allowed_for_resume), int(allowed_for_public), int(allowed_for_llm))
    if item_id:
        conn.execute("""UPDATE kb_item SET kind=?, title=?, body=?, parent_id=?, evidence_source=?, verification=?,
                        confidentiality=?, allowed_for_resume=?, allowed_for_public=?, allowed_for_llm=?,
                        updated_at=strftime('%Y-%m-%dT%H:%M:%SZ','now') WHERE id=?""", (*vals, item_id))
        return item_id
    cur = conn.execute("""INSERT INTO kb_item(kind, title, body, parent_id, evidence_source, verification,
                          confidentiality, allowed_for_resume, allowed_for_public, allowed_for_llm, external_key)
                          VALUES (?,?,?,?,?,?,?,?,?,?,?)""", (*vals, external_key))
    return cur.lastrowid


def delete_item(conn, item_id: int) -> None:
    conn.execute("UPDATE kb_item SET parent_id=NULL WHERE parent_id=?", (item_id,))
    conn.execute("DELETE FROM kb_item WHERE id=?", (item_id,))


def counts(conn) -> dict:
    return {r["kind"]: r["n"] for r in conn.execute("SELECT kind, COUNT(*) n FROM kb_item GROUP BY kind")}


# ---- skills ----

def list_skills(conn) -> list[dict]:
    return [dict(r) for r in conn.execute("SELECT * FROM user_skill ORDER BY skill")]


def save_skill(conn, skill: str, level: str, years: float | None = None, evidence_item: int | None = None,
               verification: str = "self_reported") -> None:
    conn.execute("""INSERT INTO user_skill(skill, level, years, evidence_item, verification) VALUES (?,?,?,?,?)
                    ON CONFLICT(skill) DO UPDATE SET level=excluded.level, years=excluded.years,
                    evidence_item=excluded.evidence_item, verification=excluded.verification""",
                 (skill, level, years, evidence_item, verification))


def delete_skill(conn, skill: str) -> None:
    conn.execute("DELETE FROM user_skill WHERE skill=?", (skill,))


def matching_profile(conn, total_years: float | None, years_evidence: str | None = None) -> dict:
    """Profile shape expected by copilot.matching.engine."""
    skills = {r["skill"]: {"level": r["level"], "evidence_item": f"kb:{r['evidence_item']}" if r["evidence_item"] else None}
              for r in conn.execute("SELECT * FROM user_skill")}
    return {"total_years": total_years, "years_evidence": years_evidence, "skills": skills}


# ---- master resume ----

def master_resume(conn, header: dict) -> dict:
    """Assemble the input for copilot.resume.render.tailor from KB records.

    Only resume-allowed, non-confidential records are eligible; tailor() applies the verification filter
    and reports exclusions, so the user sees *why* something was left out.
    """
    exps = conn.execute("""SELECT * FROM kb_item WHERE kind='experience' AND merged_into IS NULL
                           AND confidentiality NOT IN ('confidential','secret')
                           ORDER BY COALESCE(json_extract(body,'$.start'),'') DESC""").fetchall()
    experience = []
    for e in exps:
        b = json.loads(e["body"])
        bullets = []
        for a in conn.execute("""SELECT * FROM kb_item WHERE kind='achievement' AND merged_into IS NULL AND
                                 (parent_id=? OR parent_id IN (SELECT id FROM kb_item WHERE merged_into=?)) ORDER BY id""",
                              (e["id"], e["id"])):
            ab = json.loads(a["body"])
            bullets.append({"id": f"kb:{a['id']}", "text": ab.get("text") or a["title"], "verification": a["verification"],
                            "allowed_for_resume": bool(a["allowed_for_resume"]) and a["confidentiality"] not in ("confidential", "secret")})
        dates = " – ".join(x for x in (b.get("start", ""), b.get("end") or ("present" if b.get("start") else "")) if x)
        experience.append({"company": b.get("company", ""), "title": b.get("title", e["title"]), "dates": dates,
                           "allowed": bool(e["allowed_for_resume"]), "bullets": bullets if e["allowed_for_resume"] else
                           [dict(x, allowed_for_resume=False) for x in bullets]})
    certs = [r["title"] for r in conn.execute(
        "SELECT title FROM kb_item WHERE kind='certification' AND allowed_for_resume=1 ORDER BY id")]
    summary_row = conn.execute(
        "SELECT body FROM kb_item WHERE kind='profile' AND allowed_for_resume=1 ORDER BY id LIMIT 1").fetchone()
    summary = json.loads(summary_row["body"]).get("summary", "") if summary_row else ""
    skills = [r["skill"] for r in conn.execute(
        "SELECT skill FROM user_skill WHERE level IN ('expert','proficient','working') ORDER BY skill")]
    return {"header": header, "summary": summary, "skills": skills, "certifications": certs,
            "experience": [x for x in experience if x["allowed"]]}
